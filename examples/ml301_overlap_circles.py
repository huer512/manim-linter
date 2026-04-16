# 用于验证 manim-linter 遮挡检测（ML301）：两个圆形重叠场景。
from manim import *


class OverlapCircles(Scene):
    def construct(self):
        # 两个半径为1的圆，中心距0.5，存在明显重叠
        a = Circle(radius=1)
        b = Circle(radius=1)
        self.play(
            a.animate.move_to([-0.25, 0, 0]),
            b.animate.move_to([0.25, 0, 0]),
        )
