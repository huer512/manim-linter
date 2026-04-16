from __future__ import annotations

from dataclasses import dataclass

from manim_linter.manim_api.introspection import import_manim


GEOMETRY_AUTO = "auto"
GEOMETRY_AABB = "aabb"
GEOMETRY_MANIM_POINTS = "manim_points"
VALID_GEOMETRY_MODES = {GEOMETRY_AUTO, GEOMETRY_AABB, GEOMETRY_MANIM_POINTS}


@dataclass(slots=True)
class BackendDecision:
    backend: str
    fallback_reason: str | None = None


def pick_backend(mode: str) -> BackendDecision:
    if mode not in VALID_GEOMETRY_MODES:
        return BackendDecision(backend=GEOMETRY_AABB, fallback_reason="invalid_geometry_mode")
    if mode == GEOMETRY_AABB:
        return BackendDecision(backend=GEOMETRY_AABB)
    has_manim = import_manim() is not None
    if has_manim:
        return BackendDecision(backend=GEOMETRY_MANIM_POINTS)
    return BackendDecision(backend=GEOMETRY_AABB, fallback_reason="manim_not_installed")
