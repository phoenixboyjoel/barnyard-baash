"""Mid-round party events: THE FARMER (peeking head, grabbing hand, sack), the
dinner bell, the King-of-the-Hay crown and floor zone, a falling-cow warning
shadow and the LIGHTS OUT eyes.

Same rules as every other sprite: parts are masks composited with a 1-px ink
outline and top-light / bottom-shadow shading, transparent background,
nearest-neighbour pixels, no randomness. Strips run left to right.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .pixel import INK, Canvas, Material, hexc

WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


def _mat(base: str, hi: str | None = None, sh: str | None = None, hi_f: float = 0.3, sh_f: float = -0.25) -> Material:
    """Material with optional hand-picked highlight / shadow colours."""
    m = Material(base, hi=hi_f, sh=sh_f)
    if hi:
        m.hi = hexc(hi)
    if sh:
        m.sh = hexc(sh)
    return m


# ---- palette -----------------------------------------------------------------

SKIN = _mat("#eda27a", hi="#ffcaa2", sh="#c87458")
SKIN_MAD = _mat("#f2866c", hi="#ffb496", sh="#c4504a")
NOSE = _mat("#f0806c", hi="#ffbca4", sh="#c0484a")
NOSE_MAD = _mat("#f0584e", hi="#ff9a86", sh="#b02a3a")
BROW = _mat("#ece6dc", hi="#ffffff", sh="#a8a0b0")
EYEW = _mat("#fffaf0", hi="#ffffff", sh="#d8d4e0")
STRAW = _mat("#f0c860", hi="#fff0a8", sh="#c89a38")
STRAW_DK = hexc("#a87a2a")
BAND = _mat("#d8423a", hi="#ff7a62", sh="#a02430")
PLAID = _mat("#d8352b", hi="#f4705a", sh="#a82232")
PLAID_DK = hexc("#9a1e2c")
PLAID_XDK = hexc("#5e1426")
PLAID_LT = hexc("#f6b27a")
PLAID_MID = hexc("#c85a4a")
DENIM = _mat("#4470c0", hi="#74a0e8", sh="#2c4a8c")
STITCH = hexc("#f0b848")
BRASS = _mat("#f5c21e", hi="#fff29a", sh="#c47a12")
MOUTH = _mat("#6e1a30", hi="#8e2a40", sh="#4a1024")
TONGUE = _mat("#ea6a84", hi="#ff9aac", sh="#b8405e")
BURLAP = _mat("#c99a5c", hi="#ecc488", sh="#946838")
TWINE = _mat("#8a4a2a", hi="#b87048", sh="#5e2e1c")
IRON = _mat("#5c5a6a", hi="#8a8898", sh="#3a3848")
STEEL = _mat("#b8c0cc", hi_f=0.45, sh_f=-0.3)
GLOW = _mat("#ffd84a", hi="#fff6b8", sh="#d89a26")
VEIN = _mat("#ff3a4a", hi="#ff8a8a", sh="#b8142e")


def _grid(cv: Canvas, rows: list[str], chars: str) -> np.ndarray:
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
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        m |= cv.ellipse(x - r, y - r, x + r, y + r)
    return m


def _plaid(cv: Canvas, m: np.ndarray, period: int, ox: int, oy: int, shade_bottom: int = 0):
    """Red farmer's plaid: dark bands both ways, a thin light thread between."""
    cv.put(m, PLAID, shade_top=1, shade_bottom=shade_bottom)
    yy, xx = np.indices(m.shape)
    u, v = (xx - ox) % period, (yy - oy) % period
    band = max(1, period // 4)
    dv, dh = u < band, v < band
    lt = (u == period // 2 + band // 2) | (v == period // 2 + band // 2)
    inner = m & ~_top_edge(m)
    if shade_bottom:
        inner &= ~(m & ~_shift(m, 0, -1))
    cv.put_flat(inner & (dv ^ dh), PLAID_DK)
    cv.put_flat(inner & dv & dh, PLAID_XDK)
    cv.put_flat(inner & lt & ~(dv | dh), PLAID_LT)
    cv.put_flat(inner & lt & (dv | dh), PLAID_MID)


def _sparkle(cv: Canvas, x: int, y: int, big: bool, col=WHITE, arm=(255, 236, 140, 255)):
    pts = [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)]
    if big:
        pts += [(x, y - 2), (x - 2, y), (x + 2, y), (x, y + 2)]
    cv.put_flat(cv.pixels(pts), arm)
    cv.put_flat(cv.pixels([(x, y)]), col)


def _strip(frames: list[Image.Image]) -> Image.Image:
    fw, fh = frames[0].size
    out = Image.new("RGBA", (fw * len(frames), fh), CLEAR)
    for i, f in enumerate(frames):
        out.paste(f, (i * fw, 0), f)
    return out


# ---- THE FARMER: peeking up from the bottom of the screen ---------------------

PEEK_W, PEEK_H = 128, 96
CX = 64  # face centre line


def _mx(x: float) -> float:
    return 2 * CX - 1 - x


def _brow(cv: Canvas, xo: float, yo: float, xi: float, yi: float, thick: float, side: int) -> np.ndarray:
    """A bushy brow from its outer end to its inner end, with wild hairs."""
    m = cv.blank()
    n = 10
    for i in range(n + 1):
        t = i / n
        x, y = xo + (xi - xo) * t, yo + (yi - yo) * t
        r = thick / 2 * (1.08 - 0.3 * t)
        m |= cv.ellipse(x - r, y - r, x + r, y + r)
    # scruffy hairs flicking up and out at the outer end
    o = side
    m |= cv.poly([(xo, yo - 1), (xo - o * 3, yo - 2), (xo + o * 4, yo - 4)])
    m |= cv.poly([(xo - o * 4, yo - 2), (xo - o * 7, yo - 3), (xo - o * 3, yo - 5)])
    return m


def _eye(cv: Canvas, cx: int, cy: int, mode: str, look: int, skin: Material):
    if mode == "squint":
        white = cv.ellipse(cx - 6, cy - 1, cx + 6, cy + 2)
        cv.put(white, EYEW, shade_top=0, shade_bottom=0)
        cv.put_flat(cv.pixels([(x, cy - 2) for x in range(cx - 6, cx + 7)]), INK)
        cv.put_flat(cv.pixels([(x, cy - 1) for x in range(cx - 5, cx + 6)]), INK)
        cv.put_flat(cv.rect(cx - 1 + look * 3, cy - 1, cx + 1 + look * 3, cy + 1) & white, INK)
        cv.put_flat(cv.pixels([(cx + look * 3, cy)]) & white, (60, 44, 70, 255))
    elif mode == "glance":
        white = cv.ellipse(cx - 6, cy - 3, cx + 6, cy + 3)
        cv.put(white, EYEW, shade_top=0, shade_bottom=1)
        lid = white & cv.rect(0, 0, 127, cy - 2)
        cv.put_flat(lid, skin.sh)
        cv.put_flat(Canvas.dilate(lid) & white & ~lid & cv.rect(0, 0, 127, cy - 1), INK)
        px = cx + look * 4
        cv.put_flat(cv.rect(px - 1, cy - 1, px + 1, cy + 2) & white, INK)
        cv.put_flat(cv.pixels([(px - look, cy - 1)]) & white, WHITE)
    else:  # wide and furious
        white = cv.ellipse(cx - 7, cy - 6, cx + 7, cy + 6)
        cv.put(white, EYEW, shade_top=0, shade_bottom=1)
        # glaring lid slanting down toward the nose
        inner = 1 if cx < CX else -1
        yy, xx = np.indices(white.shape)
        lid = white & (yy < cy - 7 + ((xx - cx) * inner + 4) * 6 / 11)
        cv.put_flat(lid, skin.base)
        cv.put_flat(Canvas.dilate(lid) & white & ~lid, INK)
        cv.put_flat(cv.rect(cx - 1, cy - 1, cx, cy), INK)
        # bloodshot squiggles
        red = hexc("#e8404a")
        cv.put_flat(cv.pixels([(cx - 6, cy - 1), (cx - 5, cy), (cx - 4, cy), (cx + 6, cy + 1), (cx + 5, cy + 2),
                               (cx + 4, cy + 2), (cx - 2, cy + 5), (cx - 2, cy + 4)]) & white & ~Canvas.dilate(lid), red)


def _farmer_frame(f: int) -> Image.Image:
    cv = Canvas(PEEK_W, PEEK_H)
    spotted = f == 3
    look = {0: 0, 1: -1, 2: 1, 3: 0}[f]
    skin = SKIN_MAD if spotted else SKIN
    nose_m = NOSE_MAD if spotted else NOSE
    hy = -4 if spotted else 0          # hat pops up when he spots you
    jaw = 3 if spotted else 0           # jaw drops to shout
    nx = CX + look * 2                  # nose and mouth lean toward the glance

    # -- shoulders in a plaid shirt, cut off by the frame bottom
    torso = cv.rrect(3, 70, 124, 140, 24)
    _plaid(cv, torso, 12, CX - 6, 70)
    collar = cv.poly([(38, 66), (58, 78), (44, 88)]) | cv.poly([(_mx(38), 66), (_mx(58), 78), (_mx(44), 88)])
    _plaid(cv, collar, 6, CX, 66)
    # -- overalls: straps over the shoulders, bib, pocket, brass buckles
    straps = cv.poly([(31, 69), (41, 69), (49, 88), (39, 88)]) | cv.poly([(_mx(31), 69), (_mx(41), 69), (_mx(49), 88), (_mx(39), 88)])
    cv.put(straps, DENIM, shade_top=1, shade_bottom=0)
    bib = cv.rrect(40, 82, 87, 120, 3)
    cv.put(bib, DENIM, shade_top=1, shade_bottom=0)
    stitch = cv.blank()
    for x in range(43, 85, 2):
        stitch[84, x] = True
    for y in range(86, 96, 2):
        stitch[y, 42] = stitch[y, 85] = True
    cv.put_flat(stitch & bib, STITCH)
    pocket = cv.rect(52, 88, 75, 120)
    cv.put(pocket, DENIM, shade_top=1, shade_bottom=0)
    ps = cv.blank()
    for x in range(54, 75, 2):
        ps[90, x] = True
    cv.put_flat(ps, STITCH)
    for bx in (38, _mx(47)):
        buckle = cv.rrect(bx, 81, bx + 9, 88, 1)
        cv.put(buckle, BRASS, shade_top=1, shade_bottom=1)
        cv.put_flat(cv.rect(bx + 3, 83, bx + 6, 85), DENIM.sh)
        cv.put_flat(cv.rect(bx + 4, 83, bx + 5, 85), INK)

    # -- ears and the big jowly head
    ear_l = cv.ellipse(24, 40, 39, 62)
    ear_r = cv.ellipse(_mx(39), 40, _mx(24), 62)
    cv.put(ear_l | ear_r, skin, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.ellipse(27, 45, 34, 57) | cv.ellipse(_mx(34), 45, _mx(27), 57), skin.sh)
    cv.put_flat(cv.pixels([(29, 47), (29, 48), (30, 49), (31, 50), (31, 51), (_mx(29), 47), (_mx(29), 48),
                           (_mx(30), 49), (_mx(31), 50), (_mx(31), 51)]), INK)
    head = cv.ellipse(34, 16, 93, 70) | cv.ellipse(33, 36, 94, 82 + jaw)
    # the head drops a shadow on the shirt and bib
    under = _shift(head, 0, 3) & ~head & cv.mask_opaque()
    cv.put_flat(under & ~Canvas.dilate(head), PLAID_XDK)
    cv.put(head, skin, shade_top=1, shade_bottom=2)

    # -- hat geometry (painted later) so the brim can shade the face
    crown = cv.rrect(39, 5 + hy, 88, 30 + hy, 10)
    crown &= ~cv.ellipse(56, 2 + hy, 71, 7 + hy)
    brim = cv.ellipse(5, 18 + hy, 122, 37 + hy)
    # frayed brim: nicks out of the rim and loose straws poking out
    bcx, bcy, ba, bb = 63.5, 27.5 + hy, 58.5, 9.5
    for deg in (18, 47, 75, 101, 132, 160, 196, 344):
        a = math.radians(deg)
        ex, ey = bcx + math.cos(a) * ba, bcy + math.sin(a) * bb
        brim &= ~cv.rect(ex - 1, ey - 1, ex, ey)
    strands = cv.blank()
    for deg, ln in ((8, 4), (35, 3), (62, 4), (88, 3), (118, 4), (147, 3), (172, 4), (186, 3), (352, 3)):
        a = math.radians(deg)
        ex, ey = bcx + math.cos(a) * (ba - 1), bcy + math.sin(a) * (bb - 1)
        nxv, nyv = math.cos(a) / ba, math.sin(a) / bb
        k = math.hypot(nxv, nyv)
        tx, ty = ex + nxv / k * ln, ey + nyv / k * ln
        strands |= cv.thick_line(ex, ey, tx, ty, 1)
    # the brim shades the top of the face
    shadow = head & _shift(brim, 0, 3) & ~brim
    cv.put_flat(shadow, skin.sh)
    yy, xx = np.indices(head.shape)
    dith = head & _shift(brim, 0, 5) & ~_shift(brim, 0, 3) & ((xx + yy) % 2 == 0)
    cv.put_flat(dith, skin.sh)

    # -- rosy cheeks and a stubbly chin
    cheeks = cv.ellipse(36, 55, 50, 63) | cv.ellipse(_mx(50), 55, _mx(36), 63)
    cv.put_flat(cheeks & head & ((xx + yy) % 2 == 0), hexc("#e8706a") if not spotted else hexc("#d8404a"))
    stub_zone = head & cv.ellipse(38, 58, 89, 86 + jaw) & ~cv.ellipse(nx - 12, 40, nx + 12, 66)
    stub = stub_zone & (((xx * 3 + yy * 5) % 7 == 0) | ((xx + yy * 3) % 11 == 0)) & (yy > 62)
    cv.put_flat(stub, hexc("#a06a62") if not spotted else hexc("#9a4a4c"))
    # smile-less folds from the nose down to the mouth
    folds = cv.thick_line(nx - 13, 58, nx - 15, 70, 1) | cv.thick_line(nx + 12, 58, nx + 14, 70, 1)
    cv.put_flat(folds & head, skin.sh)
    # bags under the eyes
    for ex in (49, _mx(49)):
        cv.put_flat(cv.thick_line(ex - 5, 52, ex + 4, 52, 1) & head, skin.sh)

    # -- white hair sticking out under the hat, crow's feet
    hair = cv.circles([(31, 36, 4), (36, 34, 4), (28, 41, 3), (34, 39, 3)])
    hair |= cv.circles([(_mx(31), 36, 4), (_mx(36), 34, 4), (_mx(28), 41, 3), (_mx(34), 39, 3)])
    hair |= cv.poly([(24, 38), (29, 35), (27, 42)]) | cv.poly([(_mx(24), 38), (_mx(29), 35), (_mx(27), 42)])
    cv.put(hair, BROW, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(30, 38), (33, 36), (_mx(30), 38), (_mx(33), 36), (29, 42), (_mx(29), 42)]), BROW.sh)
    for sgn in (-1, 1):
        ex = CX + sgn * 23
        feet = cv.thick_line(ex, 45, ex + sgn * 3, 43, 1) | cv.thick_line(ex, 47, ex + sgn * 4, 48, 1)
        cv.put_flat(feet & head, skin.sh)

    # -- eyes
    mode = "wide" if spotted else ("squint" if look == 0 else "glance")
    for ex in (49, int(_mx(49))):
        _eye(cv, ex, 46, mode, look, skin)

    # -- the nose: a bridge and a big ruddy bulb
    bridge = cv.poly([(nx - 4, 34), (nx + 3, 34), (nx + 6, 50), (nx - 7, 50)])
    cv.put(bridge, skin, shade_top=0, shade_bottom=0)
    bulb = cv.ellipse(nx - 11, 45, nx + 10, 65)
    cv.put(bulb, nose_m, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.rect(nx - 3, 36, nx - 2, 48) & bridge, skin.hi)
    cv.put_flat(cv.ellipse(nx - 7, 48, nx - 3, 52), nose_m.hi)
    cv.put_flat(cv.pixels([(nx - 6, 49), (nx - 5, 49)]), WHITE)
    cv.put_flat(cv.ellipse(nx - 7, 60, nx - 3, 62) | cv.ellipse(nx + 2, 60, nx + 6, 62), INK)

    # -- mouth and the straw
    if not spotted:
        m = cv.thick_line(nx - 9, 73, nx + 8, 73, 1) | cv.thick_line(nx - 13, 76, nx - 9, 73, 1) | cv.thick_line(nx + 8, 73, nx + 12, 76, 1)
        m |= cv.thick_line(nx - 5, 74, nx + 4, 74, 1)
        cv.put_flat(m, INK)
        cv.put_flat(cv.thick_line(nx - 6, 77, nx + 5, 77, 1) & head, skin.sh)
        tip_dy = {0: 0, 1: -2, 2: 2}[f]
        sx, sy = nx + 10, 74
        ex_, ey_ = nx + 34, 62 + tip_dy
        straw = cv.thick_line(sx, sy, ex_, ey_, 2)
        straw |= cv.thick_line(ex_, ey_, ex_ + 4, ey_ - 3, 1) | cv.thick_line(ex_, ey_, ex_ + 5, ey_ + 0, 1)
        cv.put(straw & ~cv.rect(sx - 3, sy - 2, sx + 1, sy + 2), STRAW, shade_top=1, shade_bottom=0)
        cv.put_flat(cv.thick_line(sx + 6, sy - 3, ex_ - 2, ey_ + 1, 1) & straw, STRAW.sh)
    else:
        mouth = cv.rrect(nx - 13, 66, nx + 13, 85, 8)
        cv.put(mouth, MOUTH, shade_top=0, shade_bottom=0)
        cv.put(cv.ellipse(nx - 9, 77, nx + 9, 90) & mouth, TONGUE, outline=False, shade_top=1, shade_bottom=0)
        cv.put_flat(cv.rect(nx, 79, nx, 84) & mouth, TONGUE.sh)
        teeth = cv.rect(nx - 10, 67, nx + 10, 69) & mouth
        cv.put_flat(teeth, (252, 248, 232, 255))
        cv.put_flat(cv.rect(nx + 2, 67, nx + 5, 69), MOUTH.base)   # the missing tooth
        for x in (nx - 6, nx - 2, nx + 6):
            cv.put_flat(cv.pixels([(x, 69)]), (200, 190, 180, 255))
        cv.put_flat(cv.rect(nx - 10, 70, nx + 10, 70) & mouth, MOUTH.sh)

    # -- the hat: back of the brim, crown and band, then the front of the brim
    back = brim & cv.rect(0, 0, 127, 27 + hy)
    cv.put(back | strands & cv.rect(0, 0, 127, 27 + hy), STRAW, shade_top=1, shade_bottom=0)
    cv.put(crown, STRAW, shade_top=1, shade_bottom=0)
    band = crown & cv.rect(0, 21 + hy, 127, 26 + hy)
    cv.put(band, BAND, outline=False, shade_top=1, shade_bottom=1)
    weave = crown & ~band & (yy % 3 == 0) & ((xx + yy // 3) % 2 == 0) & ~_top_edge(crown)
    cv.put_flat(weave, STRAW.sh)
    cv.put_flat(crown & ~band & (xx >= 82) & ((xx + yy) % 2 == 0), STRAW.sh)
    cv.put_flat(crown & ~band & (xx <= 43) & (xx >= 42) & (yy > 9 + hy), STRAW.hi)
    # the pinch: two creases running down from the dent
    crease = cv.thick_line(58, 8 + hy, 61, 19 + hy, 1) | cv.thick_line(69, 8 + hy, 66, 19 + hy, 1)
    cv.put_flat(crease & crown & ~band, STRAW.sh)
    front = (brim | strands) & cv.rect(0, 28 + hy, 127, 95)
    cv.put(front, STRAW, shade_top=0, shade_bottom=3)
    rim_weave = front & ((xx * 2 + yy) % 5 == 0) & ~(front & ~_shift(front, 0, -1))
    cv.put_flat(rim_weave, STRAW.sh)
    # the brim's underside, seen from below
    under_brim = brim & ~_shift(brim, 0, -4) & cv.rect(0, 30 + hy, 127, 95)
    cv.put_flat(under_brim & ((xx + yy) % 2 == 0), STRAW_DK)

    # -- bushy eyebrows, drawn over everything so they can crawl up the brim
    if spotted:
        bl = (35, 28, 58, 34)            # shot up, still knotted in the middle
        br = bl
    elif look == 0:
        bl = (37, 37, 59, 41)
        br = bl
    elif look < 0:
        bl, br = (37, 38, 59, 41), (37, 33, 59, 36)
    else:
        bl, br = (37, 33, 59, 36), (37, 38, 59, 41)
    brows = _brow(cv, bl[0], bl[1], bl[2], bl[3], 7, -1)
    brows |= _brow(cv, _mx(br[0]), br[1], _mx(br[2]), br[3], 7, 1)
    cv.put(brows, BROW, shade_top=1, shade_bottom=2)

    if spotted:
        # anger vein floating by his temple
        rows = [
            "...vv...vv...",
            "...vv...vv...",
            "...vv...vv...",
            "vvvv.....vvvv",
            "vvv.......vvv",
            ".............",
            ".............",
            ".............",
            "vvv.......vvv",
            "vvvv.....vvvv",
            "...vv...vv...",
            "...vv...vv...",
            "...vv...vv...",
        ]
        v = cv.blank()
        for y_, row in enumerate(rows):
            for x_, ch in enumerate(row):
                if ch == "v":
                    v[3 + y_, 18 + x_] = True
        cv.put(v, VEIN, shade_top=1, shade_bottom=1)
        # shout lines
        sh = cv.blank()
        for (x0, y0, x1, y1) in [(20, 44, 12, 40), (19, 52, 9, 52), (20, 60, 12, 64)]:
            sh |= cv.thick_line(x0, y0, x1, y1, 2) | cv.thick_line(_mx(x0), y0, _mx(x1), y1, 2)
        cv.put(sh, _mat("#ffffff", sh="#ffe27a"), shade_top=0, shade_bottom=1)
        # the straw goes flying
        st = cv.thick_line(100, 12, 112, 3, 2) | cv.thick_line(112, 3, 113, 1, 1) | cv.thick_line(112, 3, 116, 3, 1)
        cv.put(st, STRAW, shade_top=1, shade_bottom=0)
        cv.put_flat(cv.pixels([(96, 16), (94, 18), (98, 18), (95, 21)]) & ~cv.mask_opaque(), WHITE)
    return cv.image()


def farmer_peek() -> Image.Image:
    return _strip([_farmer_frame(i) for i in range(4)])


# ---- the grabbing hand ------------------------------------------------------

NAIL = _mat("#ffd6c6", hi="#fff4ec", sh="#e0a090")


def _hand_frame(closed: bool) -> Image.Image:
    """A giant hand coming down from above: plaid cuff at the top edge."""
    cv = Canvas(48, 56)
    skin = SKIN
    wrist = cv.rect(14, 6, 33, 20)
    cv.put(wrist, skin, shade_top=0, shade_bottom=0)
    if not closed:
        # open and reaching: fingers splayed, thumb stuck out wide
        thumb = _capsule(cv, 35, 20, 43, 36, 3.6)
        cv.put(thumb, skin, shade_top=1, shade_bottom=1)
        back = cv.rrect(9, 12, 37, 36, 8)
        cv.put(back, skin, shade_top=1, shade_bottom=0)
        fingers = [((13, 31), (8, 46)), ((19, 33), (17, 51)), ((26, 33), (27, 52)), ((32, 31), (36, 48))]
        for b, t in fingers:
            fm = _capsule(cv, b[0], b[1], t[0], t[1], 3.3)
            cv.put(fm, skin, shade_top=0, shade_bottom=1)
            kx, ky = b[0] + (t[0] - b[0]) * 0.5, b[1] + (t[1] - b[1]) * 0.5 + 1
            cv.put_flat(cv.thick_line(kx - 2, ky, kx + 1, ky, 1) & fm, skin.sh)
            nm = cv.ellipse(t[0] - 1.7, t[1] - 1, t[0] + 1.7, t[1] + 2.6) & fm
            cv.put(nm, NAIL, outline=False, shade_top=1, shade_bottom=0)
        cv.put(cv.ellipse(40, 33, 44, 38) & thumb, NAIL, outline=False, shade_top=1, shade_bottom=0)
        cv.put_flat(cv.pixels([(12, 27), (13, 27), (19, 28), (20, 28), (26, 28), (27, 28), (32, 27), (33, 27)]), skin.hi)
        cv.put_flat(cv.pixels([(17, 20), (18, 19), (24, 21), (25, 20), (30, 19), (31, 18)]), skin.sh)
    else:
        # clenched: a row of curled fingers with the thumb clamped across them
        back = cv.rrect(9, 12, 38, 36, 8)
        cv.put(back, skin, shade_top=1, shade_bottom=0)
        for i, x in enumerate((9, 16, 23, 30)):
            fm = cv.rrect(x, 29, x + 8, 45 - (1 if i in (0, 3) else 0), 3)
            cv.put(fm, skin, shade_top=1, shade_bottom=1)
            cv.put_flat(cv.rect(x + 2, 39, x + 5, 39) & fm, skin.sh)
        thumb = _capsule(cv, 41, 26, 25, 34, 3.5)
        cv.put(thumb, skin, shade_top=1, shade_bottom=1)
        cv.put(cv.ellipse(21, 31, 26, 36) & thumb, NAIL, outline=False, shade_top=1, shade_bottom=0)
        cv.put_flat(cv.pixels([(16, 19), (17, 18), (23, 20), (24, 19), (29, 18), (30, 17)]), skin.sh)
        sq = cv.thick_line(3, 29, 5, 33, 1) | cv.thick_line(2, 38, 5, 38, 1) | cv.thick_line(44, 29, 42, 33, 1) | cv.thick_line(45, 38, 42, 38, 1)
        cv.put_flat(sq, INK)
    cuff = cv.rect(11, 0, 36, 11)
    _plaid(cv, cuff, 6, 11, 0, shade_bottom=1)
    cv.put_flat(cv.rect(33, 7, 34, 8), (250, 244, 226, 255))
    return cv.image()


def farmer_hand() -> Image.Image:
    return _strip([_hand_frame(False), _hand_frame(True)])


# ---- the sack -----------------------------------------------------------------

def farmer_sack() -> Image.Image:
    cv = Canvas(24, 24)
    yy, xx = np.indices((24, 24))
    # pear-shaped and lumpy: somebody is wriggling in there
    body = cv.ellipse(2, 11, 21, 23) | cv.circles([(6, 15, 4), (17, 14, 4)]) | cv.poly([(9, 8), (14, 8), (19, 14), (4, 14)])
    body |= cv.circles([(18, 11, 2)])
    cv.put(body, BURLAP, shade_top=1, shade_bottom=2)
    inner = body & ~_top_edge(body) & ~(body & ~_shift(body, 0, -1)) & ~(body & ~_shift(body, 0, -2))
    weave = inner & (((yy % 3 == 1) & (xx % 2 == 0)) | ((xx % 3 == 0) & (yy % 2 == 0)))
    cv.put_flat(weave, hexc("#b4884e"))
    folds = cv.thick_line(10, 9, 7, 15, 1) | cv.thick_line(13, 9, 15, 17, 1) | cv.thick_line(11, 10, 11, 14, 1)
    cv.put_flat(folds & body, BURLAP.sh)
    cv.put_flat(cv.pixels([(5, 13), (6, 12), (16, 11), (4, 16)]), BURLAP.hi)
    # patched hole
    patch = cv.rect(12, 16, 16, 19)
    cv.put(patch, _mat("#a8784a", hi="#c89a64", sh="#7a5230"), outline=False, shade_top=1, shade_bottom=0)
    cv.put_flat(patch & Canvas.dilate(~patch), hexc("#7a5230"))
    cv.put_flat(cv.pixels([(11, 17), (13, 15), (15, 15), (17, 18), (14, 20)]), hexc("#f0dcb0"))
    # gathered, frayed top and the drawstring
    frill = cv.poly([(6, 1), (17, 1), (14, 7), (9, 7)])
    frill &= ~cv.pixels([(8, 1), (11, 1), (12, 1), (15, 1)])
    cv.put(frill, BURLAP, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.pixels([(9, 3), (9, 4), (12, 3), (12, 4), (12, 5), (14, 3)]), BURLAP.sh)
    tie = cv.rect(8, 7, 15, 8)
    loops = cv.pixels([(16, 6), (17, 5), (18, 6), (17, 7), (16, 8), (17, 9), (18, 10), (16, 10), (15, 11)])
    cv.put(tie | loops, TWINE, shade_top=1, shade_bottom=0)
    cv.put_flat(tie | loops, TWINE.base)
    cv.put_flat(cv.rect(8, 7, 15, 7), TWINE.hi)
    return cv.image()


# ---- dinner bell --------------------------------------------------------------

def _bell_frame(ring: bool) -> Image.Image:
    cv = Canvas(24, 28)
    ang = math.radians(-8 if ring else 0)
    hx, hy = 12, 8

    def rot(x, y):
        dx, dy = x - hx, y - hy
        return (hx + dx * math.cos(ang) - dy * math.sin(ang), hy + dx * math.sin(ang) + dy * math.cos(ang))

    # iron plate on the beam above and a hook
    cv.put(cv.rect(7, 0, 16, 1), IRON, shade_top=0, shade_bottom=1)
    hook = cv.pixels([(12, 2), (12, 3), (12, 4), (12, 5), (13, 6), (13, 7), (12, 8), (11, 8), (10, 7)])
    cv.put(hook, IRON, shade_top=0, shade_bottom=0)
    # the triangle, open at its bottom-left corner
    top, bl, br = rot(12, 10), rot(5, 23), rot(19, 23)
    gap = rot(11, 23)
    tri = cv.thick_line(*top, *br, 2) | cv.thick_line(*br, *gap, 2) | cv.thick_line(*top, *bl, 2)
    cv.put(tri, BRASS, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([rot(11, 11), rot(10, 13)]) & tri, WHITE)
    # the striker hangs inside on a string and swings into the side to ring it
    sa = math.radians(26 if ring else 0)
    s0 = (12, 9)
    s1 = (s0[0] - math.sin(sa) * 3, s0[1] + math.cos(sa) * 3)
    s2 = (s0[0] - math.sin(sa) * 12, s0[1] + math.cos(sa) * 12)
    cv.put_flat(cv.thick_line(*s0, *s1, 1) & ~tri, hexc("#e8dcc0"))
    rod = cv.thick_line(*s1, *s2, 1)
    cv.put(rod & ~tri, STEEL, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.pixels([s1]) & rod & ~tri, STEEL.hi)
    if ring:
        ringc, core = hexc("#ffe27a"), hexc("#fffbe0")
        left = [(2, 11), (1, 12), (1, 13), (1, 14), (2, 15)]
        right = [(21, 13), (22, 14), (22, 15), (22, 16), (21, 17)]
        far = [(0, 17), (0, 18), (23, 20), (23, 21), (23, 10), (23, 11), (0, 8), (0, 9)]
        cv.put_flat(cv.pixels(left + right + far) & ~cv.mask_opaque(), ringc)
        cv.put_flat(cv.pixels([(1, 13), (22, 15)]) & ~cv.mask_opaque(), core)
        _sparkle(cv, 4, 25, False, WHITE, ringc)
        _sparkle(cv, 21, 4, False, WHITE, ringc)
    return cv.image()


def dinner_bell() -> Image.Image:
    return _strip([_bell_frame(False), _bell_frame(True)])


# ---- King of the Hay -----------------------------------------------------------

def hay_crown() -> Image.Image:
    rows = [
        "................",
        "................",
        ".......ss.......",
        "..s....ss....s..",
        ".sss..ssss..sss.",
        ".sss..ssss..sss.",
        ".ssss.ssss.ssss.",
        ".bbbbbbbbbbbbbb.",
        ".rrrrrrrrrrrrrr.",
        ".bbbbbbbbbbbbbb.",
        ".bbbbbbbbbbbbbb.",
        "................",
    ]
    cv = Canvas(16, 12)
    yy, xx = np.indices((12, 16))
    spikes, band = _grid(cv, rows, "s"), _grid(cv, rows, "br")
    cv.put(spikes | band, STRAW, shade_top=1, shade_bottom=1)
    # bundled straws up the spikes, a braid round the band
    cv.put_flat(spikes & ~_top_edge(spikes) & (xx % 2 == 0) & (yy > 3), STRAW.sh)
    braid = band & ~_grid(cv, rows, "r") & ((xx + yy) % 3 == 0)
    cv.put_flat(braid & (yy > 7), STRAW.sh)
    cv.put_flat(_grid(cv, rows, "r"), BAND.base)
    # a red bow at the front
    bow = cv.pixels([(5, 7), (6, 7), (5, 8), (6, 8), (7, 8), (8, 8), (9, 8), (10, 8), (5, 9), (6, 9), (9, 7), (10, 7), (9, 9), (10, 9)])
    cv.put_flat(bow, BAND.base)
    cv.put_flat(cv.pixels([(6, 7), (9, 7)]), BAND.hi)
    cv.put_flat(cv.pixels([(7, 8), (8, 8), (6, 9), (9, 9)]), BAND.sh)
    # stray straws poking off the spike tips
    cv.put_flat(cv.pixels([(7, 0), (9, 0), (1, 2), (14, 2)]), STRAW.hi)
    cv.put_flat(cv.pixels([(8, 1), (7, 2), (2, 3), (13, 3)]), STRAW.hi)
    return cv.image()


def hay_zone() -> Image.Image:
    cv = Canvas(64, 10)
    yy, xx = np.indices((10, 64))
    mat = cv.rect(1, 6, 62, 8)
    for k in range(9):
        c = 4.5 + 7 * k
        mat |= cv.ellipse(c - 3.3, 3, c + 3.3, 9)
    mat &= cv.rect(1, 0, 62, 8)
    cv.put(mat, GLOW, shade_top=1, shade_bottom=1)
    inner = mat & ~_top_edge(mat) & ~(mat & ~_shift(mat, 0, -1))
    cv.put_flat(inner & ((xx * 2 + yy) % 7 == 0), STRAW.base)
    cv.put_flat(inner & ((xx * 2 - yy) % 9 == 4) & (yy < 7), GLOW.hi)
    for (x, y, big) in [(9, 2, True), (23, 1, False), (38, 2, True), (52, 1, False), (60, 3, False), (30, 6, False), (16, 6, False)]:
        _sparkle(cv, x, y, big)
    return cv.image()


# ---- small helpers for other events ---------------------------------------------

def shadow() -> Image.Image:
    cv = Canvas(24, 6)
    cv.put_flat(cv.ellipse(0, 0, 23, 5), (INK[0], INK[1], INK[2], 110))
    cv.put_flat(cv.ellipse(4, 1, 19, 4), (INK[0], INK[1], INK[2], 150))
    return cv.image()


def eyes_dark() -> Image.Image:
    rows = [
        "oyo..oyo",
        "ywy..ywy",
        "ywy..ywy",
        "oyo..oyo",
    ]
    cv = Canvas(8, 4)
    cv.put_flat(_grid(cv, rows, "o"), hexc("#b87a1e"))
    cv.put_flat(_grid(cv, rows, "y"), hexc("#ffd84a"))
    cv.put_flat(_grid(cv, rows, "w"), hexc("#fffbe0"))
    return cv.image()


# ---- build -------------------------------------------------------------------

SPRITES = (
    ("farmer_peek", farmer_peek, (PEEK_W, PEEK_H)),
    ("farmer_hand", farmer_hand, (48, 56)),
    ("farmer_sack", farmer_sack, (24, 24)),
    ("dinner_bell", dinner_bell, (24, 28)),
    ("hay_crown", hay_crown, (16, 12)),
    ("hay_zone", hay_zone, (64, 10)),
    ("shadow", shadow, (24, 6)),
    ("eyes_dark", eyes_dark, (8, 4)),
)


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    meta: dict = {}
    made: dict[str, Image.Image] = {}
    for name, fn, (fw, fh) in SPRITES:
        img = fn()
        assert img.height == fh and img.width % fw == 0, (name, img.size)
        img.save(out / f"{name}.png")
        meta[name] = {"frame": [fw, fh], "frames": img.width // fw}
        made[name] = img
    (out / "events.json").write_text(json.dumps(meta, indent=1))
    print(f"events: {len(made)} sprites")
    if preview:
        _preview(made, meta, preview)


def _preview(made: dict, meta: dict, preview: Path):
    preview.mkdir(parents=True, exist_ok=True)
    bg = (120, 170, 210, 255)
    for name, img in made.items():
        k = 4 if img.height > 40 else 8
        fw = meta[name]["frame"][0]
        n = meta[name]["frames"]
        sheet = Image.new("RGBA", ((fw * k + 8) * n + 8, img.height * k + 16), bg)
        for i in range(n):
            fr = img.crop((i * fw, 0, (i + 1) * fw, img.height)).resize((fw * k, img.height * k), Image.Resampling.NEAREST)
            sheet.paste(fr, (8 + i * (fw * k + 8), 8), fr)
        sheet.save(preview / f"events_{name}.png")
    _mock(made, preview)


def _mock(made: dict, preview: Path):
    """The events in context on a real stage, at game resolution (and 2x)."""
    root = Path(__file__).resolve().parent.parent.parent / "assets" / "art"
    bg_path, cow_path = root / "stages" / "barnyard_bg.png", root / "animals" / "cow.png"
    if not bg_path.exists() or not cow_path.exists():
        print("events: mock skipped (no stage or cow art)")
        return
    cow = Image.open(cow_path).convert("RGBA").crop((0, 0, 48, 40))
    cow_l = cow.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    ground = 222  # barnyard floor; animals stand with their feet (cell y 36) on it
    hat_pt, eye_pt = (38, 11), (38, 15)

    def frame(name, i):
        img = made[name]
        fw = {"farmer_peek": PEEK_W, "farmer_hand": 48, "dinner_bell": 24}.get(name, img.width)
        return img.crop((i * fw, 0, (i + 1) * fw, img.height))

    for tag, peek, hand in (("", 3, 0), ("_watch", 1, 1)):
        scene = Image.open(bg_path).convert("RGBA")

        def put(img, x, y):
            scene.alpha_composite(img, (int(x), int(y)))

        # KING OF THE HAY: a crowned cow standing in the zone
        put(made["hay_zone"], 250, ground - 9)
        put(cow, 258, ground - 36)
        put(made["hay_crown"], 258 + hat_pt[0] - 8, ground - 36 + hat_pt[1] - 10)
        # the hand coming down on a cow (or already clenched)
        if hand == 0:
            put(cow, 140, ground - 36)
            put(frame("farmer_hand", 0), 140, ground - 36 - 44)
        else:
            put(frame("farmer_hand", 1), 140, ground - 36 - 30)
        put(made["farmer_sack"], 200, ground - 23)
        # a cow falling out of the sky and its warning shadow
        put(made["shadow"], 70, ground - 4)
        put(cow_l, 58, 60)
        put(frame("dinner_bell", 1), 100, 150)
        put(frame("farmer_peek", peek), 480 - PEEK_W - 6, 270 - PEEK_H)
        scene.save(preview / f"events_mock{tag}.png")
        scene.resize((960, 540), Image.Resampling.NEAREST).save(preview / f"events_mock{tag}_2x.png")
    # LIGHTS OUT: darkened stage, glowing eyes where the animals' eyes are
    lo = Image.open(bg_path).convert("RGBA")
    lo.alpha_composite(Image.new("RGBA", lo.size, (12, 8, 24, 225)))
    for (x, y, img) in [(140, ground - 36, cow), (258, ground - 36, cow), (330, ground - 36, cow)]:
        lo.alpha_composite(made["eyes_dark"], (x + eye_pt[0] - 4, y + eye_pt[1] - 2))
    lo.resize((960, 540), Image.Resampling.NEAREST).save(preview / "events_lightsout_2x.png")
