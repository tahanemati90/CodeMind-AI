from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FixResult:
    applied: bool
    original_source: str
    fixed_source: str
    rule_id: str | None = None
    description: str | None = None


class AutoFixEngine:
    """اصلاح خودکار و محافظه‌کارانه برای خطاهای ساده و قطعی."""

    def attempt_fix(self, source: str) -> FixResult:
        try:
            compile(source, "<codemind>", "exec")
            return FixResult(applied=False, original_source=source, fixed_source=source)
        except SyntaxError as exc:
            if exc.msg and "expected ':'" in exc.msg and exc.lineno is not None:
                fixed = self._fix_missing_colon_if(source, exc.lineno)
                if fixed is not None:
                    return FixResult(
                        applied=True,
                        original_source=source,
                        fixed_source=fixed,
                        rule_id="FIX_IF_COLON",
                        description="افزودن دونقطه (:) جاافتاده در انتهای عبارت شرطی if",
                    )

        return FixResult(applied=False, original_source=source, fixed_source=source)

    @staticmethod
    def _fix_missing_colon_if(source: str, lineno: int) -> str | None:
        lines = source.splitlines(keepends=True)
        if not (1 <= lineno <= len(lines)):
            return None

        idx = lineno - 1
        line = lines[idx]
        stripped = line.rstrip("\r\n")
        head = stripped.rstrip(" \t")

        # فقط روی خطوط if ساده بدون کامنت کار می‌کنیم تا تغییری اشتباه اعمال نشود
        leading_removed = head.lstrip(" \t")
        if not (leading_removed.startswith("if ") or leading_removed.startswith("if\t")):
            return None
        if "#" in head:
            return None

        # دونقطه قبل از فاصله یا کاراکترهای پایانی خط اضافه می‌شود
        suffix = line[len(head):]
        fixed_line = head + ":" + suffix
        lines[idx] = fixed_line
        candidate = "".join(lines)

        try:
            compile(candidate, "<codemind>", "exec")
            return candidate
        except Exception:
            return None
