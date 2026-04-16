# 用于验证 manim-linter 遮挡/重叠检测（ML301）。
from manim import *

class OverlapSmoke(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        self.play(a.animate.move_to([0, 0, 0]), b.animate.move_to([0.2, 0, 0]))
