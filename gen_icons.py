#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_icons.py
──────────────────────────────────────────────
美味餽雅店 PWA 圖示產生器

用途：
  依照品牌配色（深茶綠 #2E4F39 / 米色 #FAF7F2）
  自動繪製一片茶葉圖案，並輸出 PWA 所需的各種尺寸圖示，
  包含一般圖示（any）與可裁切安全區的 maskable 圖示。

使用方式：
  python3 gen_icons.py

需求套件：
  pip install pillow
"""

import math
import os
from PIL import Image, ImageDraw

# ────────────────────────────────
#  品牌色彩設定
# ────────────────────────────────
BRAND_GREEN      = (46, 79, 57, 255)     # #2E4F39 深茶綠（主色）
BRAND_GREEN_DARK = (31, 54, 38, 255)     # #1F3626 深色漸層
BRAND_CREAM      = (250, 247, 242, 255)  # #FAF7F2 米色
BRAND_CLAY       = (140, 107, 83, 255)   # #8C6B53 焙茶褐
LEAF_VEIN        = (250, 247, 242, 200)  # 半透明米色葉脈

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")

# 一般圖示尺寸（用於 favicon / apple-touch-icon / manifest icons）
STANDARD_SIZES = [16, 32, 48, 72, 96, 128, 144, 152, 180, 192, 256, 384, 512]

# maskable 圖示尺寸（前景圖需縮小，保留安全區給系統裁切成圓形/圓角）
MASKABLE_SIZES = [192, 512]


def make_radial_background(size, color_center, color_edge):
    """繪製由中心到邊緣的柔和放射狀漸層背景，營造茶湯質感。"""
    bg = Image.new("RGBA", (size, size), color_edge)
    px = bg.load()
    cx, cy = size / 2, size / 2
    max_dist = math.hypot(cx, cy)
    for y in range(size):
        for x in range(size):
            dist = math.hypot(x - cx, y - cy) / max_dist
            dist = min(dist, 1.0)
            r = int(color_center[0] + (color_edge[0] - color_center[0]) * dist)
            g = int(color_center[1] + (color_edge[1] - color_center[1]) * dist)
            b = int(color_center[2] + (color_edge[2] - color_center[2]) * dist)
            px[x, y] = (r, g, b, 255)
    return bg


def draw_leaf(draw, cx, cy, scale, fill, outline=None, vein=True):
    """
    以貝茲曲線繪製一片對稱茶葉圖案。
    cx, cy：葉片中心座標
    scale ：葉片整體大小（約等同高解析度畫布的邊長）
    """
    # 葉片高度與寬度比例
    leaf_h = scale * 0.62
    leaf_w = scale * 0.40

    top    = (cx, cy - leaf_h / 2)
    bottom = (cx, cy + leaf_h / 2)

    # 葉片左右兩側控制點，構成水滴狀葉形
    left_ctrl1  = (cx - leaf_w, cy - leaf_h * 0.28)
    left_ctrl2  = (cx - leaf_w * 0.55, cy + leaf_h * 0.32)
    right_ctrl1 = (cx + leaf_w * 0.55, cy + leaf_h * 0.32)
    right_ctrl2 = (cx + leaf_w, cy - leaf_h * 0.28)

    steps = 60
    points_left = []
    for i in range(steps + 1):
        t = i / steps
        x = (
            (1 - t) ** 3 * top[0]
            + 3 * (1 - t) ** 2 * t * left_ctrl1[0]
            + 3 * (1 - t) * t ** 2 * left_ctrl2[0]
            + t ** 3 * bottom[0]
        )
        y = (
            (1 - t) ** 3 * top[1]
            + 3 * (1 - t) ** 2 * t * left_ctrl1[1]
            + 3 * (1 - t) * t ** 2 * left_ctrl2[1]
            + t ** 3 * bottom[1]
        )
        points_left.append((x, y))

    points_right = []
    for i in range(steps + 1):
        t = i / steps
        x = (
            (1 - t) ** 3 * bottom[0]
            + 3 * (1 - t) ** 2 * t * right_ctrl1[0]
            + 3 * (1 - t) * t ** 2 * right_ctrl2[0]
            + t ** 3 * top[0]
        )
        y = (
            (1 - t) ** 3 * bottom[1]
            + 3 * (1 - t) ** 2 * t * right_ctrl1[1]
            + 3 * (1 - t) * t ** 2 * right_ctrl2[1]
            + t ** 3 * top[1]
        )
        points_right.append((x, y))

    polygon = points_left + points_right
    draw.polygon(polygon, fill=fill, outline=outline)

    if vein:
        # 中央主葉脈
        draw.line([top, bottom], fill=LEAF_VEIN, width=max(2, int(scale * 0.012)))
        # 左右斜向支脈
        vein_count = 4
        for i in range(1, vein_count + 1):
            t = i / (vein_count + 1)
            mid_y = top[1] + (bottom[1] - top[1]) * t
            spread = leaf_w * (1 - abs(t - 0.5) * 0.8) * 0.55
            draw.line(
                [(cx, mid_y), (cx - spread, mid_y - spread * 0.35)],
                fill=LEAF_VEIN, width=max(1, int(scale * 0.006))
            )
            draw.line(
                [(cx, mid_y), (cx + spread, mid_y - spread * 0.35)],
                fill=LEAF_VEIN, width=max(1, int(scale * 0.006))
            )


def render_master_icon(canvas_size, content_scale=1.0, rounded=True):
    """
    產生單一張高解析度主圖示（4x 超取樣後縮小，確保邊緣平滑）。
    content_scale：內容（圓形底 + 葉片）相對畫布的縮放比例，
                    maskable 圖示需縮小內容以保留系統安全區。
    """
    supersample = 4
    hi_res = canvas_size * supersample

    # 放射狀漸層背景（深茶綠 → 更深墨綠，呈現質感）
    bg = make_radial_background(hi_res, BRAND_GREEN, BRAND_GREEN_DARK)

    # 若不是滿版 maskable，繪製圓角矩形遮罩，讓一般圖示帶有柔和圓角
    if rounded and content_scale >= 1.0:
        mask = Image.new("L", (hi_res, hi_res), 0)
        mask_draw = ImageDraw.Draw(mask)
        radius = int(hi_res * 0.22)
        mask_draw.rounded_rectangle([0, 0, hi_res, hi_res], radius=radius, fill=255)
        rounded_bg = Image.new("RGBA", (hi_res, hi_res), (0, 0, 0, 0))
        rounded_bg.paste(bg, (0, 0), mask)
        bg = rounded_bg

    draw = ImageDraw.Draw(bg)

    # 內容置中，依 content_scale 縮放（maskable 用較小比例避免被系統裁掉）
    leaf_scale = hi_res * 0.60 * content_scale
    cx, cy = hi_res / 2, hi_res / 2 - hi_res * 0.02 * content_scale

    # 葉片主體（米色，與深綠背景形成品牌對比）
    draw_leaf(draw, cx, cy, leaf_scale, fill=BRAND_CREAM)

    # 葉柄（焙茶褐色小圓點，作為視覺收尾）
    stem_r = max(2, int(hi_res * 0.012 * content_scale))
    stem_y = cy + leaf_scale * 0.34
    draw.ellipse(
        [cx - stem_r, stem_y - stem_r, cx + stem_r, stem_y + stem_r],
        fill=BRAND_CLAY
    )

    # 縮小回目標尺寸（抗鋸齒）
    final_img = bg.resize((canvas_size, canvas_size), Image.LANCZOS)
    return final_img


def generate_all_icons():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"輸出資料夾：{OUTPUT_DIR}\n")

    # 一般圖示（purpose: any），帶圓角
    for size in STANDARD_SIZES:
        img = render_master_icon(size, content_scale=1.0, rounded=True)
        path = os.path.join(OUTPUT_DIR, f"icon-{size}.png")
        img.save(path, "PNG")
        print(f"✔ 已產生一般圖示：icon-{size}.png ({size}x{size})")

    # maskable 圖示（縮小內容至安全區內，避免被系統裁切）
    for size in MASKABLE_SIZES:
        img = render_master_icon(size, content_scale=0.65, rounded=False)
        path = os.path.join(OUTPUT_DIR, f"icon-maskable-{size}.png")
        img.save(path, "PNG")
        print(f"✔ 已產生 maskable 圖示：icon-maskable-{size}.png ({size}x{size})")

    print("\n全部圖示產生完成！")


if __name__ == "__main__":
    generate_all_icons()
