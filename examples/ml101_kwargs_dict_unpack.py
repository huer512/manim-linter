# 测试调用方使用 **dict_var 解包的情况。
# 期望：opts 中 "bad_key" 不在 Circle 接受的参数中，应报 ML101。
from manim import *


class KwargsDictUnpack(Scene):
    def construct(self):
        opts = {"color": RED, "bad_key": True}
        c = Circle(**opts)
        self.add(c)
