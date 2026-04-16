from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from manim_linter.engine import LintOptions, lint_file
from manim_linter.geometry.capability import VALID_GEOMETRY_MODES


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Lint Manim Python scripts.")
    parser.add_argument("path", help="Path to a Python file.")
    parser.add_argument("--sample-count", type=int, default=3, help="Sampling points for occlusion checks.")
    parser.add_argument(
        "--overlap-area-ratio",
        type=float,
        default=0.02,
        help="Minimum overlap area ratio to report occlusion warnings.",
    )
    parser.add_argument(
        "--occlusion-geometry",
        choices=tuple(sorted(VALID_GEOMETRY_MODES)),
        default="manim_points",
        help="Geometry backend mode for occlusion checks.",
    )
    parser.add_argument("--json", action="store_true", help="Print diagnostics as JSON.")
    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    options = LintOptions(
        sample_count=args.sample_count,
        overlap_area_ratio=args.overlap_area_ratio,
        occlusion_geometry=args.occlusion_geometry,
    )
    result = lint_file(args.path, options=options)
    if args.json:
        payload = {
            "manim_version": result.manim_version,
            "diagnostics": [asdict(d) for d in result.diagnostics],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    else:
        print(f"manim_version={result.manim_version or 'unknown'}")
        if not result.diagnostics:
            print("No issues found.")
        for diag in result.diagnostics:
            loc = f"{diag.file_path}:{diag.line}:{diag.column}" if diag.file_path else "<memory>"
            print(f"{loc} [{diag.severity.value}] {diag.code}: {diag.message}")
    return 1 if result.has_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
