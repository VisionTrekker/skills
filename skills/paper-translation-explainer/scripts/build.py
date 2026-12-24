#!/usr/bin/env python3
"""把论文讲解源稿（paper.md）生成离线单文件 HTML 和普通 Markdown，并做机械检查。

用法: build.py paper.md -o 输出.html [--md 输出.md] [--source 原文.txt] [--no-browser]
源稿格式见 references/authoring.md。只依赖 Python 3.8+ 标准库；有 Chrome/Chromium 时额外检查公式渲染。
退出码: 0 无错误（可能有 WARN），1 有 ERROR。
"""
import argparse, base64, html, mimetypes, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CALLOUTS = {"explain": "讲解", "primer": "先补一点基础", "example": "算一遍", "doubt": "存疑与译注"}
BLOCKS = set(CALLOUTS) | {"pair", "symbols", "derive", "check", "figure", "table", "demo", "glossary", "references", "lesson"}
DEMO = re.compile(r"(?ms)^```demo\n(.*?)^```\s*$")  # 基础课里内嵌的交互演示
errors, warns = [], []


def attrs(s):
    """解析 `key=value key="带空格" 其余为标题`"""
    kv = {}
    def take(m):
        kv[m[1]] = m[2] if m[2] is not None else m[3]
        return ""
    title = re.sub(r'\b(eq|id|src|p)=(?:"([^"]*)"|(\S+))', take, s).strip()
    return kv, title


def parse(text):
    """源稿 -> (元信息, [(类型, 属性, 标题, 正文, 行号)])；普通正文的类型为 text"""
    meta, lines, start = {}, text.replace("\r\n", "\n").split("\n"), 0
    if lines[0].strip() == "---":
        end = lines.index("---", 1)
        for l in lines[1:end]:
            if ":" in l:
                k, v = l.split(":", 1)
                meta[k.strip()] = v.strip()
        start = end + 1
    out, buf, cur = [], [], None
    def flush():
        if "\n".join(buf).strip():
            out.append(("text", {}, "", "\n".join(buf).strip(), 0))
        buf.clear()
    for n, l in enumerate(lines[start:], start + 1):
        m = re.match(r"^:::\s*(\w+)?\s*(.*)$", l)
        if m and m[1]:
            if cur:
                errors.append(f"第 {n} 行：`{cur[0]}` 块（第 {cur[4]} 行）还没有用 ::: 结束")
            flush()
            if m[1] not in BLOCKS:
                errors.append(f"第 {n} 行：未知的块类型 {m[1]}")
            kv, title = attrs(m[2])
            cur = (m[1], kv, title, [], n)
        elif m and cur:
            out.append((*cur[:3], "\n".join(cur[3]).strip("\n"), cur[4]))
            cur = None
        elif m:
            errors.append(f"第 {n} 行：多余的 :::")
        else:
            (cur[3] if cur else buf).append(l)
    if cur:
        errors.append(f"第 {cur[4]} 行：`{cur[0]}` 块没有结束")
    flush()
    return meta, out


def parts(body):
    return [p.strip("\n") for p in re.split(r"(?m)^---\s*$", body)]


class Renderer:
    def __init__(self, base, glossary):
        self.base, self.stash, self.seen = base, [], set()
        self.terms = {}  # 术语或别名 -> 序号
        self.glossary, self.lessons = glossary, {}  # 术语序号 -> 基础课锚点
        for i, g in enumerate(glossary):
            for name in re.split(r"\s*/\s*", g[0]):
                self.terms[name] = i
        names = sorted(self.terms, key=len, reverse=True)
        self.term_re = re.compile("|".join(
            (r"(?<![A-Za-z0-9-])%s(?![A-Za-z0-9])" if re.match(r"^[\x00-\x7f]+$", t) else "%s") % re.escape(html.escape(t, False))
            for t in names)) if names else None

    # 公式和代码先换成占位符，避免被表格、强调语法拆坏
    def protect(self, s):
        def put(h):
            self.stash.append(h)
            return f"\x00{len(self.stash) - 1}\x00"
        s = DEMO.sub(lambda m: put(f'<div class="stage demo">{m[1]}</div>'), s)
        s = re.sub(r"(?ms)^```(\w*)\n(.*?)^```\s*$", lambda m: put(f"<pre><code>{html.escape(m[2])}</code></pre>"), s)
        s = re.sub(r"`([^`\n]+)`", lambda m: put(f"<code>{html.escape(m[1])}</code>"), s)
        def display(m):
            tex = m[1].strip()
            tag = re.search(r"\\tag\{([^}]+)\}", tex)
            i = f' id="eq-{html.escape(tag[1])}"' if tag else ""
            return put(f'<div class="eq"{i}><span class="math" data-display="1">{html.escape(tex)}</span></div>')
        s = re.sub(r"(?s)\$\$(.+?)\$\$", display, s)
        s = re.sub(r"(?<![\\$])\$([^$\n]+?)(?<!\\)\$", lambda m: put(f'<span class="math">{html.escape(m[1])}</span>'), s)
        return re.sub(r"\\([*$])", lambda m: put(m[1]), s)  # 转义的星号和美元符号

    def restore(self, s):
        while "\x00" in s:
            s = re.sub(r"\x00(\d+)\x00", lambda m: self.stash[int(m[1])], s)
        return s

    def image(self, src, alt=""):
        p = (self.base / src).resolve()
        if not p.is_file():
            errors.append(f"图片不存在：{src}")
            return ""
        mime = mimetypes.guess_type(p.name)[0] or "image/png"
        data = base64.b64encode(p.read_bytes()).decode()
        return f'<img src="data:{mime};base64,{data}" alt="{html.escape(alt)}" loading="lazy">'

    def inline(self, s, terms):
        links = []
        def link(m):
            links.append((self.inline(m[2], False), html.escape(m[3])) if not m[1] else None)
            if m[1]:
                self.stash.append(self.image(m[3], m[2]))
            else:
                self.stash.append(f'<a href="{links[-1][1]}">{links[-1][0]}</a>')
            return f"\x00{len(self.stash) - 1}\x00"
        s = re.sub(r"(!?)\[([^\]]*)\]\(([^)\s]+)\)", link, s)
        s = html.escape(s, False)
        if terms and self.term_re:
            def term(m):
                i = self.terms[html.unescape(m[0])]
                if i in self.seen:
                    return m[0]
                self.seen.add(i)
                return f'<span class="term" tabindex="0" data-t="{i}"' + (f' data-l="{self.lessons[i]}"' if i in self.lessons else "") + f">{m[0]}</span>"
            s = self.term_re.sub(term, s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![*A-Za-z0-9])\*(?![\s*])([^*\n]+?)(?<!\s)\*(?![*A-Za-z0-9])", r"<em>\1</em>", s)
        s = re.sub(r"式\s?[（(](\d+[a-z]?)[)）]", r'<a class="ref" href="#eq-\1">\g<0></a>', s)
        return re.sub(r"(图|表|算法)\s?(S?[0-9]+|[IVX]+)(?:[a-z]\d?)?(?![\w.])", r'<a class="ref" href="#ref-\1\2">\g<0></a>', s)

    def blocks(self, text, terms=True):
        return self.restore(self._blocks(self.protect(text), terms))

    def _blocks(self, text, terms):
        out, lines, i = [], text.split("\n"), 0
        il = lambda s: self.inline(s, terms)
        while i < len(lines):
            l = lines[i]
            if not l.strip():
                i += 1
            elif re.match(r"^\x00\d+\x00$", l.strip()):  # 独占一行的公式或代码块
                out.append(l.strip()); i += 1
            elif re.match(r"^\s*\|", l):
                rows = []
                while i < len(lines) and re.match(r"^\s*\|", lines[i]):
                    rows.append([c.strip().replace(r"\|", "|") for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))])
                    i += 1
                head = len(rows) > 1 and all(re.match(r"^:?-+:?$", c) for c in rows[1])
                if len({len(r) for r in rows}) > 1:
                    errors.append("表格列数不一致：" + " | ".join(self.plain(c) for c in rows[0])[:60])
                tr = lambda r, t: "<tr>" + "".join(f"<{t}>{il(c)}</{t}>" for c in r) + "</tr>"
                body = rows[2:] if head else rows
                wide = len(rows[0]) > 6
                out.append(('<p class="swipe">表格较宽，可左右滑动</p><div class="scroll wide">' if wide else '<div class="scroll">') + "<table>" + (f"<thead>{tr(rows[0], 'th')}</thead>" if head else "")
                           + "<tbody>" + "".join(tr(r, "td") for r in body) + "</tbody></table></div>")
            elif re.match(r"^\s*([-*]|\d+\.)\s+", l):
                tag = "ol" if re.match(r"^\s*\d", l) else "ul"
                items = []
                while i < len(lines) and lines[i].strip():
                    m = re.match(r"^\s*(?:[-*]|\d+\.)\s+(.*)", lines[i])
                    if m:
                        items.append(m[1])
                    else:
                        items[-1] += "\n" + lines[i].strip()
                    i += 1
                out.append(f"<{tag}>" + "".join(f"<li>{il(x)}</li>" for x in items) + f"</{tag}>")
            elif re.match(r"^#{3,5}\s", l):
                n = len(l) - len(l.lstrip("#"))
                out.append(f"<h{n}>{il(l.lstrip('# '))}</h{n}>"); i += 1
            else:
                para = []
                while i < len(lines) and lines[i].strip() and not re.match(r"^\s*(\||[-*]\s|\d+\.\s|#{3,5}\s|\x00\d+\x00$)", lines[i]):
                    para.append(lines[i].strip()); i += 1
                if not para:
                    para.append(lines[i].strip()); i += 1
                out.append(f"<p>{il(join_lines(para))}</p>")
        return "\n".join(out)

    def plain(self, s):
        return re.sub(r"<[^>]+>", "", self.restore(s))


def join_lines(ls):
    """合并换行：中文之间不加空格，其余加空格"""
    s = ls[0]
    for l in ls[1:]:
        cjk = lambda c: "\u3000" <= c <= "\u9fff" or c in "，。；：、（）！？"
        s += ("" if cjk(s[-1]) and cjk(l[0]) else " ") + l
    return s


def parse_rows(body, cols):
    rows = []
    for l in body.split("\n"):
        m = re.match(r"^\s*-\s+(.*)", l)
        if m:
            math = []
            s = re.sub(r"\$[^$]+\$", lambda x: math.append(x[0]) or f"\x01{len(math) - 1}\x01", m[1])
            r = [re.sub(r"\x01(\d+)\x01", lambda x: math[int(x[1])], c.strip()) for c in s.split("|")]
            rows.append((r + [""] * cols)[:cols])
    return rows


def lesson_names(kv):
    """一节课可以对应几个术语：id=特征值,特征向量，第一个用作锚点"""
    return re.split(r"[,，]", kv.get("id", ""))


def split_heading(l):
    zh, _, en = l.lstrip("# ").partition(" | ")
    return len(l) - len(l.lstrip("#")), zh.strip(), en.strip()


def to_html(meta, items, base):
    glossary = [r for k, _, _, b, _ in items if k == "glossary" for r in parse_rows(b, 3)]
    r = Renderer(base, glossary)
    for k, kv, _, _, line in items:
        if k == "lesson":
            names = lesson_names(kv)
            for name in names:
                if name in r.terms:
                    r.lessons[r.terms[name]] = "lesson-" + names[0]
                else:
                    errors.append(f"第 {line} 行：lesson 的 id“{name}”不在术语表的译名或别名中")
    out, toc, pid, did = [], [], 0, 0
    for kind, kv, title, body, line in items:
        if kind == "text":
            chunk = []
            def flush():
                if "\n".join(chunk).strip():
                    out.append(f'<div class="own">{r.blocks(chr(10).join(chunk))}</div>')
                chunk.clear()
            for l in body.split("\n"):
                if re.match(r"^#{2,4}\s", l):
                    flush()
                    n, zh, en = split_heading(l)
                    if n == 2:
                        r.seen = set()  # 每个一级章节内，术语首次出现时标注
                    hid = f"sec-{len(toc)}"
                    toc.append((n, zh, hid))
                    t = r.restore(r.inline(r.protect(zh), False))
                    out.append(f'<h{n} id="{hid}">{t}' + (f'<span class="h-en" lang="en">{html.escape(en)}</span>' if en else "") + f"</h{n}>")
                else:
                    chunk.append(l)
            flush()
        elif kind == "pair":
            pid += 1
            p = parts(body)
            if len(p) != 2 or not all(x.strip() for x in p):
                errors.append(f"第 {line} 行：pair 必须是“原文 --- 译文”两部分")
                continue
            page = f"原文第 {html.escape(kv['p'])} 页" if "p" in kv else ""
            en = re.sub(r' id="eq-[^"]*"', "", r.blocks(p[0], False))  # 锚点只留在译文，原文栏可能是隐藏的
            out.append(f'<div class="pair" id="p{pid}"><div class="en" lang="en">{en}</div>'
                       f'<div class="zh">{r.blocks(p[1])}</div><span class="pno" title="{page}">{pid}</span></div>')
        elif kind in CALLOUTS:
            out.append(f'<aside class="note {kind}"><p class="tag">{CALLOUTS[kind]}'
                       + (f"<b>{r.restore(r.inline(r.protect(title), False))}</b>" if title else "") + f"</p>{r.blocks(body)}</aside>")
        elif kind == "lesson":
            name = lesson_names(kv)[0]
            p, lid = parts(body), "lesson-" + html.escape(name)
            toc.append((4, "基础课：" + name, lid))
            secs = ""
            for s in p[1:]:
                head, _, rest = s.strip().partition("\n")
                secs += f"<section><h5>{r.restore(r.inline(r.protect(head), False))}</h5>{r.blocks(rest, False)}</section>"
            out.append(f'<aside class="note lesson" id="{lid}"><p class="tag">基础课<b>{r.restore(r.inline(r.protect(title), False))}</b></p>{r.blocks(p[0], False)}'
                       f'<details><summary>从零讲起（{len(p) - 1} 小节）</summary><div class="lb">{secs}<button class="back">收起，回到刚才读的地方</button></div></details></aside>')
        elif kind == "symbols":
            rows = "".join(f"<tr><td>{r.blocks(a, False)}</td><td>{r.blocks(b, False)}</td><td>{r.blocks(c, False)}</td></tr>"
                           for a, b, c in parse_rows(body, 3))
            out.append(f'<details class="symbols" open><summary>式中每个符号是什么</summary><div class="scroll"><table><thead><tr><th>符号</th>'
                       f"<th>含义</th><th>形状或单位</th></tr></thead><tbody>{rows}</tbody></table></div></details>")
        elif kind == "derive":
            steps = ""
            for s in parts(body):
                head, _, rest = s.strip().partition("\n")
                steps += f"<li><h5>{r.restore(r.inline(r.protect(head), False))}</h5>{r.blocks(rest)}</li>"
            out.append(f'<section class="derive note"><p class="tag">一步步推导<b>{r.restore(r.inline(r.protect(title), False))}</b></p><ol>{steps}</ol>'
                       '<div class="ctl"><button data-a="next">下一步</button><button data-a="all">全部展开</button><span></span></div></section>')
        elif kind == "check":
            q, _, a = body.partition("\n---\n")
            if not a.strip():
                errors.append(f"第 {line} 行：check 缺少答案")
            out.append(f'<div class="note check"><p class="tag">想一想</p>{r.blocks(q)}<details><summary>看答案</summary>{r.blocks(a)}</details></div>')
        elif kind in ("figure", "table"):
            p = parts(body)
            need = 3 if kind == "figure" else 4
            if len(p) != need:
                errors.append(f"第 {line} 行：{kind} 需要 {need} 部分，实际 {len(p)} 部分")
                continue
            ref = re.sub(r"\s", "", kv.get("id", ""))
            media = (f'<button class="zoom" aria-label="放大图片">{r.image(kv.get("src", ""), kv.get("id", ""))}</button>'
                     if kind == "figure" else r.blocks(p[2], False))
            out.append(f'<figure id="ref-{ref}">{media}<figcaption><div class="en" lang="en">{r.blocks(p[0], False)}</div>'
                       f'<div class="zh">{r.blocks(p[1])}</div></figcaption>'
                       f'<div class="note explain"><p class="tag">怎么看这张{"图" if kind == "figure" else "表"}</p>{r.blocks(p[-1])}</div></figure>')
        elif kind == "demo":
            did += 1
            desc, _, code = body.partition("\n---\n")
            if not code.strip():
                errors.append(f"第 {line} 行：demo 需要“文字说明 --- HTML”两部分")
            out.append(f'<section class="demo note" id="demo-{did}"><p class="tag">动手试试<b>{html.escape(title)}</b></p>{r.blocks(desc)}<div class="stage">{code}</div></section>')
        elif kind == "references":
            out.append(f'<div class="references" lang="en">{r.blocks(body, False)}</div>')
    if glossary:
        toc.append((2, "术语表", "glossary"))
        out.append('<h2 id="glossary">术语表</h2><div class="scroll"><table class="gloss"><thead><tr><th>中文</th><th>英文</th><th>解释</th></tr></thead><tbody>'
                   + "".join(f'<tr id="g{i}">' + "".join(f"<td>{r.blocks(c, False)}</td>" for c in g) + "</tr>" for i, g in enumerate(glossary)) + "</tbody></table></div>")
    return "\n".join(out), toc, r


def page(meta, content, toc, version_css, js):
    esc = lambda k: html.escape(meta.get(k, ""))
    info = "".join(f"<div><dt>{n}</dt><dd>{esc(k)}</dd></div>" for k, n in
                   (("authors", "作者"), ("venue", "发表"), ("version", "底本"), ("scope", "译文范围"), ("license", "许可")) if meta.get(k))
    nav = "".join(f'<a class="l{n}" href="#{i}">{html.escape(re.sub(r"[$*`]", "", t))}</a>' for n, t, i in toc)
    return f"""<!doctype html>
<html lang="zh-CN" data-lang="zh" data-notes="on"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc('title_zh') or esc('title')}</title>
<style>{version_css}</style><script>window.__err=0;addEventListener("error",()=>window.__err++)</script></head><body>
<header class="bar"><button id="menu" aria-label="目录">目录</button><span class="bt">{esc('title_zh') or esc('title')}</span>
<div class="seg" role="group" aria-label="语言"><button data-set="lang:zh">中文</button><button data-set="lang:both">中英对照</button></div>
<div class="seg" role="group" aria-label="讲解"><button data-set="notes:on">译文 + 讲解</button><button data-set="notes:off">只看译文</button></div></header>
<nav id="toc">{nav}</nav><main><div class="title"><h1>{esc('title_zh')}</h1><p class="orig" lang="en">{esc('title')}</p><dl>{info}</dl>
<p class="legend">正文是论文译文。带底色的方框是译者补充的讲解，不是论文内容。虚线下划线的词可以点开看解释。</p></div>
{content}</main><div id="tip" role="tooltip" hidden></div><dialog id="box"></dialog>
<script>{js}</script></body></html>"""


def to_markdown(meta, items, base, out_dir):
    o = [f"# {meta.get('title_zh') or meta.get('title', '')}", ""]
    o += ["\n".join(f"**{n}**：{meta[k]}  " for k, n in (("title", "原文标题"), ("authors", "作者"), ("venue", "发表"), ("version", "底本"), ("scope", "译文范围"), ("license", "许可")) if meta.get(k))]
    o += ["", "正文是论文译文；引用块是译者补充的讲解，不是论文内容。", ""]
    quote = lambda s: "\n".join(("> " + l).rstrip() for l in s.strip().split("\n"))
    rel = lambda p: os.path.relpath((base / p).resolve(), out_dir).replace(os.sep, "/")
    fix = lambda s: re.sub(r"(!\[[^\]]*\]\()([^)\s]+)", lambda m: m[1] + rel(m[2]), s)
    for kind, kv, title, body, _ in items:
        p = parts(body)
        if kind == "text":
            o.append(fix(re.sub(r"(?m)^(#{2,4} .*?) \| (.*)$", r"\1（\2）", body)))
        elif kind == "pair":
            o.append(p[-1])
        elif kind in CALLOUTS:
            o.append(quote(f"**{CALLOUTS[kind]}{'：' + title if title else ''}**\n\n{body}"))
        elif kind == "lesson":
            secs = [s.strip().partition("\n") for s in p[1:]]
            o.append(quote(f"**基础课：{title}**\n\n{p[0]}\n\n" + "\n\n".join(
                f"**{i}. {h}**\n\n" + DEMO.sub("（交互演示见 HTML 版）", t).strip() for i, (h, _, t) in enumerate(secs, 1))))
        elif kind in ("symbols", "glossary"):
            h = "| 符号 | 含义 | 形状或单位 |" if kind == "symbols" else "## 术语表\n\n| 中文 | 英文 | 解释 |"
            o.append(h + "\n|:--|:--|:--|\n" + "\n".join("| " + " | ".join(c.replace("|", r"\|") for c in r) + " |" for r in parse_rows(body, 3)))
        elif kind == "derive":
            o.append(quote(f"**一步步推导：{title}**\n\n" + "\n\n".join(
                f"**第 {i} 步：{s.strip().partition(chr(10))[0]}**\n\n{s.strip().partition(chr(10))[2].strip()}" for i, s in enumerate(p, 1))))
        elif kind == "check":
            o.append(quote(f"**想一想**\n\n{p[0]}\n\n**答案**：{chr(10).join(p[1:]).strip()}"))
        elif kind == "figure" and len(p) == 3:
            o.append(f"![{kv.get('id', '')}]({rel(kv.get('src', ''))})\n\n{p[1]}\n\n" + quote("**怎么看这张图**\n\n" + p[2]))
        elif kind == "table" and len(p) == 4:
            o.append(f"{p[1]}\n\n{p[2]}\n\n" + quote("**怎么看这张表**\n\n" + p[3]))
        elif kind == "demo":
            o.append(quote(f"**{title}**（交互演示见 HTML 版）\n\n{p[0]}"))
        elif kind == "references":
            o.append(body)
    return "\n\n".join(x.strip("\n") for x in o if x.strip()) + "\n"


# ---------- 检查 ----------
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def numbers(s):
    s = re.sub(r"(?s)\$\$.*?\$\$|\$[^$\n]+\$", " ", s)
    return {n.replace(",", "").rstrip(".") for n in NUM.findall(re.sub(r"(?<=\d)[–—~～-](?=\d)", " ", s))}


def check_content(items):
    pid, tags, explained, ids, mentioned = 0, [], set(), set(), {}
    for kind, kv, title, body, line in items:
        for t in re.findall(r"\\tag\{([^}]+)\}", body if kind != "pair" else parts(body)[-1]):
            if kind in ("text", "pair"):
                tags.append(t)
        if kind in ("symbols", "derive", "example", "explain"):
            explained |= set(re.split(r"[,，\s]+", kv.get("eq", "")))
        if kind in ("figure", "table"):
            ids.add(re.sub(r"\s", "", kv.get("id", "")))
        if kind == "pair":
            pid += 1
            p = parts(body)
            if len(p) == 2:
                miss = numbers(p[0]) - numbers(p[1])
                if miss:
                    warns.append(f"第 {line} 行（段 {pid}）：原文数字未出现在译文中：{', '.join(sorted(miss))}")
                a, b = p[0].count("$$") // 2, p[1].count("$$") // 2
                if a != b:
                    warns.append(f"第 {line} 行（段 {pid}）：原文 {a} 个独立公式，译文 {b} 个")
        for m in re.finditer(r"(图|表)\s?(S?[0-9]+|[IVX]+)(?![\w.])", body):
            mentioned.setdefault(m[1] + m[2], line)
        if kind != "demo" and re.sub(r"(?s)```.*?```|`[^`\n]*`|\$\$.*?\$\$", "", body).replace(r"\$", "").count("$") % 2:
            errors.append(f"第 {line} 行：`{kind}` 块中 $ 不成对")
    for t in sorted({t for t in tags if tags.count(t) > 1}):
        errors.append(f"公式编号重复：{t}")
    nums = sorted(int(t) for t in tags if t.isdigit())
    gap = sorted(set(range(1, nums[-1] + 1)) - set(nums)) if nums else []
    if gap:
        warns.append(f"公式编号不连续，缺：{gap}（原文如此或只译部分章节时可忽略）")
    taught = {n for k, kv, _, _, _ in items if k == "lesson" for n in lesson_names(kv)}
    for k, kv, _, b, line in items:
        if k == "lesson" and not re.search(r"(?m)^常见疑问", b):
            warns.append(f"第 {line} 行：基础课“{kv.get('id')}”没有“常见疑问”小节")
    brief = [g[0] for k, _, _, b, _ in items if k == "glossary" for g in parse_rows(b, 3) if not taught & set(re.split(r"\s*/\s*", g[0]))]
    if brief:
        print("只有一句话解释的术语（确认入门读者不需要基础课）：" + "、".join(brief))
    left = [t for t in tags if t not in explained]
    if left:
        warns.append(f"公式没有配套讲解（symbols/derive/example/explain 的 eq=）：{left}")
    lost = [k for k in mentioned if k not in ids]
    if lost:
        warns.append(f"正文提到但没有收录的图表：{lost}")
    todo = sum(b.count("待核对") for _, _, _, b, _ in items)
    if todo:
        warns.append(f"有 {todo} 处“待核对”")
    return pid, len(tags)


def words(s):
    s = re.sub(r"(?s)\$\$.*?\$\$|\$[^$\n]+\$", " ", s)
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s).replace("ﬁ", "fi").replace("ﬂ", "fl")
    return re.findall(r"[a-z]+", s.lower().replace("-", ""))


def check_coverage(items, source):
    """用 5 词片段比对原文，找出没有收进源稿的段落"""
    N, have = 5, set()
    for kind, _, _, body, _ in items:
        if kind in ("pair", "figure", "table", "references", "text"):
            w = words(body if kind in ("references", "text") else parts(body)[0])
            have |= {tuple(w[i:i + N]) for i in range(len(w) - N + 1)}
    src = words(source)
    hit = [False] * len(src)
    for i in range(len(src) - N + 1):
        if tuple(src[i:i + N]) in have:
            hit[i:i + N] = [True] * N
    runs, i = [], 0
    while i < len(src):
        if hit[i]:
            i += 1; continue
        j = i
        while j < len(src) and not any(hit[j:j + 2]):
            j += 1
        j = max(j, i + 1)
        seg = src[i:j]
        if len(seg) >= 12 and sum(map(len, seg)) / len(seg) > 3.4:  # 跳过公式、图内文字碎片
            runs.append((len(seg), " ".join(seg[:14])))
        i = j
    print(f"原文覆盖：{sum(hit) / max(len(src), 1):.1%} 的词已收录；疑似遗漏 {len(runs)} 段")
    for n, s in runs[:40]:
        print(f"  - {n} 词：{s} …")


def check_browser(path):
    exe = next((x for x in map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")) if x), None)
    exe = exe or next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                                   r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") if os.path.exists(p)), None)
    if not exe:
        return print("浏览器检查：未执行（没有找到 Chrome/Edge）")
    with tempfile.TemporaryDirectory() as d:
        try:
            dom = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={d}", "--virtual-time-budget=8000",
                                  "--dump-dom", Path(path).resolve().as_uri()], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
        except (subprocess.TimeoutExpired, OSError) as e:
            return warns.append(f"浏览器检查没有完成：{type(e).__name__}")
    m = re.search(r'data-check="([^"]*)"', dom)
    if not m:
        return errors.append("浏览器检查：页面脚本没有运行完")
    print("浏览器检查：" + html.unescape(m[1]))
    if "公式错误 0" not in m[1] or "脚本错误 0" not in m[1]:
        errors.append("浏览器检查发现错误：" + html.unescape(m[1]))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("paper"); a.add_argument("-o", "--output", required=True)
    a.add_argument("--md", help="同时导出普通 Markdown"); a.add_argument("--source", help="原文纯文本，用于漏译检查")
    a.add_argument("--no-browser", action="store_true")
    x = a.parse_args()
    src = Path(x.paper).resolve()
    meta, items = parse(src.read_text(encoding="utf-8"))
    for k in ("title", "title_zh", "scope"):
        if not meta.get(k):
            errors.append(f"开头信息缺少 {k}")
    content, toc, _ = to_html(meta, items, src.parent)
    for ref in sorted(set(re.findall(r'class="ref" href="#([^"]+)"', content))):
        if f'id="{ref}"' not in content:  # 没有收录的图表和公式不做成链接
            content = re.sub(rf'<a class="ref" href="#{re.escape(ref)}">(.*?)</a>', r"\1", content)
    kt = ASSETS / "vendor" / "katex"
    font = lambda m: f'src:url(data:font/woff2;base64,{base64.b64encode((kt / "fonts" / m[1]).read_bytes()).decode()}) format("woff2")'
    css = re.sub(r'src:url\(fonts/([\w-]+\.woff2)\) format\("woff2"\)[^;}]*', font, (kt / "katex.min.css").read_text(encoding="utf-8"))
    css += (ASSETS / "page.css").read_text(encoding="utf-8")
    js = (kt / "katex.min.js").read_text(encoding="utf-8") + "\n" + (ASSETS / "page.js").read_text(encoding="utf-8")
    out = Path(x.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(meta, content, toc, css, js), encoding="utf-8")
    if x.md:
        Path(x.md).write_text(to_markdown(meta, items, src.parent, Path(x.md).resolve().parent), encoding="utf-8")
    n, e = check_content(items)
    print(f"段落 {n}，带编号公式 {e}，HTML {out.stat().st_size / 1e6:.1f} MB")
    if x.source:
        check_coverage(items, Path(x.source).read_text(encoding="utf-8", errors="replace"))
    if not x.no_browser:
        check_browser(out)
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
