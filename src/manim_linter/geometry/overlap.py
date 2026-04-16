from __future__ import annotations

from manim_linter.geometry.types import BBox, Point2D


def translate_points(points: list[Point2D], center: tuple[float, float]) -> list[Point2D]:
    cx, cy = center
    return [(x + cx, y + cy) for x, y in points]


def bbox_from_points(points: list[Point2D]) -> BBox:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


def bbox_area(bbox: BBox) -> float:
    width = max(0.0, bbox[2] - bbox[0])
    height = max(0.0, bbox[3] - bbox[1])
    return width * height


def overlap_area_bbox(a: BBox, b: BBox) -> float:
    left = max(a[0], b[0])
    bottom = max(a[1], b[1])
    right = min(a[2], b[2])
    top = min(a[3], b[3])
    if right <= left or top <= bottom:
        return 0.0
    return (right - left) * (top - bottom)


def _polygon_area(poly: list[Point2D]) -> float:
    if len(poly) < 3:
        return 0.0
    area = 0.0
    for (x1, y1), (x2, y2) in zip(poly, [*poly[1:], poly[0]]):
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def _inside(p: Point2D, edge_start: Point2D, edge_end: Point2D) -> bool:
    return ((edge_end[0] - edge_start[0]) * (p[1] - edge_start[1]) - (edge_end[1] - edge_start[1]) * (p[0] - edge_start[0])) >= 0.0


def _intersection(p1: Point2D, p2: Point2D, q1: Point2D, q2: Point2D) -> Point2D:
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = q1
    x4, y4 = q2
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-9:
        return p2
    det1 = x1 * y2 - y1 * x2
    det2 = x3 * y4 - y3 * x4
    x = (det1 * (x3 - x4) - (x1 - x2) * det2) / denom
    y = (det1 * (y3 - y4) - (y1 - y2) * det2) / denom
    return (x, y)


def convex_clip(subject: list[Point2D], clipper: list[Point2D]) -> list[Point2D]:
    if len(subject) < 3 or len(clipper) < 3:
        return []
    output = list(subject)
    for i in range(len(clipper)):
        input_list = output
        output = []
        if not input_list:
            break
        edge_start = clipper[i]
        edge_end = clipper[(i + 1) % len(clipper)]
        s = input_list[-1]
        for e in input_list:
            if _inside(e, edge_start, edge_end):
                if not _inside(s, edge_start, edge_end):
                    output.append(_intersection(s, e, edge_start, edge_end))
                output.append(e)
            elif _inside(s, edge_start, edge_end):
                output.append(_intersection(s, e, edge_start, edge_end))
            s = e
    return output


def overlap_ratio_points(points_a: list[Point2D], points_b: list[Point2D]) -> float:
    if len(points_a) < 3 or len(points_b) < 3:
        return 0.0
    inter_poly = convex_clip(points_a, points_b)
    inter_area = _polygon_area(inter_poly)
    if inter_area <= 0:
        return 0.0
    area_a = _polygon_area(points_a)
    area_b = _polygon_area(points_b)
    min_area = min(area_a, area_b)
    if min_area <= 1e-9:
        return 0.0
    return inter_area / min_area
