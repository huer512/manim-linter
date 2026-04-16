# 用于验证 manim-linter z_index 遮挡检测（ML301）。
# 当两个对象重叠但 z_index 不同时，应报告"可能遮挡"而非"重叠"。
from manim import *


class ZIndexOcclusion(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([-0.2, 0, 0])
        b.move_to([0.2, 0, 0])
        # 设置不同 z_index，a 在上层
        a.set_z_index(10)
        b.set_z_index(1)
        self.play(a, b)
