# 测试 Create 和 Uncreate 的可见性处理。
# Create(a) 使 a 可见，与 b 重叠。
# 之后 Uncreate(a) 使 a 不可见，b 移动不应再检测重叠。
# 期望：第一个 play 报 ML301，第二个 play 无 ML301（涉及 a）。
from manim import *


class CreateUncreate(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        b.move_to([0.5, 0, 0])
        self.play(Create(a), Create(b))
        self.play(Uncreate(a))
        self.play(b.animate.move_to([0, 0, 0]))
