# 编辑器配置示例（VS Code / Cursor）

以下路径均以 **工作区根目录** 为 `manim-linter` 项目根；若不同，请替换 `${workspaceFolder}`。

假设已用 uv 创建 `.venv`，且在其中执行过 `uv pip install -e .`。

---

## 1. 解释器指向虚拟环境

在 **`.vscode/settings.json`**（或 Cursor 同等 `settings.json`）中加入：

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python"
}
```

**Windows：**

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}\\.venv\\Scripts\\python.exe"
}
```

---

## 2. 任务：用 CLI 检查当前文件

创建或编辑 **`.vscode/tasks.json`**：

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "manim-lint: 检查当前文件",
      "type": "shell",
      "command": "${workspaceFolder}/.venv/bin/manim-lint",
      "args": [
        "${file}"
      ],
      "problemMatcher": [],
      "presentation": {
        "reveal": "always",
        "panel": "shared"
      }
    },
    {
      "label": "manim-lint: 检查当前文件（JSON）",
      "type": "shell",
      "command": "${workspaceFolder}/.venv/bin/manim-lint",
      "args": [
        "${file}",
        "--occlusion-geometry",
        "manim_points",
        "--json"
      ],
      "problemMatcher": [],
      "presentation": {
        "reveal": "always",
        "panel": "shared"
      }
    }
  ]
}
```

**Windows** 将 `command` 改为：

```text
${workspaceFolder}\\.venv\\Scripts\\manim-lint.exe
```

或在任务里使用：

```json
"command": "uv",
"args": ["run", "manim-lint", "${file}"]
```

（需本机 `uv` 在 PATH 中。）

使用方式：**终端 → 运行任务…** → 选择上述任务。

---

## 3. 启动配置：调试 LSP 进程（可选）

若需调试语言服务，在 **`.vscode/launch.json`** 中加入：

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug manim-lint-lsp (stdio)",
      "type": "debugpy",
      "request": "launch",
      "module": "manim_linter.lsp.server",
      "cwd": "${workspaceFolder}",
      "console": "integratedTerminal",
      "justMyCode": false
    }
  ]
}
```

说明：多数情况下 LSP 由编辑器作为子进程启动，本配置用于开发排查；日常使用者以编辑器接入 stdio 为准。

---

## 4. 将 LSP 接到编辑器（stdio）

`manim-lint-lsp` 从标准输入输出读写，需由支持 **自定义语言服务器** 的扩展调用。

**典型做法：**

1. 安装你使用的编辑器里「自定义 LSP / Generic Language Server」类扩展（名称因扩展而异）。
2. 将服务器命令设为虚拟环境中的可执行文件，例如：

   - Linux / macOS：`${workspaceFolder}/.venv/bin/manim-lint-lsp`
   - Windows：`${workspaceFolder}\\.venv\\Scripts\\manim-lint-lsp.exe`

3. 参数一般为空（stdio 模式）。

4. 语言 ID 可设为 `python`，仅对 `.py` 启用。

具体键名以你所装扩展的文档为准；若扩展要求「工作目录」，设为 `${workspaceFolder}`。

**使用 uv 且未激活 venv 时：**

```text
uv run manim-lint-lsp
```

可将扩展中的命令改为 `uv`，参数为 `run, manim-lint-lsp`（按扩展是否支持多参数拆分配置）。

---

## 5. 快捷键绑定任务（可选）

在 **keybindings.json** 中绑定任务，例如：

```json
{
  "key": "ctrl+shift+m",
  "command": "workbench.action.tasks.runTask",
  "args": "manim-lint: 检查当前文件"
}
```

（键位可按习惯修改。）

---

## 相关文档

- [lsp-setup.md](lsp-setup.md)
- [cli-usage.md](cli-usage.md)
- [quickstart.md](quickstart.md)
