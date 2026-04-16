# 综合测试：模拟一个真实的 Manim 场景，覆盖多种动画类型和交互。
# 包含：Create、FadeIn、Transform、move_to、shift、Rotate、FadeOut、scale、
#       to_edge、AnimationGroup、set_z_index。
# 期望：检测到多处重叠，展示完整分析能力。
from manim import *


class ComplexScene(Scene):
    def construct(self):
        # 创建对象
        title = Text("Complex Scene")
        circle = Circle(radius=1, color=RED)
        square = Square(side_length=2, color=BLUE)
        triangle = Triangle(color=GREEN)

        # 标题显示在上方
        title.move_to([0, 3, 0])

        # 第一段：创建对象
        self.play(Create(circle), Create(square))

        # 第二段：移动到不同位置
        self.play(
            circle.animate.move_to([-3, 0, 0]),
            square.animate.move_to([3, 0, 0]),
        )

        # 第三段：旋转 + 缩放（不重叠）
        self.play(
            circle.animate.scale(1.5),
            Rotate(square, PI / 4),
        )

        # 第四段：Transform circle -> triangle（在同一位置）
        self.play(Transform(circle, triangle))

        # 第五段：两个对象同时移向中心（会重叠）
        self.play(
            circle.animate.move_to([0, 0, 0]),
            square.animate.move_to([0, 0, 0]),
        )

        # 第六段：FadeOut
        self.play(FadeOut(circle), FadeOut(square))
