# 测试 # manim-lint: ignore-next-line 注解。
# 期望：第 11 行的 ML101 被抑制。
from manim import *


class AnnotationIgnoreNextLine(Scene):
    def construct(self):
        text = Text("hello")
        # manim-lint: ignore-next-line[ML101]
        text.to_edge(LEFT, bad_kw=1)
        text.to_edge(RIGHT, another_bad=1)
