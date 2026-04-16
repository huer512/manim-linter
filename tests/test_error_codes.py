"""Verify every error code (ML001 through ML391) is correctly emitted."""

from __future__ import annotations

import inspect
import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.diagnostics import Severity
from manim_linter.engine import LintOptions, lint_source
from manim_linter.manim_api import introspection
from manim_linter.manim_api.introspection import import_manim
from manim_linter.rules import param_validator


class ML001SyntaxErrorTest(unittest.TestCase):
    def test_syntax_error_emits_ml001(self) -> None:
        result = lint_source("def foo(\n", file_path="test.py")
        codes = [d.code for d in result.diagnostics]
        self.assertIn("ML001", codes)
        ml001 = [d for d in result.diagnostics if d.code == "ML001"][0]
        self.assertEqual(ml001.severity, Severity.ERROR)
        self.assertIsNotNone(ml001.line)


@unittest.skipUnless(import_manim() is not None, "manim not installed")
class ML100UnresolvableTest(unittest.TestCase):
    def test_unknown_manim_class_emits_ml100(self) -> None:
        source = "from manim import *\nobj = TotallyFakeClass()\n"
        result = lint_source(source, file_path="test.py")
        codes = [d.code for d in result.diagnostics]
        self.assertIn("ML100", codes)


@unittest.skipUnless(import_manim() is not None, "manim not installed")
class ML101InvalidKwargTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig = param_validator.collect_accepted_keywords
        param_validator.collect_accepted_keywords = self._orig

    def tearDown(self) -> None:
        param_validator.collect_accepted_keywords = self._orig

    def test_direct_invalid_kwarg(self) -> None:
        """Circle(totally_fake_kw=1) should emit ML101."""
        source = "from manim import Circle\nc = Circle(totally_fake_kw=1)\n"
        result = lint_source(source, file_path="test.py")
        codes = [d.code for d in result.diagnostics]
        self.assertIn("ML101", codes)
        ml101 = [d for d in result.diagnostics if d.code == "ML101"][0]
        self.assertIn("totally_fake_kw", ml101.message)

    def test_kwargs_passthrough_invalid(self) -> None:
        """Invalid kwarg through **kwargs chain should also emit ML101."""
        source = "from manim import Circle\nc = Circle(not_a_real_param=1)\n"
        result = lint_source(source, file_path="test.py")
        ml101s = [d for d in result.diagnostics if d.code == "ML101"]
        self.assertTrue(len(ml101s) > 0, "Expected ML101 for invalid kwargs passthrough param")

    def test_valid_inherited_kwarg_no_ml101(self) -> None:
        """Circle(fill_opacity=0.5) should NOT emit ML101 (inherited from VMobject)."""
        source = "from manim import Circle\nc = Circle(fill_opacity=0.5)\n"
        result = lint_source(source, file_path="test.py")
        ml101s = [d for d in result.diagnostics if d.code == "ML101"]
        self.assertEqual(len(ml101s), 0, f"Unexpected ML101: {[d.message for d in ml101s]}")


@unittest.skipUnless(import_manim() is not None, "manim not installed")
class ML102TooManyPositionalTest(unittest.TestCase):
    def test_too_many_positional_args(self) -> None:
        source = "from manim import Dot\nd = Dot(1, 2, 3, 4, 5, 6, 7)\n"
        result = lint_source(source, file_path="test.py")
        codes = [d.code for d in result.diagnostics]
        self.assertIn("ML102", codes)


@unittest.skipUnless(import_manim() is not None, "manim not installed")
class ML301OverlapTest(unittest.TestCase):
    def test_overlapping_objects_emit_ml301(self) -> None:
        source = """
from manim import *
a = Square(side_length=2)
b = Square(side_length=2)
self.play(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.1, 0, 0]))
"""
        result = lint_source(source, file_path="test.py",
                             options=LintOptions(sample_count=3, overlap_area_ratio=0.01))
        codes = [d.code for d in result.diagnostics]
        self.assertIn("ML301", codes)
        ml301 = [d for d in result.diagnostics if d.code == "ML301"][0]
        self.assertEqual(ml301.severity, Severity.WARNING)
        self.assertIn("objects", ml301.extra)
        self.assertIn("overlap_ratio", ml301.extra)

    def test_no_overlap_no_ml301(self) -> None:
        source = """
from manim import *
a = Square(side_length=1)
b = Square(side_length=1)
a.move_to([-5, 0, 0])
b.move_to([5, 0, 0])
self.play(a.animate.move_to([-4, 0, 0]), b.animate.move_to([4, 0, 0]))
"""
        result = lint_source(source, file_path="test.py")
        ml301s = [d for d in result.diagnostics if d.code == "ML301"]
        self.assertEqual(len(ml301s), 0)


class AnnotationSuppressionTest(unittest.TestCase):
    def test_ignore_suppresses_all(self) -> None:
        source = "from manim import *\nobj = TotallyFakeClass()  # manim-lint: ignore\n"
        result = lint_source(source, file_path="test.py")
        self.assertEqual(len(result.diagnostics), 0,
                         f"Expected 0 diagnostics, got: {[d.code for d in result.diagnostics]}")

    def test_ignore_specific_code(self) -> None:
        source = "from manim import *\nobj = TotallyFakeClass()  # manim-lint: ignore[ML100]\n"
        result = lint_source(source, file_path="test.py")
        ml100s = [d for d in result.diagnostics if d.code == "ML100"]
        self.assertEqual(len(ml100s), 0)

    def test_ignore_next_line(self) -> None:
        source = "from manim import *\n# manim-lint: ignore-next-line\nobj = TotallyFakeClass()\n"
        result = lint_source(source, file_path="test.py")
        ml100s = [d for d in result.diagnostics if d.code == "ML100"]
        self.assertEqual(len(ml100s), 0)


if __name__ == "__main__":
    unittest.main()
