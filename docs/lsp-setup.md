# LSP 实时诊断

命令：`manim-lint-lsp`

通过语言服务器协议（LSP）向编辑器推送诊断，无需每次手动运行 CLI。

## 前置条件

- 已按 [quickstart.md](quickstart.md) 安装 `manim-linter`（含 `pygls` 依赖）
- 编辑器支持 LSP（VS Code、Cursor、Neovim 等）

## 启动方式

**激活虚拟环境后：**

```bash
manim-lint-lsp
```

**使用 uv 无需先 activate：**

```bash
uv run manim-lint-lsp
```

服务器从 **标准输入/输出（stdio）** 通信，由编辑器子进程拉起，一般不要在终端里长期手动运行（除非调试）。

## 编辑器中的典型配置

在编辑器里将「语言服务器命令」设为上述可执行文件路径，工作目录设为项目根目录。具体 JSON 片段见 [editor-examples.md](editor-examples.md)。

## 行为说明

| 事件 | 行为 |
|------|------|
| 打开文件 | 执行完整检查（参数校验 + 遮挡检测）并发布诊断 |
| 修改内容 | 防抖后执行完整检查（约 350ms） |
| 保存文件 | 执行完整检查 |
| 关闭文件 | 清空该文件诊断 |

所有事件均执行相同的完整检查流程，包含参数校验（含 `**kwargs` 穿透分析）和遮挡检测。

## 验证 LSP 是否安装成功

```bash
which manim-lint-lsp
# 或
uv run which manim-lint-lsp
```

若 `pygls` 未正确安装，启动可能失败；请重新执行：

```bash
uv pip install -e .
```

## 相关文档

- [editor-examples.md](editor-examples.md)
- [troubleshooting.md](troubleshooting.md)
