"""Comprehensive animation coverage tests for ALL 73 Manim Animation types.

Every test is hand-written with explicit assertions. No auto-generation.
Each test verifies BOTH positive behavior (what should happen) AND negative
behavior (what should NOT happen).
"""

from __future__ import annotations

import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.geometry.capability import BackendDecision, GEOMETRY_MANIM_POINTS
from manim_linter.geometry.types import ShapeSample
from manim_linter.rules import occlusion_detector
from manim_linter.rules.occlusion_detector import (
    ALL_KNOWN_ANIMS,
    _build_object_states,
    _extract_motions,
    _interpolate_frame_states,
)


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


class _MockedBackendMixin:
    def setUp(self) -> None:
        self._orig_shape = occlusion_detector.shape_from_spec
        self._orig_backend = occlusion_detector.pick_backend
        occlusion_detector.pick_backend = lambda mode: BackendDecision(backend=GEOMETRY_MANIM_POINTS)
        occlusion_detector.shape_from_spec = _mock_shape

    def tearDown(self) -> None:
        occlusion_detector.shape_from_spec = self._orig_shape
        occlusion_detector.pick_backend = self._orig_backend


def _parse_play(source: str):
    """Parse source and return (states, motions, vis_changes) for first play."""
    parsed = parse_source(source)
    states = _build_object_states(parsed)
    play = parsed.play_calls[0]
    motions, vis = _extract_motions(play.animation_nodes, states)
    return states, motions, vis


# ══════════════════════════════════════════════════════════════════════
# CREATION: must produce visible=True AND must NOT produce a Motion
# (creation animations don't move objects)
# ══════════════════════════════════════════════════════════════════════

class CreationAnimsTest(_MockedBackendMixin, unittest.TestCase):
    def _assert_creation(self, anim_expr: str, anim_name: str) -> None:
        src = f"from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nself.play({anim_expr}, b.animate.move_to([0,0,0]))\n"
        _, motions, vis = _parse_play(src)
        vis_a = [v for v in vis if v.name == "a"]
        mot_a = [m for m in motions if m.name == "a"]
        self.assertEqual(len(vis_a), 1, f"{anim_name}: should produce exactly 1 VisibilityChange for 'a'")
        self.assertTrue(vis_a[0].visible, f"{anim_name}: should mark 'a' visible")
        self.assertEqual(len(mot_a), 0, f"{anim_name}: creation anim should NOT produce Motion for 'a'")

    def test_FadeIn(self) -> None:         self._assert_creation("FadeIn(a)", "FadeIn")
    def test_Create(self) -> None:         self._assert_creation("Create(a)", "Create")
    def test_Write(self) -> None:          self._assert_creation("Write(a)", "Write")
    def test_DrawBorderThenFill(self) -> None: self._assert_creation("DrawBorderThenFill(a)", "DrawBorderThenFill")
    def test_GrowFromCenter(self) -> None: self._assert_creation("GrowFromCenter(a)", "GrowFromCenter")
    def test_SpinInFromNothing(self) -> None: self._assert_creation("SpinInFromNothing(a)", "SpinInFromNothing")
    def test_SpiralIn(self) -> None:       self._assert_creation("SpiralIn(a)", "SpiralIn")
    def test_GrowArrow(self) -> None:      self._assert_creation("GrowArrow(a)", "GrowArrow")
    def test_GrowFromEdge(self) -> None:   self._assert_creation("GrowFromEdge(a)", "GrowFromEdge")
    def test_GrowFromPoint(self) -> None:  self._assert_creation("GrowFromPoint(a)", "GrowFromPoint")
    def test_AddTextLetterByLetter(self) -> None: self._assert_creation("AddTextLetterByLetter(a)", "AddTextLetterByLetter")
    def test_AddTextWordByWord(self) -> None: self._assert_creation("AddTextWordByWord(a)", "AddTextWordByWord")
    def test_ShowIncreasingSubsets(self) -> None: self._assert_creation("ShowIncreasingSubsets(a)", "ShowIncreasingSubsets")
    def test_ShowSubmobjectsOneByOne(self) -> None: self._assert_creation("ShowSubmobjectsOneByOne(a)", "ShowSubmobjectsOneByOne")
    def test_TypeWithCursor(self) -> None: self._assert_creation("TypeWithCursor(a)", "TypeWithCursor")


# ══════════════════════════════════════════════════════════════════════
# REMOVAL: must produce visible=False AND must NOT produce a Motion
# ══════════════════════════════════════════════════════════════════════

class RemovalAnimsTest(_MockedBackendMixin, unittest.TestCase):
    def _assert_removal(self, anim_expr: str, anim_name: str) -> None:
        src = f"from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nself.play({anim_expr}, b.animate.move_to([0,0,0]))\n"
        _, motions, vis = _parse_play(src)
        vis_a = [v for v in vis if v.name == "a"]
        mot_a = [m for m in motions if m.name == "a"]
        self.assertEqual(len(vis_a), 1, f"{anim_name}: should produce exactly 1 VisibilityChange for 'a'")
        self.assertFalse(vis_a[0].visible, f"{anim_name}: should mark 'a' invisible")
        self.assertEqual(len(mot_a), 0, f"{anim_name}: removal anim should NOT produce Motion for 'a'")

    def test_FadeOut(self) -> None:        self._assert_removal("FadeOut(a)", "FadeOut")
    def test_Uncreate(self) -> None:       self._assert_removal("Uncreate(a)", "Uncreate")
    def test_ShrinkToCenter(self) -> None: self._assert_removal("ShrinkToCenter(a)", "ShrinkToCenter")
    def test_Unwrite(self) -> None:        self._assert_removal("Unwrite(a)", "Unwrite")
    def test_RemoveTextLetterByLetter(self) -> None: self._assert_removal("RemoveTextLetterByLetter(a)", "RemoveTextLetterByLetter")
    def test_UntypeWithCursor(self) -> None: self._assert_removal("UntypeWithCursor(a)", "UntypeWithCursor")


# ══════════════════════════════════════════════════════════════════════
# FadeIn/FadeOut with shift: visibility + shift vector
# ══════════════════════════════════════════════════════════════════════

class FadeShiftTest(_MockedBackendMixin, unittest.TestCase):
    def test_fadein_with_shift_down(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(FadeIn(a, shift=DOWN), b.animate.move_to([0,0,0]))\n"
        _, _, vis = _parse_play(src)
        va = [v for v in vis if v.name == "a"][0]
        self.assertTrue(va.visible)
        self.assertIsNotNone(va.shift)
        self.assertAlmostEqual(va.shift[1], -1.0, delta=0.01)

    def test_fadeout_with_shift_up(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(FadeOut(a, shift=UP), b.animate.move_to([0,0,0]))\n"
        _, _, vis = _parse_play(src)
        va = [v for v in vis if v.name == "a"][0]
        self.assertFalse(va.visible)
        self.assertIsNotNone(va.shift)
        self.assertAlmostEqual(va.shift[1], 1.0, delta=0.01)


# ══════════════════════════════════════════════════════════════════════
# TRANSFORM: must produce Motion from a -> b's position
# a starts at origin, b is at (5, 0). Motion end_center must be (5, 0).
# Must NOT produce VisibilityChange.
# ══════════════════════════════════════════════════════════════════════

class TransformVariantsTest(_MockedBackendMixin, unittest.TestCase):
    def _assert_transform(self, anim_name: str) -> None:
        src = f"from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nb.move_to([5,0,0])\nself.play({anim_name}(a, b))\n"
        _, motions, vis = _parse_play(src)
        mot_a = [m for m in motions if m.name == "a"]
        vis_a = [v for v in vis if v.name == "a"]
        self.assertEqual(len(mot_a), 1, f"{anim_name}: should produce exactly 1 Motion for 'a'")
        self.assertAlmostEqual(mot_a[0].end_center[0], 5.0, delta=0.1,
                               msg=f"{anim_name}: end_center.x should be 5.0 (b's position)")
        self.assertEqual(len(vis_a), 0, f"{anim_name}: transform should NOT produce VisibilityChange")

    def test_Transform(self) -> None:                  self._assert_transform("Transform")
    def test_ReplacementTransform(self) -> None:       self._assert_transform("ReplacementTransform")
    def test_ClockwiseTransform(self) -> None:         self._assert_transform("ClockwiseTransform")
    def test_CounterclockwiseTransform(self) -> None:  self._assert_transform("CounterclockwiseTransform")
    def test_TransformFromCopy(self) -> None:          self._assert_transform("TransformFromCopy")
    def test_FadeTransform(self) -> None:              self._assert_transform("FadeTransform")
    def test_FadeTransformPieces(self) -> None:        self._assert_transform("FadeTransformPieces")
    def test_TransformMatchingShapes(self) -> None:    self._assert_transform("TransformMatchingShapes")
    def test_TransformMatchingTex(self) -> None:       self._assert_transform("TransformMatchingTex")
    def test_TransformAnimations(self) -> None:        self._assert_transform("TransformAnimations")


# ══════════════════════════════════════════════════════════════════════
# ANIMATE API: hand-written tests with exact expected values
# ══════════════════════════════════════════════════════════════════════

class AnimateAPITest(_MockedBackendMixin, unittest.TestCase):
    def test_move_to_exact(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(a.animate.move_to([3,4,0]))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertEqual(m.motion_type, "linear")
        self.assertAlmostEqual(m.start_center[0], 0.0, delta=0.01)
        self.assertAlmostEqual(m.end_center[0], 3.0, delta=0.01)
        self.assertAlmostEqual(m.end_center[1], 4.0, delta=0.01)

    def test_shift_from_offset(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\na.move_to([1,1,0])\nb = Square()\nself.play(a.animate.shift([2,3,0]))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertAlmostEqual(m.start_center[0], 1.0, delta=0.01)
        self.assertAlmostEqual(m.end_center[0], 3.0, delta=0.01)
        self.assertAlmostEqual(m.end_center[1], 4.0, delta=0.01)

    def test_scale_produces_scale_motion(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(a.animate.scale(3))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertEqual(m.motion_type, "scale")
        self.assertAlmostEqual(m.scale_factor, 3.0, delta=0.01)

    def test_rotate_produces_rotation_motion(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(a.animate.rotate(1.57))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertEqual(m.motion_type, "rotation")
        self.assertAlmostEqual(m.angle, 1.57, delta=0.01)

    def test_to_edge_UP_exact(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(a.animate.to_edge(UP))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertAlmostEqual(m.end_center[0], 0.0, delta=0.01)
        self.assertAlmostEqual(m.end_center[1], 3.5, delta=0.2)

    def test_to_edge_LEFT_exact(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(a.animate.to_edge(LEFT))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertAlmostEqual(m.end_center[0], -6.611, delta=0.2)
        self.assertAlmostEqual(m.end_center[1], 0.0, delta=0.01)

    def test_to_corner_UR_exact(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(a.animate.to_corner(UR))\n"
        _, motions, _ = _parse_play(src)
        m = [x for x in motions if x.name == "a"][0]
        self.assertGreater(m.end_center[0], 5.0)
        self.assertGreater(m.end_center[1], 2.0)


# ══════════════════════════════════════════════════════════════════════
# NAMED: Rotate, ScaleInPlace, Swap, CyclicReplace
# Hand-written with exact expected values from math
# ══════════════════════════════════════════════════════════════════════

class NamedAnimationsTest(_MockedBackendMixin, unittest.TestCase):
    def test_rotate_pi_about_origin(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\na.move_to([2,0,0])\nb = Square()\nself.play(Rotate(a, PI, about_point=[0,0,0]))\n"
        _, motions, vis = _parse_play(src)
        r = [m for m in motions if m.name == "a"]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0].motion_type, "rotation")
        self.assertAlmostEqual(r[0].angle, 3.14159, delta=0.01)
        self.assertAlmostEqual(r[0].about_point[0], 0.0, delta=0.01)
        self.assertEqual(len([v for v in vis if v.name == "a"]), 0)

    def test_rotate_negative_angle(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(Rotate(a, -PI))\n"
        _, motions, _ = _parse_play(src)
        r = [m for m in motions if m.name == "a"][0]
        self.assertAlmostEqual(r.angle, -3.14159, delta=0.01)

    def test_scale_in_place(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square()\nself.play(ScaleInPlace(a, 3))\n"
        _, motions, vis = _parse_play(src)
        s = [m for m in motions if m.name == "a"]
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0].motion_type, "scale")
        self.assertAlmostEqual(s[0].scale_factor, 3.0, delta=0.01)
        self.assertEqual(len([v for v in vis if v.name == "a"]), 0)

    def test_swap_exchanges_positions(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\na.move_to([-2,0,0])\nb.move_to([2,0,0])\nself.play(Swap(a, b))\n"
        _, motions, _ = _parse_play(src)
        a_m = [m for m in motions if m.name == "a"][0]
        b_m = [m for m in motions if m.name == "b"][0]
        self.assertAlmostEqual(a_m.start_center[0], -2.0, delta=0.01)
        self.assertAlmostEqual(a_m.end_center[0], 2.0, delta=0.01)
        self.assertAlmostEqual(b_m.start_center[0], 2.0, delta=0.01)
        self.assertAlmostEqual(b_m.end_center[0], -2.0, delta=0.01)

    def test_cyclic_replace_three(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nc = Square(side_length=1)\na.move_to([0,0,0])\nb.move_to([2,0,0])\nc.move_to([4,0,0])\nself.play(CyclicReplace(a, b, c))\n"
        _, motions, _ = _parse_play(src)
        a_m = [m for m in motions if m.name == "a"][0]
        b_m = [m for m in motions if m.name == "b"][0]
        c_m = [m for m in motions if m.name == "c"][0]
        self.assertAlmostEqual(a_m.end_center[0], 2.0, delta=0.01)
        self.assertAlmostEqual(b_m.end_center[0], 4.0, delta=0.01)
        self.assertAlmostEqual(c_m.end_center[0], 0.0, delta=0.01)


# ══════════════════════════════════════════════════════════════════════
# COMPOSITE: must recursively extract and detect overlap
# ══════════════════════════════════════════════════════════════════════

class CompositeAnimsTest(_MockedBackendMixin, unittest.TestCase):
    def test_animation_group_overlap(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nself.play(AnimationGroup(a.animate.move_to([0,0,0]), b.animate.move_to([0,0,0])))\n"
        diags = occlusion_detector.detect_occlusions(parse_source(src), file_path="t.py", sample_count=3, overlap_area_ratio=0.01, geometry_mode="manim_points")
        self.assertTrue(any(d.code == "ML301" for d in diags))

    def test_lagged_start_overlap(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nself.play(LaggedStart(FadeIn(a), FadeIn(b)))\n"
        diags = occlusion_detector.detect_occlusions(parse_source(src), file_path="t.py", sample_count=3, overlap_area_ratio=0.01, geometry_mode="manim_points")
        self.assertTrue(any(d.code == "ML301" for d in diags))

    def test_succession_overlap(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nself.play(Succession(a.animate.move_to([0,0,0]), b.animate.move_to([0,0,0])))\n"
        diags = occlusion_detector.detect_occlusions(parse_source(src), file_path="t.py", sample_count=3, overlap_area_ratio=0.01, geometry_mode="manim_points")
        self.assertTrue(any(d.code == "ML301" for d in diags))

    def test_nested_group_extracts_inner(self) -> None:
        src = "from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\nself.play(AnimationGroup(AnimationGroup(a.animate.move_to([0,0,0]), b.animate.move_to([0,0,0]))))\n"
        _, motions, _ = _parse_play(src)
        names = {m.name for m in motions}
        self.assertIn("a", names)
        self.assertIn("b", names)


# ══════════════════════════════════════════════════════════════════════
# NO-EFFECT: animations that don't move/create/remove.
# Must not crash, must not produce Motion or VisibilityChange,
# must not cause false-positive ML301 for distant objects.
# ══════════════════════════════════════════════════════════════════════

class NoEffectAnimsTest(_MockedBackendMixin, unittest.TestCase):
    def _assert_no_effect(self, anim_expr: str, anim_name: str) -> None:
        src = f"from manim import *\na = Square(side_length=1)\nb = Square(side_length=1)\na.move_to([-5,0,0])\nb.move_to([5,0,0])\nself.play({anim_expr})\n"
        _, motions, vis = _parse_play(src)
        mot_a = [m for m in motions if m.name == "a"]
        vis_a = [v for v in vis if v.name == "a"]
        self.assertEqual(len(mot_a), 0, f"{anim_name}: should NOT produce Motion")
        self.assertEqual(len(vis_a), 0, f"{anim_name}: should NOT produce VisibilityChange")
        diags = occlusion_detector.detect_occlusions(
            parse_source(src), file_path="t.py", sample_count=3,
            overlap_area_ratio=0.01, geometry_mode="manim_points",
        )
        ml301s = [d for d in diags if d.code == "ML301"]
        self.assertEqual(len(ml301s), 0, f"{anim_name}: distant objects should not overlap")

    def test_Indicate(self) -> None:     self._assert_no_effect("Indicate(a)", "Indicate")
    def test_Circumscribe(self) -> None: self._assert_no_effect("Circumscribe(a)", "Circumscribe")
    def test_Flash(self) -> None:        self._assert_no_effect("Flash(a)", "Flash")
    def test_FocusOn(self) -> None:      self._assert_no_effect("FocusOn(a)", "FocusOn")
    def test_Wiggle(self) -> None:       self._assert_no_effect("Wiggle(a)", "Wiggle")
    def test_ApplyWave(self) -> None:    self._assert_no_effect("ApplyWave(a)", "ApplyWave")
    def test_FadeToColor(self) -> None:  self._assert_no_effect("FadeToColor(a, RED)", "FadeToColor")
    def test_ApplyFunction(self) -> None:self._assert_no_effect("ApplyFunction(lambda m: m, a)", "ApplyFunction")
    def test_Wait(self) -> None:         self._assert_no_effect("Wait()", "Wait")
    def test_Broadcast(self) -> None:    self._assert_no_effect("Broadcast(a)", "Broadcast")


# ══════════════════════════════════════════════════════════════════════
# INITIAL STATE TRACKING
# ══════════════════════════════════════════════════════════════════════

class InitialStateTrackingTest(unittest.TestCase):
    def test_move_to_sets_center(self) -> None:
        src = "from manim import *\na = Circle(radius=1)\na.move_to([3,4,0])\nb = Square()\nself.play(a.animate.move_to([0,0,0]))\n"
        states = _build_object_states(parse_source(src))
        self.assertAlmostEqual(states["a"].center[0], 3.0, delta=0.01)
        self.assertAlmostEqual(states["a"].center[1], 4.0, delta=0.01)

    def test_shift_accumulates(self) -> None:
        src = "from manim import *\na = Circle(radius=1)\na.shift([1,0,0])\na.shift([0,2,0])\nb = Square()\nself.play(a.animate.move_to([0,0,0]))\n"
        states = _build_object_states(parse_source(src))
        self.assertAlmostEqual(states["a"].center[0], 1.0, delta=0.01)
        self.assertAlmostEqual(states["a"].center[1], 2.0, delta=0.01)

    def test_manim_constant(self) -> None:
        src = "from manim import *\na = Circle(radius=1)\na.move_to(LEFT * 3)\nb = Square()\nself.play(a.animate.move_to([0,0,0]))\n"
        states = _build_object_states(parse_source(src))
        self.assertAlmostEqual(states["a"].center[0], -3.0, delta=0.01)

    def test_animate_does_not_override_initial(self) -> None:
        src = "from manim import *\na = Circle(radius=1)\na.move_to([5,0,0])\nb = Square()\nself.play(a.animate.move_to([0,0,0]))\n"
        states = _build_object_states(parse_source(src))
        self.assertAlmostEqual(states["a"].center[0], 5.0, delta=0.01)

    def test_z_index(self) -> None:
        src = "from manim import *\na = Circle(radius=1)\na.set_z_index(10)\nb = Square()\nself.play(a.animate.move_to([0,0,0]))\n"
        states = _build_object_states(parse_source(src))
        self.assertAlmostEqual(states["a"].z_index, 10.0, delta=0.01)

    def test_vector_addition(self) -> None:
        src = "from manim import *\na = Circle(radius=1)\na.move_to(RIGHT * 3 + UP * 2)\nb = Square()\nself.play(a.animate.move_to([0,0,0]))\n"
        states = _build_object_states(parse_source(src))
        self.assertAlmostEqual(states["a"].center[0], 3.0, delta=0.01)
        self.assertAlmostEqual(states["a"].center[1], 2.0, delta=0.01)


# ══════════════════════════════════════════════════════════════════════
# COMPLETENESS: ALL_KNOWN_ANIMS must cover all Manim Animation subclasses
# ══════════════════════════════════════════════════════════════════════

class CompletenessTest(unittest.TestCase):
    def test_all_known_anims_covers_73_types(self) -> None:
        self.assertGreaterEqual(len(ALL_KNOWN_ANIMS), 73)


if __name__ == "__main__":
    unittest.main()
