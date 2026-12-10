from __future__ import annotations

import ast
from codemind.runtime.auto_fix import AutoFixEngine, FixResult
from codemind.analyzers.static import UndefinedVariableAnalyzer, UnusedImportAnalyzer
from codemind.analyzers.static.logical_analyzer import LogicalAnalyzer
from codemind.analyzers.static.syntax_analyzer import SyntaxAnalyzer
from codemind.diagnostics import Diagnostic
from codemind.diagnostics.models import Severity
from codemind.diagnostics.models import ExecutionResult
from codemind.runtime.debug_engine import DebugEngine
from codemind.runtime.error_explainer import RuntimeErrorExplainer


class AnalysisEngine:
    """موتور اصلی برای اجرای تمام تحلیلگرهای ثبت‌شده."""

    def __init__(self) -> None:
        self.syntax_analyzer = SyntaxAnalyzer()
        self.analyzers = [
            UndefinedVariableAnalyzer(),
            LogicalAnalyzer(),
            UnusedImportAnalyzer(),
        ]

    def analyze_source(self, source: str, filename: str = "main.py") -> list[Diagnostic]:
        all_diagnostics: list[Diagnostic] = []

        # ابتدا بررسی خطای سینتکسی
        syntax_diags = self.syntax_analyzer.analyze(source, filename)
        if syntax_diags:
            return syntax_diags

        for analyzer in self.analyzers:
            all_diagnostics.extend(analyzer.analyze(source, filename))

        return sorted(all_diagnostics, key=lambda d: (d.line or 0, d.column or 0))

    def run_source(
        self,
        source: str,
        filename: str = "main.py",
        *,
        timeout_seconds: float = 5.0,
    ) -> tuple[ExecutionResult, list[Diagnostic]]:
        """Run source code and return its execution result and diagnostics."""
        result = DebugEngine(timeout_seconds=timeout_seconds).execute(source)
        diagnostics = RuntimeErrorExplainer().explain(result, filename)
        return result, diagnostics

    def fix_and_verify(
        self,
        source: str,
        filename: str = "main.py",
        *,
        timeout_seconds: float = 5.0,
    ) -> tuple[FixResult, ExecutionResult, list[Diagnostic]]:
        """اصلاح خودکار کد و اجرای مجدد تست‌ها روی نسخهٔ اصلاح‌شده."""
        fix_result = AutoFixEngine().attempt_fix(source)
        code_to_run = fix_result.fixed_source if fix_result.applied else source
        exec_result, diagnostics = self.run_source(
            code_to_run, filename=filename, timeout_seconds=timeout_seconds
        )
        return fix_result, exec_result, diagnostics
