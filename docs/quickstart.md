# 快速开始

本页说明如何用 **uv** 创建环境、安装 **manim-linter**、并对一个 Manim 脚本完成首次检查。

## 前置条件

- Python **3.10 或更高**
- 已安装 **uv**（[安装说明](https://docs.astral.sh/uv/getting-started/installation/)）

若需参数反射与几何遮挡等能力，请安装 **带 Manim 的开发依赖**（PyPI 当前最新版 `manim`）：

```bash
uv pip install -e ".[dev]"
```

或先装本包再单独 `uv pip install manim`。官方说明见 [Manim 安装](https://docs.manim.community/en/installation.html)。

## 步骤 1：进入项目目录

```bash
cd /path/to/manim-linter
```

## 步骤 2：创建并激活虚拟环境

若后续要安装 **`[dev]`（含 Manim）**，请固定 **Python 3.12**（或 3.11 / 3.13），避免使用 **3.14**（Manim 依赖 `manimpango` 等可能无法安装）。示例：

```bash
uv venv --python 3.12
```

仅使用 linter、不装 Manim 时，可用默认 `uv venv`。

**Linux / macOS：**

```bash
uv venv
source .venv/bin/activate
```

**Windows（cmd）：**

```cmd
uv venv
.venv\Scripts\activate.bat
```

**Windows（PowerShell）：**

```powershell
uv venv
.venv\Scripts\Activate.ps1
```

## 步骤 3：安装本包（可编辑模式）

**仅 linter（无 Manim，会出现 ML000 等降级提示）：**

```bash
uv pip install -e .
```

**推荐：一并安装 Manim（`[dev]`，解析为 PyPI 上最新版 manim）：**

```bash
uv pip install -e ".[dev]"
```

验证 CLI 是否可用：

```bash
manim-lint --help
```

若提示找不到命令，确认已激活 `.venv`，或使用：

```bash
uv run manim-lint --help
```

验证 LSP 模块已安装（`manim-lint-lsp` 为 stdio 服务，通常无 `--help` 输出）：

```bash
python -c "from manim_linter.lsp.server import main; print('ok')"
```

（需在已安装本包的同一环境中执行。）

## 步骤 4：准备测试脚本

任选包含 Manim 代码的 `.py` 文件，例如 `scene.py`。

## 步骤 5：运行首次检查

```bash
manim-lint scene.py
```

默认同时执行参数校验和遮挡检测。

**JSON 输出（便于脚本解析）：**

```bash
manim-lint scene.py --occlusion-geometry manim_points --json
```

**提高遮挡采样密度：**

```bash
manim-lint scene.py --sample-count 8
```

## 验证

- 终端应打印 `manim_version=...` 或诊断列表；无错误时可能显示 `No issues found.`。
- 退出码：`0` 表示无 **error** 级别诊断；存在 error 时为非零（通常为 `1`）。

## 失败时

| 现象 | 处理 |
|------|------|
| `command not found: manim-lint` | 确认已 `activate` 虚拟环境，或使用 `uv run manim-lint ...` |
| `No module named 'manim'`（参数检查提示） | 在同一 venv 中安装 Manim，或仅使用不依赖 Manim 的检查路径 |
| 其他 | 见 [troubleshooting.md](troubleshooting.md) |

## 下一步

- 日常环境管理：[uv-workflow.md](uv-workflow.md)
- 全部 CLI 选项：[cli-usage.md](cli-usage.md)
- 编辑器实时诊断：[lsp-setup.md](lsp-setup.md) 与 [editor-examples.md](editor-examples.md)
