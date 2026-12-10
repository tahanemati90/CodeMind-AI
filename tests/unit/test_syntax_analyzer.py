from codemind.engine import AnalysisEngine
from codemind.diagnostics.models import Severity

def test_syntax_analyzer_catches_invalid_code():
    engine = AnalysisEngine()
    bad_source = "print('Hello\n  bad indentation"
    diagnostics = engine.analyze_source(bad_source, filename="test_bad.py")

    assert len(diagnostics) > 0
    diag = diagnostics[0]
    assert diag.rule_id == "SYNTAX_ERROR"
    assert diag.severity == Severity.ERROR
    assert "خطای سینتکسی" in diag.message
