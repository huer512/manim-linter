from __future__ import annotations

import unittest

from manim_linter.analysis.annotations import ALL_CODES, is_suppressed, parse_suppressions


class ParseSuppressionsTest(unittest.TestCase):
    def test_ignore_all_inline(self) -> None:
        source = "x = 1  # manim-lint: ignore\n"
        result = parse_suppressions(source)
        self.assertIn(1, result)
        self.assertIn(ALL_CODES, result[1].codes)

    def test_ignore_specific_code(self) -> None:
        source = "c = Circle(bad=1)  # manim-lint: ignore[ML101]\n"
        result = parse_suppressions(source)
        self.assertIn(1, result)
        self.assertIn("ML101", result[1].codes)
        self.assertNotIn(ALL_CODES, result[1].codes)

    def test_ignore_multiple_codes(self) -> None:
        source = "self.play()  # manim-lint: ignore[ML101, ML301]\n"
        result = parse_suppressions(source)
        self.assertIn(1, result)
        self.assertEqual(result[1].codes, frozenset({"ML101", "ML301"}))

    def test_ignore_next_line(self) -> None:
        source = "# manim-lint: ignore-next-line\nc = Circle(bad=1)\n"
        result = parse_suppressions(source)
        self.assertNotIn(1, result)
        self.assertIn(2, result)
        self.assertIn(ALL_CODES, result[2].codes)

    def test_ignore_next_line_with_code(self) -> None:
        source = "# manim-lint: ignore-next-line[ML301]\nself.play()\n"
        result = parse_suppressions(source)
        self.assertIn(2, result)
        self.assertIn("ML301", result[2].codes)

    def test_ignore_overlap_pair(self) -> None:
        source = "self.play()  # manim-lint: ignore-overlap(a, b)\n"
        result = parse_suppressions(source)
        self.assertIn(1, result)
        self.assertIn(("a", "b"), result[1].overlap_pairs)

    def test_ignore_overlap_pair_reversed(self) -> None:
        source = "self.play()  # manim-lint: ignore-overlap(b, a)\n"
        result = parse_suppressions(source)
        self.assertIn(1, result)
        self.assertIn(("a", "b"), result[1].overlap_pairs)

    def test_no_suppression(self) -> None:
        source = "c = Circle()\n"
        result = parse_suppressions(source)
        self.assertEqual(result, {})


class IsSuppressedTest(unittest.TestCase):
    def test_all_codes_suppressed(self) -> None:
        smap = parse_suppressions("x = 1  # manim-lint: ignore\n")
        self.assertTrue(is_suppressed(smap, 1, "ML101"))
        self.assertTrue(is_suppressed(smap, 1, "ML301"))

    def test_specific_code_suppressed(self) -> None:
        smap = parse_suppressions("x = 1  # manim-lint: ignore[ML101]\n")
        self.assertTrue(is_suppressed(smap, 1, "ML101"))
        self.assertFalse(is_suppressed(smap, 1, "ML301"))

    def test_overlap_pair_suppressed(self) -> None:
        smap = parse_suppressions("self.play()  # manim-lint: ignore-overlap(sq, cr)\n")
        extra = {"objects": ["sq", "cr"]}
        self.assertTrue(is_suppressed(smap, 1, "ML301", extra))
        extra_other = {"objects": ["sq", "other"]}
        self.assertFalse(is_suppressed(smap, 1, "ML301", extra_other))

    def test_line_none_not_suppressed(self) -> None:
        smap = parse_suppressions("x = 1  # manim-lint: ignore\n")
        self.assertFalse(is_suppressed(smap, None, "ML101"))

    def test_different_line_not_suppressed(self) -> None:
        smap = parse_suppressions("x = 1  # manim-lint: ignore\ny = 2\n")
        self.assertFalse(is_suppressed(smap, 2, "ML101"))


if __name__ == "__main__":
    unittest.main()
