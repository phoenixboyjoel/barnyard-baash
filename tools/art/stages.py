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


# ---------------------------------------------------------------------------
# Stage pack 2: duck pond, county fair, tornado alley, crop circles, barn ball,
# plus their hazard sprites. Same rules as above: backgrounds have no ink,
# sprites do. All coordinates are 480x270 screen pixels.
# ---------------------------------------------------------------------------

def _c3(c) -> tuple:
    return rgb(c) if isinstance(c, str) else tuple(int(v) for v in c[:3])


def _mix(a, b, t: float) -> tuple:
    a, b = _c3(a), _c3(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _vband(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, stops: list, step: int = 8):
    """band_gradient limited to a box (x1/y1 exclusive), vectorised."""
    cols = np.array([_c3(s) for s in stops], dtype=float)
    n = len(cols) - 1
    steps = max(2, (y1 - y0) // step)
    pal = []
    for k in range(steps):
        t = k / (steps - 1) * n
        i = min(int(t), n - 1)
        f = t - i
        pal.append(cols[i] * (1 - f) + cols[i + 1] * f)
    pal = np.array(pal)
    ya, yb, xa, xb = max(0, y0), min(H, y1), max(0, x0), min(W, x1)
    if ya >= yb or xa >= xb:
        return
    ys = np.arange(ya, yb)[:, None]
    xs = np.arange(xa, xb)[None, :]
    t = (ys - y0) / max(1, y1 - y0 - 1) * (steps - 1)
    idx = np.clip(np.floor(t + BAYER[ys % 4, xs % 4] - 0.5 + 0.5), 0, steps - 1).astype(int)
    arr[ya:yb, xa:xb, :3] = pal[idx]
    arr[ya:yb, xa:xb, 3] = 255


def _mask(fn) -> np.ndarray:
    m = Image.new("L", (W, H), 0)
    fn(ImageDraw.Draw(m))
    return np.array(m) > 127


def _dither(img: Image.Image, mask: np.ndarray, col, level: float) -> Image.Image:
    """Paint col over the masked pixels where the Bayer threshold is below level."""
    a = np.array(img)
    yy, xx = np.indices(mask.shape)
    m = mask & (BAYER[yy % 4, xx % 4] < level)
    a[m, :3] = _c3(col)
    a[m, 3] = 255
    return to_img(a)


def _glaze(img: Image.Image, fn, col, alpha: int) -> Image.Image:
    """Translucent flat overlay drawn by fn (used for beams, nets, glows)."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov), _c3(col) + (alpha,))
    out = img.convert("RGBA")
    out.alpha_composite(ov)
    return out


def _ground(d: ImageDraw.ImageDraw, y: int, col: str, x0: int = 0, x1: int = W, fade: float = 50.0):
    for yy in range(y, H, 2):
        c = shade(hexc(col), -min(0.8, (yy - y) / fade))
        d.rectangle([x0, yy, x1 - 1, yy + 1], fill=c[:3])


def _mini_barn(d, x, base, w=30, h=18, red="#b8483c", roof="#7a3a34", trim="#f0e2c8"):
    d.rectangle([x, base - h, x + w, base], fill=red)
    d.polygon([(x - 3, base - h + 1), (x + w // 2, base - h - 12), (x + w + 3, base - h + 1)], fill=roof)
    d.polygon([(x + 1, base - h), (x + w // 2, base - h - 9), (x + w - 1, base - h)], fill=red)
    dx = x + w // 2
    d.rectangle([dx - 6, base - 11, dx + 6, base], fill=trim)
    d.rectangle([dx - 5, base - 10, dx + 5, base], fill=red)
    d.line([(dx - 5, base - 10), (dx + 5, base)], fill=trim)
    d.line([(dx + 5, base - 10), (dx - 5, base)], fill=trim)
    d.rectangle([dx - 2, base - h - 6, dx + 2, base - h - 2], fill=trim)


def _mini_silo(d, x, base, w=9, h=34, body="#b8c2cc", dark="#8e98a6"):
    d.rectangle([x, base - h, x + w, base], fill=body)
    d.rectangle([x + w - 2, base - h, x + w, base], fill=dark)
    d.ellipse([x, base - h - w // 2, x + w, base - h + w // 2], fill=dark)


def _post(d, x, y0, y1, w=4, col="#9a6a40", hi="#b8844e", dk="#6e4628"):
    d.rectangle([x, y0, x + w - 1, y1], fill=col)
    d.rectangle([x, y0, x, y1], fill=hi)
    d.rectangle([x + w - 1, y0, x + w - 1, y1], fill=dk)


def _reeds(d, x0, x1, y_base, y_top, seed, cattails=4, sway=1):
    rng = random.Random(seed)
    greens = ["#4e8a3a", "#62a046", "#3e7430", "#78b452"]
    xs = sorted(rng.uniform(x0, x1) for _ in range(int((x1 - x0) * 0.9)))
    tails = set(rng.sample(range(len(xs)), min(cattails, len(xs))))
    for i, x in enumerate(xs):
        top = y_top + rng.randint(0, 12)
        lean = rng.uniform(-3, 3) * sway
        col = greens[i % len(greens)]
        d.line([(x, y_base), (x + lean, top)], fill=col)
        if i in tails:
            tx, ty = x + lean, top
            d.line([(tx, ty - 3), (tx, ty - 9)], fill="#3e7430")
            d.rectangle([tx - 1, ty + 1, tx + 1, ty + 7], fill="#7a4a2a")
            d.point((tx - 1, ty + 2), fill="#9a6440")
            d.line([(tx, ty), (tx, ty - 2)], fill="#3e7430")
    # a few broad blades
    for _ in range((x1 - x0) // 5):
        x = rng.uniform(x0, x1)
        h = rng.randint(10, 18)
        c = rng.choice(greens)
        d.polygon([(x - 1, y_base), (x + 1, y_base), (x + rng.uniform(-4, 4), y_base - h)], fill=c)


def _oak(d, trunk_x, base, top, branch_y, branch_x0):
    bark, bark_hi, bark_dk = "#7a5030", "#9a6a40", "#553520"
    tw = 24
    # roots flare over the bank
    d.polygon([(trunk_x - 8, base), (trunk_x + 3, base - 14), (trunk_x + tw - 3, base - 14), (trunk_x + tw + 9, base)], fill=bark)
    d.rectangle([trunk_x, top, trunk_x + tw, base - 6], fill=bark)
    d.rectangle([trunk_x, top, trunk_x + 4, base - 6], fill=bark_hi)
    d.rectangle([trunk_x + tw - 5, top, trunk_x + tw, base - 2], fill=bark_dk)
    for (bx, by, bl) in [(8, 20, 14), (14, 46, 10), (9, 78, 12), (16, 100, 8)]:
        d.line([(trunk_x + bx, top + by), (trunk_x + bx, top + by + bl)], fill=bark_dk)
    d.ellipse([trunk_x + 9, top + 58, trunk_x + 15, top + 66], fill=bark_dk)
    d.ellipse([trunk_x + 10, top + 59, trunk_x + 14, top + 64], fill="#3a2414")
    # the branch the platform rests on, tapering and drooping a touch
    for x in range(branch_x0, trunk_x + 6):
        t = (x - branch_x0) / max(1, trunk_x - branch_x0)
        thick = int(7 + 9 * t)
        sag = int(2 * math.sin(t * math.pi))
        y0 = branch_y + 2 + sag
        d.line([(x, y0), (x, y0 + thick)], fill=bark)
        d.point((x, y0 + thick), fill=bark_dk)
        d.point((x, y0 + thick - 1), fill=bark_dk)
    # branch meets the trunk with a crook
    d.polygon([(trunk_x - 4, branch_y + 18), (trunk_x + 2, branch_y + 30), (trunk_x + 4, branch_y + 8)], fill=bark)
    for (kx, kl) in [(branch_x0 + 18, 10), (branch_x0 + 44, 12), (branch_x0 + 64, 7)]:
        d.line([(kx, branch_y + 10), (kx + kl, branch_y + 10)], fill=bark_dk)


def _leaf_blob(d, cx, cy, r, cols):
    dk, mid, lt = cols
    d.ellipse([cx - r, cy - r + 2, cx + r, cy + r + 2], fill=dk)
    d.ellipse([cx - r, cy - r, cx + r, cy + r - 2], fill=mid)
    d.ellipse([cx - r * 0.7 - 2, cy - r, cx + r * 0.3, cy - r * 0.2], fill=lt)


def duckpond_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 214, ["#58b2ee", "#84caf4", "#c4ebfa", "#ecfaf4"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    d.ellipse([196, 14, 230, 48], fill="#fff6c8")
    d.ellipse([201, 19, 225, 43], fill="#ffe46a")
    d.ellipse([205, 23, 213, 31], fill="#fff2a0")
    for (x, y, s) in [(40, 30, 1), (126, 60, 1), (282, 22, 1), (324, 70, 1), (24, 100, 1)]:
        cloud(d, x, y, s)
    arr = np.array(img)
    hills(arr, 186, 12, "#a6d88c", 31, 0.8, "#bfe6a4")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # distant farm on the far hill
    _mini_barn(d, 48, 190, 30, 18)
    _mini_silo(d, 84, 190, 9, 34)
    tree(d, 40, 190, 0.45, "#6aac52", "#86c468")
    tree(d, 104, 191, 0.35, "#6aac52", "#86c468")
    tree(d, 392, 190, 0.45, "#6aac52", "#86c468")
    arr = np.array(img)
    hills(arr, 204, 5, "#8ccb72", 33, 1.6, "#a0d886")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # far half of the pond, seen in perspective behind the near banks
    pond = _mask(lambda m: m.ellipse([104, 201, 376, 245], fill=255))
    pond[:201] = False
    pond[222:] = False
    a = np.array(img)
    tmp = a.copy()
    _vband(tmp, 104, 201, 376, 222, ["#bfe6ee", "#8cccdc", "#5eaac0"], step=4)
    a[pond] = tmp[pond]
    shore = _mask(lambda m: m.ellipse([101, 199, 379, 247], fill=255)) & ~pond
    shore[222:] = False
    a[shore, :3] = rgb("#b89a64")
    img = to_img(a)
    d = ImageDraw.Draw(img)
    for (x, y, l) in [(132, 207, 10), (176, 204, 6), (214, 210, 14), (266, 206, 8), (300, 213, 12), (344, 208, 7), (188, 216, 9), (246, 218, 16)]:
        d.line([(x, y), (x + l, y)], fill="#e8f8fa")
    # little duck house on stilts, out on the far water
    hx, hy = 284, 186
    for sx in (hx + 2, hx + 16):
        d.line([(sx, hy + 10), (sx, 209)], fill="#7a5030")
    d.line([(hx + 2, 204), (hx + 16, 198)], fill="#7a5030")
    d.line([(hx + 18, hy + 12), (hx + 30, 208)], fill="#9a6a40", width=2)
    for k in range(4):
        d.point((hx + 21 + k * 2, hy + 14 + k * 5), fill="#6e4628")
    d.rectangle([hx, hy, hx + 18, hy + 10], fill="#f0e2c0")
    d.rectangle([hx + 14, hy, hx + 18, hy + 10], fill="#d8c8a2")
    d.polygon([(hx - 3, hy + 1), (hx + 9, hy - 9), (hx + 21, hy + 1)], fill="#c0463a")
    d.line([(hx - 3, hy + 1), (hx + 9, hy - 9)], fill="#d8584a")
    d.ellipse([hx + 5, hy + 3, hx + 11, hy + 10], fill="#3a2a2a")
    d.rectangle([hx + 5, hy + 7, hx + 11, hy + 10], fill="#3a2a2a")
    d.line([(hx + 1, 210), (hx + 17, 210)], fill="#a6d4de")
    d.line([(hx + 4, 212), (hx + 14, 212)], fill="#a6d4de")
    # two far ducks paddling
    for (fx, fy) in [(170, 211), (182, 214)]:
        d.rectangle([fx, fy, fx + 4, fy + 1], fill="#ffffff")
        d.rectangle([fx + 3, fy - 2, fx + 4, fy - 1], fill="#ffffff")
        d.point((fx + 5, fy - 1), fill="#f08a24")
        d.line([(fx - 1, fy + 2), (fx + 5, fy + 2)], fill="#9ad0dc")
    for (lx, ly, lw) in [(222, 206, 7), (238, 211, 5), (316, 212, 6)]:
        d.ellipse([lx, ly, lx + lw, ly + 2], fill="#5ea44a")
        d.point((lx + lw // 2, ly), fill="#ff9ac8")
    # near meadow and the bank earth that runs off both screen edges
    _ground(d, 214, "#5e9e44", 0, 150, 56)
    _ground(d, 214, "#5e9e44", 330, W, 56)
    rng = random.Random(41)
    for _ in range(46):
        x = rng.choice([rng.randint(0, 100), rng.randint(380, 479)])
        y = rng.randint(205, 212)
        d.point((x, y), fill=rng.choice(["#ffffff", "#ffe46a", "#ff9ac8"]))
    # underwater: murky green with light shafts, weeds and pebbles
    a = np.array(img)
    _vband(a, 150, 222, 330, 262, ["#6c9c5e", "#4c7c4c", "#335a40", "#284834"], step=6)
    _vband(a, 150, 262, 330, H, ["#5a4430", "#3e2c1e"], step=3)
    img = to_img(a)
    shafts = _mask(lambda m: [m.polygon([(x, 222), (x + 10, 222), (x - 14, 262), (x - 22, 262)], fill=255) for x in (186, 238, 290)])
    shafts[:, :150] = False
    shafts[:, 330:] = False
    shafts[:223] = False
    shafts[258:] = False
    img = _dither(img, shafts, "#7aac68", 0.35)
    d = ImageDraw.Draw(img)
    d.line([(150, 222), (329, 222)], fill="#9cc8a8")
    # mud floor bumps
    rng = random.Random(7)
    for x in range(150, 330, 7):
        r = rng.randint(3, 6)
        d.ellipse([x, 259, x + r * 2, 262 + r], fill="#5a4430")
    # pebbles
    for _ in range(26):
        px = rng.randint(152, 326)
        pw = rng.randint(2, 5)
        c = rng.choice(["#8a8a80", "#a09a88", "#6e6a62", "#9a8060"])
        d.ellipse([px, 259 - pw // 2, px + pw, 261], fill=c)
        d.point((px + 1, 259 - pw // 2 + 1), fill=_mix(c, "#ffffff", 0.35))
    # weeds swaying up from the mud, kept to the pond edges
    for (wx, wh, seed) in [(158, 26, 1), (166, 18, 2), (174, 30, 3), (206, 12, 4), (272, 14, 5), (304, 28, 6), (312, 20, 7), (322, 32, 8)]:
        r2 = random.Random(seed)
        ph = r2.uniform(0, 6)
        pts = [(wx + 2 * math.sin(ph + k * 0.5), 262 - k) for k in range(wh)]
        d.line(pts, fill="#5e9e44", width=2)
        d.line([(p[0] + 1, p[1]) for p in pts[::2]], fill="#7cbc5a")
    # an old boot and a tin can, because ponds
    d.polygon([(248, 252), (254, 252), (254, 258), (262, 258), (262, 262), (248, 262)], fill="#4a3a30")
    d.line([(248, 252), (254, 252)], fill="#6a5646")
    d.rectangle([226, 256, 231, 261], fill="#8a9098")
    d.line([(226, 256), (231, 256)], fill="#b8c0c8")
    for (bx, by) in [(214, 244), (216, 236), (213, 229)]:
        d.ellipse([bx, by, bx + 2, by + 2], fill="#9cc8a8")
    # dock: stringer, posts into the water, X brace, life ring
    wood, wood_hi, wood_dk = "#9a6a40", "#b8844e", "#6e4628"
    d.rectangle([104, 196, 195, 199], fill=wood_dk)
    for px in (106, 142, 164, 188):
        foot = 214 if px < 150 else 262
        _post(d, px, 196, foot, 4, wood, wood_hi, wood_dk)
        if px > 150:
            d.rectangle([px, 224, px + 3, foot], fill="#5a6a3a")
            d.rectangle([px, 224, px, foot], fill="#6e7e48")
    d.line([(168, 201), (187, 219)], fill=wood_dk, width=2)
    d.line([(187, 201), (168, 219)], fill=wood, width=2)
    d.line([(110, 202), (141, 212)], fill=wood_dk, width=2)
    d.ellipse([189, 202, 199, 212], fill="#e84a3a")
    d.ellipse([192, 205, 196, 209], fill=rgb("#9a6a40"))
    for (rx, ry) in [(189, 206), (198, 206), (193, 202), (193, 211)]:
        d.rectangle([rx, ry, rx + 1, ry + 1], fill="#ffffff")
    # reeds and cattails at both pond edges
    _reeds(d, 134, 162, 224, 192, 11, 4)
    _reeds(d, 318, 344, 224, 190, 12, 5)
    # big oak: trunk rises at x 420..444, branch reaches left to x 340
    _oak(d, 420, 214, 96, 150, 336)
    leaf = ("#3a7c36", "#4e9a40", "#6cb850")
    for (cx, cy, r) in [(470, 70, 26), (438, 50, 28), (402, 64, 24), (372, 88, 18), (452, 100, 22), (410, 96, 20), (478, 112, 16), (430, 118, 14), (384, 110, 12)]:
        _leaf_blob(d, cx, cy, r, leaf)
    for (cx, cy) in [(424, 40), (452, 58), (396, 60), (470, 92), (416, 88)]:
        d.point((cx, cy), fill="#94d472")
        d.point((cx + 1, cy + 1), fill="#94d472")
    # a leafy tuft at the tip of the branch and a tire swing off to the right
    _leaf_blob(d, 334, 160, 7, leaf)
    _leaf_blob(d, 346, 166, 5, leaf)
    d.line([(462, 120), (458, 178)], fill="#d8c8a0")
    d.line([(466, 120), (470, 178)], fill="#d8c8a0")
    d.ellipse([452, 176, 476, 190], outline="#3a3640", width=4)
    d.arc([453, 177, 475, 189], 200, 300, fill="#5a5660")
    # a little "no swimming (for ducks, fine)" sign by the left edge
    d.rectangle([22, 186, 24, 214], fill="#7a5030")
    d.rectangle([12, 178, 34, 192], fill="#e8d8b0")
    d.rectangle([12, 192, 34, 193], fill="#b8a888")
    d.ellipse([16, 183, 24, 189], fill="#ffffff")
    d.ellipse([21, 180, 26, 185], fill="#ffffff")
    d.point((27, 182), fill="#f08a24")
    d.point((23, 182), fill="#28202a")
    d.line([(15, 181), (31, 190)], fill="#d8453b", width=1)
    return img


def _string_lights(d, x0, y0, x1, y1, sag, cols, gap=6, wire="#3a2444"):
    pts = []
    n = max(2, int(abs(x1 - x0)))
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
    d.line(pts, fill=wire)
    for k, i in enumerate(range(gap // 2, n, gap)):
        x, y = pts[i]
        c = cols[k % len(cols)]
        d.rectangle([x, y + 1, x + 1, y + 2], fill=c)


def _balloon(d, x, y, col):
    d.line([(x + 3, y + 9), (x + 2, y + 13), (x + 4, y + 17), (x + 3, y + 21)], fill="#e8d8e8")
    d.ellipse([x, y, x + 7, y + 9], fill=_mix(col, "#2a1a3a", 0.25))
    d.ellipse([x, y, x + 6, y + 8], fill=col)
    d.point((x + 2, y + 2), fill="#ffffff")
    d.point((x + 3, y + 10), fill=col)


def _tent(d, x, base, w, h, c1, c2, flag):
    cx = x + w // 2
    peak = base - h
    eave = base - h * 0.45
    # striped roof cone
    for i in range(0, w, 6):
        col = c1 if (i // 6) % 2 == 0 else c2
        d.polygon([(cx, peak), (x + i, eave), (x + min(w, i + 6), eave)], fill=col)
    for i in range(0, w, 6):
        col = c1 if (i // 6) % 2 == 0 else c2
        d.pieslice([x + i, eave - 3, x + i + 6, eave + 3], 0, 180, fill=col)
    # walls
    d.rectangle([x + 2, eave + 2, x + w - 2, base], fill=_mix(c2, "#3a2050", 0.35))
    for i in range(x + 2, x + w - 2, 6):
        d.line([(i, eave + 3), (i, base)], fill=_mix(c2, "#3a2050", 0.5))
    d.polygon([(cx - 5, base), (cx, eave + 6), (cx + 5, base)], fill="#2a1830")
    d.line([(cx, peak), (cx, peak - 7)], fill="#3a2444")
    d.polygon([(cx + 1, peak - 7), (cx + 6, peak - 5), (cx + 1, peak - 3)], fill=flag)


def _ferris_wheel(d, cx, cy, r, base, sil="#4a2c62", lights=("#ffe27a", "#ff8ad8", "#8af0ff")):
    for dx in (-30, 30):
        d.line([(cx, cy), (cx + dx, base)], fill=sil, width=3)
    d.line([(cx - 22, base - 20), (cx + 22, base - 20)], fill=sil, width=2)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=sil, width=3)
    d.ellipse([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], outline=sil, width=1)
    for k in range(12):
        a = k * math.pi / 6
        d.line([(cx, cy), (cx + math.cos(a) * r, cy + math.sin(a) * r)], fill=sil)
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=sil)
    for k in range(12):
        a = k * math.pi / 6 + 0.26
        gx, gy = cx + math.cos(a) * r, cy + math.sin(a) * r
        d.line([(gx, gy), (gx, gy + 3)], fill=sil)
        d.rounded_rectangle([gx - 4, gy + 3, gx + 4, gy + 9], radius=2, fill=sil)
        d.point((gx - 1, gy + 5), fill="#ffc878")
        d.point((gx + 1, gy + 5), fill="#ffc878")
    for k in range(24):
        a = k * math.pi / 12
        lx, ly = cx + math.cos(a) * (r - 1), cy + math.sin(a) * (r - 1)
        d.point((lx, ly), fill=lights[k % len(lights)])


def _stall(d, x0, x1, y, stripe_a, stripe_b, panel, seed):
    w = x1 - x0
    # back wall + shelves of prizes
    d.rectangle([x0 + 3, y + 10, x1 - 4, 222], fill="#4a2a44")
    d.rectangle([x0 + 3, y + 10, x1 - 4, y + 13], fill="#3a2038")
    rng = random.Random(seed)
    for sy in (y + 28, y + 42):
        d.rectangle([x0 + 5, sy, x1 - 6, sy + 1], fill="#8a5a4a")
        x = x0 + 8
        while x < x1 - 12:
            c = rng.choice(["#f0a0c8", "#ffe27a", "#8ad0ff", "#b8f08a", "#ffb070", "#d8b0ff"])
            kind = rng.randint(0, 2)
            if kind == 0:  # teddy
                d.ellipse([x, sy - 7, x + 6, sy], fill=c)
                d.ellipse([x + 1, sy - 11, x + 5, sy - 6], fill=c)
                d.point((x + 1, sy - 11), fill=c)
                d.point((x + 5, sy - 11), fill=c)
            elif kind == 1:  # duckie
                d.ellipse([x, sy - 5, x + 7, sy], fill=c)
                d.ellipse([x + 4, sy - 9, x + 8, sy - 4], fill=c)
                d.point((x + 9, sy - 6), fill="#f08a24")
            else:  # star
                d.polygon([(x + 3, sy - 10), (x + 5, sy - 5), (x + 7, sy - 4), (x + 5, sy - 2), (x + 6, sy), (x + 3, sy - 2), (x, sy), (x + 1, sy - 2), (x - 1, sy - 4), (x + 1, sy - 5)], fill=c)
            x += rng.randint(9, 12)
    # corner posts
    for px in (x0, x1 - 4):
        d.rectangle([px, y + 6, px + 3, 222], fill="#f4e6d0")
        d.rectangle([px + 3, y + 6, px + 3, 222], fill="#c8b0a0")
        for yy in range(y + 8, 222, 6):
            d.line([(px, yy), (px + 3, yy + 2)], fill=stripe_a)
    # counter
    ct = 196
    d.rectangle([x0 + 1, ct, x1 - 2, 222], fill=panel)
    d.rectangle([x0 + 1, ct, x1 - 2, ct + 2], fill=_mix(panel, "#ffffff", 0.45))
    d.rectangle([x0 + 1, ct + 3, x1 - 2, ct + 3], fill=_mix(panel, "#2a1030", 0.4))
    for sx in range(x0 + 6, x1 - 4, 12):
        d.polygon([(sx + 3, ct + 7), (sx + 4, ct + 10), (sx + 7, ct + 10), (sx + 5, ct + 12), (sx + 6, ct + 15), (sx + 3, ct + 13), (sx, ct + 15), (sx + 1, ct + 12), (sx - 1, ct + 10), (sx + 2, ct + 10)], fill=_mix(panel, "#fff6d0", 0.6))
    # striped awning hanging under the roof platform, scalloped edge
    for i, sx in enumerate(range(x0, x1, 6)):
        col = stripe_a if i % 2 == 0 else stripe_b
        ex = min(x1 - 1, sx + 5)
        d.rectangle([sx, y, ex, y + 9], fill=col)
        d.pieslice([sx, y + 6, ex, y + 13], 0, 180, fill=col)
    d.rectangle([x0, y, x1 - 1, y + 1], fill=_mix(stripe_a, "#2a1030", 0.4))
    # a few bulbs under the awning
    for bx in range(x0 + 5, x1 - 3, 8):
        d.point((bx, y + 16), fill="#ffe27a")


def _bouncy_castle(d, x0, x1, top, base):
    red, red_hi, red_dk = "#e8403c", "#ff7a66", "#a82a36"
    blue, blue_hi, blue_dk = "#3a8ae8", "#6ab4ff", "#2a5ab0"
    yel, yel_hi, yel_dk = "#ffd23e", "#fff08a", "#d09a2a"
    # main wall with puffy vertical tubes
    d.rectangle([x0 + 2, top + 4, x1 - 2, base], fill=blue)
    for tx in range(x0 + 6, x1 - 4, 10):
        d.rectangle([tx, top + 8, tx + 5, base - 8], fill=blue_hi)
        d.rectangle([tx + 5, top + 8, tx + 6, base - 8], fill=blue_dk)
    # yellow rim under the top platform
    d.rounded_rectangle([x0, top + 3, x1, top + 12], radius=4, fill=yel)
    d.line([(x0 + 3, top + 5), (x1 - 3, top + 5)], fill=yel_hi)
    d.line([(x0 + 3, top + 11), (x1 - 3, top + 11)], fill=yel_dk)
    # arched doorway with a mesh window either side
    cx = (x0 + x1) // 2
    d.rectangle([cx - 13, top + 22, cx + 13, base - 8], fill="#28204a")
    d.pieslice([cx - 13, top + 14, cx + 13, top + 32], 180, 360, fill="#28204a")
    d.arc([cx - 15, top + 12, cx + 15, top + 34], 180, 360, fill=red, width=3)
    d.rectangle([cx - 15, top + 22, cx - 13, base - 8], fill=red)
    d.rectangle([cx + 13, top + 22, cx + 15, base - 8], fill=red)
    d.rectangle([cx - 11, base - 14, cx + 11, base - 8], fill="#e05a9a")
    for wx in (x0 + 12, x1 - 24):
        d.rounded_rectangle([wx, top + 18, wx + 12, top + 28], radius=3, fill="#28204a")
        for k in range(wx + 2, wx + 12, 3):
            d.line([(k, top + 19), (k, top + 27)], fill="#4a4a7a")
        d.line([(wx + 1, top + 23), (wx + 11, top + 23)], fill="#4a4a7a")
    # fat red floor tube
    d.rounded_rectangle([x0 - 4, base - 9, x1 + 4, base], radius=4, fill=red)
    d.line([(x0 - 1, base - 7), (x1 + 1, base - 7)], fill=red_hi)
    d.line([(x0, base - 1), (x1, base - 1)], fill=red_dk)
    # corner turrets poking up past the roof, domes and pennants
    for tx in (x0 - 10, x1 - 2):
        d.rectangle([tx, top - 18, tx + 11, base - 8], fill=red)
        d.rectangle([tx + 1, top - 18, tx + 3, base - 8], fill=red_hi)
        d.rectangle([tx + 9, top - 18, tx + 11, base - 8], fill=red_dk)
        for yy in range(top - 12, base - 10, 8):
            d.line([(tx, yy), (tx + 11, yy)], fill=red_dk)
        d.ellipse([tx - 1, top - 26, tx + 12, top - 12], fill=yel)
        d.ellipse([tx + 2, top - 24, tx + 6, top - 19], fill=yel_hi)
        d.line([(tx + 5, top - 26), (tx + 5, top - 34)], fill="#3a2444")
        d.polygon([(tx + 6, top - 34), (tx + 12, top - 31), (tx + 6, top - 28)], fill=blue_hi)
    # the blower, humming away
    d.rectangle([x1 + 12, base - 9, x1 + 22, base], fill="#8a8a9a")
    d.rectangle([x1 + 12, base - 9, x1 + 22, base - 8], fill="#b0b0c0")
    d.ellipse([x1 + 14, base - 7, x1 + 20, base - 1], fill="#5a5a6a")
    d.line([(x1 + 4, base - 4), (x1 + 12, base - 4)], fill="#e8403c", width=3)


def fair_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 214, ["#2a2260", "#553282", "#944488", "#d85a7a", "#f8905c", "#ffc878"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    rng = random.Random(15)
    for _ in range(40):
        x, y = rng.randint(0, W - 1), rng.randint(0, 46)
        d.point((x, y), fill=rng.choice(["#f0d8ff", "#ffffff", "#c8b8ff"]))
    d.ellipse([388, 18, 400, 30], fill="#fff4d8")
    d.ellipse([392, 16, 404, 28], fill=rgb("#2e2462"))
    arr = np.array(img)
    hills(arr, 200, 10, "#6a3a78", 51, 0.8, "#7a4a86")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # Ferris wheel silhouette on the far left, a big top on the far right
    _ferris_wheel(d, 64, 96, 54, 214)
    _tent(d, 408, 214, 84, 74, "#c8485a", "#f0d8c0", "#ffe27a")
    # the fairground itself, trampled grass going dark at dusk
    a = np.array(img)
    _vband(a, 0, 206, W, 222, ["#5a5a5a", "#4e5a48"], step=4)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 206, W, 207], fill="#6a6456")
    _tent(d, 140, 212, 48, 42, "#3a9ad0", "#f0e0c8", "#ff8ad8")
    _tent(d, 294, 212, 44, 38, "#e8a03c", "#f4e4c8", "#8af0ff")
    lights = ["#ffe27a", "#ff8ad8", "#8af0ff", "#ffffff"]
    _string_lights(d, 0, 58, 64, 44, 10, lights)
    _string_lights(d, 64, 44, 236, 88, 28, lights)
    _string_lights(d, 244, 88, 480, 92, 24, lights)
    _string_lights(d, 422, 150, 450, 133, 5, lights)
    for (bx, by, c) in [(160, 40, "#ff5a5a"), (172, 30, "#ffe04a"), (330, 24, "#5ab4ff"), (338, 44, "#b0ff7a"), (452, 70, "#ff8ad8")]:
        _balloon(d, bx, by, c)
    # prize wheel stand: candy-striped post under the wheel, pointer on top
    for yy in range(28, 177):
        c = "#f4e6d0" if ((yy // 3) % 2) else "#e8483c"
        d.rectangle([238, yy, 241, yy], fill=c)
    d.rectangle([241, 28, 241, 176], fill="#b8a0a0")
    d.rectangle([234, 26, 245, 29], fill="#ffd23e")
    d.polygon([(235, 30), (244, 30), (240, 41)], fill="#e8403c")
    d.line([(236, 31), (240, 39)], fill="#ff7a66")
    d.rectangle([228, 80, 251, 83], fill="#ffd23e")
    d.rectangle([228, 83, 251, 83], fill="#c89a2a")
    # prize stalls under the two awning roofs
    _stall(d, 64, 136, 150, "#e8403c", "#fff0d8", "#e8a03c", 3)
    _stall(d, 344, 416, 150, "#3a8ae8", "#fff0d8", "#b85ad0", 4)
    # the bouncy castle (its top is the one-way platform at y 176)
    _bouncy_castle(d, 196, 284, 176, 222)
    _ground(d, 222, "#5a4a42", 0, W, 46)
    return img


def _storm_clouds(d, y, seed, dark, mid, rim, rmin=14, rmax=26, step=22):
    rng = random.Random(seed)
    blobs = []
    x = -20
    while x < W + 20:
        r = rng.randint(rmin, rmax)
        blobs.append((x, y + rng.randint(-6, 8), r))
        x += step + rng.randint(-4, 6)
    for (cx, cy, r) in blobs:
        d.ellipse([cx - r, cy - r + 3, cx + r, cy + r + 3], fill=rim)
    for (cx, cy, r) in blobs:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=mid)
    for (cx, cy, r) in blobs:
        d.ellipse([cx - r + 4, cy - r - 2, cx + r - 6, cy + r - 8], fill=dark)


def _bolt(d, pts, core="#fbfbe0", glow="#b8d4ff"):
    for dx, dy in ((-1, 0), (1, 0), (0, -1)):
        d.line([(x + dx, y + dy) for (x, y) in pts], fill=glow)
    d.line(pts, fill=core)


def _cow_sil(d, x, y, col, flip=False):
    s = -1 if flip else 1
    d.rounded_rectangle([x, y, x + 12, y + 6], radius=2, fill=col)
    d.rectangle([x + (11 if s > 0 else -4), y - 2, x + (15 if s > 0 else 0), y + 3], fill=col)
    d.point((x + (12 if s > 0 else -2), y - 3), fill=col)
    for lx, ly in [(1, 7), (4, 8), (8, 7), (11, 8)]:
        d.line([(x + lx, y + 6), (x + lx + (1 if lx % 2 else -1), y + ly + 2)], fill=col)
    d.line([(x - (1 if s > 0 else -13), y + 1), (x - (4 if s > 0 else -16), y - 2)], fill=col)


def _chicken_sil(d, x, y, col):
    d.ellipse([x, y, x + 7, y + 5], fill=col)
    d.ellipse([x + 5, y - 3, x + 9, y + 1], fill=col)
    d.point((x + 10, y - 1), fill=col)
    d.point((x + 6, y - 4), fill=col)
    d.polygon([(x, y + 1), (x - 3, y - 2), (x + 1, y + 3)], fill=col)
    d.line([(x + 2, y - 1), (x - 2, y - 5)], fill=col)
    d.line([(x + 3, y + 5), (x + 2, y + 8)], fill=col)
    d.line([(x + 5, y + 5), (x + 6, y + 8)], fill=col)


def tornado_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 224, ["#28342e", "#3c4c42", "#586a56", "#7c8c6a", "#a8ae80"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # far-off funnel, touching down past the right fence
    fx, ftop, fbot = 452, 60, 204
    for yy in range(ftop, fbot):
        t = (yy - ftop) / (fbot - ftop)
        half = 22 * (1 - t) ** 1.6 + 2
        wob = 5 * math.sin(t * 5.0) * t
        d.line([(fx - half + wob, yy), (fx + half + wob, yy)], fill="#56645a")
        if yy % 7 == 0:
            d.line([(fx - half + wob, yy), (fx + half * 0.3 + wob, yy + 1)], fill="#6a7868")
    d.ellipse([fx - 16, 196, fx + 18, 208], fill="#6e7462")
    # rolling cloud deck
    _storm_clouds(d, 18, 61, "#1c2622", "#2c3832", "#46564c", 18, 30, 26)
    _storm_clouds(d, 44, 62, "#26322c", "#34423a", "#52625a", 12, 20, 22)
    # lightning bolt with a lit patch of cloud where it leaves
    for (cx, cy, r, c) in [(134, 50, 10, "#4e5e56"), (160, 48, 11, "#4e5e56"), (146, 44, 12, "#5a6a62"), (140, 52, 8, "#6a7a70"), (154, 52, 8, "#6a7a70"), (148, 54, 6, "#8a9a8e")]:
        d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=c)
    _bolt(d, [(148, 54), (140, 80), (152, 86), (136, 124), (148, 128), (130, 170), (140, 172), (128, 204)])
    _bolt(d, [(140, 80), (126, 96), (130, 104)], core="#e8f0ff")
    _bolt(d, [(136, 124), (156, 140)], core="#e8f0ff")
    # rain, sparse and slanted
    rng = random.Random(64)
    for _ in range(90):
        x, y = rng.randint(0, W), rng.randint(60, 214)
        c = _mix(img.getpixel((min(W - 1, x), y))[:3], "#c8d4c8", 0.35)
        d.line([(x, y), (x - 3, y + 6)], fill=c)
    arr = np.array(img)
    hills(arr, 204, 10, "#3e4c38", 71, 0.9, "#4a5a42")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # a lone farmhouse, lights on, shutters banging
    hx, hb = 18, 206
    d.rectangle([hx, hb - 16, hx + 26, hb], fill="#50584c")
    d.polygon([(hx - 3, hb - 15), (hx + 13, hb - 27), (hx + 29, hb - 15)], fill="#3a4036")
    d.rectangle([hx + 5, hb - 11, hx + 9, hb - 7], fill="#ffd27a")
    d.rectangle([hx + 17, hb - 11, hx + 21, hb - 7], fill="#ffd27a")
    d.rectangle([hx + 22, hb - 12, hx + 24, hb - 6], fill="#3a4036")
    # wind-bent trees on the horizon
    for (tx, tb, sc) in [(96, 204, 1.0), (344, 202, 0.8), (130, 206, 0.6)]:
        d.line([(tx, tb), (tx + 3 * sc, tb - 10 * sc), (tx + 8 * sc, tb - 16 * sc)], fill="#2e3a2c", width=2)
        for (ox, oy, r) in [(8, -18, 7), (14, -16, 6), (4, -20, 5), (18, -14, 4)]:
            d.ellipse([tx + ox * sc - r * sc, tb + oy * sc - r * sc, tx + ox * sc + r * sc, tb + oy * sc + r * sc], fill="#34442e")
    # flattened corn, all leaning the same way
    a = np.array(img)
    _vband(a, 0, 208, W, 224, ["#6a6a3a", "#5a5a34"], step=4)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    rng = random.Random(72)
    for x in range(-4, W, 5):
        h = rng.randint(4, 9)
        d.line([(x, 222), (x + h, 222 - h * 0.6)], fill="#8a8448")
        d.point((x + h, 222 - h * 0.6), fill="#b0a458")
    # debris in the wind: a cow, a fence plank, a chicken, a bucket
    sil = "#1e2824"
    _cow_sil(d, 336, 70, sil)
    d.polygon([(64, 96), (86, 86), (88, 89), (66, 99)], fill=sil)
    d.point((70, 95), fill="#3a4640")
    d.point((82, 90), fill="#3a4640")
    _chicken_sil(d, 212, 96, sil)
    d.polygon([(404, 118), (411, 116), (410, 124), (405, 125)], fill=sil)
    d.line([(403, 117), (408, 112), (412, 116)], fill=sil)
    for (px, py) in [(354, 80), (322, 84), (96, 92), (228, 102), (420, 130), (180, 60)]:
        d.point((px, py), fill=sil)
        d.point((px + 1, py - 1), fill=sil)
    # the shed: flat roof is the platform at y 150, body down to the ground
    x0, x1, top, base = 176, 304, 150, 224
    board, board_dk, board_hi = "#6a7066", "#565c54", "#7e847a"
    d.rectangle([x0 + 2, top, x1 - 3, base], fill=board)
    for x in range(x0 + 2, x1 - 2, 8):
        d.line([(x, top + 6), (x, base)], fill=board_dk)
        d.point((x + 3, top + 12 + (x * 7) % 40), fill=board_hi)
        d.point((x + 5, top + 30 + (x * 13) % 30), fill=board_dk)
    d.rectangle([x0 + 2, top, x0 + 4, base], fill=board_hi)
    d.rectangle([x1 - 5, top, x1 - 3, base], fill="#4a5048")
    d.rectangle([x0, top, x1 - 1, top + 10], fill="#3c3e3a")
    d.rectangle([x0, top + 10, x1 - 1, top + 11], fill="#2e302c")
    # boarded-up window
    d.rectangle([186, 168, 204, 184], fill="#2a2e2a")
    d.rectangle([188, 170, 202, 182], fill="#3a4a4a")
    d.line([(186, 170), (204, 182)], fill="#a08a64", width=2)
    d.line([(186, 182), (204, 170)], fill="#8a7654", width=2)
    # big sliding doors with Z-braces
    for (dx0, dx1) in [(214, 239), (241, 266)]:
        d.rectangle([dx0, 174, dx1, base], fill="#4e544c")
        d.rectangle([dx0, 174, dx1, 175], fill="#7e847a")
        d.line([(dx0 + 1, 176), (dx1 - 1, 176)], fill="#6e7468", width=2)
        d.line([(dx0 + 1, 222), (dx1 - 1, 222)], fill="#6e7468", width=2)
        d.line([(dx0 + 2, 221), (dx1 - 2, 177)], fill="#6e7468", width=2)
    d.rectangle([212, 170, 268, 171], fill="#2e302c")
    d.point((238, 200), fill="#c8b070")
    d.point((243, 200), fill="#c8b070")
    # a lantern and a horseshoe for luck
    d.line([(280, 162), (280, 170)], fill="#2e302c")
    d.rectangle([277, 170, 283, 178], fill="#2e302c")
    d.rectangle([278, 172, 282, 177], fill="#ffd27a")
    d.arc([284, 180, 292, 190], 180, 360, fill="#b8b8c0", width=2)
    d.line([(284, 185), (284, 188)], fill="#b8b8c0")
    d.line([(291, 185), (291, 188)], fill="#b8b8c0")
    # rain barrel by the door
    d.rounded_rectangle([306, 204, 320, 224], radius=2, fill="#5a4630")
    d.line([(306, 208), (320, 208)], fill="#3a3a3a")
    d.line([(306, 219), (320, 219)], fill="#3a3a3a")
    d.line([(308, 205), (308, 222)], fill="#6e5a3c")
    # fence posts under the two fence-top platforms
    post, post_hi, post_dk = "#b0a68c", "#c8bea2", "#7e7460"
    for (fx0, fx1) in [(56, 120), (360, 424)]:
        for px in (fx0, (fx0 + fx1) // 2 - 2, fx1 - 4):
            _post(d, px, 178, 224, 4, post, post_hi, post_dk)
        rx1 = fx1 - 1 if fx0 < 240 else (fx0 + fx1) // 2 + 2
        d.rectangle([fx0, 198, rx1, 200], fill=post)
        d.rectangle([fx0, 200, rx1, 200], fill=post_dk)
    # one rail on the right fence has come loose and hangs
    d.line([(396, 200), (418, 214)], fill=post, width=3)
    d.line([(396, 202), (418, 216)], fill=post_dk)
    _ground(d, 224, "#4a4232", 0, W, 46)
    return img


def cropcircle_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 222, ["#080c26", "#121a44", "#1e2a62", "#2e3e78", "#44548a"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    rng = random.Random(81)
    for _ in range(150):
        x, y = rng.randint(0, W - 1), rng.randint(0, 170)
        d.point((x, y), fill=rng.choice(["#ffffff", "#c8d0ff", "#f0e8c0", "#8890c8", "#8890c8"]))
    for (sx, sy) in [(40, 30), (190, 18), (300, 60), (120, 100), (452, 110), (262, 26)]:
        d.point((sx, sy), fill="#ffffff")
        for (ox, oy) in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            d.point((sx + ox, sy + oy), fill="#a8b4f0")
    # big moon with a soft dithered halo
    mx, my, mr = 404, 50, 26
    halo = _mask(lambda m: m.ellipse([mx - mr - 12, my - mr - 12, mx + mr + 12, my + mr + 12], fill=255))
    img = _dither(img, halo, "#3a4c8a", 0.5)
    halo2 = _mask(lambda m: m.ellipse([mx - mr - 6, my - mr - 6, mx + mr + 6, my + mr + 6], fill=255))
    img = _dither(img, halo2, "#56689e", 0.5)
    d = ImageDraw.Draw(img)
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill="#f4f0d8")
    d.ellipse([mx - mr + 8, my - mr + 4, mx + mr + 2, my + mr + 2], fill="#e4e0c4")
    d.ellipse([mx - mr, my - mr, mx + mr - 6, my + mr - 8], fill="#f4f0d8")
    for (cx, cy, r) in [(-8, -6, 5), (7, 4, 7), (-4, 12, 3), (10, -12, 3), (-14, 6, 2)]:
        d.ellipse([mx + cx - r, my + cy - r, mx + cx + r, my + cy + r], fill="#d8d2b4")
        d.arc([mx + cx - r, my + cy - r, mx + cx + r, my + cy + r], 200, 330, fill="#c4bea0")
    # far hills, then barn and silo silhouettes
    arr = np.array(img)
    hills(arr, 196, 8, "#1a2248", 91, 0.8, "#222c56")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    sil = "#10152e"
    d.rectangle([14, 104, 38, 198], fill=sil)
    d.ellipse([13, 94, 39, 114], fill=sil)
    d.rectangle([24, 90, 27, 96], fill=sil)
    d.rectangle([40, 150, 58, 198], fill=sil)
    d.polygon([(38, 152), (49, 140), (60, 152)], fill=sil)
    bx = 428
    d.rectangle([bx, 150, bx + 60, 198], fill=sil)
    d.polygon([(bx - 6, 152), (bx + 12, 128), (bx + 48, 128), (bx + 66, 152)], fill=sil)
    d.rectangle([bx + 24, 132, bx + 36, 142], fill="#ffd27a")
    d.rectangle([bx + 29, 132, bx + 30, 142], fill=sil)
    d.rectangle([bx + 24, 137, bx + 36, 137], fill=sil)
    d.line([(bx + 30, 128), (bx + 30, 118)], fill=sil)
    d.polygon([(bx + 26, 118), (bx + 34, 118), (bx + 30, 113)], fill=sil)
    for x in range(64, 420, 14):
        d.rectangle([x, 190, x + 1, 198], fill="#161e40")
    d.line([(64, 192), (420, 192)], fill="#161e40")
    # tiny cow being beamed up, far away
    ux, uy = 164, 88
    img = _glaze(img, lambda g, c: g.polygon([(ux - 5, uy + 4), (ux + 5, uy + 4), (ux + 18, 196), (ux - 18, 196)], fill=c), "#d8ff9a", 54)
    img = _glaze(img, lambda g, c: g.polygon([(ux - 3, uy + 4), (ux + 3, uy + 4), (ux + 10, 196), (ux - 10, 196)], fill=c), "#eaffc0", 40)
    d = ImageDraw.Draw(img)
    d.ellipse([ux - 3, uy - 5, ux + 3, uy + 1], fill="#9ae0c8")
    d.ellipse([ux - 9, uy - 1, ux + 9, uy + 4], fill="#b8bcc8")
    d.line([(ux - 8, uy + 3), (ux + 8, uy + 3)], fill="#7a7e8c")
    for k in (-6, -2, 2, 6):
        d.point((ux + k, uy + 1), fill="#ffe27a")
    cx, cy = ux - 3, 142
    d.rectangle([cx, cy, cx + 7, cy + 3], fill="#f4f0e8")
    d.rectangle([cx + 6, cy - 2, cx + 8, cy + 1], fill="#f4f0e8")
    d.point((cx + 2, cy + 1), fill="#2a2a34")
    d.point((cx + 4, cy), fill="#2a2a34")
    for lx in (cx, cx + 2, cx + 5, cx + 7):
        d.point((lx, cy + 4), fill="#f4f0e8")
    d.point((cx - 1, cy - 1), fill="#f4f0e8")
    # wheat field under moonlight, with the crop circle flattened into it
    a = np.array(img)
    _vband(a, 0, 196, W, 222, ["#3e3c5a", "#4e4a62", "#5a5468"], step=5)
    img = to_img(a)
    ccx, ccy = 240, 209

    def _flat(m):
        m.ellipse([ccx - 116, ccy - 11, ccx + 116, ccy + 11], fill=255)
        m.ellipse([ccx - 108, ccy - 9, ccx + 108, ccy + 9], fill=0)
        m.ellipse([ccx - 76, ccy - 7, ccx + 76, ccy + 7], fill=255)
        m.ellipse([ccx - 70, ccy - 6, ccx + 70, ccy + 6], fill=0)
        m.ellipse([ccx - 30, ccy - 3, ccx + 30, ccy + 3], fill=255)
        for k in range(8):
            ang = k * math.pi / 4 + math.pi / 8
            m.line([(ccx + math.cos(ang) * 30, ccy + math.sin(ang) * 3), (ccx + math.cos(ang) * 108, ccy + math.sin(ang) * 9)], fill=255)
        for sx in (58, 422):
            m.ellipse([sx - 16, 199, sx + 16, 204], fill=255)
            m.ellipse([sx - 11, 200, sx + 11, 203], fill=0)
            m.rectangle([sx - 1, 201, sx + 1, 202], fill=255)
        m.line([(74, 202), (126, 206)], fill=255)
        m.line([(354, 206), (406, 202)], fill=255)
    flat = _mask(_flat)
    d = ImageDraw.Draw(img)
    rng = random.Random(82)
    for y in range(199, 222, 3):
        for _ in range(int(24 + (y - 198) * 2)):
            x = rng.randint(0, W - 1)
            h = 1 + (y - 196) // 9
            if flat[y - h:y + 2, max(0, x - 1):x + 2].any():
                continue
            d.line([(x, y), (x, y - h)], fill=rng.choice(["#645e76", "#6a6474", "#5a566e"]))
            d.point((x, y - h), fill="#80786e")
    # flattened crop catches a faint glow
    a = np.array(img)
    a[flat, :3] = rgb("#7aaab0")
    core = _mask(lambda m: m.ellipse([ccx - 18, ccy - 1, ccx + 18, ccy + 1], fill=255))
    a[core, :3] = rgb("#a8e0d4")
    img = to_img(a)
    halo = Canvas.dilate(flat) & ~flat
    img = _dither(img, halo, "#5c6c80", 0.5)
    d = ImageDraw.Draw(img)
    # fireflies
    rng = random.Random(83)
    for _ in range(18):
        x, y = rng.randint(4, W - 4), rng.randint(150, 218)
        d.point((x, y), fill="#e8ff7a")
    # posts under the two high perches (y 128)
    wood, wood_hi, wood_dk = "#6e5a4a", "#86705c", "#4a3a32"
    for (px0, px1) in [(64, 128), (352, 416)]:
        _post(d, px0 + 2, 128, 222, 4, wood, wood_hi, wood_dk)
        _post(d, px1 - 6, 128, 222, 4, wood, wood_hi, wood_dk)
        d.rectangle([px0, 132, px1 - 1, 136], fill=wood_dk)
        d.rectangle([px0 + 4, 158, px1 - 5, 160], fill=wood)
        d.line([(px0 + 6, 161), (px1 - 7, 196)], fill=wood_dk, width=2)
    # wooden tower under the middle platform (y 160)
    d.rectangle([190, 160, 289, 166], fill=wood_dk)
    for (tx0, tx1) in [(194, 188), (282, 288)]:
        d.polygon([(tx0, 160), (tx0 + 4, 160), (tx1 + 4, 222), (tx1, 222)], fill=wood)
        d.line([(tx0, 160), (tx1, 222)], fill=wood_hi)
    d.rectangle([192, 180, 288, 183], fill=wood)
    d.rectangle([192, 183, 288, 183], fill=wood_dk)
    d.line([(198, 167), (214, 179)], fill=wood, width=2)
    d.line([(282, 167), (266, 179)], fill=wood, width=2)
    # a lantern under the deck
    d.line([(208, 166), (208, 170)], fill=wood_dk)
    d.rectangle([205, 170, 211, 177], fill="#2a2a34")
    d.rectangle([206, 172, 210, 176], fill="#ffd27a")
    _ground(d, 222, "#34304a", 0, W, 50)
    return img


_GLYPHS = {
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
}


def _text(d, x, y, s, col, shadow=None, scale=2, gap=2):
    for ch in s:
        if ch == " ":
            x += 4 * scale
            continue
        rows = _GLYPHS[ch]
        for ry, row in enumerate(rows):
            for rx, v in enumerate(row):
                if v != "#":
                    continue
                px, py = x + rx * scale, y + ry * scale
                if shadow:
                    d.rectangle([px + 1, py + 1, px + scale, py + scale], fill=shadow)
                d.rectangle([px, py, px + scale - 1, py + scale - 1], fill=col)
        x += 5 * scale + gap
    return x


def _text_width(s, scale=2, gap=2):
    return sum(4 * scale if ch == " " else 5 * scale + gap for ch in s) - gap


def _bunting(d, x0, y0, x1, y1, sag, cols, gap=9):
    n = max(2, int(abs(x1 - x0)))
    pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    d.line(pts, fill="#f4ecd8")
    for k, i in enumerate(range(3, n - 3, gap)):
        x, y = pts[i]
        c = cols[k % len(cols)]
        d.polygon([(x - 3, y + 1), (x + 3, y + 1), (x, y + 8)], fill=c)
        d.line([(x - 2, y + 1), (x + 2, y + 1)], fill=_mix(c, "#ffffff", 0.4))


def _fan(d, x, y, kind, col, cheer=False):
    """One bleacher spectator: a simple animal silhouette sitting at feet y."""
    if kind == "cow":
        d.rounded_rectangle([x - 5, y - 9, x + 5, y], radius=3, fill=col)
        d.rectangle([x - 4, y - 14, x + 4, y - 8], fill=col)
        d.line([(x - 7, y - 13), (x - 5, y - 12)], fill=col)
        d.line([(x + 5, y - 12), (x + 7, y - 13)], fill=col)
        d.point((x - 4, y - 15), fill=col)
        d.point((x + 4, y - 15), fill=col)
    elif kind == "pig":
        d.ellipse([x - 6, y - 10, x + 6, y + 1], fill=col)
        d.ellipse([x - 5, y - 15, x + 5, y - 6], fill=col)
        d.point((x - 4, y - 16), fill=col)
        d.point((x + 4, y - 16), fill=col)
    elif kind == "chicken":
        d.ellipse([x - 4, y - 8, x + 4, y], fill=col)
        d.ellipse([x - 3, y - 12, x + 2, y - 7], fill=col)
        d.point((x - 1, y - 13), fill=col)
        d.point((x, y - 13), fill=col)
        d.point((x + 3, y - 10), fill=col)
    elif kind == "sheep":
        for (ox, oy) in [(-4, -6), (0, -8), (4, -6), (-2, -3), (2, -3)]:
            d.ellipse([x + ox - 3, y + oy - 3, x + ox + 3, y + oy + 3], fill=col)
        d.ellipse([x - 3, y - 15, x + 3, y - 8], fill=col)
    else:  # horse
        d.rounded_rectangle([x - 5, y - 10, x + 5, y], radius=2, fill=col)
        d.polygon([(x - 2, y - 10), (x + 3, y - 10), (x + 4, y - 18), (x - 1, y - 17)], fill=col)
        d.point((x, y - 19), fill=col)
        d.point((x + 3, y - 19), fill=col)
    if cheer:
        d.line([(x - 5, y - 8), (x - 8, y - 16)], fill=col, width=2)
        d.line([(x + 5, y - 8), (x + 8, y - 16)], fill=col, width=2)


def _bleachers(d, x0, x1, base, seed):
    hay, hay_dk, hay_hi, twine = "#dcb656", "#b8923e", "#f0d27a", "#9a6a3a"
    kinds = ["cow", "pig", "chicken", "sheep", "horse"]
    tones = {"cow": "#6a6a78", "pig": "#b0808a", "chicken": "#c8c0b8", "sheep": "#d8d2c8", "horse": "#7a5a4a"}
    rng = random.Random(seed)
    tiers = [(base - 36, 11), (base - 24, 12), (base - 12, 12)]
    for ti, (ty, th) in enumerate(tiers):
        # crowd sitting on this tier (drawn first so the next tier hides their seats)
        x = x0 + rng.randint(2, 8)
        while x < x1 - 6:
            k = rng.choice(kinds)
            col = _mix(tones[k], "#8aa6c8", 0.35 - ti * 0.08)
            _fan(d, x, ty + 2, k, col, cheer=rng.random() < 0.18)
            if rng.random() < 0.1:
                fc = rng.choice(["#e8403c", "#3a8ae8", "#ffd23e"])
                d.line([(x + 6, ty - 2), (x + 6, ty - 14)], fill="#5a4a3a")
                d.polygon([(x + 7, ty - 14), (x + 13, ty - 12), (x + 7, ty - 10)], fill=fc)
            x += rng.randint(12, 17)
        d.rectangle([x0, ty, x1, ty + th], fill=hay)
        d.line([(x0, ty), (x1, ty)], fill=hay_hi)
        d.line([(x0, ty + th), (x1, ty + th)], fill=hay_dk)
        for bx in range(x0 + (ti * 7) % 18, x1, 18):
            d.line([(bx, ty + 1), (bx, ty + th - 1)], fill=hay_dk)
            d.line([(bx + 5, ty + 1), (bx + 5, ty + th - 1)], fill=twine)
            d.line([(bx + 12, ty + 1), (bx + 12, ty + th - 1)], fill=twine)
            for (sx, sy) in [(3, 3), (8, 6), (15, 4), (10, 8)]:
                d.point((bx + sx, ty + sy), fill=hay_hi if (sx + ti) % 2 else hay_dk)


def pitch_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 200, ["#4aa8ec", "#7cc4f2", "#bfe6f8", "#e4f6f8"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    d.ellipse([22, 16, 50, 44], fill="#fff6c8")
    d.ellipse([26, 20, 46, 40], fill="#ffe46a")
    for (x, y, s) in [(92, 58, 1), (360, 70, 1), (420, 24, 1), (130, 20, 1)]:
        cloud(d, x, y, s)
    # distant tree line behind the stands
    arr = np.array(img)
    hills(arr, 170, 6, "#8cc874", 101, 1.6, "#a2d888")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    for (tx, sc) in [(20, 0.6), (70, 0.5), (130, 0.7), (350, 0.6), (410, 0.5), (462, 0.7)]:
        tree(d, tx, 172, sc, "#5ea44a", "#7cc05c")
    # the pitch, mown stripes converging on a far vanishing point
    vy = -520
    ys = np.arange(196, H)[:, None]
    xs = np.arange(W)[None, :]
    yy = np.minimum(ys, 224)
    u = (xs - 240) * (224 - vy) / (yy - vy)
    stripe = (np.floor(u / 26.0 + 0.5).astype(int) % 2) == 0
    a = np.array(img)
    light, dark = np.array(rgb("#66b84e")), np.array(rgb("#54a442"))
    a[196:, :, :3] = np.where(stripe[..., None], light, dark)
    a[196:, :, 3] = 255
    img = to_img(a)
    d = ImageDraw.Draw(img)
    d.line([(240, 197), (240, 223)], fill="#eef6e4")
    d.ellipse([200, 205, 280, 219], outline="#eef6e4")
    d.ellipse([238, 211, 242, 213], fill="#eef6e4")
    d.line([(0, 197), (W, 197)], fill="#eef6e4")
    for ys0 in range(224, H, 2):
        f = -min(0.6, (ys0 - 224) / 70.0)
        a = np.array(img)
        a[ys0:ys0 + 2, :, :3] = np.clip(a[ys0:ys0 + 2, :, :3] * (1 + f * 0.8), 0, 255)
        img = to_img(a)
    d = ImageDraw.Draw(img)
    # hay-bale bleachers packed with fans, a gap in the middle for the booth
    _bleachers(d, 0, 186, 196, 5)
    _bleachers(d, 294, W, 196, 6)
    # the commentary booth: its flat roof is the centre platform (y 150)
    bx0, bx1 = 204, 276
    d.rectangle([bx0 + 2, 150, bx1 - 3, 196], fill="#a8683a")
    for x in range(bx0 + 2, bx1 - 2, 6):
        d.line([(x, 154), (x, 196)], fill="#8e5430")
    d.rectangle([bx0 + 2, 150, bx0 + 3, 196], fill="#c8844e")
    d.rectangle([bx0, 150, bx1 - 1, 156], fill="#6e3a2e")
    d.rectangle([bx0 + 10, 162, bx1 - 11, 180], fill="#3a2a2e")
    d.rectangle([bx0 + 10, 180, bx1 - 11, 182], fill="#f3e6c8")
    # two chickens calling the match
    for (cx, col) in [(226, "#f4f0e8"), (254, "#e8b06a")]:
        d.ellipse([cx - 5, 170, cx + 5, 181], fill=col)
        d.ellipse([cx - 4, 164, cx + 3, 172], fill=col)
        d.rectangle([cx - 2, 162, cx, 164], fill="#e8403c")
        d.point((cx + 4, 168), fill="#f08a24")
        d.point((cx + 1, 167), fill="#28202a")
    d.line([(236, 181), (236, 172)], fill="#3a3a44")
    d.ellipse([234, 169, 238, 173], fill="#5a5a66")
    d.line([(244, 181), (244, 172)], fill="#3a3a44")
    d.ellipse([242, 169, 246, 173], fill="#5a5a66")
    for (hx, hy) in [(214, 188), (256, 188)]:
        d.rectangle([hx, hy, hx + 8, hy + 6], fill="#f3e6c8")
    # scoreboard painted on a barn-wall gable, hung between two poles
    sx0, sx1, sy0, sy1 = 172, 308, 14, 46
    for px in (184, 293):
        _post(d, px, sy1, 150, 4, "#8e5c32", "#a8744a", "#6e4020")
    d.polygon([(sx0 - 6, sy0 + 2), (240, -8), (sx1 + 6, sy0 + 2)], fill="#6e3a2e")
    d.rectangle([sx0 - 2, sy0 - 2, sx1 + 2, sy1 + 2], fill="#f3e6c8")
    d.rectangle([sx0, sy0, sx1, sy1], fill="#b8352d")
    for x in range(sx0 + 4, sx1, 7):
        d.line([(x, sy0), (x, sy1)], fill="#a02c26")
    tw = _text_width("BARN BALL")
    _text(d, 240 - tw // 2, sy0 + 9, "BARN BALL", "#fff4d8", "#5a1414")
    for (lx, ly) in [(sx0 + 4, sy0 + 4), (sx1 - 6, sy0 + 4), (sx0 + 4, sy1 - 6), (sx1 - 6, sy1 - 6)]:
        d.rectangle([lx, ly, lx + 2, ly + 2], fill="#ffe27a")
    _bunting(d, sx0 - 2, sy0 + 4, 0, 40, 18, ["#e8403c", "#ffd23e", "#3a8ae8", "#fff4d8"])
    _bunting(d, sx1 + 2, sy0 + 4, W, 40, 18, ["#3a8ae8", "#fff4d8", "#e8403c", "#ffd23e"])
    # goal nets: posts in front, a diamond mesh over whatever is behind
    a = np.array(img)
    yy, xx = np.indices((H, W))
    mesh = (((xx + yy) % 5 == 0) | ((xx - yy) % 5 == 0))
    for (nx0, nx1) in [(16, 44), (436, 464)]:
        region = np.zeros((H, W), dtype=bool)
        region[172:224, nx0:nx1] = True
        back = region & ~mesh
        a[back, :3] = (a[back, :3] * 0.8 + np.array([236, 244, 240]) * 0.2).astype(np.uint8)
        m = region & mesh
        a[m, :3] = (a[m, :3] * 0.25 + np.array([250, 252, 248]) * 0.75).astype(np.uint8)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    for px in (44, 432):
        d.rectangle([px, 172, px + 3, 223], fill="#f6f6f2")
        d.rectangle([px + 3, 172, px + 3, 223], fill="#c8ccd0")
    d.line([(16, 173), (43, 173)], fill="#f6f6f2")
    d.line([(436, 173), (463, 173)], fill="#f6f6f2")
    return img


# ---- hazard sprites (outlined, transparent) --------------------------------

def _strip(frames: list) -> Image.Image:
    fw, fh = frames[0].width, frames[0].height
    out = Image.new("RGBA", (fw * len(frames), fh), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.paste(f, (i * fw, 0), f)
    return out


def _catfish_frame(open_mouth: bool) -> Image.Image:
    """Side view, leaping up and to the right. The fish is modelled in its own
    (u along the body, v toward the belly) frame and rasterised at an angle,
    so tilting it costs no rotation mush."""
    cv = Canvas(56, 36)
    skin = Material("#6e7e4c", hi=0.25, sh=-0.3)
    back = Material("#56643a", hi=0.2, sh=-0.25)
    belly = Material("#e4d8a8", hi=0.3, sh=-0.15)
    fin = Material("#5a6a3c", hi=0.2, sh=-0.2)
    lip = Material("#d8a27a", hi=0.3, sh=-0.25)
    whisk = Material("#3e4a2c", flat=True)
    ang = math.radians(-22 if open_mouth else -20)
    ox, oy = (4.5, 30.0) if open_mouth else (4.0, 28.0)
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    yy, xx = np.indices((36, 56))
    px, py = xx + 0.5 - ox, yy + 0.5 - oy
    u = px * dx + py * dy
    v = px * nx + py * ny

    def to_xy(uu, vv):
        return (ox + uu * dx + vv * nx, oy + uu * dy + vv * ny)

    def in_body(u_, v_):
        main = ((u_ - 28) / 17.0) ** 2 + (v_ / 8.5) ** 2 <= 1.0
        head = ((u_ - 40) / 9.5) ** 2 + ((v_ - 0.5) / 8.0) ** 2 <= 1.0
        t = np.clip(u_ / 16.0, 0, 1)
        stalk = (u_ >= 3) & (u_ <= 16) & (np.abs(v_) <= 2.0 + 5.0 * t)
        return main | head | stalk

    hu, hv = 38.5, 1.5
    body = in_body(u, v) & ~((u > hu) & np.zeros_like(u, dtype=bool))
    if open_mouth:
        snout = in_body(u, v) & (u > hu)
        body &= ~snout
        th_u, th_l = math.radians(44), math.radians(26)
        # undo each jaw's rotation about the hinge and test against the closed head
        du, dv = u - hu, v - hv
        uu = hu + du * math.cos(th_u) - dv * math.sin(th_u)
        vu = hv + du * math.sin(th_u) + dv * math.cos(th_u)
        jaw_u = in_body(uu, vu) & (uu > hu - 1) & (vu < hv)
        ul = hu + du * math.cos(-th_l) - dv * math.sin(-th_l)
        vl = hv + du * math.sin(-th_l) + dv * math.cos(-th_l)
        jaw_l = in_body(ul, vl) & (ul > hu - 1) & (vl >= hv) & (vl < hv + 5.5)
        a_pt = np.degrees(np.arctan2(dv, du))
        gape = (a_pt > -math.degrees(th_u) - 2) & (a_pt < math.degrees(th_l) + 2) & (np.hypot(du, dv) < 12.5) & ~jaw_u & ~jaw_l & (u > hu - 2)
        lip_u = jaw_u & (vu > hv - 2.2)
        lip_l = jaw_l & (vl < hv + 2.2)
    # fins behind the body
    tail = (u >= -3) & (u <= 5) & (np.abs(v) <= 2.0 + (5 - u) * 1.3) & ~((u < 1) & (np.abs(v) < (1 - u) * 0.9))
    dors = (u >= 20) & (u <= 29) & (v <= -6.0) & (v >= -8.5 - (u - 20) * 0.7) & (v >= -13)
    anal = (u >= 14) & (u <= 23) & (v >= 4.5) & (v <= 6.5 + (23 - u) * 0.35)
    cv.put(tail, fin, shade_top=1, shade_bottom=1)
    cv.put(dors & ~body, fin, shade_top=1, shade_bottom=0)
    cv.put(anal & ~body, fin, shade_top=0, shade_bottom=1)
    full = body | (jaw_u | jaw_l | gape if open_mouth else np.zeros_like(body))
    cv.put(full, skin, shade_top=1, shade_bottom=1)
    cv.put_flat(body & (v < -5.2), back.base)
    bel = full & (v > 2.6) & (u > 10)
    if open_mouth:
        bel = (body & (v > 2.6) & (u > 10)) | (jaw_l & (vl > hv + 1.5))
    cv.put(bel, belly, outline=False, shade_top=0, shade_bottom=1)
    for (su, sv) in [(14, -2), (18, 1), (22, -4), (26, -1), (30, -3), (33, 0), (24, 2), (35, -5), (29, -6)]:
        sx, sy = to_xy(su, sv)
        cv.put_flat(cv.pixels([(sx, sy)]) & body & ~bel, back.sh)
    if open_mouth:
        cv.put(lip_u | lip_l, lip, outline=False, shade_top=0, shade_bottom=0)
        cv.put_flat(gape, (106, 26, 42, 255))
        tongue = gape & (np.hypot(u - (hu + 4), v - (hv + 2.5)) < 3.6)
        cv.put_flat(tongue, (224, 96, 122, 255))
        cv.put_flat(Canvas.dilate(full | gape) & ~(full | gape) & ~cv.mask_opaque(), INK)
        tooth_pts = [to_xy(hu + 3 + k * 2.4, hv - 2.4 - k * 1.4) for k in range(3)] + [to_xy(hu + 3 + k * 2.4, hv + 2.3 + k * 0.9) for k in range(3)]
        cv.put_flat(cv.pixels(tooth_pts) & gape, (250, 246, 232, 255))
    else:
        cv.put(body & (u > 43) & (np.abs(v - hv) < 2.5), lip, outline=False, shade_top=0, shade_bottom=0)
        line = body & (u > hu - 1) & (np.abs(v - hv) < 0.55)
        cv.put_flat(line, INK)
        cx_, cy_ = to_xy(hu + 1, hv + 3)
        cv.put_flat(cv.pixels([(cx_, cy_)]), (232, 150, 150, 255))
    # pectoral fin on the near side
    pect = (u >= 29) & (u <= 36) & (v >= 3) & (v <= 3 + (36 - u) * 0.9) & (v <= 10)
    cv.put(pect, fin, shade_top=0, shade_bottom=1)
    # beady eye
    ex, ey = to_xy(37.0, -4.2)
    cv.put(cv.ellipse(ex - 1.6, ey - 1.6, ex + 1.6, ey + 1.6), Material("#ffffff", flat=True), shade_top=0, shade_bottom=0)
    ux, uy = to_xy(37.8, -4.6)
    cv.put_flat(cv.pixels([(ux, uy)]), INK)
    # whiskers: long pair sweeping back, short chin pair
    th_u = math.radians(44) if open_mouth else 0.0
    th_l = math.radians(26) if open_mouth else 0.0

    def jaw_pt(uu, vv, th, sign):
        du, dv = uu - hu, vv - hv
        c, s_ = math.cos(th), math.sin(th) * sign
        return to_xy(hu + du * c - dv * s_, hv + du * s_ + dv * c)

    up_root = jaw_pt(43.0, -6.5, th_u, -1)
    dn_root = jaw_pt(44.0, 3.5, th_l, 1)
    w = cv.blank()
    a1 = (up_root[0] - 1, up_root[1] - 4)
    a2 = (up_root[0] - 4, up_root[1] - 6)
    w |= cv.thick_line(*up_root, *a1, 1) | cv.thick_line(*a1, *a2, 1)
    b1 = (dn_root[0] + 5, dn_root[1] + 4)
    b2 = (dn_root[0] + 7, dn_root[1] + 10)
    b3 = (dn_root[0] + 5, dn_root[1] + 15)
    w |= cv.thick_line(*dn_root, *b1, 1) | cv.thick_line(*b1, *b2, 1) | cv.thick_line(*b2, *b3, 1)
    c1 = jaw_pt(41.0, 7.0, th_l, 1)
    w |= cv.thick_line(c1[0], c1[1], c1[0] - 1, c1[1] + 5, 1)
    w &= cv.rect(0, 1, 55, 34)
    solid = cv.mask_opaque()
    cv.put(w & ~solid, whisk, shade_top=0, shade_bottom=0)
    cv.put_flat(w & solid & ~Canvas.dilate(w & ~solid), whisk.base)
    # water thrown up by the leap
    for (qx, qy) in ([(50, 30), (2, 4), (12, 12)] if open_mouth else [(51, 29), (5, 8)]):
        cv.put(cv.ellipse(qx, qy, qx + 2, qy + 3), Material("#8ad8f8", hi=0.5, sh=-0.1), shade_top=1, shade_bottom=0)
    return cv.image()


def catfish() -> Image.Image:
    return _strip([_catfish_frame(True), _catfish_frame(False)])


def _trampoline_frame(squash: bool) -> Image.Image:
    cv = Canvas(32, 10)
    metal = Material("#9aa4b0", hi=0.35, sh=-0.3)
    mat = Material("#2a3a6a", hi=0.2, sh=-0.2)
    red = Material("#e8403c", hi=0.3, sh=-0.3)
    yel = Material("#ffd23e", hi=0.3, sh=-0.25)
    if not squash:
        legs = cv.thick_line(5, 4, 3, 8, 2) | cv.thick_line(26, 4, 28, 8, 2) | cv.rect(15, 4, 16, 8)
        cv.put(legs, metal, shade_top=0, shade_bottom=0)
        rim = cv.rrect(1, 1, 30, 4, 1)
        cv.put(rim, red, shade_top=1, shade_bottom=1)
        for x in range(5, 28, 8):
            cv.put(cv.rect(x, 1, x + 3, 4) & rim, yel, outline=False, shade_top=1, shade_bottom=1)
        cv.put_flat(cv.rect(4, 2, 27, 2), mat.base)
    else:
        legs = cv.thick_line(5, 6, 1, 8, 2) | cv.thick_line(26, 6, 30, 8, 2) | cv.rect(9, 6, 10, 8) | cv.rect(21, 6, 22, 8)
        cv.put(legs, metal, shade_top=0, shade_bottom=0)
        dip = cv.poly([(4, 4), (27, 4), (18, 8), (13, 8)])
        cv.put(dip, mat, shade_top=0, shade_bottom=1)
        rim = cv.rrect(1, 4, 10, 6, 1) | cv.rrect(21, 4, 30, 6, 1)
        cv.put(rim, red, shade_top=1, shade_bottom=1)
        cv.put(cv.rect(5, 4, 8, 6) & rim, yel, outline=False, shade_top=1, shade_bottom=1)
        cv.put(cv.rect(23, 4, 26, 6) & rim, yel, outline=False, shade_top=1, shade_bottom=1)
    return cv.image()


def trampoline() -> Image.Image:
    return _strip([_trampoline_frame(False), _trampoline_frame(True)])


def prize_wheel() -> Image.Image:
    cv = Canvas(40, 40)
    c = 19.5
    yy, xx = np.indices((40, 40))
    r = np.hypot(xx - c, yy - c)
    ang = (np.degrees(np.arctan2(yy - c, xx - c)) + 360.0 + 90.0) % 360.0
    disc = r <= 18.6
    cv.put(disc, Material("#e8b83a", hi=0.3, sh=-0.3), shade_top=1, shade_bottom=1)
    face = r <= 15.2
    cols = ["#e8403c", "#ffd23e", "#3a8ae8", "#6ac848", "#b85ad0", "#ff8a2a", "#ff7ab8", "#4ad8d0"]
    for k, col in enumerate(cols):
        seg = face & (ang >= k * 45) & (ang < (k + 1) * 45)
        cv.put(seg, Material(col, hi=0.25, sh=-0.2), outline=False, shade_top=0, shade_bottom=0)
    # divider spokes
    for k in range(8):
        a = math.radians(k * 45 - 90)
        cv.put_flat(cv.thick_line(c, c, c + math.cos(a) * 15, c + math.sin(a) * 15, 1), INK)
    cv.put_flat((r > 15.2) & (r <= 16.2), INK)
    # bulbs around the rim
    for k in range(16):
        a = math.radians(k * 22.5 + 11.25)
        bx, by = int(round(c + math.cos(a) * 17.3)), int(round(c + math.sin(a) * 17.3))
        cv.put_flat(cv.pixels([(bx, by)]), (255, 250, 220, 255) if k % 2 else (255, 140, 80, 255))
    # one simple icon per wedge, kept upright
    white = (255, 250, 240, 255)
    icons = [
        [(0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)],                        # plus
        [(-1, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (0, 1)],              # heart
        [(0, -1), (-1, 0), (1, 0), (0, 1)],                                 # ring
        [(0, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (1, 1)],               # star-ish
        [(-1, -1), (1, 1), (0, 0), (1, -1), (-1, 1)],                       # cross
        [(0, -1), (0, 0), (-1, 1), (0, 1), (1, 1)],                         # triangle
        [(-1, 0), (1, 0)],                                                  # two pips
        [(-1, -1), (0, -1), (-1, 0), (0, 0)],                               # block
    ]
    for k, icon in enumerate(icons):
        a = math.radians(k * 45 + 22.5 - 90)
        ix, iy = int(round(c + math.cos(a) * 10.0)), int(round(c + math.sin(a) * 10.0))
        cv.put_flat(cv.pixels([(ix + dx, iy + dy) for (dx, dy) in icon]), white)
    hub = r <= 3.2
    cv.put(hub, Material("#f0d060", hi=0.4, sh=-0.3), shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(19, 19), (20, 20), (19, 20), (20, 19)]), INK)
    return cv.image()


def _ufo_frame(phase: int) -> Image.Image:
    cv = Canvas(64, 28)
    silver = Material("#b8c0cc", hi=0.45, sh=-0.3)
    band = Material("#7e8696", hi=0.2, sh=-0.2)
    glass = Material("#9ae0e8", hi=0.5, sh=-0.15)
    alien = Material("#7ad85a", hi=0.3, sh=-0.25)
    # underside glow ring
    cv.put(cv.ellipse(19, 19, 44, 26), Material("#6a7080", hi=0.1, sh=-0.2), shade_top=0, shade_bottom=1)
    cv.put(cv.ellipse(24, 23, 39, 26) & cv.rect(0, 24, 63, 27), Material("#8af0c8", hi=0.4, sh=0.0), outline=False, shade_top=0, shade_bottom=0)
    # dome with a little alien peeking out
    dome = cv.ellipse(20, 1, 43, 18) & cv.rect(0, 0, 63, 14)
    cv.put(dome, glass, shade_top=1, shade_bottom=0)
    head = cv.ellipse(27, 5, 36, 13)
    cv.put(head, alien, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.thick_line(31, 5, 29, 2, 1) | cv.thick_line(33, 5, 35, 2, 1), INK)
    cv.put_flat(cv.pixels([(29, 2), (35, 2)]), (255, 226, 122, 255))
    cv.put_flat(cv.rect(29, 8, 30, 10) | cv.rect(33, 8, 34, 10), INK)
    cv.put_flat(cv.pixels([(29, 8), (33, 8)]), (255, 255, 255, 255))
    cv.put_flat(cv.pixels([(23, 5), (23, 6), (24, 4), (25, 3)]), glass.hi)
    # saucer
    disc = cv.ellipse(2, 11, 61, 23)
    cv.put(disc, silver, shade_top=1, shade_bottom=1)
    cv.put(cv.rect(3, 16, 60, 18) & disc, band, outline=False, shade_top=0, shade_bottom=1)
    cv.put_flat(cv.rect(8, 13, 56, 13) & disc, silver.hi)
    on = [(255, 226, 122, 255), (255, 90, 122, 255), (138, 240, 255, 255)]
    off = (90, 94, 110, 255)
    for i, lx in enumerate(range(7, 58, 7)):
        lit = (i + phase) % 2 == 0
        col = on[i % 3] if lit else off
        cv.put_flat(cv.rect(lx, 16, lx + 1, 17), col)
        if lit:
            cv.put_flat(cv.pixels([(lx, 15)]), (255, 255, 240, 255))
    return cv.image()


def ufo() -> Image.Image:
    return _strip([_ufo_frame(0), _ufo_frame(1)])


def _tornado_frame(f: int) -> Image.Image:
    fw, fh = 72, 180
    cv = Canvas(fw, fh)
    phase = f * math.pi / 2

    def centre(y):
        return 36 + 4.0 * math.sin(y * 0.035 + phase) * (y / fh) ** 0.8

    def half(y):
        t = y / (fh - 1)
        return 3.5 + 28.0 * (1 - t) ** 1.5

    # debris orbiting behind the funnel
    rng = random.Random(5)
    bits = []
    for i in range(9):
        y = 22 + i * 17 + rng.randint(-4, 4)
        th0 = rng.uniform(0, 2 * math.pi)
        kind = ["plank", "hay", "hay", "rock", "leaf", "plank", "chick", "hay", "rock"][i]
        bits.append((y, th0, kind))

    def debris(front: bool):
        for (y, th0, kind) in bits:
            th = th0 + f * math.pi / 2
            if (math.sin(th) > 0) != front:
                continue
            x = centre(y) + math.cos(th) * (half(y) + 5)
            yy = y + math.sin(th) * 3
            x, yy = int(round(max(3, min(fw - 7, x)))), int(round(yy))
            if kind == "plank":
                m = cv.thick_line(x - 3, yy + (f % 2), x + 3, yy - (f % 2), 2)
                cv.put(m, Material("#b07a44"), shade_top=0, shade_bottom=0)
            elif kind == "hay":
                cv.put(cv.rect(x, yy, x + 2, yy + 1), Material("#e8c04e"), shade_top=0, shade_bottom=0)
            elif kind == "rock":
                cv.put(cv.rect(x, yy, x + 1, yy + 1), Material("#7a7068"), shade_top=0, shade_bottom=0)
            elif kind == "leaf":
                cv.put(cv.pixels([(x, yy), (x + 1, yy), (x + 1, yy - 1)]), Material("#6ab040"), shade_top=0, shade_bottom=0)
            else:
                cv.put(cv.rect(x, yy, x + 3, yy + 2), Material("#fff4dc"), shade_top=0, shade_bottom=0)
                cv.put_flat(cv.pixels([(x + 1, yy - 1)]), (232, 64, 60, 255))
                cv.put_flat(cv.pixels([(x + 4, yy + 1)]), (240, 138, 36, 255))

    debris(False)
    # the funnel itself: swirling bands that crawl upward frame to frame
    body = np.zeros((fh, fw), dtype=bool)
    col = np.zeros((fh, fw, 4), dtype=np.uint8)
    base_c = np.array(rgb("#8a8070"), float)
    light_c = np.array(rgb("#b2a892"), float)
    dark_c = np.array(rgb("#5e5648"), float)
    cap = np.zeros((fh, fw), dtype=bool)
    for k, (ox, oy, r) in enumerate([(-23, 10, 7), (-12, 8, 7), (0, 7, 7), (12, 8, 7), (23, 10, 7)]):
        wob = 1.5 * math.sin(phase + k * 1.7)
        cyy, cxx = oy + wob * 0.5, 36 + ox + wob
        yy_, xx_ = np.indices((fh, fw))
        cap |= (xx_ + 0.5 - cxx) ** 2 + (yy_ + 0.5 - cyy) ** 2 <= r * r
    for y in range(fh):
        cx, hw = centre(y), half(y)
        for x in range(fw):
            u = (x + 0.5 - cx) / hw
            if abs(u) > 1.0 and not cap[y, x]:
                continue
            if y < 11 and not cap[y, x]:
                continue
            u = max(-1.0, min(1.0, u))
            body[y, x] = True
            band = (y * 0.22 - u * 2.2 + f * 0.75) % 3.0
            c = base_c
            if band < 0.8:
                c = light_c
            elif band < 1.5:
                c = dark_c
            shade_f = 0.25 * u
            c = c * (1 - max(0, shade_f)) + dark_c * max(0, shade_f) if shade_f > 0 else c * (1 + shade_f) + light_c * (-shade_f)
            col[y, x, :3] = np.clip(c, 0, 255)
            col[y, x, 3] = 255
    ring = Canvas.dilate(body) & ~body
    cv.px[ring] = INK
    cv.px[body] = col[body]
    # dust kicked up where it touches down
    dust = Material("#b4a078", hi=0.3, sh=-0.2)
    bx = centre(fh - 1)
    cloud_m = cv.blank()
    for k, (ox, oy, rx, ry) in enumerate([(-14, 173, 6, 4), (-6, 170, 7, 5), (4, 171, 7, 5), (13, 174, 6, 3), (0, 175, 16, 3)]):
        sway = int(round(2 * math.sin(phase + k)))
        cloud_m |= cv.ellipse(bx + ox + sway - rx, oy - ry, bx + ox + sway + rx, oy + ry)
    cloud_m &= cv.rect(0, 0, fw - 1, fh - 2)
    cv.put(cloud_m, dust, shade_top=1, shade_bottom=1)
    for k in range(3):
        px = int(bx - 10 + ((f * 7 + k * 9) % 20))
        cv.put_flat(cv.pixels([(px, 168 + k)]), dust.hi)
    debris(True)
    return cv.image()


def tornado() -> Image.Image:
    return _strip([_tornado_frame(i) for i in range(4)])


def lily_pad() -> Image.Image:
    cv = Canvas(24, 6)
    pad = Material("#5ea44a", hi=0.3, sh=-0.3)
    m = cv.ellipse(1, 2, 22, 5)
    cv.put(m, pad, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(9, 3), (10, 3), (12, 4), (13, 4)]) & m, pad.sh)
    cv.put_flat(cv.pixels([(15, 5), (16, 4), (17, 3), (18, 4), (19, 5)]), INK)
    cv.put_flat(cv.pixels([(16, 5), (17, 4), (18, 5), (17, 5)]), (0, 0, 0, 0))
    petals = cv.pixels([(5, 2), (6, 1), (7, 2), (8, 1), (9, 2), (7, 1)])
    cv.put(petals, Material("#ff8ac0", hi=0.4, sh=-0.2), shade_top=1, shade_bottom=0)
    cv.put_flat(cv.pixels([(7, 2)]), (255, 226, 122, 255))
    return cv.image()


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    made = {
        "barnyard_bg": barnyard_bg(),
        "hayloft_bg": hayloft_bg(),
        "pigpen_bg": pigpen_bg(),
        "windmill_bg": windmill_bg(),
        "duckpond_bg": duckpond_bg(),
        "fair_bg": fair_bg(),
        "tornado_bg": tornado_bg(),
        "cropcircle_bg": cropcircle_bg(),
        "pitch_bg": pitch_bg(),
    }
    for name, img in made.items():
        img.convert("RGBA").save(out / f"{name}.png")
    tractor().save(out / "tractor.png")
    sprites = {
        "catfish": catfish(),
        "trampoline": trampoline(),
        "prize_wheel": prize_wheel(),
        "ufo": ufo(),
        "tornado": tornado(),
        "lily_pad": lily_pad(),
    }
    for name, img in sprites.items():
        img.save(out / f"{name}.png")
    print(f"stage backgrounds: {len(made)} + tractor + {len(sprites)} hazard sprites")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        for name, img in made.items():
            img.resize((W * 2, H * 2), Image.Resampling.NEAREST).save(preview / f"{name}.png")
        t = tractor()
        t.resize((t.width * 6, t.height * 6), Image.Resampling.NEAREST).save(preview / "tractor.png")
        for name, img in sprites.items():
            k = 3 if img.height > 60 else 6
            img.resize((img.width * k, img.height * k), Image.Resampling.NEAREST).save(preview / f"{name}.png")
