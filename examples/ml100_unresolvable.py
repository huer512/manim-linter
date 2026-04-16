# 用于验证 manim-linter ML100 诊断：无法解析的 Manim 对象。
from manim import *


class Unresolvable(Scene):
    def construct(self):
        # UnknownClass 无法解析为 manim 对象，应报 ML100
        obj = UnknownClass()
        self.add(obj)
