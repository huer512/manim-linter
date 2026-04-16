# 用于验证 manim-linter Transform 动画检测（ML301）。
# 注意：由于当前实现中所有对象初始 center=(0,0)，Transform 的终点位置
# 无法静态获取，此示例展示的是当前实现的已知限制。
from manim import *


class TransformAnimation(Scene):
    def construct(self):
        circle = Circle(radius=1)
        square = Square(side_length=2)
        square.move_to([2, 0, 0])
        # Transform 将 circle 变成 square 形状，同时移动到 square 位置
        # 当前实现无法静态解析 square 的运行时位置
        self.play(Transform(circle, square))
