# 测试 **kwargs 穿透分析：Circle 的 __init__ 接受 **kwargs 并传递给父类。
# 期望：color 是合法参数（穿透到 VMobject），not_a_real_param 应报 ML101。
from manim import *


class KwargsPassthrough(Scene):
    def construct(self):
        # color 通过 **kwargs 传递到 VMobject，合法
        c1 = Circle(radius=1, color=RED)

        # not_a_real_param 不在任何继承链中，应报 ML101
        c2 = Circle(radius=1, not_a_real_param=True)

        self.add(c1, c2)
