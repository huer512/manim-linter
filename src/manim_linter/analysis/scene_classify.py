from __future__ import annotations

import ast

from manim_linter.analysis.symbol_table import SymbolTable, resolve_qualified_name

# 与 Manim CE 常见场景基类名一致；基类解析为 manim.* 且尾部在此集合则视为 Scene 子类语境。
_SCENE_BASE_TAIL_NAMES = frozenset(
    {
        "Scene",
        "ThreeDScene",
        "MovingCameraScene",
        "ZoomedScene",
        "LinearTransformationScene",
        "VectorScene",
        "SpecialThreeDScene",
    }
)


def _qualified_name_is_scene_base(qn: str) -> bool:
    if not qn.startswith("manim."):
        return False
    tail = qn.rsplit(".", 1)[-1]
    return tail in _SCENE_BASE_TAIL_NAMES


def _base_expr_is_scene(base: ast.expr, symbols: SymbolTable) -> bool:
    if isinstance(base, ast.Name):
        qn = resolve_qualified_name(symbols, None, base.id)
        return bool(qn and _qualified_name_is_scene_base(qn))
    if isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name):
        qn = resolve_qualified_name(symbols, base.value.id, base.attr)
        return bool(qn and _qualified_name_is_scene_base(qn))
    return False


def find_scene_subclasses(tree: ast.Module, symbols: SymbolTable) -> frozenset[str]:
    """返回模块内（任意层级）直接继承 Scene 系基类的类名集合。"""
    out: set[str] = set()

    class _Walk(ast.NodeVisitor):
        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            if any(_base_expr_is_scene(b, symbols) for b in node.bases):
                out.add(node.name)
            self.generic_visit(node)

    _Walk().visit(tree)
    return frozenset(out)
