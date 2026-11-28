# -*- coding: utf-8 -*-
"""把《软件说明书》markdown 生成软著用的 PDF（reportlab，不依赖 Office）。

特点：
- 自动识别 `【截图 N：说明】` 占位：若同目录存在 screenshot_N.png 就插图，否则画一个虚线占位框；
- A4、页眉「加载中游戏软件 V1.0」、页脚页码；
- 支持标题 / 段落 / 表格 / 列表 / 引用，中文按 CJK 断行。
"""
import glob
import os
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

BASE = os.path.dirname(os.path.abspath(__file__))
PROJECT = r"E:\Program Files (x86)\newGame\jianTou"
SRC = os.path.join(BASE, "软件说明书_加载中V1.0.md")
OUT = os.path.join(BASE, "软件说明书_加载中V1.0.pdf")
FONT_PATH = os.path.join(PROJECT, "ps", "font", "simhei.ttf")

SOFTWARE = "加载中游戏软件 V1.0"
FONT = "SimHei"
pdfmetrics.registerFont(TTFont(FONT, FONT_PATH))

# ---------- 样式 ----------
BODY = ParagraphStyle("body", fontName=FONT, fontSize=10.5, leading=18,
                      firstLineIndent=0, spaceAfter=4, wordWrap="CJK", alignment=TA_LEFT)
H1 = ParagraphStyle("h1", fontName=FONT, fontSize=18, leading=26, spaceBefore=14,
                    spaceAfter=10, wordWrap="CJK", textColor=colors.HexColor("#111111"))
H2 = ParagraphStyle("h2", fontName=FONT, fontSize=14, leading=22, spaceBefore=12,
                    spaceAfter=6, wordWrap="CJK")
H3 = ParagraphStyle("h3", fontName=FONT, fontSize=12, leading=20, spaceBefore=8,
                    spaceAfter=4, wordWrap="CJK")
LI = ParagraphStyle("li", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=2)
QUOTE = ParagraphStyle("quote", parent=BODY, textColor=colors.HexColor("#555555"),
                       fontSize=9.5, leftIndent=10)
CELL = ParagraphStyle("cell", fontName=FONT, fontSize=9, leading=13, wordWrap="CJK")
CELL_H = ParagraphStyle("cellh", fontName=FONT, fontSize=9, leading=13, wordWrap="CJK",
                        textColor=colors.HexColor("#222222"))
CAPTION = ParagraphStyle("caption", parent=BODY, fontSize=9, textColor=colors.HexColor("#666666"),
                         alignment=TA_CENTER, spaceBefore=3, spaceAfter=8)

COVER_T = ParagraphStyle("coverT", fontName=FONT, fontSize=30, leading=40,
                         alignment=TA_CENTER, spaceAfter=18)
COVER_S = ParagraphStyle("coverS", fontName=FONT, fontSize=12, leading=22,
                         alignment=TA_CENTER, textColor=colors.HexColor("#333333"))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def strip_bold(s):
    """去掉 markdown 的 ** 和 `，保留文字。"""
    return re.sub(r"\*\*(.+?)\*\*", r"\1", re.sub(r"`(.+?)`", r"\1", s))


def find_shot(n):
    """截图可以放在本目录，也可以放在 screenshot/ 子目录里。"""
    for folder in (BASE, os.path.join(BASE, "screenshot")):
        for ext in ("png", "jpg", "jpeg", "PNG", "JPG"):
            p = os.path.join(folder, "screenshot_%d.%s" % (n, ext))
            if os.path.exists(p):
                return p
    return None


def make_placeholder(n, desc):
    """没截图时画一个虚线框占位。"""
    box_w, box_h = 150 * mm, 55 * mm
    p = Paragraph(
        '<font color="#999999">［ 此处插入软件运行界面截图 ］</font><br/>'
        '<font color="#bbbbbb" size="8">%s<br/>（放入 screenshot_%d.png 后重新生成即自动插图）</font>'
        % (esc(desc), n),
        ParagraphStyle("ph", fontName=FONT, fontSize=9, leading=14, alignment=TA_CENTER))
    t = Table([[p]], colWidths=[box_w], rowHeights=[box_h])
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#bbbbbb"), None, (2, 2)),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fafafa")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    return t


def make_image(n, desc):
    path = find_shot(n)
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    max_w, max_h = 150 * mm, 95 * mm
    ratio = min(max_w / w, max_h / h)
    img = Image(path, width=w * ratio, height=h * ratio)
    return img


# ---------- 页眉页脚 ----------
def on_page(canv, doc):
    canv.saveState()
    canv.setFont(FONT, 9)
    canv.setFillColor(colors.HexColor("#444444"))
    canv.drawCentredString(A4[0] / 2, A4[1] - 42, SOFTWARE)
    canv.drawCentredString(A4[0] / 2, 30, "第 %d 页" % doc.page)
    canv.setStrokeColor(colors.HexColor("#cccccc"))
    canv.setLineWidth(0.4)
    canv.line(24 * mm, A4[1] - 50, A4[0] - 24 * mm, A4[1] - 50)
    canv.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4,
                      leftMargin=24 * mm, rightMargin=24 * mm,
                      topMargin=22 * mm, bottomMargin=22 * mm,
                      title=SOFTWARE, author="何冠怡")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=on_page)])

# ---------- 解析 markdown ----------
lines = open(SRC, "r", encoding="utf-8").read().splitlines()
story = []
i = 0
in_cover = True

while i < len(lines):
    raw = lines[i]
    line = raw.strip()

    if not line:
        i += 1
        continue

    if re.fullmatch(r"-{3,}", line):
        i += 1
        continue

    # 标题
    m = re.match(r"^(#{1,4})\s+(.*)$", line)
    if m:
        level, text = len(m.group(1)), strip_bold(m.group(2))
        if level == 1 and in_cover:
            # 封面
            story.append(Spacer(1, 55 * mm))
            story.append(Paragraph(esc(text), COVER_T))
            # 封面下方的信息行
            meta = []
            j = i + 1
            while j < len(lines) and (lines[j].strip().startswith(">") or not lines[j].strip()):
                if lines[j].strip().startswith(">"):
                    meta.append(strip_bold(lines[j].strip().lstrip("> ").strip()))
                j += 1
            for mt in meta:
                story.append(Paragraph(esc(mt), COVER_S))
            story.append(Spacer(1, 30 * mm))
            story.append(Paragraph("中国版权保护中心 计算机软件著作权登记", COVER_S))
            story.append(PageBreak())
            in_cover = False
            i = j
            continue
        style = {1: H1, 2: H2, 3: H3, 4: H3}.get(level, H3)
        story.append(Paragraph(esc(text), style))
        i += 1
        continue

    # 截图占位（要先于引用块判断，因为 md 里占位行常写成 "> **【截图 N…】**"）
    ms = re.search(r"【截图\s*(\d+)[：:]([^】]*)】", line)
    if ms:
        n, desc = int(ms.group(1)), ms.group(2)
        cap = "图 %d  %s" % (n, desc)
        if find_shot(n):
            story.append(KeepTogether([make_image(n, desc), Paragraph(esc(cap), CAPTION)]))
        else:
            story.append(KeepTogether([make_placeholder(n, desc), Paragraph(esc(cap), CAPTION)]))
        i += 1
        continue

    # 引用
    if line.startswith(">"):
        story.append(Paragraph(esc(strip_bold(line.lstrip("> ").strip())), QUOTE))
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
            data = []
            for ri, row in enumerate(rows):
                data.append([Paragraph(esc(strip_bold(row[ci] if ci < len(row) else "")),
                                      CELL_H if ri == 0 else CELL) for ci in range(cols)])
            avail = doc.width
            widths = [avail / cols] * cols
            tb = Table(data, colWidths=widths, repeatRows=1)
            tb.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bbbbbb")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(Spacer(1, 3))
            story.append(tb)
            story.append(Spacer(1, 8))
        continue

    # 列表
    if re.match(r"^[-*]\s+", line):
        txt = re.sub(r"^[-*]\s+", "", line)
        story.append(Paragraph("· " + esc(strip_bold(txt)), LI))
        i += 1
        continue
    if re.match(r"^\d+\.\s+", line):
        txt = re.sub(r"^\d+\.\s+", "", line)
        story.append(Paragraph("· " + esc(strip_bold(txt)), LI))
        i += 1
        continue

    story.append(Paragraph(esc(strip_bold(line)), BODY))
    i += 1

doc.build(story)
print("输出:", OUT, os.path.getsize(OUT) // 1024, "KB")

# 统计有多少张截图还缺
missing = [n for n in range(1, 12) if ("【截图 %d" % n) in open(SRC, encoding="utf-8").read()
           and not find_shot(n)]
print("缺少的截图编号:", missing if missing else "无")
