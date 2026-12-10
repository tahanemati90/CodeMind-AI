from dataclasses import dataclass

ALLOWED_SEVERITIES = {"critical", "error", "warning", "info"}

@dataclass(slots=True)
class Finding:
    rule_id: str
    severity: str
    category: str
    message: str
    file: str
    line: int | None = None
    column: int | None = None
    confidence: float = 1.0
    source: str = "core_engine"
    suggestion: str | None = None

    def validate(self) -> None:
        if self.severity not in ALLOWED_SEVERITIES:
            raise ValueError(f"Unsupported severity: {self.severity}")
        if not self.rule_id or not self.message:
            raise ValueError("rule_id and message are required")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
