---
name: windows-remote-ops
description: Work safely in Windows PowerShell, and run commands or sync files between Windows and Linux over ssh/scp. Use when writing PowerShell commands, operating Windows from Linux or Linux from Windows over SSH, transferring files or syncing documents across machines (跨机传文件、同步文档), or when hitting broken quoting (引号错乱), garbled Chinese (中文乱码), stray \r, hanging commands (命令挂起) or failed connections (连接不上).
---

# Windows and cross-machine operations

Host aliases, directories and the location of each file's master copy come from the project rules. Before running anything, confirm which machine and which shell the command will run in: the hostname inside a container can differ from the real host, so check both `hostname` and the username.

## PowerShell

- PowerShell 5.1 does not support `&&` or `||`. Sequence commands with `;` and check `$LASTEXITCODE` or `$?`.
- Inside double quotes, `$var:` is parsed as a drive or scope reference. Write `${var}:` or use single quotes.
- Do not assume POSIX tools such as `head`, `grep` or `rm -rf` exist.
- Delete and move with `Remove-Item` and `Move-Item` plus `-LiteralPath`. Before a recursive operation, resolve the absolute path and confirm it is inside the expected directory.
- Do not enumerate paths in PowerShell and hand them to `cmd /c` for deletion: the two shells quote differently, and a path with spaces or special characters may point somewhere else.

## Running commands over SSH

- For non-interactive calls add `-n -o BatchMode=yes -o ConnectTimeout=<seconds>` so they do not hang waiting for input or a password.
- Put only short single-line commands directly in the argument.
- For multi-line scripts or commands with nested quotes: write a file, strip `\r`, and pass it through standard input (`-n` cannot be used here):

  ```bash
  # Strip Windows carriage returns, check the syntax, then hand it to the remote bash
  tr -d '\r' < script.sh > clean.sh && bash -n clean.sh && ssh -T -o BatchMode=yes <host> 'bash -s' < clean.sh
  ```

  PowerShell here-strings contain `\r\n`; sent as is, they leave quotes unclosed on the remote side and the command hangs.
- When calling Windows from Linux, run complex commands with `powershell -NoProfile -EncodedCommand <Base64 of UTF-16LE>` to bypass the layers of quoting:

  ```bash
  # Encode the PowerShell script and run it; the first line sets UTF-8 so Chinese output is not garbled
  { echo '[Console]::OutputEncoding=[Text.Encoding]::UTF8'; cat script.ps1; } | iconv -t UTF-16LE | base64 -w0 > enc.txt
  ssh -n -o BatchMode=yes <host> "powershell -NoProfile -EncodedCommand $(cat enc.txt)"
  ```

## Syncing files

Windows has no `rsync` by default. Use `scp`, with paths written as `<host>:D:/dir/file`.

1. **Compare before overwriting**: get the SHA256 and modification time on both sides. If the target differs from the version last synced, the other side has new changes: stop and tell the user instead of overwriting.
2. **Transfer**: send only the files that changed.
3. **Verify**: get the SHA256 on both sides again and compare case-insensitively.
4. **Report**: source, target, verification result, and anything not synced.

```bash
# Get the hash of a Windows file; if the path contains spaces or Chinese characters, use the encoded form above
ssh -n -o BatchMode=yes <host> 'powershell -NoProfile -Command "(Get-FileHash -LiteralPath D:\dir\file).Hash"'
```

Upload large archives under a temporary name and rename them only after verification, so nobody picks up a half-transferred file.

## When the connection fails

1. Check the other machine's current IP; laptop addresses change often.
2. Check the SSH service, the firewall and the public key.
3. When a TUN-mode proxy is running locally, it intercepts port tests such as `/dev/tcp` and `ssh-keyscan`, so a result of "open" cannot be trusted. Set `BindInterface <physical interface>` for ssh and try again.
