from __future__ import annotations

import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.geometry.capability import BackendDecision, GEOMETRY_MANIM_POINTS
from manim_linter.geometry.types import ShapeSample
from manim_linter.rules import occlusion_detector


class OcclusionDetectorTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_shape_from_spec = occlusion_detector.shape_from_spec
        self._orig_pick_backend = occlusion_detector.pick_backend

    def tearDown(self) -> None:
        occlusion_detector.shape_from_spec = self._orig_shape_from_spec  # type: ignore[assignment]
        occlusion_detector.pick_backend = self._orig_pick_backend  # type: ignore[assignment]

    def test_detect_overlap_on_move_to(self) -> None:
        source = """
from manim import *
a = Square(side_length=2)
b = Square(side_length=2)
b.set_z_index(2)
self.play(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.2, 0, 0]))
"""
        parsed = parse_source(source)
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)  # type: ignore[assignment]
        occlusion_detector.shape_from_spec = lambda spec, center: ShapeSample(  # type: ignore[assignment]
            points=[(center[0] - 1, center[1] - 1), (center[0] + 1, center[1] - 1), (center[0] + 1, center[1] + 1), (center[0] - 1, center[1] + 1)],
            bbox=(center[0] - 1, center[1] - 1, center[0] + 1, center[1] + 1),
            backend="manim_points",
        )
        diagnostics = occlusion_detector.detect_occlusions(
            parsed,
            file_path="demo.py",
            sample_count=3,
            overlap_area_ratio=0.01,
            geometry_mode="manim_points",
        )
        self.assertTrue(any(d.code == "ML301" for d in diagnostics))
        self.assertFalse(any(d.code == "ML391" for d in diagnostics))

    def test_fail_when_always_fallback_in_manim_points_mode(self) -> None:
        source = """
from manim import *
a = Square(side_length=2)
b = Square(side_length=2)
self.play(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.1, 0, 0]))
"""
        parsed = parse_source(source)
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)  # type: ignore[assignment]
        occlusion_detector.shape_from_spec = lambda spec, center: ShapeSample(  # type: ignore[assignment]
            points=[(center[0] - 1, center[1] - 1), (center[0] + 1, center[1] - 1), (center[0] + 1, center[1] + 1), (center[0] - 1, center[1] + 1)],
            bbox=(center[0] - 1, center[1] - 1, center[0] + 1, center[1] + 1),
            backend="aabb",
            fallback_reason="mocked_fallback",
        )
        diagnostics = occlusion_detector.detect_occlusions(
            parsed,
            file_path="demo.py",
            sample_count=3,
            overlap_area_ratio=0.01,
            geometry_mode="manim_points",
        )
        self.assertTrue(any(d.code == "ML391" for d in diagnostics))


if __name__ == "__main__":
    unittest.main()
