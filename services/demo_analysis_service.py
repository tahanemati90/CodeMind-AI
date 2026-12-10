"""Sample analysis provider used until the Core Engine API is connected.

The findings are illustrative only and must never be presented as real scan results.
"""
from dataclasses import dataclass


@dataclass(slots=True)
class DemoFinding:
    rule_id: str
    severity: str
    category: str
    message: str
    file: str
    line: int
    suggestion: str


class DemoAnalysisService:
    """Return clearly labelled sample findings for UI development/testing."""

    def analyze(self, project_path: str, progress_callback=None) -> list[DemoFinding]:
        steps = [15, 35, 60, 82, 100]
        for value in steps:
            if progress_callback:
                progress_callback(value)
        return [
            DemoFinding(
                "PY101", "error", "reliability",
                "A broad exception handler may hide unexpected errors.",
                "src/example.py", 24,
                "Catch the specific exception types expected in this operation."
            ),
            DemoFinding(
                "PY204", "warning", "performance",
                "This loop may repeat an operation that can be calculated once.",
                "src/utils.py", 58,
                "Move invariant calculations outside the loop when appropriate."
            ),
            DemoFinding(
                "PY310", "info", "maintainability",
                "A function name could describe its action more clearly.",
                "app.py", 13,
                "Choose a descriptive verb-based function name."
            ),
        ]
