"""Stage pack 3: the hay wagon, the frozen pond and the pumpkin patch, plus
their sprites. Same rules as stages.py: backdrops are 480x270 RGB with no ink
so the playfield pops, sprites get the 1-px ink outline. Coordinates are
480x270 screen pixels, y down. Deterministic: every rng has a fixed seed."""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .pixel import INK, Canvas, Material, shade
from .stages import W, H, BAYER, _c3, _dither, _ground, _mask, _mix, _post, _strip, _vband, hills, rgb, to_img


def _halo(img: Image.Image, cx: float, cy: float, r: float, rings: list) -> Image.Image:
    """Dithered glow rings around a disc: rings = [(extra_radius, colour, level)]."""
    for (er, col, lvl) in rings:
        m = _mask(lambda g, e=er: g.ellipse([cx - r - e, cy - r - e, cx + r + e, cy + r + e], fill=255))
        img = _dither(img, m, col, lvl)
    return img


def _shift(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """out[y, x] = m[y + dy, x + dx], False outside."""
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(0, -dy):min(h, h - dy), max(0, -dx):min(w, w - dx)] = m[max(0, dy):min(h, h + dy), max(0, dx):min(w, w + dx)]
    return out


def _ell_mask(size: tuple, cx, cy, rx, ry) -> np.ndarray:
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    return np.array(m) > 127


def _rim_blobs(arr: np.ndarray, blobs: list, base, lit, dark, light: tuple = (-2, -1), glint=None, clip: np.ndarray | None = None):
    """Paint blobs back to front, each with a crescent of light on the side that
    faces `light` (a step toward the light) and a dark rim opposite. Later blobs
    overlap earlier ones, so clumps stay readable. No ink: this is scenery."""
    size = (arr.shape[1], arr.shape[0])
    lx, ly = light
    for (cx, cy, rx, ry) in blobs:
        m = _ell_mask(size, cx, cy, rx, ry)
        if clip is not None:
            m &= clip
        arr[m, :3] = _c3(base)
        arr[m, 3] = 255
        dk = m & ~_shift(m, -lx, -ly)
        arr[dk, :3] = _c3(dark)
        lt = m & ~_shift(m, lx, ly)
        arr[lt, :3] = _c3(lit)
        if glint is not None:
            g = m & ~_shift(m, int(np.sign(lx)), int(np.sign(ly)))
            arr[g, :3] = _c3(glint)


# ===========================================================================
# 1. THE HAY WAGON
# ===========================================================================

def _dusk_cloud(arr: np.ndarray, x: int, y: int, w: int, seed: int, body, lit, top, thick: float = 1.0, glow=None, from_above: bool = False):
    """A long sunset cloud lit from below: humped puffs over a flat base, each
    puff with a warm crescent underneath and a cooler top."""
    rng = random.Random(seed)
    blobs = []
    cx = x
    while cx < x + w:
        t = (cx - x) / max(1, w)
        r = (2.0 + 6.0 * math.sin(math.pi * t) ** 0.9) * thick + rng.uniform(-0.8, 1.6)
        r = max(2.0, r)
        blobs.append((cx, y - r * 0.55 + rng.uniform(-1, 1), r * 1.5, r))
        cx += max(3, int(r * 1.4))
    # a thin trailing wisp under one end
    wx = x + int(w * rng.uniform(0.35, 0.6))
    blobs.insert(0, (wx, y + 3, w * 0.35, 1.6))
    size = (arr.shape[1], arr.shape[0])
    masks = [_ell_mask(size, *bl) for bl in blobs]
    m = np.zeros(arr.shape[:2], dtype=bool)
    for mm in masks:
        m |= mm
    m[y + 5:] = False
    arr[m, :3] = _c3(body)
    arr[m, 3] = 255
    s = -1 if from_above else 1
    arr[m & ~_shift(m, 0, -2 * s), :3] = _c3(top)
    # lit-side bands: warm half-light, then the lit rim, then the hot edge
    arr[m & ~_shift(m, 0, 4 * s), :3] = _c3(_mix(body, lit, 0.4))
    arr[m & ~_shift(m, 0, 2 * s), :3] = _c3(lit)
    arr[m & ~_shift(m, 0, 1 * s), :3] = _c3(glow or lit)


def _silhouette_house(d, x, base, col, win, win2=None):
    d.rectangle([x, base - 14, x + 20, base], fill=col)
    d.polygon([(x - 3, base - 13), (x + 10, base - 24), (x + 23, base - 13)], fill=col)
    d.rectangle([x + 15, base - 25, x + 17, base - 18], fill=col)
    d.rectangle([x + 4, base - 10, x + 7, base - 7], fill=win)
    if win2:
        d.rectangle([x + 12, base - 10, x + 15, base - 7], fill=win2)
    # barn and a round tree beside it
    d.rectangle([x + 26, base - 12, x + 44, base], fill=col)
    d.polygon([(x + 24, base - 11), (x + 29, base - 19), (x + 41, base - 19), (x + 46, base - 11)], fill=col)
    d.ellipse([x - 16, base - 22, x - 4, base - 8], fill=col)
    d.rectangle([x - 11, base - 10, x - 9, base], fill=col)


def wagon_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 216, ["#3a3c84", "#5c4c96", "#94589c", "#d06a86", "#f68a70", "#ffb068", "#ffd690"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    rng = random.Random(301)
    for _ in range(24):
        d.point((rng.randint(0, W - 1), rng.randint(0, 36)), fill=rng.choice(["#e8e0ff", "#b8b0f0", "#ffffff"]))
    # the sun, low in the west behind the wagon, half sunk into the hills
    sx, sy, sr = 66, 186, 26
    img = _halo(img, sx, sy, sr, [(16, "#ffc080", 0.35), (9, "#ffd08a", 0.5), (4, "#ffe0a0", 0.6)])
    d = ImageDraw.Draw(img)
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill="#fff0b8")
    d.ellipse([sx - sr + 3, sy - sr + 3, sx + sr - 1, sy + sr - 1], fill="#ffe89a")
    for (yy, h_) in [(172, 1), (180, 2)]:
        d.rectangle([sx - sr - 4, yy, sx + sr + 6, yy + h_ - 1], fill="#f8a070")
    # long clouds lit gold and pink from underneath
    arr = np.array(img)
    _dusk_cloud(arr, 118, 38, 96, 1, "#5a4890", "#d88098", "#4a3e84", 0.9, "#f0a0a0")
    _dusk_cloud(arr, 300, 24, 124, 2, "#544490", "#d07c98", "#463c82", 1.0, "#eea0a4")
    _dusk_cloud(arr, 20, 80, 72, 3, "#7a5496", "#f09a98", "#6a4c90", 0.7, "#ffc0a0")
    _dusk_cloud(arr, 214, 98, 150, 4, "#9a5c98", "#ffac8e", "#865294", 0.9, "#ffd4a0")
    _dusk_cloud(arr, 402, 72, 78, 5, "#865898", "#ffa292", "#784e92", 0.7, "#ffcca4")
    _dusk_cloud(arr, 30, 118, 54, 6, "#c26a8c", "#ffc68e", "#b0628c", 0.5, "#ffe2a8")
    _dusk_cloud(arr, 396, 118, 74, 7, "#c46c8a", "#ffc890", "#b2648a", 0.5, "#ffe4aa")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # distant rolling hills, the farm silhouetted against the sun
    arr = np.array(img)
    hills(arr, 202, 11, "#b06888", 311, 0.8, "#dc8c96")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    _silhouette_house(d, 50, 202, "#8a4a78", "#ffd070", "#ffc060")
    for (tx, tb, r) in [(160, 200, 6), (172, 199, 4), (286, 196, 7), (300, 198, 5), (430, 197, 6)]:
        d.ellipse([tx - r, tb - r * 2, tx + r, tb], fill="#9a5480")
        d.rectangle([tx, tb - 2, tx + 1, tb + 2], fill="#9a5480")
    arr = np.array(img)
    hills(arr, 214, 6, "#7c4a74", 313, 1.3, "#a05c80")
    # a stubble field between the hills and the road, furrows running along
    _vband(arr, 0, 218, W, 238, ["#6e4a64", "#5e4058"], step=4)
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    for yy in range(221, 238, 3):
        d.line([(0, yy), (W, yy)], fill="#7a5468" if yy % 2 else "#533a52")
    # the road: dusty, lit low from the west, fading into the dark below.
    # Every mark on it is a horizontal line, so it never gives away that it is static.
    a = np.array(img)
    _vband(a, 0, 238, W, H, ["#b08466", "#9a725e", "#7c5a54", "#58404a", "#3a2a3c"], step=3)
    img = to_img(a)
    verge = _mask(lambda g: g.rectangle([0, 237, W, 240], fill=255))
    img = _dither(img, verge, "#5e5a44", 0.5)
    d = ImageDraw.Draw(img)
    d.line([(0, 237), (W, 237)], fill="#4e4a3c")
    for (yy, dk, lt) in [(243, "#7a5a4c", "#c8987a"), (247, "#6e5048", "#bc8e72"), (258, "#56403e", "#8e6a5c"), (264, "#48363a", "#6e5250")]:
        d.line([(0, yy), (W, yy)], fill=dk)
        d.line([(0, yy + 1), (W, yy + 1)], fill=lt)
    crown = _mask(lambda g: g.rectangle([0, 251, W, 254], fill=255))
    img = _dither(img, crown, "#6a6048", 0.45)
    d = ImageDraw.Draw(img)
    rng = random.Random(317)
    for _ in range(26):
        yy = rng.choice([240, 241, 245, 249, 250, 256, 261, 262, 267])
        x0 = rng.randint(-20, W)
        ln = rng.randint(8, 40)
        c = _mix(img.getpixel((max(0, min(W - 1, x0)), yy))[:3], "#ffd6a8", 0.25)
        d.line([(x0, yy), (x0 + ln, yy)], fill=c)
    # the wagon never moves on screen, so its shadow on the road can be painted
    sh = _mask(lambda g: g.ellipse([98, 240, 382, 252], fill=255))
    img = _dither(img, sh, "#5a3c46", 0.45)
    sh = _mask(lambda g: g.ellipse([112, 242, 368, 250], fill=255))
    img = _dither(img, sh, "#4a3240", 0.7)
    sh = _mask(lambda g: g.ellipse([392, 236, 454, 242], fill=255))
    img = _dither(img, sh, "#4a3240", 0.55)
    return img


SW, SH = 960, 96


LEAF = ("#3c4a38", "#8e7c48", "#28322c", "#caa45a")  # base, lit, dark, glint: dusk foliage lit from the west
TRUNK, TRUNK_LIT = "#48323a", "#a86a4c"


def _scn_trees(img: Image.Image, ox: int) -> Image.Image:
    d = ImageDraw.Draw(img)
    base, lit, dark, glint = LEAF
    # big round oak
    tx = ox + 486
    d.polygon([(tx - 4, 92), (tx - 1, 40), (tx + 5, 40), (tx + 8, 92)], fill=TRUNK)
    d.polygon([(tx - 8, 93), (tx - 3, 86), (tx + 7, 86), (tx + 12, 93)], fill=TRUNK)
    d.line([(tx - 3, 90), (tx, 42)], fill=TRUNK_LIT)
    d.line([(tx + 1, 58), (tx - 12, 44)], fill=TRUNK, width=3)
    d.line([(tx + 3, 52), (tx + 16, 38)], fill=TRUNK, width=3)
    oak = [(28, 42, 10, 9), (-26, 44, 11, 9), (18, 28, 15, 13), (-20, 30, 15, 13), (6, 38, 14, 10), (-8, 40, 13, 10),
           (12, 12, 13, 12), (-10, 12, 14, 12), (0, 22, 16, 12), (2, 2, 11, 8)]
    # a lone apple tree in the hay field
    ax = ox + 147
    d.rectangle([ax - 1, 58, ax + 2, 90], fill=TRUNK)
    d.line([(ax - 1, 60), (ax - 1, 90)], fill=TRUNK_LIT)
    apple = [(-8, 50, 10, 8), (9, 50, 10, 8), (0, 42, 12, 9), (-3, 34, 8, 6)]
    # a tall poplar further along
    px = ox + 792
    d.rectangle([px - 1, 60, px + 2, 92], fill=TRUNK)
    d.line([(px - 1, 62), (px - 1, 92)], fill=TRUNK_LIT)
    poplar = [(0, 58, 7, 8), (1, 46, 9, 10), (-1, 34, 9, 11), (1, 22, 8, 10), (0, 11, 6, 9), (0, 3, 3, 5)]
    arr = np.array(img)
    _rim_blobs(arr, [(tx + bx, by, rx, ry) for (bx, by, rx, ry) in oak], base, lit, dark, (-2, -1), glint)
    _rim_blobs(arr, [(ax + bx, by, rx, ry) for (bx, by, rx, ry) in apple], base, lit, dark, (-2, -1), glint)
    _rim_blobs(arr, [(px + bx, by, rx, ry) for (bx, by, rx, ry) in poplar], base, lit, dark, (-2, -1), glint)
    img = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(img)
    for (fx, fy) in [(-8, 46), (6, 38), (11, 52), (-2, 54), (-13, 44), (2, 46)]:
        d.point((ax + fx, fy), fill="#e8583a")
        d.point((ax + fx, fy - 1), fill="#ff9a6a")
    return img


def _scn_bales(img: Image.Image, ox: int) -> Image.Image:
    d = ImageDraw.Draw(img)
    base, lit, dk, spiral, face = "#a8743a", "#e8a85a", "#6e4a36", "#8a5c34", "#d8a060"
    # round bales, end-on to the low sun: a lit spiral face and a shaded roll behind
    for (bx, by, r) in [(596, 70, 10), (636, 72, 9), (686, 69, 10), (228, 71, 9), (270, 70, 10)]:
        x = ox + bx
        d.rounded_rectangle([x - 1, by - r, x + r + 8, by + r], radius=r - 2, fill=base)
        d.line([(x + 2, by - r), (x + r + 4, by - r)], fill=lit)
        d.rounded_rectangle([x + 2, by + r - 3, x + r + 8, by + r], radius=2, fill=dk)
        d.line([(x + r + 4, by - r + 3), (x + r + 4, by + r - 2)], fill=spiral)
        d.ellipse([x - r + 1, by - r, x + r - 3, by + r], fill=face)
        d.ellipse([x - r + 1, by - r, x + r - 3, by + r], outline=spiral)
        d.arc([x - r * 0.55, by - r * 0.6, x + r * 0.4, by + r * 0.6], 30, 330, fill=spiral)
        d.arc([x - r * 0.3, by - r * 0.3, x + r * 0.15, by + r * 0.3], 200, 520, fill=spiral)
        d.arc([x - r + 1, by - r, x + r - 3, by + r], 120, 250, fill="#ffd08a")
    # a stack of square bales, two high, peeking over the wagon
    sx0 = ox + 736
    for (x0, y0) in [(sx0, 70), (sx0 + 16, 70), (sx0 + 8, 58)]:
        d.rectangle([x0, y0, x0 + 15, y0 + 11], fill=base)
        d.rectangle([x0, y0, x0 + 15, y0 + 1], fill=lit)
        d.rectangle([x0, y0, x0 + 1, y0 + 11], fill=lit)
        d.rectangle([x0 + 14, y0 + 2, x0 + 15, y0 + 11], fill=dk)
        d.rectangle([x0, y0 + 10, x0 + 15, y0 + 11], fill=dk)
        d.line([(x0 + 5, y0 + 2), (x0 + 5, y0 + 9)], fill=spiral)
        d.line([(x0 + 10, y0 + 2), (x0 + 10, y0 + 9)], fill=spiral)
    return img


def _scn_bushes(img: Image.Image, ox: int) -> Image.Image:
    base, lit, dark, glint = LEAF
    arr = np.array(img)
    for (bx, by, parts) in [(410, 90, [(-12, -6, 9, 7), (12, -6, 9, 7), (0, -9, 11, 9)]), (452, 91, [(-6, -5, 7, 6), (5, -7, 8, 7)]),
                            (892, 90, [(-10, -6, 8, 7), (14, -5, 7, 6), (2, -9, 10, 9)]), (40, 91, [(-5, -5, 7, 6), (5, -6, 7, 6)]),
                            (330, 91, [(-4, -5, 6, 5), (4, -4, 6, 5)])]:
        _rim_blobs(arr, [(ox + bx + px, by + py, rx, ry) for (px, py, rx, ry) in parts], base, lit, dark, (-2, -1), glint)
    img = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(img)
    for (fx, fy) in [(404, 82), (416, 78), (896, 82), (884, 86), (40, 86), (422, 86), (906, 86)]:
        d.point((ox + fx, fy), fill="#f090a8")
    return img


FENCE_RUNS = [(-96, 320), (544, 864)]


def _scn_fence(img: Image.Image, ox: int) -> Image.Image:
    d = ImageDraw.Draw(img)
    post, post_lit, post_dk = "#5a3c3c", "#d08a5a", "#3a2834"
    rail, rail_lit = "#634440", "#c08058"
    for (x0, x1) in FENCE_RUNS:
        for ry in (62, 72):
            d.rectangle([ox + x0, ry, ox + x1 + 3, ry + 2], fill=rail)
            d.line([(ox + x0, ry), (ox + x1 + 3, ry)], fill=rail_lit)
        for x in range(x0, x1 + 1, 32):
            px = ox + x
            d.rectangle([px, 57, px + 3, 93], fill=post)
            d.line([(px, 57), (px, 93)], fill=post_lit)
            d.line([(px + 3, 58), (px + 3, 93)], fill=post_dk)
            d.polygon([(px, 57), (px + 1, 55), (px + 3, 57)], fill=post_lit)
    return img


def _scn_mailbox(img: Image.Image, ox: int) -> Image.Image:
    d = ImageDraw.Draw(img)
    x = ox + 372
    _post(d, x + 5, 64, 93, 3, "#5a3c3c", "#d08a5a", "#3a2834")
    d.rectangle([x, 56, x + 13, 64], fill="#6e6c7e")
    d.pieslice([x, 52, x + 13, 62], 180, 360, fill="#6e6c7e")
    d.line([(x, 57), (x, 64)], fill="#e8b890")
    d.arc([x, 52, x + 13, 62], 180, 250, fill="#f0c8a0")
    d.rectangle([x + 13, 55, x + 13, 64], fill="#4a4858")
    d.rectangle([x + 1, 64, x + 13, 64], fill="#4a4858")
    # flag up: mail's here
    d.rectangle([x + 10, 50, x + 10, 60], fill="#3a2834")
    d.rectangle([x + 11, 50, x + 15, 53], fill="#e04a3a")
    d.point((x + 11, 50), fill="#ff8a6a")
    return img


def _scn_verge(img: Image.Image, ox: int) -> Image.Image:
    d = ImageDraw.Draw(img)
    base, lit, dk = "#4a5034", "#b8a050", "#343a2c"
    d.rectangle([ox, 89, ox + SW - 1, 95], fill=base)
    d.rectangle([ox, 94, ox + SW - 1, 95], fill="#3e4230")
    rng = random.Random(331)
    for x in range(0, SW, 2):
        h = rng.randint(2, 7)
        lean = rng.choice([-1, 0, 0, 1])
        col = rng.choice([base, base, dk, "#5a5e3a"])
        d.line([(ox + x, 90), (ox + x + lean, 90 - h)], fill=col)
        if rng.random() < 0.45:
            d.point((ox + x + lean, 90 - h), fill=lit)
    for _ in range(70):
        x = rng.randint(0, SW - 1)
        y = rng.randint(85, 92)
        d.point((ox + x, y), fill=rng.choice(["#ffe07a", "#f7f0e0", "#f090a8", "#c8a0ff"]))
    for x in range(0, SW, 3):
        if rng.random() < 0.5:
            d.point((ox + x, 93), fill=dk)
    return img


def wagon_scenery() -> Image.Image:
    """960x96, tiles horizontally. The game scrolls it right-to-left behind the
    wagon with its bottom row on y=240."""
    big = Image.new("RGBA", (SW * 3, SH), (0, 0, 0, 0))
    # layer-major, so a later layer of one copy never lands under an earlier
    # layer of its neighbour where they meet at the seam
    for layer in (_scn_bales, _scn_trees, _scn_bushes, _scn_fence, _scn_mailbox, _scn_verge):
        for rep in (0, 1, 2):
            big = layer(big, rep * SW)
    return big.crop((SW, 0, SW * 2, SH))


def _wheel_frame(k: int) -> Image.Image:
    """Wooden spoked wheel, iron tyre. 8 spokes plus 4 felloe joints and bolts,
    so the 22.5-degree steps read as clockwise travel (the wagon rolls right)."""
    n = 28
    cv = Canvas(n, n)
    c = 14.0
    yy, xx = np.indices((n, n))
    dx, dy = xx + 0.5 - c, yy + 0.5 - c
    r = np.hypot(dx, dy)
    rot = math.radians(k * 22.5)
    ang = np.arctan2(dy, dx)
    iron = Material("#5e5c6a", hi=0.4, sh=-0.3)
    felloe = Material("#a2683a", hi=0.3, sh=-0.3)
    spoke = Material("#d09a5e", hi=0.3, sh=-0.35)
    hubm = Material("#7a4a2c", hi=0.3, sh=-0.3)
    cap = Material("#8a8a96", hi=0.4, sh=-0.3)
    tyre = (r <= 13.0) & (r > 8.2)
    cv.put(tyre, iron, shade_top=1, shade_bottom=1)
    cv.put((r <= 11.0) & (r > 8.2), felloe, shade_top=1, shade_bottom=1)
    # felloe joints (dark) and tyre bolts (bright) every 90 degrees
    for j in range(4):
        a = rot + math.radians(22.5 + j * 90)
        ux, uy = math.cos(a), math.sin(a)
        for rr in (8.8, 9.6, 10.4):
            cv.put_flat(cv.pixels([(c + ux * rr - 0.5, c + uy * rr - 0.5)]) & (r > 8.2) & (r <= 11.0), INK)
        bx, by = c + ux * 12.0 - 0.5, c + uy * 12.0 - 0.5
        cv.put_flat(cv.pixels([(bx, by)]), (236, 226, 206, 255))
    # spokes: 8 of them, each a lit wooden rod with a shaded trailing side
    sp = np.zeros((n, n), dtype=bool)
    for j in range(8):
        a = rot + math.radians(j * 45)
        ux, uy = math.cos(a), math.sin(a)
        along = dx * ux + dy * uy
        perp = -dx * uy + dy * ux
        sp |= (along > 2.5) & (along < 8.6) & (np.abs(perp) <= 0.75)
    sp &= r <= 8.6
    cv.put(sp, spoke, shade_top=0, shade_bottom=1)
    # the felloe keeps its inner ink edge between the spokes
    cv.put_flat((r > 7.4) & (r <= 8.2) & ~sp, INK)
    hub = r <= 3.3
    cv.put(hub, hubm, shade_top=1, shade_bottom=1)
    cv.put(r <= 1.6, cap, outline=False, shade_top=0, shade_bottom=0)
    a = rot + math.radians(22.5)
    cv.put_flat(cv.pixels([(c + math.cos(a) * 2.4 - 0.5, c + math.sin(a) * 2.4 - 0.5)]), INK)
    return cv.image()


def wagon_wheel() -> Image.Image:
    return _strip([_wheel_frame(i) for i in range(4)])


def _ik(hx, hy, fx, fy, l1, l2, bend):
    """Two-bone joint: bend=+1 puts the knee forward (+x), -1 behind."""
    ddx, ddy = fx - hx, fy - hy
    dist = max(0.01, math.hypot(ddx, ddy))
    dist_c = min(dist, l1 + l2 - 0.01)
    a = (l1 * l1 - l2 * l2 + dist_c * dist_c) / (2 * dist_c)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    mx, my = hx + ddx * a / dist, hy + ddy * a / dist
    px, py = -ddy / dist, ddx / dist
    if px * bend < 0:
        px, py = -px, -py
    return mx + px * h, my + py * h


def _horse_frame(f: int) -> Image.Image:
    """72x56 draft horse facing right, trotting. Hooves stand on row 54 (ink on
    55); the traces leave the frame's left edge at wagon-bed height."""
    fw, fh = 72, 56
    cv = Canvas(fw, fh)
    coat = Material("#8e5430", hi=0.28, sh=-0.25)
    far = Material("#6a3c24", hi=0.2, sh=-0.2)
    mane = Material("#34221c", hi=0.3, sh=-0.2)
    feath = Material("#f0e6d2", hi=0.3, sh=-0.22)
    feath_far = Material("#cfc2ae", hi=0.2, sh=-0.2)
    hoof = Material("#3a302c", flat=True)
    muzzle = Material("#c0968a", hi=0.3, sh=-0.2)
    leather = Material("#4a302a", hi=0.3, sh=-0.2)
    pad = Material("#c03a30", hi=0.3, sh=-0.3)
    brass = Material("#eab848", hi=0.35, sh=-0.3)
    blaze = (246, 238, 222, 255)
    b = [0, -1, 0, -1][f]
    ground = 54
    # trot: diagonal pairs move together. (foot dx from hip, lift) per leg
    st, lift_hi, push, reach = (0, 0), (8, 6), (-5, 2), (6, 2)
    st_h, lift_h, push_h, reach_h = (-1, 0), (-6, 6), (-6, 2), (3, 2)
    NF = [st, push, lift_hi, reach][f]
    FF = [lift_hi, reach, st, push][f]
    NH = [lift_h, reach_h, st_h, push_h][f]
    FH = [st_h, push_h, lift_h, reach_h][f]

    def leg(hx, hy, foot, near, fore):
        fx, fy = hx + foot[0], ground - foot[1]
        kx, ky = _ik(hx, hy, fx, fy, 13.0, 12.0, 1 if fore else -1)
        m = cv.thick_line(hx, hy, kx, ky, 6 if near else 5) | cv.thick_line(kx, ky, fx, fy - 3, 4)
        cv.put(m, coat if near else far, shade_top=0, shade_bottom=0)
        tuft = cv.ellipse(fx - 3, fy - 6, fx + 3, fy - 1) | cv.rect(fx - 3, fy - 2, fx + 3, fy - 1)
        fm = feath if near else feath_far
        cv.put(tuft, fm, shade_top=1, shade_bottom=0)
        cv.put_flat(cv.pixels([(fx - 2, fy - 4), (fx + 1, fy - 3), (fx + 2, fy - 2)]), fm.sh)
        cv.put(cv.rect(fx - 3, fy - 1, fx + 3, fy), hoof, shade_top=0, shade_bottom=0)

    # far side first
    leg(48, 28 + b, FF, False, True)
    leg(21, 27 + b, FH, False, False)
    # tail streaming back in the wind
    tw = [0, 1, 2, 1][f]
    tail = cv.poly([(14, 16 + b), (8, 16 + b), (3, 20 + b + tw), (1, 27 + b + tw), (2, 37 + b), (5, 33 + b + tw), (8, 26 + b), (13, 23 + b)])
    cv.put(tail, mane, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.thick_line(12, 18 + b, 4, 25 + b + tw, 1) & tail, mane.hi)
    cv.put_flat(cv.thick_line(9, 21 + b, 4, 33 + b, 1) & tail, mane.sh)
    leg(45, 28 + b, NF, True, True)
    leg(19, 27 + b, NH, True, False)
    # barrel, rump and chest, one piece with the thick arched neck
    body = cv.ellipse(10, 13 + b, 32, 32 + b) | cv.rrect(18, 14 + b, 50, 32 + b, 7) | cv.ellipse(38, 12 + b, 57, 33 + b)
    neck = cv.poly([(40, 16 + b), (47, 10 + b), (56, 6), (62, 5), (63, 12), (59, 20 + b), (57, 28 + b), (48, 29 + b)])
    cv.put(body | neck, coat, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.thick_line(13, 19 + b, 12, 28 + b, 1) & body, coat.sh)
    cv.put_flat(cv.thick_line(49, 22 + b, 52, 30 + b, 1) & body, coat.sh)
    # the big friendly head
    head = cv.poly([(56, 8), (60, 4), (65, 4), (71, 13), (71, 19), (68, 21), (62, 20), (57, 14)])
    cv.put(head, coat, shade_top=1, shade_bottom=1)
    cv.put(head & cv.rect(67, 13, 71, 22), muzzle, outline=False, shade_top=0, shade_bottom=1)
    cv.put_flat(cv.pixels([(63, 5), (64, 6), (64, 7), (65, 8), (65, 9), (66, 10), (66, 11), (67, 12), (67, 13)]), blaze)
    cv.put_flat(cv.pixels([(69, 16), (70, 16)]), (106, 60, 58, 255))
    cv.put_flat(cv.pixels([(67, 20), (68, 20), (69, 20)]), muzzle.sh)
    cv.put(cv.poly([(58, 6), (58, 2), (61, 4)]), coat, shade_top=0, shade_bottom=0)
    cv.put(cv.poly([(60, 5), (61, 1), (63, 4)]), far, shade_top=0, shade_bottom=0)
    # mane blowing back off the crest, forelock between the ears
    wave = [0, 1, 0, -1][f]
    strands = cv.blank()
    for i in range(6):
        t = i / 5
        rx, ry = 44 + t * 14, 13 + b * (1 - t) - t * 8
        ln = 8 - t * 3
        wv = wave * (1 if i % 2 else -1)
        strands |= cv.poly([(rx + 2, ry - 1), (rx - 1, ry - 2), (rx - ln, ry + 1 + wv), (rx - ln + 2, ry + 3 + wv), (rx + 1, ry + 2)])
    strands |= cv.poly([(45, 11 + b), (57, 4), (59, 6), (47, 14 + b)])
    cv.put(strands, mane, shade_top=1, shade_bottom=0)
    cv.put(cv.poly([(60, 4), (62, 3), (64, 8), (62, 7)]), mane, outline=False, shade_top=0, shade_bottom=0)
    # eye with a lash
    ex, ey = 63, 10
    eye = [(ex, ey), (ex + 1, ey), (ex, ey + 1), (ex + 1, ey + 1)]
    cv.put_flat(cv.pixels(eye), (255, 255, 255, 255))
    cv.put_flat(cv.pixels([(ex + 1, ey), (ex + 1, ey + 1), (ex - 1, ey - 1), (ex, ey - 1)]), INK)
    # bridle: cheek strap, noseband, a brass rosette
    cv.put_flat(cv.thick_line(61, 7, 65, 18, 1) & head & ~cv.pixels(eye + [(ex - 1, ey - 1), (ex, ey - 1)]), leather.base)
    cv.put_flat(cv.thick_line(65, 16, 71, 16, 1) & head, leather.base)
    cv.put_flat(cv.pixels([(61, 7)]), brass.hi)
    # the big padded collar and brass hames at the shoulders
    col_m = cv.poly([(46, 10 + b), (51, 8 + b), (56, 19 + b), (59, 30 + b), (54, 32 + b), (51, 21 + b)])
    cv.put(col_m, pad, shade_top=1, shade_bottom=1)
    hame = cv.thick_line(48, 8 + b, 55, 30 + b, 1)
    cv.put(hame & ~cv.rect(0, 0, 71, 7 + b), brass, outline=False, shade_top=0, shade_bottom=0)
    cv.put(cv.rect(47, 5 + b, 49, 7 + b), brass, shade_top=1, shade_bottom=0)
    # back pad, belly band, breeching, and the traces running back to the wagon
    cv.put(cv.rrect(28, 12 + b, 35, 14 + b, 1), leather, shade_top=1, shade_bottom=0)
    cv.put(cv.rect(30, 15 + b, 32, 32 + b) & body, leather, outline=False, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.thick_line(15, 18 + b, 13, 27 + b, 1) & body, leather.base)
    trace = cv.thick_line(53, 24 + b, 18, 25 + b, 2) | cv.thick_line(18, 25 + b, 0, 34, 2)
    on_body = trace & (body | neck)
    cv.put(trace & ~on_body, leather, shade_top=1, shade_bottom=0)
    cv.put_flat(on_body, leather.base)
    cv.put_flat(on_body & ~_shift(on_body, 0, -1), leather.hi)
    cv.put(cv.rect(52, 23 + b, 54, 25 + b), brass, shade_top=0, shade_bottom=0)
    return cv.image()


def wagon_horse() -> Image.Image:
    return _strip([_horse_frame(i) for i in range(4)])


def _leaf(cv: Canvas, x: float, y: float, ang: float, ln: float = 8, wd: float = 4) -> tuple:
    """Almond leaf from its stalk at (x, y) pointing at ang degrees (90 = down)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    mx, my = x + ux * ln * 0.45, y + uy * ln * 0.45
    m = cv.poly([(x, y), (mx + px * wd / 2, my + py * wd / 2), (x + ux * ln, y + uy * ln), (mx - px * wd / 2, my - py * wd / 2)])
    rib = cv.thick_line(x + ux, y + uy, x + ux * ln * 0.7, y + uy * ln * 0.7, 1)
    return m, rib


def wagon_branch() -> Image.Image:
    """80x24 low branch, thick end on the right, leaves hanging all along. The bark
    base is #6b4128, the flat colour stage_wagon.gd uses for the limb it draws
    down from the top of the screen to this branch's right end."""
    cv = Canvas(80, 24)
    bark = Material("#6b4128", hi=0.3, sh=-0.3)
    back = Material("#3e8436", hi=0.25, sh=-0.3)
    front = Material("#5aa640", hi=0.3, sh=-0.3)

    def cy(x):
        return 8.5 + 2.5 * math.sin((x / 79.0) * math.pi * 0.9)

    def leaves(spec, mat):
        for (x, ang, ln, wd, dy) in spec:
            m, rib = _leaf(cv, x, cy(x) + dy, ang, ln, wd)
            cv.put(m, mat, shade_top=1, shade_bottom=1)
            cv.put_flat(rib & m, mat.sh)

    leaves([(14, 250, 8, 4, -1), (30, 282, 8, 4, -1), (47, 258, 9, 4, -1), (64, 292, 8, 4, -1),
            (23, 122, 9, 5, 1), (54, 68, 9, 5, 1), (70, 118, 8, 4, 1)], back)
    limb = cv.blank()
    for x in range(2, 80):
        th = 1.0 + 4.2 * (x / 79.0) ** 1.2
        c = cy(x)
        limb |= cv.rect(x, round(c - th / 2), x, round(c + th / 2))
    twigs = cv.thick_line(24, cy(24), 20, 3, 1) | cv.thick_line(42, cy(42) + 1, 45, 20, 1) | cv.thick_line(8, cy(8), 3, 14, 1)
    cv.put(limb | twigs, bark, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(56, round(cy(56))), (57, round(cy(57))), (70, round(cy(70)) + 1), (71, round(cy(71)) + 1), (34, round(cy(34)))]) & limb, bark.sh)
    leaves([(3, 150, 7, 4, 0), (17, 104, 9, 5, 1), (29, 58, 8, 4, 1), (37, 116, 9, 5, 1), (46, 84, 8, 4, 1),
            (59, 128, 8, 4, 1), (67, 92, 8, 5, 1), (76, 44, 7, 4, 1), (35, 232, 7, 4, -1), (58, 300, 7, 4, -1), (20, 3, 6, 3, -8)], front)
    # a couple of little red berries
    cv.put(cv.rect(51, 14, 52, 15) | cv.rect(26, 16, 27, 17), Material("#e04a3a", hi=0.4, sh=-0.2), shade_top=1, shade_bottom=0)
    return cv.image()


_SIGN_GLYPHS = {
    "F": ["###", "#..", "##.", "#..", "#.."],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "2": ["##.", "..#", ".#.", "#..", "###"],
    "I": ["#", "#", "#", "#", "#"],
}


def _sign_text(cv: Canvas, x: int, y: int, s: str, col):
    pts = []
    for ch in s:
        if ch == " ":
            x += 2
            continue
        g = _SIGN_GLYPHS[ch]
        for ry, row in enumerate(g):
            for rx, v in enumerate(row):
                if v == "#":
                    pts.append((x + rx, y + ry))
        x += len(g[0]) + 1
    cv.put_flat(cv.pixels(pts), col)


def wagon_sign() -> Image.Image:
    """24x44 roadside signpost; the post's bottom row is the frame's bottom row."""
    cv = Canvas(24, 44)
    wood = Material("#9a6a40", hi=0.3, sh=-0.3)
    board = Material("#f0e2c4", hi=0.25, sh=-0.25)
    paint = (184, 53, 45, 255)
    post = cv.rect(10, 16, 13, 43)
    cv.put(post, wood, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.rect(10, 16, 10, 43), wood.hi)
    cv.put_flat(cv.rect(13, 16, 13, 43), wood.sh)
    cv.put_flat(cv.pixels([(11, 26), (12, 27), (11, 35), (12, 38)]), wood.sh)
    arrow = cv.poly([(1, 2), (18, 2), (22, 9.5), (18, 17), (1, 17)]) & cv.rect(1, 2, 22, 17)
    cv.put(arrow, board, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(3, 3), (9, 16), (15, 3), (20, 10)]) & arrow, board.sh)
    _sign_text(cv, 2, 5, "FARM", paint)
    _sign_text(cv, 5, 11, "2 MI", paint)
    cv.put_flat(cv.pixels([(11, 3), (12, 3), (11, 16), (12, 16)]), (90, 86, 98, 255))
    return cv.image()


# ===========================================================================
# 2. THE FROZEN POND
# ===========================================================================

def _pine(d: ImageDraw.ImageDraw, x: int, base: int, h: int, w: int, col, dk, snow, snow_dk, trunk="#4a3a3e"):
    tiers = max(3, h // 16)
    d.rectangle([x - 1, base - 6, x + 1, base], fill=trunk)
    top = base - h
    for i in range(tiers):
        t0 = top + (h - 6) * i / tiers * 0.92
        t1 = top + (h - 6) * (i + 1) / tiers + 2
        hw = w * (0.35 + 0.65 * (i + 1) / tiers)
        d.polygon([(x, t0), (x - hw, t1), (x + hw, t1)], fill=col)
        d.polygon([(x, t0), (x + hw, t1), (x + hw * 0.3, t1)], fill=dk)
        # snow resting on the bough: a lumpy band just above the tier's lower edge
        sy = t1 - 2
        d.line([(x - hw + 2, sy), (x + hw - 2, sy)], fill=snow)
        d.line([(x - hw + 3, sy - 1), (x + hw * 0.2, sy - 1)], fill=snow)
        d.line([(x + hw * 0.2, sy - 1), (x + hw - 3, sy - 1)], fill=snow_dk)
        d.point((x - hw + 1, sy + 1), fill=snow)
    d.polygon([(x - 2, top + 3), (x, top - 1), (x + 2, top + 3)], fill=snow)


def _snow_barn(d: ImageDraw.ImageDraw, x: int, base: int, w: int, h: int):
    red, dark, trim = "#9a4448", "#7c363e", "#dcd8de"
    snow, snow_dk, ice, ice_hi = "#e2e8f2", "#aebcd2", "#b4dcee", "#f0faff"
    wall_top = base - h
    cx = x + w // 2
    apex_y = wall_top - 36
    d.rectangle([x, wall_top, x + w, base], fill=red)
    for i in range(x + 3, x + w, 6):
        d.line([(i, wall_top), (i, base)], fill=dark)
    d.polygon([(x - 7, wall_top + 3), (cx, apex_y - 2), (x + w + 7, wall_top + 3)], fill="#5a3a44")
    d.polygon([(x + 2, wall_top + 1), (cx, apex_y + 5), (x + w - 2, wall_top + 1)], fill=red)
    for i in range(x + 5, x + w - 3, 6):
        top_y = wall_top - (1 - abs(i - cx) / (w / 2 + 2)) * (wall_top - apex_y - 6)
        d.line([(i, wall_top), (i, top_y)], fill=dark)
    # thick snow along both slopes of the roof, drooping over the eaves
    for s in (-1, 1):
        ex = cx + s * (w // 2 + 8)
        d.polygon([(cx, apex_y - 6), (ex, wall_top - 1), (ex, wall_top + 3), (cx, apex_y - 1)], fill=snow)
        d.polygon([(cx, apex_y - 1), (ex, wall_top + 3), (ex, wall_top + 4), (cx, apex_y + 1)], fill=snow_dk)
        d.ellipse([ex - 5, wall_top - 2, ex + 3, wall_top + 5], fill=snow)
    d.ellipse([cx - 4, apex_y - 8, cx + 4, apex_y - 2], fill=snow)
    # icicles hanging off the lower roof edge
    rng = random.Random(211)
    for s in (-1, 1):
        for k in range(12):
            t = 0.3 + k * 0.058
            ix = cx + s * (w // 2 + 8) * t
            iy = apex_y + (wall_top + 4 - apex_y) * t + 1
            ln = rng.randint(3, 8)
            d.polygon([(ix - 1, iy), (ix + 1, iy), (ix, iy + ln)], fill=ice)
            d.point((ix - 1 if s < 0 else ix, iy + 1), fill=ice_hi)
    # hayloft door with warm light, big doors with an X brace
    d.rectangle([cx - 8, wall_top - 16, cx + 8, wall_top - 1], fill=trim)
    d.rectangle([cx - 6, wall_top - 14, cx + 6, wall_top - 1], fill="#ffcf7a")
    d.rectangle([cx - 6, wall_top - 14, cx + 6, wall_top - 12], fill="#e8a458")
    d.line([(cx, wall_top - 14), (cx, wall_top - 1)], fill=trim)
    d.polygon([(cx - 10, wall_top - 17), (cx, wall_top - 23), (cx + 10, wall_top - 17)], fill=snow)
    for k in range(-6, 7, 3):
        d.polygon([(cx + k - 1, wall_top - 17), (cx + k + 1, wall_top - 17), (cx + k, wall_top - 13 + (k % 2))], fill=ice)
    dw, dh = 36, 34
    dx0, dy0 = cx - dw // 2, base - dh
    d.rectangle([dx0, dy0, dx0 + dw, base], fill=trim)
    d.rectangle([dx0 + 3, dy0 + 3, dx0 + dw - 3, base], fill=red)
    d.line([(dx0 + 3, dy0 + 3), (dx0 + dw - 3, base)], fill=trim, width=2)
    d.line([(dx0 + dw - 3, dy0 + 3), (dx0 + 3, base)], fill=trim, width=2)
    d.line([(cx, dy0), (cx, base)], fill=trim, width=2)
    d.rectangle([x, wall_top, x + 2, base], fill=trim)
    d.rectangle([x + w - 2, wall_top, x + w, base], fill=trim)
    # snow drifted against the wall
    d.polygon([(x - 6, base), (x + 4, base - 8), (x + 14, base - 5), (x + 22, base)], fill=snow_dk)
    d.polygon([(x + w - 20, base), (x + w - 8, base - 7), (x + w + 6, base)], fill=snow_dk)


def _snowman(d: ImageDraw.ImageDraw, x: int, base: int):
    snow, snow_dk, snow_hi = "#e6ecf4", "#aab8d0", "#ffffff"
    for (cy, r) in [(base - 8, 9), (base - 22, 7), (base - 33, 5)]:
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=snow_dk)
        d.ellipse([x - r, cy - r, x + r - 2, cy + r - 2], fill=snow)
        d.point((x - r // 2, cy - r // 2), fill=snow_hi)
    hy = base - 33
    # coal eyes, carrot nose, a smile
    d.point((x - 2, hy - 1), fill="#2a2432")
    d.point((x + 1, hy - 1), fill="#2a2432")
    d.polygon([(x, hy + 1), (x + 5, hy + 2), (x, hy + 2)], fill="#f08a30")
    for (sx, sy) in [(-2, 3), (-1, 4), (0, 4), (1, 4), (2, 3)]:
        d.point((x + sx - 1, hy + sy), fill="#4a4050")
    # top hat and a red scarf with a tail blowing out
    d.rectangle([x - 5, hy - 5, x + 5, hy - 4], fill="#2e2a3a")
    d.rectangle([x - 3, hy - 11, x + 3, hy - 5], fill="#2e2a3a")
    d.rectangle([x - 3, hy - 7, x + 3, hy - 6], fill="#c8403c")
    d.rectangle([x - 5, hy + 5, x + 5, hy + 7], fill="#d0463e")
    d.polygon([(x + 3, hy + 6), (x + 9, hy + 12), (x + 6, hy + 13), (x + 2, hy + 8)], fill="#d0463e")
    d.line([(x + 4, hy + 9), (x + 7, hy + 12)], fill="#a8322e")
    # buttons and stick arms
    for by in (base - 25, base - 21, base - 17):
        d.point((x, by), fill="#2a2432")
    d.line([(x - 6, base - 23), (x - 15, base - 30)], fill="#6a4a3a")
    d.line([(x - 12, base - 28), (x - 14, base - 33)], fill="#6a4a3a")
    d.line([(x + 6, base - 23), (x + 14, base - 27)], fill="#6a4a3a")
    d.line([(x + 11, base - 26), (x + 13, base - 22)], fill="#6a4a3a")


def frozen_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 214, ["#6a7aa6", "#8494bc", "#a4acc8", "#c6c0d4", "#e2c8d2", "#f0ccd0"])
    img = to_img(arr)
    # low pink sun going down behind the far hills
    sx, sy, sr = 410, 176, 16
    img = _halo(img, sx, sy, sr, [(18, "#e6c2d0", 0.4), (10, "#f2d0d6", 0.5), (4, "#fadcdc", 0.6)])
    d = ImageDraw.Draw(img)
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill="#fff0ea")
    d.ellipse([sx - sr + 3, sy - sr + 4, sx + sr, sy + sr], fill="#ffe2dc")
    # soft snow-cloud banks, their bellies catching the pink
    arr = np.array(img)
    _dusk_cloud(arr, 24, 34, 120, 21, "#8a98c0", "#b8b8d6", "#7c8ab6", 1.0, "#d2c8e0")
    _dusk_cloud(arr, 250, 22, 150, 22, "#8290ba", "#b0b2d2", "#7684b0", 1.1, "#cac2dc")
    _dusk_cloud(arr, 170, 70, 80, 23, "#a2a8c8", "#d4c4da", "#96a0c2", 0.7, "#ecd2dc")
    _dusk_cloud(arr, 372, 88, 90, 24, "#b0b0cc", "#ecccd8", "#a4a8c6", 0.6, "#fadce0")
    _dusk_cloud(arr, 40, 104, 60, 25, "#b4b2cc", "#e6cad8", "#aaaac8", 0.45, "#f4d8e0")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    for (cx, cy, w_) in [(110, 98, 60), (292, 104, 50), (420, 96, 44)]:
        d.rectangle([cx, cy, cx + w_, cy], fill="#d6c8d8")
        d.rectangle([cx + 10, cy + 1, cx + w_ - 8, cy + 1], fill="#e6d0da")
    arr = np.array(img)
    hills(arr, 190, 12, "#b4bcd4", 221, 0.8, "#dcd6e4")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    rng = random.Random(223)
    for x in range(150, 470, 7):
        if rng.random() < 0.55:
            _pine(d, x + rng.randint(-2, 2), 196 + rng.randint(-2, 3), rng.randint(12, 20), rng.randint(4, 6), "#8a98b4", "#7a88a6", "#c8d0e2", "#b0bad0", "#7a7e96")
    arr = np.array(img)
    hills(arr, 204, 7, "#a4b0c8", 227, 1.3, "#ccd2e2")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # a farmhouse over the hill with the fire going
    fx, fb = 350, 200
    d.rectangle([fx, fb - 13, fx + 20, fb], fill="#8a8aa6")
    d.rectangle([fx + 16, fb - 13, fx + 20, fb], fill="#7a7c9a")
    d.polygon([(fx - 3, fb - 12), (fx + 10, fb - 22), (fx + 23, fb - 12)], fill="#dfe6f0")
    d.line([(fx - 3, fb - 12), (fx + 23, fb - 12)], fill="#b4c0d4")
    d.rectangle([fx + 14, fb - 24, fx + 16, fb - 17], fill="#6e6e8a")
    d.rectangle([fx + 14, fb - 25, fx + 16, fb - 25], fill="#e8eef6")
    d.rectangle([fx + 4, fb - 9, fx + 7, fb - 6], fill="#ffd890")
    d.rectangle([fx + 11, fb - 9, fx + 14, fb - 6], fill="#ffc878")
    for k, (ox, oy, r) in enumerate([(16, -29, 2), (18, -34, 2.5), (16, -40, 3), (19, -47, 3.5)]):
        d.ellipse([fx + ox - r, fb + oy - r, fx + ox + r, fb + oy + r], fill=_mix("#dcdcec", "#c4c4dc", k / 3))
    # the barn on the left, pines crowding the right
    _snow_barn(d, 6, 220, 84, 52)
    for (px, pb, ph, pw) in [(466, 222, 118, 22), (438, 216, 84, 16), (116, 212, 50, 11), (134, 214, 36, 9), (484, 218, 60, 12)]:
        _pine(d, px, pb, ph, pw, "#3e6464", "#2e5054", "#dee6f0", "#b4c2d6", "#4a3a3e")
    # far shore: a snowy strip with a fence and the snowman
    a = np.array(img)
    _vband(a, 96, 206, 432, 214, ["#c8d0e2", "#b8c4da"], step=3)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    d.line([(96, 206), (432, 206)], fill="#dcdeea")
    post, post_dk, cap = "#6e5e62", "#54464e", "#e8eef6"
    for fx in range(150, 344, 24):
        d.rectangle([fx, 194, fx + 2, 212], fill=post)
        d.rectangle([fx + 2, 194, fx + 2, 212], fill=post_dk)
        d.ellipse([fx - 1, 191, fx + 3, 195], fill=cap)
    for ry in (199, 205):
        d.line([(150, ry), (344, ry)], fill=post)
        d.line([(150, ry - 1), (344, ry - 1)], fill=cap)
    _snowman(d, 240, 214)
    # frozen reeds and cattails poking through at the shore
    for (rx, n) in [(124, 6), (352, 7), (296, 3)]:
        r2 = random.Random(rx)
        for k in range(n):
            x = rx + k * 3 + r2.randint(-1, 1)
            top = 196 + r2.randint(0, 8)
            d.line([(x, 213), (x + r2.choice([-1, 0, 1]), top)], fill="#8a7466")
            if k % 3 == 1:
                d.rectangle([x, top - 3, x + 1, top + 1], fill="#6a4a3e")
                d.point((x, top - 3), fill="#f0f4fa")
    # the far half of the pond: grey-blue ice with skate scratches
    a = np.array(img)
    _vband(a, 0, 214, W, 226, ["#9eb2ca", "#8ea4c0", "#8298b8"], step=2)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    d.line([(0, 214), (W, 214)], fill="#c4d2e2")
    rng = random.Random(229)
    for _ in range(18):
        x0 = rng.randint(0, W - 30)
        y0 = rng.randint(216, 224)
        ln = rng.randint(10, 34)
        d.arc([x0, y0 - 2, x0 + ln, y0 + 2], 0 if rng.random() < 0.5 else 180, 180 if rng.random() < 0.5 else 360, fill="#b4c6da")
    for (x0, y0, ln) in [(60, 218, 30), (200, 221, 44), (330, 217, 26), (420, 222, 40)]:
        d.line([(x0, y0), (x0 + ln, y0)], fill="#d4e2ee")
    _ground(d, 226, "#6c7c9c", 0, W, 50)
    return img


def icicle() -> Image.Image:
    cv = Canvas(8, 18)
    ice = Material("#a6dcf2", hi=0.5, sh=-0.25)
    m = cv.poly([(1, 1), (6, 1), (5.5, 5), (4.8, 9), (4.2, 13), (3.6, 16.5), (3.0, 16.5), (2.4, 12), (2.2, 8), (1.4, 4)])
    m |= cv.rect(1, 1, 6, 2)
    cv.put(m, ice, shade_top=1, shade_bottom=1)
    cv.put_flat(m & cv.rect(5, 2, 6, 17) & ~cv.rect(0, 0, 7, 2), ice.sh)
    cv.put_flat(cv.pixels([(2, 3), (2, 4), (2, 5), (3, 6), (3, 7), (3, 8), (3, 10), (3, 11)]) & m, (255, 255, 255, 255))
    cv.put_flat(cv.rect(1, 1, 6, 1), (244, 250, 255, 255))
    cv.put_flat(cv.pixels([(4, 1), (5, 2)]), (214, 234, 246, 255))
    return cv.image()


# ===========================================================================
# 3. THE PUMPKIN PATCH
# ===========================================================================

def _small_pumpkin(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, body="#c8662a", lit="#f09a44", dk="#8a3e24", stem="#5a7a34"):
    d.ellipse([x, y, x + w, y + h], fill=dk)
    d.ellipse([x, y, x + w - 1, y + h - 1], fill=body)
    d.ellipse([x + 1, y, x + w * 0.55, y + h * 0.45], fill=lit)
    if w >= 6:
        d.line([(x + w // 2, y + 1), (x + w // 2, y + h - 1)], fill=dk)
    d.line([(x + w // 2, y - 1), (x + w // 2 + 1, y - 2)], fill=stem)


def _jack(img: Image.Image, x: int, y: int, w: int, h: int, face: int) -> Image.Image:
    """A glowing jack-o'-lantern (cute), with a warm dithered glow on the soil."""
    glow = _mask(lambda g: g.ellipse([x - w, y - h * 0.6, x + w * 2, y + h * 1.6], fill=255))
    img = _dither(img, glow, "#6a3a44", 0.4)
    glow2 = _mask(lambda g: g.ellipse([x - w * 0.4, y - h * 0.2, x + w * 1.4, y + h * 1.3], fill=255))
    img = _dither(img, glow2, "#8a4a40", 0.45)
    d = ImageDraw.Draw(img)
    _small_pumpkin(d, x, y, w, h, "#e07a2a", "#ffaa4a", "#9a4a26")
    cx = x + w / 2
    ey = y + h * 0.35
    lit, deep = "#ffe27a", "#ffb03a"
    if face == 0:  # happy round eyes, big grin
        d.rectangle([cx - 3, ey, cx - 2, ey + 1], fill=lit)
        d.rectangle([cx + 2, ey, cx + 3, ey + 1], fill=lit)
        d.line([(cx - 3, ey + 3), (cx + 3, ey + 3)], fill=lit)
        d.line([(cx - 2, ey + 4), (cx + 2, ey + 4)], fill=deep)
    elif face == 1:  # triangle eyes, toothy smile
        d.polygon([(cx - 4, ey + 1), (cx - 1, ey + 1), (cx - 2.5, ey - 1)], fill=lit)
        d.polygon([(cx + 1, ey + 1), (cx + 4, ey + 1), (cx + 2.5, ey - 1)], fill=lit)
        d.line([(cx - 3, ey + 3), (cx + 3, ey + 3)], fill=lit)
        d.point((cx, ey + 4), fill=deep)
        d.point((cx - 2, ey + 4), fill=deep)
        d.point((cx + 2, ey + 4), fill=deep)
    else:  # winking
        d.line([(cx - 3, ey + 1), (cx - 2, ey + 1)], fill=lit)
        d.rectangle([cx + 2, ey, cx + 3, ey + 1], fill=lit)
        d.arc([cx - 3, ey + 1, cx + 3, ey + 4], 0, 180, fill=lit)
    return img


def _corn(d: ImageDraw.ImageDraw, x: int, base: int, h: int, seed: int, col="#8a7e58", dk="#6a5e48", lit="#b0a070"):
    rng = random.Random(seed)
    lean = rng.uniform(-2, 2)
    top = base - h
    d.line([(x, base), (x + lean, top)], fill=col)
    d.line([(x + 1, base), (x + 1 + lean, top + 4)], fill=dk)
    for k in range(4):
        ly = base - h * (0.25 + k * 0.18)
        s = 1 if k % 2 else -1
        lx = x + lean * (base - ly) / h
        d.line([(lx, ly), (lx + s * 5, ly - 3), (lx + s * 9, ly + 1)], fill=col if k % 2 else dk)
        d.point((lx + s * 5, ly - 3), fill=lit)
    d.line([(x + lean, top), (x + lean - 2, top - 4)], fill=lit)
    d.line([(x + lean, top), (x + lean + 2, top - 3)], fill=lit)
    if rng.random() < 0.6:
        cy = base - h * 0.5
        d.ellipse([x + 1, cy - 4, x + 4, cy + 2], fill="#c8a860")
        d.point((x + 2, cy - 3), fill="#e8d088")


def _corn_shock(d: ImageDraw.ImageDraw, x: int, base: int, h: int, col="#8a7a54", dk="#645646", lit="#b8a470"):
    w = h * 0.55
    d.polygon([(x, base - h), (x - w, base), (x + w, base)], fill=col)
    d.polygon([(x, base - h), (x + w, base), (x + w * 0.3, base)], fill=dk)
    for k in range(-int(w), int(w) + 1, 3):
        d.line([(x, base - h + 4), (x + k, base)], fill=dk if k > 0 else lit)
    d.line([(x - w * 0.55, base - h * 0.45), (x + w * 0.55, base - h * 0.45)], fill="#5a4a3a")
    for k in (-2, 0, 2):
        d.line([(x, base - h), (x + k * 2, base - h - 5)], fill=lit)


def _bare_tree(d: ImageDraw.ImageDraw, x: int, base: int, col, hi):
    """Spooky-cute: a wobbly trunk, curly branch tips, a round knot hole."""
    d.polygon([(x - 9, base), (x - 5, base - 10), (x - 4, base - 70), (x + 1, base - 104), (x + 5, base - 70), (x + 6, base - 10), (x + 11, base)], fill=col)
    d.line([(x - 4, base - 10), (x - 3, base - 70)], fill=hi)

    def branch(pts, w_):
        d.line(pts, fill=col, width=w_)

    branch([(x - 2, base - 60), (x - 16, base - 74), (x - 26, base - 78), (x - 34, base - 90)], 3)
    branch([(x - 22, base - 77), (x - 28, base - 70), (x - 36, base - 70)], 2)
    branch([(x + 2, base - 74), (x + 14, base - 90), (x + 16, base - 102), (x + 26, base - 110)], 3)
    branch([(x + 13, base - 88), (x + 24, base - 88), (x + 30, base - 96)], 2)
    branch([(x, base - 96), (x - 8, base - 112), (x - 6, base - 124)], 2)
    branch([(x - 4, base - 44), (x - 14, base - 50), (x - 18, base - 58)], 2)
    # curls at the tips
    for (cx, cy, r, a0, a1) in [(x - 37, base - 93, 3, 90, 400), (x - 38, base - 67, 2, 180, 470), (x + 28, base - 113, 3, 180, 480),
                                (x + 32, base - 99, 2, 90, 380), (x - 4, base - 127, 3, 200, 500), (x - 20, base - 61, 2, 0, 290)]:
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=col, width=1)
    d.ellipse([x - 3, base - 48, x + 3, base - 40], fill="#140e22")
    d.ellipse([x - 2, base - 46, x + 1, base - 43], fill="#ffd060")
    d.point((x, base - 45), fill="#140e22")
    d.point((x - 1, base - 45), fill="#ffd060")


def _scarecrow(d: ImageDraw.ImageDraw, x: int, bar_y: int, base: int):
    """Stands at x with its crossbar under the plank whose top is bar_y."""
    wood, wood_dk = "#7a5a44", "#5a4034"
    shirt, shirt_dk, plaid = "#b84a4a", "#8a3440", "#d8786a"
    denim, denim_dk, patch = "#4a5a96", "#38447a", "#c8a04a"
    straw, straw_dk = "#e8c262", "#b8923e"
    sack, sack_dk, sack_lt = "#c8a47a", "#9e7c5c", "#dcbc92"
    # the post, all the way to the ground
    d.rectangle([x - 2, bar_y - 6, x + 1, base], fill=wood)
    d.line([(x + 1, bar_y), (x + 1, base)], fill=wood_dk)
    # crossbar just under the plank (the game draws the plank over y bar_y-1..bar_y+4)
    d.rectangle([x - 38, bar_y + 1, x + 38, bar_y + 4], fill=wood_dk)
    # droopy flannel sleeves hanging off the bar
    for s in (-1, 1):
        x_in, x_out = x + s * 8, x + s * 34
        pts = [(x_in, bar_y + 3), (x_out, bar_y + 3), (x_out + s * 1, bar_y + 10), (x_in + s * 6, bar_y + 12), (x_in, bar_y + 14)]
        d.polygon(pts, fill=shirt)
        d.line([(x_in + s * 2, bar_y + 11), (x_out, bar_y + 9)], fill=shirt_dk)
        for k in range(10, 32, 6):
            d.line([(x + s * k, bar_y + 4), (x + s * (k - 1), bar_y + 11)], fill=plaid)
        # straw hands poking out of the cuffs
        cx = x_out + s * 2
        for j in range(5):
            d.line([(cx, bar_y + 4 + j), (cx + s * (3 + (j % 2) * 2), bar_y + 6 + j * 2)], fill=straw if j % 2 else straw_dk)
    # torso: shirt, bib overalls with a patch, a rope belt of straw
    d.polygon([(x - 10, bar_y + 3), (x + 10, bar_y + 3), (x + 11, bar_y + 30), (x - 11, bar_y + 30)], fill=shirt)
    for k in (-6, 0, 6):
        d.line([(x + k, bar_y + 4), (x + k, bar_y + 20)], fill=plaid)
    d.line([(x - 10, bar_y + 12), (x + 10, bar_y + 12)], fill=shirt_dk)
    d.rectangle([x - 8, bar_y + 18, x + 8, bar_y + 40], fill=denim)
    d.line([(x - 7, bar_y + 4), (x - 6, bar_y + 18)], fill=denim)
    d.line([(x + 6, bar_y + 4), (x + 5, bar_y + 18)], fill=denim)
    d.point((x - 6, bar_y + 18), fill=patch)
    d.point((x + 5, bar_y + 18), fill=patch)
    d.rectangle([x + 1, bar_y + 26, x + 6, bar_y + 31], fill=patch)
    d.rectangle([x + 1, bar_y + 26, x + 6, bar_y + 26], fill="#e8c46a")
    d.line([(x + 8, bar_y + 18), (x + 8, bar_y + 40)], fill=denim_dk)
    # dangling trouser legs with straw at the ankles
    for (lx, ln) in [(x - 9, 24), (x + 2, 21)]:
        d.rectangle([lx, bar_y + 38, lx + 6, bar_y + 38 + ln], fill=denim)
        d.line([(lx + 6, bar_y + 38), (lx + 6, bar_y + 38 + ln)], fill=denim_dk)
        for j in range(4):
            d.line([(lx + 1 + j * 2, bar_y + 38 + ln), (lx + j * 2 + (j % 2), bar_y + 42 + ln)], fill=straw if j % 2 else straw_dk)
    d.rectangle([x + 2, bar_y + 46, x + 5, bar_y + 49], fill=patch)
    d.rectangle([x - 1, bar_y + 41, x + 1, base], fill=wood_dk)
    d.line([(x - 1, bar_y + 41), (x - 1, base)], fill=wood)
    # neck ruff of straw and the sack head above the plank
    hy = bar_y - 13
    for k in range(-6, 7, 2):
        d.line([(x + k, bar_y - 1), (x + k * 1.4, bar_y + 3)], fill=straw)
    d.ellipse([x - 9, hy - 10, x + 9, hy + 10], fill=sack_dk)
    d.ellipse([x - 9, hy - 10, x + 8, hy + 8], fill=sack)
    d.ellipse([x - 7, hy - 9, x - 1, hy - 3], fill=sack_lt)
    d.rectangle([x - 4, hy + 8, x + 4, hy + 11], fill=sack_dk)
    d.line([(x - 5, hy + 9), (x + 5, hy + 9)], fill="#7a5a3a")
    # button eyes with a glint, stitched smile, rosy cheeks, a triangle nose
    for ex in (x - 5, x + 2):
        d.rectangle([ex, hy - 3, ex + 2, hy - 1], fill="#2a2030")
        d.point((ex, hy - 3), fill="#f0e8ff")
    d.polygon([(x - 1, hy), (x + 1, hy), (x, hy + 2)], fill="#e8782c")
    d.arc([x - 6, hy - 1, x + 5, hy + 6], 20, 160, fill="#4a3030")
    for k in (-4, -1, 2):
        d.line([(x + k, hy + 4), (x + k, hy + 6)], fill="#4a3030")
    d.point((x - 7, hy + 2), fill="#e0887a")
    d.point((x + 6, hy + 2), fill="#e0887a")
    # a floppy straw hat with a band and a flower
    d.polygon([(x - 15, hy - 7), (x + 15, hy - 9), (x + 12, hy - 12), (x - 12, hy - 11)], fill=straw)
    d.line([(x - 15, hy - 7), (x + 15, hy - 9)], fill=straw_dk)
    d.polygon([(x - 7, hy - 11), (x - 6, hy - 20), (x + 1, hy - 23), (x + 7, hy - 19), (x + 8, hy - 12)], fill=straw)
    d.line([(x - 7, hy - 14), (x + 8, hy - 15)], fill="#6a4ab0")
    d.line([(x - 7, hy - 13), (x + 8, hy - 14)], fill="#6a4ab0")
    d.point((x + 4, hy - 16), fill="#ff9ac8")
    d.point((x + 5, hy - 17), fill="#ff9ac8")
    d.point((x + 5, hy - 16), fill="#ffe27a")
    d.line([(x + 1, hy - 22), (x + 6, hy - 19)], fill=straw_dk)


def pumpkins_bg() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    _vband(arr, 0, 0, W, 214, ["#16163e", "#1e1c50", "#2a2462", "#3a2c6e", "#4e3676", "#64407e"])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    rng = random.Random(401)
    mx, my, mr = 240, 60, 40
    for _ in range(120):
        x, y = rng.randint(0, W - 1), rng.randint(0, 160)
        if math.hypot(x - mx, y - my) < mr + 22:
            continue
        d.point((x, y), fill=rng.choice(["#ffffff", "#d8d0ff", "#f0e0b0", "#8a84c8", "#8a84c8"]))
    for (sx, sy) in [(40, 26), (120, 60), (372, 20), (440, 88), (318, 112), (178, 118), (84, 130)]:
        d.point((sx, sy), fill="#ffffff")
        for (ox, oy) in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            d.point((sx + ox, sy + oy), fill="#a8a0e8")
    # the harvest moon, huge and orange, with a soft dithered glow
    img = _halo(img, mx, my, mr, [(18, "#34286a", 0.5), (10, "#48306e", 0.5), (4, "#6a3c6e", 0.55)])
    d = ImageDraw.Draw(img)
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill="#e8842e")
    d.ellipse([mx - mr, my - mr, mx + mr - 5, my + mr - 6], fill="#f89a3a")
    d.ellipse([mx - mr + 6, my - mr + 5, mx + 4, my - 4], fill="#ffb454")
    for (cx, cy, r) in [(-14, -10, 6), (10, 6, 9), (-8, 18, 5), (18, -18, 4), (-24, 8, 3), (22, 22, 3), (2, -24, 3)]:
        d.ellipse([mx + cx - r, my + cy - r, mx + cx + r, my + cy + r], fill="#e0802e")
        d.arc([mx + cx - r, my + cy - r, mx + cx + r, my + cy + r], 200, 330, fill="#c86a28")
    # witchy wisps of cloud drifting across the moon's lower edge, rimmed by it
    arr = np.array(img)
    _dusk_cloud(arr, mx - 70, my + 28, 84, 431, "#3a2c66", "#7a4e7a", "#30245a", 0.45, "#b8684e", from_above=True)
    _dusk_cloud(arr, mx + 4, my + 36, 70, 432, "#362a62", "#724a78", "#2c2256", 0.35, "#a8604e", from_above=True)
    _dusk_cloud(arr, 356, 104, 60, 433, "#34285e", "#4e3a74", "#2c2256", 0.4, "#5e4680", from_above=True)
    _dusk_cloud(arr, 60, 96, 50, 434, "#30265a", "#4a3870", "#2a2052", 0.35, "#5a4478", from_above=True)
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    # silhouetted hills, a lit farmhouse far off, the spooky-cute tree
    arr = np.array(img)
    hills(arr, 196, 12, "#2e2658", 411, 0.8, "#43357a")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    hx, hb = 44, 196
    sil = "#241e48"
    d.rectangle([hx, hb - 16, hx + 26, hb + 6], fill=sil)
    d.polygon([(hx - 3, hb - 15), (hx + 13, hb - 28), (hx + 29, hb - 15)], fill=sil)
    d.rectangle([hx + 19, hb - 28, hx + 22, hb - 19], fill=sil)
    win = _mask(lambda g: g.ellipse([hx + 3, hb - 16, hx + 15, hb - 4], fill=255))
    img = _dither(img, win, "#4a3a5a", 0.5)
    d = ImageDraw.Draw(img)
    d.rectangle([hx + 7, hb - 12, hx + 11, hb - 8], fill="#ffd060")
    d.line([(hx + 9, hb - 12), (hx + 9, hb - 8)], fill="#c89040")
    d.line([(hx + 7, hb - 10), (hx + 11, hb - 10)], fill="#c89040")
    for k, (ox, oy) in enumerate([(21, -31), (23, -35), (21, -39), (24, -43)]):
        d.point((hx + ox, hb + oy), fill="#4e4478")
    arr = np.array(img)
    hills(arr, 206, 7, "#282050", 413, 1.3, "#342a60")
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    _bare_tree(d, 448, 214, "#2c2248", "#3e3262")
    # corn at the edges of the patch and two shocks out in the field
    for (cx, h_) in [(4, 64), (12, 56), (22, 70), (30, 52), (460, 58), (470, 66), (478, 54)]:
        _corn(d, cx, 216, h_, cx)
    _corn_shock(d, 178, 208, 22)
    _corn_shock(d, 306, 207, 20)
    # the field: dark furrowed soil with rows of little pumpkins on the vine
    a = np.array(img)
    _vband(a, 0, 206, W, 228, ["#3a2c46", "#43303e", "#4a3440"], step=4)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    for yy in range(209, 228, 5):
        d.line([(0, yy), (W, yy)], fill="#34283e")
        d.line([(0, yy + 1), (W, yy + 1)], fill="#503a46")
    rng = random.Random(421)
    for row, yy in enumerate([208, 214, 220]):
        x = rng.randint(0, 12)
        while x < W:
            d.line([(x, yy + 3), (x + 10, yy + 2 + rng.randint(-1, 1))], fill="#3a5238")
            if rng.random() < 0.3:
                d.point((x + 5, yy + 1), fill="#4e6a44")
            if rng.random() < 0.55:
                w_ = 4 + row + rng.randint(0, 2)
                _small_pumpkin(d, x + rng.randint(0, 4), yy - 1 - row, w_, w_ - 1 - (row == 0))
            x += rng.randint(10, 18)
    for (jx, jy, jw, face) in [(66, 215, 11, 0), (170, 216, 11, 1), (296, 214, 12, 2), (401, 215, 11, 1), (234, 208, 9, 0),
                               (30, 205, 9, 2), (426, 205, 9, 0)]:
        img = _jack(img, jx, jy, jw, jw - 2, face)
    d = ImageDraw.Draw(img)
    # the scarecrow keeps watch in the middle; its arms carry the centre plank
    _scarecrow(d, 240, 150, 228)
    _ground(d, 228, "#3e2c3e", 64, 416, 46)
    # past the floor's ends the patch drops into a dark ditch, so it never reads as ground
    for (x0, x1) in [(0, 64), (416, W)]:
        lip = _mask(lambda g, a=x0, b=x1: g.rectangle([a, 220, b - 1, 225], fill=255))
        img = _dither(img, lip, "#241a32", 0.5)
        d = ImageDraw.Draw(img)
        _ground(d, 226, "#241a32", x0, x1, 16)
    return img


def giant_pumpkin() -> Image.Image:
    """56x40. The flat-ish top's ink sits on row 4 (the collision top), the stem
    rises into rows 0-4, the body fills the 56x32 rect below."""
    fw, fh = 56, 40
    cv = Canvas(fw, fh)
    orange = Material("#f08a24", hi=0.3, sh=-0.3)
    yy, xx = np.indices((fh, fw))
    cx, top, bot = 28.0, 5.0, 36.0
    cy = 20.0
    a = 27.0
    u = (xx + 0.5 - cx) / a
    v = np.where(yy + 0.5 < cy, (cy - (yy + 0.5)) / (cy - top), ((yy + 0.5) - cy) / (bot + 1 - cy))
    ex = np.where(yy + 0.5 < cy, 5.0, 3.0)
    body = (np.abs(u) ** 2.3 + np.abs(v) ** ex) <= 1.0
    # a little dip where the stem sits
    body &= ~((np.abs(xx + 0.5 - cx) < 4) & (yy == 5))
    cv.put(body, orange, shade_top=1, shade_bottom=2)
    # lobes: each rib is its own little cylinder (light down its middle), the
    # whole thing is a squat sphere (outer lobes and the underside fall off)
    half = np.clip(1.0 - np.abs(v) ** ex, 0, 1) ** (1 / 2.3)
    s = (xx + 0.5 - cx) / (a * np.maximum(half, 0.05))
    grooves = [-0.62, -0.22, 0.2, 0.6]
    bounds = [-1.0] + grooves + [1.0]
    t = np.zeros(s.shape)
    for i in range(len(bounds) - 1):
        c, wdt = (bounds[i] + bounds[i + 1]) / 2, (bounds[i + 1] - bounds[i]) / 2
        inl = (s >= bounds[i]) & (s < bounds[i + 1])
        t[inl] = (s[inl] - c) / wdt
    lum = 0.5 * (1 - np.clip(np.abs(t), 0, 1) ** 2) + 0.5 * (1 - np.clip(np.abs(u), 0, 1) ** 2)
    vert = np.where(yy + 0.5 < cy, 0.12 * (1 - v), -0.45 * np.clip(v, 0, 1) ** 1.4)
    val = lum + vert - 0.2
    tones = [shade(orange.base, -0.36), shade(orange.base, -0.2), shade(orange.base, -0.07), orange.base, shade(orange.base, 0.14), shade(orange.base, 0.28)]
    idx = np.clip(np.floor(val * (len(tones) - 1) + BAYER[yy % 4, xx % 4] * 0.9), 0, len(tones) - 1).astype(int)
    inner = body & _shift(body, 0, -1) & _shift(body, 0, 1)
    for k, col in enumerate(tones):
        cv.put_flat(inner & (idx == k), col)
    for g in grooves:
        dist = np.abs(s - g) * a * np.maximum(half, 0.05)
        cv.put_flat(inner & (dist < 0.55) & (yy > 6), tones[0])
    # the flat-ish top catches the moon; a couple of glints on the shoulders
    cv.put_flat(body & ~_shift(body, 0, -1) & (np.abs(xx + 0.5 - cx) < 20), shade(orange.base, 0.45))
    cv.put_flat(body & ~_shift(body, 0, 1), tones[0])
    for (px, py) in [(12, 8), (13, 8), (43, 9), (22, 7), (23, 7), (34, 7)]:
        cv.put_flat(cv.pixels([(px, py)]) & inner, shade(orange.base, 0.5))
    # stem, curling a little, and a leaf lying on top
    stem = Material("#6e7a36", hi=0.3, sh=-0.3)
    st = cv.poly([(25, 5), (25, 3), (26, 1), (29, 1), (31, 2), (30, 3), (29, 5)])
    cv.put(st, stem, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.pixels([(28, 2), (28, 3)]), stem.sh)
    leaf = Material("#5ea44a", hi=0.3, sh=-0.3)
    lf = cv.poly([(31, 5), (34, 2), (39, 1), (42, 3), (38, 5)])
    cv.put(lf, leaf, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.pixels([(34, 4), (35, 3), (37, 3)]), leaf.sh)
    tendril = cv.pixels([(22, 4), (21, 3), (20, 2), (19, 2), (18, 3), (18, 4)])
    cv.put(tendril & ~cv.mask_opaque(), Material("#6aae44", flat=True), outline=False, shade_top=0, shade_bottom=0)
    return cv.image()


_CROW_PAL = {
    "K": INK, "B": (52, 60, 104, 255), "H": (96, 108, 160, 255), "D": (36, 40, 72, 255),
    "Y": (242, 194, 50, 255), "y": (200, 144, 30, 255), "W": (255, 255, 255, 255), ".": (0, 0, 0, 0),
}
# hand-placed: at 16x12 a generated crow turns to mush. K = ink, B/H/D = blue-black
# body with a sheen, Y/y = beak, W = eye glint. Facing left.
_CROW = [
    [  # wings up
        "...........KK...",
        "..........KHK...",
        ".........KHBK...",
        "...KKK..KHBDK...",
        "..KHHBK.KHBDK...",
        ".KKHWBBKHBBDK...",
        "KYYKBBBBBBBDKKK.",
        ".KyYBBBBBBBBKHDK",
        "..KKBBBBBBBBBBDK",
        "....KDDBBBDDDDK.",
        ".....KKDDDDKKKK.",
        ".......KKKK.....",
    ],
    [  # wings level
        "................",
        "................",
        "...........KKK..",
        "...KKK...KKHHK..",
        "..KHHBK.KHHBDK..",
        ".KKHWBBKHHBDK...",
        "KYYKBBBBBBDDKKK.",
        ".KyYBBBBBBBBKHDK",
        "..KKBBBBBBBBBBDK",
        "....KDDBBBDDDDK.",
        ".....KKDDDDKKKK.",
        ".......KKKK.....",
    ],
    [  # wings down
        "................",
        "................",
        "................",
        "...KKK..........",
        "..KHHBK.........",
        ".KKHWBBKKKKK....",
        "KYYKBBBHHHHBKKK.",
        ".KyYBBBBBBBBKHDK",
        "..KKBBBHHBBBBBDK",
        "....KDDBHBDDDDK.",
        ".....KDBHDKKKKK.",
        "......KKKK......",
    ],
]


def _crow_frame(k: int) -> Image.Image:
    """16x12, facing left. k: 0 wings up, 1 level, 2 down."""
    img = Image.new("RGBA", (16, 12), (0, 0, 0, 0))
    for y, row in enumerate(_CROW[k]):
        for x, ch in enumerate(row):
            img.putpixel((x, y), _CROW_PAL[ch])
    return img


def crow() -> Image.Image:
    return _strip([_crow_frame(i) for i in range(3)])


# ===========================================================================

def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    bgs = {"wagon_bg": wagon_bg(), "frozen_bg": frozen_bg(), "pumpkins_bg": pumpkins_bg()}
    for name, img in bgs.items():
        img.convert("RGB").convert("RGBA").save(out / f"{name}.png")
    sprites = {
        "wagon_scenery": wagon_scenery(),
        "wagon_wheel": wagon_wheel(),
        "wagon_horse": wagon_horse(),
        "wagon_branch": wagon_branch(),
        "wagon_sign": wagon_sign(),
        "icicle": icicle(),
        "giant_pumpkin": giant_pumpkin(),
        "crow": crow(),
    }
    for name, img in sprites.items():
        img.save(out / f"{name}.png")
    print(f"stage pack 3: {len(bgs)} backgrounds + {len(sprites)} sprites")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        for name, img in bgs.items():
            img.resize((W * 2, H * 2), Image.Resampling.NEAREST).save(preview / f"{name}.png")
        for name, img in sprites.items():
            k = 2 if img.width > 400 else (3 if img.height > 60 else 6)
            img.resize((img.width * k, img.height * k), Image.Resampling.NEAREST).save(preview / f"{name}.png")
