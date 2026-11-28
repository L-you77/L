# -*- coding: utf-8 -*-
"""把 AI 生成的图标处理成抖音小游戏可上传的 600x600（裁掉右下角水印）。"""
import glob
import os
import sys

from PIL import Image

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
srcs = sorted(glob.glob(os.path.join(SRC_DIR, "*.png")))
srcs = [p for p in srcs if "icon_600" not in p]
src = sys.argv[1] if len(sys.argv) > 1 else srcs[-1]
im = Image.open(src).convert("RGB")
w, h = im.size
print("原图:", w, "x", h)

# 1) 裁掉底部（水印在右下角）
CUT_BOTTOM = 90
im2 = im.crop((0, 0, w, h - CUT_BOTTOM))
w2, h2 = im2.size
print("裁底后:", w2, "x", h2)

# 2) 取中心正方形
s = min(w2, h2)
left = (w2 - s) // 2
top = (h2 - s) // 2
im3 = im2.crop((left, top, left + s, top + s))

# 3) 缩到 600x600
im3 = im3.resize((600, 600), Image.LANCZOS)
out = os.path.join(SRC_DIR, "icon_600.png")
im3.save(out, "PNG", optimize=True)
print("输出:", out, os.path.getsize(out) // 1024, "KB")
