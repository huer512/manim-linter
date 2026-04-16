# 测试 FadeIn(shift=...) 动画中的重叠检测。
# a 在原点，b 从右上方 FadeIn 并带有 shift 到原点。
# 期望：FadeIn 过程中检测到 a 与 b 重叠（ML301）。
from manim import *


class FadeInShiftOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        self.play(
            FadeIn(a),
            FadeIn(b, shift=DOWN * 0.5),
        )
