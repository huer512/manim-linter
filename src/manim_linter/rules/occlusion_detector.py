from __future__ import annotations

import ast
import math
from dataclasses import dataclass, field

from manim_linter.analysis.ast_parser import ParsedModule, safe_literal_eval
from manim_linter.geometry.animation_interpolator import (
    corner_target,
    edge_target,
    get_rate_func,
    interpolate_linear,
    interpolate_rotation,
    interpolate_scale,
)
from manim_linter.geometry.capability import (
    GEOMETRY_AABB,
    GEOMETRY_AUTO,
    GEOMETRY_MANIM_POINTS,
    pick_backend,
)
from manim_linter.geometry.manim_backend import ObjSpec, shape_from_spec
from manim_linter.geometry.overlap import (
    bbox_area,
    bbox_from_points,
    overlap_area_bbox,
    overlap_ratio_points,
    translate_points,
)
from manim_linter.geometry.types import Point2D, ShapeSample
from manim_linter.diagnostics import Diagnostic, Severity


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class ObjState:
    name: str
    center: tuple[float, float]
    default_points: list[Point2D]
    spec: ObjSpec
    z_index: float = 0.0
    visible: bool = True
    scale_factor: float = 1.0


@dataclass(slots=True)
class Motion:
    name: str
    start_center: tuple[float, float]
    end_center: tuple[float, float]
    rate_func_name: str | None = None
    motion_type: str = "linear"
    angle: float = 0.0
    about_point: tuple[float, float] = (0.0, 0.0)
    scale_factor: float = 1.0


@dataclass(slots=True)
class VisibilityChange:
    name: str
    visible: bool
    shift: tuple[float, float] | None = None


@dataclass(slots=True)
class BackendStats:
    total: int = 0
    manim_hits: int = 0
    fallback_reasons: dict[str, int] | None = None

    def __post_init__(self) -> None:
        if self.fallback_reasons is None:
            self.fallback_reasons = {}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_MANIM_CONSTANTS: dict[str, object] = {
    "PI": math.pi,
    "TAU": math.tau,
    "DEGREES": math.pi / 180,
    "ORIGIN": [0.0, 0.0, 0.0],
    "UP": [0.0, 1.0, 0.0],
    "DOWN": [0.0, -1.0, 0.0],
    "LEFT": [-1.0, 0.0, 0.0],
    "RIGHT": [1.0, 0.0, 0.0],
    "UL": [-1.0, 1.0, 0.0],
    "UR": [1.0, 1.0, 0.0],
    "DL": [-1.0, -1.0, 0.0],
    "DR": [1.0, -1.0, 0.0],
    "IN": [0.0, 0.0, -1.0],
    "OUT": [0.0, 0.0, 1.0],
    "RED": "#FC6255",
    "BLUE": "#58C4DD",
    "GREEN": "#83C167",
    "YELLOW": "#FFFF00",
    "WHITE": "#FFFFFF",
}


def _eval_manim_expr(node: ast.AST) -> object | None:
    """Evaluate an AST node, handling Manim constants and simple expressions."""
    result = safe_literal_eval(node)
    if result is not None:
        return result
    if isinstance(node, ast.Name) and node.id in _MANIM_CONSTANTS:
        return _MANIM_CONSTANTS[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _eval_manim_expr(node.operand)
        if isinstance(inner, (int, float)):
            return -inner
    if isinstance(node, ast.BinOp):
        left = _eval_manim_expr(node.left)
        right = _eval_manim_expr(node.right)
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right if right != 0 else None
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
        if isinstance(left, (list, tuple)) and isinstance(right, (int, float)):
            if isinstance(node.op, ast.Mult):
                return [v * right for v in left]
        if isinstance(left, (int, float)) and isinstance(right, (list, tuple)):
            if isinstance(node.op, ast.Mult):
                return [left * v for v in right]
        if isinstance(left, (list, tuple)) and isinstance(right, (list, tuple)):
            if isinstance(node.op, ast.Add) and len(left) == len(right):
                return [a + b for a, b in zip(left, right)]
            if isinstance(node.op, ast.Sub) and len(left) == len(right):
                return [a - b for a, b in zip(left, right)]
    return None


def _to_xy(value: object) -> tuple[float, float] | None:
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        x, y = value[0], value[1]
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            return float(x), float(y)
    return None


def _extract_float_kwarg(kw: dict[str, ast.AST], name: str) -> float | None:
    value = _eval_manim_expr(kw[name]) if name in kw else None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _extract_rate_func_name(call: ast.Call) -> str | None:
    """Try to extract the rate_func keyword argument name from an animation call."""
    for kw in call.keywords:
        if kw.arg == "rate_func" and isinstance(kw.value, ast.Name):
            return kw.value.id
    return None


def _resolve_direction_name(node: ast.AST) -> str | None:
    """Resolve a direction constant like UP, DOWN, LEFT, etc."""
    if isinstance(node, ast.Name):
        return node.id if node.id in {
            "UP", "DOWN", "LEFT", "RIGHT", "UL", "UR", "DL", "DR", "ORIGIN"
        } else None
    if isinstance(node, ast.Attribute):
        return node.attr if node.attr in {
            "UP", "DOWN", "LEFT", "RIGHT", "UL", "UR", "DL", "DR", "ORIGIN"
        } else None
    return None


def _default_size_from_ctor(call: ast.Call) -> tuple[float, float]:
    width = 1.0
    height = 1.0
    kw = {k.arg: k.value for k in call.keywords if k.arg is not None}
    radius = _extract_float_kwarg(kw, "radius")
    if radius is not None:
        width = radius * 2.0
        height = radius * 2.0
    side = _extract_float_kwarg(kw, "side_length")
    if side is not None:
        width = side
        height = side
    width_kw = _extract_float_kwarg(kw, "width")
    if width_kw is not None:
        width = width_kw
    height_kw = _extract_float_kwarg(kw, "height")
    if height_kw is not None:
        height = height_kw
    return (max(0.001, width), max(0.001, height))


def _rect_points_from_size(size: tuple[float, float]) -> list[Point2D]:
    w, h = size
    hw = w / 2.0
    hh = h / 2.0
    return [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]


# ---------------------------------------------------------------------------
# Build object states
# ---------------------------------------------------------------------------

def _build_object_states(parsed: ParsedModule) -> dict[str, ObjState]:
    states: dict[str, ObjState] = {}
    for assign in parsed.assignments:
        if not isinstance(assign.value, ast.Call):
            continue
        if isinstance(assign.value.func, ast.Name):
            ctor_name = assign.value.func.id
        elif isinstance(assign.value.func, ast.Attribute):
            ctor_name = assign.value.func.attr
        else:
            continue
        if ctor_name:
            size = _default_size_from_ctor(assign.value)
            default_points = _rect_points_from_size(size)
            states[assign.target_name] = ObjState(
                name=assign.target_name,
                center=(0.0, 0.0),
                default_points=default_points,
                spec=ObjSpec(
                    name=assign.target_name,
                    ctor_name=ctor_name,
                    ctor_call=assign.value,
                    fallback_points=default_points,
                ),
                z_index=0.0,
                visible=True,
            )
    for call in parsed.calls:
        if call.owner_name is None or call.owner_name not in states:
            continue
        if ".animate." in call.callee_repr:
            continue
        if call.callee_name == "set_z_index" and call.node.args:
            val = _eval_manim_expr(call.node.args[0])
            if isinstance(val, (int, float)):
                states[call.owner_name].z_index = float(val)
        elif call.callee_name == "move_to" and call.node.args:
            vec = _to_xy(_eval_manim_expr(call.node.args[0]))
            if vec is not None:
                states[call.owner_name].center = vec
        elif call.callee_name == "shift" and call.node.args:
            vec = _to_xy(_eval_manim_expr(call.node.args[0]))
            if vec is not None:
                c = states[call.owner_name].center
                states[call.owner_name].center = (c[0] + vec[0], c[1] + vec[1])
    return states


# ---------------------------------------------------------------------------
# Animation extraction
# ---------------------------------------------------------------------------

_CREATION_ANIMS = {
    "FadeIn", "Create", "Write", "DrawBorderThenFill",
    "GrowFromCenter", "SpinInFromNothing", "SpiralIn",
    "GrowArrow", "GrowFromEdge", "GrowFromPoint",
    "AddTextLetterByLetter", "AddTextWordByWord", "TypeWithCursor",
    "ShowIncreasingSubsets", "ShowSubmobjectsOneByOne",
}
_REMOVAL_ANIMS = {
    "FadeOut", "Uncreate", "ShrinkToCenter", "Unwrite",
    "RemoveTextLetterByLetter", "UntypeWithCursor",
}
_TRANSFORM_VARIANTS = {
    "Transform", "ReplacementTransform",
    "ClockwiseTransform", "CounterclockwiseTransform",
    "TransformFromCopy", "FadeTransform", "FadeTransformPieces",
    "TransformMatchingShapes", "TransformMatchingTex",
    "TransformAnimations",
}
_INDICATION_ANIMS = {
    "Indicate", "Circumscribe", "Flash", "FocusOn",
    "Wiggle", "ApplyWave", "ShowPassingFlash",
    "ShowPassingFlashWithThinningStrokeWidth", "Blink",
}
_COLOR_ANIMS = {"FadeToColor"}
_APPLY_ANIMS = {
    "ApplyFunction", "ApplyMatrix", "ApplyMethod",
    "ApplyComplexFunction", "ApplyPointwiseFunction",
    "ApplyPointwiseFunctionToCenter",
}
_UPDATER_ANIMS = {
    "UpdateFromFunc", "UpdateFromAlphaFunc",
    "MaintainPositionRelativeTo",
    "ChangingDecimal", "ChangeDecimalToValue",
}
_MOVEMENT_ANIMS = {
    "MoveAlongPath", "MoveToTarget", "Restore",
    "Homotopy", "ComplexHomotopy", "SmoothedVectorizedHomotopy",
    "PhaseFlow",
}
_NOOP_ANIMS = {"Wait", "Add"}
_SPEED_ANIMS = {"ChangeSpeed"}
_SPECIAL_ANIMS = {"Broadcast", "ShowPartial", "Rotating"}

ALL_KNOWN_ANIMS = (
    _CREATION_ANIMS | _REMOVAL_ANIMS | _TRANSFORM_VARIANTS |
    _INDICATION_ANIMS | _COLOR_ANIMS | _APPLY_ANIMS |
    _UPDATER_ANIMS | _MOVEMENT_ANIMS | _NOOP_ANIMS |
    _SPEED_ANIMS | _SPECIAL_ANIMS |
    {"Rotate", "ScaleInPlace", "Swap", "CyclicReplace",
     "AnimationGroup", "LaggedStart", "LaggedStartMap", "Succession"}
)


def _extract_transform_motion(anim: ast.Call, states: dict[str, ObjState]) -> Motion | None:
    if not isinstance(anim.func, ast.Name):
        return None
    if anim.func.id not in _TRANSFORM_VARIANTS or len(anim.args) < 2:
        return None
    src = anim.args[0]
    dst = anim.args[1]
    if not isinstance(src, ast.Name) or not isinstance(dst, ast.Name):
        return None
    src_state = states.get(src.id)
    dst_state = states.get(dst.id)
    if src_state is None or dst_state is None:
        return None
    return Motion(
        name=src.id,
        start_center=src_state.center,
        end_center=dst_state.center,
        rate_func_name=_extract_rate_func_name(anim),
    )


def _extract_rotate_motion(anim: ast.Call, states: dict[str, ObjState]) -> Motion | None:
    """Extract Rotate(mobject, angle, about_point=...) animation."""
    if not isinstance(anim.func, ast.Name) or anim.func.id != "Rotate":
        return None
    if len(anim.args) < 2:
        return None
    target = anim.args[0]
    if not isinstance(target, ast.Name) or target.id not in states:
        return None
    angle_val = _eval_manim_expr(anim.args[1])
    if not isinstance(angle_val, (int, float)):
        return None
    state = states[target.id]
    kw = {k.arg: k.value for k in anim.keywords if k.arg is not None}
    about_point = state.center
    if "about_point" in kw:
        ap = _to_xy(_eval_manim_expr(kw["about_point"]))
        if ap is not None:
            about_point = ap
    return Motion(
        name=target.id,
        start_center=state.center,
        end_center=state.center,
        rate_func_name=_extract_rate_func_name(anim),
        motion_type="rotation",
        angle=float(angle_val),
        about_point=about_point,
    )


def _extract_visibility_changes(anim: ast.Call, states: dict[str, ObjState]) -> list[VisibilityChange]:
    """Extract visibility changes from creation/removal animations."""
    if not isinstance(anim.func, ast.Name):
        return []
    changes: list[VisibilityChange] = []
    anim_name = anim.func.id

    if anim_name in _CREATION_ANIMS and anim.args:
        arg0 = anim.args[0]
        if isinstance(arg0, ast.Name) and arg0.id in states:
            shift_vec = None
            if anim_name == "FadeIn":
                kw = {k.arg: k.value for k in anim.keywords if k.arg is not None}
                if "shift" in kw:
                    shift_vec = _to_xy(_eval_manim_expr(kw["shift"]))
            changes.append(VisibilityChange(name=arg0.id, visible=True, shift=shift_vec))

    if anim_name in _REMOVAL_ANIMS and anim.args:
        arg0 = anim.args[0]
        if isinstance(arg0, ast.Name) and arg0.id in states:
            shift_vec = None
            if anim_name == "FadeOut":
                kw = {k.arg: k.value for k in anim.keywords if k.arg is not None}
                if "shift" in kw:
                    shift_vec = _to_xy(_eval_manim_expr(kw["shift"]))
            changes.append(VisibilityChange(name=arg0.id, visible=False, shift=shift_vec))

    return changes


def _extract_animate_motion(anim: ast.Call, states: dict[str, ObjState]) -> Motion | None:
    """Extract motions from the .animate API: move_to, shift, scale, rotate, to_edge, to_corner."""
    if not isinstance(anim.func, ast.Attribute):
        return None

    method_name = anim.func.attr
    owner = anim.func.value

    # Handle chained .animate calls (e.g. obj.animate.move_to(...))
    if isinstance(owner, ast.Attribute) and owner.attr == "animate" and isinstance(owner.value, ast.Name):
        obj_name = owner.value.id
    elif isinstance(owner, ast.Call) and isinstance(owner.func, ast.Attribute):
        # Chained: obj.animate.shift(...).scale(...)  -- take the outermost
        inner = owner.func.value
        while isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute):
            inner = inner.func.value
        if isinstance(inner, ast.Attribute) and inner.attr == "animate" and isinstance(inner.value, ast.Name):
            obj_name = inner.value.id
        else:
            return None
    else:
        return None

    state = states.get(obj_name)
    if state is None:
        return None

    if method_name == "move_to" and anim.args:
        vec = _to_xy(_eval_manim_expr(anim.args[0]))
        if vec is None:
            return None
        return Motion(name=obj_name, start_center=state.center, end_center=vec)

    if method_name == "shift" and anim.args:
        vec = _to_xy(_eval_manim_expr(anim.args[0]))
        if vec is None:
            return None
        end = (state.center[0] + vec[0], state.center[1] + vec[1])
        return Motion(name=obj_name, start_center=state.center, end_center=end)

    if method_name == "scale" and anim.args:
        factor = _eval_manim_expr(anim.args[0])
        if not isinstance(factor, (int, float)):
            return None
        return Motion(
            name=obj_name,
            start_center=state.center,
            end_center=state.center,
            motion_type="scale",
            scale_factor=float(factor),
        )

    if method_name == "rotate" and anim.args:
        angle_val = _eval_manim_expr(anim.args[0])
        if not isinstance(angle_val, (int, float)):
            return None
        about = state.center
        kw = {k.arg: k.value for k in anim.keywords if k.arg is not None}
        if "about_point" in kw:
            ap = _to_xy(_eval_manim_expr(kw["about_point"]))
            if ap is not None:
                about = ap
        return Motion(
            name=obj_name,
            start_center=state.center,
            end_center=state.center,
            motion_type="rotation",
            angle=float(angle_val),
            about_point=about,
        )

    if method_name == "to_edge" and anim.args:
        dir_name = _resolve_direction_name(anim.args[0])
        if dir_name is not None:
            kw = {k.arg: k.value for k in anim.keywords if k.arg is not None}
            buff = _extract_float_kwarg(kw, "buff") or 0.5
            target = edge_target(dir_name, buff)
            if target is not None:
                final = (
                    target[0] if target[0] != 0.0 else state.center[0],
                    target[1] if target[1] != 0.0 else state.center[1],
                )
                return Motion(name=obj_name, start_center=state.center, end_center=final)

    if method_name == "to_corner" and anim.args:
        dir_name = _resolve_direction_name(anim.args[0])
        if dir_name is not None:
            kw = {k.arg: k.value for k in anim.keywords if k.arg is not None}
            buff = _extract_float_kwarg(kw, "buff") or 0.5
            target = corner_target(dir_name, buff)
            if target is not None:
                return Motion(name=obj_name, start_center=state.center, end_center=target)

    return None


def _extract_animation_group_motions(
    anim: ast.Call, states: dict[str, ObjState]
) -> tuple[list[Motion], list[VisibilityChange]]:
    """Recursively extract motions from AnimationGroup/LaggedStart."""
    if not isinstance(anim.func, ast.Name):
        return [], []
    if anim.func.id not in {"AnimationGroup", "LaggedStart", "LaggedStartMap", "Succession"}:
        return [], []
    motions: list[Motion] = []
    vis_changes: list[VisibilityChange] = []
    for arg in anim.args:
        if isinstance(arg, ast.Call):
            m, v = _extract_all_from_anim(arg, states)
            motions.extend(m)
            vis_changes.extend(v)
    return motions, vis_changes


def _extract_scale_in_place(anim: ast.Call, states: dict[str, ObjState]) -> Motion | None:
    """Extract ScaleInPlace(mobject, scale_factor)."""
    if not isinstance(anim.func, ast.Name) or anim.func.id != "ScaleInPlace":
        return None
    if len(anim.args) < 2:
        return None
    target = anim.args[0]
    if not isinstance(target, ast.Name) or target.id not in states:
        return None
    factor = _eval_manim_expr(anim.args[1])
    if not isinstance(factor, (int, float)):
        return None
    state = states[target.id]
    return Motion(
        name=target.id,
        start_center=state.center,
        end_center=state.center,
        motion_type="scale",
        scale_factor=float(factor),
        rate_func_name=_extract_rate_func_name(anim),
    )


def _extract_swap_motion(anim: ast.Call, states: dict[str, ObjState]) -> list[Motion]:
    """Extract Swap(a, b) / CyclicReplace(a, b, c, ...)."""
    if not isinstance(anim.func, ast.Name):
        return []
    if anim.func.id not in {"Swap", "CyclicReplace"}:
        return []
    names = []
    for arg in anim.args:
        if isinstance(arg, ast.Name) and arg.id in states:
            names.append(arg.id)
        else:
            return []
    if len(names) < 2:
        return []
    motions = []
    centers = [states[n].center for n in names]
    shifted = centers[1:] + [centers[0]]
    for name, end_center in zip(names, shifted):
        motions.append(Motion(
            name=name,
            start_center=states[name].center,
            end_center=end_center,
            rate_func_name=_extract_rate_func_name(anim),
        ))
    return motions


def _extract_all_from_anim(
    anim: ast.Call, states: dict[str, ObjState]
) -> tuple[list[Motion], list[VisibilityChange]]:
    """Extract all motions and visibility changes from a single animation node."""
    motions: list[Motion] = []
    vis_changes: list[VisibilityChange] = []

    vis_changes.extend(_extract_visibility_changes(anim, states))

    transform = _extract_transform_motion(anim, states)
    if transform is not None:
        motions.append(transform)

    rotate = _extract_rotate_motion(anim, states)
    if rotate is not None:
        motions.append(rotate)

    animate = _extract_animate_motion(anim, states)
    if animate is not None:
        motions.append(animate)

    scale_ip = _extract_scale_in_place(anim, states)
    if scale_ip is not None:
        motions.append(scale_ip)

    motions.extend(_extract_swap_motion(anim, states))

    group_motions, group_vis = _extract_animation_group_motions(anim, states)
    motions.extend(group_motions)
    vis_changes.extend(group_vis)

    return motions, vis_changes


def _extract_motions(
    play_node_args: list[ast.AST], states: dict[str, ObjState]
) -> tuple[list[Motion], list[VisibilityChange]]:
    motions: list[Motion] = []
    vis_changes: list[VisibilityChange] = []
    for anim in play_node_args:
        if not isinstance(anim, ast.Call):
            continue
        m, v = _extract_all_from_anim(anim, states)
        motions.extend(m)
        vis_changes.extend(v)
    return motions, vis_changes


# ---------------------------------------------------------------------------
# Geometry sampling
# ---------------------------------------------------------------------------

def _sample_shape(state: ObjState, geometry_mode: str) -> ShapeSample:
    decision = pick_backend(geometry_mode)
    if decision.backend == GEOMETRY_MANIM_POINTS:
        shape = shape_from_spec(state.spec, state.center)
        if abs(state.scale_factor - 1.0) > 1e-9:
            scaled_pts = _scale_points(shape.points, state.scale_factor)
            return ShapeSample(
                points=scaled_pts,
                bbox=bbox_from_points(scaled_pts),
                backend=shape.backend,
                fallback_reason=shape.fallback_reason,
            )
        return shape
    pts = translate_points(state.default_points, state.center)
    return ShapeSample(
        points=pts,
        bbox=bbox_from_points(pts),
        backend=GEOMETRY_AABB,
        fallback_reason=decision.fallback_reason,
    )


def _scale_points(points: list[Point2D], factor: float) -> list[Point2D]:
    if abs(factor - 1.0) < 1e-9:
        return points
    return [(x * factor, y * factor) for x, y in points]


# ---------------------------------------------------------------------------
# Frame interpolation
# ---------------------------------------------------------------------------

def _interpolate_frame_states(
    states: dict[str, ObjState],
    motions: list[Motion],
    vis_changes: list[VisibilityChange],
    t: float,
) -> dict[str, ObjState]:
    frame_states = {
        name: ObjState(
            name=name,
            center=st.center,
            default_points=list(st.default_points),
            spec=st.spec,
            z_index=st.z_index,
            visible=st.visible,
            scale_factor=st.scale_factor,
        )
        for name, st in states.items()
    }

    for vc in vis_changes:
        st = frame_states.get(vc.name)
        if st is None:
            continue
        if vc.visible:
            st.visible = True
            if vc.shift is not None:
                rate = get_rate_func(None)
                alpha = rate(t)
                st.center = (
                    st.center[0] + vc.shift[0] * (1.0 - alpha),
                    st.center[1] + vc.shift[1] * (1.0 - alpha),
                )
        else:
            if t >= 1.0:
                st.visible = False
            if vc.shift is not None:
                rate = get_rate_func(None)
                alpha = rate(t)
                st.center = (
                    st.center[0] + vc.shift[0] * alpha,
                    st.center[1] + vc.shift[1] * alpha,
                )

    for motion in motions:
        st = frame_states.get(motion.name)
        if st is None:
            continue
        rate = get_rate_func(motion.rate_func_name)

        if motion.motion_type == "rotation":
            st.center = interpolate_rotation(
                motion.start_center, motion.about_point, motion.angle, t, rate
            )
        elif motion.motion_type == "scale":
            alpha = rate(t)
            cur_factor = 1.0 + (motion.scale_factor - 1.0) * alpha
            st.scale_factor = st.scale_factor * cur_factor
            st.default_points = _scale_points(st.default_points, cur_factor)
        else:
            st.center = interpolate_linear(motion.start_center, motion.end_center, t, rate)

    return frame_states


# ---------------------------------------------------------------------------
# Backend stats
# ---------------------------------------------------------------------------

def _track_backend_stats(shape: ShapeSample, stats: BackendStats) -> None:
    stats.total += 1
    if shape.backend == GEOMETRY_MANIM_POINTS:
        stats.manim_hits += 1
        return
    fallback_reason = shape.fallback_reason or "aabb_forced"
    assert stats.fallback_reasons is not None
    stats.fallback_reasons[fallback_reason] = stats.fallback_reasons.get(fallback_reason, 0) + 1


# ---------------------------------------------------------------------------
# Overlap checking
# ---------------------------------------------------------------------------

def _compute_overlap_ratio(shape_a: ShapeSample, shape_b: ShapeSample) -> tuple[float, str]:
    if shape_a.backend == GEOMETRY_MANIM_POINTS and shape_b.backend == GEOMETRY_MANIM_POINTS:
        return overlap_ratio_points(shape_a.points, shape_b.points), "points_convex"
    min_area = min(bbox_area(shape_a.bbox), bbox_area(shape_b.bbox))
    area_bbox = overlap_area_bbox(shape_a.bbox, shape_b.bbox)
    return area_bbox / max(1e-9, min_area), "aabb"


def _build_overlap_message(a: ObjState, b: ObjState, play_lineno: int, t: float, ratio: float) -> str:
    if a.z_index == b.z_index:
        return f"检测到重叠: '{a.name}' 与 '{b.name}' 在 play@{play_lineno} 的采样帧 t={t:.2f} 重叠比例 {ratio:.2%}。"
    top = a.name if a.z_index > b.z_index else b.name
    bottom = b.name if a.z_index > b.z_index else a.name
    return f"检测到可能遮挡: '{top}' 可能遮挡 '{bottom}'，play@{play_lineno} 采样帧 t={t:.2f}，重叠比例 {ratio:.2%}。"


def _check_pair_overlap(
    a: ObjState,
    b: ObjState,
    *,
    geometry_mode: str,
    overlap_area_ratio: float,
    play_lineno: int,
    play_col: int,
    t: float,
    file_path: str | None,
    stats: BackendStats,
) -> Diagnostic | None:
    shape_a = _sample_shape(a, geometry_mode)
    shape_b = _sample_shape(b, geometry_mode)
    _track_backend_stats(shape_a, stats)
    _track_backend_stats(shape_b, stats)
    if overlap_area_bbox(shape_a.bbox, shape_b.bbox) <= 0:
        return None
    ratio, precision_level = _compute_overlap_ratio(shape_a, shape_b)
    if ratio < overlap_area_ratio:
        return None
    both_manim = shape_a.backend == GEOMETRY_MANIM_POINTS and shape_b.backend == GEOMETRY_MANIM_POINTS
    message = _build_overlap_message(a, b, play_lineno, t, ratio)
    return Diagnostic(
        code="ML301",
        message=message,
        severity=Severity.WARNING,
        file_path=file_path,
        line=play_lineno,
        column=play_col,
        extra={
            "t": t,
            "overlap_ratio": ratio,
            "objects": [a.name, b.name],
            "geometry_backend": "manim_points" if both_manim else "aabb",
            "precision_level": precision_level,
            "fallback_reason": shape_a.fallback_reason or shape_b.fallback_reason,
        },
    )


def _build_backend_diagnostics(
    stats: BackendStats,
    geometry_mode: str,
    file_path: str | None,
    first_play_line: int = 1,
    first_play_col: int = 0,
) -> list[Diagnostic]:
    if stats.total <= 0:
        return []
    hit_rate = stats.manim_hits / float(stats.total)
    assert stats.fallback_reasons is not None
    if geometry_mode == GEOMETRY_MANIM_POINTS and hit_rate < 0.8:
        return [
            Diagnostic(
                code="ML391",
                message=(
                    "manim_points 几何后端命中率不足 80%，功能不可用。"
                    f"当前命中率 {hit_rate:.2%}，请修复后再启用。"
                ),
                severity=Severity.ERROR,
                file_path=file_path,
                line=first_play_line,
                column=first_play_col,
                extra={"backend_hit_rate": hit_rate, "fallback_reasons": stats.fallback_reasons},
            )
        ]
    if geometry_mode in {GEOMETRY_MANIM_POINTS, GEOMETRY_AUTO} and hit_rate < 1.0:
        return [
            Diagnostic(
                code="ML390",
                message=f"几何后端发生受控降级，manim_points 命中率 {hit_rate:.2%}。",
                severity=Severity.INFO,
                file_path=file_path,
                line=first_play_line,
                column=first_play_col,
                extra={"backend_hit_rate": hit_rate, "fallback_reasons": stats.fallback_reasons},
            )
        ]
    return []


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def detect_occlusions(
    parsed: ParsedModule,
    file_path: str | None = None,
    sample_count: int = 3,
    overlap_area_ratio: float = 0.02,
    geometry_mode: str = GEOMETRY_MANIM_POINTS,
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    if not parsed.play_calls:
        return diagnostics
    states = _build_object_states(parsed)
    if len(states) < 2:
        return diagnostics
    step_count = max(3, sample_count)
    stats = BackendStats()
    for play in parsed.play_calls:
        motions, vis_changes = _extract_motions(play.animation_nodes, states)
        if not motions and not vis_changes:
            continue
        for i in range(step_count):
            t = i / float(step_count - 1)
            frame_states = _interpolate_frame_states(states, motions, vis_changes, t)
            names = list(frame_states.keys())
            for idx, a_name in enumerate(names):
                a = frame_states[a_name]
                if not a.visible:
                    continue
                for b_name in names[idx + 1:]:
                    b = frame_states[b_name]
                    if not b.visible:
                        continue
                    diagnostic = _check_pair_overlap(
                        a,
                        b,
                        geometry_mode=geometry_mode,
                        overlap_area_ratio=overlap_area_ratio,
                        play_lineno=play.lineno,
                        play_col=play.col_offset,
                        t=t,
                        file_path=file_path,
                        stats=stats,
                    )
                    if diagnostic is not None:
                        diagnostics.append(diagnostic)

        for motion in motions:
            if motion.name in states:
                if motion.motion_type == "rotation":
                    states[motion.name].center = interpolate_rotation(
                        motion.start_center, motion.about_point, motion.angle, 1.0,
                    )
                elif motion.motion_type == "scale":
                    states[motion.name].scale_factor *= motion.scale_factor
                    states[motion.name].default_points = _scale_points(
                        states[motion.name].default_points, motion.scale_factor
                    )
                else:
                    states[motion.name].center = motion.end_center

        for vc in vis_changes:
            if vc.name in states:
                states[vc.name].visible = vc.visible
                if vc.shift is not None:
                    c = states[vc.name].center
                    states[vc.name].center = (c[0] + vc.shift[0], c[1] + vc.shift[1])

    first_play = parsed.play_calls[0]
    diagnostics.extend(_build_backend_diagnostics(
        stats, geometry_mode, file_path,
        first_play_line=first_play.lineno,
        first_play_col=first_play.col_offset,
    ))
    return diagnostics
