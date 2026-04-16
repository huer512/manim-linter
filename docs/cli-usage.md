# CLI 使用说明

命令：`manim-lint`

## 基本用法

```bash
manim-lint <文件路径> [选项]
```

示例：

```bash
manim-lint ./scenes/demo.py
```

## 参数一览

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `path` | 要检查的 Python 文件路径（位置参数） | （必填） |
| `--sample-count` | 遮挡采样点数 | `3` |
| `--overlap-area-ratio` | 判定重叠的面积比例阈值 | `0.02` |
| `--occlusion-geometry` | 几何后端：`auto` / `aabb` / `manim_points` | `manim_points` |
| `--json` | 以 JSON 输出诊断 | 关闭 |

查看帮助：

```bash
manim-lint --help
```

## 场景示例

### 默认检查（参数校验 + 遮挡分析）

```bash
manim-lint scene.py
```

### 指定几何后端 + JSON

```bash
manim-lint scene.py --occlusion-geometry manim_points --json
```

### 提高遮挡采样密度

```bash
manim-lint scene.py --sample-count 8 --overlap-area-ratio 0.01
```

### 调试时使用纯包围盒几何（不依赖 Manim 点集）

```bash
manim-lint scene.py --occlusion-geometry aabb
```

## 退出码

- `0`：无 **error** 级别诊断
- 非 `0`（通常为 `1`）：存在至少一条 **error** 级别诊断

## 输出说明（非 JSON）

- 首行：`manim_version=...`
- 每条诊断：`文件:行:列 [级别] 代码: 消息`

诊断定位精确到关键字参数所在行列（而非仅调用起始位置），便于编辑器跳转。

## `**kwargs` 穿透分析

当被检查函数签名包含 `**kwargs` 时，linter 不再直接跳过未知关键字检测，而是：

1. 通过 `inspect.getsource()` 获取函数源码
2. AST 分析 `**kwargs` 的传递方向（如 `super().__init__(**kwargs)`）
3. 递归校验下游函数的签名（最多 3 层深度）
4. 若穿透分析确认下游函数不接受该参数，报 `ML101`

调用方使用 `**dict_var` 解包时，若变量可追溯到同作用域的字典字面量，也会提取键名进行校验。

## 注解语法

在源码注释中使用 `# manim-lint:` 前缀抑制特定诊断：

### 忽略当前行所有诊断

```python
c = Circle(bad_kw=1)  # manim-lint: ignore
```

### 忽略当前行特定规则

```python
c = Circle(bad_kw=1)  # manim-lint: ignore[ML101]
```

### 忽略多条规则

```python
self.play(...)  # manim-lint: ignore[ML101,ML301]
```

### 忽略指定 mobject 对的重叠检测

```python
self.play(a.animate.move_to([0,0,0]))  # manim-lint: ignore-overlap(a, b)
```

### 忽略下一行

```python
# manim-lint: ignore-next-line
c = Circle(bad_kw=1)

# manim-lint: ignore-next-line[ML301]
self.play(...)
```

## 支持的动画类型（遮挡检测）

遮挡分析器能提取以下动画的运动轨迹：

| 动画 | 说明 |
|------|------|
| `Transform` / `ReplacementTransform` | 源到目标的位移 |
| `FadeIn` / `FadeOut` | 可见性切换，支持 `shift=` 参数 |
| `Create` / `Write` / `DrawBorderThenFill` | 创建动画，标记可见 |
| `Uncreate` / `ShrinkToCenter` / `Unwrite` | 移除动画，标记不可见 |
| `GrowFromCenter` / `SpinInFromNothing` | 创建动画 |
| `Rotate(obj, angle, about_point=...)` | 圆弧旋转轨迹 |
| `obj.animate.move_to(...)` | 位移 |
| `obj.animate.shift(...)` | 位移 |
| `obj.animate.scale(...)` | 缩放 |
| `obj.animate.rotate(...)` | 旋转 |
| `obj.animate.to_edge(...)` | 移到边缘 |
| `obj.animate.to_corner(...)` | 移到角落 |
| `AnimationGroup` / `LaggedStart` / `Succession` | 递归解析内部动画 |

动画插值默认使用 Manim 的 `smooth` rate function（若安装了 Manim 则使用真实实现，否则使用内置近似）。

## 实例方法参数检查（`self.play` / `mobj.xxx`）

在已安装 Manim 且能解析运行时对象的前提下，除原有的「裸名 / `manim.X` 构造函数」调用外，还会对以下情况做与 `inspect.signature` 一致的关键字参数与位置参数个数检查：

- **Scene 子类**中、首参为 `self` 的方法里，对 **`self.<方法>(...)`** 会尝试解析为 **`manim.Scene.<方法>`**（例如 `self.play` → `manim.Scene.play`）。
- 在同一**函数体**内，对 **`变量 = SomeCtor(...)`** 且 `SomeCtor` 能解析为 `manim.*` 类时，后续的 **`变量.<方法>(...)`** 会先尝试 **`manim.<类>.<方法>`**，不存在时再尝试 **`manim.Mobject.<方法>`**。

## 相关文档

- [quickstart.md](quickstart.md)
- [troubleshooting.md](troubleshooting.md)
