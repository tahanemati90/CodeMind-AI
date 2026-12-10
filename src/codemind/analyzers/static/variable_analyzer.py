"""Static detection of undefined and use-before-assignment names."""

from __future__ import annotations

import ast
import builtins
from dataclasses import dataclass, field

from codemind.diagnostics.models import Diagnostic, Severity

RULE_UNDEFINED = "CM001"
BUILTIN_NAMES: frozenset[str] = frozenset(dir(builtins)) | {"__file__", "__name__", "__doc__", "__package__", "__spec__", "__loader__"}


@dataclass
class _Scope:
    """One namespace level: module, function, class, lambda or comprehension."""

    kind: str
    parent: "_Scope | None" = None
    bound: set[str] = field(default_factory=set)
    assigned: set[str] = field(default_factory=set)
    globals_declared: set[str] = field(default_factory=set)
    nonlocals_declared: set[str] = field(default_factory=set)

    def is_function_like(self) -> bool:
        return self.kind in {"function", "lambda", "comprehension"}


class _BindingCollector(ast.NodeVisitor):
    """Collect every name bound in a scope without descending into nested scopes."""

    def __init__(self) -> None:
        self.bound: set[str] = set()
        self.globals_declared: set[str] = set()
        self.nonlocals_declared: set[str] = set()

    def _add_target(self, target: ast.AST) -> None:
        for node in ast.walk(target):
            if isinstance(node, ast.Name):
                self.bound.add(node.id)

    def visit_Name(self, node: ast.Name) -> None:
        if not isinstance(node.ctx, ast.Load):
            self.bound.add(node.id)

    def visit_Global(self, node: ast.Global) -> None:
        self.globals_declared.update(node.names)

    def visit_Nonlocal(self, node: ast.Nonlocal) -> None:
        self.nonlocals_declared.update(node.names)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.bound.add(alias.asname or alias.name.split(".")[0])

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name != "*":
                self.bound.add(alias.asname or alias.name)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.bound.add(node.name)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.bound.add(node.name)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        return

    def visit_ListComp(self, node: ast.ListComp) -> None:
        return

    visit_SetComp = visit_ListComp
    visit_DictComp = visit_ListComp
    visit_GeneratorExp = visit_ListComp

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.name:
            self.bound.add(node.name)
        for stmt in node.body:
            self.visit(stmt)

    def visit_With(self, node: ast.With) -> None:
        for item in node.items:
            if item.optional_vars is not None:
                self._add_target(item.optional_vars)
        for stmt in node.body:
            self.visit(stmt)

    visit_AsyncWith = visit_With

    def visit_MatchAs(self, node: ast.MatchAs) -> None:
        if node.name:
            self.bound.add(node.name)
        if node.pattern is not None:
            self.visit(node.pattern)

    def visit_MatchStar(self, node: ast.MatchStar) -> None:
        if node.name:
            self.bound.add(node.name)

    def visit_MatchMapping(self, node: ast.MatchMapping) -> None:
        if node.rest:
            self.bound.add(node.rest)
        for pattern in node.patterns:
            self.visit(pattern)


class UndefinedVariableAnalyzer(ast.NodeVisitor):
    """Report names used before any binding exists in their lookup chain."""

    rule_id = RULE_UNDEFINED

    def __init__(self) -> None:
        self.diagnostics: list[Diagnostic] = []
        self.filename = "main.py"
        self.scope: _Scope | None = None
        self._reported: set[tuple[str, int, int]] = set()

    def analyze(self, source: str, filename: str = "main.py") -> list[Diagnostic]:
        self.diagnostics = []
        self.filename = filename
        self._reported = set()
        try:
            tree = ast.parse(source, filename=filename)
        except SyntaxError:
            return []

        self.scope = self._build_scope(tree, kind="module", parent=None)
        for stmt in tree.body:
            self.visit(stmt)
        return self.diagnostics

    def _build_scope(self, node: ast.AST, kind: str, parent: "_Scope | None") -> "_Scope":
        collector = _BindingCollector()
        if isinstance(node, ast.Module):
            for stmt in node.body:
                collector.visit(stmt)
        elif isinstance(node, ast.Lambda):
            collector.bound.update(arg.arg for arg in self._all_args(node.args))
            collector.visit(node.body)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            for generator in node.generators:
                collector.visit(generator.target)
        else:
            for stmt in getattr(node, "body", []):
                collector.visit(stmt)

        scope = _Scope(
            kind=kind,
            parent=parent,
            bound=set(collector.bound),
            globals_declared=set(collector.globals_declared),
            nonlocals_declared=set(collector.nonlocals_declared),
        )
        return scope

    @staticmethod
    def _all_args(args: ast.arguments) -> list[ast.arg]:
        result = list(args.posonlyargs) + list(args.args)
        if args.vararg:
            result.append(args.vararg)
        result.extend(args.kwonlyargs)
        if args.kwarg:
            result.append(args.kwarg)
        return result

    def _define(self, name: str) -> None:
        scope = self.scope
        if scope is None:
            return
        if name in scope.globals_declared:
            return
        if name in scope.nonlocals_declared:
            return
        scope.assigned.add(name)

    def _resolve(self, name: str) -> str:
        """Return 'ok', 'undefined' or 'unbound' for a loaded name."""
        scope = self.scope
        while scope is not None:
            if name in scope.globals_declared:
                scope = self._module_scope()
                if scope is None:
                    return "undefined"
                return "ok" if name in scope.assigned else "undefined"
            if name in scope.nonlocals_declared:
                scope = scope.parent
                continue
            if name in scope.assigned:
                return "ok"
            if scope.is_function_like() and name in scope.bound:
                return "unbound"
            scope = scope.parent
        return "undefined"

    def _module_scope(self) -> "_Scope | None":
        scope = self.scope
        while scope is not None and scope.parent is not None:
            scope = scope.parent
        return scope

    def _report(self, node: ast.Name, kind: str) -> None:
        key = (node.id, node.lineno, node.col_offset)
        if key in self._reported:
            return
        self._reported.add(key)
        if kind == "unbound":
            message = f"متغیر «{node.id}» در این تابع پیش از مقداردهی استفاده شده است."
            suggestion = f"«{node.id}» در ادامهٔ تابع مقدار می‌گیرد؛ مقداردهی را به قبل از این خط منتقل کنید یا مقدار پیش‌فرض تعیین کنید."
        else:
            message = f"متغیر «{node.id}» تعریف‌نشده است."
            suggestion = f"پیش از این خط، برای «{node.id}» مقدار تعیین کنید یا import کنید."
        self.diagnostics.append(
            Diagnostic(
                rule_id=RULE_UNDEFINED,
                severity=Severity.ERROR,
                category="scope",
                message=message,
                file=self.filename,
                line=node.lineno,
                column=node.col_offset + 1,
                confidence=0.95 if kind == "undefined" else 0.9,
                source="UndefinedVariableAnalyzer",
                suggestion=suggestion,
            )
        )

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        parent = self.scope
        for dec in node.decorator_list:
            self.visit(dec)
        for default in list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]:
            self.visit(default)
        if node.returns is not None:
            self.visit(node.returns)

        self._define(node.name)
        self.scope = self._build_scope(node, kind="function", parent=parent)
        for arg in self._all_args(node.args):
            if arg.annotation is not None:
                self.visit(arg.annotation)
            self._define(arg.arg)
        for stmt in node.body:
            self.visit(stmt)
        self.scope = parent

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        parent = self.scope
        for default in list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]:
            self.visit(default)
        self.scope = self._build_scope(node, kind="lambda", parent=parent)
        for arg in self._all_args(node.args):
            self._define(arg.arg)
        self.visit(node.body)
        self.scope = parent

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        parent = self.scope
        for dec in node.decorator_list:
            self.visit(dec)
        for base in node.bases:
            self.visit(base)
        for keyword in node.keywords:
            self.visit(keyword.value)
        self.scope = self._build_scope(node, kind="class", parent=parent)
        for stmt in node.body:
            self.visit(stmt)
        self.scope = parent

    def _visit_comprehension(self, node: ast.AST) -> None:
        parent = self.scope
        generators = node.generators  # type: ignore[attr-defined]
        self.visit(generators[0].iter)
        self.scope = self._build_scope(node, kind="comprehension", parent=parent)
        for index, generator in enumerate(generators):
            if index > 0:
                self.visit(generator.iter)
            self._bind_target(generator.target)
            for condition in generator.ifs:
                self.visit(condition)
        if isinstance(node, ast.DictComp):
            self.visit(node.key)
            self.visit(node.value)
        else:
            self.visit(node.elt)  # type: ignore[attr-defined]
        self.scope = parent

    def visit_ListComp(self, node: ast.ListComp) -> None:
        self._visit_comprehension(node)

    visit_SetComp = visit_ListComp
    visit_DictComp = visit_ListComp
    visit_GeneratorExp = visit_ListComp

    def _bind_target(self, target: ast.AST) -> None:
        for node in ast.walk(target):
            if isinstance(node, ast.Name):
                self._define(node.id)

    def visit_Name(self, node: ast.Name) -> None:
        if not isinstance(node.ctx, ast.Load):
            self._define(node.id)
            return
        if node.id in BUILTIN_NAMES:
            return
        status = self._resolve(node.id)
        if status != "ok":
            self._report(node, status)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self._define(alias.asname or alias.name.split(".")[0])

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name != "*":
                self._define(alias.asname or alias.name)

    def visit_Global(self, node: ast.Global) -> None:
        return

    def visit_Nonlocal(self, node: ast.Nonlocal) -> None:
        return

    def visit_Assign(self, node: ast.Assign) -> None:
        self.visit(node.value)
        for target in node.targets:
            self._visit_target(target)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self.visit(node.value)
        if node.annotation is not None:
            self.visit(node.annotation)
        self._visit_target(node.target)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        if isinstance(node.target, ast.Name):
            status = self._resolve(node.target.id)
            if status != "ok" and node.target.id not in BUILTIN_NAMES:
                self._report(node.target, status)
        else:
            self.visit(node.target)
        self.visit(node.value)
        self._visit_target(node.target)

    def _visit_target(self, target: ast.AST) -> None:
        if isinstance(target, ast.Name):
            self._define(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                self._visit_target(element)
        elif isinstance(target, ast.Starred):
            self._visit_target(target.value)
        elif isinstance(target, ast.Attribute):
            self.visit(target.value)
        elif isinstance(target, ast.Subscript):
            self.visit(target.value)
            self.visit(target.slice)

    def visit_For(self, node: ast.For) -> None:
        self.visit(node.iter)
        self._visit_target(node.target)
        for stmt in node.body:
            self.visit(stmt)
        for stmt in node.orelse:
            self.visit(stmt)

    visit_AsyncFor = visit_For

    def visit_With(self, node: ast.With) -> None:
        for item in node.items:
            self.visit(item.context_expr)
            if item.optional_vars is not None:
                self._visit_target(item.optional_vars)
        for stmt in node.body:
            self.visit(stmt)

    visit_AsyncWith = visit_With

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is not None:
            self.visit(node.type)
        if node.name:
            self._define(node.name)
        for stmt in node.body:
            self.visit(stmt)

    def visit_MatchAs(self, node: ast.MatchAs) -> None:
        if node.pattern is not None:
            self.visit(node.pattern)
        if node.name:
            self._define(node.name)

    def visit_MatchStar(self, node: ast.MatchStar) -> None:
        if node.name:
            self._define(node.name)

    def visit_MatchMapping(self, node: ast.MatchMapping) -> None:
        for pattern in node.patterns:
            self.visit(pattern)
        if node.rest:
            self._define(node.rest)

    def visit_MatchValue(self, node: ast.MatchValue) -> None:
        self.visit(node.value)
