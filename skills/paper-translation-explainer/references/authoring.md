# Source file format

`paper.md` is UTF-8 text: front matter + ordinary Markdown + `:::` blocks. Blocks cannot be nested; inside a block, a line containing only `---` separates its parts.

The build script matches some Chinese strings literally (figure and table references such as “图 2”, the lesson heading “常见疑问”, the marker “待核对”). Write them exactly as shown here.

## Front matter

```
---
title: original English title
title_zh: 中文题目
authors: authors
venue: venue, year, DOI
version: base version, e.g. arXiv:xxxx.xxxxxv2
scope: 摘要至结论，参考文献保留原文
license: the paper's licence; write 未知 if unknown
---
```

`title`, `title_zh` and `scope` are required. The values are shown on the page, so write descriptive ones in Chinese.

## Ordinary content

- Write headings as `## 1 引言 | Introduction`, with the original heading after the vertical bar. Use `##` for the paper's top-level sections and go down one level at a time.
- Supported: paragraphs, single-level `-` and `1.` lists, tables, `**bold**`, `*italic*`, links, images, inline code and code blocks.
- Inline formulas use `$...$`, display formulas `$$...$$`. Add `\tag{14}` where the paper numbers the formula, and nothing where it does not. Leave a blank line before and after a display formula. Write literal asterisks and dollar signs in text as `\*` and `\$`. Write a vertical bar in a table as `\|`; in formulas use `\mid` or `\lVert`.
- “式（14）”, “图 2” and “表 IV” automatically become links with a preview.

## Blocks

| Block | How to write it |
|:--|:--|
| `pair` | `original --- translation`, one per paragraph. Optional `p=3` records the original page. Write display formulas on both sides, with the same `\tag` |
| `explain` / `primer` / `example` / `doubt` | Explanation / prerequisite knowledge / numerical example / doubts and translator's notes. A short title follows the block name |
| `lesson` | Foundation lesson. Attribute `id=译名` (must be a translated term in the glossary; separate several with commas, the first is used as the link name), with the title after the block name. Parts are separated by `---`: the first is the always-visible opening; each remaining part starts with a line that is its subheading, and one of them must start with “常见疑问”. Clicking the term in the text jumps here; `[text](#lesson-译名)` also links to it |
| `symbols` | One per line: `- $H$ \| meaning \| shape or unit` |
| `derive` | Steps separated by `---`; the first line of each step is its subheading |
| `check` | `question --- answer` |
| `figure` | `English caption --- Chinese caption --- how to read it`, attributes `id="图 2" src=figs/a.png` |
| `table` | `English caption --- Chinese caption --- table --- how to read it`, attribute `id="表 II"` |
| `demo` | `text description --- HTML` |
| `glossary` | One per line: `- 译名 \| English \| explanation`; put this block first. Write aliases as `退化 / 退化场景`. Hover explanations are added to the text automatically |
| `references` | The original reference list, one paragraph per entry |

A block that explains a formula must carry `eq=14` (several: `eq=14,15`); the script uses it to find formulas left unexplained.

Example:

```
::: pair p=2
The gain weights the innovation.

$$ x^+ = x + K(z - Hx) \tag{1} $$
---
增益决定新息的权重。

$$ x^+ = x + K(z - Hx) \tag{1} $$
:::

::: symbols eq=1
- $K$ | 增益，决定听测量多少 | $n\times m$
- $z - Hx$ | 新息：测量值与预测值之差 | $m\times 1$
:::

::: derive eq=1 为什么是“预测加修正”
先写出预测误差
测量应为 $Hx$，实际为 $z$，差值就是预测没说对的部分。
---
按信任程度修正
差值乘以 $K$ 再加回去。$K=0$ 完全不信测量。
:::
```

## Interactive demos

The HTML part uses native elements and one script, with no external resources. The script first gets its own container and keeps its variables inside a function:

```
::: demo 增益如何影响结果
拖动增益 K：K 越大，结果越靠近测量值 10。
---
<label>K <input type="range" min="0" max="1" step="0.05" value="0.3"><output></output></label>
<script>(() => {
  const box = document.currentScript.closest(".demo"), s = box.querySelector("input"), o = box.querySelector("output");
  const run = () => { o.textContent = (4 + s.value * (10 - 4)).toFixed(2); };
  s.oninput = run; run();
})();</script>
:::
```

Inside a lesson, write a demo as a ` ```demo ` code block containing the same kind of HTML; get the container with `.closest(".demo")` in the same way.

Draw with inline SVG and take colours from the page variables `var(--fg)`, `var(--mut)`, `var(--acc)` and `var(--line)`, which adapt to dark mode automatically.
