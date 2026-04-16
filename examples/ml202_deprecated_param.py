# 用于验证 manim-linter ML202 诊断：已弃用的参数。
# 注意：此示例的有效性取决于当前 manim 版本。
from manim import *


class DeprecatedParam(Scene):
    def construct(self):
        # t2c 参数在 0.19 版本弃用，应报 ML202
        text = Text("Hello", t2c={"H": RED})
        self.add(text)
