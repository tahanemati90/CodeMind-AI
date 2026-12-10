from __future__ import annotations

import ast
from codemind.diagnostics import Diagnostic
from codemind.diagnostics.models import Severity

class SyntaxAnalyzer:
    """تحلیل خطاهای نحوی و سینتکسی (SyntaxError) برای کدهای نامعتبر."""

    def analyze(self, source: str, filename: str = "main.py") -> list[Diagnostic]:
        diagnostics: list[Diagnostic] = []
        try:
            ast.parse(source, filename=filename)
        except SyntaxError as e:
            msg = e.msg or "Invalid syntax"
            line = e.lineno or 1
            col = e.offset or 1
            text = e.text.strip() if e.text else ""
            
            description = f"خطای سینتکسی (SyntaxError): {msg}"
            if text:
                description += f" در خطِ ({text})"

            diagnostics.append(
                Diagnostic(
                    rule_id="SYNTAX_ERROR",
                    severity=Severity.ERROR,
                    category="syntax",
                    message=description,
                    file=filename,
                    line=line,
                    column=col,
                    confidence=1.0,
                    source="syntax_analyzer",
                    suggestion="لطفاً ساختار دستورات، پرانتزها و تورفتگی‌ها را بررسی کنید.",
                )
            )
        return diagnostics
