# 测试 animate.rotate 动画：a 和 b 相距较远，旋转不会导致重叠。
# 期望：无 ML301。
from manim import *


class AnimateRotate(Scene):
    def construct(self):
        a = Square(side_length=1)
        b = Square(side_length=1)
        a.move_to([-3, 0, 0])
        b.move_to([3, 0, 0])
        self.play(
            a.animate.rotate(PI / 4),
            b.animate.rotate(-PI / 4),
        )
