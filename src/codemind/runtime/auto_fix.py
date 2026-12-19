# src/codemind/runtime/auto_fix.py
from __future__ import annotations

import re
from dataclasses import dataclass

BLOCK_KEYWORDS = (
    'if', 'elif', 'else', 'while', 'for',
    'def', 'class', 'try', 'except', 'finally', 'with'
)

@dataclass(frozen=True, slots=True)
class FixResult:
    applied: bool
    original_source: str
    fixed_source: str
    rule_id: str | None = None
    description: str | None = None

class AutoFixEngine:
    def attempt_fix(self, source: str) -> FixResult:
        # 1. اگر کد از قبل سالم است نیازی به اصلاح نیست
        try:
            compile(source, '<codemind_probe>', 'exec')
            return FixResult(
                applied=False,
                original_source=source,
                fixed_source=source,
                rule_id=None,
                description='کد بدون خطای گرامری است و نیازی به اصلاح ندارد.',
            )
        except SyntaxError:
            pass

        lines = source.splitlines(keepends=True)
        for idx, line in enumerate(lines):
            stripped = line.rstrip('\r\n')
            head = stripped.rstrip(' \t')
            if head.endswith(':'):
                continue

            leading_removed = head.lstrip(' \t')
            matched_kw = None
            for kw in BLOCK_KEYWORDS:
                if leading_removed == kw or leading_removed.startswith(kw + ' '):
                    matched_kw = kw
                    break

            if not matched_kw:
                continue

            # افزودن دو نقطه در انتهای عبارت
            nl = line[len(stripped):] if len(line) > len(stripped) else '\n'
            candidate_lines = list(lines)
            candidate_lines[idx] = head + ':' + nl
            candidate = ''.join(candidate_lines)

            try:
                compile(candidate, '<codemind_fix>', 'exec')
                rule = 'FIX_IF_COLON' if matched_kw == 'if' else 'FIX_BLOCK_COLON'
                desc = f'افزودن دو‌نقطه (:) در انتهای ساختار {matched_kw}'
                return FixResult(
                    applied=True,
                    original_source=source,
                    fixed_source=candidate,
                    rule_id=rule,
                    description=desc,
                )
            except Exception:
                continue

        return FixResult(
            applied=False,
            original_source=source,
            fixed_source=source,
            rule_id=None,
            description='قاعدهٔ اصلاح خودکار منطبقی یافت نشد.',
        )
