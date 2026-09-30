"""Stage pack 3: the chicken coop, inside the silo, the orchard at golden hour.

Same rules as stages.py: backgrounds are 480x270, no ink on scenery so the
playfield pops, gradients are Bayer-dithered. Terrain is drawn by the game on
top of these with the 8x8 tileset, so the backdrops only paint what sits
behind it (supports, cubbies, brackets, branches). Sprites carry the 1-px ink
outline like the animals. Deterministic: every random.Random has a fixed seed.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .pixel import INK, Canvas
from .stages import BAYER, H, W, _c3, _mask, _mix, _strip, _vband, rgb, to_img

_YY, _XX = np.indices((H, W))
_THR = BAYER[_YY % 4, _XX % 4]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _field(a: np.ndarray, region: np.ndarray, v: np.ndarray, pal: list):
    """Paint region with a 2D value field v (0..1) quantised onto pal with Bayer dither."""
    cols = np.array([_c3(c) for c in pal], dtype=np.uint8)
    n = len(cols) - 1
    idx = np.clip(np.floor(np.clip(v, 0, 1) * n + _THR), 0, n).astype(int)
    a[region, :3] = cols[idx[region]]
    a[region, 3] = 255


def _light(a: np.ndarray, mask: np.ndarray, col, t: float, level):
    """Pull the dithered subset of mask toward col by t. level: scalar or HxW map."""
    m = mask & (_THR < level)
    c = np.array(_c3(col), dtype=float)
    a[m, :3] = np.clip(a[m, :3].astype(float) * (1 - t) + c * t, 0, 255).astype(np.uint8)


def _tint(a: np.ndarray, mask: np.ndarray, col, t: float):
    """Flat blend of the masked pixels toward col (no dither)."""
    c = np.array(_c3(col), dtype=float)
    a[mask, :3] = np.clip(a[mask, :3].astype(float) * (1 - t) + c * t, 0, 255).astype(np.uint8)


def _poly_mask(pts) -> np.ndarray:
    return _mask(lambda m: m.polygon([tuple(p) for p in pts], fill=255))


def _rope(d: ImageDraw.ImageDraw, x0, y0, x1, y1, col="#d0b888", dk="#8e7654", twist=3):
    """A 2-px rope with a twisted dark fleck every few pixels."""
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        d.point((x, y), fill=col)
        d.point((x + 1, y), fill=dk if (i % twist == 0) else col)


def _chain(d, x, y0, y1, col="#8a8e98", dk="#5a5e68"):
    for y in range(y0, y1, 3):
        d.rectangle([x, y, x + 1, y + 1], fill=col)
        d.point((x, y + 2), fill=dk)


def _straw_tuft(d, x, base, w, h, rng, cols=("#e2bc56", "#c49a3e", "#f2d676", "#a67a2a")):
    """Loose straw heap: a low mound plus stray strands poking out."""
    d.polygon([(x, base), (x + w * 0.25, base - h * 0.7), (x + w * 0.55, base - h), (x + w * 0.8, base - h * 0.6), (x + w, base)], fill=cols[1])
    d.polygon([(x + 2, base), (x + w * 0.3, base - h * 0.6), (x + w * 0.55, base - h + 1), (x + w * 0.7, base - h * 0.5), (x + w - 3, base)], fill=cols[0])
    for _ in range(int(w * 0.8)):
        sx = x + rng.uniform(0, w)
        sy = base - rng.uniform(0, h)
        ang = rng.uniform(-1.2, 1.2)
        ln = rng.randint(2, 5)
        d.line([(sx, sy), (sx + math.sin(ang) * ln, sy - math.cos(ang) * ln)], fill=rng.choice(cols))


def _grid(rows: list, pal: dict) -> Image.Image:
    """Hand-placed pixels: one character per pixel, '.' is transparent."""
    im = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = pal[ch]
    return im


# ---------------------------------------------------------------------------
# 1. THE CHICKEN COOP
# ---------------------------------------------------------------------------

COOP_FLOOR = 226


def _coop_roof_y(x):
    """Underside of the gable: the peak sits over the round window."""
    return 10 + abs(x - 240) * 0.3


def _nest_row(d, x0, x1, top, rng):
    """Row of three nesting cubbies under a one-way plank (x1 exclusive)."""
    body, hi, dk, deep = "#7c5236", "#9a6a46", "#553520", "#2a1810"
    straw, straw_dk, straw_hi = "#dcb452", "#b08a38", "#f2d676"
    bot = 216
    d.rectangle([x0, top, x1 - 1, bot], fill=body)
    d.rectangle([x0, top, x1 - 1, top + 1], fill=dk)
    n = 3
    inner = (x1 - x0) - 4 - 2 * (n - 1)
    cw = inner // n
    for k in range(n):
        cx0 = x0 + 2 + k * (cw + 2)
        cx1 = cx0 + cw - 1
        # dark cubby with a rounded top
        d.rectangle([cx0, top + 6, cx1, 210], fill=deep)
        d.pieslice([cx0, top + 3, cx1, top + 12], 180, 360, fill=deep)
        d.line([(cx0, top + 8), (cx0, 209)], fill="#3c2418")
        # straw bedding piled inside, spilling over the lip
        d.polygon([(cx0, 210), (cx0 + 3, 202), (cx0 + cw // 2, 199), (cx1 - 3, 203), (cx1, 210)], fill=straw_dk)
        d.polygon([(cx0 + 2, 210), (cx0 + 5, 203), (cx0 + cw // 2, 201), (cx1 - 5, 204), (cx1 - 1, 210)], fill=straw)
        for _ in range(9):
            sx = rng.uniform(cx0 + 1, cx1 - 1)
            sy = rng.uniform(201, 209)
            d.line([(sx, sy), (sx + rng.choice([-2, -1, 1, 2]), sy - rng.randint(1, 3))], fill=rng.choice([straw_hi, straw_dk, straw]))
        # a strand or two dangling over the front board
        for _ in range(2):
            sx = rng.randint(cx0 + 2, cx1 - 2)
            d.line([(sx, 211), (sx + rng.choice([-1, 0, 1]), 214 + rng.randint(0, 3))], fill=straw)
    # front lip board and base
    d.rectangle([x0, 210, x1 - 1, 213], fill=hi)
    d.line([(x0, 210), (x1 - 1, 210)], fill=_mix(hi, "#ffe0b0", 0.3))
    d.line([(x0, 213), (x1 - 1, 213)], fill=dk)
    for k in range(1, n):
        dx = x0 + 2 + k * (cw + 2) - 2
        d.rectangle([dx, top + 2, dx + 1, 209], fill=body)
        d.point((dx, top + 14), fill=dk)
        d.point((dx, top + 20), fill=dk)
    d.rectangle([x0, top + 2, x0 + 1, bot], fill=hi)
    d.rectangle([x1 - 2, top + 2, x1 - 1, bot], fill=dk)
    d.rectangle([x0, 214, x1 - 1, bot], fill=dk)
    # stubby legs down to the floor
    for lx in (x0 + 2, (x0 + x1) // 2 - 2, x1 - 6):
        d.rectangle([lx, bot, lx + 3, COOP_FLOOR], fill="#4a2e1c")
        d.line([(lx, bot), (lx, COOP_FLOOR)], fill="#62402a")


def _sack(d, x, base, w, h, lean, col="#a88c66", dk="#7c6448", hi="#c4a880", mark="#8a5a44"):
    top = base - h
    d.polygon([(x, base), (x + 1, top + 6), (x + 3 + lean, top), (x + w - 3 + lean, top + 1), (x + w - 1, top + 7), (x + w, base)], fill=col)
    d.polygon([(x + w - 4, base), (x + w - 3, top + 8), (x + w - 1 + lean // 2, top + 7), (x + w, base)], fill=dk)
    d.line([(x + 2, top + 7), (x + 2, base - 1)], fill=hi)
    # tied neck
    d.polygon([(x + 4 + lean, top), (x + w // 2 + lean, top - 4), (x + w - 5 + lean, top)], fill=col)
    d.line([(x + 5 + lean, top + 1), (x + w - 6 + lean, top + 1)], fill=dk)
    # stencilled hen on the front
    cx, cy = x + w // 2, top + h // 2 + 2
    d.ellipse([cx - 4, cy - 2, cx + 3, cy + 3], fill=mark)
    d.ellipse([cx + 1, cy - 5, cx + 4, cy - 1], fill=mark)
    d.point((cx + 5, cy - 3), fill=mark)
    d.point((cx - 5, cy - 3), fill=mark)
    d.line([(cx - 5, cy - 3), (cx - 4, cy - 1)], fill=mark)


_ROOSTER_PAL = {"G": "#1e3e36", "g": "#3e7a5e", "B": "#b8582a", "b": "#e0943e", "h": "#f0b860", "d": "#6e2e1a",
                "R": "#e8403c", "r": "#a82a2a", "Y": "#f0b030", "k": "#3a1a10", "w": "#8a3e22"}
_ROOSTER = [
    "........R.R...",
    ".GGG...RRRR...",
    "GGgGG..hbbb...",
    "Gg..GG.bbbbb..",
    "G....GGbkkbbY.",
    "g....GbbbbbrY.",
    ".....GBbbbbr..",
    "....GBBBbbB...",
    "...GBBBBBBBB..",
    "...GBwwwwBBd..",
    "....dBBBBBdd..",
    ".....ddddd....",
]


def coop_bg() -> Image.Image:
    a = np.zeros((H, W, 4), dtype=np.uint8)
    rng = random.Random(201)
    # --- back wall: warm vertical boards, darker toward roof and floor
    tones = ["#5f3f2d", "#583a29", "#644331", "#5c3d2c"]
    xs = list(range(-4, W, 12))
    for i, x in enumerate(xs):
        t = tones[(i * 5 + i // 3) % 4]
        _vband(a, x, 0, x + 12, H, [_mix(t, "#2a1810", 0.5), t, t, _mix(t, "#2a1810", 0.2), _mix(t, "#1c100c", 0.55)], step=6)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    seam = "#3c2519"
    for i, x in enumerate(xs):
        if x >= 0:
            d.line([(x, 0), (x, H)], fill=seam)
        # grain flecks and the odd knot
        for y in range(rng.randint(8, 40), COOP_FLOOR, rng.randint(26, 44)):
            gx = x + rng.randint(3, 9)
            d.line([(gx, y), (gx, y + rng.randint(3, 8))], fill=_mix(tones[(i * 5 + i // 3) % 4], seam, 0.5))
        if rng.random() < 0.3:
            ky = rng.randint(60, 200)
            d.ellipse([x + 4, ky, x + 7, ky + 4], fill="#4a2e20")
            d.point((x + 5, ky + 1), fill="#7a5238")
        # nail heads on the hidden girts
        for ny in (58, 140, 204):
            d.point((x + 2, ny), fill="#8a6a50")
            d.point((x + 9, ny), fill="#8a6a50")
    # bright slits where boards have shrunk apart (the light comes through these)
    slits = [(92, 54, 26), (152, 44, 20), (332, 44, 24), (404, 64, 22)]
    for (sx, sy, sl) in slits:
        d.line([(sx, sy), (sx, sy + sl)], fill="#f0c878")
        d.point((sx, sy + sl // 2), fill="#fff0c0")
    # --- the gable: roof boards and rafters above the sloped top plate
    a = np.array(img)
    roof_y = np.array([_coop_roof_y(x) for x in range(W)])[None, :]
    roof = _YY < roof_y
    depth = (roof_y - _YY) / 80.0
    _field(a, roof, 0.75 - depth * 0.9, ["#1e120e", "#26170f", "#2e1c14", "#382218", "#402a1e"])
    rafters = roof & (((roof_y - _YY) % 11) < 1.0)
    a[rafters, :3] = rgb("#1a0f0b")
    plate = (_YY >= roof_y) & (_YY < roof_y + 5)
    a[plate, :3] = rgb("#4e3122")
    a[(_YY >= roof_y) & (_YY < roof_y + 1), :3] = rgb("#6e4a32")
    a[(_YY >= roof_y + 4) & (_YY < roof_y + 5), :3] = rgb("#2a1a12")
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # pinholes of daylight in the roof boards
    for (hx, hy) in [(40, 30), (96, 14), (130, 22), (330, 18), (380, 8), (442, 36), (20, 60), (470, 70)]:
        if hy < _coop_roof_y(hx) - 3:
            d.point((hx, hy), fill="#e8b868")
            d.point((hx + 1, hy), fill="#a07040")
    # --- round window in the gable, a sleepy rooster on the sill
    wx, wy, wr = 240, 36, 14
    d.ellipse([wx - wr - 4, wy - wr - 4, wx + wr + 4, wy + wr + 4], fill="#8a5c3a")
    d.ellipse([wx - wr - 3, wy - wr - 3, wx + wr + 3, wy + wr + 3], fill="#b88a58")
    d.arc([wx - wr - 3, wy - wr - 3, wx + wr + 3, wy + wr + 3], 20, 160, fill="#7a5234", width=2)
    a = np.array(img)
    glass = _mask(lambda m: m.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], fill=255))
    tmp = a.copy()
    _vband(tmp, wx - wr, wy - wr, wx + wr + 1, wy + wr + 1, ["#8fd2f4", "#b4e4f8", "#e4f6fa", "#fff4d0"], step=4)
    a[glass] = tmp[glass]
    img = to_img(a)
    d = ImageDraw.Draw(img)
    d.ellipse([wx - 11, wy - 10, wx - 3, wy - 2], fill="#fff8e0")
    d.ellipse([wx - 12, wy + 4, wx + 2, wy + 12], fill="#a8d8a0")
    d.ellipse([wx - 2, wy + 6, wx + 13, wy + 14], fill="#8cc884")
    d.rectangle([wx - 1, wy - wr, wx, wy + wr], fill="#8a5c3a")
    d.rectangle([wx - wr, wy - 1, wx + wr, wy], fill="#8a5c3a")
    d.rectangle([wx - wr + 1, wy + wr + 3, wx + wr - 1, wy + wr + 4], fill="#7a5234")
    d.line([(wx - wr + 1, wy + wr + 4), (wx + wr - 1, wy + wr + 4)], fill="#4a2e1e")
    # the rooster, dozing on the sill against the bright glass
    roo = _grid(_ROOSTER, {k: rgb(v) + (255,) for k, v in _ROOSTER_PAL.items()})
    img.alpha_composite(roo, (wx - 15, wy + wr + 3 - roo.height))
    d = ImageDraw.Draw(img)
    for (zx, zy, zs) in [(wx + 2, wy + 1, 4), (wx + 7, wy - 7, 5)]:
        d.line([(zx, zy), (zx + zs - 1, zy)], fill="#4a3a5a")
        d.line([(zx + zs - 2, zy + 1), (zx + 1, zy + zs - 2)], fill="#4a3a5a")
        d.line([(zx, zy + zs - 1), (zx + zs - 1, zy + zs - 1)], fill="#4a3a5a")
    # --- corner posts (they carry on down as stilts under the floor)
    post, post_hi, post_dk = "#553722", "#6e4a2e", "#38241a"
    for px in (50, 422):
        top = int(_coop_roof_y(px + 4)) + 2
        d.rectangle([px, top, px + 7, H], fill=post)
        d.line([(px, top), (px, H)], fill=post_hi)
        d.line([(px + 7, top), (px + 7, H)], fill=post_dk)
        for by in (70, 150, 214):
            d.point((px + 3, by), fill="#9a7a5a")
            d.point((px + 4, by + 1), fill="#2a1a12")
    # knee braces under the two wall perches, and a rope on the free end
    for (x_wall, x_perch, x_rope) in [(57, 84, 136), (422, 396, 344)]:
        d.line([(x_wall, 136), (x_perch, 108)], fill=post, width=4)
        d.line([(x_wall, 133), (x_perch - (2 if x_perch < 240 else -2), 107)], fill=post_hi)
        _rope(d, x_rope, int(_coop_roof_y(x_rope)) + 4, x_rope, 104)
        d.rectangle([x_rope - 1, 101, x_rope + 2, 103], fill="#b89a6a")
    # ropes for the high perch under the window
    for rx_ in (207, 272):
        _rope(d, rx_, int(_coop_roof_y(rx_)) + 4, rx_, 64)
        d.rectangle([rx_ - 1, 61, rx_ + 2, 63], fill="#b89a6a")
    # posts and knee braces for the long middle roost
    for (px, bx) in [(182, 198), (294, 282)]:
        d.rectangle([px, 146, px + 4, COOP_FLOOR], fill=post)
        d.line([(px, 146), (px, COOP_FLOOR)], fill=post_hi)
        d.line([(px + 4, 146), (px + 4, COOP_FLOOR)], fill=post_dk)
        d.line([(px + 2, 164), (bx, 147)], fill=post, width=3)
        d.line([(px + 2, 162), (bx, 146)], fill=post_hi)
    # --- hanging feeder (galvanised) and a lantern
    fx = 162
    _chain(d, fx, int(_coop_roof_y(fx)) + 4, 70)
    d.polygon([(fx - 6, 76), (fx + 1, 69), (fx + 8, 76)], fill="#a8b0ba")
    d.line([(fx - 5, 76), (fx + 1, 70)], fill="#cfd6de")
    d.rectangle([fx - 5, 76, fx + 7, 90], fill="#8e98a4")
    d.rectangle([fx - 5, 76, fx - 3, 90], fill="#b8c2cc")
    d.rectangle([fx + 5, 76, fx + 7, 90], fill="#6a7480")
    for yy in (80, 86):
        d.line([(fx - 5, yy), (fx + 7, yy)], fill="#76808c")
    d.chord([fx - 10, 86, fx + 12, 96], 0, 180, fill="#7a8490")
    d.line([(fx - 9, 91), (fx + 11, 91)], fill="#a8b2bc")
    d.line([(fx - 6, 90), (fx + 8, 90)], fill="#dcb452")
    lx = 318
    _chain(d, lx, int(_coop_roof_y(lx)) + 4, 74)
    d.rectangle([lx - 3, 74, lx + 4, 75], fill="#3a3a44")
    d.rectangle([lx - 3, 76, lx + 4, 85], fill="#2e2e36")
    d.rectangle([lx - 2, 77, lx + 3, 84], fill="#e8c878")
    d.rectangle([lx - 1, 79, lx + 2, 83], fill="#fff0c0")
    d.rectangle([lx - 4, 86, lx + 5, 87], fill="#3a3a44")
    d.arc([lx - 3, 70, lx + 4, 78], 180, 360, fill="#3a3a44")
    # --- far-back roost ladders in the dim side bays, hens asleep on them
    for (x0, dirn) in [(4, 1), (476, -1)]:
        rail = "#43291c"
        for off in (0, 14):
            d.line([(x0 + dirn * off, COOP_FLOOR + 10), (x0 + dirn * (off + 22), 128)], fill=rail, width=2)
        for k, ry_ in enumerate(range(140, 224, 16)):
            t = (ry_ - 128) / (COOP_FLOOR + 10 - 128)
            xa = x0 + dirn * (22 * (1 - t))
            d.line([(xa, ry_), (xa + dirn * 14, ry_)], fill="#4c3020")
            if k in (1, 3):
                hx = xa + dirn * 7
                d.ellipse([hx - 4, ry_ - 6, hx + 4, ry_], fill="#5a3e30")
                d.ellipse([hx + dirn * 2 - 2, ry_ - 8, hx + dirn * 2 + 2, ry_ - 4], fill="#5a3e30")
                d.point((hx + dirn * 2, ry_ - 9), fill="#7a3a30")
    # --- the dark drop at both open sides, below floor level
    a = np.array(img)
    bays = ((_XX < 50) | (_XX > 429)) & (_YY < COOP_FLOOR)
    _tint(a, bays, "#1c100c", 0.3)
    for (x0, x1) in [(0, 64), (416, W)]:
        side = (_XX >= x0) & (_XX < x1) & (_YY >= COOP_FLOOR - 6)
        v = np.clip((_YY - (COOP_FLOOR - 6)) / 36.0, 0, 1)
        dark = a.copy()
        _field(dark, side, 1 - v, ["#0c0706", "#150c09", "#1e120d", "#2a1a12", "#3a2418"])
        a[side] = dark[side]
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # --- nesting boxes under the two plank rows
    _nest_row(d, 88, 168, 186, random.Random(202))
    _nest_row(d, 312, 392, 186, random.Random(203))
    # --- homely bits on the wall: a hen portrait, a prize rosette, an egg tally
    fx0, fy0 = 102, 130
    d.line([(fx0 + 9, fy0 - 7), (fx0 + 1, fy0)], fill="#3a2418")
    d.line([(fx0 + 9, fy0 - 7), (fx0 + 17, fy0)], fill="#3a2418")
    d.point((fx0 + 9, fy0 - 8), fill="#a8a8b0")
    d.rectangle([fx0, fy0, fx0 + 18, fy0 + 20], fill="#c89a5a")
    d.rectangle([fx0, fy0 + 19, fx0 + 18, fy0 + 20], fill="#8a5c34")
    d.rectangle([fx0 + 2, fy0 + 2, fx0 + 16, fy0 + 18], fill="#8cb4c8")
    d.rectangle([fx0 + 2, fy0 + 14, fx0 + 16, fy0 + 18], fill="#7aa060")
    d.ellipse([fx0 + 4, fy0 + 9, fx0 + 14, fy0 + 19], fill="#f4f0e4")
    d.ellipse([fx0 + 8, fy0 + 5, fx0 + 13, fy0 + 11], fill="#f4f0e4")
    d.rectangle([fx0 + 9, fy0 + 4, fx0 + 11, fy0 + 4], fill="#e8403c")
    d.point((fx0 + 10, fy0 + 3), fill="#e8403c")
    d.point((fx0 + 14, fy0 + 8), fill="#f0a030")
    d.point((fx0 + 12, fy0 + 7), fill="#2a1a14")
    d.point((fx0 + 13, fy0 + 10), fill="#e8403c")
    d.rectangle([fx0 + 2, fy0 + 18, fx0 + 16, fy0 + 18], fill="#c89a5a")
    rx0, ry0 = 150, 128
    d.polygon([(rx0 - 3, ry0 + 3), (rx0 - 5, ry0 + 13), (rx0 - 2, ry0 + 11), (rx0, ry0 + 3)], fill="#2a58b0")
    d.polygon([(rx0 + 3, ry0 + 3), (rx0 + 5, ry0 + 13), (rx0 + 2, ry0 + 11), (rx0, ry0 + 3)], fill="#3a6ac8")
    d.ellipse([rx0 - 5, ry0 - 5, rx0 + 5, ry0 + 5], fill="#3a6ac8")
    for k in range(8):
        ang = k * math.pi / 4
        d.point((rx0 + math.cos(ang) * 5, ry0 + math.sin(ang) * 5), fill="#6a9ae8")
    d.ellipse([rx0 - 2, ry0 - 2, rx0 + 2, ry0 + 2], fill="#f0c040")
    d.point((rx0 - 1, ry0 - 1), fill="#fff0a0")
    tx0, ty0 = 350, 136
    d.rectangle([tx0, ty0, tx0 + 28, ty0 + 17], fill="#8a6a44")
    d.rectangle([tx0 + 2, ty0 + 2, tx0 + 26, ty0 + 15], fill="#2e3632")
    for g in range(3):
        gx = tx0 + 4 + g * 8
        n = 5 if g < 2 else 3
        for k in range(min(n, 4)):
            d.line([(gx + k * 1.5, ty0 + 5), (gx + k * 1.5, ty0 + 12)], fill="#d8d8cc")
        if n == 5:
            d.line([(gx - 1, ty0 + 11), (gx + 6, ty0 + 6)], fill="#d8d8cc")
    d.point((tx0 + 24, ty0 + 14), fill="#f4f4ec")
    d.rectangle([tx0 + 22, ty0 + 14, tx0 + 25, ty0 + 14], fill="#f4f4ec")
    # --- feed sacks, a scoop and a galvanised waterer on the floor
    _sack(d, 252, COOP_FLOOR, 18, 26, 1)
    _sack(d, 268, COOP_FLOOR, 20, 20, -2, col="#9c8260", dk="#74603f", hi="#b89c76")
    d.ellipse([266, 216, 274, 222], fill="#dcb452")
    d.rectangle([198, 212, 214, COOP_FLOOR], fill="#8e98a4")
    d.pieslice([198, 202, 214, 222], 180, 360, fill="#a8b2bc")
    d.rectangle([198, 212, 200, COOP_FLOOR], fill="#b8c2cc")
    d.rectangle([212, 212, 214, COOP_FLOOR], fill="#6a7480")
    d.rectangle([195, 222, 217, COOP_FLOOR], fill="#76808c")
    d.line([(196, 222), (216, 222)], fill="#9ad0e8")
    d.rectangle([205, 200, 207, 202], fill="#6a7480")
    # --- straw drifted against the walls and around the boxes
    srng = random.Random(204)
    for (x, w_, h_) in [(64, 22, 7), (84, 8, 4), (166, 16, 5), (226, 12, 3), (298, 16, 5), (390, 26, 8), (410, 8, 4)]:
        _straw_tuft(d, x, COOP_FLOOR, w_, h_, srng)
    # --- sunbeams: the window throws a wide shaft, the slits thin ones
    a = np.array(img)
    shafts = []
    shafts.append((_poly_mask([(wx - 10, wy + 4), (wx + 12, wy - 4), (wx + 12 + 190 * 0.42 + 26, wy + 190), (wx - 10 + 190 * 0.42 - 6, wy + 190)]), wy, 190, 0.62))
    for (sx, sy, sl) in slits:
        ln = 140
        shafts.append((_poly_mask([(sx - 1, sy), (sx + 1, sy), (sx + 1 + ln * 0.42 + 9, sy + sl + ln), (sx - 1 + ln * 0.42 - 3, sy + ln)]), sy, ln + sl, 0.5))
    for (m, y0, ln, l0) in shafts:
        m = m & (_YY < COOP_FLOOR)
        lev = l0 * np.clip(1 - (_YY - y0) / ln, 0, 1) ** 0.8
        _light(a, m, "#ffd28a", 0.3, lev)
        _light(a, m, "#fff0c8", 0.22, lev * 0.5)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # dust motes and a drifting feather or two in the light
    mrng = random.Random(205)
    lit = np.zeros((H, W), dtype=bool)
    for (m, _, _, _) in shafts:
        lit |= m
    pts = np.argwhere(lit & (_YY < 200) & (_YY > 40))
    for _ in range(46):
        y, x = pts[mrng.randrange(len(pts))]
        d.point((int(x), int(y)), fill=mrng.choice(["#fff0c8", "#f8d890", "#ffe8b0"]))
    for (fx_, fy_) in [(300, 120), (150, 170)]:
        d.line([(fx_, fy_), (fx_ + 3, fy_ - 1)], fill="#f4efe4")
        d.point((fx_ + 1, fy_ + 1), fill="#d8d0c4")
    return img


_HEN_PAL = {
    "K": INK,
    "W": (246, 242, 232, 255),
    "h": (255, 253, 246, 255),
    "w": (212, 204, 196, 255),
    "r": (176, 40, 44, 255),
    "R": (232, 64, 60, 255),
    "O": (242, 162, 50, 255),
    "o": (214, 128, 36, 255),
    "m": (120, 32, 44, 255),
    "Y": (220, 180, 82, 255),
    "y": (170, 128, 50, 255),
    "L": (244, 214, 118, 255),
}

# settled on the nest, eyes shut
_HEN_SIT = [
    "....................",
    "............K.K.....",
    "..KK.......KRKRK....",
    ".KhhK.....KRRRRRK...",
    ".KhWWK...KhhWWWWK...",
    ".KhWWWKKKhWWWWWWWKK.",
    ".KWWWWWhhWWWKKWWWOOK",
    ".KWWWWWWWWWWWWWWrKK.",
    "..KWWWWWWWWWWWWWrK..",
    "..KWwwwwWWWWWWWWK...",
    ".LKWWWWWwwWWWWWwKL..",
    "KyYLYyLYYyYLYYyLYyYK",
    "KYLYYyYYLYYyYYLYYyYK",
    "KyYYLYyYYyLYYyYYLyyK",
    ".KyyyYyyyYyyyYyyyyK.",
    "..KKKKKKKKKKKKKKKK..",
]

# half up off the nest, squawking, a feather knocked loose
_HEN_SQUAWK = [
    "......KK....K.K.....",
    "..KK.KhWK..KRKRK....",
    ".KhhK.KK..KRRRRRK...",
    ".KhWWK...KhhWWWWKKK.",
    ".KhWWWKKKhWWWWWWWOOK",
    ".KWWWWWhhWWWhKWWWmmK",
    ".KWWWWWWWWWWWWWWrOK.",
    "..KWWWWWWWWWWWWWrK..",
    "..KWwwwwWWWWWWWWK...",
    ".LKWWWWWwwWWWWWwKL..",
    ".L.KKKKoKKKoKKKK.L..",
    "KyYLYyKoKyKoKYyLYyYK",
    "KYLYYyYYLYYyYYLYYyYK",
    "KyYYLYyYYyLYYyYYLyyK",
    ".KyyyYyyyYyyyYyyyyK.",
    "..KKKKKKKKKKKKKKKK..",
]


def coop_hen() -> Image.Image:
    """2 frames of 20x16; the game anchors bottom-centre on the nest-box plank."""
    return _strip([_grid(_HEN_SIT, _HEN_PAL), _grid(_HEN_SQUAWK, _HEN_PAL)])


# ---------------------------------------------------------------------------
# 2. INSIDE THE SILO
# ---------------------------------------------------------------------------

SILO_EYE = 150.0
SILO_BEND = 0.32
SILO_HATCHES = (136, 240, 344)


def _ring_y(x, y0):
    """Screen y of a horizontal wall ring at nominal height y0 (bows away from eye level)."""
    u = (np.asarray(x, dtype=float) - 240.0) / 240.0
    return SILO_EYE + (y0 - SILO_EYE) * (1 + SILO_BEND * u * u)


def _rib_s(x):
    """Corrugation parameter: evenly spaced around the drum, wider apart near the viewer."""
    u = (np.asarray(x, dtype=float) - 240.0) / 250.0
    return np.arctan(u * math.tan(0.85)) / 0.85


def _hatch(d, cx):
    """Closed grain chute in the roof. Fits x cx-9..cx+8, y 0..11, entirely under
    silo_hatch_open.png when the game overlays that at (cx - 12, 0)."""
    body, hi, dk = "#646d7a", "#8a94a2", "#3a404c"
    d.rectangle([cx - 4, 0, cx + 3, 3], fill=body)
    d.line([(cx - 3, 0), (cx - 3, 3)], fill=hi)
    d.line([(cx + 3, 0), (cx + 3, 3)], fill=dk)
    d.rectangle([cx - 6, 3, cx + 5, 4], fill="#454c58")
    d.line([(cx - 6, 3), (cx + 5, 3)], fill="#6a7380")
    d.point((cx - 5, 4), fill="#a4aebc")
    d.point((cx + 4, 4), fill="#a4aebc")
    d.rectangle([cx - 9, 5, cx + 8, 8], fill="#6a7380")
    d.line([(cx - 9, 5), (cx - 9, 8)], fill=hi)
    d.line([(cx + 8, 5), (cx + 8, 8)], fill="#454c58")
    d.line([(cx - 8, 8), (cx + 7, 8)], fill="#4e5664")
    d.point((cx - 7, 6), fill="#b8c2cc")
    d.point((cx + 6, 6), fill="#b8c2cc")
    # the gate, hazard-striped so everyone knows where the grain comes from
    for x in range(cx - 8, cx + 8):
        for y in (9, 10):
            d.point((x, y), fill="#f0c040" if (x + y) % 4 < 2 else "#2a2a30")
    d.point((cx - 4, 11), fill="#b89a58")
    d.point((cx + 2, 11), fill="#b89a58")


def silo_bg() -> Image.Image:
    a = np.zeros((H, W, 4), dtype=np.uint8)
    # --- the drum: dim corrugated steel, lighter where the sky hatch reaches
    s = _rib_s(_XX)
    u = (_XX - 240.0) / 240.0
    rib = np.cos(2 * math.pi * s / 0.034)
    side = np.abs(u) ** 1.6
    tall = np.clip(_YY / 250.0, 0, 1)
    v = 0.66 - 0.42 * side - 0.28 * tall + 0.07 * rib
    pal = ["#15181e", "#1c2028", "#232833", "#2b313d", "#343b48", "#3e4654", "#4a5362", "#586272", "#687282"]
    _field(a, np.ones((H, W), dtype=bool), v, pal)
    # rib edges: a crisp highlight on each fold, stronger in the middle
    fold = (np.mod(s / 0.034, 1.0) < 0.5 / (1 + 6 * np.abs(u))) & (np.abs(u) < 0.95)
    _tint(a, fold, "#8a94a2", 0.18)
    # --- horizontal seams with rivets, bowing away from eye level
    img = to_img(a)
    d = ImageDraw.Draw(img)
    rings = [36, 78, 120, 162, 204, 246]
    rrng = random.Random(301)
    xs = np.arange(W)
    rust_srcs = []
    for y0 in rings:
        ys = _ring_y(xs, y0)
        for x in range(W):
            y = int(round(ys[x]))
            if 0 <= y < H:
                c = img.getpixel((x, y))
                d.point((x, y), fill=_mix(c[:3], "#0e1014", 0.55))
                if y + 1 < H:
                    c2 = img.getpixel((x, y + 1))
                    d.point((x, y + 1), fill=_mix(c2[:3], "#9aa4b2", 0.22))
        # rivets on every other fold
        k0, k1 = int(_rib_s(0) / 0.034) - 1, int(_rib_s(W - 1) / 0.034) + 1
        for k in range(k0, k1 + 1, 2):
            sx = 250.0 * math.tan(k * 0.034 * 0.85) / math.tan(0.85) + 240.0
            if not 2 <= sx < W - 2:
                continue
            ry = int(round(float(_ring_y(sx, y0)))) - 2
            if ry < 0:
                continue
            base = img.getpixel((int(sx), max(0, ry)))[:3]
            d.point((sx, ry), fill=_mix(base, "#c8d0da", 0.45))
            d.point((sx, ry + 1), fill=_mix(base, "#0e1014", 0.5))
            if rrng.random() < 0.16:
                rust_srcs.append((int(sx), ry + 2))
    # rust weeping down from a few rivets
    a = np.array(img)
    for (rx, ry) in rust_srcs:
        ln = rrng.randint(10, 34)
        streak = (_XX >= rx - 1) & (_XX <= rx + (1 if rrng.random() < 0.5 else 0)) & (_YY >= ry) & (_YY < ry + ln)
        lev = np.clip(1 - (_YY - ry) / ln, 0, 1) * 0.8
        _light(a, streak, "#8a4a26", 0.55, lev)
        _light(a, streak & (_XX == rx), "#b0602e", 0.5, lev * 0.8)
    # --- the cone roof: radial ribs converging on the open sky hatch
    eave = _ring_y(_XX, 32)
    roof = _YY < eave
    ang = np.arctan2(_XX - 240.0, (_YY + 40.0))
    dist = np.hypot(_XX - 240.0, (_YY + 6.0) * 2.4)
    rv = 0.55 - 0.004 * dist + 0.05 * np.cos(ang * 26)
    _field(a, roof, rv, ["#101218", "#171a22", "#1f232c", "#2a2f3a", "#363c48", "#4a5262", "#6a7384"])
    spokes = roof & (np.abs(np.mod(ang * 26 / (2 * math.pi) + 0.5, 1.0) - 0.5) < 0.05)
    _tint(a, spokes, "#0a0c10", 0.6)
    band = (_YY >= eave) & (_YY < eave + 4)
    a[band, :3] = rgb("#3a414e")
    a[(_YY >= eave) & (_YY < eave + 1), :3] = rgb("#5a6474")
    a[(_YY >= eave + 3) & (_YY < eave + 4), :3] = rgb("#15181e")
    # the open hatch at the apex: a disc of bright sky
    bloom = np.hypot(_XX - 240.0, (_YY + 2.0) * 2.2)
    _light(a, roof & (bloom < 96), "#b8b4a0", 0.3, np.clip(1 - bloom / 96.0, 0, 1) * 0.9)
    sky = _mask(lambda m: m.ellipse([188, -24, 292, 16], fill=255))
    tmp = a.copy()
    _vband(tmp, 188, 0, 293, 17, ["#fffdf0", "#eaf8ff", "#b8e4f8", "#94d0f0"], step=3)
    ring = _mask(lambda m: m.ellipse([184, -27, 296, 19], fill=255)) & ~sky
    a[ring, :3] = rgb("#8a94a2")
    a[ring & (_YY >= 17), :3] = rgb("#3a404c")
    a[ring & (_XX < 200) & (_YY < 12), :3] = rgb("#aab4c0")
    a[sky] = tmp[sky]
    # a wisp of cloud crossing the hole
    cl = _mask(lambda m: [m.ellipse([252, 2, 272, 9], fill=255), m.ellipse([262, 0, 284, 8], fill=255)]) & sky
    a[cl, :3] = rgb("#ffffff")
    # --- god rays fanning down from the hatch
    rays = [(-38, -0.62, 3.0, 230), (-20, -0.34, 4.5, 250), (-2, -0.08, 6.0, 260), (16, 0.2, 4.0, 250), (34, 0.5, 3.5, 230), (8, 0.04, 2.0, 200)]
    rdist = np.hypot(_XX - 240.0, _YY + 2.0)
    raymask = np.zeros((H, W), dtype=bool)
    yy = _YY.astype(float)
    for (xo, th, w0, ln) in rays:
        cx = 240.0 + xo + yy * math.tan(th)
        hw = w0 + yy * 0.07
        off = np.abs(_XX - cx)
        m = (off < hw) & (_YY > 12) & (_YY < ln)
        edge = np.clip(1 - off / hw, 0, 1)
        lev = np.clip(1 - yy / ln, 0, 1) ** 1.1 * (0.3 + 0.7 * edge) * 0.8
        _light(a, m, "#e8dcb0", 0.28, lev)
        _light(a, m, "#fff6d8", 0.25, lev * 0.45)
        raymask |= m & (_YY < ln - 30)
    glow = (rdist < 90) & (_YY > 10)
    _light(a, glow, "#c8c0a0", 0.14, np.clip(1 - rdist / 90.0, 0, 1) * 0.6)
    # --- grain dust hanging over the pile, pits dropping into the dark
    dust = (np.abs(_XX - 240.0) < 130) & (_YY > 150) & (_YY < 240)
    dl = np.clip(1 - np.abs(_XX - 240.0) / 130.0, 0, 1) ** 0.8 * np.clip((_YY - 150) / 86.0, 0, 1) ** 1.2 * 0.75
    _light(a, dust, "#c89a48", 0.36, dl)
    _light(a, dust, "#f0cc70", 0.32, dl * 0.35)
    for (x0, x1) in [(0, 168), (312, W)]:
        pit = (_XX >= x0) & (_XX < x1) & (_YY >= 230)
        pv = np.clip((_YY - 230) / 26.0, 0, 1)
        dark = a.copy()
        _field(dark, pit, 1 - pv, ["#050607", "#08090c", "#0c0e12", "#12151a", "#1a1e26"])
        a[pit] = dark[pit]
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # grain trickling off the pile into the pits
    grng = random.Random(302)
    for (ex, dirn) in [(168, -1), (311, 1)]:
        for k in range(18):
            gy = 238 + grng.randint(0, 30)
            gx = ex + dirn * (1 + int((gy - 236) * 0.12) + grng.randint(0, 2))
            d.point((gx, gy), fill=_mix("#d8b050", "#08090c", min(0.85, (gy - 236) / 36.0)))
    # --- ladder up the right-hand wall
    lx0, lx1 = 446, 458
    for x in (lx0, lx1):
        d.line([(x, 20), (x, H)], fill="#6a7482")
        d.line([(x + 1, 20), (x + 1, H)], fill="#3a414e")
    for y in range(26, H, 8):
        d.line([(lx0 + 2, y), (lx1 - 1, y)], fill="#7a8492")
        d.line([(lx0 + 2, y + 1), (lx1 - 1, y + 1)], fill="#262b35")
    for y in range(40, H, 48):
        d.rectangle([lx0 - 2, y, lx0 - 1, y + 3], fill="#586272")
        d.rectangle([lx1 + 2, y, lx1 + 3, y + 3], fill="#586272")
    # --- access door on the left wall, long since rusted shut
    dx0, dy0, dx1, dy1 = 12, 134, 42, 180
    d.rounded_rectangle([dx0 - 2, dy0 - 2, dx1 + 2, dy1 + 2], radius=5, fill="#262b35")
    d.rounded_rectangle([dx0, dy0, dx1, dy1], radius=4, fill="#3e4654")
    d.rounded_rectangle([dx0 + 3, dy0 + 3, dx1 - 3, dy1 - 3], radius=3, fill="#343b48")
    d.line([(dx0 + 1, dy0 + 4), (dx0 + 1, dy1 - 4)], fill="#56606e")
    for (bx, by) in [(dx0 + 2, dy0 + 2), (dx1 - 2, dy0 + 2), (dx0 + 2, dy1 - 2), (dx1 - 2, dy1 - 2), (dx0 + 2, (dy0 + dy1) // 2), (dx1 - 2, (dy0 + dy1) // 2)]:
        d.point((bx, by), fill="#8a94a2")
    hx_, hy_ = (dx0 + dx1) // 2, (dy0 + dy1) // 2
    d.ellipse([hx_ - 5, hy_ - 5, hx_ + 5, hy_ + 5], outline="#6a7482")
    d.line([(hx_ - 5, hy_), (hx_ + 5, hy_)], fill="#6a7482")
    d.line([(hx_, hy_ - 5), (hx_, hy_ + 5)], fill="#6a7482")
    d.point((hx_, hy_), fill="#a4aebc")
    d.line([(dx0 + 4, dy1 - 2), (dx0 + 6, dy1 + 10)], fill="#6e3a20")
    d.line([(dx1 - 6, dy1 - 2), (dx1 - 5, dy1 + 7)], fill="#6e3a20")
    # --- warning placard by the left pit
    px_, py_ = 27, 204
    d.polygon([(px_, py_ - 9), (px_ + 9, py_), (px_, py_ + 9), (px_ - 9, py_)], fill="#d8a830")
    d.polygon([(px_, py_ - 7), (px_ + 7, py_), (px_, py_ + 7), (px_ - 7, py_)], fill="#f0c840")
    d.rectangle([px_, py_ - 4, px_ + 1, py_ + 1], fill="#1c2028")
    d.rectangle([px_, py_ + 3, px_ + 1, py_ + 4], fill="#1c2028")
    # --- brackets under every catwalk ledge, with a soft shadow on the wall
    ledges = [(88, 176, 200), (304, 392, 200), (184, 296, 164), (64, 152, 128), (328, 416, 128), (192, 288, 92), (96, 176, 56), (304, 384, 56)]
    a = np.array(img)
    for (x0, x1, y) in ledges:
        sh = (_XX >= x0 + 2) & (_XX < x1 - 2) & (_YY >= y + 6) & (_YY < y + 13)
        _light(a, sh, "#0e1014", 0.5, np.clip(1 - (_YY - y - 6) / 7.0, 0, 1) * 0.9)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    steel, steel_hi, steel_dk = "#7a8492", "#a4aebc", "#3e4552"
    for (x0, x1, y) in ledges:
        for (bx, dirn) in [(x0 + 10, 1), (x1 - 12, -1)]:
            d.rectangle([bx, y + 5, bx + 2, y + 20], fill=steel)
            d.line([(bx, y + 5), (bx, y + 20)], fill=steel_hi)
            d.line([(bx + 2, y + 5), (bx + 2, y + 20)], fill=steel_dk)
            d.line([(bx + 1, y + 18), (bx + 1 + dirn * 9, y + 6)], fill=steel, width=2)
            d.line([(bx + 1, y + 19), (bx + 1 + dirn * 9, y + 7)], fill=steel_dk)
            d.rectangle([bx - 1, y + 20, bx + 3, y + 22], fill=steel_dk)
            d.point((bx + 1, y + 21), fill=steel_hi)
            d.point((bx + 1, y + 9), fill=steel_hi)
    # --- the three grain chutes in the roof (closed)
    for hx in SILO_HATCHES:
        _hatch(d, hx)
    # dust motes glinting in the rays
    mrng = random.Random(303)
    pts = np.argwhere(raymask & (_YY > 16) & (_YY < 230))
    for _ in range(70):
        y, x = pts[mrng.randrange(len(pts))]
        d.point((int(x), int(y)), fill=mrng.choice(["#f0e2b8", "#d8c89a", "#fff6d8"]))
    return img


def silo_hatch_open() -> Image.Image:
    """Opened chute, 24x12 with ink outline. Overlay with its top-left at
    (hatch_x - 12, 0): the gate has slid out to the right and grain is coming."""
    cv = Canvas(24, 12)
    steel, steel_hi, steel_dk = (100, 109, 122, 255), (138, 148, 162, 255), (58, 64, 76, 255)
    box = (106, 115, 128, 255)
    cv.put_flat(cv.rect(8, 0, 15, 3), steel)
    cv.put_flat(cv.rect(9, 0, 9, 3), steel_hi)
    cv.put_flat(cv.rect(15, 0, 15, 3), steel_dk)
    cv.put_flat(cv.rect(6, 3, 17, 4), (69, 76, 88, 255))
    cv.put_flat(cv.rect(6, 3, 17, 3), box)
    cv.put_flat(cv.pixels([(7, 4), (16, 4)]), (164, 174, 188, 255))
    cv.put_flat(cv.rect(3, 5, 20, 8), box)
    cv.put_flat(cv.rect(3, 5, 3, 8), steel_hi)
    cv.put_flat(cv.rect(20, 5, 20, 8), steel_dk)
    cv.put_flat(cv.pixels([(5, 6), (18, 6)]), (184, 194, 204, 255))
    # open mouth: dark throat with grain tumbling out of it
    cv.put_flat(cv.rect(4, 9, 17, 10), (28, 26, 24, 255))
    cv.put_flat(cv.rect(7, 9, 16, 10), (220, 180, 82, 255))
    cv.put_flat(cv.pixels([(8, 9), (11, 9), (14, 9), (10, 10), (13, 10)]), (244, 214, 118, 255))
    cv.put_flat(cv.pixels([(7, 10), (16, 10), (12, 10)]), (170, 128, 50, 255))
    # the gate, slid out sideways
    for x in range(17, 23):
        for y in (9, 10):
            cv.put_flat(cv.pixels([(x, y)]), (240, 192, 64, 255) if (x + y) % 4 < 2 else (42, 42, 48, 255))
    cv.outline_all()
    return cv.image()


# ---------------------------------------------------------------------------
# 3. THE ORCHARD AT GOLDEN HOUR
# ---------------------------------------------------------------------------

ORCH_GROUND = 222
ORCH_HORIZON = 174
ORCH_VP = 240.0
ORCH_SPREAD = 1.7
ORCH_PLANKS = [(56, 168, 162), (92, 148, 118), (312, 424, 162), (332, 388, 118)]
_BARK = {"base": "#5a3a28", "dk": "#3e2618", "mid": "#6e4830", "rim": "#d8984e", "top": "#7a5238"}
_LEAF_BACK = ("#172a1a", "#20361f", "#2c4626", "#3a5a2c", "#1a2e1c")
_LEAF_FRONT = ("#223a22", "#2e4c28", "#46682e", "#6a8a38", "#253e22")


def _row_xy(X, q):
    """Ground point at lateral row offset X and perspective scale q (bigger = nearer)."""
    return ORCH_VP + X * q * ORCH_SPREAD, ORCH_HORIZON + q + 1


def _far_tree(d, x, base, r, cols, apples, rng):
    green, green_dk, rim, trunk = cols
    tw = max(1, round(r / 5))
    d.rectangle([x - tw, base - r * 0.9, x + tw - 1, base], fill=trunk)
    top, bot = base - r * 2.4, base - r * 0.7
    d.ellipse([x - r, top, x + r, bot], fill=green_dk)
    k = max(1, r // 4)
    d.ellipse([x - r, top, x + r - k, bot - k], fill=green)
    if r >= 3:
        # rim light on the side that faces the low sun in the middle
        if x < ORCH_VP:
            d.arc([x - r, top, x + r, bot], -80, 30, fill=rim)
        else:
            d.arc([x - r, top, x + r, bot], 150, 260, fill=rim)
    if apples and r >= 5:
        for _ in range(max(1, r // 3)):
            ax = x + rng.uniform(-r * 0.6, r * 0.5)
            ay = rng.uniform(top + r * 0.5, bot - r * 0.4)
            d.point((ax, ay), fill="#c8483a")


def _limb(d, root_x, tip_x, y, root_th, tip_th):
    """Branch carrying a plank at y: its top hides under the plank, its underside
    thickens and sweeps down into the trunk. Returns the twig tip."""
    step = 1 if tip_x > root_x else -1
    n = abs(tip_x - root_x)
    for i in range(n + 1):
        x = root_x + i * step
        t = i / max(1, n)
        th = tip_th + (root_th - tip_th) * (1 - t) ** 1.6
        if t < 0.25:
            th += 14 * (1 - t / 0.25) ** 2
        y0 = y + 3
        y1 = y0 + th
        d.line([(x, y0), (x, y1)], fill=_BARK["base"])
        d.line([(x, y1 - 1), (x, y1)], fill=_BARK["dk"])
        d.point((x, y0 + 2), fill=_BARK["top"])
    for k in range(1, 4):
        kx = root_x + step * int(n * k / 4)
        d.line([(kx, y + 7), (kx + step * 5, y + 7)], fill=_BARK["dk"])
    # a twig past the tip (a leaf tuft goes on it later)
    tx = tip_x + step * 3
    d.line([(tip_x, y + 5), (tx + step * 4, y - 3)], fill=_BARK["base"], width=2)
    return tx + step * 4, y - 3


def _leaf_ball(d, m, cx, cy, r, pal, rng):
    dk, mid, lt, hi, tex = pal
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dk)
    k = max(2, r // 5)
    d.ellipse([cx - r, cy - r, cx + r - k, cy + r - k - 1], fill=mid)
    d.ellipse([cx - r * 0.8, cy - r * 0.95, cx + r * 0.2, cy - r * 0.15], fill=lt)
    m.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    # leafy scallops: dark 'v's in the shade, bright specks in the light
    for _ in range(int(r * r * 0.1)):
        ang = rng.uniform(0, 2 * math.pi)
        rr = r * math.sqrt(rng.random()) * 0.85
        x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
        lit = (y - cy) + (x - cx) * 0.6 < -r * 0.25
        c = hi if lit else tex
        d.point((x, y), fill=c)
        d.point((x + 1, y + 1), fill=c)
        if not lit:
            d.point((x + 2, y), fill=c)


def _mirror(pts):
    return [(W - x, y, r) for (x, y, r) in pts]


def orchard_bg() -> Image.Image:
    a = np.zeros((H, W, 4), dtype=np.uint8)
    # --- golden-hour sky
    _vband(a, 0, 0, W, ORCH_HORIZON + 4, ["#4e5a9e", "#7a72ac", "#b8829e", "#e89a82", "#f8b870", "#ffd890", "#ffe8b0"], step=7)
    sx, sy = 240, 166
    sd = np.hypot(_XX - sx, (_YY - sy) * 1.1)
    _light(a, sd < 64, "#ffe8a8", 0.35, np.clip(1 - sd / 64.0, 0, 1) * 0.9)
    _light(a, sd < 36, "#fff2c8", 0.4, np.clip(1 - sd / 36.0, 0, 1))
    img = to_img(a)
    d = ImageDraw.Draw(img)
    d.ellipse([sx - 15, sy - 15, sx + 15, sy + 15], fill="#ffe89a")
    d.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], fill="#fff6d0")
    # lit cloud puffs, kept high and lumpy so they never read as ledges
    for (cx_, cy_, w_, seed) in [(84, 34, 70, 1), (350, 22, 90, 2), (300, 58, 50, 3), (30, 76, 40, 4), (446, 84, 44, 5)]:
        crng = random.Random(400 + seed)
        for k in range(5):
            px = cx_ + (k - 2) * w_ / 6 + crng.randint(-3, 3)
            r = crng.randint(5, 9)
            d.ellipse([px - r * 1.6, cy_ - r + 3, px + r * 1.6, cy_ + r - 1], fill="#c07a8e")
        for k in range(5):
            px = cx_ + (k - 2) * w_ / 6 + crng.randint(-3, 3)
            r = crng.randint(4, 7)
            d.ellipse([px - r * 1.5, cy_ - r, px + r * 1.5, cy_ + r - 3], fill="#f0a88a")
            d.ellipse([px - r * 1.2, cy_ - r, px + r * 0.8, cy_ - 1], fill="#ffd0a0")
    # far hills in haze
    a = np.array(img)
    xs = np.arange(W)
    hill = ORCH_HORIZON - 5 - 5 * np.sin(xs * 0.021 + 1.2) - 3 * np.sin(xs * 0.05 + 0.3)
    hm = _YY >= hill[None, :]
    a[hm & (_YY < ORCH_HORIZON + 2), :3] = rgb("#a27a98")
    a[hm & (_YY < hill[None, :] + 1), :3] = rgb("#c4909c")
    # --- ground plane: tree strips and mown alleys converging on the sun
    gy = np.maximum(_YY - ORCH_HORIZON - 1, 1).astype(float)
    Xw = (_XX - ORCH_VP) / (gy * ORCH_SPREAD)
    ground = _YY >= ORCH_HORIZON + 2
    under_row = np.abs(np.mod(np.abs(Xw) - 0.75 + 0.5, 1.0) - 0.5) < 0.22
    near = np.clip((_YY - ORCH_HORIZON) / 48.0, 0, 1)
    gv = near * 0.82 + 0.1 * ~under_row
    _field(a, ground, gv, ["#b08878", "#a08a6c", "#908c5c", "#7e8a4c", "#6c8440", "#5a7838", "#4a6a30", "#3e5e2a"])
    # the creek runs up the middle alley toward the sun
    wob = Xw + 0.05 * np.sin(gy * 0.3)
    creek = ground & (np.abs(wob) < 0.26)
    bank = ground & (np.abs(wob) >= 0.26) & (np.abs(wob) < 0.36)
    _tint(a, bank, "#2e3a1c", 0.35)
    _field(a, creek, 0.25 + 0.75 * (1 - near), ["#8a7a90", "#b8889a", "#e0a080", "#f8c078", "#ffe0a0", "#fff4d0"])
    ripple = creek & ((_YY % 3) == 0) & ((((_XX + _YY * 5) // 3) % 3) == 0)
    _tint(a, ripple, "#a86a50", 0.3)
    glitter = creek & (np.abs(wob) < 0.1) & (((_XX * 7 + _YY * 13) % 11) == 0)
    a[glitter, :3] = rgb("#fff8e0")
    # long backlit shadows of the orchard rows, stretching toward us
    Xs = [sg * (k + 0.75) for k in range(8) for sg in (-1, 1)]
    qs = [1.0 / z for z in np.linspace(1 / 4.5, 1 / 28.0, 11)]
    shadow = np.zeros((H, W), dtype=bool)
    for q in qs:
        for X in Xs:
            x, base = _row_xy(X, q)
            if not -30 < x < W + 30:
                continue
            r = max(1.0, q * 0.5)
            x2, base2 = _row_xy(X, q * 1.45)
            r2 = r * 1.45
            shadow |= _poly_mask([(x - r * 0.45, base), (x + r * 0.45, base), (x2 + r2 * 0.5, base2), (x2 - r2 * 0.5, base2)])
    shadow &= ground & (_YY < ORCH_GROUND) & ~creek
    _light(a, shadow, "#2a3420", 0.3, 0.75)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # --- the receding rows of apple trees
    trng = random.Random(410)
    for q in qs:
        haze = float(np.clip(1 - (q - 4.5) / 22.0, 0, 1))
        cols = (_mix("#3a5430", "#b88a90", 0.75 * haze), _mix("#26381f", "#a07888", 0.7 * haze),
                _mix("#f0c860", "#ffd8a8", 0.4 * haze), _mix("#3e2a1e", "#a07a80", 0.7 * haze))
        for X in sorted(Xs, key=lambda v: -abs(v)):
            x, base = _row_xy(X, q)
            if -30 < x < W + 30:
                _far_tree(d, x, base, max(1, int(round(q * 0.5))), cols, q > 10, trng)
    # near meadow lip before the terrace edge
    a = np.array(img)
    lip = (_YY >= 208) & (_YY < ORCH_GROUND) & ~creek
    _field(a, lip, np.clip((_YY - 208) / 14.0, 0, 1), ["#6a8a3a", "#5a7e34", "#4e702e"])
    img = to_img(a)
    d = ImageDraw.Draw(img)
    grng = random.Random(411)
    for _ in range(160):
        x = grng.randint(0, W - 1)
        y = grng.randint(209, 221)
        if creek[y, x] or bank[y, x]:
            continue
        d.line([(x, y), (x + grng.choice([-1, 0, 1]), y - grng.randint(2, 4))], fill=grng.choice(["#7a9a42", "#8aa84a", "#c8b050", "#4e702e"]))
    # reeds where the creek reaches the lip
    for (rx, lean) in [(224, -1), (227, 0), (253, 1), (256, 0), (221, -1)]:
        d.line([(rx, ORCH_GROUND - 1), (rx + lean, ORCH_GROUND - 9)], fill="#4e6a2a")
        d.rectangle([rx + lean, ORCH_GROUND - 12, rx + lean, ORCH_GROUND - 9], fill="#6a4228")
    # --- the gully and the two terrace edges: steep, dark, going down forever
    a = np.array(img)
    for (x0, x1) in [(0, 40), (216, 264), (440, W)]:
        m = (_XX >= x0) & (_XX < x1) & (_YY >= ORCH_GROUND)
        gv2 = np.clip((_YY - ORCH_GROUND) / 34.0, 0, 1)
        dark = a.copy()
        _field(dark, m, 1 - gv2, ["#08060a", "#0e0a0e", "#160f12", "#221814", "#32241a", "#46321e"])
        a[m] = dark[m]
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # the creek spills over the lip and falls away into the dark
    for x in range(229, 252):
        ln = 8 + (x * 7) % 13
        for y in range(ORCH_GROUND, ORCH_GROUND + ln):
            if (x + y) % 3 == 0:
                d.point((x, y), fill=_mix("#f8d8a0", "#160f12", (y - ORCH_GROUND) / ln))
    for (x0, x1, dirn) in [(216, 226, 1), (254, 264, -1)]:
        rx = x0 if dirn > 0 else x1 - 1
        for y in range(ORCH_GROUND + 2, ORCH_GROUND + 30, 6):
            d.line([(rx, y), (rx + dirn * (3 + (y % 5)), y + 3)], fill="#3a2a1c")
    # --- the hive's anchor: a sprig poking in at the top edge with the rope knotted
    # on. The game draws the rope itself (it swings), so only the knot is painted.
    d.line([(214, 0), (230, 2), (252, 1), (266, 0)], fill=_BARK["base"], width=2)
    d.line([(230, 3), (252, 2)], fill=_BARK["dk"])
    for (lx, ly, r) in [(212, 1, 4), (222, 3, 3), (258, 2, 3), (268, 1, 4)]:
        d.ellipse([lx - r, ly - r, lx + r, ly + r], fill="#2e4c28")
        d.ellipse([lx - r, ly - r, lx + r - 1, ly + r - 2], fill="#46682e")
    d.rectangle([239, 2, 241, 5], fill="#c8a870")
    d.point((240, 6), fill="#8e7654")
    # --- the two big apple trees
    lm = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(lm)
    back_l = [(60, 112, 26), (94, 86, 30), (134, 84, 28), (166, 108, 22), (112, 134, 26), (70, 150, 20), (152, 150, 22), (46, 130, 16), (116, 66, 22)]
    front_l = [(84, 80, 16), (122, 70, 16), (154, 94, 14), (58, 100, 14), (100, 102, 12), (44, 148, 10), (166, 140, 9), (138, 132, 10), (72, 128, 9)]
    lrng = random.Random(420)
    for pts in (back_l, _mirror(back_l)):
        for (cx, cy, r) in pts:
            _leaf_ball(d, md, cx, cy, r, _LEAF_BACK, lrng)
    tufts = []
    for (cx, inner) in [(110, 1), (370, -1)]:
        tw = 18
        x0 = cx - tw // 2
        # roots flaring into the grass
        d.polygon([(x0 - 9, ORCH_GROUND + 2), (x0 + 1, ORCH_GROUND - 12), (x0 + tw - 1, ORCH_GROUND - 12), (x0 + tw + 9, ORCH_GROUND + 2)], fill=_BARK["base"])
        # forks climbing into the leaves (mostly hidden)
        d.line([(cx - 2, 118), (cx - 24, 72)], fill=_BARK["base"], width=6)
        d.line([(cx + 2, 118), (cx + 22, 74)], fill=_BARK["base"], width=6)
        d.line([(cx, 118), (cx + inner * 5, 62)], fill=_BARK["base"], width=5)
        # a limb reaching over the middle to hold the swing plank's rope
        lx1 = cx + inner * 80
        d.line([(cx + inner * 8, 112), (lx1, 90)], fill=_BARK["base"], width=4)
        d.line([(cx + inner * 8, 114), (lx1, 92)], fill=_BARK["dk"])
        d.line([(lx1, 90), (lx1 + inner * 5, 84)], fill=_BARK["base"], width=2)
        tufts.append((lx1 + inner * 5, 84))
        # trunk
        d.polygon([(x0, ORCH_GROUND - 4), (x0 + 2, 110), (x0 + tw - 2, 110), (x0 + tw, ORCH_GROUND - 4)], fill=_BARK["base"])
        rim_x = x0 + tw - 3 if inner > 0 else x0 + 1
        d.rectangle([rim_x, 114, rim_x + 2, ORCH_GROUND - 6], fill=_BARK["mid"])
        d.line([(rim_x + (2 if inner > 0 else 0), 116), (rim_x + (2 if inner > 0 else 0), ORCH_GROUND - 8)], fill=_BARK["rim"])
        shade_x = x0 + 2 if inner > 0 else x0 + tw - 5
        d.rectangle([shade_x, 116, shade_x + 2, ORCH_GROUND - 6], fill=_BARK["dk"])
        for (bx, by, bl) in [(7, 140, 10), (10, 180, 9), (7, 200, 8), (11, 154, 6)]:
            bxx = x0 + (bx if inner > 0 else tw - bx)
            d.line([(bxx, by), (bxx, by + bl)], fill=_BARK["dk"])
        kx = x0 + (8 if inner > 0 else tw - 12)
        d.ellipse([kx, 188, kx + 4, 194], fill=_BARK["dk"])
        d.ellipse([kx + 1, 189, kx + 3, 193], fill="#24160e")
    # limbs under the four branch planks
    for (x0, x1, y) in ORCH_PLANKS:
        cx = 110 if x0 < 240 else 370
        tufts.append(_limb(d, cx - 8, x0 + 1, y, 9, 4))
        tufts.append(_limb(d, cx + 8, x1 - 2, y, 9, 4))
    for pts in (front_l, _mirror(front_l)):
        for (cx, cy, r) in pts:
            _leaf_ball(d, md, cx, cy, r, _LEAF_FRONT, lrng)
    for (tx, ty) in tufts:
        _leaf_ball(d, md, tx, ty - 1, 4, _LEAF_FRONT, lrng)
    # golden rim light on the canopy edges facing the sun, cool sky light on top
    a = np.array(img)
    leafy = np.array(lm) > 127
    toward = _XX < 240
    nb1 = np.where(toward, np.roll(leafy, -1, axis=1), np.roll(leafy, 1, axis=1))
    nb2 = np.where(toward, np.roll(leafy, -2, axis=1), np.roll(leafy, 2, axis=1))
    rim1 = leafy & ~nb1
    rim2 = leafy & nb1 & ~nb2
    a[rim1, :3] = rgb("#e0bc50")
    a[rim2, :3] = rgb("#8a8a3a")
    top = leafy & ~np.roll(leafy, 2, axis=0)
    _light(a, top, "#8aa840", 0.6, 0.55)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    # apples, kept off the planks
    arng = random.Random(430)
    pts = np.argwhere(leafy & (_YY > 50) & (_YY < 176))
    placed = []
    for _ in range(600):
        y, x = (int(v) for v in pts[arng.randrange(len(pts))])
        if any(abs(x - px) < 7 and abs(y - py) < 7 for (px, py) in placed):
            continue
        if any(x0 - 3 <= x <= x1 + 3 and y0 - 4 <= y <= y0 + 16 for (x0, x1, y0) in ORCH_PLANKS):
            continue
        placed.append((x, y))
        if len(placed) >= 56:
            break
    for (x, y) in placed:
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill="#d8342c")
        d.point((x - 1, y - 1), fill="#ff9a70")
        d.point((x + 1, y + 1), fill="#8e1e22")
        d.point((x, y - 2), fill="#4a2e1c")
    # --- the swing plank's ropes (the plank itself is drawn by the game at y 140)
    for ((tx, ty), bx) in [(tufts[0], 203), (tufts[1], 277)]:
        _rope(d, tx - (3 if bx < 240 else -3), ty + 5, bx, 139, col="#e0c890", dk="#9a8058")
    # --- ladder leaning on the right tree, baskets of apples
    lad, lad_dk = "#b88a58", "#7a5634"
    for off in (0, 10):
        d.line([(430 + off, ORCH_GROUND + 1), (398 + off, 170)], fill=lad, width=2)
        d.line([(431 + off, ORCH_GROUND + 1), (399 + off, 170)], fill=lad_dk)
    for k in range(1, 7):
        t = k / 7
        x = 430 + (398 - 430) * t
        y = ORCH_GROUND + 1 + (170 - ORCH_GROUND - 1) * t
        d.line([(x + 1, y), (x + 9, y)], fill=lad)
    for (bx, by, w_) in [(146, ORCH_GROUND, 18), (168, ORCH_GROUND, 14), (298, ORCH_GROUND, 18)]:
        d.polygon([(bx, by - 11), (bx + w_, by - 11), (bx + w_ - 2, by + 1), (bx + 2, by + 1)], fill="#a8743e")
        for yy in range(by - 9, by, 3):
            d.line([(bx + 1, yy), (bx + w_ - 1, yy)], fill="#7a5028")
        for xx in range(bx + 3, bx + w_ - 1, 4):
            d.line([(xx, by - 10), (xx, by)], fill="#c89050")
        d.rectangle([bx - 1, by - 12, bx + w_ + 1, by - 11], fill="#c89050")
        for k in range(w_ // 4):
            ax = bx + 2 + k * 4
            d.ellipse([ax, by - 16, ax + 4, by - 12], fill="#d8342c")
            d.point((ax + 1, by - 15), fill="#ff9a70")
    for (ax, ay) in [(130, 219), (196, 219), (318, 219), (286, 219), (62, 219)]:
        d.rectangle([ax, ay, ax + 2, ay + 2], fill="#c8302a")
        d.point((ax, ay), fill="#ff9a70")
    # pollen and midges drifting in the low light
    prng = random.Random(440)
    for _ in range(34):
        x, y = prng.randint(176, 304), prng.randint(76, 206)
        d.point((x, y), fill=prng.choice(["#fff0b0", "#ffe08a"]))
    return img


# ---------------------------------------------------------------------------

def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    made = {
        "coop_bg": coop_bg(),
        "silo_bg": silo_bg(),
        "orchard_bg": orchard_bg(),
    }
    for name, img in made.items():
        img.convert("RGBA").save(out / f"{name}.png")
    sprites = {
        "coop_hen": coop_hen(),
        "silo_hatch_open": silo_hatch_open(),
    }
    for name, img in sprites.items():
        img.save(out / f"{name}.png")
    print(f"stage backgrounds (pack 3): {len(made)} + {len(sprites)} sprites")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        for name, img in made.items():
            img.resize((W * 2, H * 2), Image.Resampling.NEAREST).save(preview / f"{name}.png")
        for name, img in sprites.items():
            img.resize((img.width * 8, img.height * 8), Image.Resampling.NEAREST).save(preview / f"{name}.png")
