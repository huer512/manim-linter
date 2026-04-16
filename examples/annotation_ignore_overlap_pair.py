# 测试 # manim-lint: ignore-overlap(a, b) 注解：忽略指定对象对的重叠。
# 有三个对象 a, b, c 在同一位置。
# 忽略 a 和 b 之间的重叠，但 a-c 和 b-c 仍应报出。
from manim import *


class AnnotationIgnoreOverlapPair(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        c = Square(side_length=2)
        self.play(  # manim-lint: ignore-overlap(a, b)
            a.animate.move_to([0, 0, 0]),
            b.animate.move_to([0.1, 0, 0]),
            c.animate.move_to([0.2, 0, 0]),
        )
