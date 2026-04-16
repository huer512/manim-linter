# 测试 to_edge 动画：两个对象同时移向同一边缘。
# 期望：移向同一方向时重叠，应报 ML301。
from manim import *


class ToEdgeOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([-2, 1, 0])
        b.move_to([-2, -1, 0])
        self.play(
            a.animate.to_edge(LEFT),
            b.animate.to_edge(LEFT),
        )
