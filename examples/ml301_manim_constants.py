# 测试 Manim 常量的正确解析（UP, DOWN, LEFT, RIGHT, PI, TAU 等）。
# 使用 UP * 2 等表达式作为 shift 参数。
# 期望：能正确解析常量表达式并检测重叠。
from manim import *


class ManimConstants(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to(LEFT * 3)
        b.move_to(RIGHT * 3)
        # 两个对象从两侧移到中心
        self.play(
            a.animate.shift(RIGHT * 3),
            b.animate.shift(LEFT * 3),
        )
