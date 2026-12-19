import ast

from codemind.diagnostics.models import Diagnostic, Severity


class LogicalAnalyzer(ast.NodeVisitor):
    def __init__(self) -> None:
        self.diagnostics: list[Diagnostic] = []
        self.filename: str = "main.py"

    def analyze(
        self, source: str, filename: str = "main.py"
    ) -> list[Diagnostic]:
        self.diagnostics = []
        self.filename = filename
        tree = ast.parse(source, filename=filename)
        self.visit(tree)
        return self.diagnostics

    def _block_guarantees_exit(self, body: list[ast.stmt]) -> bool:
        """بررسی می‌کند که آیا این بلاک قطعاً به return یا raise ختم می‌شود یا خیر."""
        if not body:
            return False
        for stmt in body:
            if isinstance(stmt, (ast.Return, ast.Raise)):
                return True
            if isinstance(stmt, ast.If):
                if stmt.orelse and self._block_guarantees_exit(stmt.body) and self._block_guarantees_exit(stmt.orelse):
                    return True
            if isinstance(stmt, ast.Try):
                if stmt.finalbody and self._block_guarantees_exit(stmt.finalbody):
                    return True
        return False

    @staticmethod
    def _function_has_value_return(node: ast.FunctionDef) -> bool:
        """پیدا کردن return دارای مقدار، بدون ورود به توابع تو‌در‌تو."""
        stack = list(node.body)
        while stack:
            current = stack.pop()
            if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            if isinstance(current, ast.Return) and current.value is not None:
                return True
            stack.extend(ast.iter_child_nodes(current))
        return False

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # CM007: بررسی بازگشت ناقص، بدون پیمایش تکراری AST
        has_value_return = self._function_has_value_return(node)

        if has_value_return:
            if not self._block_guarantees_exit(node.body):
                self.diagnostics.append(
                    Diagnostic(
                        rule_id="CM007",
                        severity=Severity.WARNING,
                        category="Logical",
                        message="Function returns a value in some paths, but lacks a guaranteed terminal return/raise.",
                        file=self.filename,
                        line=node.lineno,
                        column=node.col_offset + 1,
                        confidence=0.8,
                        source="LogicalAnalyzer",
                        suggestion="Ensure all execution paths explicitly return a value or raise an exception.",
                    )
                )
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        # CM002: پوشش تمام حالات تقسیم و باقیمانده بر صفر
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if isinstance(node.right, ast.Constant) and node.right.value == 0:
                self.diagnostics.append(
                    Diagnostic(
                        rule_id="CM002",
                        severity=Severity.ERROR,
                        category="Logical",
                        message="Division by zero detected.",
                        file=self.filename,
                        line=node.lineno,
                        column=node.col_offset + 1,
                        confidence=1.0,
                        source="LogicalAnalyzer",
                        suggestion="Ensure the denominator is non-zero before division or handle ZeroDivisionError.",
                    )
                )
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        # CM006: بررسی اندیس خارج از محدوده برای لیست، تاپل، رشته و بایت‌های ایستا
        sequence_length: int | None = None
        if isinstance(node.value, (ast.List, ast.Tuple)):
            sequence_length = len(node.value.elts)
        elif isinstance(node.value, ast.Constant) and isinstance(node.value.value, (str, bytes)):
            sequence_length = len(node.value.value)

        index_value: int | None = None
        if isinstance(node.slice, ast.Constant):
            value = node.slice.value
            if isinstance(value, int) and not isinstance(value, bool):
                index_value = value
        elif (
            isinstance(node.slice, ast.UnaryOp)
            and isinstance(node.slice.op, (ast.USub, ast.UAdd))
            and isinstance(node.slice.operand, ast.Constant)
            and isinstance(node.slice.operand.value, int)
            and not isinstance(node.slice.operand.value, bool)
        ):
            value = node.slice.operand.value
            index_value = -value if isinstance(node.slice.op, ast.USub) else value

        if (
            sequence_length is not None
            and index_value is not None
            and (index_value < -sequence_length or index_value >= sequence_length)
        ):
            self.diagnostics.append(
                Diagnostic(
                    rule_id="CM006",
                    severity=Severity.WARNING,
                    category="Logical",
                    message=(
                        f"Index {index_value} is out of range for a sequence "
                        f"of length {sequence_length}."
                    ),
                    file=self.filename,
                    line=node.lineno,
                    column=node.col_offset + 1,
                    confidence=1.0,
                    source="LogicalAnalyzer",
                    suggestion="Use an index within the sequence bounds.",
                )
            )
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        # CM003: مقایسه دوطرفه با None
        is_none_left = isinstance(node.left, ast.Constant) and node.left.value is None

        for op, comparator in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq)):
                is_none_right = isinstance(comparator, ast.Constant) and comparator.value is None
                if is_none_left or is_none_right:
                    self.diagnostics.append(
                        Diagnostic(
                            rule_id="CM003",
                            severity=Severity.WARNING,
                            category="Logical",
                            message="Use 'is None' or 'is not None' to compare with None.",
                            file=self.filename,
                            line=node.lineno,
                            column=node.col_offset + 1,
                            confidence=0.9,
                            source="LogicalAnalyzer",
                        )
                    )
        self.generic_visit(node)

    def _loop_has_direct_exit(self, statements: list[ast.stmt]) -> bool:
        """بررسی می‌کند آیا در این سطح از حلقه (بدون ورود به حلقه‌ها یا توابع داخلی) خروج رخ می‌دهد یا خیر."""
        stack = list(statements)
        while stack:
            stmt = stack.pop()
            if isinstance(stmt, (ast.Break, ast.Return, ast.Raise)):
                return True
            # به داخل حلقه‌ها یا توابع داخلی نرو، چون break درون آن‌ها حلقه اصلی را متوقف نمی‌کند
            if isinstance(stmt, (ast.For, ast.While, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            for child in ast.iter_child_nodes(stmt):
                if isinstance(child, ast.stmt):
                    stack.append(child)
        return False

    def visit_While(self, node: ast.While) -> None:
        # CM005: حلقه مشکوک یا بی‌نهایت
        is_constant_truthy = False
        if isinstance(node.test, ast.Constant):
            is_constant_truthy = bool(node.test.value)

        has_exit = self._loop_has_direct_exit(node.body)

        if is_constant_truthy and not has_exit:
            self.diagnostics.append(
                Diagnostic(
                    rule_id="CM005",
                    severity=Severity.WARNING,
                    category="Logical",
                    message="Potential infinite loop: constant truthy condition without exit.",
                    file=self.filename,
                    line=node.lineno,
                    column=node.col_offset + 1,
                    confidence=0.8,
                    source="LogicalAnalyzer",
                    suggestion="Add a reachable 'break', 'return', or update the loop condition.",
                )
            )
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> None:
        # CM004: شرط ثابت (شامل بولین، اعداد، رشته و None)
        if isinstance(node.test, ast.Constant):
            self.diagnostics.append(
                Diagnostic(
                    rule_id="CM004",
                    severity=Severity.WARNING,
                    category="Logical",
                    message=f"Constant condition '{node.test.value}' detected.",
                    file=self.filename,
                    line=node.lineno,
                    column=node.col_offset + 1,
                    confidence=1.0,
                    source="LogicalAnalyzer",
                )
            )
        self.generic_visit(node)
