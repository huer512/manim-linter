# 测试 LaggedStart 中的重叠检测。
# 多个对象依次 FadeIn 到重叠位置。
# 期望：检测到 ML301。
from manim import *


class LaggedStartOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        c = Square(side_length=2)
        self.play(LaggedStart(
            FadeIn(a),
            FadeIn(b),
            FadeIn(c),
        ))
