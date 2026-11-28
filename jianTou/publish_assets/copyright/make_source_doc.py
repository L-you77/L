# -*- coding: utf-8 -*-
"""生成软著申请用的源程序文档：A4、每页 50 行、页眉带软件名称与版本。

规则（中国版权保护中心）：
- 源程序超过 60 页时，只需提交前 30 页 + 后 30 页；
- 每页 50 行，页眉写「软件全称 + 版本号」，页脚标页码；
- 内容必须是连续的代码，不能靠空行凑数。
"""
import os
import unicodedata

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

PROJECT = r"E:\Program Files (x86)\newGame\jianTou"
SRC_DIR = os.path.join(PROJECT, "cs")
OUT_DIR = os.path.join(PROJECT, "publish_assets", "copyright")
OUT = os.path.join(OUT_DIR, "源程序_加载中V1.0.docx")

SOFTWARE = "加载中游戏软件 V1.0"
LINES_PER_PAGE = 50
HEAD_PAGES = 30
TAIL_PAGES = 30
MAX_COLS = 108          # 单行最大显示宽度，超出的硬折行，保证每页正好 50 行

os.makedirs(OUT_DIR, exist_ok=True)


def disp_width(s):
    """按显示宽度算：中日韩全角字符算 2，其他算 1。"""
    w = 0
    for ch in s:
        w += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return w


def split_by_width(s, limit=MAX_COLS):
    """把一行按显示宽度切成多段，中文注释长行也不会折行打乱页数。"""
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
    """按相对路径排序拼接所有 .cs 文件，返回显示行列表。"""
    files = []
    for root, _, names in os.walk(SRC_DIR):
        for n in names:
            if n.endswith(".cs"):
                files.append(os.path.join(root, n))
    files.sort()
    out = []
    # 顶部列出文件清单，便于审查员看清这是完整工程
    out.append("// ===== 源程序文件清单（共 %d 个 .cs 文件）=====" % len(files))
    for f in files:
        rel = os.path.relpath(f, PROJECT).replace("\\", "/")
        out.append("// " + rel)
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
                for seg in split_by_width(line):
                    out.append(seg)
    return out


def style_run(run, size=8):
    run.font.name = "Consolas"
    run.font.size = Pt(size)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def add_page(header_text):
    """新建一页，返回用来写行的段落对象。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(10.6)
    return p


doc = Document()

# 页面：A4 + 窄边距
sec = doc.sections[0]
sec.page_width = Mm(210)
sec.page_height = Mm(297)
sec.top_margin = Mm(18)
sec.bottom_margin = Mm(16)
sec.left_margin = Mm(16)
sec.right_margin = Mm(12)

# 页眉：软件全称 + 版本
hp = sec.header.paragraphs[0]
hp.text = ""
hr = hp.add_run(SOFTWARE)
style_run(hr, 9)
hp.alignment = WD_ALIGN_PARAGRAPH.CENTER

# 页脚：第 X 页
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.text = ""
run = fp.add_run("第 ")
style_run(run, 9)

run_page = fp.add_run()
style_run(run_page, 9)
fld_begin = OxmlElement("w:fldChar")
fld_begin.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText")
instr.set(qn("xml:space"), "preserve")
instr.text = "PAGE"
fld_end = OxmlElement("w:fldChar")
fld_end.set(qn("w:fldCharType"), "end")
run_page._r.append(fld_begin)
run_page._r.append(instr)
run_page._r.append(fld_end)

r2 = fp.add_run(" 页")
style_run(r2, 9)

lines = collect_lines()
total = (len(lines) + LINES_PER_PAGE - 1) // LINES_PER_PAGE
print("源程序显示行数:", len(lines), " 折合页数:", total)

head = lines[: HEAD_PAGES * LINES_PER_PAGE]
tail = lines[-(TAIL_PAGES * LINES_PER_PAGE):]

blocks = []
for i in range(0, len(head), LINES_PER_PAGE):
    blocks.append(head[i:i + LINES_PER_PAGE])
blocks.append(None)  # 省略提示页
for i in range(0, len(tail), LINES_PER_PAGE):
    blocks.append(tail[i:i + LINES_PER_PAGE])

for bi, chunk in enumerate(blocks):
    p = add_page(SOFTWARE)
    if bi > 0:
        # 用段落自身的分页属性，避免 add_page_break() 产生多余的空段落
        p.paragraph_format.page_break_before = True
    if chunk is None:
        line = p.add_run("…… 此处省略源程序中间部分（共 %d 页）……" % (total - 60))
        style_run(line, 10)
        continue
    for ln in chunk:
        p.add_run(ln + "\n")
    # 统一字体
    for r in p.runs:
        style_run(r, 8)

doc.save(OUT)
print("输出:", OUT)
print("大小:", os.path.getsize(OUT) // 1024, "KB")
