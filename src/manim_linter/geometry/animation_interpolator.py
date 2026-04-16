"""Animation interpolation with optional Manim rate_functions integration."""

from __future__ import annotations

import math
from typing import Callable

from manim_linter.geometry.types import Point2D


def _try_import_rate_func(name: str) -> Callable[[float], float] | None:
    try:
        from manim.utils.rate_functions import smooth, linear, there_and_back, rush_into, rush_from
        mapping = {
            "smooth": smooth,
            "linear": linear,
            "there_and_back": there_and_back,
            "rush_into": rush_into,
            "rush_from": rush_from,
        }
        return mapping.get(name)
    except Exception:
        return None


def get_rate_func(name: str | None) -> Callable[[float], float]:
    """Return a rate function by name, falling back to a builtin smooth approximation."""
    if name is None:
        name = "smooth"
    runtime_func = _try_import_rate_func(name)
    if runtime_func is not None:
        return runtime_func
    return _BUILTIN_RATE_FUNCS.get(name, _builtin_smooth)


def _builtin_linear(t: float) -> float:
    return t


def _builtin_smooth(t: float) -> float:
    """Attempt to mirror manim's smooth (based on a smoothstep)."""
    s = max(0.0, min(1.0, t))
    return s * s * (3.0 - 2.0 * s)


def _builtin_there_and_back(t: float) -> float:
    s = max(0.0, min(1.0, t))
    return _builtin_smooth(1.0 - abs(2.0 * s - 1.0))


_BUILTIN_RATE_FUNCS: dict[str, Callable[[float], float]] = {
    "linear": _builtin_linear,
    "smooth": _builtin_smooth,
    "there_and_back": _builtin_there_and_back,
}


def interpolate_linear(
    start: tuple[float, float],
    end: tuple[float, float],
    t: float,
    rate_func: Callable[[float], float] | None = None,
) -> tuple[float, float]:
    alpha = (rate_func or _builtin_smooth)(t)
    return (
        start[0] + (end[0] - start[0]) * alpha,
        start[1] + (end[1] - start[1]) * alpha,
    )


def interpolate_rotation(
    center: tuple[float, float],
    about_point: tuple[float, float],
    angle: float,
    t: float,
    rate_func: Callable[[float], float] | None = None,
) -> tuple[float, float]:
    """Interpolate a rotation around *about_point* by *angle* radians."""
    alpha = (rate_func or _builtin_smooth)(t)
    cur_angle = angle * alpha
    dx = center[0] - about_point[0]
    dy = center[1] - about_point[1]
    cos_a = math.cos(cur_angle)
    sin_a = math.sin(cur_angle)
    return (
        about_point[0] + dx * cos_a - dy * sin_a,
        about_point[1] + dx * sin_a + dy * cos_a,
    )


def interpolate_scale(
    original_size: tuple[float, float],
    scale_factor: float,
    t: float,
    rate_func: Callable[[float], float] | None = None,
) -> tuple[float, float]:
    """Return interpolated (width, height) during a scale animation."""
    alpha = (rate_func or _builtin_smooth)(t)
    factor = 1.0 + (scale_factor - 1.0) * alpha
    return (original_size[0] * factor, original_size[1] * factor)


# Manim direction constants (fallback values when manim is not installed)
_DIRECTION_MAP: dict[str, tuple[float, float]] = {
    "UP": (0.0, 1.0),
    "DOWN": (0.0, -1.0),
    "LEFT": (-1.0, 0.0),
    "RIGHT": (1.0, 0.0),
    "UL": (-1.0, 1.0),
    "UR": (1.0, 1.0),
    "DL": (-1.0, -1.0),
    "DR": (1.0, -1.0),
    "ORIGIN": (0.0, 0.0),
}

# Manim default frame half-dimensions
_FRAME_X_RADIUS = 7.111111
_FRAME_Y_RADIUS = 4.0
_DEFAULT_MOBJECT_TO_EDGE_BUFFER = 0.5


def edge_target(direction_name: str, buff: float = _DEFAULT_MOBJECT_TO_EDGE_BUFFER) -> tuple[float, float] | None:
    """Compute the target center for ``to_edge(direction)``."""
    d = _DIRECTION_MAP.get(direction_name)
    if d is None:
        return None
    x = d[0] * (_FRAME_X_RADIUS - buff) if d[0] != 0 else 0.0
    y = d[1] * (_FRAME_Y_RADIUS - buff) if d[1] != 0 else 0.0
    return (x, y)


def corner_target(direction_name: str, buff: float = _DEFAULT_MOBJECT_TO_EDGE_BUFFER) -> tuple[float, float] | None:
    """Compute the target center for ``to_corner(direction)``."""
    d = _DIRECTION_MAP.get(direction_name)
    if d is None:
        return None
    x = d[0] * (_FRAME_X_RADIUS - buff) if d[0] != 0 else 0.0
    y = d[1] * (_FRAME_Y_RADIUS - buff) if d[1] != 0 else 0.0
    return (x, y)
