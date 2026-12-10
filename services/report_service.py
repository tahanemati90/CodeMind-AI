import html
import json
from pathlib import Path
from datetime import datetime, timezone
from database.repository import ProjectRepository

class ReportService:
    def __init__(self, repository: ProjectRepository, output_dir: str | Path):
        self.repository = repository
        self.output_dir = Path(output_dir)

    def export(self, analysis_id: int, fmt: str) -> Path:
        fmt = fmt.lower().strip()
        if fmt not in {"html", "json", "pdf"}:
            raise ValueError("Supported formats: html, json, pdf")
        bundle = self.repository.get_analysis_bundle(analysis_id)
        if bundle is None:
            raise ValueError(f"Analysis {analysis_id} was not found.")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        target = self.output_dir / f"analysis_{analysis_id}.{fmt}"
        payload = self._build_payload(bundle)
        if fmt == "json":
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        elif fmt == "html":
            target.write_text(self._to_html(payload), encoding="utf-8")
        else:
            self._to_pdf(payload, target)
        self.repository.add_report_record(analysis_id, fmt, str(target))
        return target

    @staticmethod
    def _build_payload(bundle: dict) -> dict:
        analysis = bundle["analysis"]
        findings = bundle["findings"]
        counts = {key: sum(1 for f in findings if f["severity"] == key)
                  for key in ("critical", "error", "warning", "info")}
        return {
            "project_name": analysis["project_name"],
            "project_path": analysis["root_path"],
            "analysis_id": analysis["id"],
            "analysis_date": analysis["created_at"],
            "analysis_status": analysis["status"],
            "analysis_duration_ms": analysis["duration_ms"],
            "total_findings": len(findings),
            "counts": counts,
            "findings": findings,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")
        }

    @staticmethod
    def _to_html(data: dict) -> str:
        rows = []
        for item in data["findings"]:
            rows.append(
                "<tr>" + "".join(f"<td>{html.escape(str(item.get(k) or ''))}</td>"
                for k in ("severity", "rule_id", "message", "file", "line", "suggestion")) + "</tr>"
            )
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>CodeMind AI Report</title>
<style>
body{{font:15px/1.6 Arial,sans-serif;background:#101713;color:#e8f3ec;margin:0;padding:32px}}
main{{max-width:1100px;margin:auto}}h1{{color:#36c98f}}.summary{{display:flex;gap:12px;flex-wrap:wrap}}
.card{{background:#1b2922;padding:14px 18px;border-radius:10px;min-width:120px}}
table{{width:100%;border-collapse:collapse;margin-top:24px;background:#18231d}}
th,td{{padding:10px;border-bottom:1px solid #34483c;text-align:left;vertical-align:top}}
th{{color:#65ddb0}}code{{overflow-wrap:anywhere}}
</style></head><body><main>
<h1>CodeMind AI — Analysis Report</h1>
<h2>{html.escape(data['project_name'])}</h2>
<p>Analysis #{data['analysis_id']} · {html.escape(data['analysis_date'])} ·
{data['analysis_duration_ms']} ms</p>
<div class="summary">
<div class="card">Total: <b>{data['total_findings']}</b></div>
<div class="card">Critical: <b>{data['counts']['critical']}</b></div>
<div class="card">Errors: <b>{data['counts']['error']}</b></div>
<div class="card">Warnings: <b>{data['counts']['warning']}</b></div>
</div>
<table><thead><tr><th>Severity</th><th>Rule</th><th>Message</th><th>File</th><th>Line</th><th>Suggestion</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
</main></body></html>"""

    @staticmethod
    def _to_pdf(data: dict, target: Path) -> None:
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.units import mm
        except ImportError as exc:
            raise RuntimeError("PDF export requires reportlab. Install it with: pip install reportlab") from exc

        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(str(target), pagesize=landscape(A4),
                                rightMargin=14*mm, leftMargin=14*mm,
                                topMargin=14*mm, bottomMargin=14*mm)
        story = [Paragraph("CodeMind AI — Analysis Report", styles["Title"]),
                 Paragraph(f"Project: {data['project_name']}", styles["Heading2"]),
                 Paragraph(f"Analysis #{data['analysis_id']} · {data['analysis_date']} · "
                           f"{data['analysis_duration_ms']} ms", styles["Normal"]),
                 Spacer(1, 8)]
        table_data = [["Severity", "Rule", "Message", "File", "Line", "Suggestion"]]
        for f in data["findings"]:
            table_data.append([str(f.get(k) or "") for k in
                               ("severity", "rule_id", "message", "file", "line", "suggestion")])
        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#145c43")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("GRID", (0,0), (-1,-1), 0.35, colors.grey),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef5f0")])
        ]))
        story.append(table)
        doc.build(story)
