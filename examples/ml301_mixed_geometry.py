# 用于验证 manim-linter 混合几何类型重叠检测（ML301）。
# 测试不同构造函数的尺寸解析：Circle(radius=1) vs Rectangle(width=2, height=2)。
from manim import *


class MixedGeometry(Scene):
    def construct(self):
        # 圆心距0.5，半径1的圆与边长2的正方形存在重叠
        circle = Circle(radius=1)
        rect = Rectangle(width=2, height=2)
        self.play(
            circle.animate.move_to([-0.25, 0, 0]),
            rect.animate.move_to([0.25, 0, 0]),
        )
