#!/usr/bin/env python3
"""教程精讲批量生成器：以各章主笔记 README.md 为内容源、内嵌 figs/ 已有 SVG，
批量生成 `教程精讲/<N.x><主题>精讲.html` 单文件自包含精讲页，并同步生成章节目录 README。

用法：
    python3 tools/build_lectures.py --all          # 全部章节（跳过已存在页面）
    python3 tools/build_lectures.py "学习笔记/上篇/第05章-软件工程基础知识"   # 单章
    python3 tools/build_lectures.py --all --force   # 覆盖已存在页面（慎用）
"""
import re
import sys
import argparse
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent.parent

# 已有手工精讲页的章节/小节，批量生成时跳过
SKIP_CHAPTERS = {"第01章-绪论"}          # 第01章五讲已手工完成
SKIP_SECTIONS = {"2.5"}                  # 第02章 2.5 已手工完成

PALETTE = [
    ("#1e40af", "#2563eb", "#3b82f6"), ("#0c4a6e", "#0369a1", "#0891b2"),
    ("#065f46", "#059669", "#10b981"), ("#581c87", "#7e22ce", "#a855f7"),
    ("#7c2d12", "#b45309", "#d97706"), ("#166534", "#15803d", "#22c55e"),
    ("#831843", "#be185d", "#ec4899"), ("#1e3a8a", "#3730a3", "#6366f1"),
    ("#134e4a", "#0f766e", "#14b8a6"), ("#7f1d1d", "#b91c1c", "#ef4444"),
    ("#312e81", "#4338ca", "#6366f1"), ("#164e63", "#0e7490", "#06b6d4"),
    ("#422006", "#78350f", "#a16207"), ("#052e16", "#14532d", "#16a34a"),
    ("#3b0764", "#6d28d9", "#8b5cf6"), ("#4c1d95", "#5b21b6", "#7c3aed"),
    ("#0f172a", "#334155", "#475569"), ("#713f12", "#a16207", "#ca8a04"),
    ("#153e75", "#1d4ed8", "#3b82f6"), ("#831843", "#9d174d", "#be123c"),
]

CSS = """
  :root{
    --blue:#2563eb; --deep:#1d4ed8; --ink:#1e293b; --gray:#64748b;
    --orange:#f59e0b; --green:#16a34a; --red:#dc2626;
    --bg:#eef2f7; --card:#ffffff; --line:#e2e8f0; --theme:{c1};
  }
  *{{box-sizing:border-box}}
  body{{margin:0; background:var(--bg); color:var(--ink);
    font-family:"Microsoft YaHei","微软雅黑","PingFang SC","Noto Sans CJK SC",sans-serif;
    line-height:1.75; font-size:15px;}}
  .wrap{{max-width:1010px; margin:0 auto; padding:26px 18px 70px}}
  a{{color:var(--deep); text-decoration:none}} a:hover{{text-decoration:underline}}
  .hero{{background:linear-gradient(135deg,{c0} 0%,{c1} 55%,{c2} 100%);
    color:#fff; border-radius:16px; padding:30px 34px 26px;
    box-shadow:0 6px 22px rgba(0,0,0,.22);}}
  .hero .crumb{{font-size:13px; opacity:.85; letter-spacing:.5px}}
  .hero h1{{margin:6px 0 8px; font-size:30px; letter-spacing:1px}}
  .hero p.sub{{margin:0 0 14px; font-size:14.5px; opacity:.92}}
  .hero .tags{{display:flex; flex-wrap:wrap; gap:8px}}
  .hero .tag{{background:rgba(255,255,255,.18); border:1px solid rgba(255,255,255,.4);
    border-radius:999px; padding:3px 13px; font-size:12.5px;}}
  nav.toc{{position:sticky; top:0; z-index:50; margin:18px 0 22px;
    background:rgba(255,255,255,.94); backdrop-filter:blur(6px);
    border:1px solid var(--line); border-radius:12px; padding:10px 14px;
    display:flex; flex-wrap:wrap; gap:8px; box-shadow:0 3px 12px rgba(15,23,42,.08);}}
  nav.toc a{{font-size:13.5px; color:var(--ink); background:#f1f5f9;
    border:1px solid var(--line); border-radius:999px; padding:4px 14px;}}
  nav.toc a:hover{{background:#e2e8f0; text-decoration:none}}
  nav.toc a.hot{{background:#fff7ed; border-color:#fdba74; color:#b45309}}
  section.sec{{background:var(--card); border-radius:14px; padding:26px 30px 30px;
    margin:20px 0; box-shadow:0 3px 14px rgba(15,23,42,.07);}}
  h2.sec-title{{display:flex; align-items:center; gap:12px; font-size:22px; margin:0 0 4px;
    padding-bottom:12px; border-bottom:2px solid #e8edf5;}}
  h2.sec-title .no{{background:var(--theme); color:#fff; border-radius:10px;
    font-size:15px; padding:4px 12px; white-space:nowrap;}}
  .sec-sub{{color:var(--gray); font-size:13.5px; margin:2px 0 16px}}
  h4{{font-size:15.5px; margin:20px 0 8px; color:#334155}}
  .sec h3{{font-size:17px; margin:24px 0 10px; color:var(--theme);
    border-left:4px solid var(--theme); padding-left:10px}}
  .card{{border-radius:10px; padding:13px 18px; margin:14px 0; font-size:14.2px}}
  .card p{{margin:6px 0}}
  .example{{background:#fff7ed; border:1px solid #fdba74; border-left:5px solid var(--orange)}}
  .mnemonic{{background:#f0fdf4; border:1px solid #86efac; border-left:5px solid var(--green)}}
  .quote{{background:#eff6ff; border:1px solid #bfdbfe; border-left:5px solid var(--blue)}}
  .warn{{background:#fef2f2; border:1px solid #fca5a5; border-left:5px solid var(--red)}}
  .card .tagline{{font-weight:bold; font-size:13px; letter-spacing:1px}}
  table.tbl{{width:100%; border-collapse:collapse; margin:14px 0; font-size:13.8px}}
  table.tbl th{{background:var(--theme); color:#fff; padding:9px 10px; text-align:center;
    border:1px solid #cbd5e1; font-size:13.5px;}}
  table.tbl td{{border:1px solid var(--line); padding:8px 11px; vertical-align:top}}
  table.tbl tbody tr:nth-child(even){{background:#f8fafc}}
  figure.fig{{background:#fbfdff; border:1px solid #dbe7f7; border-radius:12px;
    padding:14px 12px 10px; margin:16px 0;}}
  figure.fig svg{{width:100%; height:auto; display:block}}
  figure.fig figcaption{{text-align:center; color:var(--gray); font-size:12.8px; margin-top:9px}}
  ul.list, ol.list{{padding-left:24px; margin:10px 0}} ul.list li, ol.list li{{margin:7px 0; font-size:14.3px}}
  ol.pit{{padding-left:22px; margin:10px 0}} ol.pit li{{margin:9px 0; font-size:14.4px}}
  ol.pit li b{{color:#b91c1c}}
  .quiz{{background:#f8fafc; border:1px dashed #94a3b8; border-radius:10px;
    padding:12px 18px; margin:12px 0}}
  .quiz .q{{font-size:14.3px; margin:4px 0}} .quiz .opts{{color:#475569; font-size:13.6px; margin:2px 0 4px}}
  details{{background:#fff; border:1px solid var(--line); border-radius:8px; padding:8px 16px; margin:10px 0}}
  details summary{{cursor:pointer; font-weight:bold; color:var(--deep); font-size:14px}}
  details .ans{{font-size:13.8px; margin-top:8px}} details .ans p{{margin:6px 0}}
  footer{{color:var(--gray); text-align:center; font-size:12.5px; margin-top:26px}}
  code{{background:#f1f5f9; border-radius:4px; padding:1px 5px; font-size:13px}}
  @media (max-width:640px){{.wrap{{padding:14px 10px 50px}} section.sec{{padding:18px 16px 22px}}
    .hero h1{{font-size:24px}} nav.toc{{justify-content:center}}}}
  @media print{{body{{background:#fff}} nav.toc{{display:none}}
    section.sec{{box-shadow:none; border:1px solid #ddd; break-inside:avoid-page}}
    figure.fig{{break-inside:avoid}} .card{{break-inside:avoid}}}}
"""

CSS = CSS.replace("{{", "{").replace("}}", "}")

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} · 章节精讲</title>
<style>{css}</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="crumb">{crumb}</div>
    <h1>{title}</h1>
    <p class="sub">{sub}</p>
    <div class="tags">{tags}</div>
  </header>
  <nav class="toc">{toc}</nav>
  {body}
  <footer>{footer}</footer>
</div>
</body>
</html>
"""

RE_SEC = re.compile(r"^### (\d+(?:\.\d+)+)\s*(.*)$")
RE_H4 = re.compile(r"^####\s+(.*)$")
RE_IMG = re.compile(r"!\[(.*?)\]\((.*?)\)")
RE_OL = re.compile(r"^\d+\.\s+")


def md_inline(s: str) -> str:
    s = escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def grams(text: str) -> set:
    text = re.sub(r"[*`>#|\-\s（）()【】。：:、,，；;]", "", text)
    zh = re.findall(r"(?=([\u4e00-\u9fff]{2}))", text)
    en = re.findall(r"[A-Za-z][A-Za-z0-9.+#-]{2,}", text)
    return set(zh) | {t.lower() for t in en}


def overlap(a_text: str, b_grams: set) -> int:
    return len(grams(a_text) & b_grams)


def parse_blocks(lines, figs_dir: Path):
    """把小节 Markdown 行列表转换为 (anchor_title, html) 块序列"""
    blocks, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        # 子标题
        m = RE_H4.match(line)
        if m:
            title = re.sub(r"[⭐].*$", "", m.group(1)).strip()
            blocks.append((title, f'<h4>{md_inline(m.group(1))}</h4>'))
            i += 1
            continue
        # 图片（单行图）
        m = RE_IMG.match(line.strip())
        if m and line.strip().endswith(")"):
            alt, path = m.group(1), m.group(2)
            svg_file = figs_dir / Path(path).name
            inner = ""
            if svg_file.exists():
                inner = svg_file.read_text(encoding="utf-8")
                inner = re.sub(r"<\?xml.*?\?>\s*", "", inner)
                inner = re.sub(r"<!DOCTYPE.*?>\s*", "", inner)
            else:
                blocks.append((None, f'<div class="card warn"><p>缺少插图文件：{escape(path)}</p></div>'))
                i += 1
                continue
            blocks.append((None,
                f'<figure class="fig">{inner}<figcaption>{md_inline(alt)}</figcaption></figure>'))
            i += 1
            continue
        # 表格块
        if line.lstrip().startswith("|"):
            tbl = []
            while i < n and lines[i].lstrip().startswith("|"):
                tbl.append(lines[i].strip())
                i += 1
            rows = []
            for r in tbl:
                if re.match(r"^\|[\s:|-]+\|$", r):
                    continue
                cells = [c.strip() for c in r.strip("|").split("|")]
                rows.append(cells)
            if not rows:
                continue
            width = max(len(r) for r in rows)
            head = rows[0] + [""] * (width - len(rows[0]))
            html_rows = []
            for r in rows[1:]:
                r = r + [""] * (width - len(r))
                html_rows.append("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in r) + "</tr>")
            blocks.append((None,
                '<table class="tbl"><thead><tr>'
                + "".join(f"<th>{md_inline(c)}</th>" for c in head)
                + f"</tr></thead><tbody>{''.join(html_rows)}</tbody></table>"))
            continue
        # 引用块
        if line.lstrip().startswith(">"):
            quote = []
            while i < n and lines[i].lstrip().startswith(">"):
                quote.append(lines[i].lstrip().lstrip(">").strip())
                i += 1
            text = "<br>".join(md_inline(q) for q in quote if q)
            joined = "".join(quote)
            stripped = joined.lstrip("助记：:易错　 ").strip()
            if joined.startswith("助记"):
                cls, tag = "mnemonic", "助记"
                text = "<br>".join(md_inline(re.sub(r"^助记[:：]\s*", "", q)) for q in quote if q)
            elif joined.startswith("易错"):
                cls, tag = "warn", "易错"
                text = "<br>".join(md_inline(re.sub(r"^易错[:：]\s*", "", q)) for q in quote if q)
            elif "助记" in joined:
                cls, tag = "mnemonic", "助记"
            elif "易错" in joined:
                cls, tag = "warn", "易错"
            elif joined[:6].startswith("举例") or joined.startswith("举例"):
                cls, tag = "example", "举例"
            else:
                cls, tag = "quote", "要点"
            blocks.append((None, f'<div class="card {cls}"><p><span class="tagline">{tag}</span>　{text}</p></div>'))
            continue
        # 无序列表块
        if line.lstrip().startswith("- "):
            items = []
            while i < n and lines[i].lstrip().startswith("- "):
                items.append(lines[i].lstrip()[2:].strip())
                i += 1
            lis = "".join(f"<li>{md_inline(t)}</li>" for t in items)
            blocks.append((None, f'<ul class="list">{lis}</ul>'))
            continue
        # 有序列表块
        if RE_OL.match(line.strip()):
            items = []
            while i < n and RE_OL.match(lines[i].strip()):
                items.append(RE_OL.sub("", lines[i].strip()).strip())
                i += 1
            lis = "".join(f"<li>{md_inline(t)}</li>" for t in items)
            blocks.append((None, f'<ol class="list">{lis}</ol>'))
            continue
        # 普通段落
        para = [line.strip()]
        i += 1
        while i < n and lines[i].strip() and not any(
                lines[i].lstrip().startswith(c) for c in ("|", ">", "-", "!", "#")) \
                and not RE_OL.match(lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        blocks.append((None, f'<p>{md_inline(" ".join(para))}</p>'))
    return blocks


def split_sections(md_text: str):
    """返回 (meta_lines, outline_rows, sections, pitfalls_rows, pitfalls_items, quizzes, answers)"""
    lines = md_text.splitlines()
    sec_pos = []
    for idx, ln in enumerate(lines):
        m = RE_SEC.match(ln)
        if m:
            sec_pos.append((idx, m.group(1), m.group(2)))
    zones = {}
    for name in ("一、大纲考点", "二、知识点笔记", "三、重点与易错点", "四、练习与真题", "六、参考答案"):
        for idx, ln in enumerate(lines):
            if ln.startswith("## ") and name in ln:
                zones[name] = idx
                break

    meta = [l for l in lines[: zones.get("一、大纲考点", 10)] if l.strip()]

    sections = []
    for k, (idx, num, title) in enumerate(sec_pos):
        end = sec_pos[k + 1][0] if k + 1 < len(sec_pos) else zones.get("三、重点与易错点", len(lines))
        body = [l for l in lines[idx + 1:end] if l.strip() != ""]
        sections.append({"num": num, "title": title, "lines": body})

    p_lines = lines[zones.get("三、重点与易错点", 0): zones.get("四、练习与真题", 0)]
    pitfalls_rows, pitfalls_items = [], []
    for ln in p_lines:
        if ln.lstrip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if not re.match(r"^[\s:|-]+$", ln.strip("|")) and not all(set(c) <= set("-: ") for c in cells):
                pitfalls_rows.append(cells)
    if not pitfalls_rows:
        for ln in p_lines:
            if ln.lstrip().startswith("- "):
                pitfalls_items.append(ln.lstrip()[2:].strip())

    q_lines = lines[zones.get("四、练习与真题", 0): zones.get("五、疑问与查漏补缺", zones.get("六、参考答案", len(lines)))]
    quizzes = []
    cur = None
    for ln in q_lines:
        s = ln.strip()
        m = re.match(r"^\*\*(\d+)\.\*\*\s*(.*)$", s)
        if m:
            if cur:
                quizzes.append(cur)
            cur = {"no": int(m.group(1)), "text": m.group(2), "opts": []}
            continue
        if cur and re.match(r"^[A-F][\.、．]", s):
            cur["opts"].append(s)
    if cur:
        quizzes.append(cur)

    a_lines = lines[zones.get("六、参考答案", len(lines)):]
    answers = {}
    for ln in a_lines:
        m = re.match(r"^\*\*(\d+)\.\*\*\s*(.*)$", ln.strip())
        if m:
            answers[int(m.group(1))] = m.group(2)

    o_lines = lines[zones.get("一、大纲考点", 0): zones.get("二、知识点笔记", 0)]
    outline_rows = []
    for ln in o_lines:
        if ln.lstrip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):
                outline_rows.append(cells)
    return meta, outline_rows, sections, (pitfalls_rows, pitfalls_items), quizzes, answers


def clean_title(raw: str) -> str:
    t = raw.strip()
    t = re.sub(r"⭐\s*【[^】]*】", "", t)
    t = re.sub(r"【[^】]*】", "", t)
    t = re.sub(r"（\d+(?:\.\d+)+）", "", t)
    t = t.replace("/", "、").replace("\\", "、").replace("?", "").replace("*", "")
    t = t.strip(" .-　")
    return t or raw.strip()


def quiz_card(q) -> str:
    opts = ""
    if q.get("opts"):
        opts = '<p class="opts">' + "<br>".join(md_inline(o) for o in q["opts"]) + "</p>"
    return f'<div class="quiz"><p class="q"><b>{q["no"]}.</b> {md_inline(q["text"])}</p>{opts}</div>'


def build_page(chapter_dir: Path, sec, meta, outline_rows, pitfalls, quizzes, answers,
               sec_index, total, palette, sec_grams, all_pages):
    c0, c1, c2 = palette
    figs_dir = chapter_dir / "figs"
    num, title_raw = sec["num"], sec["title"]
    title = clean_title(title_raw)
    chapter_no = chapter_dir.name.split("-")[0].replace("第", "").replace("章", "")
    page_name = f"{num}{title}精讲.html"

    marks = []
    if "⭐" in title_raw:
        marks.append("⭐ 重点")
    for kw in ("高频考点", "易错", "必背"):
        if kw in title_raw:
            marks.append(kw)
    tags_html = "".join(f'<span class="tag">{escape(t)}</span>' for t in (marks or ["考点精讲"]))

    # 大纲考点匹配
    sub_outline = []
    for row in outline_rows:
        row_text = " ".join(row)
        if num in row_text or any(num in cell for cell in row):
            sub_outline.append(row)
    sub_text = "；".join(" ".join(r[1:]) for r in sub_outline)[:160] if sub_outline else \
        f"本页内容出自《系统架构设计师教程（第 2 版）》第 {chapter_no} 章 {num} 小节，由主笔记整理。"

    blocks = parse_blocks(sec["lines"], figs_dir)
    body_html = "".join(h for _, h in blocks)

    # 相关易错（重合度 top4）
    pit_rows, pit_items = pitfalls
    rel_pit = []
    if pit_rows:
        scored = [(overlap(" ".join(r), sec_grams), r) for r in pit_rows[1:]]
        scored = [x for x in scored if x[0] >= 3]
        scored.sort(key=lambda x: -x[0])
        rel_pit = [r for _, r in scored[:4]]
    pit_html = ""
    if rel_pit:
        width = len(pit_rows[0])
        rows_h = "".join(
            "<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in r) + "</tr>" for r in rel_pit)
        pit_html = (f'<section class="sec" id="pitfalls"><h2 class="sec-title">'
                    f'<span class="no">易错</span>相关重点与易错</h2>'
                    f'<table class="tbl"><tbody>{rows_h}</tbody></table></section>')
    elif pit_items:
        scored = [(overlap(t, sec_grams), t) for t in pit_items]
        scored = [x for x in scored if x[0] >= 3]
        scored.sort(key=lambda x: -x[0])
        top = [t for _, t in scored[:4]]
        if top:
            lis = "".join(f"<li>{md_inline(t)}</li>" for t in top)
            pit_html = (f'<section class="sec" id="pitfalls"><h2 class="sec-title">'
                        f'<span class="no">易错</span>相关重点与易错</h2>'
                        f'<ol class="pit">{lis}</ol></section>')

    # 相关题目（重合度 top3）
    quiz_html = ""
    if quizzes:
        scored = [(overlap(q["text"], sec_grams), q) for q in quizzes]
        scored = [x for x in scored if x[0] >= 6]
        scored.sort(key=lambda x: -x[0])
        picked = sorted([q for _, q in scored[:3]], key=lambda q: q["no"])
        if picked:
            qcards = [quiz_card(q) for q in picked]
            ans_items = "".join(
                f'<p><b>{q["no"]}.</b> {md_inline(answers.get(q["no"], ""))}</p>' for q in picked)
            quiz_html = (f'<section class="sec" id="quiz"><h2 class="sec-title">'
                         f'<span class="no">自测</span>相关练习（先做后看）</h2>'
                         + "".join(qcards)
                         + f'<details><summary>点开核对参考答案</summary><div class="ans">{ans_items}</div></details>'
                         + '</section>')

    # 章末全量练习（最后一讲）
    if sec_index == total - 1 and quizzes:
        qcards = "".join(quiz_card(q) for q in quizzes)
        ans_items = "".join(f'<p><b>{no}.</b> {md_inline(a)}</p>' for no, a in sorted(answers.items()))
        quiz_html += (f'<section class="sec" id="quiz-all"><h2 class="sec-title">'
                      f'<span class="no">全章</span>全章练习与参考答案</h2>{qcards}'
                      f'<details><summary>点开核对全章参考答案</summary><div class="ans">{ans_items}</div></details>'
                      f'</section>')

    prev_page = all_pages[sec_index - 1] if sec_index > 0 else None
    next_page = all_pages[sec_index + 1] if sec_index + 1 < total else None
    nav = ""
    if prev_page:
        nav += f' 上一讲：<a href="{prev_page}">{Path(prev_page).stem.replace("精讲", "")}</a>'
    if next_page:
        nav += ('　' if nav else '') + f'下一讲：<a href="{next_page}">{Path(next_page).stem.replace("精讲", "")}</a>'
    footer = (f'第 {chapter_no} 章 · {num} {escape(title)} 精讲页'
              f' · 本章目录：<a href="index.html">教程精讲目录</a>{nav}')

    toc = (f'<a href="#content">本节精讲</a>'
           + ('<a href="#pitfalls" class="hot">相关易错</a>' if pit_html else '')
           + ('<a href="#quiz" class="hot">相关练习</a>' if quiz_html else '')
           + f'<a href="index.html">本章目录</a>')

    css = CSS.replace("{c0}", c0).replace("{c1}", c1).replace("{c2}", c2)
    html_out = PAGE.format(
        title=escape(f"{num} {title}"),
        css=css,
        crumb=escape(f'软考「系统架构设计师（第二版）」备考 · 第 {chapter_no} 章 · 第 {sec_index + 1} 讲'),
        sub=escape(sub_text[:200]),
        tags=tags_html,
        toc=toc,
        body=(f'<section class="sec" id="content"><h2 class="sec-title">'
              f'<span class="no">{num}</span>{escape(title)}</h2>'
              f'<p class="sec-sub">内容出自本章主笔记「知识点笔记」，图示内嵌自 figs/ 插图源文件</p>'
              + body_html + '</section>' + pit_html + quiz_html),
        footer=footer,
    )
    return page_name, html_out


def page_sort_key(name: str):
    """按文件名前缀的小节号数值排序，如 9.10 排在 9.2 之后"""
    m = re.match(r"^(\d+(?:\.\d+)*)", name)
    if not m:
        return ((0,), name)
    return (tuple(int(x) for x in m.group(1).split(".")), "")


def build_index_page(chapter_dir: Path, name: str, palette, chapter_no: str):
    """生成本章教程精讲 HTML 目录页 index.html（列出目录下全部精讲页）"""
    out_dir = chapter_dir / "教程精讲"
    pages = sorted((p.name for p in out_dir.glob("*.html") if p.name != "index.html"),
                   key=page_sort_key)
    if not pages:
        return False
    c0, c1, c2 = palette
    rows = "".join(
        f'<tr><td style="text-align:center">{i + 1}</td>'
        f'<td><a href="{escape(p)}">{escape(Path(p).stem.replace("精讲", ""))}</a></td></tr>'
        for i, p in enumerate(pages))
    css = CSS.replace("{c0}", c0).replace("{c1}", c1).replace("{c2}", c2)
    body = (f'<section class="sec" id="catalog"><h2 class="sec-title">'
            f'<span class="no">目录</span>本章精讲页索引（共 {len(pages)} 讲）</h2>'
            f'<p class="sec-sub">点击小节进入对应精讲页；页面单文件自包含、SVG 内嵌，'
            f'可本地浏览器直接打开，或在本目录启动 <code>python3 -m http.server 8066</code> 浏览</p>'
            f'<table class="tbl"><thead><tr><th style="width:18%">讲次</th><th>小节</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></section>')
    html_out = PAGE.format(
        title=f"第 {chapter_no} 章 教程精讲目录",
        css=css,
        crumb=f'软考「系统架构设计师（第二版）」备考 · 第 {chapter_no} 章 · {escape(name)}',
        sub=f"本章各小节精讲页 HTML 索引（数据源：主笔记 README.md；Markdown 版索引见同目录 README.md）",
        tags='<span class="tag">本章目录</span>',
        toc=f'<a href="../README.md">本章主笔记</a><a href="#catalog" class="hot">精讲页索引</a>',
        body=body,
        footer=f'第 {chapter_no} 章 · 教程精讲目录',
    )
    (out_dir / "index.html").write_text(html_out, encoding="utf-8")
    return True


def build_chapter(chapter_dir: Path, force=False, quiet=False):
    name = chapter_dir.name
    readme = chapter_dir / "README.md"
    if not readme.exists():
        print(f"[skip] {name}: 无 README.md")
        return []
    md_text = readme.read_text(encoding="utf-8")
    meta, outline_rows, sections, pitfalls, quizzes, answers = split_sections(md_text)
    if not sections:
        print(f"[skip] {name}: 未解析到小节")
        return []

    ch_idx = 0
    m = re.match(r"第(\d+)章", name)
    if m:
        ch_idx = (int(m.group(1)) - 1) % len(PALETTE)
    palette = PALETTE[ch_idx]

    out_dir = chapter_dir / "教程精讲"
    out_dir.mkdir(exist_ok=True)

    if name in SKIP_CHAPTERS:
        todo = []
    else:
        todo = [s for s in sections if s["num"] not in SKIP_SECTIONS or name != "第02章-计算机系统基础知识"]

    # 导航序列：待生成小节 + 目录中已存在的手工页（如第02章 2.5），保证页间互链不断档
    todo_nums = {s["num"] for s in todo}
    nav_pages = []
    for s in sections:
        page = f"{s['num']}{clean_title(s['title'])}精讲.html"
        if s["num"] in todo_nums or (out_dir / page).exists():
            nav_pages.append((s["num"], page))
    all_page_names = [p for _, p in nav_pages]
    pos = {num: i for i, (num, _) in enumerate(nav_pages)}

    written = []
    for sec in todo:
        idx = pos[sec["num"]]
        page_name = all_page_names[idx]
        target = out_dir / page_name
        if target.exists() and not force:
            continue
        sec_grams = grams("\n".join(sec["lines"]))
        page_name, html_out = build_page(
            chapter_dir, sec, meta, outline_rows, pitfalls, quizzes, answers,
            idx, len(all_page_names), palette, sec_grams, all_page_names)
        target = out_dir / page_name
        target.write_text(html_out, encoding="utf-8")
        written.append(page_name)

    # 章目录 README：汇总目录下实际存在的精讲页（手工章节保留其手工目录，不覆盖）
    existing = []
    if name not in SKIP_CHAPTERS:
        existing = sorted((p.name for p in out_dir.glob("*.html") if p.name != "index.html"),
                          key=page_sort_key)
        rows = "".join(
            f"| {i + 1} | [{escape(p)}]({escape(p)}) |\n" for i, p in enumerate(existing))
        toc_md = (
            f"# 教程精讲（{name}）\n\n"
            f"本章各小节精讲页面（每小节一个 `.html` 文件，单文件自包含、SVG 内嵌，"
            f"可直接用浏览器打开，或在本目录启动 `python3 -m http.server 8066` 浏览）。\n\n"
            f"**HTML 版目录**：浏览器打开 [`index.html`](index.html) 可点选进入各讲"
            f"（精讲页内「本章目录」即指向该页）。\n\n"
            f"| 讲次 | 页面 |\n| --- | --- |\n{rows}\n"
            f"## 页面规范\n\n"
            f"- 命名规范：`<小节号><主题>精讲.html`\n"
            f"- 内容结构：主笔记小节内容精讲（表格、举例、助记口诀）→ 内嵌 SVG 图示 → 相关易错 → 相关练习（答案折叠）\n"
            f"- 内容以本章主笔记 `README.md` 为数据源，可用 `python tools/build_lectures.py <章节目录>` 重新生成。\n")
        (out_dir / "README.md").write_text(toc_md, encoding="utf-8")

    # HTML 版章目录：所有章节（含手工章节）均生成
    chapter_no = name.split("-")[0].replace("第", "").replace("章", "")
    build_index_page(chapter_dir, name, palette, chapter_no)
    if not quiet:
        print(f"[ok] {name}: 小节 {len(todo)} 讲，已有 {len(existing)} 页，本次生成 {len(written)} 页")
    return written


def main():
    ap = argparse.ArgumentParser(description="批量生成教程精讲 HTML")
    ap.add_argument("chapter", nargs="?", help="章节目录，如 学习笔记/上篇/第05章-软件工程基础知识")
    ap.add_argument("--all", action="store_true", help="处理全部章节")
    ap.add_argument("--force", action="store_true", help="覆盖已存在页面")
    args = ap.parse_args()

    if args.all:
        targets = sorted((p for p in (ROOT / "学习笔记" / "上篇").iterdir() if p.is_dir() and p.name.startswith("第"))) + \
                  sorted((p for p in (ROOT / "学习笔记" / "下篇").iterdir() if p.is_dir() and p.name.startswith("第")))
    elif args.chapter:
        targets = [ROOT / args.chapter]
    else:
        ap.print_help()
        sys.exit(1)

    total_written = 0
    for ch in targets:
        total_written += len(build_chapter(ch, force=args.force))
    print(f"完成：共生成 {total_written} 个精讲页")


if __name__ == "__main__":
    main()
