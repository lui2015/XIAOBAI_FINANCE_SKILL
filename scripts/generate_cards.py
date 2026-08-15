#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xiaobai_finance_skill · 抖音/平台科普卡片生成器
基于漫画内容，输出 5 张竖版精美卡片图（1080×1440，3:4），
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


def draw_centered_lines(d, cx, y, lines, fnt, fill, spacing):
    for ln in lines:
        w = d.textlength(ln, font=fnt)
        d.text((cx - w / 2, y), ln, font=fnt, fill=fill)
        y += spacing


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


def make_card(page, total, title_lines, subtitle, content_fn):
    img = new_canvas()
    draw_header(img, title_lines, subtitle, page, total)
    content_fn(img)
    draw_footer(img, page, total)
    return img.convert("RGB")


# ================= 五张卡片内容 =================

def content_1(img):
    d = ImageDraw.Draw(img)
    y = 400
    # 两个角色头像
    paste_circle(img, AVATAR_ZB, 270, y + 70, 66, ring=C["orange"])
    paste_circle(img, AVATAR_TS, 810, y + 70, 66, ring=C["blue"])
    d.text((270, y + 150), "小白", font=font(F_BOLD, 28), fill=C["gray_dark"], anchor="mm")
    d.text((810, y + 150), "师傅", font=font(F_BOLD, 28), fill=C["gray_dark"], anchor="mm")
    y += 210

    # 一句话定义卡
    box = [60, y, W - 60, y + 180]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["blue"])
    d.text((W // 2, y + 38), "一句话记住它", font=font(F_BOLD, 26), fill=(219, 234, 254, 235), anchor="mm")
    f = font(F_BOLD, 40)
    d.text((W // 2, y + 96), "涨跌通吃 · 能做空 · 能加杠杆", font=f, fill=C["white"], anchor="mm")
    d.text((W // 2, y + 146), "的私募基金", font=f, fill=C["white"], anchor="mm")
    y += 210

    # 三个特性
    feats = [
        ("私募募集", "不公开卖，门槛高"),
        ("策略灵活", "可做空、可加杠杆"),
        ("绝对收益", "牛市熊市都想赚"),
    ]
    fx = 60
    fw = (W - 120 - 40) // 3
    for t, s in feats:
        box = [fx, y, fx + fw, y + 168]
        card_shadow(img, box, 20, alpha=30, blur=10)
        d.rounded_rectangle(box, radius=20, fill=C["white"])
        d.rounded_rectangle([fx, y, fx + fw, y + 8], radius=4, fill=C["orange"])
        d.text((fx + fw // 2, y + 52), t, font=font(F_BOLD, 34), fill=C["blue_deep"], anchor="mm")
        d.text((fx + fw // 2, y + 116), s, font=font(F_LIGHT, 26), fill=C["gray"], anchor="mm")
        fx += fw + 20
    y += 200

    # 类比卡
    box = [60, y, W - 60, y + 250]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["blue_paler"])
    d.text((W // 2, y + 40), "打个比方", font=font(F_BOLD, 28), fill=C["blue_deep"], anchor="mm")
    f1 = font(F_BOLD, 32)
    f2 = font(F_LIGHT, 30)
    d.text((130, y + 100), "普通基金", font=f1, fill=C["gray_dark"])
    d.text((330, y + 100), "＝ 只会晴天出门（靠涨吃饭）", font=f2, fill=C["gray"])
    d.text((130, y + 170), "对冲基金", font=f1, fill=C["blue_deep"])
    d.text((330, y + 170), "＝ 晴雨都卖伞（涨跌通吃）", font=f2, fill=C["gray"])


def content_2(img):
    d = ImageDraw.Draw(img)
    y = 400
    # 公式卡
    box = [60, y, W - 60, y + 170]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["blue_deep"])
    d.text((W // 2, y + 40), "对冲（Hedge）核心思路", font=font(F_BOLD, 26), fill=(219, 234, 254, 235), anchor="mm")
    d.text((W // 2, y + 110), "对冲 ＝ 一边做多 ＋ 一边做空", font=font(F_BOLD, 44), fill=C["white"], anchor="mm")
    y += 200

    # 卖鞋例子卡
    box = [60, y, W - 60, y + 300]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["white"])
    d.text((W // 2, y + 42), "举个卖鞋的栗子", font=font(F_BOLD, 30), fill=C["blue_deep"], anchor="mm")
    d.rounded_rectangle([82, y + 90, W - 82, y + 150], radius=18, fill=C["orange_pale"])
    d.text((W // 2, y + 120), "怕冬天冷 → 囤棉鞋    怕冬天不冷 → 囤凉鞋", font=font(F_LIGHT, 30), fill=C["gray_dark"], anchor="mm")
    d.text((W // 2, y + 200), "不管天气咋变，总有一边好卖", font=font(F_BOLD, 36), fill=C["blue_deep"], anchor="mm")
    d.text((W // 2, y + 258), "这就是对冲！", font=font(F_BOLD, 34), fill=C["orange"], anchor="mm")
    y += 330

    # 股市版
    box = [60, y, W - 60, y + 210]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["blue_paler"])
    d.text((W // 2, y + 40), "落到股市里", font=font(F_BOLD, 30), fill=C["blue_deep"], anchor="mm")
    f = font(F_LIGHT, 30)
    d.text((W // 2, y + 92), "做多一只好股票 ＋ 做空一只差股票", font=f, fill=C["gray_dark"], anchor="mm")
    f2 = font(F_BOLD, 32)
    d.text((W // 2, y + 150), "不管牛熊，赚的是「相对强弱」", font=f2, fill=C["blue"], anchor="mm")


def content_3(img):
    d = ImageDraw.Draw(img)
    y = 400
    box = [60, y, W - 60, y + 600]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["white"])
    # 表头
    d.rounded_rectangle([80, y + 26, W - 80, y + 92], radius=14, fill=C["blue"])
    d.text((W // 2, y + 59), "对比项", font=font(F_BOLD, 28), fill=C["white"], anchor="mm")
    d.text((W // 2 - 270, y + 59), "公募基金", font=font(F_BOLD, 28), fill=(219, 234, 254, 255), anchor="mm")
    d.text((W // 2 + 270, y + 59), "对冲基金", font=font(F_BOLD, 28), fill=C["white"], anchor="mm")
    rows = [
        ("募集方式", "公开，谁都能买", "私募，悄悄卖"),
        ("投资门槛", "10 元起步", "100 万起"),
        ("能做空吗", "基本不能", "能，还能加杠杆"),
        ("收费", "低管理费", "2%管理费+20%提成"),
        ("监管", "严", "相对松"),
    ]
    ry = y + 92
    rh = (600 - 92 - 20) // 5
    for i, (a, b, c) in enumerate(rows):
        if i % 2 == 0:
            d.rounded_rectangle([80, ry, W - 80, ry + rh], radius=12, fill=C["blue_paler"])
        d.text((W // 2, ry + rh // 2), a, font=font(F_BOLD, 28), fill=C["blue_deep"], anchor="mm")
        d.text((W // 2 - 270, ry + rh // 2), b, font=font(F_LIGHT, 28), fill=C["gray_dark"], anchor="mm")
        cc = C["red"] if i in (1, 2, 3) else C["gray_dark"]
        d.text((W // 2 + 270, ry + rh // 2), c, font=font(F_BOLD, 28), fill=cc, anchor="mm")
        ry += rh
    # 底部提示
    y += 640
    box = [60, y, W - 60, y + 120]
    card_shadow(img, box, 20, alpha=30, blur=10)
    d.rounded_rectangle(box, radius=20, fill=C["orange_pale"])
    d.text((W // 2, y + 60), "门槛「合格投资者」：有钱且懂行，散户基本碰不到", font=font(F_LIGHT, 28), fill=C["gray_dark"], anchor="mm")


def content_4(img):
    d = ImageDraw.Draw(img)
    y = 400
    strats = [
        ("① 股票多空", "做多好股 + 做空差股，赚相对强弱", C["blue"], C["blue_paler"]),
        ("② 全球宏观", "押注汇率、利率、大宗商品大趋势", C["blue_deep"], C["blue_paler"]),
        ("③ 事件驱动", "赌并购、重组、破产等大事件", C["orange"], C["orange_pale"]),
        ("④ 套利 & 量化", "抓定价偏差，机器高频交易", C["red"], C["red_pale"]),
    ]
    for t, s, cc, bg in strats:
        box = [60, y, W - 60, y + 130]
        card_shadow(img, box, 20, alpha=28, blur=10)
        d.rounded_rectangle(box, radius=20, fill=C["white"])
        d.rounded_rectangle([80, y + 20, 96, y + 110], radius=12, fill=cc)
        d.text((W // 2, y + 42), t, font=font(F_BOLD, 34), fill=cc, anchor="mm")
        d.text((W // 2, y + 92), s, font=font(F_LIGHT, 28), fill=C["gray_dark"], anchor="mm")
        y += 150
    y += 10
    # 名人卡
    box = [60, y, W - 60, y + 200]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["blue_deep"])
    d.text((W // 2, y + 40), "三巨头", font=font(F_BOLD, 28), fill=(219, 234, 254, 235), anchor="mm")
    f = font(F_LIGHT, 28)
    d.text((W // 2, y + 92), "索罗斯 · 量子基金   达里奥 · 桥水   西蒙斯 · 文艺复兴",
           font=f, fill=(255, 255, 255, 235), anchor="mm")
    d.text((W // 2, y + 150), "1992 做空英镑，一战赚 10 亿美元", font=font(F_BOLD, 30), fill=C["orange"], anchor="mm")


def content_5(img):
    d = ImageDraw.Draw(img)
    y = 400
    # 风险列表
    risks = [
        ("高杠杆爆仓", "1998 LTCM 差点拖垮全球金融"),
        ("流动性差", "钱投进去常要锁好几年"),
        ("透明度低", "持仓不公开，看不清赌啥"),
        ("门槛极高", "只对合格投资者开放"),
    ]
    for t, s in risks:
        box = [60, y, W - 60, y + 110]
        card_shadow(img, box, 18, alpha=26, blur=9)
        d.rounded_rectangle(box, radius=18, fill=C["white"])
        d.rounded_rectangle([60, y, 68, y + 110], radius=6, fill=C["red"])
        d.text((120, y + 34), t, font=font(F_BOLD, 32), fill=C["red"])
        d.text((120, y + 82), s, font=font(F_LIGHT, 27), fill=C["gray_dark"])
        y += 128
    y += 12
    # 口诀卡
    box = [60, y, W - 60, y + 320]
    card_shadow(img, box, 24)
    d.rounded_rectangle(box, radius=24, fill=C["blue"])
    d.text((W // 2, y + 42), "速记口诀", font=font(F_BOLD, 30), fill=(219, 234, 254, 255), anchor="mm")
    lines = [
        "私募门槛高，策略十八般",
        "做空加杠杆，牛熊都想赚",
        "收费二加二，提成抽得欢",
        "收益越诱人，风险越难缠",
    ]
    f = font(F_LIGHT, 34)
    yy = y + 104
    for ln in lines:
        d.text((W // 2, yy), ln, font=f, fill=C["white"], anchor="mm")
        yy += 52


# ================= 主流程 =================

CARDS = [
    (["对冲基金", "是什么？"], "一张图看懂神秘的「私募大佬」", content_1),
    (["名字里的「对冲」", "是啥意思？"], "做多 + 做空，锁住方向风险", content_2),
    (["对冲基金", "VS 公募基金"], "一张表看懂差别", content_3),
    (["对冲基金", "都玩啥策略？"], "四大主流打法，逐个拆解", content_4),
    (["高收益背后", "的风险"], "这些坑，一定要躲开", content_5),
]

NAMES = ["1-是什么", "2-对冲含义", "3-VS公募", "4-常见策略", "5-风险口诀"]

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    total = len(CARDS)
    for i, (title_lines, sub_title, fn) in enumerate(CARDS, start=1):
        img = make_card(i, total, title_lines, sub_title, fn)
        name = f"对冲基金卡片{NAMES[i-1]}.png"
        path = os.path.join(OUT_DIR, name)
        img.save(path, "PNG")
        print(f"[{i}/{total}] {name}  ({img.size[0]}×{img.size[1]})")
    print("完成 →", OUT_DIR)

if __name__ == "__main__":
    main()
