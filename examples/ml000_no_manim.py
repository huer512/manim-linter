# 用于验证 manim-linter ML000 诊断：manim 未安装时的提示。
# 此示例本身不触发 ML000，仅作为无 manim 环境下的行为参考。
from manim import *


class NoManimInstalled(Scene):
    def construct(self):
        circle = Circle()
        self.add(circle)
