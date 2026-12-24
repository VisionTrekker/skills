---
name: feishu-table-format
description: Apply consistent cell alignment when writing or editing tables in Feishu/Lark cloud documents (飞书云文档) with lark-cli, then read back to verify. Use whenever adding a table to a Feishu doc, changing table content, writing Markdown that contains tables into Feishu, or when the user mentions 飞书表格对齐, 居中 or 排版. Not for Feishu spreadsheets (电子表格, sheets) or Bitable (多维表格).
---

# Feishu document table formatting

Markdown tables cannot set vertical alignment, so write the content first, then replace each table with XML that carries alignment attributes.

## Alignment rules

- Every cell is vertically centred; header cells are horizontally centred.
- Body cells are aligned per column, never mixed within a column:
  - If any cell in the column is a sentence (contains a full stop, or exceeds roughly 12 Chinese characters or 24 Latin characters), left-align the whole column.
  - Centre every other column horizontally (numbers, units, verdicts, short names).

## Steps

1. Write the content with `lark-cli docs +update --doc-format markdown`. Pass `--profile` explicitly on every command so nothing is written to the wrong account.
2. Fetch the XML of each table and **save a copy from before the change**.
3. Change the attributes:
   - Add `vertical-align="middle"` to `<th>` and `<td>`.
   - In centred cells, write paragraphs as `<p align="center">`. Left is the default, so omit `align` there.
4. Replace each whole table with `block_replace`.
5. Read back and verify: row count, column count and the text of every cell match the saved copy, and the alignment took effect. Left-aligned paragraphs come back without `align`; that is normal.

## Pitfalls

- A regex matching `<th` also hits `<thead>` and produces an extra empty header row. Use `<th(?=[\s>])` or an XML parser.
- Block IDs may change after a replacement; fetch them again before further operations.
- Replace only the tables that need adjusting. Rewriting the whole document loses comments and other people's changes.
