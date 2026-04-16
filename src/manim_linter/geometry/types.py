from __future__ import annotations

from dataclasses import dataclass


Point2D = tuple[float, float]
BBox = tuple[float, float, float, float]


@dataclass(slots=True)
class ShapeSample:
    points: list[Point2D]
    bbox: BBox
    backend: str
    fallback_reason: str | None = None
