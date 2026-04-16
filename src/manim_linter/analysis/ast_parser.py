from __future__ import annotations

import ast
from dataclasses import dataclass, field


def safe_literal_eval(node: ast.AST) -> object | None:
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


@dataclass(slots=True)
class ImportBinding:
    local_name: str
    module: str
    symbol: str | None = None


@dataclass(slots=True)
class CallSite:
    callee_repr: str
    callee_name: str | None
    owner_name: str | None
    keyword_names: list[str]
    positional_count: int
    lineno: int
    col_offset: int
    node: ast.Call
    keyword_nodes: list[ast.keyword] = field(default_factory=list)
    enclosing_class_name: str | None = None
    enclosing_function_name: str | None = None
    method_has_self_param: bool = False


@dataclass(slots=True)
class AssignmentSite:
    target_name: str
    value: ast.AST
    lineno: int
    col_offset: int
    enclosing_class_name: str | None = None
    enclosing_function_name: str | None = None


@dataclass(slots=True)
class PlayCall:
    lineno: int
    col_offset: int
    animation_nodes: list[ast.AST]


@dataclass(slots=True)
class ParsedModule:
    tree: ast.Module
    imports: list[ImportBinding] = field(default_factory=list)
    calls: list[CallSite] = field(default_factory=list)
    assignments: list[AssignmentSite] = field(default_factory=list)
    play_calls: list[PlayCall] = field(default_factory=list)


def _flatten_name(node: ast.AST) -> tuple[str, str | None, str | None]:
    if isinstance(node, ast.Name):
        return node.id, node.id, None
    if isinstance(node, ast.Attribute):
        parts: list[str] = []
        cur: ast.AST = node
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        parts.reverse()
        text = ".".join(parts)
        owner = parts[0] if parts else None
        callee = parts[-1] if parts else None
        return text, callee, owner
    return ast.unparse(node), None, None


class _Collector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.imports: list[ImportBinding] = []
        self.calls: list[CallSite] = []
        self.assignments: list[AssignmentSite] = []
        self.play_calls: list[PlayCall] = []
        self._class_stack: list[str] = []
        self._func_stack: list[tuple[str, bool]] = []

    def _scope_class(self) -> str | None:
        return self._class_stack[-1] if self._class_stack else None

    def _scope_func(self) -> tuple[str | None, bool]:
        if not self._func_stack:
            return None, False
        name, has_self = self._func_stack[-1]
        return name, has_self

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._class_stack.append(node.name)
        self.generic_visit(node)
        self._class_stack.pop()

    def _visit_function_like(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        has_self = bool(node.args.args and node.args.args[0].arg == "self")
        self._func_stack.append((node.name, has_self))
        self.generic_visit(node)
        self._func_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function_like(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function_like(node)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            local_name = alias.asname or alias.name.split(".")[0]
            self.imports.append(ImportBinding(local_name=local_name, module=alias.name))
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        for alias in node.names:
            if alias.name == "*":
                self.imports.append(ImportBinding(local_name="*", module=module, symbol="*"))
            else:
                self.imports.append(
                    ImportBinding(local_name=alias.asname or alias.name, module=module, symbol=alias.name)
                )
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        if node.targets:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                fn_name, _ = self._scope_func()
                self.assignments.append(
                    AssignmentSite(
                        target_name=target.id,
                        value=node.value,
                        lineno=node.lineno,
                        col_offset=node.col_offset,
                        enclosing_class_name=self._scope_class(),
                        enclosing_function_name=fn_name,
                    )
                )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        callee_repr, callee_name, owner_name = _flatten_name(node.func)
        keyword_names = [kw.arg for kw in node.keywords if kw.arg is not None]
        keyword_nodes = [kw for kw in node.keywords if kw.arg is not None]
        positional_count = len(node.args)
        fn_name, has_self = self._scope_func()
        self.calls.append(
            CallSite(
                callee_repr=callee_repr,
                callee_name=callee_name,
                owner_name=owner_name,
                keyword_names=keyword_names,
                positional_count=positional_count,
                lineno=node.lineno,
                col_offset=node.col_offset,
                node=node,
                keyword_nodes=keyword_nodes,
                enclosing_class_name=self._scope_class(),
                enclosing_function_name=fn_name,
                method_has_self_param=has_self,
            )
        )
        if callee_name == "play" and node.args:
            self.play_calls.append(
                PlayCall(
                    lineno=node.lineno,
                    col_offset=node.col_offset,
                    animation_nodes=list(node.args),
                )
            )
        self.generic_visit(node)


def parse_source(source: str) -> ParsedModule:
    tree = ast.parse(source)
    collector = _Collector()
    collector.visit(tree)
    return ParsedModule(
        tree=tree,
        imports=collector.imports,
        calls=collector.calls,
        assignments=collector.assignments,
        play_calls=collector.play_calls,
    )
