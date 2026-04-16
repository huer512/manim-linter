from __future__ import annotations

import math
import unittest

from manim_linter.geometry.animation_interpolator import (
    edge_target,
    corner_target,
    get_rate_func,
    interpolate_linear,
    interpolate_rotation,
    interpolate_scale,
)


class InterpolateLinearTest(unittest.TestCase):
    def test_start_and_end(self) -> None:
        start = (0.0, 0.0)
        end = (4.0, 2.0)
        rate = get_rate_func("linear")
        self.assertEqual(interpolate_linear(start, end, 0.0, rate), (0.0, 0.0))
        self.assertEqual(interpolate_linear(start, end, 1.0, rate), (4.0, 2.0))

    def test_midpoint_linear(self) -> None:
        start = (0.0, 0.0)
        end = (4.0, 2.0)
        rate = get_rate_func("linear")
        result = interpolate_linear(start, end, 0.5, rate)
        self.assertAlmostEqual(result[0], 2.0)
        self.assertAlmostEqual(result[1], 1.0)

    def test_smooth_endpoints(self) -> None:
        start = (0.0, 0.0)
        end = (10.0, 0.0)
        rate = get_rate_func("smooth")
        s0 = interpolate_linear(start, end, 0.0, rate)
        s1 = interpolate_linear(start, end, 1.0, rate)
        self.assertAlmostEqual(s0[0], 0.0, places=5)
        self.assertAlmostEqual(s1[0], 10.0, places=5)


class InterpolateRotationTest(unittest.TestCase):
    def test_full_rotation_returns_to_start(self) -> None:
        center = (1.0, 0.0)
        about = (0.0, 0.0)
        result = interpolate_rotation(center, about, 2 * math.pi, 1.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 1.0, places=5)
        self.assertAlmostEqual(result[1], 0.0, places=5)

    def test_quarter_rotation(self) -> None:
        center = (1.0, 0.0)
        about = (0.0, 0.0)
        result = interpolate_rotation(center, about, math.pi / 2, 1.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 0.0, places=5)
        self.assertAlmostEqual(result[1], 1.0, places=5)


class InterpolateScaleTest(unittest.TestCase):
    def test_scale_by_2(self) -> None:
        orig = (1.0, 2.0)
        result = interpolate_scale(orig, 2.0, 1.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 2.0)
        self.assertAlmostEqual(result[1], 4.0)

    def test_no_scale_at_t0(self) -> None:
        orig = (1.0, 2.0)
        result = interpolate_scale(orig, 3.0, 0.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 1.0)
        self.assertAlmostEqual(result[1], 2.0)


class EdgeTargetTest(unittest.TestCase):
    def test_up_direction(self) -> None:
        result = edge_target("UP")
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result[0], 0.0)
        self.assertGreater(result[1], 0.0)

    def test_invalid_direction(self) -> None:
        result = edge_target("NOWHERE")
        self.assertIsNone(result)


class CornerTargetTest(unittest.TestCase):
    def test_ur_corner(self) -> None:
        result = corner_target("UR")
        self.assertIsNotNone(result)
        self.assertGreater(result[0], 0.0)
        self.assertGreater(result[1], 0.0)


if __name__ == "__main__":
    unittest.main()
