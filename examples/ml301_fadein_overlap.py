# 用于验证 manim-linter ML301 诊断：FadeIn 动画中的重叠。
# FadeIn 将对象标记为 visible，与已存在对象重叠时应检测。
from manim import *


class FadeinOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([-0.2, 0, 0])
        b.move_to([0.2, 0, 0])
        self.add(a)
        # FadeIn 将 b 标记为 visible，与 a 重叠
        self.play(FadeIn(b))
