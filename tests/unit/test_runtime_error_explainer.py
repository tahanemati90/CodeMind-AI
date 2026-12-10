import pytest

from codemind.diagnostics.models import ExecutionResult
from codemind.runtime.error_explainer import RuntimeErrorExplainer


def test_success_has_no_diagnostic():
    result = ExecutionResult("ok\n", "", 0, False)
    assert RuntimeErrorExplainer().explain(result) == []


def test_timeout_does_not_claim_infinite_loop():
    result = ExecutionResult("started\n", "", -1, True)
    diagnostic, = RuntimeErrorExplainer().explain(result)
    assert diagnostic.rule_id == "CMR001"
    assert "زمان مجاز" in diagnostic.message
    assert diagnostic.line is None
    assert diagnostic.suggestion


@pytest.mark.parametrize("name, phrase", [
    ("ZeroDivisionError", "مقسوم‌علیه صفر"),
    ("NameError", "تعریف نشده"),
    ("TypeError", "سازگار نیستند"),
    ("IndexError", "خارج از محدوده"),
    ("KeyError", "کلید"),
    ("ValueError", "پذیرفته نیست"),
    ("SyntaxError", "نحوی"),
    ("IndentationError", "تورفتگی"),
    ("TabError", "tab"),
    ("EOFError", "ورودی"),
])
def test_known_exception_has_specific_explanation(name, phrase):
    traceback = (
        'Traceback (most recent call last):\n'
        '  File "/tmp/codemind-run-example/main.py", line 7, in <module>\n'
        '    failing_operation()\n'
        f'{name}: example\n'
    )
    result = ExecutionResult("", traceback, 1, False, traceback)
    diagnostic, = RuntimeErrorExplainer().explain(result, "lesson.py")
    assert diagnostic.rule_id == "CMR002"
    assert phrase in diagnostic.message
    assert diagnostic.file == "lesson.py"
    assert diagnostic.line == 7
    assert diagnostic.suggestion
    assert diagnostic.to_dict()["severity"] == "error"


def test_nonzero_exit_without_traceback():
    result = ExecutionResult("", "stopped\n", 2, False)
    diagnostic, = RuntimeErrorExplainer().explain(result)
    assert diagnostic.rule_id == "CMR003"
    assert "2" in diagnostic.message
    assert diagnostic.line is None


def test_unknown_exception_gets_generic_explanation():
    traceback = "CustomFailure: example\n"
    result = ExecutionResult("", traceback, 1, False, traceback)
    diagnostic, = RuntimeErrorExplainer().explain(result)
    assert "CustomFailure" in diagnostic.message
    assert diagnostic.line is None
    assert diagnostic.suggestion


def test_last_frame_in_imported_module_keeps_its_filename():
    traceback = (
        'Traceback (most recent call last):\n'
        '  File "/tmp/run/main.py", line 2, in <module>\n'
        '    helper()\n'
        '  File "/project/helper.py", line 9, in helper\n'
        '    1 / 0\n'
        'ZeroDivisionError: division by zero\n'
    )
    result = ExecutionResult("", traceback, 1, False, traceback)
    diagnostic, = RuntimeErrorExplainer().explain(result, "lesson.py")
    assert diagnostic.file == "/project/helper.py"
    assert diagnostic.line == 9


def test_syntax_error_without_traceback_header():
    traceback = (
        '  File "/tmp/run/main.py", line 1\n'
        '    if True print(1)\n'
        '            ^^^^^\n'
        'SyntaxError: invalid syntax\n'
    )
    result = ExecutionResult("", traceback, 1, False, traceback)
    diagnostic, = RuntimeErrorExplainer().explain(result)
    assert diagnostic.line == 1
    assert "SyntaxError" in diagnostic.message
