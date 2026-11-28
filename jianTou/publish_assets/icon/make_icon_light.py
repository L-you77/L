# -*- coding: utf-8 -*-
"""用游戏里真实的 JiaZai100.png 合成《加载中》的小游戏图标（淡色底）。"""
import os

from PIL import Image, ImageDraw, ImageFilter

SZ = 600
SRC = r"e:\Program Files (x86)\newGame\jianTou\ps\player\JiaZai\JiaZai100.png"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(OUT_DIR, "icon_600.png")

# ---------- 1. 淡色对角渐变背景 ----------
# 左上淡紫白 -> 右下淡青白
small = Image.new("RGB", (2, 2))
small.putpixel((0, 0), (250, 247, 255))
small.putpixel((1, 0), (246, 243, 255))
small.putpixel((0, 1), (238, 246, 255))
small.putpixel((1, 1), (229, 247, 251))
bg = small.resize((SZ, SZ), Image.BICUBIC)

# ---------- 2. 一块很淡的白色圆盘，给主角当底座 ----------
# 注意：RGB 要一起填白，否则透明黑会被模糊混进边缘，出现一圈脏灰边
plate = Image.new("RGBA", (SZ, SZ), (255, 255, 255, 0))
ImageDraw.Draw(plate).ellipse(
    [SZ // 2 - 232, SZ // 2 - 232, SZ // 2 + 232, SZ // 2 + 232],
    fill=(255, 255, 255, 150),
)
plate = plate.filter(ImageFilter.GaussianBlur(9))
bg = Image.alpha_composite(bg.convert("RGBA"), plate)

# ---------- 3. 抠掉白底 + 稍微压暗，让浅灰的棒在淡底上也能看清 ----------
src = Image.open(SRC).convert("RGBA")
px = src.load()
w, h = src.size
for y in range(h):
    for x in range(w):
        r, g, b, _ = px[x, y]
        mn = min(r, g, b)
        if mn > 246:                      # 纯白底 -> 全透明
            px[x, y] = (r, g, b, 0)
            continue
        a = int((255 - mn) * 2.6)
        a = 0 if a < 0 else (255 if a > 255 else a)
        k = 0.52                          # 整体压暗，保证在浅底上的对比度
        px[x, y] = (int(r * k), int(g * k), int(b * k), a)

# ---------- 4. 放大贴到中间 ----------
SUB = 400
sub = src.resize((SUB, SUB), Image.LANCZOS)
bg.paste(sub, ((SZ - SUB) // 2, (SZ - SUB) // 2), sub)

# ---------- 5. 几颗很淡的小方块做点缀 ----------
dots = Image.new("RGBA", (SZ, SZ), (0, 0, 0, 0))
dd = ImageDraw.Draw(dots)
for (cx, cy, s, al) in [
    (96, 122, 13, 38), (504, 146, 10, 34), (112, 470, 10, 32),
    (492, 456, 13, 38), (300, 78, 9, 28), (300, 522, 9, 28),
]:
    dd.rectangle([cx - s // 2, cy - s // 2, cx + s // 2, cy + s // 2],
                 fill=(146, 132, 196, al))
bg = Image.alpha_composite(bg.convert("RGBA"), dots)

bg.convert("RGB").save(OUT, "PNG", optimize=True)
print("输出:", OUT, os.path.getsize(OUT) // 1024, "KB", bg.size)
