# 仓库约定

这是一个**公开**仓库，只收录仓库所有者自己开发的 skill；推送后的内容应视为已永久公开，删除提交也无法收回。

新增 skill 的步骤见 [README.md](README.md) 的“新增 skill”。

## 提交前检查

逐个文件查看 `git diff --cached`，以下各项全部满足后再提交：

- **无隐私**：没有密钥、token、内网 IP、主机名、真实邮箱、个人绝对路径（如 `C:\Users\<用户名>`）或未公开的项目资料。示例一律用占位符。
- **来源清楚**：skill 是自己写的。含第三方代码或文本时，确认其许可证允许再分发，并在该 skill 目录内保留许可证和出处。
- **frontmatter 有效**：`SKILL.md` 的 `name` 与目录名一致，`description` 写明做什么、何时触发。
- **引用完整**：`SKILL.md` 提到的脚本、参考文件和资源都已随 skill 一起提交，并使用相对路径。
- **中文副本同步**：改动 skill 的 md 时，在同一提交中更新 `docs/zh/` 下对应的中文副本。
- **README 同步**：新增、重命名、删除 skill 或改变其用途时，在同一提交中更新 README 的列表。

如果隐私内容已经推送，先停下来告知用户；密钥要立即作废，再处理 git 历史。

## 提交

- 一个提交只涉及一个 skill 或一件仓库事务。
- 提交信息用英文祈使句并点名 skill，例如 `Add paper-translation-explainer skill`。
- 提交邮箱用 GitHub noreply 地址。它只配置在单个克隆内，新克隆后先用 `git config user.email` 核对。
- 用户要求时才提交和推送；推送前先 `git fetch`，远程有新提交时用 rebase 整合。改写已推送的历史需要用户明确同意。

## 多 agent 兼容

skill 由 Claude Code、Codex 和 Antigravity 共用。

- 正文描述要做的事，而不是某个 agent 专有的工具名或子代理。确实离不开专有能力，或某个 agent 加载后会出错时，在 `targets.txt` 登记范围并注明原因。
- 新增、删除、重命名 skill 或修改 `targets.txt` 后，重新运行安装脚本（`install.sh` / `install.ps1`）。两个脚本的行为保持一致，改一个就同步改另一个。

## 语言

- `skills/` 下供 agent 读取的 md 是正式版，用英文写。
- `description` 保留用户常说的中文触发词；脚本按字面匹配的中文（如“常见疑问”）和要求输出的中文原样保留。
- `docs/zh/<skill>/` 是供人阅读的中文副本，入口叫 `README.md`，不带 frontmatter，以免被当成另一个 skill 加载。两者不一致时以英文版为准。

## 与已安装 skill 的关系

安装脚本创建的是指向本仓库的链接，修改仓库文件会立即影响本机的 agent。若某个 skills 目录里是同名的独立副本（脚本报 `SKIP`），先比较差异，把有用的修改合回本仓库，再移走副本并重新安装。
