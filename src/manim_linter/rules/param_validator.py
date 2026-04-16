from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from manim_linter.analysis.ast_parser import ParsedModule
from manim_linter.analysis.instance_method_resolve import build_var_class_map, try_resolve_instance_qualified_name
from manim_linter.analysis.kwargs_tracer import collect_accepted_keywords, resolve_dict_literal_keys
from manim_linter.analysis.scene_classify import find_scene_subclasses
from manim_linter.analysis.symbol_table import build_symbol_table, resolve_qualified_name
from manim_linter.diagnostics import Diagnostic, Severity
from manim_linter.manim_api.introspection import get_manim_version, get_signature, import_manim, resolve_runtime_object


@dataclass(slots=True)
class CompatRule:
    introduced_in: str | None = None
    deprecated_in: str | None = None
    removed_in: str | None = None
    note: str | None = None


def _parse_version(v: str | None) -> tuple[int, int, int]:
    if not v:
        return (0, 0, 0)
    core = v.split("+", 1)[0].split("-", 1)[0]
    parts = core.split(".")
    nums = [int(p) if p.isdigit() else 0 for p in parts[:3]]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:3])  # type: ignore[return-value]


@lru_cache(maxsize=1)
def _load_compat_rules() -> dict[str, dict[str, CompatRule]]:
    path = Path(__file__).with_name("api_compat_rules.json")
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, CompatRule]] = {}
    for qualified_name, param_map in raw.items():
        out[qualified_name] = {}
        for param_name, rule in param_map.items():
            out[qualified_name][param_name] = CompatRule(
                introduced_in=rule.get("introduced_in"),
                deprecated_in=rule.get("deprecated_in"),
                removed_in=rule.get("removed_in"),
                note=rule.get("note"),
            )
    return out


def _check_compat_rule(
    *,
    qualified_name: str,
    param_name: str,
    current_version: str | None,
    file_path: str | None,
    line: int,
    col: int,
) -> list[Diagnostic]:
    version = _parse_version(current_version)
    rules = _load_compat_rules().get(qualified_name, {})
    rule = rules.get(param_name)
    if rule is None:
        return []
    diagnostics: list[Diagnostic] = []
    if rule.removed_in and version >= _parse_version(rule.removed_in):
        diagnostics.append(
            Diagnostic(
                code="ML201",
                message=f"参数 '{param_name}' 在 {qualified_name} 中已在 {rule.removed_in} 版本移除。",
                severity=Severity.ERROR,
                file_path=file_path,
                line=line,
                column=col,
            )
        )
    elif rule.deprecated_in and version >= _parse_version(rule.deprecated_in):
        msg = f"参数 '{param_name}' 在 {qualified_name} 中自 {rule.deprecated_in} 起被弃用。"
        if rule.note:
            msg = f"{msg} {rule.note}"
        diagnostics.append(
            Diagnostic(
                code="ML202",
                message=msg,
                severity=Severity.WARNING,
                file_path=file_path,
                line=line,
                column=col,
            )
        )
    elif rule.introduced_in and version < _parse_version(rule.introduced_in):
        diagnostics.append(
            Diagnostic(
                code="ML203",
                message=f"参数 '{param_name}' 在 {qualified_name} 中需 >= {rule.introduced_in}，当前版本可能不支持。",
                severity=Severity.ERROR,
                file_path=file_path,
                line=line,
                column=col,
            )
        )
    return diagnostics


def _validate_signature(
    *,
    qualified_name: str,
    keyword_names: list[str],
    keyword_nodes: list["ast.keyword"],
    positional_count: int,
    file_path: str | None,
    line: int,
    col: int,
    manim_version: str | None,
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    sig = get_signature(qualified_name)
    if sig is None:
        return diagnostics
    params = sig.parameters
    accepts_var_positional = any(p.kind == p.VAR_POSITIONAL for p in params.values())
    accepts_var_keyword = any(p.kind == p.VAR_KEYWORD for p in params.values())
    positional_slots = sum(
        1 for p in params.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
    )
    if positional_count > positional_slots and not accepts_var_positional:
        diagnostics.append(
            Diagnostic(
                code="ML102",
                message=f"{qualified_name} 位置参数过多（给了 {positional_count}，最多 {positional_slots}）。",
                severity=Severity.ERROR,
                file_path=file_path,
                line=line,
                column=col,
            )
        )
    accepted_via_kwargs: set[str] | None = None
    if accepts_var_keyword:
        accepted_via_kwargs = collect_accepted_keywords(qualified_name)

    kw_node_map: dict[str, "ast.keyword"] = {}
    for kw_node in keyword_nodes:
        if kw_node.arg is not None:
            kw_node_map[kw_node.arg] = kw_node

    for keyword in keyword_names:
        kw_line = line
        kw_col = col
        node = kw_node_map.get(keyword)
        if node is not None and hasattr(node, "lineno"):
            kw_line = node.lineno
            kw_col = node.col_offset

        if keyword not in params:
            if not accepts_var_keyword:
                diagnostics.append(
                    Diagnostic(
                        code="ML101",
                        message=f"{qualified_name} 不存在参数 '{keyword}'。",
                        severity=Severity.ERROR,
                        file_path=file_path,
                        line=kw_line,
                        column=kw_col,
                    )
                )
            elif accepted_via_kwargs is not None and keyword not in accepted_via_kwargs:
                diagnostics.append(
                    Diagnostic(
                        code="ML101",
                        message=(
                            f"{qualified_name} 通过 **kwargs 穿透分析，"
                            f"未在继承链中找到参数 '{keyword}'。"
                        ),
                        severity=Severity.ERROR,
                        file_path=file_path,
                        line=kw_line,
                        column=kw_col,
                    )
                )

        diagnostics.extend(
            _check_compat_rule(
                qualified_name=qualified_name,
                param_name=keyword,
                current_version=manim_version,
                file_path=file_path,
                line=kw_line,
                col=kw_col,
            )
        )
    return diagnostics


def validate_params(parsed: ParsedModule, file_path: str | None = None) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    symbols = build_symbol_table(parsed)
    manim_version = get_manim_version()
    if import_manim() is None:
        diagnostics.append(
            Diagnostic(
                code="ML000",
                message="当前环境未安装 manim，参数签名校验降级为静态模式。",
                severity=Severity.INFO,
                file_path=file_path,
                line=1,
                column=0,
            )
        )
    scene_subclasses = find_scene_subclasses(parsed.tree, symbols)
    var_map = build_var_class_map(parsed.assignments, symbols)
    for call in parsed.calls:
        qualified_name = resolve_qualified_name(symbols, call.owner_name, call.callee_name)
        from_instance_resolve = False
        if not qualified_name:
            qualified_name = try_resolve_instance_qualified_name(
                call, symbols, scene_subclasses, var_map
            )
            from_instance_resolve = qualified_name is not None
        if not qualified_name:
            continue
        if not qualified_name.startswith("manim."):
            continue
        runtime_obj = resolve_runtime_object(qualified_name)
        if runtime_obj is None and import_manim() is not None:
            if from_instance_resolve:
                continue
            diagnostics.append(
                Diagnostic(
                    code="ML100",
                    message=f"无法解析 Manim 对象 '{qualified_name}'。",
                    severity=Severity.ERROR,
                    file_path=file_path,
                    line=call.lineno,
                    column=call.col_offset,
                )
            )
            continue
        extra_kw_names: list[str] = []
        for kw in call.node.keywords:
            if kw.arg is None:
                dict_keys = resolve_dict_literal_keys(kw.value, parsed.assignments)
                if dict_keys is not None:
                    extra_kw_names.extend(dict_keys)

        all_keyword_names = call.keyword_names + extra_kw_names
        diagnostics.extend(
            _validate_signature(
                qualified_name=qualified_name,
                keyword_names=all_keyword_names,
                keyword_nodes=call.keyword_nodes,
                positional_count=call.positional_count,
                file_path=file_path,
                line=call.lineno,
                col=call.col_offset,
                manim_version=manim_version,
            )
        )
    return diagnostics
