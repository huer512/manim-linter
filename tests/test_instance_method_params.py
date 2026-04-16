from __future__ import annotations

import inspect
import unittest

from manim_linter.analysis.ast_parser import parse_source
from manim_linter.manim_api import introspection
from manim_linter.rules import param_validator


class SceneStub:
    def play(self, *args, run_time: float = 1.0) -> None:
        del args, run_time


class TextStub:
    def to_edge(self, direction, buff: float = 0.5) -> None:
        del direction, buff


class WriteStub:
    def __init__(self, text: str = "") -> None:
        self.text = text


class InstanceMethodParamsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_import_manim = param_validator.import_manim
        self._orig_resolve_runtime_object = param_validator.resolve_runtime_object
        self._orig_get_signature = param_validator.get_signature
        self._orig_get_manim_version = param_validator.get_manim_version
        self._orig_scene_method = introspection.resolve_scene_method_qualified_name
        self._orig_method_on_class = introspection.resolve_method_on_class

        param_validator.import_manim = lambda: object()  # type: ignore[assignment]
        param_validator.get_manim_version = lambda: "0.20.1"  # type: ignore[assignment]

        def fake_resolve_scene(mn: str) -> str | None:
            return "manim.Scene.play" if mn == "play" else None

        def fake_resolve_method_on_class(cls_qn: str, mn: str) -> str | None:
            if cls_qn == "manim.Text" and mn == "to_edge":
                return "manim.Text.to_edge"
            return None

        introspection.resolve_scene_method_qualified_name = fake_resolve_scene  # type: ignore[assignment]
        introspection.resolve_method_on_class = fake_resolve_method_on_class  # type: ignore[assignment]

        def fake_resolve_runtime(qn: str):
            if qn == "manim.Scene.play":
                return SceneStub.play
            if qn == "manim.Write":
                return WriteStub
            if qn == "manim.Text.to_edge":
                return TextStub.to_edge
            return None

        def fake_get_signature(qn: str):
            obj = fake_resolve_runtime(qn)
            if obj is None:
                return None
            try:
                return inspect.signature(obj)
            except (TypeError, ValueError):
                return None

        param_validator.resolve_runtime_object = fake_resolve_runtime  # type: ignore[assignment]
        param_validator.get_signature = fake_get_signature  # type: ignore[assignment]

    def tearDown(self) -> None:
        param_validator.import_manim = self._orig_import_manim  # type: ignore[assignment]
        param_validator.resolve_runtime_object = self._orig_resolve_runtime_object  # type: ignore[assignment]
        param_validator.get_signature = self._orig_get_signature  # type: ignore[assignment]
        param_validator.get_manim_version = self._orig_get_manim_version  # type: ignore[assignment]
        introspection.resolve_scene_method_qualified_name = self._orig_scene_method  # type: ignore[assignment]
        introspection.resolve_method_on_class = self._orig_method_on_class  # type: ignore[assignment]

    def test_self_play_bad_keyword_ml101(self) -> None:
        src = """
from manim import Scene, Write

class Foo(Scene):
    def construct(self):
        self.play(Write("x"), bogus_play_kw=1)
"""
        parsed = parse_source(src)
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertTrue(any(d.code == "ML101" and "bogus_play_kw" in d.message for d in diagnostics))

    def test_nested_write_and_play_two_calls(self) -> None:
        src = """
from manim import Scene, Write

class Foo(Scene):
    def construct(self):
        self.play(Write("x", bad_write_kw=1))
"""
        parsed = parse_source(src)
        self.assertEqual(len(parsed.calls), 2)
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertTrue(any(d.code == "ML101" and "bad_write_kw" in d.message for d in diagnostics))
        play_ml101 = [d for d in diagnostics if d.code == "ML101" and "manim.Scene.play" in d.message]
        self.assertEqual(play_ml101, [])

    def test_var_ctor_to_edge_bad_keyword(self) -> None:
        src = """
from manim import Scene, Text

class Foo(Scene):
    def construct(self):
        t = Text("hi")
        t.to_edge(LEFT, bad_edge_kw=1)
"""
        parsed = parse_source(src)
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertTrue(any(d.code == "ML101" and "bad_edge_kw" in d.message for d in diagnostics))

    def test_instance_resolve_runtime_missing_no_ml100(self) -> None:
        """实例路径解析出限定名但运行时对象缺失时不应发 ML100。"""
        src = """
from manim import Scene, Write

class Foo(Scene):
    def construct(self):
        self.play(Write("x"))
"""

        def resolve_no_scene_play(qn: str):
            if qn == "manim.Scene.play":
                return None
            if qn == "manim.Write":
                return WriteStub
            return None

        def get_sig(qn: str):
            obj = resolve_no_scene_play(qn)
            if obj is None:
                return None
            return inspect.signature(obj)

        param_validator.resolve_runtime_object = resolve_no_scene_play  # type: ignore[assignment]
        param_validator.get_signature = get_sig  # type: ignore[assignment]

        parsed = parse_source(src)
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertFalse(any(d.code == "ML100" for d in diagnostics))


@unittest.skipUnless(introspection.import_manim() is not None, "manim 未安装，跳过集成测试")
class InstanceMethodParamsIntegrationTest(unittest.TestCase):
    def test_real_manim_self_play_resolves(self) -> None:
        src = """
from manim import Scene, Write

class Foo(Scene):
    def construct(self):
        self.play(Write("x"), run_time=0.5)
"""
        parsed = parse_source(src)
        diagnostics = param_validator.validate_params(parsed, file_path="demo.py")
        self.assertFalse(any(d.code == "ML100" for d in diagnostics))
        self.assertFalse(any(d.severity.value == "error" and d.code.startswith("ML1") for d in diagnostics))


if __name__ == "__main__":
    unittest.main()
