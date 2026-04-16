# 用于验证 manim-linter ML001 诊断：语法错误。
# 此文件包含语法错误，linter 应报 ML001。
from manim import *


class SyntaxErrorExample(Scene):
    def construct(self):
        circle = Circle()
        # 缺少冒号，语法错误
        self.play(Create(circle)
