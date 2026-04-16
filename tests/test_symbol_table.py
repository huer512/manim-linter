from __future__ import annotations

import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.analysis.symbol_table import build_symbol_table, resolve_qualified_name


class WildcardStarImportTest(unittest.TestCase):
    def test_wildcard_bare_name_maps_to_manim(self) -> None:
        parsed = parse_source("from manim import *\nCircle()\n")
        symbols = build_symbol_table(parsed)
        qn = resolve_qualified_name(symbols, None, "Circle")
        self.assertEqual(qn, "manim.Circle")

    def test_self_method_not_mapped_to_manim_dot(self) -> None:
        parsed = parse_source("from manim import *\nclass S(Scene):\n    def construct(self):\n        self.play()\n")
        symbols = build_symbol_table(parsed)
        qn = resolve_qualified_name(symbols, "self", "play")
        self.assertIsNone(qn)

    def test_mobject_method_not_mapped_to_manim_dot(self) -> None:
        parsed = parse_source("from manim import *\nclass S(Scene):\n    def construct(self):\n        t = Text('x')\n        t.to_edge(UP)\n")
        symbols = build_symbol_table(parsed)
        qn = resolve_qualified_name(symbols, "t", "to_edge")
        self.assertIsNone(qn)


if __name__ == "__main__":
    unittest.main()
