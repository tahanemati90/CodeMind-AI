from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
import tokenize

from codemind.engine import AnalysisEngine
from models.finding import Finding


class CoreAnalysisService:
    """Analyze Python source files and return findings for the dashboard."""

    SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "build", "dist"}

    def analyze(
        self,
        project_path: str,
        progress_callback: Callable[[int], None] | None = None,
    ) -> list[Finding]:
        root = Path(project_path).expanduser().resolve(strict=True)
        if root.is_file():
            if root.suffix.lower() != ".py":
                raise ValueError(f"Not a Python source file: {root}")
            files = [root]
        elif root.is_dir():
            files = sorted(self._python_files(root))
        else:
            raise FileNotFoundError(f"Path does not exist: {root}")
        engine = AnalysisEngine()
        findings: list[Finding] = []
        last_progress = 0

        for index, path in enumerate(files, start=1):
            relative_path = path.relative_to(root).as_posix()
            try:
                with tokenize.open(path) as source_file:
                    source = source_file.read()
            except (OSError, SyntaxError, UnicodeError) as exc:
                raise ValueError(f"Cannot read {relative_path}: {exc}") from exc

            for diagnostic in engine.analyze_source(source, filename=relative_path):
                finding = Finding(**diagnostic.to_dict())
                finding.validate()
                findings.append(finding)

            progress = index * 100 // len(files)
            if progress_callback is not None and progress != last_progress:
                progress_callback(progress)
                last_progress = progress

        if progress_callback is not None and not files:
            progress_callback(100)
        return findings

    def analyze_source(
        self,
        source: str,
        filename: str = "<snippet>",
    ) -> list[Finding]:
        """Analyze a snippet string directly without touching disk."""
        engine = AnalysisEngine()
        findings: list[Finding] = []
        for diagnostic in engine.analyze_source(source, filename=filename):
            finding = Finding(**diagnostic.to_dict())
            finding.validate()
            findings.append(finding)
        return findings

    @classmethod
    def _python_files(cls, root: Path):
        def raise_walk_error(exc: OSError) -> None:
            raise exc

        for folder, dirs, names in os.walk(root, onerror=raise_walk_error):
            dirs[:] = [name for name in dirs if name not in cls.SKIP_DIRS]
            for name in names:
                path = Path(folder) / name
                if path.suffix == ".py" and not path.is_symlink() and path.is_file():
                    yield path
