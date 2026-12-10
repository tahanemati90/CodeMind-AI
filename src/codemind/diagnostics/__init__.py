from codemind.diagnostics.models import Diagnostic, Severity

__all__ = ["Diagnostic", "Severity"]

from enum import Enum

class DiagnosticSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    CRITICAL = "critical"
