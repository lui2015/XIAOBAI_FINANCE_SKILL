#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xiaobai_finance_skill · 抖音/平台科普卡片生成器（对话漫画版）
基于漫画内容，输出 6 张竖版精美卡片图（1080×1440，3:4），
采用师徒对话气泡形式（小白提问 / 师傅解答），生动有趣，
适用于抖音图文、小红书、视频号等平台发布。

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
    """水平渐变图（用于 header）"""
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


# ================= 通用 Header / Footer =================

def draw_header(img, title_lines, subtitle, page, total):
    d = ImageDraw.Draw(img)
    hh = 360
    hd = hgradient(W, hh, C["blue_deep"], C["blue_light"]).convert("RGBA")
    img.alpha_composite(hd, (0, 0))
    d = ImageDraw.Draw(img)
    # 装饰圆（全部放在 hh=360 内，避免侵入内容卡片）
    for (cx, cy, r, a) in [
        (1100, 60, 110, 22),   # 右上
        (-20, 28, 90, 18),     # 左上
        (1100, 270, 120, 18),  # 右下
    ]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, a))
    # 顶部标签（深海蓝底白字，对比清晰）
    capsule(d, W // 2, 66, "小白学财经 · 财经科普", font(F_BOLD, 26),
            (255, 255, 255, 255), (30, 58, 138, 180))
    # 大标题（居中）
    f_title = font(F_BOLD, 58)
    y = 140
    for ln in title_lines:
        w = d.textlength(ln, font=f_title)
        d.text(((W - w) / 2, y), ln, font=f_title, fill=(255, 255, 255, 255))
        y += 76
    # 副标题
    f_sub = font(F_LIGHT, 28)
    sw = d.textlength(subtitle, font=f_sub)
    d.text(((W - sw) / 2, y + 12), subtitle, font=f_sub, fill=(219, 234, 254, 235))
    # 页码（header 右下小字）
    f_pg = font(F_LIGHT, 26)
    d.text((W - 60, hh + 18), f"{page} / {total}", font=f_pg,
           fill=C["gray"], anchor="rs")


def draw_footer(img, page, total):
    d = ImageDraw.Draw(img)
    fy = H - 96
    d.line([(60, fy - 26), (W - 60, fy - 26)], fill=C["gray_line"], width=2)
    f = font(F_BOLD, 28)
    d.text((60, fy), "小白学财经 · 对冲基金篇", font=f, fill=C["blue_deep"])
    f_pg = font(F_BOLD, 40)
    d.text((W - 60, fy + 2), f"{page}/{total}", font=f_pg,
           fill=C["blue"], anchor="rs")
    f_d = font(F_LIGHT, 22)
    d.text((60, fy + 44), "仅供学习交流，不构成投资建议", font=f_d, fill=C["gray"])


# ================= 对话气泡渲染 =================

AV_R = 50              # 头像半径
GAP = 20               # 头像与气泡间距
BUB_PAD_X = 30         # 气泡内左右边距
BUB_PAD_Y = 18         # 气泡内上下边距
LINE_H = 42            # 气泡文字行高
NAME_H = 26            # 名字区高度
BUB_FONT = 30          # 气泡字号
BUB_MAX_W = W - 60 - (AV_R * 2 + GAP) - 60 - BUB_PAD_X * 2   # 气泡文字最大宽度


def draw_dialogue(img, who, y, text):
    """画一轮对话气泡，who: 'left'=小白 | 'right'=师傅，返回该轮占用高度"""
    d = ImageDraw.Draw(img)
    fnt = font(F_BODY, BUB_FONT)

    if who == "left":      # 小白在左
        avatar = AVATAR_ZB
        name = "小白"
        ring = C["orange"]
        name_color = C["orange"]
        ax = 60 + AV_R
        bx = 60 + AV_R * 2 + GAP
        bx2 = W - 60
        bub_bg = C["white"]
        bub_fg = C["text"]
        border = (219, 234, 254, 255)
        tail = "left"
    else:                  # 师傅在右
        avatar = AVATAR_TS
        name = "师傅"
        ring = C["blue"]
        name_color = C["blue_deep"]
        ax = W - 60 - AV_R
        bx = 60
        bx2 = W - 60 - AV_R * 2 - GAP
        bub_bg = C["blue"]
        bub_fg = C["white"]
        border = None
        tail = "right"

    # 文字换行
    lines = wrap(text, fnt, BUB_MAX_W, d)
    text_h = LINE_H * len(lines)
    bubble_h = text_h + BUB_PAD_Y * 2

    # 该轮总高度 = 头像区高度（含名字）与气泡高度的较大者 + 名字区
    avatar_block_h = AV_R * 2 + NAME_H
    block_h = max(avatar_block_h, bubble_h)

    # 气泡垂直居中于头像
    bubble_top = y + (block_h - bubble_h) / 2
    bubble_cy = bubble_top + bubble_h / 2

    # 阴影 + 气泡
    card_shadow(img, [bx, bubble_top, bx2, bubble_top + bubble_h], 22, alpha=30, blur=12)
    d.rounded_rectangle([bx, bubble_top, bx2, bubble_top + bubble_h],
                        radius=22, fill=bub_bg, outline=border, width=3)
    # 尾巴
    ty = bubble_cy
    if tail == "left":
        d.polygon([(bx, ty - 14), (bx, ty + 14), (bx - 14, ty)], fill=bub_bg)
        if border:
            d.line([(bx, ty - 14), (bx - 14, ty)], fill=border, width=3)
            d.line([(bx - 14, ty), (bx, ty + 14)], fill=border, width=3)
    else:
        d.polygon([(bx2, ty - 14), (bx2, ty + 14), (bx2 + 14, ty)], fill=bub_bg)

    # 气泡文字
    ty2 = bubble_top + BUB_PAD_Y
    for ln in lines:
        d.text((bx + BUB_PAD_X, ty2), ln, font=fnt, fill=bub_fg)
        ty2 += LINE_H

    # 头像（圆心在 y + AV_R）
    cy = y + AV_R
    paste_circle(img, avatar, ax, cy, AV_R, ring=ring)

    # 名字
    f_name = font(F_BOLD, 24)
    d.text((ax, y + AV_R * 2 + 10), name, font=f_name, fill=name_color, anchor="ma")

    return block_h + 18   # 每轮之间留 18px 间距


def make_card(page, total, title_lines, subtitle, dialogues):
    img = new_canvas()
    draw_header(img, title_lines, subtitle, page, total)
    y = 384
    for who, text in dialogues:
        y += draw_dialogue(img, who, y, text)
    draw_footer(img, page, total)
    return img.convert("RGB")


# ================= 六张卡片对话内容 =================

CARDS = [
    (
        ["对冲基金", "是什么？"],
        "一张图看懂神秘的「私募大佬」",
        [
            ("left",  "师傅，最近总听人说「对冲基金」，这到底是啥呀？"),
            ("right", "简单说，就是一群投资高手管的「私募基金」，不公开卖、门槛还超高。"),
            ("left",  "那它跟普通基金有啥不一样呀？"),
            ("right", "普通基金基本只能「做多」，靠上涨吃饭；对冲基金能做空、还能加杠杆，牛熊都想赚。"),
            ("left",  "哦！那不就是「涨跌通吃」呗？"),
            ("right", "对！一句话记住：涨跌通吃、能做空、能加杠杆的私募大佬。"),
        ],
    ),
    (
        ["名字里的「对冲」", "是啥意思？"],
        "做多 + 做空，锁住方向风险",
        [
            ("left",  "师傅，那「对冲」这两个字，到底是啥意思呀？"),
            ("right", "举个栗子：你怕冬天冷，就囤棉鞋；又怕冬天不冷，就囤凉鞋。"),
            ("left",  "那不管天气咋变，总有一边好卖？"),
            ("right", "聪明！这就是「对冲」——一边做多，一边做空，锁住方向风险。"),
            ("left",  "落到股市里，具体咋玩呀？"),
            ("right", "做多一只好股票，同时做空一只差股票，不管牛熊，赚的是「相对强弱」。"),
        ],
    ),
    (
        ["对冲基金", "VS 公募基金"],
        "一张表看懂差别",
        [
            ("left",  "师傅，对冲基金和普通公募基金，到底差在哪呀？"),
            ("right", "差得可多了，最直观的是门槛：公募 10 块钱就能买，对冲基金要 100 万起步！"),
            ("left",  "100 万？这也太高了吧！"),
            ("right", "还不止：公募基本不能做空，对冲基金能做空、能加杠杆。"),
            ("left",  "收费也一样吗？"),
            ("right", "不一样。对冲基金要「2% 管理费 + 20% 收益提成」，赚得多抽得多。"),
        ],
    ),
    (
        ["对冲基金", "都玩啥策略？"],
        "四大主流打法，逐个拆解",
        [
            ("left",  "师傅，那这些基金平时都玩啥策略呀？"),
            ("right", "四大打法：股票多空、全球宏观、事件驱动、量化套利。"),
            ("left",  "听起来好高级，能挨个讲讲吗？"),
            ("right", "股票多空=做多好股做空差股；全球宏观=押汇率利率；事件驱动=赌并购重组；量化=机器高频交易。"),
            ("left",  "有没有啥厉害的大佬呀？"),
            ("right", "索罗斯 1992 年做空英镑，一战就赚了 10 亿美元！"),
        ],
    ),
    (
        ["高收益背后", "的风险"],
        "这些坑，一定要躲开",
        [
            ("left",  "师傅，收益这么猛，是不是稳赚不赔呀？"),
            ("right", "恰恰相反，风险大得很！高杠杆会爆仓，1998 年 LTCM 差点拖垮全球金融。"),
            ("left",  "还有别的坑吗？"),
            ("right", "流动性差——钱投进去常要锁好几年；持仓不透明——看不清它赌啥。"),
            ("left",  "那咋记呀？"),
            ("right", "私募门槛高，策略十八般；做空加杠杆，牛熊都想赚；收益越诱人，风险越难缠。"),
        ],
    ),
    (
        ["一张图", "整体总结"],
        "五章知识点 · 一次全记住",
        [
            ("left",  "师傅，讲了这么多，帮我整体总结一下呗？"),
            ("right", "核心就一句：涨跌通吃、能做空、能加杠杆，\n所以被称为「私募大佬」。"),
            ("left",  "「对冲」和门槛呢？"),
            ("right", "对冲=做多+做空锁风险；门槛 100 万，收费 2%+20%。"),
            ("left",  "风险口诀再念念？"),
            ("right", "高杠杆易爆仓、流动性差、持仓不透明。口诀：做空加杠杆，收益越诱人，风险越难缠。"),
        ],
    ),
]

NAMES = ["1-是什么", "2-对冲含义", "3-VS公募", "4-常见策略", "5-风险口诀", "6-总结"]

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    total = len(CARDS)
    for i, (title_lines, sub_title, dialogues) in enumerate(CARDS, start=1):
        img = make_card(i, total, title_lines, sub_title, dialogues)
        name = f"对冲基金卡片{NAMES[i-1]}.png"
        path = os.path.join(OUT_DIR, name)
        img.save(path, "PNG")
        print(f"[{i}/{total}] {name}  ({img.size[0]}×{img.size[1]})")
    print("完成 →", OUT_DIR)

if __name__ == "__main__":
    main()
