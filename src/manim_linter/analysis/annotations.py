"""Parse ``# manim-lint: ...`` suppression comments from source code."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


_INLINE_RE = re.compile(
    r"#\s*manim-lint:\s*"
    r"(?P<action>ignore(?:-next-line)?)"
    r"(?!-)"
    r"(?:\[(?P<codes>[A-Z0-9,\s]+)\])?"
    r"(?:\s*$)?",
)

_OVERLAP_RE = re.compile(
    r"#\s*manim-lint:\s*ignore-overlap\(\s*"
    r"(?P<a>[A-Za-z_]\w*)\s*,\s*"
    r"(?P<b>[A-Za-z_]\w*)\s*\)",
)

ALL_CODES = "__all__"


@dataclass(slots=True)
class Suppression:
    codes: frozenset[str]
    overlap_pairs: frozenset[tuple[str, str]] = field(default_factory=frozenset)


def parse_suppressions(source: str) -> dict[int, Suppression]:
    """Return a mapping of ``line_number -> Suppression`` from source comments.

    Line numbers are 1-based, matching AST conventions.
    """
    suppressions: dict[int, Suppression] = {}
    lines = source.splitlines()

    for line_idx, line_text in enumerate(lines, start=1):
        _parse_overlap(line_idx, line_text, suppressions)
        _parse_inline(line_idx, line_text, suppressions)

    return suppressions


def _parse_inline(line_no: int, text: str, out: dict[int, Suppression]) -> None:
    m = _INLINE_RE.search(text)
    if m is None:
        return
    action = m.group("action")
    codes_str = m.group("codes")

    if codes_str:
        codes = frozenset(c.strip() for c in codes_str.split(",") if c.strip())
    else:
        codes = frozenset({ALL_CODES})

    target_line = line_no + 1 if action == "ignore-next-line" else line_no
    _merge_suppression(out, target_line, codes)


def _parse_overlap(line_no: int, text: str, out: dict[int, Suppression]) -> None:
    m = _OVERLAP_RE.search(text)
    if m is None:
        return
    a = m.group("a")
    b = m.group("b")
    pair = (min(a, b), max(a, b))
    existing = out.get(line_no)
    if existing is not None:
        out[line_no] = Suppression(
            codes=existing.codes,
            overlap_pairs=existing.overlap_pairs | frozenset({pair}),
        )
    else:
        out[line_no] = Suppression(
            codes=frozenset(),
            overlap_pairs=frozenset({pair}),
        )


def _merge_suppression(
    out: dict[int, Suppression], line: int, codes: frozenset[str]
) -> None:
    existing = out.get(line)
    if existing is not None:
        out[line] = Suppression(
            codes=existing.codes | codes,
            overlap_pairs=existing.overlap_pairs,
        )
    else:
        out[line] = Suppression(codes=codes)


def is_suppressed(
    suppression_map: dict[int, Suppression],
    line: int | None,
    code: str,
    extra: dict | None = None,
) -> bool:
    """Check if a diagnostic at *line* with *code* is suppressed."""
    if line is None:
        return False
    suppression = suppression_map.get(line)
    if suppression is None:
        return False

    if ALL_CODES in suppression.codes:
        return True
    if code in suppression.codes:
        return True

    if code == "ML301" and extra and suppression.overlap_pairs:
        objects = extra.get("objects", [])
        if len(objects) == 2:
            pair = (min(objects[0], objects[1]), max(objects[0], objects[1]))
            if pair in suppression.overlap_pairs:
                return True

    return False
