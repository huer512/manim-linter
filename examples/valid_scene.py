# 用于验证 manim-linter 有效场景：应无任何诊断输出。
from manim import *


class ValidScene(Scene):
    def construct(self):
        # 两个相距足够远的对象，无重叠，无参数问题
        a = Square(side_length=1)
        b = Square(side_length=1)
        a.move_to([-2, 0, 0])
        b.move_to([2, 0, 0])
        self.play(Create(a), Create(b))
