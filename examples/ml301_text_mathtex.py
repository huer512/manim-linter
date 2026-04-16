# 测试 Text 和 MathTex 对象的重叠检测。
# 两个文本对象在同一位置。
# 期望：检测到 ML301。
from manim import *


class TextMathTexOverlap(Scene):
    def construct(self):
        text = Text("Hello World", font_size=48)
        formula = MathTex(r"\int_0^1 x \, dx", font_size=48)
        self.play(
            Write(text),
            Write(formula),
        )
