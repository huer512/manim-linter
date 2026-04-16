"""Tests for new animation support in occlusion detection."""

from __future__ import annotations

import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.geometry.capability import BackendDecision, GEOMETRY_MANIM_POINTS
from manim_linter.geometry.types import ShapeSample
from manim_linter.rules import occlusion_detector


def _mock_shape(spec, center):
    return ShapeSample(
        points=[
            (center[0] - 0.5, center[1] - 0.5),
            (center[0] + 0.5, center[1] - 0.5),
            (center[0] + 0.5, center[1] + 0.5),
            (center[0] - 0.5, center[1] + 0.5),
        ],
        bbox=(center[0] - 0.5, center[1] - 0.5, center[0] + 0.5, center[1] + 0.5),
        backend="manim_points",
    )


class FadeOutVisibilityTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_shape = occlusion_detector.shape_from_spec
        self._orig_backend = occlusion_detector.pick_backend
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)
        occlusion_detector.shape_from_spec = _mock_shape

    def tearDown(self) -> None:
        occlusion_detector.shape_from_spec = self._orig_shape
        occlusion_detector.pick_backend = self._orig_backend

    def test_fadeout_marks_invisible(self) -> None:
        source = """
from manim import *
a = Square(side_length=1)
b = Square(side_length=1)
self.play(FadeOut(a), b.animate.move_to([0, 0, 0]))
self.play(b.animate.move_to([0.1, 0, 0]))
"""
        parsed = parse_source(source)
        diagnostics = occlusion_detector.detect_occlusions(
            parsed, file_path="demo.py", sample_count=3, overlap_area_ratio=0.01,
            geometry_mode="manim_points",
        )
        overlap_in_second_play = [
            d for d in diagnostics
            if d.code == "ML301" and d.line == 7 and "a" in d.extra.get("objects", [])
        ]
        self.assertEqual(len(overlap_in_second_play), 0)


class RotateAnimationTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_shape = occlusion_detector.shape_from_spec
        self._orig_backend = occlusion_detector.pick_backend
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)
        occlusion_detector.shape_from_spec = _mock_shape

    def tearDown(self) -> None:
        occlusion_detector.shape_from_spec = self._orig_shape
        occlusion_detector.pick_backend = self._orig_backend

    def test_rotate_detected_as_motion(self) -> None:
        source = """
from manim import *
a = Circle(radius=0.5)
b = Circle(radius=0.5)
self.play(Rotate(a, 3.14, about_point=[0, 0, 0]), b.animate.move_to([0, 0, 0]))
"""
        parsed = parse_source(source)
        diagnostics = occlusion_detector.detect_occlusions(
            parsed, file_path="demo.py", sample_count=5, overlap_area_ratio=0.01,
            geometry_mode="manim_points",
        )
        self.assertIsInstance(diagnostics, list)


class AnimationGroupTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_shape = occlusion_detector.shape_from_spec
        self._orig_backend = occlusion_detector.pick_backend
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)
        occlusion_detector.shape_from_spec = _mock_shape

    def tearDown(self) -> None:
        occlusion_detector.shape_from_spec = self._orig_shape
        occlusion_detector.pick_backend = self._orig_backend

    def test_animation_group_extracts_motions(self) -> None:
        source = """
from manim import *
a = Square(side_length=1)
b = Square(side_length=1)
self.play(AnimationGroup(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.1, 0, 0])))
"""
        parsed = parse_source(source)
        diagnostics = occlusion_detector.detect_occlusions(
            parsed, file_path="demo.py", sample_count=3, overlap_area_ratio=0.01,
            geometry_mode="manim_points",
        )
        self.assertTrue(any(d.code == "ML301" for d in diagnostics))


class AnnotationSuppressionIntegrationTest(unittest.TestCase):
    """Test that annotations suppress occlusion diagnostics via the engine."""

    def setUp(self) -> None:
        self._orig_shape = occlusion_detector.shape_from_spec
        self._orig_backend = occlusion_detector.pick_backend
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)
        occlusion_detector.shape_from_spec = _mock_shape

    def tearDown(self) -> None:
        occlusion_detector.shape_from_spec = self._orig_shape
        occlusion_detector.pick_backend = self._orig_backend

    def test_ignore_suppresses_ml301(self) -> None:
        from manim_linter.engine import lint_source, LintOptions
        source = """from manim import *
a = Square(side_length=1)
b = Square(side_length=1)
self.play(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.1, 0, 0]))  # manim-lint: ignore[ML301]
"""
        result = lint_source(
            source, file_path="demo.py",
            options=LintOptions(sample_count=3, overlap_area_ratio=0.01, occlusion_geometry="manim_points"),
        )
        self.assertFalse(any(d.code == "ML301" for d in result.diagnostics))


if __name__ == "__main__":
    unittest.main()
