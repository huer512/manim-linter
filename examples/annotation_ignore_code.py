# 测试 # manim-lint: ignore[ML301] 注解：忽略特定规则。
# 期望：ML301 被抑制，但如果有 ML101 类问题则仍会报出。
from manim import *


class AnnotationIgnoreCode(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        self.play(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.1, 0, 0]))  # manim-lint: ignore[ML301]
