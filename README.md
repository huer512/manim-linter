# manim-linter

面向 Manim 脚本的命令行检查工具与 LSP 服务：参数校验、遮挡检测、行级注解抑制、编辑器实时诊断。

## 三分钟上手

**前置条件：** Python **3.10–3.13**（安装 Manim 与 `pip install -e ".[dev]"` 时推荐 **3.12**）；已安装 [uv](https://docs.astral.sh/uv/)（推荐）或 pip。当前不支持在 **Python 3.14** 下通过 `[dev]` 安装 Manim（依赖链构建问题，见 [troubleshooting](docs/troubleshooting.md)）。

```bash
cd manim-linter
uv venv --python 3.10
source .venv/bin/activate          # Windows: .venv\Scripts\activate
# 含 Manim（推荐，用于参数校验与几何遮挡）：uv pip install -e ".[dev]"
uv pip install -e .
manim-lint path/to/scene.py
```

详细步骤见 [docs/quickstart.md](docs/quickstart.md)。

## 文档导航


| 文档                                 | 说明                                                          |
| ---------------------------------- | ----------------------------------------------------------- |
| [快速开始](docs/quickstart.md)         | uv 环境、首次安装、运行检查                                             |
| [uv 工作流](docs/uv-workflow.md)      | 虚拟环境、同步依赖、升级与重建                                             |
| [CLI 使用](docs/cli-usage.md)        | 全部参数与常用命令示例                                                 |
| [LSP 设置](docs/lsp-setup.md)        | 实时诊断、启动方式                                                   |
| [编辑器配置示例](docs/editor-examples.md) | VS Code / Cursor：`launch.json`、`tasks.json`、`settings.json` |
| [常见问题](docs/troubleshooting.md)    | 报错与处理步骤                                                     |


## 常用命令

```bash
# 检查（参数校验 + 遮挡分析）
manim-lint scene.py

# JSON 输出
manim-lint scene.py --occlusion-geometry manim_points --json

# LSP（stdio，供编辑器接入）
manim-lint-lsp
```

## 注解语法

在源代码中使用 `# manim-lint: ignore` 系列注解可以抑制特定诊断：

```python
c = Circle(bad_kw=1)  # manim-lint: ignore
c = Circle(bad_kw=1)  # manim-lint: ignore[ML101]
self.play(...)         # manim-lint: ignore-overlap(a, b)

# manim-lint: ignore-next-line[ML301]
self.play(...)
```

详见 [docs/cli-usage.md](docs/cli-usage.md#注解语法)。

## 相关链接

- [Manim Community 文档](https://docs.manim.community/en/stable/)
- [Reference Manual](https://docs.manim.community/en/reference.html)

