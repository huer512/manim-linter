from __future__ import annotations

import ast

from manim_linter.analysis.ast_parser import AssignmentSite, CallSite
from manim_linter.analysis.symbol_table import SymbolTable, resolve_qualified_name
from manim_linter.manim_api import introspection


def _ctor_call_to_class_qn(call: ast.Call, symbols: SymbolTable) -> str | None:
    func = call.func
    if isinstance(func, ast.Name):
        return resolve_qualified_name(symbols, None, func.id)
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return resolve_qualified_name(symbols, func.value.id, func.attr)
    return None


def build_var_class_map(assignments: list[AssignmentSite], symbols: SymbolTable) -> dict[tuple[str | None, str | None, str], str]:
    """(enclosing_class, enclosing_function, var_name) -> manim 类限定名（如 manim.Text）。"""
    mapping: dict[tuple[str | None, str | None, str], str] = {}
    for site in assignments:
        if not isinstance(site.value, ast.Call):
            continue
        qn = _ctor_call_to_class_qn(site.value, symbols)
        if not qn or not qn.startswith("manim."):
            continue
        key = (site.enclosing_class_name, site.enclosing_function_name, site.target_name)
        mapping[key] = qn
    return mapping


def resolve_scene_self_method(callee_name: str | None) -> str | None:
    if not callee_name:
        return None
    return introspection.resolve_scene_method_qualified_name(callee_name)


def resolve_var_instance_method(
    *,
    owner_name: str,
    callee_name: str | None,
    enclosing_class: str | None,
    enclosing_function: str | None,
    var_map: dict[tuple[str | None, str | None, str], str],
) -> str | None:
    if not callee_name:
        return None
    key = (enclosing_class, enclosing_function, owner_name)
    cls_qn = var_map.get(key)
    if not cls_qn:
        return None
    return introspection.resolve_method_on_class(cls_qn, callee_name)


def try_resolve_instance_qualified_name(
    call: CallSite,
    symbols: SymbolTable,
    scene_subclasses: frozenset[str],
    var_map: dict[tuple[str | None, str | None, str], str],
) -> str | None:
    if call.owner_name == "self":
        if (
            call.enclosing_class_name
            and call.enclosing_class_name in scene_subclasses
            and call.method_has_self_param
            and call.callee_name
        ):
            return resolve_scene_self_method(call.callee_name)
        return None
    if call.owner_name:
        return resolve_var_instance_method(
            owner_name=call.owner_name,
            callee_name=call.callee_name,
            enclosing_class=call.enclosing_class_name,
            enclosing_function=call.enclosing_function_name,
            var_map=var_map,
        )
    return None
