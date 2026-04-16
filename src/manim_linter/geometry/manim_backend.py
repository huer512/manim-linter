from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Any

from manim_linter.analysis.ast_parser import safe_literal_eval
from manim_linter.geometry.overlap import bbox_from_points, translate_points
from manim_linter.geometry.types import BBox, Point2D, ShapeSample
from manim_linter.manim_api.introspection import resolve_runtime_object


@dataclass(slots=True)
class ObjSpec:
    name: str
    ctor_name: str
    ctor_call: ast.Call
    fallback_points: list[Point2D]


def _build_args(call: ast.Call) -> tuple[list[Any], dict[str, Any]] | None:
    args: list[Any] = []
    kwargs: dict[str, Any] = {}
    for arg in call.args:
        value = safe_literal_eval(arg)
        if value is None:
            return None
        args.append(value)
    for kw in call.keywords:
        if kw.arg is None:
            return None
        value = safe_literal_eval(kw.value)
        if value is None:
            return None
        kwargs[kw.arg] = value
    return args, kwargs


def _extract_points2d(raw_points: Any) -> list[Point2D]:
    points: list[Point2D] = []
    for p in raw_points:
        if len(p) < 2:
            continue
        x = float(p[0])
        y = float(p[1])
        points.append((x, y))
    return points


def _bbox_from_manim_bbox(bb: Any) -> tuple[list[Point2D], BBox] | None:
    """Extract corner points from Mobject.get_bounding_box() result.

    The return is a 3x3 ndarray: [min_point, mid_point, max_point].
    """
    try:
        if len(bb) < 2:
            return None
        min_pt = bb[0]
        max_pt = bb[2] if len(bb) >= 3 else bb[1]
        x0, y0 = float(min_pt[0]), float(min_pt[1])
        x1, y1 = float(max_pt[0]), float(max_pt[1])
        corners: list[Point2D] = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        bbox: BBox = (x0, y0, x1, y1)
        return corners, bbox
    except (TypeError, IndexError, ValueError):
        return None


def _fallback_shape(spec: ObjSpec, center: tuple[float, float], reason: str) -> ShapeSample:
    points = translate_points(spec.fallback_points, center)
    return ShapeSample(
        points=points,
        bbox=bbox_from_points(points),
        backend="aabb",
        fallback_reason=reason,
    )


def shape_from_spec(spec: ObjSpec, center: tuple[float, float]) -> ShapeSample:
    runtime_obj = resolve_runtime_object(f"manim.{spec.ctor_name}")
    if runtime_obj is None:
        return _fallback_shape(spec, center, "manim_ctor_not_found")
    args_and_kwargs = _build_args(spec.ctor_call)
    if args_and_kwargs is None:
        return _fallback_shape(spec, center, "non_literal_constructor_args")
    args, kwargs = args_and_kwargs
    try:
        mobj = runtime_obj(*args, **kwargs)
    except Exception:
        return _fallback_shape(spec, center, "constructor_failed")

    # Strategy 1: get_bounding_box() -- most reliable, returns [min, mid, max]
    bbox_getter = getattr(mobj, "get_bounding_box", None)
    if bbox_getter is not None:
        try:
            bb = bbox_getter()
            result = _bbox_from_manim_bbox(bb)
            if result is not None:
                corners, bbox = result
                pts = translate_points(corners, center)
                return ShapeSample(
                    points=pts,
                    bbox=bbox_from_points(pts),
                    backend="manim_points",
                )
        except Exception:
            pass

    # Strategy 2: boundary/point getters for precise convex shape
    for getter_name in ("get_points_defining_boundary", "get_all_points", "get_points"):
        getter = getattr(mobj, getter_name, None)
        if getter is None:
            continue
        try:
            points_raw = getter()
            candidates = _extract_points2d(points_raw)
        except Exception:
            candidates = []
        if candidates:
            points = translate_points(candidates, center)
            return ShapeSample(
                points=points,
                bbox=bbox_from_points(points),
                backend="manim_points",
            )

    # Strategy 3: critical points for Text/MathTex etc.
    try:
        import numpy as np
        get_cp = getattr(mobj, "get_critical_point", None)
        if get_cp is not None:
            ul = get_cp(np.array([-1, 1, 0]))
            dr = get_cp(np.array([1, -1, 0]))
            x0, y0 = float(ul[0]), float(ul[1])
            x1, y1 = float(dr[0]), float(dr[1])
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            pts = translate_points(corners, center)
            return ShapeSample(
                points=pts,
                bbox=bbox_from_points(pts),
                backend="manim_points",
            )
    except Exception:
        pass

    return _fallback_shape(spec, center, "manim_geometry_unavailable")
