# 测试 to_corner 动画：两个对象移向不同角落。
# 期望：目标位置相距足够远，无 ML301。
from manim import *


class ToCornerSeparate(Scene):
    def construct(self):
        a = Square(side_length=1)
        b = Square(side_length=1)
        self.play(
            a.animate.to_corner(UL),
            b.animate.to_corner(DR),
        )
