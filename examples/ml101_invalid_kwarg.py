# 用于验证 manim-linter ML101 诊断：无效关键字参数。
from manim import *


class InvalidKwarg(Scene):
    def construct(self):
        # Text.to_edge 不存在 bad_edge_kw 参数，应报 ML101
        text = Text("hello")
        text.to_edge(LEFT, bad_edge_kw=1)
        self.add(text)
