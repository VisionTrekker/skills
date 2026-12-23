# Skills

我自己开发和维护的 Agent Skills。每个 skill 是 `skills/` 下的一个独立目录，入口文件为 `SKILL.md`。

## 列表

| Skill | 用途 |
| --- | --- |
| [paper-translation-explainer](skills/paper-translation-explainer/SKILL.md) | 将英文论文或技术报告翻译为中文学术讲解 Markdown，保留公式、表格、引用和图件 |
| [agy-delegate](skills/agy-delegate/SKILL.md) | 把编码实现任务派给 Antigravity CLI（agy），并由主会话验收 |
| [windows-remote-ops](skills/windows-remote-ops/SKILL.md) | PowerShell 安全操作，Windows 与 Linux 之间的 SSH 命令和文件同步 |
| [feishu-table-format](skills/feishu-table-format/SKILL.md) | 用 lark-cli 写飞书文档表格时统一对齐并回读核对 |

## 安装

把需要的 skill 目录复制到 agent 的 skills 目录，例如 `~/.agents/skills/` 或 `~/.claude/skills/`。

Linux / macOS：

```bash
mkdir -p ~/.agents/skills
cp -r skills/paper-translation-explainer ~/.agents/skills/
```

Windows PowerShell：

```powershell
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force skills\paper-translation-explainer "$HOME\.agents\skills\"
```

## 新增 skill

1. 新建 `skills/<skill-name>/SKILL.md`，frontmatter 中的 `name` 与目录名一致，`description` 写清用途和触发场景。
2. 在上面的列表中添加一行。
3. 提交前确认没有密钥、内网地址或个人信息。
