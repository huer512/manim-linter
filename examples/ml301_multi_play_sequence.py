# 测试多 play 序列的状态追踪。
# 第一个 play 让 a 移到 (3,0)，与 b 不重叠。
# 第二个 play 让 b 移到 (3,0)，与 a 重叠。
# 期望：仅第二个 play 报 ML301。
from manim import *


class MultiPlaySequence(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([-3, 0, 0])
        b.move_to([3, 0, 0])
        # a 移到远处，不重叠
        self.play(a.animate.move_to([3, 0, 0]))
        # b 也移到同一位置，重叠
        self.play(b.animate.move_to([3, 0, 0]))
