from __future__ import annotations

from dataclasses import dataclass

from manim_linter.analysis.ast_parser import ImportBinding, ParsedModule


@dataclass(slots=True)
class SymbolTable:
    direct_symbols: dict[str, str]
    module_aliases: dict[str, str]
    wildcard_manim: bool


def build_symbol_table(parsed: ParsedModule) -> SymbolTable:
    direct_symbols: dict[str, str] = {}
    module_aliases: dict[str, str] = {}
    wildcard_manim = False
    for item in parsed.imports:
        _consume_import(item, direct_symbols, module_aliases)
        if item.symbol == "*" and item.module == "manim":
            wildcard_manim = True
    return SymbolTable(
        direct_symbols=direct_symbols,
        module_aliases=module_aliases,
        wildcard_manim=wildcard_manim,
    )


def _consume_import(item: ImportBinding, direct_symbols: dict[str, str], module_aliases: dict[str, str]) -> None:
    if item.symbol is None:
        module_aliases[item.local_name] = item.module
        return
    if item.symbol == "*":
        return
    direct_symbols[item.local_name] = f"{item.module}.{item.symbol}"


def resolve_qualified_name(symbols: SymbolTable, owner_name: str | None, callee_name: str | None) -> str | None:
    if not callee_name:
        return None
    if owner_name and owner_name in symbols.module_aliases:
        module = symbols.module_aliases[owner_name]
        return f"{module}.{callee_name}"
    if callee_name in symbols.direct_symbols:
        return symbols.direct_symbols[callee_name]
    # `self.play`、`mobj.to_edge` 等属性访问不能映射到顶层 `manim.play`，否则会误报 ML100。
    if symbols.wildcard_manim and owner_name is None:
        return f"manim.{callee_name}"
    return None


def is_manim_reference(symbols: SymbolTable, owner_name: str | None, callee_name: str | None) -> bool:
    qualified = resolve_qualified_name(symbols, owner_name, callee_name)
    return bool(qualified and qualified.startswith("manim."))
