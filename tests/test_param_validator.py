from __future__ import annotations

import inspect
import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.rules import param_validator


class DummyObj:
    def __init__(self, radius: float = 1.0) -> None:
        self.radius = radius


class ParamValidatorTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_import_manim = param_validator.import_manim
        self._orig_resolve_runtime_object = param_validator.resolve_runtime_object
        self._orig_get_signature = param_validator.get_signature
        self._orig_get_manim_version = param_validator.get_manim_version

        param_validator.import_manim = lambda: object()  # type: ignore[assignment]
        param_validator.get_manim_version = lambda: "0.20.1"  # type: ignore[assignment]
        param_validator.resolve_runtime_object = lambda qn: DummyObj if qn == "manim.Circle" else None  # type: ignore[assignment]

        # 用真实 callable 签名替代，避免依赖 manim 安装。
        param_validator.get_signature = lambda qn: inspect.signature(DummyObj) if qn == "manim.Circle" else None  # type: ignore[assignment]

    def tearDown(self) -> None:
        param_validator.import_manim = self._orig_import_manim  # type: ignore[assignment]
        param_validator.resolve_runtime_object = self._orig_resolve_runtime_object  # type: ignore[assignment]
        param_validator.get_signature = self._orig_get_signature  # type: ignore[assignment]
        param_validator.get_manim_version = self._orig_get_manim_version  # type: ignore[assignment]

    def test_unknown_keyword_reports_error(self) -> None:
        parsed = parse_source("from manim import Circle\nc = Circle(bad_arg=1)\n")
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertTrue(any(d.code == "ML101" for d in diagnostics))

    def test_valid_keyword_has_no_error(self) -> None:
        parsed = parse_source("from manim import Circle\nc = Circle(radius=2)\n")
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertFalse(any(d.severity.value == "error" for d in diagnostics))


if __name__ == "__main__":
    unittest.main()
