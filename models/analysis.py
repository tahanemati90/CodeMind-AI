from dataclasses import dataclass, field
from models.finding import Finding

@dataclass(slots=True)
class AnalysisResult:
    project_id: int
    status: str
    duration_ms: int
    findings: list[Finding] = field(default_factory=list)
    created_at: str | None = None
    id: int | None = None
