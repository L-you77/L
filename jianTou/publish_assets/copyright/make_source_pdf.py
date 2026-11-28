# -*- coding: utf-8 -*-
"""用 reportlab 直接生成软著源程序 PDF（不依赖 Office/WPS）。

版式：A4，每页 50 行，页眉「加载中游戏软件 V1.0」，页脚页码。
结构：前 30 页 + 1 页省略说明 + 后 30 页 = 61 页。
"""
import os
import unicodedata

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

PROJECT = r"E:\Program Files (x86)\newGame\jianTou"
SRC_DIR = os.path.join(PROJECT, "cs")
OUT_DIR = os.path.join(PROJECT, "publish_assets", "copyright")
OUT = os.path.join(OUT_DIR, "源程序_加载中V1.0.pdf")
FONT_PATH = os.path.join(PROJECT, "ps", "font", "simhei.ttf")

SOFTWARE = "加载中游戏软件 V1.0"
LINES_PER_PAGE = 50
HEAD_PAGES = 30
TAIL_PAGES = 30
MAX_COLS = 104
FONT = "SimHei"
FSIZE = 7.5
LEADING = 12.6


def disp_width(s):
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in s)


def split_by_width(s, limit=MAX_COLS):
    parts, cur, w = [], "", 0
    for ch in s:
        cw = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if w + cw > limit:
            parts.append(cur)
            cur, w = "", 0
        cur += ch
        w += cw
    if cur:
        parts.append(cur)
    return parts or [""]


def collect_lines():
    files = []
    for root, _, names in os.walk(SRC_DIR):
        for n in names:
            if n.endswith(".cs"):
                files.append(os.path.join(root, n))
    files.sort()
    out = ["// ===== 源程序文件清单（共 %d 个 .cs 文件）=====" % len(files)]
    for f in files:
        out.append("// " + os.path.relpath(f, PROJECT).replace("\\", "/"))
    out.append("// ===== 以下为源程序正文 =====")
    for f in files:
        rel = os.path.relpath(f, PROJECT).replace("\\", "/")
        out.append("")
        out.append("// ---------- " + rel + " ----------")
        with open(f, "r", encoding="utf-8", errors="replace") as fh:
            for raw in fh.read().splitlines():
                line = raw.rstrip("\r\n").replace("\t", "    ")
                if not line.strip():
                    out.append("")
                    continue
                out.extend(split_by_width(line))
    return out


pdfmetrics.registerFont(TTFont(FONT, FONT_PATH))

W, H = A4
LEFT, RIGHT = 45, 34
TOP_START = H - 62
BOTTOM_LIMIT = 40

lines = collect_lines()
total_pages = (len(lines) + LINES_PER_PAGE - 1) // LINES_PER_PAGE
print("显示行数:", len(lines), "折合页数:", total_pages)

head = lines[: HEAD_PAGES * LINES_PER_PAGE]
tail = lines[-(TAIL_PAGES * LINES_PER_PAGE):]

blocks = []
for i in range(0, len(head), LINES_PER_PAGE):
    blocks.append(head[i:i + LINES_PER_PAGE])
blocks.append(None)
for i in range(0, len(tail), LINES_PER_PAGE):
    blocks.append(tail[i:i + LINES_PER_PAGE])

c = canvas.Canvas(OUT, pagesize=A4)
c.setTitle(SOFTWARE)

for bi, chunk in enumerate(blocks):
    page_no = bi + 1
    # 页眉
    c.setFont(FONT, 9)
    c.drawCentredString(W / 2, H - 36, SOFTWARE)
    # 页脚
    c.drawCentredString(W / 2, 26, "第 %d 页" % page_no)
    # 正文
    c.setFont(FONT, FSIZE)
    if chunk is None:
        c.drawString(LEFT, TOP_START - LEADING * 3,
                     "…… 此处省略源程序中间部分（共 %d 页）……" % (total_pages - 60))
    else:
        y = TOP_START
        for ln in chunk:
            if y < BOTTOM_LIMIT:
                break
            c.drawString(LEFT, y, ln)
            y -= LEADING
    c.showPage()

c.save()
print("输出:", OUT)
print("大小:", os.path.getsize(OUT) // 1024, "KB")
