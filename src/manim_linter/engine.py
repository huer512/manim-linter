from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from manim_linter.analysis.annotations import is_suppressed, parse_suppressions
from manim_linter.analysis.ast_parser import parse_source
from manim_linter.diagnostics import Diagnostic, LintResult, Severity
from manim_linter.geometry.capability import GEOMETRY_MANIM_POINTS
from manim_linter.manim_api.introspection import get_manim_version
from manim_linter.rules.occlusion_detector import detect_occlusions
from manim_linter.rules.param_validator import validate_params


@dataclass(slots=True)
class LintOptions:
    sample_count: int = 3
    overlap_area_ratio: float = 0.02
    occlusion_geometry: str = GEOMETRY_MANIM_POINTS


_RESULT_CACHE: dict[tuple[str, int, float, str], LintResult] = {}


def _cache_key(source: str, options: LintOptions) -> tuple[str, int, float, str]:
    source_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    return (
        source_hash,
        options.sample_count,
        options.overlap_area_ratio,
        options.occlusion_geometry,
    )


def lint_source(source: str, file_path: str | None = None, options: LintOptions | None = None) -> LintResult:
    opts = options or LintOptions()
    key = _cache_key(source, opts)
    cached = _RESULT_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        parsed = parse_source(source)
    except SyntaxError as exc:
        result = LintResult(
            diagnostics=[
                Diagnostic(
                    code="ML001",
                    message=f"语法错误: {exc.msg}",
                    severity=Severity.ERROR,
                    file_path=file_path,
                    line=exc.lineno or 1,
                    column=(exc.offset or 1) - 1,
                )
            ],
            manim_version=get_manim_version(),
        )
        _RESULT_CACHE[key] = result
        return result
    suppressions = parse_suppressions(source)
    diagnostics: list[Diagnostic] = []
    diagnostics.extend(validate_params(parsed, file_path=file_path))
    diagnostics.extend(
        detect_occlusions(
            parsed,
            file_path=file_path,
            sample_count=max(3, opts.sample_count),
            overlap_area_ratio=opts.overlap_area_ratio,
            geometry_mode=opts.occlusion_geometry,
        )
    )
    if suppressions:
        diagnostics = [
            d for d in diagnostics
            if not is_suppressed(suppressions, d.line, d.code, d.extra)
        ]
    result = LintResult(diagnostics=diagnostics, manim_version=get_manim_version())
    _RESULT_CACHE[key] = result
    return result


def lint_file(path: str | Path, options: LintOptions | None = None) -> LintResult:
    file_path = Path(path)
    source = file_path.read_text(encoding="utf-8")
    return lint_source(source, file_path=str(file_path), options=options)
