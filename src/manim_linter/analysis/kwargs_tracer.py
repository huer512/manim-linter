"""Trace **kwargs forwarding chains to collect accepted keyword parameters."""

from __future__ import annotations

import ast
import inspect
import textwrap
from functools import lru_cache

from manim_linter.manim_api.introspection import (
    get_signature,
    get_source_code,
    resolve_runtime_object,
)

MAX_DEPTH = 8


@lru_cache(maxsize=512)
def collect_accepted_keywords(qualified_name: str, _depth: int = 0) -> set[str] | None:
    """Return the set of keyword names accepted by *qualified_name*.

    Recursively follows ``**kwargs`` forwarding up to *MAX_DEPTH* levels.
    Returns ``None`` when the analysis is inconclusive (dynamic usage, depth
    exceeded, source unavailable, etc.).
    """
    if _depth >= MAX_DEPTH:
        return None

    sig = get_signature(qualified_name)
    if sig is None:
        return None

    params = sig.parameters
    explicit_keywords: set[str] = set()
    has_var_keyword = False

    for name, p in params.items():
        if p.kind == p.VAR_KEYWORD:
            has_var_keyword = True
            continue
        if p.kind == p.VAR_POSITIONAL:
            continue
        if name == "self" or name == "cls":
            continue
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY):
            explicit_keywords.add(name)

    if not has_var_keyword:
        return explicit_keywords

    forwarded = _trace_kwargs_forwarding(qualified_name)
    if forwarded is None:
        return None

    merged = set(explicit_keywords)
    for target_qn in forwarded:
        downstream = collect_accepted_keywords(target_qn, _depth + 1)
        if downstream is None:
            return None
        merged |= downstream
    return merged


def _trace_kwargs_forwarding(qualified_name: str) -> list[str] | None:
    """Identify downstream callees that receive ``**kwargs`` from *qualified_name*.

    Returns a list of qualified names the kwargs are forwarded to, or ``None``
    if the forwarding cannot be determined statically.
    """
    source = get_source_code(qualified_name)
    if source is None:
        return None

    try:
        tree = ast.parse(textwrap.dedent(source))
    except SyntaxError:
        return None

    func_node = _find_function_node(tree)
    if func_node is None:
        return None

    kwargs_param_name = _find_var_keyword_name(func_node)
    if kwargs_param_name is None:
        return None

    # When qualified_name is a class (e.g. "manim.Circle"), the function node
    # is __init__; the effective caller for super() resolution is the class itself.
    effective_caller = qualified_name
    obj = resolve_runtime_object(qualified_name)
    if obj is not None and inspect.isclass(obj) and func_node.name == "__init__":
        effective_caller = f"{qualified_name}.__init__"

    targets: list[str] = []
    for node in ast.walk(func_node):
        if not isinstance(node, ast.Call):
            continue
        for kw in node.keywords:
            if kw.arg is not None:
                continue
            if isinstance(kw.value, ast.Name) and kw.value.id == kwargs_param_name:
                target_qn = _resolve_call_target(node, effective_caller)
                if target_qn is not None:
                    targets.append(target_qn)
                else:
                    return None

    if not targets:
        return None
    return targets


def _find_function_node(tree: ast.Module) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    return None


def _find_var_keyword_name(func: ast.FunctionDef | ast.AsyncFunctionDef) -> str | None:
    if func.args.kwarg is not None:
        return func.args.kwarg.arg
    return None


def _resolve_call_target(call: ast.Call, caller_qn: str) -> str | None:
    """Best-effort resolution of a call node inside a function body.

    Handles common patterns:
    - ``super().__init__(**kwargs)`` -> parent class ``__init__``
    - ``SomeClass.__init__(self, **kwargs)`` -> explicit super call
    """
    func = call.func

    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Call):
        if isinstance(func.value.func, ast.Name) and func.value.func.id == "super":
            parts = caller_qn.rsplit(".", 2)
            if len(parts) >= 2:
                class_qn = ".".join(parts[:-1])
                obj = resolve_runtime_object(class_qn)
                if obj is not None and inspect.isclass(obj):
                    for base in obj.__mro__[1:]:
                        base_method = getattr(base, func.attr, None)
                        if base_method is not None:
                            base_module = getattr(base, "__module__", "")
                            base_name = getattr(base, "__qualname__", getattr(base, "__name__", ""))
                            if base_module and "manim" in base_module:
                                return f"manim.{base_name.split('.')[-1]}.{func.attr}"
                            return f"{base_module}.{base_name}.{func.attr}"
            return None

    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        class_name = func.value.id
        method_name = func.attr
        parent_module = caller_qn.rsplit(".", 1)[0] if "." in caller_qn else ""
        candidate = f"manim.{class_name}.{method_name}"
        if resolve_runtime_object(candidate) is not None:
            return candidate
        return None

    if isinstance(func, ast.Name):
        candidate = f"manim.{func.id}"
        if resolve_runtime_object(candidate) is not None:
            return candidate

    return None


def resolve_dict_literal_keys(
    node: ast.AST,
    assignments: list,
) -> set[str] | None:
    """If *node* is a ``**name`` unpack and the name traces to a dict literal
    in the same scope, return the set of string keys. Otherwise return ``None``.
    """
    if not isinstance(node, ast.Name):
        return None
    var_name = node.id
    for assign in reversed(assignments):
        if assign.target_name != var_name:
            continue
        if isinstance(assign.value, ast.Dict):
            keys: set[str] = set()
            for k in assign.value.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    keys.add(k.value)
                else:
                    return None
            return keys
    return None
