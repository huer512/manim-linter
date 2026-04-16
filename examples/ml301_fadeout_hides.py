# 测试 FadeOut 后对象不参与后续重叠检测。
# 第一个 play：FadeOut(a)，a 变为不可见。
# 第二个 play：b 移向原点，a 不可见故不应报重叠。
# 期望：第二个 play 无 ML301。
from manim import *


class FadeOutHides(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        b.move_to([3, 0, 0])
        self.play(FadeOut(a))
        self.play(b.animate.move_to([0, 0, 0]))
