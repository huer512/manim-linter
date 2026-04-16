"""Verify shape_from_spec returns bboxes matching MATHEMATICAL ground truth.

Every expected value in this file is hand-computed from geometry definitions.
No Manim API is used to derive expected values.

For Mobjects we CAN'T hand-compute (Text, complex shapes), we verify structural
properties: non-zero area, reasonable bounds, correct center offset, etc.
"""

from __future__ import annotations

import ast
import math
import unittest

from manim_linter.geometry.manim_backend import ObjSpec, shape_from_spec
from manim_linter.manim_api.introspection import import_manim


def _spec(ctor_name: str, source: str) -> ObjSpec:
    tree = ast.parse(source, mode="eval")
    call = tree.body
    assert isinstance(call, ast.Call)
    fb = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
    return ObjSpec(name="obj", ctor_name=ctor_name, ctor_call=call, fallback_points=fb)


# ═══════════════════════════════════════════════════════════════════════
# Part 1: EXACT MATHEMATICAL GROUND TRUTH
# Expected values are derived from geometry formulas, not Manim API.
# ═══════════════════════════════════════════════════════════════════════

@unittest.skipUnless(import_manim() is not None, "manim not installed")
class BBoxExactMathTest(unittest.TestCase):
    """Bbox must match hand-computed mathematical bounding box."""

    def _check(self, ctor: str, x0: float, y0: float, x1: float, y1: float, tol: float = 0.05) -> None:
        name = ctor.split("(")[0]
        spec = _spec(name, ctor)
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertEqual(shape.backend, "manim_points",
                         f"{ctor}: backend={shape.backend}, reason={shape.fallback_reason}")
        for lbl, got, exp in zip(["x0", "y0", "x1", "y1"], shape.bbox, [x0, y0, x1, y1]):
            self.assertAlmostEqual(got, exp, delta=tol,
                                   msg=f"{ctor} bbox.{lbl}: got {got:.4f}, math expects {exp:.4f}")

    # ── Circle: centered at origin, bbox = [-r, -r, r, r] ──

    def test_circle_default(self) -> None:
        self._check("Circle()", -1.0, -1.0, 1.0, 1.0)

    def test_circle_r1(self) -> None:
        self._check("Circle(radius=1)", -1.0, -1.0, 1.0, 1.0)

    def test_circle_r1_5(self) -> None:
        self._check("Circle(radius=1.5)", -1.5, -1.5, 1.5, 1.5)

    def test_circle_r2(self) -> None:
        self._check("Circle(radius=2)", -2.0, -2.0, 2.0, 2.0)

    def test_circle_r0_5(self) -> None:
        self._check("Circle(radius=0.5)", -0.5, -0.5, 0.5, 0.5)

    # ── Square: centered, bbox = [-s/2, -s/2, s/2, s/2] ──

    def test_square_default(self) -> None:
        self._check("Square()", -1.0, -1.0, 1.0, 1.0)

    def test_square_side2(self) -> None:
        self._check("Square(side_length=2)", -1.0, -1.0, 1.0, 1.0)

    def test_square_side4(self) -> None:
        self._check("Square(side_length=4)", -2.0, -2.0, 2.0, 2.0)

    def test_square_side1(self) -> None:
        self._check("Square(side_length=1)", -0.5, -0.5, 0.5, 0.5)

    # ── Rectangle: centered, bbox = [-w/2, -h/2, w/2, h/2] ──

    def test_rectangle_default(self) -> None:
        self._check("Rectangle()", -2.0, -1.0, 2.0, 1.0)

    def test_rectangle_4x2(self) -> None:
        self._check("Rectangle(width=4, height=2)", -2.0, -1.0, 2.0, 1.0)

    def test_rectangle_3x1(self) -> None:
        self._check("Rectangle(width=3, height=1)", -1.5, -0.5, 1.5, 0.5)

    # ── Ellipse: centered, bbox = [-w/2, -h/2, w/2, h/2] ──

    def test_ellipse_default(self) -> None:
        self._check("Ellipse()", -1.0, -0.5, 1.0, 0.5)

    def test_ellipse_4x2(self) -> None:
        self._check("Ellipse(width=4, height=2)", -2.0, -1.0, 2.0, 1.0)

    # ── Triangle = RegularPolygon(3), circumradius=1 ──
    # Vertices: (0,1), (-√3/2, -1/2), (√3/2, -1/2)

    def test_triangle(self) -> None:
        s = math.sqrt(3) / 2
        self._check("Triangle()", -s, -0.5, s, 1.0, tol=0.05)

    # ── RegularPolygon(n=6), circumradius=1 ──
    # width=2, height=√3

    def test_hexagon(self) -> None:
        h = math.sqrt(3) / 2
        self._check("RegularPolygon(n=6)", -1.0, -h, 1.0, h, tol=0.05)

    # ── RegularPolygon(n=5), circumradius=1 ──
    # x range: [-sin(2π/5), sin(2π/5)], y range: [-cos(π/5), 1]

    def test_pentagon(self) -> None:
        self._check("RegularPolygon(n=5)",
                     -math.sin(2 * math.pi / 5), -math.cos(math.pi / 5),
                     math.sin(2 * math.pi / 5), 1.0, tol=0.05)

    # ── Annulus: bbox = [-outer_r, -outer_r, outer_r, outer_r] ──

    def test_annulus_default(self) -> None:
        self._check("Annulus()", -2.0, -2.0, 2.0, 2.0)

    def test_annulus_custom(self) -> None:
        self._check("Annulus(inner_radius=0.5, outer_radius=1.5)", -1.5, -1.5, 1.5, 1.5)

    # ── Arc: default radius=1, angle=TAU/4 (quarter circle in Q1) ──
    # start_angle=0, traces from (1,0) to (0,1)

    def test_arc_default(self) -> None:
        self._check("Arc()", 0.0, 0.0, 1.0, 1.0, tol=0.1)

    def test_arc_r2(self) -> None:
        self._check("Arc(radius=2)", 0.0, 0.0, 2.0, 2.0, tol=0.1)

    # ── Dot: default radius=0.08 ──

    def test_dot(self) -> None:
        r = 0.08
        self._check("Dot()", -r, -r, r, r, tol=0.02)

    # ── Line: default from (-1,0,0) to (1,0,0) ──

    def test_line(self) -> None:
        self._check("Line()", -1.0, 0.0, 1.0, 0.0, tol=0.05)

    # ── RoundedRectangle: outer bbox same as Rectangle ──

    def test_rounded_rectangle(self) -> None:
        self._check("RoundedRectangle(width=3, height=2, corner_radius=0.3)",
                     -1.5, -1.0, 1.5, 1.0, tol=0.05)

    # ── Sector: radius=1, angle=TAU/4. Includes origin and the arc in Q1 ──

    def test_sector(self) -> None:
        self._check("Sector()", 0.0, 0.0, 1.0, 1.0, tol=0.1)


# ═══════════════════════════════════════════════════════════════════════
# Part 2: CENTER OFFSET -- math truth: bbox must shift by (cx, cy)
# ═══════════════════════════════════════════════════════════════════════

@unittest.skipUnless(import_manim() is not None, "manim not installed")
class BBoxCenterOffsetTest(unittest.TestCase):
    def test_square_offset(self) -> None:
        spec = _spec("Square", "Square(side_length=2)")
        shape = shape_from_spec(spec, (3.0, 5.0))
        self.assertAlmostEqual(shape.bbox[0], 2.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[1], 4.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[2], 4.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[3], 6.0, delta=0.05)

    def test_circle_offset(self) -> None:
        spec = _spec("Circle", "Circle(radius=1)")
        shape = shape_from_spec(spec, (-2.0, 3.0))
        self.assertAlmostEqual(shape.bbox[0], -3.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[1], 2.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[2], -1.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[3], 4.0, delta=0.05)

    def test_rectangle_offset(self) -> None:
        spec = _spec("Rectangle", "Rectangle(width=4, height=2)")
        shape = shape_from_spec(spec, (1.0, -1.0))
        self.assertAlmostEqual(shape.bbox[0], -1.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[1], -2.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[2], 3.0, delta=0.05)
        self.assertAlmostEqual(shape.bbox[3], 0.0, delta=0.05)


# ═══════════════════════════════════════════════════════════════════════
# Part 3: STRUCTURAL PROPERTIES for shapes we can't hand-compute
# We don't compare against Manim API. Instead we verify properties that
# must be true regardless of exact values.
# ═══════════════════════════════════════════════════════════════════════

@unittest.skipUnless(import_manim() is not None, "manim not installed")
class BBoxStructuralPropertiesTest(unittest.TestCase):
    """For complex Mobjects: verify bbox has sensible structure."""

    def _check_valid_bbox(self, ctor: str, min_width: float = 0.01, min_height: float = 0.0) -> None:
        name = ctor.split("(")[0]
        spec = _spec(name, ctor)
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertEqual(shape.backend, "manim_points",
                         f"{ctor}: backend={shape.backend}, reason={shape.fallback_reason}")
        x0, y0, x1, y1 = shape.bbox
        self.assertLess(x0, x1, f"{ctor}: x0={x0} >= x1={x1}")
        self.assertLessEqual(y0, y1, f"{ctor}: y0={y0} > y1={y1}")
        width = x1 - x0
        height = y1 - y0
        self.assertGreaterEqual(width, min_width, f"{ctor}: width={width} too small")
        self.assertGreaterEqual(height, min_height, f"{ctor}: height={height} too small")

    def _check_centered_near_origin(self, ctor: str, max_center_dist: float = 0.5) -> None:
        name = ctor.split("(")[0]
        spec = _spec(name, ctor)
        shape = shape_from_spec(spec, (0.0, 0.0))
        cx = (shape.bbox[0] + shape.bbox[2]) / 2
        cy = (shape.bbox[1] + shape.bbox[3]) / 2
        dist = math.sqrt(cx ** 2 + cy ** 2)
        self.assertLess(dist, max_center_dist,
                        f"{ctor}: center=({cx:.2f},{cy:.2f}) too far from origin")

    def _check_symmetric_x(self, ctor: str, tol: float = 0.05) -> None:
        name = ctor.split("(")[0]
        spec = _spec(name, ctor)
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertAlmostEqual(shape.bbox[0], -shape.bbox[2], delta=tol,
                               msg=f"{ctor}: not symmetric in x")

    # ── Arrow: positive width, small height, roughly centered ──

    def test_arrow_valid_bbox(self) -> None:
        self._check_valid_bbox("Arrow()", min_width=0.5)

    def test_double_arrow_valid_bbox(self) -> None:
        self._check_valid_bbox("DoubleArrow()", min_width=0.5)

    # ── DashedLine: same extent as Line ──

    def test_dashed_line_valid_bbox(self) -> None:
        self._check_valid_bbox("DashedLine()", min_width=1.5)

    # ── Vector: has a direction, nonzero width ──

    def test_vector_valid_bbox(self) -> None:
        self._check_valid_bbox("Vector()", min_width=0.5)

    # ── NumberLine: wide, thin ──

    def test_number_line_wide(self) -> None:
        name = "NumberLine"
        spec = _spec(name, "NumberLine()")
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertEqual(shape.backend, "manim_points")
        width = shape.bbox[2] - shape.bbox[0]
        self.assertGreater(width, 5.0, "NumberLine should be wide")

    # ── Axes: both axes, wide and tall ──

    def test_axes_spans_both_directions(self) -> None:
        spec = _spec("Axes", "Axes()")
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertEqual(shape.backend, "manim_points")
        width = shape.bbox[2] - shape.bbox[0]
        height = shape.bbox[3] - shape.bbox[1]
        self.assertGreater(width, 3.0)
        self.assertGreater(height, 2.0)

    # ── Star: centered, roughly symmetric ──

    def test_star_symmetric(self) -> None:
        self._check_symmetric_x("Star()")
        self._check_valid_bbox("Star()", min_width=1.0, min_height=1.0)

    # ── Cross: centered, symmetric ──

    def test_cross_symmetric(self) -> None:
        self._check_symmetric_x("Cross()")
        self._check_valid_bbox("Cross()", min_width=1.0, min_height=1.0)

    # ── Elbow: small, at origin ──

    def test_elbow_valid_bbox(self) -> None:
        self._check_valid_bbox("Elbow()")

    # ── AnnularSector: bounded by outer radius ──

    def test_annular_sector_bounded(self) -> None:
        spec = _spec("AnnularSector", "AnnularSector(inner_radius=0.5, outer_radius=1.5)")
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertEqual(shape.backend, "manim_points")
        for val in shape.bbox:
            self.assertLessEqual(abs(val), 1.5 + 0.1,
                                 f"AnnularSector bbox value {val} exceeds outer_radius=1.5")


# ═══════════════════════════════════════════════════════════════════════
# Part 4: FALLBACK BEHAVIOR
# When shape_from_spec can't construct the object, it returns a default
# 1x1 AABB. We verify:
# 1. It correctly identifies it can't construct (returns "aabb")
# 2. The fallback bbox is the expected 1x1 default (not garbage)
# 3. The fallback reason is informative
# ═══════════════════════════════════════════════════════════════════════

@unittest.skipUnless(import_manim() is not None, "manim not installed")
class BBoxFallbackTest(unittest.TestCase):
    def _check_fallback(self, ctor: str, reason: str) -> None:
        name = ctor.split("(")[0]
        spec = _spec(name, ctor)
        shape = shape_from_spec(spec, (0.0, 0.0))
        self.assertEqual(shape.backend, "aabb", f"{ctor}: expected fallback to aabb")
        self.assertEqual(shape.fallback_reason, reason)
        x0, y0, x1, y1 = shape.bbox
        self.assertAlmostEqual(x0, -0.5, delta=0.01, msg="fallback x0 should be -0.5")
        self.assertAlmostEqual(y0, -0.5, delta=0.01, msg="fallback y0 should be -0.5")
        self.assertAlmostEqual(x1, 0.5, delta=0.01, msg="fallback x1 should be 0.5")
        self.assertAlmostEqual(y1, 0.5, delta=0.01, msg="fallback y1 should be 0.5")

    def _check_fallback_with_offset(self, ctor: str, cx: float, cy: float) -> None:
        name = ctor.split("(")[0]
        spec = _spec(name, ctor)
        shape = shape_from_spec(spec, (cx, cy))
        self.assertEqual(shape.backend, "aabb")
        self.assertAlmostEqual(shape.bbox[0], cx - 0.5, delta=0.01)
        self.assertAlmostEqual(shape.bbox[1], cy - 0.5, delta=0.01)
        self.assertAlmostEqual(shape.bbox[2], cx + 0.5, delta=0.01)
        self.assertAlmostEqual(shape.bbox[3], cy + 0.5, delta=0.01)

    def test_nested_mobject_brace(self) -> None:
        self._check_fallback("Brace(Square())", "non_literal_constructor_args")

    def test_nested_mobject_surrounding_rect(self) -> None:
        self._check_fallback("SurroundingRectangle(Square())", "non_literal_constructor_args")

    def test_nested_mobject_bg_rect(self) -> None:
        self._check_fallback("BackgroundRectangle(Square())", "non_literal_constructor_args")

    def test_nested_mobject_underline(self) -> None:
        self._check_fallback("Underline(Square())", "non_literal_constructor_args")

    def test_variable_arg(self) -> None:
        self._check_fallback("Circle(radius=r)", "non_literal_constructor_args")

    def test_constructor_failed(self) -> None:
        self._check_fallback("Brace()", "constructor_failed")

    def test_constructor_failed_funcgraph(self) -> None:
        self._check_fallback("FunctionGraph()", "constructor_failed")

    def test_unknown_ctor(self) -> None:
        self._check_fallback("NotARealMobject()", "manim_ctor_not_found")

    def test_fallback_with_center_offset(self) -> None:
        self._check_fallback_with_offset("Circle(radius=r)", 3.0, 5.0)


if __name__ == "__main__":
    unittest.main()
