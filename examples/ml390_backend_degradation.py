# 用于验证 manim-linter ML390 诊断：几何后端受控降级。
# 当构造参数含非字面值时，会回退到 AABB 后端，触发 ML390。
from manim import *


class BackendDegradation(Scene):
    def construct(self):
        # radius 使用变量（非字面值），无法静态解析，触发 AABB 回退
        r = 1.0  # 变量
        circle = Circle(radius=r)
        square = Square(side_length=2)
        self.play(
            circle.animate.move_to([-0.2, 0, 0]),
            square.animate.move_to([0.2, 0, 0]),
        )
