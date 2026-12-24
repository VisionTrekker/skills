---
name: agy-delegate
description: Delegate implementation work to the Antigravity CLI (agy, Gemini models) and have the main session verify the result. Use when project rules say coding goes to agy by default, when the user mentions agy, Gemini 实现, 派发任务 or 节省 Claude 额度, or for code changes, bulk edits, and long builds or replays (改代码、批量修改、长时间构建或回放). Covers writing the task brief, the command to run, checks before and after delegation, and what to do when quota runs out.
---

# Delegating implementation to agy

The main session owns the plan and the verification; agy owns the implementation. The split exists to save the main session's quota, so do not read through all the implementation details before delegating, and do not redo the work while verifying.

agy cannot see the current conversation and has none of the main session's memory. Whatever it reads is sent to Google's model service.

## 1. Before delegating

1. Find this project's parameters in the project rules or project docs: agy path, working directory, permissions file, operating guide, and which repositories may be changed. If they are missing, ask the user; do not guess.
2. Run `git status --short` in every repository that might be changed. If there are uncommitted changes, save a `git diff` first; otherwise you cannot tell afterwards which changes are agy's.
3. Write down the key design, edge cases and test points you expect. Written after seeing the implementation, they tend to follow it. Two or three lines are enough for small routine changes.

## 2. Task brief

Write it to a file to avoid shell quoting problems. Include:

- **Goal**: the problem to solve and its symptoms.
- **Scope**: the repositories, directories and files that may change; state that everything else stays as is.
- **Constraints**: conventions that must not change, such as interfaces, coordinate frames and data formats.
- **Acceptance**: commands to run and the pass criteria, limited to checks relevant to the change.
- **Required reading**: the absolute path of the operating guide, to be read in full first.
- **Report**: what changed in each file, commands run and their exit codes, log paths, and anything not accomplished.

State goals and criteria; there is no need to prescribe every step. When credentials are involved, state that they may be used but never printed. For read-only tasks, state "read-only: do not modify any file".

## 3. Invocation

```bash
# The working directory must be the one holding the hook configuration; otherwise neither command logging nor blocking takes effect
cd <agy working directory> && <agy path> --model <model ID> --mode accept-edits \
  --settings <permissions file> --print-timeout 1800s -p "$(cat <task brief file>)" </dev/null
```

- The thinking level is part of the model ID (e.g. `gemini-helium-medium`); do not add `--effort`. `agy models` lists the available models.
- Use `--mode plan` for read-only tasks.
- Run long tasks in the background with a log file, and raise `--print-timeout` to match.
- Without `</dev/null`, agy may hang waiting on standard input.
- Under some permission configurations, a single command that is not allowed leaves the whole run with no output. When output is empty, check permissions and the command log first.

## 4. Verification

agy's report is a lead, not evidence.

1. Check `git status`, `git log` and the command log for out-of-scope changes and for any git write operations.
2. Read the diff change by change and compare it with the expectations you wrote down beforehand.
3. Look at the raw logs and exit codes. The main session spot-checks key conclusions (accuracy, timing, on-device results); it need not rerun every test that already passed.
4. If something is wrong, put the specific file, line number and symptom into a new task brief and delegate once more. If the same problem survives two rounds, stop delegating and have the main session analyse the cause.

The main session handles git commits and pushes under the project rules; they are never handed to agy.

## 5. Failures and quota

- `agy usage` shows the quota. A 429 error means it is used up: give the same task brief to a subagent instead. Use Sonnet (`model: sonnet`) for work that needs context or judgement, and Haiku (`model: haiku`) for work with explicit steps that is easy to check.
- The connection to Google's API occasionally drops for a few minutes. Wait a little and retry once before considering another route.
- After a run stops midway, check what changes it left in the working tree before deciding whether to continue or start over.
