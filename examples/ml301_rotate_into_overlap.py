# 测试 Rotate 动画：a 绕原点旋转 PI，从 (2,0) 旋转到 (-2,0)。
# b 在 (-2,0)。旋转过程中 a 会最终到达 b 的位置。
# 期望：在 t=1.0 时检测到重叠（ML301）。
from manim import *


class RotateIntoOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([2, 0, 0])
        b.move_to([-2, 0, 0])
        self.play(Rotate(a, PI, about_point=[0, 0, 0]))
