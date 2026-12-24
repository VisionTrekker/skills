# Windows 与跨机操作

> 中文阅读副本，供人阅读。agent 使用的正式版是 [skills/windows-remote-ops/SKILL.md](../../../skills/windows-remote-ops/SKILL.md)，两者不一致时以正式版为准。

**用途与触发场景**：在 Windows PowerShell 中安全操作，以及在 Windows 与 Linux 之间用 ssh/scp 执行命令和同步文件。当需要写 PowerShell 命令、从 Linux 经 SSH 操作 Windows、从 Windows 经 SSH 操作 Linux、跨机传文件或同步文档，或遇到引号错乱、中文乱码、\r、命令挂起、连接不上时使用。

主机别名、目录和文件母本位置以项目规则为准。执行前先确认命令在哪台机器、哪种 shell 上运行：容器内的主机名可能与真实主机不同，用 `hostname` 和用户名核对。

## PowerShell

- PowerShell 5.1 不支持 `&&` 和 `||`。用 `;` 顺序执行，并检查 `$LASTEXITCODE` 或 `$?`。
- 双引号里的 `$var:` 会被当成驱动器或作用域引用，写成 `${var}:` 或改用单引号。
- 不要假设有 `head`、`grep`、`rm -rf` 等 POSIX 工具。
- 删除和移动用 `Remove-Item`、`Move-Item` 加 `-LiteralPath`。递归操作前先解析出绝对路径，确认它在预期目录内。
- 不要在 PowerShell 里枚举路径再交给 `cmd /c` 删除：两种 shell 的引号规则不同，带空格或特殊字符的路径可能指向别处。

## 经 SSH 执行命令

- 非交互调用加 `-n -o BatchMode=yes -o ConnectTimeout=<秒>`，避免等待输入或密码而挂起。
- 只有简短的单行命令直接写在参数里。
- 多行脚本或带嵌套引号的命令：写成文件，去掉 `\r`，再用标准输入传过去（此时不能加 `-n`）：

  ```bash
  # 去掉 Windows 回车符后检查语法，再交给远端 bash 执行
  tr -d '\r' < script.sh > clean.sh && bash -n clean.sh && ssh -T -o BatchMode=yes <主机> 'bash -s' < clean.sh
  ```

  PowerShell 的 here-string 带 `\r\n`，直接传会使远端引号不闭合而挂起。
- 从 Linux 调用 Windows 时，复杂命令用 `powershell -NoProfile -EncodedCommand <UTF-16LE 的 Base64>`，绕开多层引号：

  ```bash
  # 把 PowerShell 脚本编码后执行；首行设置 UTF-8，避免中文输出乱码
  { echo '[Console]::OutputEncoding=[Text.Encoding]::UTF8'; cat script.ps1; } | iconv -t UTF-16LE | base64 -w0 > enc.txt
  ssh -n -o BatchMode=yes <主机> "powershell -NoProfile -EncodedCommand $(cat enc.txt)"
  ```

## 同步文件

Windows 默认没有 `rsync`，用 `scp`，路径写成 `<主机>:D:/目录/文件`。

1. **覆盖前比较**：取两边的 SHA256 和修改时间。目标文件与上次同步的版本不同，说明对方有新改动，先停下来告诉用户，不要覆盖。
2. **传输**：只传有变化的文件。
3. **核对**：再取一次两边的 SHA256，大小写不敏感比较。
4. **汇报**：来源、目标、校验结果和没有同步的内容。

```bash
# 取 Windows 文件的校验值；路径含空格或中文时改用上面的编码方式
ssh -n -o BatchMode=yes <主机> 'powershell -NoProfile -Command "(Get-FileHash -LiteralPath D:\目录\文件).Hash"'
```

大压缩包先传成临时文件名，校验通过后再改成正式名，避免别人用到传了一半的文件。

## 连接不上时

1. 核对对方当前 IP，笔记本的地址常会变化。
2. 核对 SSH 服务、防火墙和公钥。
3. 本机开着 TUN 模式的代理时，`/dev/tcp`、`ssh-keyscan` 等端口测试会被代理接管，显示“通”也不可信。给 ssh 设置 `BindInterface <物理网卡>` 再试。
