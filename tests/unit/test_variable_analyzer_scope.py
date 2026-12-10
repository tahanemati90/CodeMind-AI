from codemind.analyzers.static.variable_analyzer import UndefinedVariableAnalyzer


def _analyze(source: str, filename: str = "main.py"):
    return UndefinedVariableAnalyzer().analyze(source, filename)


def test_passes_filename_into_diagnostics() -> None:
    diagnostics = _analyze("print(x)\n", "app/main.py")
    assert len(diagnostics) == 1
    assert diagnostics[0].file == "app/main.py"


def test_returns_empty_on_syntax_error() -> None:
    assert _analyze("def broken(:\n    pass\n") == []


def test_function_arguments_are_bound() -> None:
    source = "def add(a, b=1, *rest, key=None, **extra):\n    return a + b + key\n"
    assert _analyze(source) == []


def test_use_before_assignment_inside_function() -> None:
    source = "def f():\n    total = count + 1\n    count = 0\n    return total\n"
    diagnostics = _analyze(source)
    assert len(diagnostics) == 1
    assert "count" in diagnostics[0].message


def test_global_declaration_uses_module_binding() -> None:
    source = "counter = 0\ndef bump():\n    global counter\n    counter = counter + 1\n"
    assert _analyze(source) == []


def test_nonlocal_declaration_uses_enclosing_binding() -> None:
    source = (
        "def outer():\n"
        "    value = 0\n"
        "    def inner():\n"
        "        nonlocal value\n"
        "        value = value + 1\n"
        "    inner()\n"
    )
    assert _analyze(source) == []


def test_imports_bind_names() -> None:
    source = "import os\nfrom pathlib import Path\nprint(os.sep, Path('.'))\n"
    assert _analyze(source) == []


def test_import_alias_binds_alias_not_original() -> None:
    source = "import numpy as np\nprint(numpy)\n"
    diagnostics = _analyze(source)
    assert len(diagnostics) == 1
    assert "numpy" in diagnostics[0].message


def test_tuple_and_starred_unpacking_bind_names() -> None:
    source = "first, *rest = [1, 2, 3]\nprint(first, rest)\n"
    assert _analyze(source) == []


def test_for_loop_target_is_bound_inside_body() -> None:
    source = "for item in range(3):\n    print(item)\n"
    assert _analyze(source) == []


def test_with_statement_binds_target() -> None:
    source = "with open('file.txt') as handle:\n    print(handle)\n"
    assert _analyze(source) == []


def test_except_handler_binds_error_name() -> None:
    source = "try:\n    pass\nexcept ValueError as error:\n    print(error)\n"
    assert _analyze(source) == []


def test_lambda_parameters_are_bound() -> None:
    source = "square = lambda value: value * value\nprint(square(2))\n"
    assert _analyze(source) == []


def test_comprehension_variable_does_not_leak() -> None:
    source = "squares = [number * number for number in range(3)]\nprint(number)\n"
    diagnostics = _analyze(source)
    assert len(diagnostics) == 1
    assert "number" in diagnostics[0].message


def test_class_body_and_methods() -> None:
    source = (
        "class Point:\n"
        "    scale = 2\n"
        "    def __init__(self, x):\n"
        "        self.x = x * scale\n"
    )
    assert _analyze(source) == []


def test_reports_each_undefined_name_once_per_location() -> None:
    source = "print(missing)\nprint(missing)\n"
    diagnostics = _analyze(source)
    assert len(diagnostics) == 2
    assert {d.line for d in diagnostics} == {1, 2}


def test_augmented_assignment_on_undefined_name() -> None:
    source = "total += 1\n"
    diagnostics = _analyze(source)
    assert len(diagnostics) == 1
    assert "total" in diagnostics[0].message


def test_dunder_names_are_allowed() -> None:
    source = "print(__name__, __file__)\n"
    assert _analyze(source) == []
