# Skills

我自己开发和维护的 Agent Skills。每个 skill 是 `skills/` 下的一个独立目录，入口文件为 `SKILL.md`。

`skills/` 下供 agent 读取的正式版用英文写；`docs/zh/` 是供人阅读的中文副本，不会被安装。

## 列表

| Skill | 用途 | 中文副本 |
| --- | --- | --- |
| [paper-translation-explainer](skills/paper-translation-explainer/SKILL.md) | 将英文论文全文翻译成中文，并为基础薄弱的读者逐步讲解知识点和公式推导，生成可交互的离线 HTML 和 Markdown | [中文](docs/zh/paper-translation-explainer/README.md) |
| [agy-delegate](skills/agy-delegate/SKILL.md) | 把编码实现任务派给 Antigravity CLI（agy），并由主会话验收 | [中文](docs/zh/agy-delegate/README.md) |
| [windows-remote-ops](skills/windows-remote-ops/SKILL.md) | PowerShell 安全操作，Windows 与 Linux 之间的 SSH 命令和文件同步 | [中文](docs/zh/windows-remote-ops/README.md) |
| [feishu-table-format](skills/feishu-table-format/SKILL.md) | 用 lark-cli 写飞书文档表格时统一对齐并回读核对 | [中文](docs/zh/feishu-table-format/README.md) |

## 安装

克隆仓库后运行安装脚本。它把各 skill 链接到 Claude Code（`~/.claude/skills/`）以及 Codex 和 Antigravity 桌面版共用的 `~/.agents/skills/`。

Linux / macOS：

```bash
./install.sh
```

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

- 先预览改动：加 `--dry-run`（Windows 为 `-DryRun`）。
- 遇到同名的已有目录，脚本只提示 `SKIP`，不会覆盖。比较内容并移走后重新运行即可。
- 只适用于部分 agent 的 skill 登记在 [targets.txt](targets.txt)。

安装后，`git pull` 就会更新已有 skill 的内容。新增、删除、重命名 skill 或修改 `targets.txt` 后，需要重新运行脚本。移动仓库目录会使链接失效，需手动删除旧链接再运行。

## 新增 skill

1. 新建 `skills/<skill-name>/SKILL.md`，frontmatter 中的 `name` 与目录名一致，`description` 写清用途和触发场景。正文用英文，`description` 中保留用户常说的中文触发词。
2. 在 `docs/zh/<skill-name>/README.md` 写中文副本。
3. 在上面的列表中添加一行。
4. 只适用于部分 agent 时，在 `targets.txt` 中登记。
5. 重新运行安装脚本。
6. 提交前按 [AGENTS.md](AGENTS.md) 检查。
