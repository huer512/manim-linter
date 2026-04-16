# 常见问题

## 找不到 `manim-lint` 或 `manim-lint-lsp`

**处理：**

1. 确认已激活虚拟环境：`which manim-lint`（Windows：`where manim-lint`）。
2. 未激活时使用：`uv run manim-lint --help`。
3. 重新安装：`uv pip install -e .`。

## 提示未安装 Manim / 参数检查不可用

**现象：** 诊断中出现 `ML000` 或与 `manim` 缺失相关的提示。

**处理：** 在同一虚拟环境中安装带 Manim 的可选依赖：

```bash
uv pip install -e ".[dev]"
```

或：

```bash
uv pip install manim
```

亦可参考 [Manim 官方安装文档](https://docs.manim.community/en/installation.html)。

## `uv pip install -e ".[dev]"` 失败：`manimpango` 编译报错（含 `__pyx_vectorcallfunc`）

**原因：** 当前虚拟环境使用了 **Python 3.14**（日志里可能出现 `cpython-3.14` 或 `3.14t`）。Manim 的传递依赖 **manimpango** 在该版本上常需本地编译且易失败，与 Cython/ABI 尚未完全对齐有关。

**处理（推荐）：** 用 **Python 3.12**（或 3.11 / 3.13）重建环境后再装 `[dev]`：

```bash
deactivate 2>/dev/null || true
rm -rf .venv
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"
```

**验证 Python 版本：**

```bash
python -V
# 应为 3.10.x–3.13.x（本项目 pyproject 中 requires-python 上限为 <3.14）
```

Windows 删除 `.venv` 后同样用 `uv venv --python 3.12` 再 `uv pip install -e ".[dev]"`。

## `ML391`：manim_points 命中率不足

**现象：** 使用 `--occlusion-geometry manim_points` 时出现 error，提示命中率低于 80%。

**处理：**

1. 确认已安装 Manim，且脚本能静态构造常见图元（字面量参数）。
2. 临时使用：`--occlusion-geometry aabb` 做遮挡相关检查（精度不同）。
3. 详见 [cli-usage.md](cli-usage.md) 中的 `--occlusion-geometry` 说明。

## `**kwargs` 穿透分析相关

**现象：** 某些 `**kwargs` 参数报了 `ML101`，但实际是合法的。

**原因：** 穿透分析最多追踪 3 层继承链，且仅处理常见的 `super().__init__(**kwargs)` 模式。若 kwargs 被动态使用（如 `kwargs.pop("key")`），分析会放弃追踪。

**处理：**

- 使用注解语法抑制误报：`# manim-lint: ignore[ML101]`
- 若频繁出现，可在 [GitHub Issues](https://github.com/your-org/manim-linter/issues) 反馈

## 注解语法不生效

**处理：**

1. 确认注解格式正确：`# manim-lint: ignore`（注意冒号后有空格）
2. `ignore-next-line` 作用于下一行，不是当前行
3. `ignore-overlap(a, b)` 中的名称必须与代码中的变量名完全一致
4. 详见 [cli-usage.md](cli-usage.md#注解语法)

## LSP 无诊断或启动失败

**处理：**

1. 终端执行：`manim-lint-lsp` 是否因缺少 `pygls` 报错；若有：`uv pip install -e .`。
2. 编辑器里语言服务器命令是否指向 **正确 venv 下的 `manim-lint-lsp`**。
3. 查看 [lsp-setup.md](lsp-setup.md) 与 [editor-examples.md](editor-examples.md)。

## 退出码非 0

**说明：** 存在 **error** 级别诊断时，CLI 通常为退出码 `1`。

**处理：** 根据终端输出修正脚本或依赖；仅 warning/info 时若仍为 0 则属正常（无 error）。

## Windows 路径问题

**处理：** 任务或配置中的路径使用 `\\` 或 `/`，并与 `Scripts\` 下的 `.exe` 名称一致。

## 仍无法解决

请携带以下信息排查：

- 操作系统与 Python 版本
- `manim-lint --help` 输出
- `uv pip list | grep -i manim`（或等价命令）
- 完整报错文本
