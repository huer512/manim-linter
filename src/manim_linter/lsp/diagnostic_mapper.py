from __future__ import annotations

from dataclasses import dataclass

from manim_linter.diagnostics import Diagnostic, Severity


@dataclass(slots=True)
class LspDiagnosticLite:
    range: dict
    severity: int
    code: str
    source: str
    message: str


_SEVERITY_TO_LSP = {
    Severity.ERROR: 1,
    Severity.WARNING: 2,
    Severity.INFO: 3,
}


def _severity_to_lsp(sev: Severity) -> int:
    return _SEVERITY_TO_LSP[sev]


def to_lsp_lite(diag: Diagnostic) -> LspDiagnosticLite:
    line = max(0, (diag.line or 1) - 1)
    col = max(0, diag.column or 0)
    end_line = max(0, (diag.end_line or (diag.line or 1)) - 1)
    end_col = diag.end_column if diag.end_column is not None else col + 1
    return LspDiagnosticLite(
        range={
            "start": {"line": line, "character": col},
            "end": {"line": end_line, "character": end_col},
        },
        severity=_severity_to_lsp(diag.severity),
        code=diag.code,
        source="manim-linter",
        message=diag.message,
    )
