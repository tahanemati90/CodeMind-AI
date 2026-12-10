import re

from codemind.diagnostics.models import Diagnostic, ExecutionResult, Severity


_HINTS = {
    "ZeroDivisionError": (
        "تقسیم یا محاسبهٔ باقی‌مانده با مقسوم‌علیه صفر انجام شده است.",
        "پیش از تقسیم یا محاسبهٔ باقی‌مانده، صفر نبودن مقسوم‌علیه را بررسی کن.",
    ),
    "NameError": (
        "نامی در زمان اجرا استفاده شده که تعریف نشده است.",
        "املای نام و تعریف آن پیش از استفاده را بررسی کن.",
    ),
    "TypeError": (
        "نوع داده یا آرگومان‌های ارسال‌شده با عملیات سازگار نیستند.",
        "نوع مقدارها و تعداد و نام آرگومان‌های تابع را بررسی کن.",
    ),
    "IndexError": (
        "اندیس مورد استفاده خارج از محدودهٔ دنباله است.",
        "اندیس و طول دنباله را بررسی کن؛ دنباله ممکن است خالی باشد.",
    ),
    "KeyError": (
        "کلید درخواستی در نگاشت، مانند دیکشنری، وجود ندارد.",
        "وجود کلید را بررسی کن یا در صورت مناسب بودن از get استفاده کن.",
    ),
    "ValueError": (
        "مقدار ورودی برای این عملیات پذیرفته نیست.",
        "مقدار و قالب ورودی را پیش از انجام عملیات اعتبارسنجی کن.",
    ),
    "SyntaxError": (
        "ساختار نحوی کد معتبر نیست.",
        "خط مشخص‌شده و خط قبل از آن را از نظر پرانتز، کوتیشن و دونقطه بررسی کن.",
    ),
    "IndentationError": (
        "تورفتگی خط‌ها با ساختار بلوک‌های پایتون سازگار نیست.",
        "تورفتگی بلوک‌ها را یکدست کن و از ترکیب tab و space پرهیز کن.",
    ),
    "TabError": (
        "ترکیب ناسازگار tab و space در تورفتگی وجود دارد.",
        "تورفتگی بلوک مربوط را با فاصله‌های یکدست بازنویسی کن.",
    ),
    "EOFError": (
        "کد درخواست ورودی کرده، اما ورودی دیگری در دسترس نیست.",
        "برای اجرای خودکار، ورودی را از پیش فراهم کن یا پایان ورودی را مدیریت کن.",
    ),
}


class RuntimeErrorExplainer:
    """Explain execution failures without changing the source code."""

    def explain(
        self, result: ExecutionResult, filename: str = "main.py"
    ) -> list[Diagnostic]:
        if result.timed_out:
            return [self._diagnostic(
                "CMR001", filename, None,
                "اجرای برنامه از زمان مجاز عبور کرد و متوقف شد.",
                "شرط پایان حلقه‌ها، انتظار برای منابع و حجم پردازش را بررسی کن.",
            )]

        if result.exit_code == 0:
            return []

        if not result.traceback:
            return [self._diagnostic(
                "CMR003", filename, None,
                f"برنامه با کد خروج {result.exit_code} پایان یافت؛ traceback موجود نیست.",
                "خروجی stderr و فراخوانی‌های خروج مانند sys.exit را بررسی کن.",
            )]

        text = result.traceback
        exception_name = None
        for line in reversed(text.splitlines()):
            match = re.fullmatch(r"([A-Za-z_]\w*)(?::.*)?", line)
            if match:
                exception_name = match.group(1)
                break

        # Last frame is the closest available location to the failure.
        frames = re.findall(r'^  File "[^"]+", line (\d+)', text, re.MULTILINE)
        line_number = int(frames[-1]) if frames else None

        message, suggestion = _HINTS.get(exception_name, (
            "اجرای برنامه با یک استثنا متوقف شد.",
            "متن استثنا و آخرین محل ثبت‌شده در traceback را بررسی کن.",
        ))
        if exception_name:
            message = f"{exception_name}: {message}"

        # A frame can belong to an imported module, not the submitted file.
        frame_locations = re.findall(
            r'^  File "([^\"]+)", line (\d+)', text, re.MULTILINE
        )
        location_file = filename
        if frame_locations:
            frame_file, frame_line = frame_locations[-1]
            normalized = frame_file.replace("\\", "/")
            if normalized.rsplit("/", 1)[-1] == "main.py":
                location_file = filename
            else:
                location_file = frame_file
            line_number = int(frame_line)

        return [self._diagnostic(
            "CMR002", location_file, line_number, message, suggestion
        )]

    @staticmethod
    def _diagnostic(
        rule_id: str, filename: str, line: int | None,
        message: str, suggestion: str,
    ) -> Diagnostic:
        return Diagnostic(
            rule_id=rule_id,
            severity=Severity.ERROR,
            category="runtime",
            message=message,
            file=filename,
            line=line,
            column=None,
            confidence=1.0,
            source="runtime_explainer",
            suggestion=suggestion,
        )
