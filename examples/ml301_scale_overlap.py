# 测试 animate.scale 动画：a 在原点放大到 4 倍，b 在 (1.5, 0)。
# 放大后 a 会覆盖 b 的位置。
# 期望：在 t=1.0 时检测到重叠（ML301）。
from manim import *


class ScaleOverlap(Scene):
    def construct(self):
        a = Square(side_length=1)
        b = Square(side_length=1)
        b.move_to([1.5, 0, 0])
        self.play(a.animate.scale(4), b.animate.move_to([1.5, 0, 0]))
