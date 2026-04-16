# 测试 AnimationGroup 中的重叠检测。
# 两个对象在 AnimationGroup 内同时移向原点。
# 期望：检测到 ML301。
from manim import *


class AnimGroupOverlap(Scene):
    def construct(self):
        a = Square(side_length=2)
        b = Square(side_length=2)
        a.move_to([-1, 0, 0])
        b.move_to([1, 0, 0])
        self.play(AnimationGroup(
            a.animate.move_to([0, 0, 0]),
            b.animate.move_to([0, 0, 0]),
        ))
