# 用于验证 manim-linter ML201 诊断：已移除的参数。
# 注意：此示例的有效性取决于当前 manim 版本。
from manim import *


class RemovedParam(Scene):
    def construct(self):
        # t2c 参数在 Text 中已移除（0.19+），应报 ML201
        text = Text("Hello", t2c={"H": RED})
        self.add(text)
