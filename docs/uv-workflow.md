# uv 环境管理

本页说明在开发或使用 **manim-linter** 时，如何用 **uv** 管理虚拟环境与依赖。

## 创建虚拟环境

在项目根目录：

```bash
uv venv
```

默认创建 `.venv/`。指定 Python 版本（安装 **`[dev]` / Manim** 时建议 **3.12**，勿用 3.14）：

```bash
uv venv --python 3.12
```

激活方式见 [quickstart.md](quickstart.md) 中的「步骤 2」。

## 安装本项目

**可编辑安装（仅 linter，不含 Manim）：**

```bash
uv pip install -e .
```

**可编辑安装 + Manim（`[dev]`，用于完整参数校验与 `manim_points`）：**

```bash
uv pip install -e ".[dev]"
```

**仅安装依赖（若使用 `pyproject.toml` 锁文件时）：**

若项目后续增加 `uv.lock`，可使用：

```bash
uv sync
```

（当前仓库以 `pip install -e .` 为主即可。）

## 在同一环境中安装 Manim

优先使用可选依赖（与当前 PyPI **最新版** `manim` 一致，由解析器决定具体版本）：

```bash
uv pip install -e ".[dev]"
```

若已 `pip install -e .`，可补装：

```bash
uv pip install manim
```

更多说明见 [Manim 官方文档](https://docs.manim.community/en/installation.html)。

## 升级依赖

升级 **manim-linter** 自身（在可编辑目录中修改代码后无需重复安装，除非依赖变更）：

```bash
uv pip install -e .
```

升级 **Manim**：

```bash
uv pip install -U manim
```

## 重建干净环境

```bash
deactivate 2>/dev/null || true
rm -rf .venv
uv venv
source .venv/bin/activate
uv pip install -e .
uv pip install manim
```

Windows 下删除 `.venv` 文件夹后重复 `uv venv` 与 `activate`，再执行上述 `uv pip` 命令。

## 使用 uv 直接运行命令（无需手动 activate）

```bash
uv run manim-lint scene.py --mode fast
uv run manim-lint-lsp
```

## 导出依赖列表（可选）

```bash
uv pip freeze > requirements.txt
```

仅用于备份或 CI 参考；日常以 `pyproject.toml` 为准。

## 相关文档

- [quickstart.md](quickstart.md)
- [troubleshooting.md](troubleshooting.md)
