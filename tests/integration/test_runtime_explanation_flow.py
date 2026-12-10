from codemind.engine import AnalysisEngine


def test_run_source_returns_output_for_successful_execution():
    result, diagnostics = AnalysisEngine().run_source('print("hello")')

    assert result.exit_code == 0
    assert result.stdout == "hello\n"
    assert diagnostics == []


def test_run_source_explains_real_runtime_error():
    result, diagnostics = AnalysisEngine().run_source(
        'print("before")\n1 / 0\n', filename="exercise.py"
    )

    assert result.exit_code != 0
    assert result.stdout == "before\n"
    assert result.traceback is not None
    diagnostic, = diagnostics
    assert diagnostic.rule_id == "CMR002"
    assert diagnostic.file == "exercise.py"
    assert diagnostic.line == 2
    assert "ZeroDivisionError" in diagnostic.message
    assert diagnostic.suggestion
