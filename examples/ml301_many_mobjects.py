# 测试多个对象的重叠检测（N^2 对比）。
# 5 个对象在不同位置，部分重叠。
# 期望：仅重叠对报 ML301，不重叠的不报。
from manim import *


class ManyMobjects(Scene):
    def construct(self):
        a = Circle(radius=0.5)
        b = Circle(radius=0.5)
        c = Circle(radius=0.5)
        d = Circle(radius=0.5)
        e = Circle(radius=0.5)
        a.move_to([-2, 0, 0])
        b.move_to([-1, 0, 0])
        c.move_to([0, 0, 0])
        d.move_to([1, 0, 0])
        e.move_to([2, 0, 0])
        # a 和 b 移向 (-0.5, 0)，会重叠
        # d 和 e 移向 (0.5, 0)，也会重叠
        # 但 a-b 组和 d-e 组之间不重叠
        self.play(
            a.animate.move_to([-0.5, 0, 0]),
            b.animate.move_to([-0.5, 0, 0]),
            c.animate.move_to([0, 2, 0]),
            d.animate.move_to([0.5, 0, 0]),
            e.animate.move_to([0.5, 0, 0]),
        )
