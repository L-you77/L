# -*- coding: utf-8 -*-
"""把软件说明书的 markdown 转成 docx（软著要交 Word / PDF，方便直接在里面插截图）。"""
import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "软件说明书_加载中V1.0.md")
OUT = os.path.join(BASE, "软件说明书_加载中V1.0.docx")


def cn(run, size=10.5, bold=False, color=None):
    run.font.name = "宋体"
    run.font.size = Pt(size)
    run.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    if color:
        run.font.color.rgb = color


def add_inline(p, text, size=10.5, base_bold=False):
    """处理 **粗体** 与 `代码`。"""
    for seg in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not seg:
            continue
        if seg.startswith("**") and seg.endswith("**"):
            r = p.add_run(seg[2:-2])
            cn(r, size, True)
        elif seg.startswith("`") and seg.endswith("`"):
            r = p.add_run(seg[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(size - 0.5)
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        else:
            r = p.add_run(seg)
            cn(r, size, base_bold)


doc = Document()
sec = doc.sections[0]
sec.page_width = Mm(210)
sec.page_height = Mm(297)
sec.top_margin = Mm(22)
sec.bottom_margin = Mm(20)
sec.left_margin = Mm(24)
sec.right_margin = Mm(24)

lines = open(SRC, "r", encoding="utf-8").read().splitlines()
i = 0
first_h1_done = False

while i < len(lines):
    raw = lines[i]
    line = raw.strip()

    if not line:
        i += 1
        continue

    # 水平线：跳过
    if re.fullmatch(r"-{3,}", line):
        i += 1
        continue

    # 标题
    m = re.match(r"^(#{1,4})\s+(.*)$", line)
    if m:
        level = len(m.group(1))
        text = m.group(2)
        if level == 1 and not first_h1_done:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(text)
            cn(r, 24, True)
            p.paragraph_format.space_before = Pt(120)
            p.paragraph_format.space_after = Pt(30)
            first_h1_done = True
        else:
            h = doc.add_heading(level=min(level, 4))
            r = h.add_run(text)
            cn(r, 16 if level == 1 else 13 if level == 2 else 11.5, True)
        i += 1
        continue

    # 引用块
    if line.startswith(">"):
        p = doc.add_paragraph()
        r = p.add_run(line.lstrip("> ").strip())
        cn(r, 10, False, RGBColor(0x66, 0x66, 0x66))
        i += 1
        continue

    # 表格
    if line.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in row):
                rows.append(row)
            i += 1
        if rows:
            cols = max(len(r) for r in rows)
            tb = doc.add_table(rows=0, cols=cols)
            tb.style = "Table Grid"
            for ri, row in enumerate(rows):
                cells = tb.add_row().cells
                for ci in range(cols):
                    txt = row[ci] if ci < len(row) else ""
                    cp = cells[ci].paragraphs[0]
                    add_inline(cp, txt, 10, base_bold=(ri == 0))
            doc.add_paragraph()
        continue

    # 列表
    if re.match(r"^[-*]\s+", line):
        p = doc.add_paragraph(style="List Bullet")
        add_inline(p, re.sub(r"^[-*]\s+", "", line))
        i += 1
        continue
    if re.match(r"^\d+\.\s+", line):
        p = doc.add_paragraph(style="List Number")
        add_inline(p, re.sub(r"^\d+\.\s+", "", line))
        i += 1
        continue

    # 正文
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    add_inline(p, line)
    i += 1

doc.save(OUT)
print("输出:", OUT, os.path.getsize(OUT) // 1024, "KB")
