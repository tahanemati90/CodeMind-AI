import pytest
from codemind.analyzers.static.logical_analyzer import LogicalAnalyzer

def test_analyze_accepts_filename_and_uses_it_for_syntax_errors():
    analyzer = LogicalAnalyzer()
    try:
        analyzer.analyze("if True print('broken')", filename="sample.py")
    except SyntaxError as exc:
        assert exc.filename == "sample.py"
    else:
        raise AssertionError("Expected SyntaxError for invalid Python source")

def test_analyze_keeps_default_filename():
    analyzer = LogicalAnalyzer()
    try:
        analyzer.analyze("if True print('broken')")
    except SyntaxError as exc:
        assert exc.filename == "main.py"
    else:
        raise AssertionError("Expected SyntaxError for invalid Python source")

def test_analyze_records_filename_for_diagnostics():
    analyzer = LogicalAnalyzer()
    diagnostics = analyzer.analyze("x = 10 / 0\n", filename="sample.py")
    assert diagnostics
    assert all(d.file == "sample.py" for d in diagnostics)
