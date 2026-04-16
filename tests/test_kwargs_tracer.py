from __future__ import annotations

import inspect
import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.analysis import kwargs_tracer
from manim_linter.rules import param_validator


class DummyBase:
    def __init__(self, color: str = "red", fill_opacity: float = 0.0) -> None:
        self.color = color
        self.fill_opacity = fill_opacity


class DummyChild(DummyBase):
    def __init__(self, radius: float = 1.0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.radius = radius


class CollectAcceptedKeywordsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_get_sig = kwargs_tracer.get_signature
        self._orig_get_source = kwargs_tracer.get_source_code
        self._orig_resolve = kwargs_tracer.resolve_runtime_object

        def fake_get_sig(qn: str):
            mapping = {
                "manim.DummyChild": DummyChild,
                "manim.DummyChild.__init__": DummyChild.__init__,
                "manim.DummyBase.__init__": DummyBase.__init__,
            }
            obj = mapping.get(qn)
            if obj is None:
                return None
            try:
                return inspect.signature(obj)
            except (TypeError, ValueError):
                return None

        def fake_get_source(qn: str):
            mapping = {
                "manim.DummyChild": DummyChild,
                "manim.DummyChild.__init__": DummyChild.__init__,
            }
            obj = mapping.get(qn)
            if obj is None:
                return None
            try:
                return inspect.getsource(obj)
            except (TypeError, OSError):
                return None

        def fake_resolve(qn: str):
            mapping = {
                "manim.DummyChild": DummyChild,
                "manim.DummyBase": DummyBase,
                "manim.DummyBase.__init__": DummyBase.__init__,
            }
            return mapping.get(qn)

        kwargs_tracer.get_signature = fake_get_sig  # type: ignore[assignment]
        kwargs_tracer.get_source_code = fake_get_source  # type: ignore[assignment]
        kwargs_tracer.resolve_runtime_object = fake_resolve  # type: ignore[assignment]
        kwargs_tracer.collect_accepted_keywords.cache_clear()

    def tearDown(self) -> None:
        kwargs_tracer.get_signature = self._orig_get_sig  # type: ignore[assignment]
        kwargs_tracer.get_source_code = self._orig_get_source  # type: ignore[assignment]
        kwargs_tracer.resolve_runtime_object = self._orig_resolve  # type: ignore[assignment]
        kwargs_tracer.collect_accepted_keywords.cache_clear()

    def test_no_var_keyword_returns_explicit(self) -> None:
        result = kwargs_tracer.collect_accepted_keywords("manim.DummyBase.__init__")
        self.assertIsNotNone(result)
        self.assertIn("color", result)
        self.assertIn("fill_opacity", result)


class ResolveDictLiteralKeysTest(unittest.TestCase):
    def test_tracks_dict_literal(self) -> None:
        source = 'opts = {"color": "red", "radius": 1.0}\nc = Circle(**opts)\n'
        parsed = parse_source(source)
        import ast
        call_node = parsed.calls[0].node
        unpack_kw = [kw for kw in call_node.keywords if kw.arg is None]
        self.assertTrue(len(unpack_kw) > 0)
        result = kwargs_tracer.resolve_dict_literal_keys(
            unpack_kw[0].value, parsed.assignments
        )
        self.assertIsNotNone(result)
        self.assertEqual(result, {"color", "radius"})

    def test_non_dict_returns_none(self) -> None:
        source = "opts = get_opts()\nc = Circle(**opts)\n"
        parsed = parse_source(source)
        call_node = parsed.calls[0].node
        unpack_kw = [kw for kw in call_node.keywords if kw.arg is None]
        if unpack_kw:
            result = kwargs_tracer.resolve_dict_literal_keys(
                unpack_kw[0].value, parsed.assignments
            )
            self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
