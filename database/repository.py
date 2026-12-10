import json
from database.database import Database
from models.project import Project, utc_now
from models.analysis import AnalysisResult
from models.finding import Finding

class ProjectRepository:
    def __init__(self, database: Database):
        self.database = database

    def create(self, project: Project) -> Project:
        now = utc_now()
        with self.database.connect() as conn:
            cursor = conn.execute(
                """INSERT INTO projects(name, root_path, language, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (project.name, project.root_path, project.language, now, now)
            )
            project.id = cursor.lastrowid
            project.created_at = project.updated_at = now
        return project

    def get(self, project_id: int) -> Project | None:
        with self.database.connect() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if row is None:
            return None
        return Project(row["id"], row["name"], row["root_path"], row["language"],
                       row["created_at"], row["updated_at"])

    def list(self, limit: int = 50, offset: int = 0) -> list[Project]:
        if limit < 1 or offset < 0:
            raise ValueError("limit must be positive and offset cannot be negative")
        with self.database.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
        return [Project(r["id"], r["name"], r["root_path"], r["language"],
                        r["created_at"], r["updated_at"]) for r in rows]

    def save_analysis(self, result: AnalysisResult) -> AnalysisResult:
        with self.database.connect() as conn:
            cursor = conn.execute(
                "INSERT INTO analyses(project_id,status,duration_ms,created_at) VALUES(?,?,?,?)",
                (result.project_id, result.status, result.duration_ms,
                 result.created_at or utc_now())
            )
            analysis_id = cursor.lastrowid
            for finding in result.findings:
                finding.validate()
                conn.execute(
                    """INSERT INTO findings(
                        analysis_id,rule_id,severity,category,message,file,line,
                        column_number,confidence,source,suggestion
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (analysis_id, finding.rule_id, finding.severity, finding.category,
                     finding.message, finding.file, finding.line, finding.column,
                     finding.confidence, finding.source, finding.suggestion)
                )
        result.id = analysis_id
        return result

    def get_analysis_bundle(self, analysis_id: int) -> dict | None:
        with self.database.connect() as conn:
            analysis = conn.execute(
                """SELECT a.*, p.name AS project_name, p.root_path
                   FROM analyses a JOIN projects p ON p.id=a.project_id
                   WHERE a.id=?""", (analysis_id,)
            ).fetchone()
            if analysis is None:
                return None
            findings = conn.execute(
                "SELECT * FROM findings WHERE analysis_id=? ORDER BY id",
                (analysis_id,)
            ).fetchall()
        return {"analysis": dict(analysis), "findings": [dict(row) for row in findings]}

    def add_report_record(self, analysis_id: int, fmt: str, file_path: str) -> None:
        with self.database.connect() as conn:
            conn.execute(
                "INSERT INTO reports(analysis_id,format,file_path,created_at) VALUES(?,?,?,?)",
                (analysis_id, fmt, file_path, utc_now())
            )

    def delete(self, project_id: int) -> bool:
        with self.database.connect() as conn:
            cursor = conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
            return cursor.rowcount > 0
