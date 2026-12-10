import math
import subprocess
import sys
import tempfile
from pathlib import Path

from codemind.diagnostics.models import ExecutionResult


def _as_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _extract_traceback(stderr: str) -> str | None:
    """Extract standard Python traceback or syntax-error output."""
    lines = stderr.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.startswith("Traceback (most recent call last):"):
            return "".join(lines[index:])
        if line.startswith('  File "'):
            return "".join(lines[index:])
    return None


class DebugEngine:
    """Run Python in a child process with a temporary working directory.

    This controls execution; it is not a security sandbox.
    """

    def __init__(self, timeout_seconds: float = 5.0) -> None:
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be finite and greater than zero")
        self.timeout_seconds = timeout_seconds

    def execute(self, source_code: str) -> ExecutionResult:
        with tempfile.TemporaryDirectory(prefix="codemind-run-") as directory:
            script = Path(directory) / "main.py"
            script.write_text(source_code, encoding="utf-8")

            try:
                process = subprocess.run(
                    [sys.executable, "-I", "-X", "utf8", "-u", str(script)],
                    cwd=directory,
                    input="",
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self.timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                return ExecutionResult(
                    stdout=_as_text(exc.stdout),
                    stderr=_as_text(exc.stderr),
                    exit_code=-1,
                    timed_out=True,
                    traceback=None,
                )

            return ExecutionResult(
                stdout=process.stdout,
                stderr=process.stderr,
                exit_code=process.returncode,
                timed_out=False,
                traceback=(
                    _extract_traceback(process.stderr)
                    if process.returncode != 0
                    else None
                ),
            )
