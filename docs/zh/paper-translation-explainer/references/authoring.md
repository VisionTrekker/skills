# 源稿格式

> 中文阅读副本，正式版是 [references/authoring.md](../../../../skills/paper-translation-explainer/references/authoring.md)。

`paper.md` 是 UTF-8 文本：开头信息 + 普通 Markdown + `:::` 块。块不能嵌套，块内用单独一行 `---` 分隔各部分。

## 开头信息

```
---
title: 英文原题
title_zh: 中文题目
authors: 作者
venue: 发表处、年份、DOI
version: 底本，如 arXiv:xxxx.xxxxxv2
scope: 摘要至结论，参考文献保留原文
license: 论文许可证，未知就写未知
---
```

`title`、`title_zh`、`scope` 必填。

## 普通内容

- 标题写 `## 1 引言 | Introduction`，竖线后是原文标题。论文的一级章节用 `##`，依次递减。
- 支持段落、`-` 和 `1.` 单层列表、表格、`**粗体**`、`*斜体*`、链接、图片、行内代码和代码块。
- 行内公式 `$...$`，独立公式 `$$...$$`。论文有编号的加 `\tag{14}`，没有的不加。独立公式前后各空一行。正文里的星号和美元符号写 `\*`、`\$`。表格里的竖线写 `\|`，公式里用 `\mid` 或 `\lVert`。
- 写“式（14）”“图 2”“表 IV”会自动变成可预览的链接。

## 块

| 块 | 写法 |
|:--|:--|
| `pair` | `原文 --- 译文`，一段一个。可加 `p=3` 记录原文页码。两边都要写独立公式；`\tag` 两边相同 |
| `explain` / `primer` / `example` / `doubt` | 讲解 / 前置知识 / 数值例子 / 存疑与译注。块名后写小标题 |
| `lesson` | 基础课，属性 `id=译名`（须在术语表中，多个用逗号分隔，第一个用作链接名），块名后写标题。各部分用 `---` 分隔：第一部分是始终可见的开头，其余每部分第一行是小标题，其中一节以“常见疑问”开头。点击正文里的该术语会跳到这里，也可以写 `[文字](#lesson-译名)` 链接 |
| `symbols` | 每行 `- $H$ \| 含义 \| 形状或单位` |
| `derive` | 各步用 `---` 分隔，每步第一行是小标题 |
| `check` | `问题 --- 答案` |
| `figure` | `英文图注 --- 中文图注 --- 怎么看`，属性 `id="图 2" src=figs/a.png` |
| `table` | `英文表题 --- 中文表题 --- 表格 --- 怎么看`，属性 `id="表 II"` |
| `demo` | `文字说明 --- HTML` |
| `glossary` | 每行 `- 译名 \| 英文 \| 解释`，放在最前。别名写成 `退化 / 退化场景`。正文自动加悬停解释 |
| `references` | 原文文献列表，每条一段 |

讲某个公式的块要写 `eq=14`（多个写 `eq=14,15`），脚本据此检查有没有公式漏讲。

例子：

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

## 交互演示

HTML 部分用原生元素和一段脚本，不引用外部资源。脚本先取得自己的容器，变量放在函数内：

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

基础课里的演示写成 ` ```demo ` 代码块，内容同上，容器同样用 `.closest(".demo")` 取得。

画图用内联 SVG，颜色用页面变量 `var(--fg)`、`var(--mut)`、`var(--acc)`、`var(--line)`，深色模式会自动适配。
