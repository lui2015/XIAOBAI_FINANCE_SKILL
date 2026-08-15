#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xiaobai_finance_skill · 抖音/平台科普卡片生成器（对话 + 图表混排版）
基于漫画内容，输出 6 张竖版精美卡片图（1080×1440，3:4）：
- 前 5 张：师徒对话气泡 + 图表（定义卡 / 公式卡 / 对比表 / 策略卡 / 风险清单），生动讲透每个章节
- 第 6 张：纯图表整体总结（核心一句话 + 五章要点时间线 + 关键词 + 口诀），清晰直观复盘

用法：
    python3 generate_cards.py [输出目录]

依赖：Pillow（macOS 需系统字体 STHeiti / Hiragino）
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ================= 基础配置 =================
W, H = 1080, 1440                      # 3:4 竖版
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVATAR_TS = os.path.join(SKILL_DIR, "assets", "tangseng.png")   # 师傅(唐僧)
AVATAR_ZB = os.path.join(SKILL_DIR, "assets", "zhubajie.png")   # 小白(猪八戒)

F_BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"
F_LIGHT = "/System/Library/Fonts/STHeiti Light.ttc"
F_BODY = "/System/Library/Fonts/Hiragino Sans GB.ttc"

CONCEPT = "对冲基金"   # 换概念时改这里 + CARDS 内容

def font(path, size):
    return ImageFont.truetype(path, size, index=0)

# ================= 配色（沿用 skill 蓝紫主色调） =================
C = {
    "blue_deep": (30, 58, 138),      # #1e3a8a
    "blue":      (37, 99, 235),      # #2563eb
    "blue_light":(59, 130, 246),     # #3b82f6
    "blue_pale": (219, 234, 254),    # #dbeafe
    "blue_paler":(239, 246, 255),    # #eff6ff
    "orange":    (245, 158, 11),     # #f59e0b
    "orange_pale":(254, 243, 199),   # #fef3c7
    "red":       (220, 38, 38),      # #dc2626
    "red_pale":  (254, 226, 226),    # #fee2e2
    "green":     (5, 150, 105),      # #059669
    "green_pale":(209, 250, 229),    # #d1fae5
    "gray":      (107, 114, 128),    # #6b7280
    "gray_dark": (55, 65, 81),       # #374151
    "gray_line": (229, 231, 235),    # #e5e7eb
    "text":      (26, 32, 44),       # #1a202c
    "white":     (255, 255, 255),
    "bg":        (245, 247, 251),    # #f5f7fb
}

MARGIN = 60
CONTENT_W = W - MARGIN * 2          # 960

# ================= 通用绘制工具 =================

def new_canvas():
    """竖版渐变背景画布（浅蓝白）"""
    img = Image.new("RGBA", (W, H), C["bg"])
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        r = int(C["bg"][0] + (C["white"][0] - C["bg"][0]) * t)
        g = int(C["bg"][1] + (C["white"][1] - C["bg"][1]) * t)
        b = int(C["bg"][2] + (C["white"][2] - C["bg"][2]) * t)
        d.line([(0, y), (W, y)], fill=(r, g, b, 255))
    return img


def hgradient(w, h, c1, c2):
    """水平渐变图"""
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for x in range(w):
        t = x / (w - 1)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        d.line([(x, 0), (x, h)], fill=(r, g, b, 255))
    return img


def wrap(text, fnt, max_w, d):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if d.textlength(cur + ch, font=fnt) <= max_w:
            cur += ch
        else:
            if cur: lines.append(cur)
            cur = ch
    if cur: lines.append(cur)
    return lines


def card_shadow(base, box, radius, alpha=38, blur=14):
    """柔和阴影"""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(layer)
    sd.rounded_rectangle([box[0] + 6, box[1] + 10, box[2] + 6, box[3] + 10],
                         radius=radius, fill=(30, 58, 138, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def dot_pattern(img, x0, y0, x1, y1, color=(255, 255, 255), alpha=16, spacing=18, r=2):
    """半调网点纹理（漫画印刷感），叠加在指定矩形区域"""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for yy in range(y0, y1, spacing):
        off = (yy // spacing % 2) * (spacing // 2)
        for xx in range(x0 + off, x1, spacing):
            d.ellipse([xx - r, yy - r, xx + r, yy + r],
                      fill=(color[0], color[1], color[2], alpha))
    img.alpha_composite(layer)


def capsule(d, cx, cy, text, fnt, fg, bg, pad_x=28, pad_y=14):
    w = d.textlength(text, font=fnt) + pad_x * 2
    h = fnt.size + pad_y * 2
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                        radius=h // 2, fill=bg)
    d.text((cx - w / 2 + pad_x, cy - h / 2 + pad_y), text, font=fnt, fill=fg)
    return h


def paste_circle(base, path, cx, cy, r, ring=None):
    av = Image.open(path).convert("RGBA").resize((r * 2, r * 2), Image.LANCZOS)
    mask = Image.new("L", (r * 2, r * 2), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, r * 2, r * 2), fill=255)
    if ring:
        ring_img = Image.new("RGBA", (r * 2 + 8, r * 2 + 8), (0, 0, 0, 0))
        ImageDraw.Draw(ring_img).ellipse((0, 0, r * 2 + 8, r * 2 + 8), outline=ring, width=6)
        base.alpha_composite(ring_img, (cx - r - 4, cy - r - 4))
    base.paste(av, (cx - r, cy - r), mask)


# ================= Header / Footer =================

def draw_header(img, title_lines, subtitle, page, total):
    d = ImageDraw.Draw(img)
    hh = 360
    hd = hgradient(W, hh, C["blue_deep"], C["blue_light"]).convert("RGBA")
    img.alpha_composite(hd, (0, 0))
    d = ImageDraw.Draw(img)
    for (cx, cy, r, a) in [(1100, 60, 110, 22), (-20, 28, 90, 18), (1100, 270, 120, 18)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, a))
    dot_pattern(img, 0, 0, W, hh, alpha=14, spacing=18, r=2)
    capsule(d, W // 2, 66, "小白学财经 · 财经科普", font(F_BOLD, 26),
            (255, 255, 255, 255), (30, 58, 138, 180))
    f_title = font(F_BOLD, 58)
    y = 140
    for ln in title_lines:
        w = d.textlength(ln, font=f_title)
        d.text(((W - w) / 2, y), ln, font=f_title, fill=(255, 255, 255, 255))
        y += 76
    f_sub = font(F_LIGHT, 28)
    sw = d.textlength(subtitle, font=f_sub)
    d.text(((W - sw) / 2, y + 12), subtitle, font=f_sub, fill=(219, 234, 254, 235))
    f_pg = font(F_LIGHT, 26)
    d.text((W - 60, hh + 18), f"{page} / {total}", font=f_pg,
           fill=C["gray"], anchor="rs")


def draw_footer(img, page, total):
    d = ImageDraw.Draw(img)
    fy = H - 96
    d.line([(60, fy - 26), (W - 60, fy - 26)], fill=C["gray_line"], width=2)
    f = font(F_BOLD, 28)
    d.text((60, fy), f"小白学财经 · {CONCEPT}篇", font=f, fill=C["blue_deep"])
    f_pg = font(F_BOLD, 40)
    d.text((W - 60, fy + 2), f"{page}/{total}", font=f_pg,
           fill=C["blue"], anchor="rs")
    f_d = font(F_LIGHT, 22)
    d.text((60, fy + 44), "仅供学习交流，不构成投资建议", font=f_d, fill=C["gray"])


# ================= 对话气泡 =================

AV_R = 50              # 头像半径
GAP = 20               # 头像与气泡间距
BUB_PAD_X = 30         # 气泡内左右边距
BUB_PAD_Y = 18         # 气泡内上下边距
LINE_H = 42            # 气泡文字行高
NAME_H = 26            # 名字区高度
BUB_FONT = 30          # 气泡字号
BUB_MAX_W = W - 60 - (AV_R * 2 + GAP) - 60 - BUB_PAD_X * 2   # 气泡文字最大宽度


def draw_sfx(img, cx, cy, text, color, size=44, angle=-8):
    """漫画拟声词效果字：彩色大字 + 白描边 + 斜置（破框感）"""
    f = font(F_BOLD, size)
    tw = int(f.getlength(text))
    pad = 30
    tmp = Image.new("RGBA", (tw + pad * 2, size + 64), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((pad, 24), text, font=f, fill=color,
            stroke_width=6, stroke_fill=(255, 255, 255, 255))
    if angle:
        tmp = tmp.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


def draw_dialogue(img, who, y, text, sfx=None):
    """画一轮漫画对话气泡（粗描边 + 尖尾巴），返回占用高度"""
    d = ImageDraw.Draw(img)
    fnt = font(F_BODY, BUB_FONT)

    if who == "left":
        avatar = AVATAR_ZB
        name = "小白"
        ring = C["orange"]
        name_color = C["orange"]
        ax = 60 + AV_R
        bx = 60 + AV_R * 2 + GAP
        bx2 = W - 60
        bub_bg = C["white"]
        bub_fg = C["text"]
        border = (31, 41, 55, 255)          # 黑描边（漫画线稿感）
        tail = "left"
    else:
        avatar = AVATAR_TS
        name = "师傅"
        ring = C["blue"]
        name_color = C["blue_deep"]
        ax = W - 60 - AV_R
        bx = 60
        bx2 = W - 60 - AV_R * 2 - GAP
        bub_bg = C["blue_paler"]            # 淡蓝底（漫画浅底深字）
        bub_fg = C["text"]
        border = C["blue"] + (255,)         # 亮蓝描边
        tail = "right"

    lines = wrap(text, fnt, BUB_MAX_W, d)
    text_h = LINE_H * len(lines)
    bubble_h = text_h + BUB_PAD_Y * 2
    avatar_block_h = AV_R * 2 + NAME_H
    block_h = max(avatar_block_h, bubble_h)

    bubble_top = y + (block_h - bubble_h) / 2
    bubble_cy = bubble_top + bubble_h / 2

    card_shadow(img, [bx, bubble_top, bx2, bubble_top + bubble_h], 20, alpha=22, blur=10)
    d.rounded_rectangle([bx, bubble_top, bx2, bubble_top + bubble_h],
                        radius=22, fill=bub_bg, outline=border, width=4)
    ty = bubble_cy
    if tail == "left":
        d.polygon([(bx, ty - 16), (bx, ty + 16), (bx - 18, ty)], fill=bub_bg)
        d.line([(bx, ty - 16), (bx - 18, ty)], fill=border, width=4)
        d.line([(bx - 18, ty), (bx, ty + 16)], fill=border, width=4)
    else:
        d.polygon([(bx2, ty - 16), (bx2, ty + 16), (bx2 + 18, ty)], fill=bub_bg)
        d.line([(bx2, ty - 16), (bx2 + 18, ty)], fill=border, width=4)
        d.line([(bx2 + 18, ty), (bx2, ty + 16)], fill=border, width=4)

    ty2 = bubble_top + BUB_PAD_Y
    for ln in lines:
        d.text((bx + BUB_PAD_X, ty2), ln, font=fnt, fill=bub_fg)
        ty2 += LINE_H

    cy = y + AV_R
    paste_circle(img, avatar, ax, cy, AV_R, ring=ring)
    f_name = font(F_BOLD, 24)
    d.text((ax, y + AV_R * 2 + 10), name, font=f_name, fill=name_color, anchor="ma")

    if sfx:
        s_text, s_color = sfx
        draw_sfx(img, (bx + bx2) / 2, bubble_top, s_text, s_color)

    return block_h + 18


# ================= 图表块 =================

def draw_definition_card(img, y, title, text, accent=None):
    """定义卡：白底圆角 + 左侧色条 + 标题 + 正文"""
    accent = accent or C["blue"]
    d = ImageDraw.Draw(img)
    pad = 30
    tf = font(F_BOLD, 38)
    bf = font(F_BODY, 30)
    body_max = CONTENT_W - pad * 2 - 40
    body_lines = wrap(text, bf, body_max, d)
    body_h = 42 * len(body_lines)
    card_h = pad * 2 + 46 + 14 + body_h
    box = [MARGIN, y, W - MARGIN, y + card_h]
    card_shadow(img, box, 20)
    d.rounded_rectangle(box, radius=20, fill=C["white"])
    d.rounded_rectangle([MARGIN + 18, y + 18, MARGIN + 28, y + card_h - 18],
                        radius=5, fill=accent)
    tx = MARGIN + 48
    d.text((tx, y + pad), title, font=tf, fill=accent)
    ty = y + pad + 46 + 14
    for ln in body_lines:
        d.text((tx, ty), ln, font=bf, fill=C["gray_dark"])
        ty += 42
    return card_h + 20


def draw_hero_card(img, y, title, sub):
    """第 6 张顶部的核心一句话大卡（深蓝渐变白字）"""
    d = ImageDraw.Draw(img)
    pad = 28
    tf = font(F_BOLD, 42)
    sf = font(F_LIGHT, 26)
    card_h = pad * 2 + 50 + 10 + 34
    grad = hgradient(CONTENT_W, card_h, C["blue_deep"], C["blue_light"]).convert("RGBA")
    img.alpha_composite(grad, (MARGIN, y))
    d = ImageDraw.Draw(img)
    tw = d.textlength(title, font=tf)
    d.text(((W - tw) / 2, y + pad), title, font=tf, fill=C["white"])
    sw = d.textlength(sub, font=sf)
    d.text(((W - sw) / 2, y + pad + 50 + 10), sub, font=sf, fill=(219, 234, 254, 240))
    return card_h + 18


def draw_tag_cards(img, y, items):
    """三列特性卡：items = [(标题, 说明, 颜色)]"""
    d = ImageDraw.Draw(img)
    gap = 18
    card_w = (CONTENT_W - gap * 2) / 3
    card_h = 150
    for i, (title, desc, color) in enumerate(items):
        x = MARGIN + i * (card_w + gap)
        d.rounded_rectangle([x, y, x + card_w, y + card_h], radius=18,
                            fill=C["white"], outline=(color[0], color[1], color[2], 70), width=2)
        d.rounded_rectangle([x + 22, y + 22, x + card_w - 22, y + 30], radius=4, fill=color)
        d.text((x + card_w / 2, y + 56), title, font=font(F_BOLD, 34), fill=color, anchor="ma")
        d.text((x + card_w / 2, y + 104), desc, font=font(F_LIGHT, 24), fill=C["gray"], anchor="ma")
    return card_h + 20


def draw_formula_card(img, y, lines):
    """公式卡：深蓝渐变 + 居中白字"""
    d = ImageDraw.Draw(img)
    pad = 34
    line_h = 58
    f = font(F_BOLD, 44)
    card_h = pad * 2 + line_h * len(lines)
    grad = hgradient(CONTENT_W, card_h, C["blue_deep"], C["blue"]).convert("RGBA")
    img.alpha_composite(grad, (MARGIN, y))
    d = ImageDraw.Draw(img)
    ty = y + pad
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, ty), ln, font=f, fill=C["white"])
        ty += line_h
    return card_h + 20


def draw_two_col_cards(img, y, left, right):
    """两列对比卡 + 中间 VS 圆徽。left/right = (标题, 说明, 类比小字)"""
    d = ImageDraw.Draw(img)
    card_w = (CONTENT_W - 130) / 2
    card_h = 190
    # 左卡
    lx = MARGIN
    card_shadow(img, [lx, y, lx + card_w, y + card_h], 20)
    d.rounded_rectangle([lx, y, lx + card_w, y + card_h], radius=20, fill=C["white"])
    d.text((lx + card_w / 2, y + 38), left[0], font=font(F_BOLD, 38),
           fill=C["blue_deep"], anchor="ma")
    d.text((lx + card_w / 2, y + 92), left[1], font=font(F_LIGHT, 28),
           fill=C["gray_dark"], anchor="ma")
    d.text((lx + card_w / 2, y + 140), left[2], font=font(F_BOLD, 24),
           fill=C["blue"], anchor="ma")
    # 右卡
    rx = W - MARGIN - card_w
    card_shadow(img, [rx, y, rx + card_w, y + card_h], 20)
    d.rounded_rectangle([rx, y, rx + card_w, y + card_h], radius=20, fill=C["white"])
    d.text((rx + card_w / 2, y + 38), right[0], font=font(F_BOLD, 38),
           fill=C["orange"], anchor="ma")
    d.text((rx + card_w / 2, y + 92), right[1], font=font(F_LIGHT, 28),
           fill=C["gray_dark"], anchor="ma")
    d.text((rx + card_w / 2, y + 140), right[2], font=font(F_BOLD, 24),
           fill=C["orange"], anchor="ma")
    # VS 圆徽
    ccx, ccy = W // 2, y + card_h // 2
    r = 46
    d.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], fill=C["blue"])
    d.ellipse([ccx - r + 4, ccy - r + 4, ccx + r - 4, ccy + r - 4], outline=C["white"], width=3)
    d.text((ccx, ccy), "VS", font=font(F_BOLD, 30), fill=C["white"], anchor="mm")
    return card_h + 20


def draw_table(img, y, headers, rows, col_w, hi_col=2):
    """对比表格。headers/rows 均为字符串列表，hi_col 高亮列（浅蓝底）"""
    d = ImageDraw.Draw(img)
    head_h = 58
    row_h = 64
    total_w = sum(col_w)
    x0 = (W - total_w) / 2
    # 表头
    d.rounded_rectangle([x0, y, x0 + total_w, y + head_h], radius=14, fill=C["blue_deep"])
    cx = x0
    for j, htxt in enumerate(headers):
        d.text((cx + col_w[j] / 2, y + head_h / 2), htxt,
               font=font(F_BOLD, 32), fill=C["white"], anchor="mm")
        cx += col_w[j]
    # 数据行
    cy = y + head_h
    for i, row in enumerate(rows):
        if i % 2 == 0:
            d.rounded_rectangle([x0, cy, x0 + total_w, cy + row_h],
                                radius=10, fill=C["white"])
        else:
            d.rounded_rectangle([x0, cy, x0 + total_w, cy + row_h],
                                radius=10, fill=C["blue_paler"])
        cx = x0
        for j, cell in enumerate(row):
            if j == hi_col:
                d.rounded_rectangle([cx, cy, cx + col_w[j], cy + row_h],
                                    radius=10, fill=(219, 234, 254, 255))
            fill = C["gray_dark"] if j == 0 else C["text"]
            if j == hi_col:
                fill = C["blue_deep"]
            d.text((cx + col_w[j] / 2, cy + row_h / 2), cell,
                   font=font(F_BOLD if j > 0 else F_LIGHT, 30 if j > 0 else 28),
                   fill=fill, anchor="mm")
            cx += col_w[j]
        cy += row_h
    return (head_h + len(rows) * row_h) + 20


def draw_strategy_cards(img, y, items):
    """策略卡列表：items = [(名称, 说明, 颜色)]"""
    d = ImageDraw.Draw(img)
    h = 82
    gap = 14
    for i, (name, desc, color) in enumerate(items):
        yy = y + i * (h + gap)
        d.rounded_rectangle([MARGIN, yy, W - MARGIN, yy + h], radius=16, fill=C["white"])
        d.rounded_rectangle([MARGIN + 16, yy + 14, MARGIN + 24, yy + h - 14],
                            radius=4, fill=color)
        d.text((MARGIN + 46, yy + h / 2 - 12), name, font=font(F_BOLD, 32), fill=color)
        d.text((MARGIN + 46, yy + h / 2 + 18), desc, font=font(F_LIGHT, 24), fill=C["gray"])
    return (h * len(items) + gap * (len(items) - 1)) + 20


def draw_risk_items(img, y, items):
    """风险清单：items = [(标题, 说明)]，红色系"""
    d = ImageDraw.Draw(img)
    h = 104   # 每项卡高（原 74 太挤，重叠）；padding 22+标题 32+间距 8+描述 25+padding 17 ≈ 104
    gap = 14  # 项与项间距
    for i, (title, desc) in enumerate(items):
        yy = y + i * (h + gap)
        d.rounded_rectangle([MARGIN, yy, W - MARGIN, yy + h], radius=16, fill=C["red_pale"])
        # 红色感叹号圆形：垂直居中于卡（cy = yy + h/2）
        cy = yy + h / 2
        d.ellipse([MARGIN + 20, cy - 18, MARGIN + 56, cy + 18], fill=C["red"])
        d.text((MARGIN + 38, cy), "!", font=font(F_BOLD, 28), fill=C["white"], anchor="mm")
        # 标题 baseline 在 yy+50（字形 y+18~+50）
        d.text((MARGIN + 76, yy + 50), title, font=font(F_BOLD, 30), fill=C["red"])
        # 描述 baseline 在 yy+84（字形 y+60~+84），与标题间距 34
        d.text((MARGIN + 76, yy + 84), desc, font=font(F_LIGHT, 24), fill=C["gray_dark"])
    return (h * len(items) + gap * (len(items) - 1)) + 20


def draw_mnemonic_card(img, y, lines, title="速记口诀"):
    """口诀卡：蓝紫渐变 + 白字，顶部小标题"""
    d = ImageDraw.Draw(img)
    pad = 32
    line_h = 48
    tf = font(F_BOLD, 32)
    bf = font(F_BODY, 30)
    card_h = pad * 2 + 34 + 8 + line_h * len(lines)
    grad = hgradient(CONTENT_W, card_h, C["blue_deep"], C["blue"]).convert("RGBA")
    img.alpha_composite(grad, (MARGIN, y))
    d = ImageDraw.Draw(img)
    d.text((MARGIN + 34, y + pad), title, font=tf, fill=C["orange"])
    ty = y + pad + 34 + 8
    for ln in lines:
        w = d.textlength(ln, font=bf)
        d.text(((W - w) / 2, ty), ln, font=bf, fill=C["white"])
        ty += line_h
    return card_h + 18


def draw_timeline(img, y, items):
    """要点时间线：items = [(序号, 标题, 说明)]"""
    d = ImageDraw.Draw(img)
    h = 74    # 每项卡高（原 60 太挤，88 太占空间）—顶pad 12 + 标题 24pt + 间距 6 + 描述 20pt + 底pad 12 ≈ 74
    gap = 8
    for i, (num, title, desc) in enumerate(items):
        yy = y + i * (h + gap)
        d.rounded_rectangle([MARGIN, yy, W - MARGIN, yy + h], radius=14, fill=C["white"])
        # 编号圆：左侧垂直居中
        cx = MARGIN + 32
        cy = yy + h / 2
        r = 18
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C["blue"])
        d.text((cx, cy), str(num), font=font(F_BOLD, 24), fill=C["white"], anchor="mm")
        # 标题 baseline 在 yy+34（24pt 字形 yy+10~+34）
        d.text((MARGIN + 68, yy + 34), title, font=font(F_BOLD, 24), fill=C["blue_deep"])
        # 描述 baseline 在 yy+62（20pt 字形 yy+44~+62），与标题间距 28
        d.text((MARGIN + 68, yy + 62), desc, font=font(F_LIGHT, 20), fill=C["gray_dark"])
    return (h * len(items) + gap * (len(items) - 1)) + 16


def draw_keywords(img, y, words):
    """关键词标签云（流式换排文字）
    注意：PIL 12 + RGBA 画布上，rounded_rectangle 后立刻 d.text 会出现文字被擦掉的怪异 bug。
    解决：先在临时图层画 box，再在另一临时图层画 text，最后 alpha_composite 到主图。
    """
    fnt = font(F_BOLD, 24)
    pad_x, pad_y = 18, 8
    gap_x, gap_y = 12, 12
    cx, cy = MARGIN, y
    max_x = W - MARGIN
    line_h = fnt.size + pad_y * 2
    text_height = 24
    # 一次性算好所有 box 位置 + 占用的总高
    positions = []
    for w_ in words:
        wd = d_textlength(fnt, w_) + pad_x * 2
        if cx + wd > max_x:
            cx = MARGIN
            cy += line_h + gap_y
        positions.append((cx, cy, wd, w_))
        cx += wd + gap_x
    total_h = (cy - y) + line_h + 16
    # 临时图层：画所有 box
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    colors = [C["blue"], C["orange"], C["red"], C["green"]]
    for i, (bx, by, bwd, w_) in enumerate(positions):
        color = colors[i % 4]
        d.rounded_rectangle([bx, by, bx + bwd, by + line_h],
                            radius=line_h // 2,
                            fill=(color[0], color[1], color[2], 30),
                            outline=(color[0], color[1], color[2], 130), width=2)
    img.alpha_composite(layer)
    # 临时图层：画所有文字（在 box 之上）
    layer2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer2)
    for i, (bx, by, bwd, w_) in enumerate(positions):
        color = colors[i % 4]
        text_y = by + (line_h - text_height) / 2
        d.text((bx + pad_x, text_y), w_, font=fnt,
               fill=(color[0], color[1], color[2], 255))
    img.alpha_composite(layer2)
    return total_h


def d_textlength(fnt, text):
    """小工具：在主图坐标环境内也能算 textlength"""
    from PIL import ImageDraw
    tmp = Image.new("RGB", (10, 10))
    return ImageDraw.Draw(tmp).textlength(text, font=fnt)


# ================= 块分发 =================

def draw_block(img, y, block):
    """根据 block 类型渲染，返回占用高度"""
    kind = block[0]
    if kind == "dia":
        return draw_dialogue(img, block[1], y, block[2], block[3] if len(block) > 3 else None)
    if kind == "def":
        return draw_definition_card(img, y, block[1], block[2], block[3] if len(block) > 3 else None)
    if kind == "hero":
        return draw_hero_card(img, y, block[1], block[2])
    if kind == "tags":
        return draw_tag_cards(img, y, block[1])
    if kind == "formula":
        return draw_formula_card(img, y, block[1])
    if kind == "two_col":
        return draw_two_col_cards(img, y, block[1], block[2])
    if kind == "table":
        return draw_table(img, y, block[1], block[2], block[3], block[4])
    if kind == "strategy":
        return draw_strategy_cards(img, y, block[1])
    if kind == "risk":
        return draw_risk_items(img, y, block[1])
    if kind == "mnemonic":
        return draw_mnemonic_card(img, y, block[1], block[2] if len(block) > 2 else "速记口诀")
    if kind == "timeline":
        return draw_timeline(img, y, block[1])
    if kind == "keywords":
        return draw_keywords(img, y, block[1])
    if kind == "gap":
        return block[1]
    raise ValueError(f"未知 block 类型: {kind}")


def make_card(page, total, title_lines, subtitle, blocks):
    img = new_canvas()
    draw_header(img, title_lines, subtitle, page, total)
    y = 384
    for b in blocks:
        y += draw_block(img, y, b)
        if y > 1300:
            print(f"  ⚠️ 卡片{page} 内容溢出：y={y} > 1300")
    draw_footer(img, page, total)
    return img.convert("RGB")


# ================= 六张卡片内容 =================

CARDS = [
    # 卡1：是什么
    (
        ["对冲基金", "是什么？"],
        "一张图看懂神秘的「私募大佬」",
        [
            ("dia", "left", "师傅，「对冲基金」到底是啥呀？", ("啥？！", C["orange"])),
            ("dia", "right", "一群投资高手管的「私募基金」，不公开卖、门槛超高。"),
            ("def", "核心一句话", "涨跌通吃 · 能做空 · 能加杠杆的「私募大佬」", C["blue"]),
            ("tags", [("涨跌通吃", "牛熊都想赚", C["red"]),
                      ("能做空", "下跌也赚钱", C["blue"]),
                      ("能加杠杆", "小钱撬大钱", C["orange"])]),
            ("dia", "right", "不过高收益背后是高风险，后面慢慢讲。"),
        ],
    ),
    # 卡2：对冲含义
    (
        ["名字里的「对冲」", "是啥意思？"],
        "做多 + 做空，锁住方向风险",
        [
            ("dia", "left", "师傅，「对冲」两个字是啥意思呀？", ("啥？！", C["orange"])),
            ("formula", ["做多  +  做空", "=  锁住方向风险"]),
            ("two_col", ("囤棉鞋", "怕冬天冷", "= 做多防跌"),
                        ("囤凉鞋", "怕冬天不冷", "= 做空防涨")),
            ("dia", "right", "股市版：做多好股 + 做空差股，赚的是「相对强弱」。"),
            ("dia", "left", "哦！不管牛熊，赚确定性的钱！", ("原来如此！", C["red"])),
        ],
    ),
    # 卡3：VS 公募
    (
        ["对冲基金", "VS 公募基金"],
        "一张表看懂差别",
        [
            ("dia", "left", "师傅，对冲基金和公募基金差在哪呀？", ("嗯？", C["orange"])),
            ("table",
             ["对比维度", "公募基金", "对冲基金"],
             [
                 ["购买门槛", "10 元就能买", "100 万起步"],
                 ["能否做空", "基本不能", "能做空"],
                 ["能否加杠杆", "受严格限制", "可加杠杆"],
                 ["收费", "管理费为主", "2% + 20% 提成"],
                 ["监管披露", "透明、严格", "宽松、不透明"],
             ],
             [220, 370, 370], 2),
            ("dia", "right", "记住：门槛 100 万、能做空加杠杆、收费 2%+20%。"),
        ],
    ),
    # 卡4：常见策略
    (
        ["对冲基金", "都玩啥策略？"],
        "四大主流打法，逐个拆解",
        [
            ("dia", "left", "师傅，这些基金平时都玩啥策略呀？", ("好奇！", C["orange"])),
            ("strategy", [
                ("股票多空", "做多好股 + 做空差股，赚相对强弱", C["blue"]),
                ("全球宏观", "押注汇率、利率等宏观变量", C["orange"]),
                ("事件驱动", "赌并购、重组等事件套利", C["red"]),
                ("量化套利", "机器高频交易，赚微小价差", C["green"]),
            ]),
            ("dia", "right", "索罗斯 1992 年做空英镑，一战赚了 10 亿美元！", ("厉害！", C["red"])),
        ],
    ),
    # 卡5：风险口诀
    (
        ["高收益背后", "的风险"],
        "这些坑，一定要躲开",
        [
            ("dia", "left", "师傅，收益这么猛，风险大不大？", ("怕怕", C["red"])),
            ("risk", [
                ("高杠杆易爆仓", "1998 年 LTCM 差点拖垮全球金融"),
                ("流动性差", "钱投进去常要锁好几年"),
                ("持仓不透明", "看不清它到底在赌什么"),
            ]),
            ("mnemonic", ["私募门槛高，策略十八般", "做空加杠杆，牛熊都想赚", "收益越诱人，风险越难缠"]),
            ("dia", "right", "记住：收益越诱人，风险越难缠！"),
        ],
    ),
    # 卡6：整体总结（纯图表，无对话）
    (
        ["一张图", "整体总结"],
        "五章知识点 · 一次全记住",
        [
            ("hero", "涨跌通吃 · 能做空 · 能加杠杆", "「对冲基金」一张图记全"),
            ("timeline", [
                (1, "是什么", "涨跌通吃 · 能做空 · 能加杠杆的私募大佬"),
                (2, "对冲含义", "做多+做空，锁方向风险，赚相对强弱"),
                (3, "VS 公募", "门槛 100 万、能做空加杠杆、收费 2%+20%"),
                (4, "常见策略", "股票多空 / 全球宏观 / 事件驱动 / 量化"),
                (5, "风险口诀", "高杠杆爆仓 · 流动性差 · 持仓不透明"),
            ]),
            ("keywords", ["对冲", "做空", "杠杆", "私募", "100万门槛", "相对强弱", "索罗斯", "LTCM"]),
            ("mnemonic", ["私募门槛高，策略十八般", "做空加杠杆，牛熊都想赚", "收益越诱人，风险越难缠"]),
        ],
    ),
]

NAMES = ["1-是什么", "2-对冲含义", "3-VS公募", "4-常见策略", "5-风险口诀", "6-总结"]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    total = len(CARDS)
    for i, (title_lines, sub_title, blocks) in enumerate(CARDS, start=1):
        img = make_card(i, total, title_lines, sub_title, blocks)
        name = f"{CONCEPT}卡片{NAMES[i-1]}.png"
        path = os.path.join(OUT_DIR, name)
        img.save(path, "PNG")
        print(f"[{i}/{total}] {name}  ({img.size[0]}×{img.size[1]})")
    print("完成 →", OUT_DIR)


if __name__ == "__main__":
    main()
