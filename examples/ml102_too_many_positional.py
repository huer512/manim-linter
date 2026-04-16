# 用于验证 manim-linter ML102 诊断：位置参数过多。
from manim import *


class TooManyPositional(Scene):
    def construct(self):
        # Line 的签名通常为 Line(start, end, ...)，第三个参数 color 应为关键字
        # 此例展示过多位置参数的情况
        line = Line(UP, DOWN, RED)
        self.add(line)
