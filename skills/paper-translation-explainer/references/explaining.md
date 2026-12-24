# Explaining to readers with weak foundations

An explanation should let the reader **derive it and calculate it themselves**, not restate the paper in other words. The test: after reading the block, can the reader answer “why do it this way” and “what happens if a condition changes”?

Write all explanations in Chinese.

## Foundation lessons

“The Jacobian matrix says how much the measurement changes when the state moves a little” is a definition, not an explanation. The reader will still ask: how is it calculated? Why is it a matrix? Where do the numbers in that row of the paper come from? A foundation lesson (`lesson`) must answer all of these.

A lesson follows one line, from what the reader already knows to the expression in the paper, with no jumps:

| Part | What to write |
|:--|:--|
| Opening (always visible) | Two or three sentences: where the paper needs it, and which questions the reader can answer afterwards |
| 从会的开始 (start from the familiar) | The simplest case: one variable, one number. Example: introduce the Jacobian from the slope of $y=x^2$ |
| 亲手算一遍 (work it by hand) | A small two-dimensional example from this field with concrete numbers and every step written out; then check the result against the actual change |
| 推广到一般 (generalise) | Grow the definition out of the example: why it becomes a vector or matrix, and what each row and column stands for. Prove key properties instead of just saying “there is a property” |
| 回到论文 (back to the paper) | Use the method just learned to **derive the expression in the paper**, then substitute a set of numbers and explain what each number in the result means |
| 什么时候会失灵 (when it fails) | Limits of the approximation and common misuses, with a numerical example that goes wrong |
| 常见疑问 (common questions) | Question and answer: cover the questions listed during preparation, and the difference from similar concepts (Jacobian vs gradient, variance vs covariance) |

Parts may be merged, added or dropped to suit the content, but “亲手算一遍”, “回到论文” and “常见疑问” are mandatory. Embed a demo wherever dragging something helps the reader see it. Each lesson is self-contained; link to any other lesson it relies on.

The questions determine the length: stop when they are all answered. Lessons are collapsed by default and readers who know the topic can skip them, so do not omit steps for brevity.

**Done when**: given this lesson alone, a beginner could redo “亲手算一遍” with different numbers and explain every corresponding term in the paper's formula.

Use `primer` for scene-setting that takes only a paragraph or two, such as “which directions can a wall constrain”. Terms that need no calculation can simply go in the `glossary`.

## Formulas

Use the following for each numbered formula as needed; core formulas need all of them:

| Content | Where | Key points |
|:--|:--|:--|
| One sentence | `explain` | No symbols; say what goes in, what comes out, and why it is calculated |
| Symbol table | `symbols` | List every symbol with its shape or unit; point out when the same symbol changes meaning |
| Step-by-step derivation | `derive` | See below |
| Numerical example | `example` | Small 2–3 dimensional numbers worked from start to finish, which the reader can redo with pen and paper |
| Extreme cases | `explain` or `check` | What the formula becomes when a quantity tends to 0 or infinity, and whether that makes sense |

For a formula that is only a definition or a simple substitution, one sentence plus the symbol table is enough. When consecutive formulas belong to one derivation, explain them together and list all their numbers in `eq=`.

**Each derivation step does exactly one thing** and states three points: what the step does; which rule it uses (by name, e.g. “the inverse of an orthogonal matrix equals its transpose”); and why it is allowed or needed. Wherever the paper says “it is easy to see”, “similarly” or “substituting gives” is exactly where to expand. The result must match the paper's formula term by term. If it does not, check your own work first; if it still does not, describe the difference in a `doubt` block.

Be explicit about approximations: what was dropped, when dropping it does not matter, and when it causes errors.

## Figures and tables

For a figure, tell the reader where to start, in what order to look, what the axes and colours represent, and what they should see. For a table, say which two cells to compare, how much they differ, and what that shows. For both, add a sentence on **what it cannot show**; for example, with only start-to-end error, drift along the way is invisible.

## Interactive demos

Make one only when “change a quantity and watch the result change” aids understanding; if a static figure can explain it, use a figure. One demo makes one point, has at most three controls, and shows the effect at its default values. The text description says what to drag, what will be seen and what it shows, so it still makes sense after export to Markdown. The calculation must use the real formula; state any simplification.

## Self-check

End each method subsection with a `check` that tests understanding, not memory: what happens if a condition changes, whether a step can be omitted, whether one result implies a given conclusion.

## Distinguishing sources

Keep three kinds of statement apart: what the paper says explicitly; what follows from its formulas or data; and your own judgement. Mark the last two with “可以推出” (it follows that) and “这里是译者的判断” (this is the translator's judgement). Put contradictions between papers, insufficient evidence and missing parameters in `doubt` blocks.

## Language

Short sentences, one idea each. Explain a term before using it for the first time. Avoid “显然、不难看出、众所周知” (obviously, it is easy to see, as is well known). An explanation follows directly after the translated passage it explains and usually stays within three or four sentences; when there is more to say, split it into a derivation or example.
