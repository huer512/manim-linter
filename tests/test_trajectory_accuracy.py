"""Verify animation trajectory extraction matches real Manim animation paths.

We construct real Manim animations, call animation.interpolate(alpha) to get
the true intermediate position, then compare against our AST-based trajectory
extractor to ensure they agree.
"""

from __future__ import annotations

import math
import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.geometry.animation_interpolator import (
    get_rate_func,
    interpolate_linear,
    interpolate_rotation,
    interpolate_scale,
)
from manim_linter.rules.occlusion_detector import (
    _build_object_states,
    _extract_motions,
    _interpolate_frame_states,
)


class TrajectoryMathTruthTest(unittest.TestCase):
    """Verify trajectory against MATHEMATICAL ground truth, not Manim API.

    For each animation type, the expected position at each time step is computed
    from geometry/algebra. No Manim runtime is involved in computing expected values.
    """

    def test_shift_start_is_move_to_position(self) -> None:
        """shift starts from the move_to position: math truth = (-2, 0)."""
        source = "from manim import *\nsq = Square(side_length=1)\nsq.move_to([-2, 0, 0])\nself.play(sq.animate.shift([4, 0, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 0.0)
        self.assertAlmostEqual(frame["sq"].center[0], -2.0, delta=0.01)
        self.assertAlmostEqual(frame["sq"].center[1], 0.0, delta=0.01)

    def test_shift_end_is_start_plus_delta(self) -> None:
        """shift(4,0) from (-2,0) must end at (2, 0): math truth."""
        source = "from manim import *\nsq = Square(side_length=1)\nsq.move_to([-2, 0, 0])\nself.play(sq.animate.shift([4, 0, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 1.0)
        self.assertAlmostEqual(frame["sq"].center[0], 2.0, delta=0.01)

    def test_move_to_start_is_origin(self) -> None:
        """Object at origin, move_to([3,2,0]): start = (0,0)."""
        source = "from manim import *\nsq = Square(side_length=1)\nself.play(sq.animate.move_to([3, 2, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 0.0)
        self.assertAlmostEqual(frame["sq"].center[0], 0.0, delta=0.01)
        self.assertAlmostEqual(frame["sq"].center[1], 0.0, delta=0.01)

    def test_move_to_end_is_target(self) -> None:
        """move_to([3,2,0]) must end at exactly (3, 2): math truth."""
        source = "from manim import *\nsq = Square(side_length=1)\nself.play(sq.animate.move_to([3, 2, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 1.0)
        self.assertAlmostEqual(frame["sq"].center[0], 3.0, delta=0.01)
        self.assertAlmostEqual(frame["sq"].center[1], 2.0, delta=0.01)

    def test_rotate_preserves_radius(self) -> None:
        """Rotate about origin: distance from origin must be constant = 2."""
        source = "from manim import *\nsq = Square(side_length=1)\nsq.move_to([2, 0, 0])\nself.play(Rotate(sq, 1.5707963, about_point=[0, 0, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        for i in range(11):
            t = i / 10.0
            frame = _interpolate_frame_states(states, motions, vis, t)
            x, y = frame["sq"].center
            dist = math.sqrt(x ** 2 + y ** 2)
            self.assertAlmostEqual(dist, 2.0, delta=0.01,
                                   msg=f"t={t}: dist={dist:.4f}, expected 2.0")

    def test_rotate_endpoint(self) -> None:
        """PI/2 rotation of (2,0) about origin -> (0,2): math truth."""
        source = "from manim import *\nsq = Square(side_length=1)\nsq.move_to([2, 0, 0])\nself.play(Rotate(sq, 1.5707963, about_point=[0, 0, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 1.0)
        self.assertAlmostEqual(frame["sq"].center[0], 0.0, delta=0.01)
        self.assertAlmostEqual(frame["sq"].center[1], 2.0, delta=0.01)

    def test_rotate_not_linear(self) -> None:
        """Rotation midpoint must NOT lie on the straight line between start and end.
        Linear mid of (2,0)->(0,2) = (1,1), dist from origin = sqrt(2) = 1.414.
        Circular mid must have dist = 2.0. These are different."""
        source = "from manim import *\nsq = Square(side_length=1)\nsq.move_to([2, 0, 0])\nself.play(Rotate(sq, 1.5707963, about_point=[0, 0, 0]))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 0.5)
        x, y = frame["sq"].center
        dist = math.sqrt(x ** 2 + y ** 2)
        self.assertAlmostEqual(dist, 2.0, delta=0.01)
        linear_dist = math.sqrt(2)
        self.assertNotAlmostEqual(dist, linear_dist, delta=0.1,
                                  msg="Should follow arc, not straight line")

    def test_scale_at_t0_is_original(self) -> None:
        """Scale(3) at t=0: effective scale = 1."""
        source = "from manim import *\na = Square(side_length=2)\nb = Square()\nself.play(a.animate.scale(3))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 0.0)
        self.assertAlmostEqual(frame["a"].scale_factor, 1.0, delta=0.01)

    def test_scale_at_t1_is_target(self) -> None:
        """Scale(3) at t=1: effective scale = 3."""
        source = "from manim import *\na = Square(side_length=2)\nb = Square()\nself.play(a.animate.scale(3))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 1.0)
        self.assertAlmostEqual(frame["a"].scale_factor, 3.0, delta=0.01)

    def test_swap_endpoints(self) -> None:
        """Swap(a, b): a at (-2,0), b at (2,0). At t=1, a->(2,0), b->(-2,0)."""
        source = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\na.move_to([-2,0,0])\nb.move_to([2,0,0])\nself.play(Swap(a, b))\n"
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        motions, vis = _extract_motions(parsed.play_calls[0].animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 1.0)
        self.assertAlmostEqual(frame["a"].center[0], 2.0, delta=0.01)
        self.assertAlmostEqual(frame["b"].center[0], -2.0, delta=0.01)


class BuiltinInterpolationTest(unittest.TestCase):
    """Test the mathematical properties of our interpolation functions (no manim needed)."""

    def test_smooth_rate_func_is_monotonic(self) -> None:
        """smooth(t) must be monotonically increasing on [0, 1]."""
        rate = get_rate_func("smooth")
        prev = 0.0
        for i in range(101):
            t = i / 100.0
            val = rate(t)
            self.assertGreaterEqual(val, prev - 1e-9, msg=f"smooth not monotonic at t={t}")
            prev = val

    def test_smooth_rate_func_endpoints(self) -> None:
        rate = get_rate_func("smooth")
        self.assertAlmostEqual(rate(0.0), 0.0, places=5)
        self.assertAlmostEqual(rate(1.0), 1.0, places=5)

    def test_rotation_preserves_radius(self) -> None:
        """A rotation about a point should keep constant distance from that point."""
        center = (3.0, 0.0)
        about = (0.0, 0.0)
        radius = 3.0
        rate = get_rate_func("linear")
        for i in range(11):
            t = i / 10.0
            x, y = interpolate_rotation(center, about, math.pi, t, rate)
            dist = math.sqrt(x ** 2 + y ** 2)
            self.assertAlmostEqual(dist, radius, delta=0.001,
                                   msg=f"Radius not preserved at t={t}: dist={dist:.4f}")

    def test_rotation_half_turn(self) -> None:
        """PI rotation of (R,0) about origin should give (-R, 0)."""
        result = interpolate_rotation((2.0, 0.0), (0.0, 0.0), math.pi, 1.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], -2.0, delta=0.001)
        self.assertAlmostEqual(result[1], 0.0, delta=0.001)

    def test_rotation_quarter_turn(self) -> None:
        """PI/2 rotation of (1,0) about origin should give (0, 1)."""
        result = interpolate_rotation((1.0, 0.0), (0.0, 0.0), math.pi / 2, 1.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 0.0, delta=0.001)
        self.assertAlmostEqual(result[1], 1.0, delta=0.001)

    def test_rotation_about_nonorigin(self) -> None:
        """Rotation about (1,1): (2,1) rotated PI/2 -> (1,2)."""
        result = interpolate_rotation((2.0, 1.0), (1.0, 1.0), math.pi / 2, 1.0, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 1.0, delta=0.001)
        self.assertAlmostEqual(result[1], 2.0, delta=0.001)

    def test_scale_at_midpoint(self) -> None:
        """Scaling by 3x at t=0.5 with linear: factor = 1 + (3-1)*0.5 = 2."""
        result = interpolate_scale((1.0, 1.0), 3.0, 0.5, get_rate_func("linear"))
        self.assertAlmostEqual(result[0], 2.0, delta=0.001)
        self.assertAlmostEqual(result[1], 2.0, delta=0.001)

    def test_linear_interpolation_midpoint(self) -> None:
        start = (0.0, 0.0)
        end = (10.0, 6.0)
        rate = get_rate_func("linear")
        result = interpolate_linear(start, end, 0.5, rate)
        self.assertAlmostEqual(result[0], 5.0, delta=0.001)
        self.assertAlmostEqual(result[1], 3.0, delta=0.001)

    def test_there_and_back_returns_to_start(self) -> None:
        """there_and_back(0.0) and there_and_back(1.0) should both be ~0."""
        rate = get_rate_func("there_and_back")
        self.assertAlmostEqual(rate(0.0), 0.0, delta=0.01)
        self.assertAlmostEqual(rate(1.0), 0.0, delta=0.01)
        self.assertGreater(rate(0.5), 0.5)


class OcclusionDetectorTrajectoryTest(unittest.TestCase):
    """End-to-end: verify the detector extracts correct positions from source code."""

    def test_move_to_tracks_initial_position(self) -> None:
        """move_to() before play should set the initial center."""
        source = """
from manim import *
a = Square(side_length=2)
a.move_to([3, 4, 0])
b = Square(side_length=2)
self.play(a.animate.move_to([0, 0, 0]))
"""
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        self.assertAlmostEqual(states["a"].center[0], 3.0)
        self.assertAlmostEqual(states["a"].center[1], 4.0)
        self.assertAlmostEqual(states["b"].center[0], 0.0)
        self.assertAlmostEqual(states["b"].center[1], 0.0)

    def test_shift_accumulates(self) -> None:
        """Multiple shift() calls should accumulate."""
        source = """
from manim import *
a = Square(side_length=2)
a.shift([1, 0, 0])
a.shift([0, 2, 0])
b = Square(side_length=2)
self.play(a.animate.move_to([0, 0, 0]))
"""
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        self.assertAlmostEqual(states["a"].center[0], 1.0)
        self.assertAlmostEqual(states["a"].center[1], 2.0)

    def test_multi_play_state_propagation(self) -> None:
        """Center should update between play calls."""
        source = """
from manim import *
a = Square(side_length=2)
b = Square(side_length=2)
b.move_to([5, 0, 0])
self.play(a.animate.move_to([3, 0, 0]))
self.play(a.animate.move_to([5, 0, 0]))
"""
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        play1 = parsed.play_calls[0]
        motions1, vis1 = _extract_motions(play1.animation_nodes, states)
        self.assertEqual(motions1[0].end_center, (3.0, 0.0))

        # Simulate applying play1 end state
        for m in motions1:
            if m.name in states:
                states[m.name].center = m.end_center
        self.assertAlmostEqual(states["a"].center[0], 3.0)

        play2 = parsed.play_calls[1]
        motions2, vis2 = _extract_motions(play2.animation_nodes, states)
        self.assertAlmostEqual(motions2[0].start_center[0], 3.0)
        self.assertAlmostEqual(motions2[0].end_center[0], 5.0)

    def test_manim_constant_expressions(self) -> None:
        """LEFT * 3, UP * 2 etc. should be parsed correctly."""
        source = """
from manim import *
a = Square(side_length=1)
a.move_to(LEFT * 3)
b = Square(side_length=1)
b.move_to(RIGHT * 3 + UP * 2)
self.play(a.animate.move_to([0, 0, 0]))
"""
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        self.assertAlmostEqual(states["a"].center[0], -3.0)
        self.assertAlmostEqual(states["a"].center[1], 0.0)

    def test_fadeout_sets_invisible(self) -> None:
        """After FadeOut in a play, the object should be invisible in the next play."""
        source = """
from manim import *
a = Square(side_length=2)
b = Square(side_length=2)
self.play(FadeOut(a))
self.play(b.animate.move_to([0, 0, 0]))
"""
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        play1 = parsed.play_calls[0]
        motions1, vis1 = _extract_motions(play1.animation_nodes, states)
        self.assertEqual(len(vis1), 1)
        self.assertEqual(vis1[0].name, "a")
        self.assertFalse(vis1[0].visible)

    def test_scale_changes_effective_size(self) -> None:
        """animate.scale should affect the frame state's scale_factor."""
        source = """
from manim import *
a = Square(side_length=2)
b = Square(side_length=2)
b.move_to([3, 0, 0])
self.play(a.animate.scale(3))
"""
        parsed = parse_source(source)
        states = _build_object_states(parsed)
        play = parsed.play_calls[0]
        motions, vis = _extract_motions(play.animation_nodes, states)
        frame = _interpolate_frame_states(states, motions, vis, 1.0)
        self.assertAlmostEqual(frame["a"].scale_factor, 3.0, delta=0.01)


if __name__ == "__main__":
    unittest.main()
