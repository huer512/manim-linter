# 用于验证 manim-linter 无重叠检测：两个正方形相距很远，应无 ML301 警告。
from manim import *


class NoOverlap(Scene):
    def construct(self):
        # 两个边长为2的正方形，中心距5，无重叠
        a = Square(side_length=2)
        b = Square(side_length=2)
        self.play(
            a.animate.move_to([-2.5, 0, 0]),
            b.animate.move_to([2.5, 0, 0]),
        )
