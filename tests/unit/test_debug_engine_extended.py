import math

import pytest

from codemind.runtime.debug_engine import DebugEngine


def test_captures_stdout_and_stderr_separately() -> None:
    result = DebugEngine().execute(
        'import sys\nprint("hello")\nprint("warning", file=sys.stderr)\n'
    )
    assert result.stdout == "hello\n"
    assert result.stderr == "warning\n"
    assert result.exit_code == 0
    assert result.traceback is None
    assert not result.timed_out


def test_preserves_unicode_output() -> None:
    result = DebugEngine().execute('print("سلام طاها")')
    assert result.stdout == "سلام طاها\n"
    assert result.exit_code == 0


def test_nonzero_exit_without_traceback() -> None:
    result = DebugEngine().execute(
        'import sys\nprint("stopped", file=sys.stderr)\nsys.exit(2)\n'
    )
    assert result.exit_code == 2
    assert result.stderr == "stopped\n"
    assert result.traceback is None
    assert not result.timed_out


def test_runtime_traceback_excludes_earlier_stderr() -> None:
    result = DebugEngine().execute(
        'import sys\nprint("before", file=sys.stderr)\n1 / 0\n'
    )
    assert result.exit_code != 0
    assert result.stderr.startswith("before\n")
    assert result.traceback is not None
    assert result.traceback.startswith("Traceback (most recent call last):")
    assert "ZeroDivisionError" in result.traceback
    assert "line 3" in result.traceback


def test_syntax_error_is_reported() -> None:
    result = DebugEngine().execute('if True print("broken")')
    assert result.exit_code != 0
    assert result.traceback is not None
    assert "SyntaxError" in result.traceback


def test_timeout_preserves_output() -> None:
    result = DebugEngine(timeout_seconds=2.0).execute(
        'import sys\n'
        'print("started")\n'
        'print("waiting", file=sys.stderr)\n'
        'while True: pass\n'
    )
    assert result.timed_out
    assert result.exit_code == -1
    assert result.stdout == "started\n"
    assert result.stderr == "waiting\n"
    assert result.traceback is None


def test_input_gets_eof_instead_of_waiting() -> None:
    result = DebugEngine().execute('input("Name: ")')
    assert not result.timed_out
    assert result.exit_code != 0
    assert "EOFError" in result.stderr


def test_code_runs_in_temporary_working_directory(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = DebugEngine().execute(
        'from pathlib import Path\n'
        'Path("child-output.txt").write_text("created", encoding="utf-8")\n'
        'print(Path("child-output.txt").read_text(encoding="utf-8"))\n'
    )
    assert result.exit_code == 0
    assert result.stdout == "created\n"
    assert not (tmp_path / "child-output.txt").exists()


def test_engine_recovers_after_timeout() -> None:
    engine = DebugEngine(timeout_seconds=1.0)
    first = engine.execute("while True: pass")
    second = engine.execute('print("recovered")')
    assert first.timed_out
    assert second.exit_code == 0
    assert second.stdout == "recovered\n"


@pytest.mark.parametrize("timeout", [0, -1, math.inf, -math.inf, math.nan])
def test_rejects_invalid_timeout(timeout: float) -> None:
    with pytest.raises(ValueError, match="timeout_seconds"):
        DebugEngine(timeout_seconds=timeout)
