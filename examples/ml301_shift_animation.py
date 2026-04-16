# 用于验证 manim-linter shift 动画位移检测（ML301）。
# shift 的目标位置可从 AST 静态解析，应正确检测运动过程中的重叠。
from manim import *


class ShiftAnimation(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        b.move_to([2.5, 0, 0])
        self.play(
            a.animate.move_to([0.5, 0, 0]),
            b.animate.move_to([0.5, 0, 0]),
        )
