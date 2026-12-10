from pathlib import Path
from database.repository import ProjectRepository
from models.project import Project

class ProjectService:
    def __init__(self, repository: ProjectRepository):
        self.repository = repository

    def create_project(self, name: str, root_path: str, language: str = "python") -> Project:
        clean_name = name.strip()
        path = str(Path(root_path).expanduser().resolve())
        if not clean_name:
            raise ValueError("Project name cannot be empty.")
        if not Path(path).exists() or not Path(path).is_dir():
            raise ValueError("Project path must point to an existing directory.")
        return self.repository.create(Project(None, clean_name, path, language))

    def list_projects(self, limit: int = 50, offset: int = 0) -> list[Project]:
        return self.repository.list(limit, offset)

    def delete_project(self, project_id: int) -> bool:
        return self.repository.delete(project_id)
