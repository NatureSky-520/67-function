"""绘制「67函数」的程序图标（原创图形，无外部图片素材）。

图标以深墨蓝的坐标网格为底，让奶油色的「67」与一条珊瑚橙抛物线成为主角。
脚本需要 Pillow；应用本身运行与打包时只需要已经生成好的 assets 图标文件。

用法：
    python tools/make_icon.py
    python tools/make_icon.py --preview   # 另存一张 512px 预览图
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MASTER = 1024


def hex_rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def diagonal_gradient(size, stops):
    """沿对角线生成多段渐变。stops 为 hex 颜色序列。"""
    small = 256
    colors = [hex_rgb(c) for c in stops]
    img = Image.new("RGB", (small, small))
    px = img.load()
    for y in range(small):
        for x in range(small):
            t = (x + y) / (2 * (small - 1))
            pos = t * (len(colors) - 1)
            idx = min(int(pos), len(colors) - 2)
            col = mix(colors[idx], colors[idx + 1], pos - idx)
            px[x, y] = col
    return img.resize((size, size), Image.Resampling.BICUBIC)


def rounded_mask(size, radius, inset=0):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (inset, inset, size - 1 - inset, size - 1 - inset),
        radius=radius,
        fill=255,
    )
    return mask


def load_font(names, size, weight_name=None):
    fonts_dir = Path("C:/Windows/Fonts")
    for name in names:
        path = fonts_dir / name
        if path.exists():
            font = ImageFont.truetype(str(path), size)
            if weight_name:
                try:
                    font.set_variation_by_name(weight_name)
                except Exception:
                    pass
            return font
    return ImageFont.load_default()


def smooth_stroke(draw, pts, width, fill):
    """把稠密折线画成粗细一致、两端圆润的平滑曲线。

    用带宽度的多边形替代 Pillow 的宽折线，可避免大字号缩放后出现锯齿状拼接纹。
    """
    if len(pts) < 2:
        return
    half = width / 2.0
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        p0 = pts[max(0, i - 1)]
        p1 = pts[min(n - 1, i + 1)]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        left.append((x + nx * half, y + ny * half))
        right.append((x - nx * half, y - ny * half))
    poly = left + right[::-1]
    draw.polygon(poly, fill=fill)
    # 圆头与拐点补圆
    r = half
    for i in range(0, n, 2):
        x, y = pts[i]
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    for x, y in (pts[0], pts[-1]):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def draw_graph_paper(size, color, alpha=1.0):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = size / 12
    for i in range(1, 12):
        base = 38 if i % 3 == 0 else 19
        fill = color + (int(base * alpha),)
        d.line((i * step, 0, i * step, size), fill=fill, width=2)
        d.line((0, i * step, size, i * step), fill=fill, width=2)
    return layer


def make_icon(size=MASTER):
    s = size
    k = s / 1024.0

    # 1. 深墨蓝渐变底色 + 顶部柔光 + 细坐标网格
    bg = diagonal_gradient(s, ["#142238", "#1D3652", "#122237"]).convert("RGBA")
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        (430 * k, -300 * k, 1340 * k, 640 * k), fill=(57, 135, 152, 110)
    )
    glow = glow.filter(ImageFilter.GaussianBlur(110 * k))
    bg = Image.alpha_composite(bg, glow)
    bg = Image.alpha_composite(bg, draw_graph_paper(s, (196, 222, 241)))

    draw = ImageDraw.Draw(bg)
    cream = "#FFF7E8"
    orange = "#FF8450"
    soft_axis = (186, 211, 232, 185)

    # 2. 坐标轴（细线、带箭头）
    axis_x0, axis_x1, axis_y = 94 * k, 946 * k, 824 * k
    axis_y0, axis_y1, axis_x = 922 * k, 132 * k, 158 * k
    draw.line((axis_x0, axis_y, axis_x1, axis_y), fill=soft_axis, width=int(9 * k))
    draw.line((axis_x, axis_y0, axis_x, axis_y1), fill=soft_axis, width=int(9 * k))
    draw.polygon(
        [(axis_x1 + 30 * k, axis_y), (axis_x1 - 10 * k, axis_y - 17 * k), (axis_x1 - 10 * k, axis_y + 17 * k)],
        fill=soft_axis,
    )
    draw.polygon(
        [(axis_x, axis_y1 - 28 * k), (axis_x - 17 * k, axis_y1 + 12 * k), (axis_x + 17 * k, axis_y1 + 12 * k)],
        fill=soft_axis,
    )

    # 3. 一条向上开口的抛物线（y 轴向上的坐标方向）
    pts = []
    for i in range(181):
        t = i / 180.0
        x = 242 * k + t * 656 * k
        y = 276 * k + ((x - 566 * k) / (242 * k)) ** 2 * 388 * k
        pts.append((x, y))
    smooth_stroke(draw, [(x + 6 * k, y + 17 * k) for x, y in pts], 82 * k, (7, 17, 31, 128))
    smooth_stroke(draw, pts, 66 * k, orange)
    # 曲线高光（让橙色更通透）
    highlight = [(x - 13 * k, y - 13 * k) for x, y in pts if 0.1 < pts.index((x + 13 * k, y + 13 * k)) / len(pts) < 0.94] if False else []
    hpts = [(x - 2 * k, y - 15 * k) for x, y in pts[18:152]]
    if hpts:
        smooth_stroke(draw, hpts, 10 * k, (255, 190, 144, 130))

    # 4. 奶油白「67」——最醒目的主体
    font = load_font(["ariblk.ttf", "seguibl.ttf", "bahnschrift.ttf"], int(470 * k), "Bold")
    text = "67"
    bbox = draw.textbbox((0, 0), text, font=font)
    tx = 92 * k - bbox[0]
    ty = 174 * k - bbox[1]
    draw.text((tx + 12 * k, ty + 21 * k), text, font=font, fill=(5, 12, 24, 142))
    draw.text((tx, ty), text, font=font, fill=cream)

    # 5. 抛物线上一个小圆点，给画面一点「正在探究」的动感
    dot = pts[148]
    draw.ellipse(
        (dot[0] - 45 * k, dot[1] - 45 * k, dot[0] + 45 * k, dot[1] + 45 * k),
        fill=(255, 247, 232),
    )
    draw.ellipse(
        (dot[0] - 17 * k, dot[1] - 17 * k, dot[0] + 17 * k, dot[1] + 17 * k),
        fill="#EE6A3D",
    )

    # 6. 圆角裁切与一圈很淡的内描边
    mask = rounded_mask(s, int(224 * k))
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    border = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (7 * k, 7 * k, s - 7 * k, s - 7 * k),
        radius=int(218 * k),
        outline=(255, 255, 255, 52),
        width=int(7 * k),
    )
    return Image.alpha_composite(out, border)


def save_outputs(master, preview=False):
    ASSETS.mkdir(parents=True, exist_ok=True)
    master.resize((256, 256), Image.Resampling.LANCZOS).save(ASSETS / "icon.png")
    master.resize((512, 512), Image.Resampling.LANCZOS).save(ASSETS / "icon_512.png")
    master.resize((64, 64), Image.Resampling.LANCZOS).save(ASSETS / "icon_64.png")
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.save(ASSETS / "icon.ico", format="ICO", sizes=ico_sizes)
    if preview:
        master.resize((512, 512), Image.Resampling.LANCZOS).save(ASSETS / "_icon_preview.png")


def main():
    parser = argparse.ArgumentParser(description="绘制 67函数 程序图标")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    master = make_icon(MASTER)
    save_outputs(master, preview=args.preview)
    print("icon written to", ASSETS)


if __name__ == "__main__":
    main()
