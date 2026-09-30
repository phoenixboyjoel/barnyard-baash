"""Perk card icons (ROUNDS-style perks the round loser picks).

Two strips, same order, left to right:
  perk_icons.png        15 icons, 24x24 each, for the cards (drawn at 1x on 480x270)
  perk_icons_small.png  the same 15 redrawn (not downscaled) at 10x10, for the HUD
  perk_icons.json       {"size": 24, "small": 10, "order": [ids]}

Same rules as every other sprite: parts are masks composited with a 1-px ink
outline and top-light / bottom-shadow shading, transparent background,
nearest-neighbour pixels, no randomness. The 10x10 icons are hand-placed pixel
maps because masks turn to mush at that size.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .pixel import INK, Canvas, Material, hexc

S = 24   # card icon
T = 10   # HUD icon
WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)
FLAT = dict(outline=False, shade_top=0, shade_bottom=0)


def _mat(base: str, hi: str | None = None, sh: str | None = None, hi_f: float = 0.3, sh_f: float = -0.25) -> Material:
    """Material with optional hand-picked highlight / shadow colours."""
    m = Material(base, hi=hi_f, sh=sh_f)
    if hi:
        m.hi = hexc(hi)
    if sh:
        m.sh = hexc(sh)
    return m


def _grid(cv: Canvas, rows: list[str], chars: str) -> np.ndarray:
    """Mask of every cell in an ASCII map whose character is in chars."""
    m = cv.blank()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in chars:
                m[y, x] = True
    return m


def _shift(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    o = np.zeros_like(m)
    h, w = m.shape
    o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return o


def _top_edge(m: np.ndarray) -> np.ndarray:
    return m & ~_shift(m, 0, 1)


def _capsule(cv: Canvas, x0: float, y0: float, x1: float, y1: float, r: float) -> np.ndarray:
    m = cv.blank()
    n = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        m |= cv.ellipse(x - r, y - r, x + r, y + r)
    return m


def _sparkle(cv: Canvas, x: int, y: int, big: bool, col=WHITE, arm=(255, 236, 140, 255)):
    pts = [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)]
    if big:
        pts += [(x, y - 2), (x - 2, y), (x + 2, y), (x, y + 2)]
    cv.put_flat(cv.pixels(pts), arm)
    cv.put_flat(cv.pixels([(x, y)]), col)


# ---- palette -----------------------------------------------------------------

BONE = _mat("#f4e4bc", hi="#fffaf0", sh="#c8ac7a")
SHRIMP = _mat("#ff7a6a", hi="#ffbca4", sh="#d0444e")
STEEL = _mat("#aab4c4", hi="#e4ecf6", sh="#6e7890")
COPPER = _mat("#ff8a2a", hi="#ffc46a", sh="#c0501a")
RED = _mat("#e8323a", hi="#ff7a6a", sh="#a01c2c")
WHITE_M = _mat("#fbf8f2", hi_f=0.6, sh="#c9c6d6")
SAFETY = _mat("#ffc21e", hi="#fff08a", sh="#d0801a")
PAPER_LO = _mat("#c8d4ec", hi="#e4ecfa", sh="#8a9ac0")
LEATHER = _mat("#b8612e", hi="#e0925a", sh="#7e3a1e")
STINK = _mat("#98d43a", hi="#d6f47a", sh="#5a9a2a")
STINK_DK = hexc("#4a8a24")
QUILL = _mat("#f4e6c4", hi="#fffaf0", sh="#c8b48a")
PORCU = _mat("#8a5a3a", hi="#b88a5a", sh="#5e3a26")
ICE = _mat("#4cc4ff", hi="#b8f0ff", sh="#2a86d0")
TWIG = _mat("#b07a44", hi="#d8a86a", sh="#7a4e2a")
TWIG_DK = hexc("#6a4224")
SHELL = _mat("#fff4dc", hi="#ffffff", sh="#e0c89c")
BOLT = _mat("#ffe03a", hi="#fff8b0", sh="#f09a1e")
FRAME = _mat("#54487a", hi="#9a8ac8", sh="#3a3056")
ANVIL = _mat("#7a7890", hi="#b4b2cc", sh="#4e4c64")
BURST = _mat("#ffc21e", hi="#fff08a", sh="#f07a1a")
PINK_NOSE = hexc("#ff8aa8")
LENS = [hexc("#2a2250"), hexc("#3a3a8e"), hexc("#3a86e8"), hexc("#8ad8ff")]
SPEED = hexc("#fff4d6")
SPEED_DIM = hexc("#8ac0ff")
# cursed cards share one accent: a sinister purple (smoke, glow, trim)
CURSE = _mat("#8a4ade", hi="#c08aff", sh="#5a2a9e")
GLASS = _mat("#a8e4f4", hi="#f0fcff", sh="#5aa8cc")
BOMB = _mat("#4a5680", hi="#7a88b8", sh="#2e3656")
CLOVER = _mat("#3cc45a", hi="#8aec7a", sh="#1e8a44")
DOZER = _mat("#ffb81e", hi="#ffe07a", sh="#c87818")
TREAD = _mat("#5a5870", hi="#8a88a0", sh="#3a3850")
FLAME = _mat("#ff8a1e", hi="#ffe45a", sh="#e0401e")


# ---- 24x24 card icons ---------------------------------------------------------

def big_bones() -> Canvas:
    cv = Canvas(S, S)
    shaft = _capsule(cv, 6, 17, 17, 6, 2.7)
    knobs = cv.circles([(4, 15, 3), (8, 19, 3), (15, 4, 3), (19, 8, 3)])
    bone = shaft | knobs
    cv.put(bone, BONE, shade_top=1, shade_bottom=2)
    # a glossy streak along the upper edge of the shaft and the knob tops
    cv.put_flat(cv.pixels([(8, 13), (9, 12), (10, 11), (11, 10), (12, 9), (13, 8)]), BONE.hi)
    cv.put_flat(cv.pixels([(3, 13), (4, 13), (14, 2), (15, 2)]), WHITE)
    return cv


def shrimpy() -> Canvas:
    cv = Canvas(S, S)
    cx, cy, R = 15.0, 12.0, 4.6
    body = cv.blank()
    a0, a1 = 25.0, -215.0  # head (right) round the top to the tail (lower left)
    n = 40
    seg_pts = []
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0 + (a1 - a0) * t)
        x, y = cx + math.cos(a) * R, cy + math.sin(a) * R
        r = 3.4 - 1.9 * t
        body |= cv.ellipse(x - r, y - r, x + r, y + r)
        if i in (8, 15, 22, 29):
            seg_pts.append((a, r))
    tail = cv.poly([(10, 14), (8, 20), (11, 19), (12, 21), (15, 17), (12, 14)])
    cv.put(tail, SHRIMP, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(10, 18), (12, 18), (13, 18)]), SHRIMP.sh)
    cv.put(body, SHRIMP, shade_top=1, shade_bottom=1)
    # shell segments: short radial bands of shadow
    for a, r in seg_pts:
        for k in range(-3, 4):
            x = cx + math.cos(a) * (R + k * 0.8)
            y = cy + math.sin(a) * (R + k * 0.8)
            m = cv.pixels([(round(x), round(y))]) & body & ~_top_edge(body)
            cv.put_flat(m, SHRIMP.sh)
    # face on the head end
    cv.put_flat(cv.pixels([(20, 12)]), INK)
    cv.put_flat(cv.pixels([(19, 11)]), WHITE)
    # antennae swept back over the head
    ant = cv.pixels([(21, 10), (22, 9), (22, 8), (21, 7), (20, 6), (19, 5)])
    cv.put_flat(ant & ~body, INK)
    # little legs under the curl
    cv.put_flat(cv.pixels([(15, 17), (17, 17), (16, 18)]) & ~body, INK)
    # speed lines streaming off to the left
    for (x0, x1, y) in ((1, 6, 8), (0, 5, 12), (2, 7, 16)):
        cv.put_flat(cv.rect(x0, y, x1, y), SPEED_DIM)
        cv.put_flat(cv.rect(x1 - 2, y, x1, y), SPEED)
    return cv


def springy() -> Canvas:
    cv = Canvas(S, S)
    # coiled spring: three flattened rings, back half dark, front half light
    rings = cv.blank()
    fronts = cv.blank()
    for y in (11, 14, 17):
        ring = cv.ellipse(6, y, 17, y + 4) & ~cv.ellipse(8, y + 1, 15, y + 3)
        rings |= ring
        fronts |= ring & cv.rect(0, y + 2, 23, y + 4)
    foot = cv.rect(5, 21, 18, 22)
    spring = rings | foot
    cv.put_flat(Canvas.dilate(spring) & ~spring, INK)
    cv.put_flat(rings, COPPER.sh)
    cv.put_flat(fronts, COPPER.base)
    cv.put_flat(fronts & _top_edge(fronts) & ~_top_edge(rings), COPPER.base)
    cv.put_flat(fronts & ~_shift(fronts, 0, -1), COPPER.hi)
    cv.put(foot, STEEL, outline=False, shade_top=1, shade_bottom=1)
    # the horseshoe, open side up, riding on top: flared heels, nail holes
    rows = [
        "........................",
        "....hhhh........hhhh....",
        ".....hhh........hhh.....",
        ".....hhh........hhh.....",
        ".....hhh........hhh.....",
        ".....hhh........hhh.....",
        ".....hhhh......hhhh.....",
        ".....hhhhh....hhhhh.....",
        "......hhhhhhhhhhhh......",
        "......hhhhhhhhhhhh......",
        ".......hhhhhhhhhh.......",
        ".........hhhhhh.........",
    ]
    shoe = _grid(cv, rows, "h")
    cv.put(shoe, STEEL, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(6, 3), (17, 3), (6, 6), (17, 6), (8, 9), (15, 9)]), INK)
    cv.put_flat(cv.pixels([(4, 1), (5, 1), (18, 1), (19, 1)]), WHITE)
    return cv


def beefcake() -> Canvas:
    cv = Canvas(S, S)
    rows = [
        "........................",
        "...........mmmmmm.......",
        ".........mmmmmmmmmm.....",
        "........mmmmmmmmmmmm....",
        ".......mmmmmmmmmmmmmm...",
        "......mmmmmmmmmmmmmmmm..",
        "......mmmmmmmmmmmmmmmm..",
        ".....tttttmmmmmmmmmmmm..",
        "....ttttttttmmmmmmmmmm..",
        "....tttttttttmmmmmmmmm..",
        "....tttttttttmmmmmmmmm..",
        ".....ttttttttmmmmmmmmm..",
        ".cccccttttttmmmmmmmmmm..",
        ".cccccmmmmmmmmmmmmmmm...",
        ".cccccmmmmmmmmmmmmmmm...",
        ".cccccmmmmmmmmmmmmmm....",
        ".cccccmmmmmmmmmmmmm.....",
        ".ccccc.mmmmmmmmmmm......",
        ".ccccc...mmmmmmm........",
        "........................",
    ]
    glove = _grid(cv, rows, "mt")
    cuff = _grid(cv, rows, "c")
    thumb = _grid(cv, rows, "t")
    cv.put(glove, RED, shade_top=1, shade_bottom=2)
    # thumb: a lobe pressed across the front, lit on top, shadowed underneath
    cv.put_flat(thumb & ~_shift(thumb, 0, -1), RED.sh)
    cv.put_flat(thumb & ~_shift(thumb, -1, 0) & ~_top_edge(glove), RED.sh)
    cv.put_flat(cv.pixels([(6, 8), (7, 8), (8, 8), (9, 8)]), RED.hi)
    # knuckle shine
    cv.put_flat(cv.pixels([(12, 2), (13, 2), (14, 2), (16, 3)]), WHITE)
    cv.put_flat(cv.pixels([(18, 5), (19, 6), (20, 7)]), RED.hi)
    # white cuff with a red lace band
    cv.put(cuff, WHITE_M, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.rect(2, 15, 5, 16), RED.base)
    cv.put_flat(cv.rect(2, 16, 5, 16), RED.sh)
    return cv


def second_wind() -> Canvas:
    cv = Canvas(S, S)
    def wing(side: int) -> np.ndarray:
        ax = 6 if side < 0 else 17
        m = cv.blank()
        for (tx, ty, r) in ((3, 3, 1.6), (3, 7, 1.5), (4, 11, 1.3)):
            ex = tx if side < 0 else 23 - tx
            m |= _capsule(cv, ax, 9, ex, ty, r)
        return m
    wings = wing(-1) | wing(1)
    cv.put(wings, WHITE_M, shade_top=1, shade_bottom=1)
    # feather splits
    cv.put_flat(cv.pixels([(3, 6), (4, 6), (3, 9), (4, 9), (20, 6), (19, 6), (20, 9), (19, 9)]) & wings, WHITE_M.sh)
    heart = cv.circles([(9, 10, 4), (14, 10, 4)]) | cv.poly([(5, 11), (18, 11), (11.5, 19)])
    cv.put(heart, RED, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.pixels([(7, 8), (8, 7), (7, 9)]), WHITE)
    cv.put_flat(cv.pixels([(9, 7), (15, 7), (16, 8)]), RED.hi)
    return cv


def hard_hat() -> Canvas:
    cv = Canvas(S, S)
    dome = cv.ellipse(4, 3, 19, 24) & cv.rect(0, 0, 23, 15)
    cv.put(dome, SAFETY, shade_top=1, shade_bottom=0)
    # raised centre ridge
    cv.put_flat(cv.rect(10, 4, 10, 14), SAFETY.sh)
    cv.put_flat(cv.rect(13, 4, 13, 14), SAFETY.sh)
    cv.put_flat(cv.rect(11, 4, 12, 14), SAFETY.hi)
    cv.put_flat(cv.pixels([(6, 7), (6, 8), (7, 6)]), WHITE)
    brim = cv.rrect(1, 15, 22, 18, 1)
    cv.put(brim, SAFETY, shade_top=1, shade_bottom=1)
    return cv


def glider() -> Canvas:
    cv = Canvas(S, S)
    nose, left, fold, bottom = (22, 2), (1, 11), (9, 13), (11, 21)
    top = cv.poly([nose, left, fold])
    under = cv.poly([nose, fold, bottom])
    flap = cv.poly([fold, bottom, (7, 17)])
    whole = top | under | flap
    cv.put_flat(Canvas.dilate(whole) & ~whole, INK)
    cv.put_flat(under, PAPER_LO.base)
    cv.put_flat(flap, PAPER_LO.sh)
    cv.put_flat(top, WHITE_M.base)
    cv.put_flat(top & _top_edge(top), WHITE)
    crease = cv.thick_line(21, 3, 9, 13, 1)
    cv.put_flat(crease & whole, PAPER_LO.sh)
    # dashed swoosh behind it
    cv.put_flat(cv.pixels([(1, 19), (2, 18), (4, 21), (5, 21), (7, 22)]), SPEED_DIM)
    return cv


def quarterback() -> Canvas:
    cv = Canvas(S, S)
    ang = math.radians(-35)
    ca, sa = math.cos(ang), math.sin(ang)
    L, H = 11.2, 6.6
    ball = cv.blank()
    uu = np.zeros((S, S))
    vv = np.zeros((S, S))
    for y in range(S):
        for x in range(S):
            dx, dy = x - 11.5, y - 11.5
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            uu[y, x], vv[y, x] = u, v
            if abs(u) < L and abs(v) <= H * (1 - (u / L) ** 2):
                ball[y, x] = True
    cv.put(ball, LEATHER, shade_top=1, shade_bottom=2)
    # white stripes near the tips
    stripes = ball & (((uu > 6.3) & (uu < 7.8)) | ((uu < -6.3) & (uu > -7.8)))
    cv.put_flat(stripes & ~_top_edge(ball), hexc("#fff4dc"))
    # laces along the top
    lace = ball & (np.abs(vv + 2.2) < 0.6) & (np.abs(uu) < 4.2)
    cv.put_flat(lace, WHITE)
    for k in (-3, -1, 1, 3):
        tick = ball & (np.abs(uu - k) < 0.55) & (vv > -4.2) & (vv < -0.4)
        cv.put_flat(tick, WHITE)
    cv.put_flat(cv.pixels([(6, 13), (6, 14), (7, 12)]) & ball, LEATHER.hi)
    return cv


def gassy() -> Canvas:
    cv = Canvas(S, S)
    # one ink silhouette; the lobes inside are split with soft shadow arcs
    puffs = [(12, 11, 5.5), (5.5, 14, 3.5), (18.5, 14, 3.5)]
    cloud = cv.rrect(2, 13, 21, 20, 3)
    for (x, y, r) in puffs:
        cloud |= cv.ellipse(x - r, y - r, x + r, y + r)
    cv.put(cloud, STINK, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.pixels([(7, 11), (8, 12), (16, 11), (15, 12)]), STINK.sh)
    cv.put_flat(cv.pixels([(10, 7), (11, 6), (12, 6), (4, 12), (19, 12)]), STINK.hi)
    # a queasy little face
    cv.put_flat(cv.pixels([(9, 13), (10, 14), (9, 15), (15, 13), (14, 14), (15, 15)]), INK)
    cv.put_flat(cv.pixels([(10, 17), (11, 18), (12, 17), (13, 18), (14, 17)]), INK)
    # three stink squiggles rising
    sq = cv.blank()
    for x0, y0, h in ((6, 3, 7), (12, 1, 5), (18, 3, 7)):
        for k in range(h):
            dx = (0, 1, 1, 0, -1, -1)[k % 6]
            sq |= cv.pixels([(x0 + dx, y0 + k)])
    sq &= ~Canvas.dilate(cloud)
    cv.put_flat(Canvas.dilate(sq) & ~sq & ~cv.mask_opaque(), INK)
    cv.put_flat(sq, STINK.hi)
    return cv


def porcupine() -> Canvas:
    cv = Canvas(S, S)
    cx, cy = 11.5, 12.5
    quills = cv.blank()
    for i in range(14):
        a = math.radians(i * (360 / 14) + 6)
        rl = 10.6 if i % 2 == 0 else 9.4
        tip = (cx + math.cos(a) * rl, cy + math.sin(a) * rl)
        b1 = (cx + math.cos(a - 0.36) * 5.8, cy + math.sin(a - 0.36) * 5.8)
        b2 = (cx + math.cos(a + 0.36) * 5.8, cy + math.sin(a + 0.36) * 5.8)
        quills |= cv.poly([tip, b1, b2])
    body = cv.ellipse(cx - 6.5, cy - 6.5, cx + 6.5, cy + 6.5)
    cv.put(quills, QUILL, shade_top=1, shade_bottom=1)
    cv.put(body, PORCU, shade_top=1, shade_bottom=2)
    # a scruff of short quills over the brow
    cv.put_flat(cv.pixels([(8, 7), (10, 6), (13, 6), (15, 7)]), QUILL.base)
    # grumpy little face
    cv.put_flat(cv.pixels([(9, 12), (14, 12)]), INK)
    cv.put_flat(cv.pixels([(8, 10), (9, 11), (15, 10), (14, 11)]), INK)
    cv.put_flat(cv.pixels([(11, 14), (12, 14)]), PINK_NOSE)
    cv.put_flat(cv.pixels([(8, 8), (9, 7)]), PORCU.hi)
    return cv


def chill_pill() -> Canvas:
    cv = Canvas(S, S)
    pill = _capsule(cv, 7.5, 17.5, 17.5, 7.5, 4.3)
    yy, xx = np.indices((S, S))
    lower = pill & ((xx - yy) < 0)
    upper = pill & ~lower
    cv.put_flat(Canvas.dilate(pill) & ~pill, INK)
    cv.put(lower, ICE, outline=False, shade_top=1, shade_bottom=2)
    cv.put(upper, WHITE_M, outline=False, shade_top=1, shade_bottom=2)
    seam = pill & ((xx - yy) == 0)
    cv.put_flat(seam, ICE.sh)
    cv.put_flat(cv.pixels([(14, 6), (15, 5), (16, 5), (13, 7)]), WHITE)
    cv.put_flat(cv.pixels([(5, 15), (6, 14), (7, 13)]), ICE.hi)
    # snowflake glint in the corner
    flake = cv.pixels([(4, 1), (4, 2), (4, 3), (4, 4), (4, 5), (4, 6), (4, 7),
                       (1, 4), (2, 4), (3, 4), (5, 4), (6, 4), (7, 4),
                       (2, 2), (6, 2), (2, 6), (6, 6)])
    cv.put_flat(Canvas.dilate(flake) & ~flake & ~cv.mask_opaque(), INK)
    cv.put_flat(flake, ICE.hi)
    cv.put_flat(cv.pixels([(4, 4)]), WHITE)
    return cv


def egg_layer() -> Canvas:
    cv = Canvas(S, S)
    back = cv.ellipse(2, 11, 21, 17)
    cv.put(back, TWIG, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.ellipse(5, 13, 18, 16), TWIG_DK)
    egg = cv.ellipse(7, 1, 16, 16)
    cv.put(egg, SHELL, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(9, 4), (9, 5), (10, 3)]), WHITE)
    front = cv.ellipse(2, 9, 21, 22) & cv.rect(0, 15, 23, 23)
    cv.put(front, TWIG, shade_top=1, shade_bottom=2)
    yy, xx = np.indices((S, S))
    twigs = front & ~_top_edge(front) & (((xx + yy * 2) % 5) == 0)
    cv.put_flat(twigs, TWIG.sh)
    twigs_hi = front & ~_top_edge(front) & (((xx - yy * 2) % 7) == 0)
    cv.put_flat(twigs_hi, TWIG.hi)
    # stray twigs poking out of the rim
    stray = cv.pixels([(1, 14), (22, 15), (3, 21)])
    cv.put_flat(stray & ~cv.mask_opaque(), TWIG.base)
    return cv


def speed_demon() -> Canvas:
    cv = Canvas(S, S)
    bolt = cv.poly([(14, 1), (5, 13), (11, 13), (8, 22), (19, 9), (13, 9), (18, 1)])
    cv.put(bolt, BOLT, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(14, 2), (13, 3), (12, 4), (11, 5)]) & bolt, WHITE)
    for (x0, x1, y) in ((1, 4, 16), (0, 3, 19), (18, 22, 4)):
        cv.put_flat(cv.rect(x0, y, x1, y), SPEED)
    return cv


def unbothered() -> Canvas:
    cv = Canvas(S, S)
    bar = cv.rect(1, 7, 22, 10)
    lens_l = cv.poly([(1, 9), (11, 9), (10, 17), (3, 17), (1, 13)]) | cv.rrect(1, 9, 11, 17, 3)
    lens_r = cv.poly([(12, 9), (22, 9), (22, 13), (20, 17), (13, 17)]) | cv.rrect(12, 9, 22, 17, 3)
    frame = bar | lens_l | lens_r
    cv.put(frame, FRAME, shade_top=1, shade_bottom=1)
    for lens in (lens_l, lens_r):
        inner = lens & ~Canvas.dilate(~lens) & ~cv.rect(0, 0, 23, 10)
        ys = np.nonzero(inner.any(axis=1))[0]
        y0, y1 = int(ys.min()), int(ys.max())
        for y in range(y0, y1 + 1):
            k = min(3, (y - y0) * 4 // (y1 - y0 + 1))
            cv.put_flat(inner & cv.rect(0, y, 23, y), LENS[k])
    cv.put_flat(cv.rect(11, 8, 12, 8), FRAME.hi)
    # glints
    cv.put_flat(cv.pixels([(3, 13), (4, 12), (5, 11), (14, 13), (15, 12), (16, 11)]), WHITE)
    cv.put_flat(cv.pixels([(9, 15), (20, 15)]), WHITE)
    _sparkle(cv, 20, 3, True)
    return cv


def heavy_lander() -> Canvas:
    cv = Canvas(S, S)
    # impact burst on the floor under the anvil
    pts = []
    for i in range(17):
        a = math.radians(180 + i * (180 / 16))
        r = (10.0, 7.0) if i % 2 == 0 else (6.5, 3.4)
        pts.append((11.5 + math.cos(a) * r[0], 21 + math.sin(a) * r[1]))
    burst = cv.poly(pts) | cv.rect(2, 20, 21, 22)
    cv.put(burst, BURST, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.ellipse(5, 17, 18, 25) & burst, BURST.hi)
    cv.put_flat(cv.ellipse(8, 19, 15, 25) & burst, WHITE)
    # the anvil: horn to the left, flat face, waist, wide foot
    rows = [
        "........................",
        "......hhhhhhhhhhhhhhhh..",
        "..tttttttttttttttttttt..",
        "....tttttttttttttttttt..",
        ".......tttttttttttttt...",
        ".........wwwwwwwww......",
        ".........wwwwwwwww......",
        "........bbbbbbbbbbb.....",
        ".......bbbbbbbbbbbbb....",
        "......bbbbbbbbbbbbbbb...",
        "......bbbbbbbbbbbbbbb...",
        "......bbbbbbbbbbbbbbb...",
    ]
    anv = _grid(cv, rows, "htwb")
    cv.put(anv, ANVIL, shade_top=1, shade_bottom=1)
    cv.put_flat(_grid(cv, rows, "h"), ANVIL.hi)
    cv.put_flat(cv.pixels([(6, 1), (7, 1), (3, 2)]), WHITE)
    cv.put_flat(cv.rect(9, 5, 9, 6) | cv.rect(8, 7, 8, 7), ANVIL.sh)
    return cv


def _curse_smoke(cv: Canvas, puffs: list[tuple[float, float, float]]):
    """The cursed-card motif: a little curl of purple smoke, outlined."""
    m = cv.blank()
    for (x, y, r) in puffs:
        m |= cv.ellipse(x - r, y - r, x + r, y + r)
    m &= ~cv.mask_opaque()
    cv.put(m, CURSE, shade_top=1, shade_bottom=1)


def glass_cannon() -> Canvas:
    cv = Canvas(S, S)
    # purple smoke curling out of the muzzle
    _curse_smoke(cv, [(20.5, 3.5, 1.8), (18, 2.3, 1.0)])
    # glass barrel tapering from a round breech (low left) to the muzzle (up right)
    bx, by, mx, my = 6.0, 15.0, 18.5, 8.0
    L = math.hypot(mx - bx, my - by)
    dx, dy = (mx - bx) / L, (my - by) / L
    px, py = -dy, dx
    barrel = cv.poly([(bx + px * 4.5, by + py * 4.5), (mx + px * 3.0, my + py * 3.0),
                      (mx - px * 3.0, my - py * 3.0), (bx - px * 4.5, by - py * 4.5)])
    barrel |= cv.ellipse(bx - 4.5, by - 4.5, bx + 4.5, by + 4.5)
    barrel |= cv.circles([(bx - dx * 4.0, by - dy * 4.0, 1.2)])
    cv.put(barrel, GLASS, shade_top=1, shade_bottom=2)
    # muzzle lip: a short wider collar at the mouth
    lip = cv.poly([(mx - dx * 1.2 + px * 3.6, my - dy * 1.2 + py * 3.6), (mx + dx * 1.3 + px * 3.6, my + dy * 1.3 + py * 3.6),
                   (mx + dx * 1.3 - px * 3.6, my + dy * 1.3 - py * 3.6), (mx - dx * 1.2 - px * 3.6, my - dy * 1.2 - py * 3.6)])
    cv.put(lip, GLASS, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.thick_line(mx + dx * 1.3 - px * 2.6, my + dy * 1.3 - py * 2.6,
                              mx + dx * 1.3 + px * 2.6, my + dy * 1.3 + py * 2.6, 1) & lip, GLASS.sh)
    # glassy streak along the top of the barrel
    cv.put_flat(cv.thick_line(bx - px * 2.4, by - py * 2.4, mx - dx * 2 - px * 1.2, my - dy * 2 - py * 1.2, 1) & barrel, WHITE)
    # the crack
    crack = cv.pixels([(11, 9), (12, 10), (11, 11), (12, 12), (13, 13), (12, 14)])
    cv.put_flat(crack & barrel, INK)
    cv.put_flat(cv.pixels([(13, 11), (14, 12)]) & barrel, GLASS.sh)
    # cursed purple wheel on the carriage
    wheel = cv.ellipse(6.5, 14, 14.5, 22)
    cv.put(wheel, CURSE, shade_top=1, shade_bottom=1)
    spokes = cv.pixels([(10, 16), (10, 17), (10, 19), (10, 20), (8, 18), (9, 18), (11, 18), (12, 18)])
    cv.put_flat(spokes, CURSE.sh)
    cv.put_flat(cv.pixels([(10, 18)]), INK)
    # the glass glint
    _sparkle(cv, 3, 6, True, WHITE, GLASS.hi)
    return cv


def jetpack() -> Canvas:
    cv = Canvas(S, S)
    # flames first so the nozzles sit on top of them
    for cx in (7, 16):
        outer = cv.poly([(cx - 2.5, 15), (cx + 2.5, 15), (cx + 1.5, 19), (cx, 22), (cx - 1.5, 19)])
        cv.put(outer, FLAME, shade_top=0, shade_bottom=0)
        cv.put_flat(cv.poly([(cx - 1.2, 15), (cx + 1.2, 15), (cx, 20)]), FLAME.hi)
        cv.put_flat(cv.rect(cx - 1, 16, cx, 16), WHITE)
    # nozzles
    for cx in (7, 16):
        cv.put(cv.rect(cx - 2, 14, cx + 1, 15), STEEL, shade_top=1, shade_bottom=1)
    # twin tanks with a steel backplate between
    plate = cv.rect(9, 5, 14, 12)
    cv.put(plate, STEEL, shade_top=1, shade_bottom=1)
    tank_l = cv.rrect(3, 2, 10, 13, 3) | cv.rrect(3, 8, 10, 13, 1)
    tank_r = cv.rrect(13, 2, 20, 13, 3) | cv.rrect(13, 8, 20, 13, 1)
    tanks = tank_l | tank_r
    for t in (tank_l, tank_r):
        cv.put(t, RED, shade_top=1, shade_bottom=2)
    # shine stripes and a white band on each tank
    cv.put_flat(cv.rect(5, 4, 5, 9) | cv.rect(15, 4, 15, 9), RED.hi)
    cv.put_flat(cv.pixels([(5, 3), (15, 3)]), WHITE)
    cv.put_flat(cv.rect(4, 7, 9, 7) & tanks, WHITE_M.base)
    cv.put_flat(cv.rect(14, 7, 19, 7) & tanks, WHITE_M.base)
    cv.put_flat(cv.rect(4, 8, 9, 8) & tanks, WHITE_M.sh)
    cv.put_flat(cv.rect(14, 8, 19, 8) & tanks, WHITE_M.sh)
    # little side fins
    fins = cv.poly([(2, 9), (1, 14), (3, 12)]) | cv.poly([(21, 9), (22, 14), (20, 12)])
    fins &= ~cv.mask_opaque()
    cv.put(fins, STEEL, shade_top=0, shade_bottom=0)
    return cv


def magnet() -> Canvas:
    cv = Canvas(S, S)
    # a horseshoe magnet lying on its side, open to the right
    outer = cv.ellipse(1, 3, 15, 20) | cv.rect(8, 3, 16, 20)
    inner = cv.ellipse(6, 8, 14, 15) | cv.rect(10, 8, 23, 15)
    body = outer & ~inner
    tips = body & cv.rect(13, 0, 23, 23)
    cv.put(body & ~tips, RED, shade_top=1, shade_bottom=2)
    cv.put(tips, STEEL, shade_top=1, shade_bottom=2)
    cv.put_flat(Canvas.dilate(tips) & body & ~tips & cv.rect(12, 0, 12, 23), INK)
    cv.put_flat(cv.pixels([(4, 7), (3, 8), (3, 9), (5, 6)]), WHITE)
    cv.put_flat(cv.rect(7, 4, 11, 4), RED.hi)
    # pull lines drawing junk in
    arcs = cv.pixels([(19, 3), (20, 4), (20, 5), (20, 6), (19, 7),
                      (19, 16), (20, 17), (20, 18), (20, 19), (19, 20),
                      (21, 9), (22, 10), (22, 11), (22, 12), (22, 13), (21, 14)])
    cv.put_flat(arcs & ~cv.mask_opaque(), SPEED)
    return cv


def last_laugh() -> Canvas:
    cv = Canvas(S, S)
    body = cv.ellipse(2, 5, 19, 22)
    cv.put(body, BOMB, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.pixels([(6, 8), (7, 7), (5, 9), (8, 7)]), WHITE)
    cv.put_flat(cv.pixels([(5, 10), (4, 11), (9, 7)]), BOMB.hi)
    # fuse cap and a lit fuse
    cap = cv.poly([(12, 3), (17, 6), (15, 9), (10, 6)])
    cv.put(cap, STEEL, shade_top=1, shade_bottom=1)
    fuse = cv.pixels([(15, 3), (16, 2), (17, 2)])
    cv.put_flat(Canvas.dilate(fuse) & ~fuse & ~cv.mask_opaque(), INK)
    cv.put_flat(fuse, hexc("#e8d0a0"))
    _sparkle(cv, 20, 3, True, WHITE, hexc("#ffc21e"))
    cv.put_flat(cv.pixels([(22, 1), (18, 5)]), hexc("#ff8a1e"))
    # a big cheeky grin
    for ex in (7, 13):
        cv.put_flat(cv.rect(ex, 11, ex + 1, 13), WHITE)
        cv.put_flat(cv.rect(ex + 1, 12, ex + 1, 13), INK)
    cv.put_flat(cv.pixels([(6, 10), (7, 9), (8, 9), (13, 9), (14, 9), (15, 10)]), INK)
    mouth = cv.poly([(5, 15), (17, 15), (15, 18), (11, 20), (7, 18)])
    cv.put_flat(mouth, INK)
    cv.put_flat(cv.rect(7, 16, 15, 16) & mouth, WHITE)
    cv.put_flat(cv.pixels([(9, 16), (13, 16)]), hexc("#c9c6d6"))
    cv.put_flat(cv.pixels([(10, 18), (11, 18), (12, 18)]), hexc("#e85a6a"))
    return cv


def lucky_clover() -> Canvas:
    cv = Canvas(S, S)
    cx, cy = 11.5, 10.0
    # stem first, curling down and right
    stem = cv.thick_line(12, 12, 13, 18, 2) | cv.thick_line(13, 18, 17, 22, 2)
    cv.put(stem, CLOVER, shade_top=0, shade_bottom=0)
    cv.put_flat(stem, CLOVER.sh)
    # four heart-shaped leaves on the diagonals, each with its own ink edge
    for deg in (225, 315, 135, 45):
        a = math.radians(deg)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        c1 = (cx + dx * 5.4 + px * 2.3, cy + dy * 5.4 + py * 2.3)
        c2 = (cx + dx * 5.4 - px * 2.3, cy + dy * 5.4 - py * 2.3)
        leaf = cv.circles([(c1[0], c1[1], 2.9), (c2[0], c2[1], 2.9)])
        leaf |= cv.poly([(cx + dx * 0.8, cy + dy * 0.8), (c1[0] + px * 2.6, c1[1] + py * 2.6), (c2[0] - px * 2.6, c2[1] - py * 2.6)])
        cv.put(leaf, CLOVER, shade_top=1, shade_bottom=1)
        vein = cv.thick_line(cx + dx * 2, cy + dy * 2, cx + dx * 6, cy + dy * 6, 1) & leaf
        cv.put_flat(vein, CLOVER.sh)
    cv.put_flat(cv.pixels([(11, 10), (12, 10), (11, 9), (12, 9)]), CLOVER.sh)
    cv.put_flat(cv.pixels([(6, 3), (5, 4), (4, 5)]), CLOVER.hi)
    _sparkle(cv, 20, 3, True)
    return cv


def bulldozer() -> Canvas:
    cv = Canvas(S, S)
    # purple smoke puffing from the stack
    _curse_smoke(cv, [(5, 3.2, 1.8), (8.2, 2.3, 1.0)])
    stack = cv.rect(5, 5, 6, 9)
    cv.put(stack, TREAD, shade_top=1, shade_bottom=0)
    # cab and body
    cab = cv.rect(8, 3, 14, 10)
    cv.put(cab, DOZER, shade_top=1, shade_bottom=0)
    win = cv.rect(10, 5, 13, 8)
    cv.put_flat(win, CURSE.sh)
    cv.put_flat(cv.pixels([(11, 6), (12, 6)]), CURSE.hi)
    cv.put_flat(cv.pixels([(10, 5)]), CURSE.base)
    body = cv.rect(3, 10, 17, 15)
    cv.put(body, DOZER, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.rect(4, 12, 16, 12), DOZER.sh)
    # push arm and the blade out front
    arm = cv.rect(16, 13, 19, 15)
    cv.put(arm, TREAD, shade_top=1, shade_bottom=1)
    blade = cv.poly([(19, 7), (21, 6), (22, 12), (22, 19), (20, 21), (19, 21)])
    cv.put(blade, STEEL, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.rect(19, 8, 19, 20) & blade, STEEL.sh)
    # the tread with its wheels
    tread = cv.rrect(1, 16, 18, 22, 3)
    cv.put(tread, TREAD, shade_top=1, shade_bottom=1)
    for wx in (5, 9.5, 14):
        w = cv.ellipse(wx - 1.8, 17.2, wx + 1.8, 20.8)
        cv.put_flat(Canvas.dilate(w) & ~w & tread, INK)
        cv.put_flat(w, STEEL.base)
        cv.put_flat(w & _top_edge(w), STEEL.hi)
    cv.put_flat(cv.pixels([(9, 4), (10, 4)]) & cab, WHITE)
    return cv


# ---- 10x10 HUD icons ----------------------------------------------------------
# k ink, w white, then per-icon letters. '.' is clear.

def _paint(rows: list[str], pal: dict[str, tuple]) -> Canvas:
    assert len(rows) == T and all(len(r) == T for r in rows), rows
    cv = Canvas(T, T)
    full = {"k": INK, "w": WHITE, **pal}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                cv.px[y, x] = full[ch]
    return cv


def _m3(m: Material) -> dict[str, tuple]:
    return {"a": m.base, "b": m.hi, "c": m.sh}


def big_bones_s() -> Canvas:
    return _paint([
        "..........",
        ".kk....kk.",
        "kbbk..kbbk",
        "kbaakkaabk",
        ".kaaaaaak.",
        ".kaaaaaak.",
        "kacckkccak",
        "kcck..kcck",
        ".kk....kk.",
        "..........",
    ], _m3(BONE))


def shrimpy_s() -> Canvas:
    return _paint([
        "..........",
        "...kkkkk.k",
        "..kbbbbbkk",
        ".kbacacakk",
        "kbacacakak",
        "kcakkkkaak",
        "kcak..kkk.",
        ".kcakkk...",
        "..kccck...",
        "...kkk....",
    ], _m3(SHRIMP))


def springy_s() -> Canvas:
    return _paint([
        "kkk....kkk",
        "kbbk..kbbk",
        "kaak..kaak",
        "kaaakkaaak",
        ".kcaaaack.",
        "..kkkkkk..",
        ".kooooook.",
        "..kkkkkkk.",
        ".kooooook.",
        ".kkkkkkk..",
    ], {**_m3(STEEL), "o": COPPER.base})


def beefcake_s() -> Canvas:
    return _paint([
        "..........",
        "...kkkkk..",
        "..kbbbbbk.",
        ".kbaaaaabk",
        "kkaaaaaaak",
        "kwkcccaaak",
        "kwkaaacaak",
        "kwkcaaaaak",
        "kkkkccccck",
        "...kkkkkk.",
    ], _m3(RED))


def second_wind_s() -> Canvas:
    return _paint([
        "..........",
        "kkk....kkk",
        "kwwk..kwwk",
        "kwbbkkbbwk",
        "kkaaaaaakk",
        "kwkaaaakwk",
        ".k.kaak.k.",
        "...kcck...",
        "....kk....",
        "..........",
    ], _m3(RED))


def hard_hat_s() -> Canvas:
    return _paint([
        "..........",
        "...kkkk...",
        "..kbbbbk..",
        ".kbacbaak.",
        ".kaacbaak.",
        ".kaacbaak.",
        "kkkkkkkkkk",
        "kbbbbbbbbk",
        "kcccccccck",
        ".kkkkkkkk.",
    ], _m3(SAFETY))


def glider_s() -> Canvas:
    return _paint([
        "........kk",
        "......kkwk",
        "....kkwwwk",
        "..kkwwwwk.",
        "kkwwwwwgk.",
        ".kkkwwggk.",
        "...kgcgk..",
        "...kcgk...",
        "....kck...",
        "....kk....",
    ], {"g": PAPER_LO.base, "c": PAPER_LO.sh})


def quarterback_s() -> Canvas:
    return _paint([
        "..........",
        "......kkk.",
        "....kkbbak",
        "...kbbaack",
        "..kbawaack",
        ".kbwwwacck",
        ".kaawacck.",
        "kaaacckk..",
        "kcckkk....",
        ".kk.......",
    ], _m3(LEATHER))


def gassy_s() -> Canvas:
    return _paint([
        ".g..g..g..",
        "..g..g..g.",
        ".g..g..g..",
        "...kkk....",
        ".kkbbbkkk.",
        "kbbaaakbbk",
        "kaaaaaaaak",
        "kaaaaaaaak",
        "kcccccccck",
        ".kkkkkkkk.",
    ], {**_m3(STINK), "g": STINK.hi})


def porcupine_s() -> Canvas:
    return _paint([
        "....kk....",
        ".k.kqqk.k.",
        ".kqkkkkqk.",
        "..kbbbbk..",
        "kqkkaakkqk",
        "kqkaaaakqk",
        "..kappak..",
        ".kqkcckqk.",
        ".k.kqqk.k.",
        "....kk....",
    ], {**_m3(PORCU), "q": QUILL.base, "p": PINK_NOSE})


def chill_pill_s() -> Canvas:
    return _paint([
        "..........",
        "..........",
        ".kkkkkkkk.",
        "kbbbbwwwwk",
        "kbwaaWWWgk",
        "kaaaaWWWgk",
        "kccccggggk",
        ".kkkkkkkk.",
        "..........",
        "..........",
    ], {**_m3(ICE), "W": WHITE_M.base, "g": WHITE_M.sh})


def egg_layer_s() -> Canvas:
    return _paint([
        "...kkkk...",
        "..kwEEEk..",
        ".kwEEEEEk.",
        ".kEEEEEEk.",
        ".kEEEEEEk.",
        "kkkkkkkkkk",
        "kbabababak",
        "kacacacack",
        ".kcccccck.",
        "..kkkkkk..",
    ], {**_m3(TWIG), "E": SHELL.base})


def speed_demon_s() -> Canvas:
    return _paint([
        ".....kkkk.",
        "....kbbbk.",
        "...kbaak..",
        "..kbaakkk.",
        ".kbaaaaak.",
        ".kkkkaak..",
        "...kaak...",
        "...kak....",
        "..kck.....",
        "..kk......",
    ], _m3(BOLT))


def unbothered_s() -> Canvas:
    return _paint([
        "..........",
        "..........",
        "kkkkkkkkkk",
        "kffffffffk",
        "kwlmkkwlmk",
        "klmmkklmmk",
        "kmmdkkmmdk",
        ".kkk..kkk.",
        "..........",
        "..........",
    ], {"f": FRAME.hi, "l": LENS[3], "m": LENS[2], "d": LENS[1]})


def heavy_lander_s() -> Canvas:
    return _paint([
        "kkkkkkkkk.",
        "kbbbbbbbbk",
        ".kkaaaaaak",
        "...kaaakk.",
        "..kaaaaak.",
        "..kcccccck",
        "kkkkkkkkkk",
        "kykyyyykyk",
        ".k.kyyk.k.",
        "....kk....",
    ], {**_m3(ANVIL), "y": BURST.base})


def glass_cannon_s() -> Canvas:
    return _paint([
        "........pP",
        "......kkkp",
        "..kkkkbbbk",
        ".kbbbbgggk",
        "kbgggkgggk",
        "kggggkcgck",
        "kcPPPPckkk",
        ".kPQpPk...",
        ".kPPPQk...",
        "..kkkk....",
    ], {"g": GLASS.base, "b": GLASS.hi, "c": GLASS.sh, "P": CURSE.base, "Q": CURSE.sh, "p": CURSE.hi})


def jetpack_s() -> Canvas:
    return _paint([
        ".kkk..kkk.",
        "kbbbkkbbbk",
        "kaaakkaaak",
        "kwwwkkwwwk",
        "kaaakkaaak",
        "kcaakkaack",
        ".kkkkkkkk.",
        "kyyk..kyyk",
        ".kok..kok.",
        ".kk....kk.",
    ], {**_m3(RED), "y": FLAME.hi, "o": FLAME.base})


def magnet_s() -> Canvas:
    return _paint([
        "..........",
        ".kkkkkk...",
        "kbbbbuuk.l",
        "kaaaassk..",
        "kaakkkkk.l",
        "kaak......",
        "kaakkkkk.l",
        "kaaaassk..",
        "kccccttk.l",
        ".kkkkkk...",
    ], {**_m3(RED), "s": STEEL.base, "u": STEEL.hi, "t": STEEL.sh, "l": SPEED})


def last_laugh_s() -> Canvas:
    return _paint([
        ".......y.y",
        "......kky.",
        "...kkkksk.",
        "..kbbbksk.",
        ".kbwkaawkk",
        "kbawkaawak",
        "kaaaaaaaak",
        "kakwwwwkak",
        ".kakkkkak.",
        "..kkkkkk..",
    ], {**_m3(BOMB), "s": STEEL.base, "y": hexc("#ffc21e")})


def lucky_clover_s() -> Canvas:
    return _paint([
        ".kk...kk..",
        "kbak.kbak.",
        "kaaakaaak.",
        ".kaacaak..",
        "..kcack...",
        ".kaacaak..",
        "kaaakaaak.",
        "kcck.kcck.",
        ".kk.kckk..",
        ".....kk...",
    ], _m3(CLOVER))


def bulldozer_s() -> Canvas:
    return _paint([
        "pP........",
        "Pkk.kkkk..",
        ".ktkkQpkk.",
        ".ktkkQQksk",
        "kbbbbbbksk",
        "kaaaaaaksk",
        "kccccccksk",
        "ktttttttk.",
        "ksTsTsTsk.",
        ".kkkkkkk..",
    ], {**_m3(DOZER), "P": CURSE.base, "p": CURSE.hi, "Q": CURSE.sh,
        "t": TREAD.base, "T": TREAD.sh, "s": STEEL.base})


# ---- table + build ------------------------------------------------------------

PERKS = (
    ("big_bones", "BIG BONES", big_bones, big_bones_s),
    ("shrimpy", "SHRIMPY", shrimpy, shrimpy_s),
    ("springy", "SPRINGY HOOVES", springy, springy_s),
    ("beefcake", "BEEFCAKE", beefcake, beefcake_s),
    ("second_wind", "SECOND WIND", second_wind, second_wind_s),
    ("hard_hat", "HARD HAT", hard_hat, hard_hat_s),
    ("glider", "GLIDER", glider, glider_s),
    ("quarterback", "QUARTERBACK", quarterback, quarterback_s),
    ("gassy", "GASSY", gassy, gassy_s),
    ("porcupine", "PORCUPINE", porcupine, porcupine_s),
    ("chill_pill", "CHILL PILL", chill_pill, chill_pill_s),
    ("egg_layer", "EGG LAYER", egg_layer, egg_layer_s),
    ("speed_demon", "SPEED DEMON", speed_demon, speed_demon_s),
    ("unbothered", "UNBOTHERED", unbothered, unbothered_s),
    ("heavy_lander", "HEAVY LANDER", heavy_lander, heavy_lander_s),
    # second wave; glass_cannon and bulldozer are CURSED (purple accent)
    ("glass_cannon", "GLASS CANNON", glass_cannon, glass_cannon_s),
    ("jetpack", "JETPACK HOOVES", jetpack, jetpack_s),
    ("magnet", "JUNK MAGNET", magnet, magnet_s),
    ("last_laugh", "LAST LAUGH", last_laugh, last_laugh_s),
    ("lucky_clover", "LUCKY CLOVER", lucky_clover, lucky_clover_s),
    ("bulldozer", "BULLDOZER", bulldozer, bulldozer_s),
)
CURSED = ("glass_cannon", "bulldozer")


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    big = Image.new("RGBA", (S * len(PERKS), S), CLEAR)
    small = Image.new("RGBA", (T * len(PERKS), T), CLEAR)
    made = []
    for i, (pid, name, fn, fn_s) in enumerate(PERKS):
        cv, cs = fn(), fn_s()
        assert (cv.w, cv.h) == (S, S) and (cs.w, cs.h) == (T, T), pid
        a, b = cv.image(), cs.image()
        big.paste(a, (i * S, 0))
        small.paste(b, (i * T, 0))
        made.append((pid, name, a, b))
    big.save(out / "perk_icons.png")
    small.save(out / "perk_icons_small.png")
    meta = {"size": S, "small": T, "order": [p[0] for p in PERKS]}
    (out / "perk_icons.json").write_text(json.dumps(meta, indent=1))
    print(f"perks: {len(PERKS)} icons")
    if preview:
        _preview(made, preview)


# ---- preview: mock cards ------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent.parent
CARD_W, CARD_H = 72, 92
CARD_FILL = hexc("#2a2036")
CARD_COLS = {
    "big_bones": "#e8823a", "shrimpy": "#ff6a9a", "springy": "#3a86e8", "beefcake": "#e8323a",
    "second_wind": "#e84a7a", "hard_hat": "#e0a01e", "glider": "#3aa8e8", "quarterback": "#b8612e",
    "gassy": "#6ab82e", "porcupine": "#8a5a3a", "chill_pill": "#2ab8d8", "egg_layer": "#d8a040",
    "speed_demon": "#f0b020", "unbothered": "#7a5ad8", "heavy_lander": "#6e6c84",
    "glass_cannon": "#8a4ade", "jetpack": "#e8323a", "magnet": "#c8323a",
    "last_laugh": "#4a5680", "lucky_clover": "#2ea84a", "bulldozer": "#8a4ade",
}


def _font(size: int = 8):
    p = ROOT / "assets" / "fonts" / "barnyard_small.ttf"
    try:
        return ImageFont.truetype(str(p), size)
    except OSError:
        return ImageFont.load_default()


def _card(pid: str, name: str, icon: Image.Image) -> Image.Image:
    img = Image.new("RGBA", (CARD_W + 2, CARD_H + 2), CLEAR)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.rectangle([0, 0, CARD_W + 1, CARD_H + 1], fill=INK)
    d.rectangle([1, 1, CARD_W, CARD_H], fill=CARD_FILL)
    col = hexc(CARD_COLS.get(pid, "#888888"))
    d.rectangle([1, 1, CARD_W, 12], fill=col)
    d.rectangle([1, 13, CARD_W, 13], fill=INK)
    f = _font()
    w = d.textlength(name, font=f)
    d.text((1 + (CARD_W - w) // 2, 3), name, font=f, fill=hexc("#fff4d6"))
    img.alpha_composite(icon, (1 + (CARD_W - S) // 2, 20))
    lines = ("CURSED!", "GOOD AND BAD") if pid in CURSED else ("LASTS THE", "WHOLE MATCH")
    for k, line in enumerate(lines):
        w = d.textlength(line, font=f)
        d.text((1 + (CARD_W - w) // 2, 56 + k * 10), line, font=f, fill=hexc("#b8a8c8"))
    return img


def _preview(made, preview: Path):
    preview.mkdir(parents=True, exist_ok=True)
    bg = hexc("#5a7aa0")
    cards = [_card(pid, name, a) for pid, name, a, _b in made]
    cw, ch = cards[0].size
    n = len(cards)
    pad = 4
    # row 1: every card at 1x; rows 2..: cards at 3x, 7 per row; last: HUD icons
    w1 = n * (cw + pad) + pad
    cols3 = 7
    w3 = cols3 * (cw * 3 + pad) + pad
    W = max(w1, w3)
    rows3 = (n + cols3 - 1) // cols3
    small_h = 10 + 4 * T + 8 + T + 8
    H = pad + ch + pad + rows3 * (ch * 3 + pad) + small_h + pad
    sheet = Image.new("RGBA", (W, H), bg)
    for i, c in enumerate(cards):
        sheet.alpha_composite(c, (pad + i * (cw + pad), pad))
    y3 = pad + ch + pad
    for i, c in enumerate(cards):
        big = c.resize((cw * 3, ch * 3), Image.Resampling.NEAREST)
        sheet.alpha_composite(big, (pad + (i % cols3) * (cw * 3 + pad), y3 + (i // cols3) * (ch * 3 + pad)))
    ys = y3 + rows3 * (ch * 3 + pad)
    strip = Image.new("RGBA", (T * n + (n - 1) * 2, T), CLEAR)
    for i, (_p, _n, _a, b) in enumerate(made):
        strip.alpha_composite(b, (i * (T + 2), 0))
    dark = Image.new("RGBA", (strip.width + 8, strip.height + 8), CARD_FILL)
    dark.alpha_composite(strip, (4, 4))
    sheet.alpha_composite(dark, (pad, ys + 4))
    sheet.alpha_composite(strip, (pad + dark.width + 8, ys + 8))
    big = dark.resize((dark.width * 4, dark.height * 4), Image.Resampling.NEAREST)
    sheet.alpha_composite(big, (pad + dark.width * 2 + 24, ys + 4))
    sheet.save(preview / "perks.png")
    # a 1x-only strip and the same at 2x (the game on a 960x540 window)
    one = sheet.crop((0, 0, w1, pad * 2 + ch))
    one.save(preview / "perks_1x.png")
    one.resize((one.width * 2, one.height * 2), Image.Resampling.NEAREST).save(preview / "perks_1x_at2x.png")
