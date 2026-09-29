"""Stage backgrounds (480x270, no outlines so the playfield pops) plus the
tractor sprite. Gradients use a 4x4 Bayer dither for the pixel look."""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .pixel import INK, Canvas, Material, hexc, shade

W, H = 480, 270
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def rgb(h):
    return hexc(h)[:3]


def gradient(arr: np.ndarray, y0: int, y1: int, stops: list[str], x0: int = 0, x1: int = W):
    cols = np.array([rgb(s) for s in stops], dtype=float)
    n = len(cols) - 1
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, (y1 - y0 - 1)) * n
        for x in range(x0, x1):
            tt = t + BAYER[y % 4, x % 4] - 0.5
            i = int(min(max(round(tt), 0), n)) if False else int(min(max(math.floor(tt + 0.5), 0), n))
            arr[y, x, :3] = cols[i]
            arr[y, x, 3] = 255


def band_gradient(arr, y0, y1, stops):
    """Smooth-ish: interpolate between stops, quantise into 4-px bands with dither."""
    cols = np.array([rgb(s) for s in stops], dtype=float)
    n = len(cols) - 1
    steps = max(2, (y1 - y0) // 10)
    palette = []
    for k in range(steps):
        t = k / (steps - 1) * n
        i = min(int(t), n - 1)
        f = t - i
        palette.append(cols[i] * (1 - f) + cols[i + 1] * f)
    palette = np.array(palette)
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, (y1 - y0 - 1)) * (steps - 1)
        for x in range(W):
            tt = t + BAYER[y % 4, x % 4] - 0.5
            i = int(min(max(math.floor(tt + 0.5), 0), steps - 1))
            arr[y, x, :3] = palette[i]
            arr[y, x, 3] = 255


def to_img(arr) -> Image.Image:
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def cloud(d: ImageDraw.ImageDraw, x, y, s, col="#ffffff", shadow="#d6ecf7"):
    puffs = [(0, 4, 7), (8, 0, 9), (18, 3, 8), (26, 6, 6), (-6, 7, 5)]
    for (px, py, r) in puffs:
        r2 = r * s
        d.ellipse([x + px * s - r2, y + py * s - r2 + 2, x + px * s + r2, y + py * s + r2 + 2], fill=shadow)
    for (px, py, r) in puffs:
        r2 = r * s
        d.ellipse([x + px * s - r2, y + py * s - r2, x + px * s + r2, y + py * s + r2 - 1], fill=col)
    d.rectangle([x - 8 * s, y + 8 * s, x + 32 * s, y + 13 * s], fill=shadow)
    d.rectangle([x - 8 * s, y + 7 * s, x + 32 * s, y + 10 * s], fill=col)


def hills(arr, base_y, amp, col, seed, freq=1.0, top_col=None):
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    c = np.array(rgb(col))
    tc = np.array(rgb(top_col)) if top_col else None
    for x in range(W):
        h = base_y - amp * (0.55 * math.sin(x * 0.011 * freq + ph[0]) + 0.3 * math.sin(x * 0.027 * freq + ph[1]) + 0.15 * math.sin(x * 0.06 * freq + ph[2]))
        top = int(h)
        arr[top:, x, :3] = c
        arr[top:, x, 3] = 255
        if tc is not None:
            arr[top:top + 1, x, :3] = tc


def tree(d, x, base, s=1.0, leaf="#4f9a3c", leaf_hi="#6cbc4c", trunk="#6b4128"):
    d.rectangle([x - 3 * s, base - 22 * s, x + 3 * s, base], fill=trunk)
    for (px, py, r, c) in [(0, -34, 14, leaf), (-10, -26, 10, leaf), (10, -26, 10, leaf), (-4, -38, 9, leaf_hi), (6, -32, 7, leaf_hi)]:
        d.ellipse([x + px * s - r * s, base + py * s - r * s, x + px * s + r * s, base + py * s + r * s], fill=c)


def barn(d, x, base, w=96, h=64):
    red, dark, trim = "#c0392f", "#8e2820", "#f3e6c8"
    roof = "#6e3a2e"
    wall_top = base - h
    d.rectangle([x, wall_top, x + w, base], fill=red)
    for i in range(x, x + w, 6):
        d.line([(i, wall_top), (i, base)], fill=dark)
    d.polygon([(x - 6, wall_top + 2), (x + w // 2, wall_top - 30), (x + w + 6, wall_top + 2)], fill=roof)
    d.polygon([(x + 2, wall_top), (x + w // 2, wall_top - 24), (x + w - 2, wall_top)], fill=red)
    for i in range(x + 4, x + w - 2, 6):
        d.line([(i, wall_top), (i, wall_top - 2)], fill=dark)
    # hayloft door
    hx = x + w // 2
    d.rectangle([hx - 9, wall_top - 14, hx + 9, wall_top + 2], fill=trim)
    d.rectangle([hx - 7, wall_top - 12, hx + 7, wall_top], fill="#3a2020")
    d.rectangle([hx - 5, wall_top - 8, hx + 5, wall_top], fill="#e8c04e")
    # big door with X
    dw, dh = 40, 38
    dx0, dy0 = hx - dw // 2, base - dh
    d.rectangle([dx0, dy0, dx0 + dw, base], fill=trim)
    d.rectangle([dx0 + 3, dy0 + 3, dx0 + dw - 3, base], fill=red)
    d.line([(dx0 + 3, dy0 + 3), (dx0 + dw - 3, base)], fill=trim, width=3)
    d.line([(dx0 + dw - 3, dy0 + 3), (dx0 + 3, base)], fill=trim, width=3)
    d.line([(hx, dy0), (hx, base)], fill=trim, width=2)
    d.rectangle([x, wall_top, x + 2, base], fill=trim)
    d.rectangle([x + w - 2, wall_top, x + w, base], fill=trim)


def silo(d, x, base, w=34, h=150):
    body, dark, hi = "#a9b6c4", "#7f8c9c", "#c8d3de"
    top = base - h
    d.rectangle([x, top, x + w, base], fill=body)
    d.rectangle([x, top, x + 5, base], fill=hi)
    d.rectangle([x + w - 6, top, x + w, base], fill=dark)
    for y in range(top + 10, base, 12):
        d.line([(x, y), (x + w, y)], fill=dark)
    d.ellipse([x - 1, top - w // 2, x + w + 1, top + w // 2], fill="#8e9aaa")
    d.ellipse([x + 4, top - w // 2 + 3, x + w // 2, top], fill="#b8c4d0")
    d.rectangle([x + w // 2 - 3, top + 6, x + w // 2 + 3, top + 14], fill="#3a3a44")


def fence(d, y, x0=0, x1=W, col="#efe2c4", shadow="#b8a888", post_every=18):
    d.rectangle([x0, y, x1, y + 2], fill=col)
    d.rectangle([x0, y + 7, x1, y + 9], fill=col)
    d.rectangle([x0, y + 3, x1, y + 3], fill=shadow)
    for x in range(x0, x1, post_every):
        d.rectangle([x, y - 4, x + 3, y + 16], fill=col)
        d.rectangle([x + 3, y - 4, x + 3, y + 16], fill=shadow)
        d.polygon([(x, y - 4), (x + 1, y - 6), (x + 3, y - 4)], fill=col)


def barnyard_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    band_gradient(arr, 0, 215, ["#5ab4ec", "#8fd0f4", "#d9f3fb"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    d.ellipse([28, 20, 60, 52], fill="#fff6c8")
    d.ellipse([33, 25, 55, 47], fill="#ffe46a")
    for (x, y, s) in [(110, 30, 1), (300, 18, 1), (390, 50, 1), (205, 70, 1), (20, 95, 1)]:
        cloud(d, x, y, s)
    arr = np.array(img)
    hills(arr, 176, 16, "#a8dc8e", 3, 0.8, "#c2eaa4")
    hills(arr, 196, 12, "#86ca6e", 7, 1.3, "#9ed884")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    tree(d, 140, 208, 1.0, "#5ea44a", "#7cc05c")
    tree(d, 330, 206, 0.8, "#5ea44a", "#7cc05c")
    barn(d, 16, 222, 100, 62)
    silo(d, 424, 222, 34, 160)
    fence(d, 204, 120, 424)
    d.rectangle([0, 222, W, H], fill="#4e8a3a")
    for y in range(222, H, 2):
        c = shade(hexc("#4e8a3a"), -min(0.8, (y - 222) / 60.0))
        d.line([(0, y), (W, y)], fill=c[:3])
        d.line([(0, y + 1), (W, y + 1)], fill=c[:3])
    return img


def hayloft_bg() -> Image.Image:
    img = Image.new("RGBA", (W, H), rgb("#3b2733") + (255,))
    d = ImageDraw.Draw(img)
    for i, x in enumerate(range(0, W, 12)):
        c = "#43303b" if i % 2 else "#3b2733"
        d.rectangle([x, 0, x + 11, H], fill=c)
        d.line([(x, 0), (x, H)], fill="#2a1c26")
        for y in range((i * 37) % 50 + 10, H, 60):
            d.point((x + 3, y), fill="#5a4450")
    # window
    cx, cy, r = 392, 62, 28
    d.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill="#6e5060")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#1c2244")
    rng = random.Random(3)
    for _ in range(30):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0, r - 2)
        d.point((cx + math.cos(a) * rr, cy + math.sin(a) * rr), fill="#c8d0ff")
    d.ellipse([cx + 4, cy - 18, cx + 18, cy - 4], fill="#f5f0d0")
    d.ellipse([cx + 8, cy - 18, cx + 20, cy - 6], fill="#1c2244")
    d.rectangle([cx - r, cy - 1, cx + r, cy + 1], fill="#6e5060")
    d.rectangle([cx - 1, cy - r, cx + 1, cy + r], fill="#6e5060")
    # beams
    for y in (22, 150):
        d.rectangle([0, y, W, y + 7], fill="#5a3e4c")
        d.line([(0, y), (W, y)], fill="#6e5060")
        d.line([(0, y + 7), (W, y + 7)], fill="#2a1c26")
    d.polygon([(0, 30), (60, 150), (70, 150), (10, 30)], fill="#4e3644")
    d.polygon([(W, 30), (W - 60, 150), (W - 70, 150), (W - 10, 30)], fill="#4e3644")
    # hanging tools
    d.line([(90, 40), (90, 90)], fill="#6e5060", width=2)
    d.rectangle([84, 88, 96, 90], fill="#8a8a96")
    for tx in range(84, 97, 3):
        d.line([(tx, 90), (tx, 96)], fill="#8a8a96")
    d.arc([140, 50, 152, 62], 200, 340, fill="#9a9aa6", width=2)
    d.arc([160, 54, 172, 66], 200, 340, fill="#9a9aa6", width=2)
    # background hay stacks
    for (x, y, w, h) in [(0, 190, 70, 40), (400, 186, 80, 44), (40, 200, 60, 30)]:
        d.rectangle([x, y, x + w, y + h], fill="#8a7040")
        for k in range(x, x + w, 5):
            d.line([(k, y), (k + 2, y + h)], fill="#9a8048")
        d.line([(x, y), (x + w, y)], fill="#b0904e")
    d.rectangle([0, 232, W, H], fill="#241820")
    for y in range(226, H):
        a = min(1.0, (y - 226) / 44.0)
        c = shade(hexc("#3b2733"), -0.3 - a * 0.6)
        d.line([(120, y), (360, y)], fill=c[:3])
    return img


def pigpen_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    band_gradient(arr, 0, 210, ["#7fc4ea", "#b8e0f0", "#f7e6c0"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    for (x, y) in [(60, 26), (250, 44), (400, 20)]:
        cloud(d, x, y, 1, "#fffaf0", "#f0e0d0")
    arr = np.array(img)
    hills(arr, 186, 10, "#9ccf7a", 11, 0.9, "#b4dc92")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # farmhouse
    hx, hb = 340, 214
    d.rectangle([hx, hb - 52, hx + 96, hb], fill="#f4efe4")
    for y in range(hb - 52, hb, 5):
        d.line([(hx, y), (hx + 96, y)], fill="#ddd6c8")
    d.polygon([(hx - 8, hb - 50), (hx + 48, hb - 84), (hx + 104, hb - 50)], fill="#b8352d")
    d.polygon([(hx - 8, hb - 50), (hx + 48, hb - 84), (hx + 48, hb - 80), (hx - 2, hb - 50)], fill="#d8453b")
    d.rectangle([hx + 70, hb - 94, hx + 80, hb - 70], fill="#8a5a44")
    for wx in (hx + 10, hx + 66):
        d.rectangle([wx, hb - 40, wx + 18, hb - 24], fill="#6a4a3a")
        d.rectangle([wx + 2, hb - 38, wx + 16, hb - 26], fill="#9fd8f0")
        d.line([(wx + 9, hb - 38), (wx + 9, hb - 26)], fill="#6a4a3a")
    d.rectangle([hx + 38, hb - 30, hx + 56, hb], fill="#6a4a3a")
    d.rectangle([hx + 40, hb - 28, hx + 54, hb], fill="#b8352d")
    tree(d, 40, 214, 1.2, "#4f9a3c", "#6cbc4c")
    tree(d, 290, 212, 0.7, "#5ea44a", "#7cc05c")
    # scarecrow
    sx, sb = 170, 206
    d.line([(sx, sb - 40), (sx, sb)], fill="#6b4128", width=2)
    d.line([(sx - 14, sb - 28), (sx + 14, sb - 28)], fill="#6b4128", width=2)
    d.rectangle([sx - 6, sb - 32, sx + 6, sb - 16], fill="#4a6ab8")
    d.ellipse([sx - 5, sb - 44, sx + 5, sb - 34], fill="#e8c880")
    d.polygon([(sx - 10, sb - 42), (sx + 10, sb - 42), (sx, sb - 52)], fill="#c8a040")
    d.line([(sx - 14, sb - 28), (sx - 18, sb - 24)], fill="#e8c04e")
    d.line([(sx + 14, sb - 28), (sx + 18, sb - 24)], fill="#e8c04e")
    fence(d, 200, 0, W, "#a8743e", "#7e5028", 22)
    d.rectangle([0, 224, W, H], fill="#5e3e26")
    for y in range(224, H, 2):
        c = shade(hexc("#5e3e26"), -min(0.8, (y - 224) / 50.0))
        d.rectangle([0, y, W, y + 1], fill=c[:3])
    return img


def windmill_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    band_gradient(arr, 0, 205, ["#2e2458", "#7a3a78", "#d0506a", "#f58a54", "#ffd27a"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # stars at top
    rng = random.Random(9)
    for _ in range(26):
        d.point((rng.randint(0, W), rng.randint(0, 50)), fill="#f0d8ff")
    # sun with stripes
    cx, cy, r = 360, 196, 44
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#ffe27a")
    for k, y in enumerate(range(cy - 6, cy + r, 6)):
        d.rectangle([cx - r, y, cx + r, y + 1 + k // 2], fill="#f58a54")
    arr = np.array(img)
    hills(arr, 190, 14, "#5a2e5e", 21, 0.7, "#6e3a6a")
    hills(arr, 204, 8, "#4a2450", 23, 1.4, "#5a2e5e")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # windmill tower behind the hub at (240, 104)
    top, base = 100, 224
    tw_top, tw_base = 14, 26
    d.polygon([(240 - tw_top, top), (240 + tw_top, top), (240 + tw_base, base), (240 - tw_base, base)], fill="#6a3e56")
    d.polygon([(240 - tw_top, top), (240 - tw_top + 6, top), (240 - tw_base + 8, base), (240 - tw_base, base)], fill="#8a5a6a")
    for y in range(top + 8, base, 9):
        t = (y - top) / (base - top)
        half = tw_top + (tw_base - tw_top) * t
        d.line([(240 - half, y), (240 + half, y)], fill="#5a3048")
    d.rectangle([232, base - 22, 248, base], fill="#3a1e30")
    d.rectangle([236, 150, 244, 158], fill="#ffd27a")
    d.rectangle([236, 126, 244, 134], fill="#ffd27a")
    d.polygon([(222, top + 2), (240, top - 18), (258, top + 2)], fill="#4a2440")
    d.rectangle([222, top, 258, top + 4], fill="#5a3048")
    # little fence + flowers on the hill
    for x in range(20, W, 26):
        d.point((x, 214), fill="#ff8ad8")
        d.point((x + 9, 216), fill="#ffe27a")
    d.rectangle([0, 224, W, H], fill="#3a1e44")
    for y in range(224, H, 2):
        c = shade(hexc("#3a1e44"), -min(0.8, (y - 224) / 50.0))
        d.rectangle([0, y, W, y + 1], fill=c[:3])
    return img


def tractor() -> Image.Image:
    cv = Canvas(44, 32)
    red = Material("#d8352b", hi=0.3, sh=-0.3)
    cream = Material("#f2e6c8")
    tire = Material("#3a3640", hi=0.2, sh=-0.2)
    rim = Material("#e8c04e")
    # body
    cv.put(cv.rrect(14, 12, 40, 23, 2), red, shade_top=1, shade_bottom=2)
    cv.put(cv.rect(36, 14, 41, 21), Material("#b8c0cc"), shade_top=0, shade_bottom=0)
    cv.put_flat(cv.rect(37, 15, 40, 20) & cv.pixels([(37, 15), (39, 15), (37, 17), (39, 17), (37, 19), (39, 19)]), INK)
    # exhaust
    cv.put(cv.rect(33, 4, 34, 12), Material("#5a5a66"), shade_top=0, shade_bottom=0)
    # cab
    cv.put(cv.rect(6, 4, 20, 20), red, shade_top=1, shade_bottom=0)
    cv.put(cv.rect(9, 7, 18, 13), Material("#9fd8f0", hi=0.4, sh=0.0), outline=False, shade_top=0, shade_bottom=0)
    cv.put(cv.rect(4, 2, 22, 4), cream, shade_top=0, shade_bottom=1)
    # farmer's straw hat peeking
    cv.put(cv.ellipse(10, 9, 17, 12), Material("#e8c04e"), outline=False, shade_top=0, shade_bottom=0)
    cv.put(cv.rect(12, 7, 15, 9), Material("#e8c04e"), outline=False, shade_top=0, shade_bottom=0)
    # wheels
    cv.put(cv.ellipse(2, 13, 20, 30), tire, shade_top=1, shade_bottom=1)
    cv.put(cv.ellipse(7, 18, 15, 26), rim, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.ellipse(10, 21, 12, 23), INK)
    cv.put(cv.ellipse(30, 20, 40, 30), tire, shade_top=1, shade_bottom=1)
    cv.put(cv.ellipse(33, 23, 37, 27), rim, shade_top=0, shade_bottom=0)
    return cv.image()


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    made = {
        "barnyard_bg": barnyard_bg(),
        "hayloft_bg": hayloft_bg(),
        "pigpen_bg": pigpen_bg(),
        "windmill_bg": windmill_bg(),
    }
    for name, img in made.items():
        img.convert("RGBA").save(out / f"{name}.png")
    tractor().save(out / "tractor.png")
    print(f"stage backgrounds: {len(made)} + tractor")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        for name, img in made.items():
            img.resize((W * 2, H * 2), Image.Resampling.NEAREST).save(preview / f"{name}.png")
        t = tractor()
        t.resize((t.width * 6, t.height * 6), Image.Resampling.NEAREST).save(preview / "tractor.png")
