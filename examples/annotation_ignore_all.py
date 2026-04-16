# 测试 # manim-lint: ignore 注解：忽略当前行所有诊断。
# 期望：第 10 行的 ML101 被抑制，第 12 行的 ML101 正常报出。
from manim import *


class AnnotationIgnoreAll(Scene):
    def construct(self):
        text = Text("hello")
        text.to_edge(LEFT, bad_kw=1)  # manim-lint: ignore
        text2 = Text("world")
        text2.to_edge(RIGHT, another_bad=1)
