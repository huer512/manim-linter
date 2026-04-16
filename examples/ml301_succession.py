# 测试 Succession（序列动画）中的重叠检测。
# a 先移到 (0,0)，然后 b 也移到 (0,0)。
# 期望：检测到 ML301。
from manim import *


class SuccessionOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([-3, 0, 0])
        b.move_to([3, 0, 0])
        self.play(Succession(
            a.animate.move_to([0, 0, 0]),
            b.animate.move_to([0, 0, 0]),
        ))
