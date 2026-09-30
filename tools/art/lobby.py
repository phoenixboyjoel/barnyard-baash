"""The front end's barn: the lobby backdrop (a warm barn interior in
cross-section: plank wall, roof truss, a round window with light shafts,
lanterns, four stalls with painted numbers, and big open back doors behind
the hay wagon) and the dresser-mirror that is each stall's wardrobe.

Drawn flat with plain PIL so it doesn't depend on the animal toolkit. The
game dims and softens the backdrop (bg_grade.gdshader), so it can be busy."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 480, 270
INK = (28, 18, 35, 255)

# layout shared with src/lobby/stage_barn.gd
FLOOR_Y = 222
LOFT_Y = 146
POSTS = (96, 192, 288, 384)


def hexc(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


PLANK = [hexc("#6a412c"), hexc("#734630"), hexc("#664029"), hexc("#704530")]
SEAM = hexc("#43281b")
BEAM = hexc("#4e3020")
BEAM_HI = hexc("#6e4630")
BEAM_SH = hexc("#35201a")
SHADOW = (20, 10, 16)

def _blend(img: Image.Image, box, color, alpha: float):
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(over).rectangle(box, fill=(*color[:3], int(255 * alpha)))
    img.alpha_composite(over)


def _beam(d: ImageDraw.ImageDraw, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=BEAM)
    d.line([x0, y0, x1, y0], fill=BEAM_HI)
    d.line([x0, y1, x1, y1], fill=BEAM_SH)
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], outline=INK)


def _thick_line(d: ImageDraw.ImageDraw, a, b, w, fill):
    d.line([a, b], fill=fill, width=w)


def barn_bg() -> Image.Image:
    rng = random.Random(7)
    img = Image.new("RGBA", (W, H), PLANK[0])
    d = ImageDraw.Draw(img)
    # plank wall, with the odd knot and nail pair
    for i, x in enumerate(range(0, W, 8)):
        d.rectangle([x, 0, x + 7, H], fill=PLANK[(i * 3 + i // 2) % len(PLANK)])
        d.line([x, 0, x, H], fill=SEAM)
        for _ in range(2):
            y = rng.randrange(20, H - 20)
            if rng.random() < 0.5:
                d.point((x + 3, y), fill=SEAM)
                d.point((x + 4, y), fill=SEAM)
            else:
                d.point((x + 2, y), fill=hexc("#8a6040"))
                d.point((x + 5, y), fill=hexc("#8a6040"))
    # roof underside is darker
    for y in range(0, 92):
        a = 0.45 * (1.0 - y / 92.0)
        _blend(img, [0, y, W, y], SHADOW, a)
    d = ImageDraw.Draw(img)
    # round window with sky and a cross
    cx, cy, r = 240, 34, 17
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                t = (yy - (cy - r)) / (2 * r)
                col = (int(126 + 80 * t), int(200 + 40 * t), int(242 + 8 * t), 255)
                img.putpixel((xx, yy), col)
    d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], outline=BEAM, width=3)
    d.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], outline=INK)
    d.rectangle([cx - 1, cy - r, cx + 1, cy + r], fill=BEAM)
    d.rectangle([cx - r, cy - 1, cx + r, cy + 1], fill=BEAM)
    # light shafts from the window
    shaft = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shaft)
    for off, a in ((-10, 26), (6, 20)):
        sd.polygon([(cx + off - 6, cy + 10), (cx + off + 6, cy + 10), (cx + off + 70, FLOOR_Y), (cx + off + 30, FLOOR_Y)], fill=(255, 236, 180, a))
    img.alpha_composite(shaft)
    d = ImageDraw.Draw(img)
    # the A-frame truss
    _thick_line(d, (0, 72), (240, 2), 7, BEAM_SH)
    _thick_line(d, (480, 72), (240, 2), 7, BEAM_SH)
    _thick_line(d, (0, 70), (240, 0), 5, BEAM)
    _thick_line(d, (480, 70), (240, 0), 5, BEAM)
    _beam(d, 0, 60, W - 1, 66)
    for x in (120, 360):
        top = 70 - 70 * min(x, W - x) // 240
        _beam(d, x - 3, top, x + 3, 60)
    # lanterns on chains, with a warm glow
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for lx in (60, 420):
        for rr, a in ((40, 16), (26, 26), (14, 40)):
            gd.ellipse([lx - rr, 84 - rr, lx + rr, 84 + rr], fill=(255, 200, 110, a))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    for lx in (60, 420):
        d.line([lx, 67, lx, 78], fill=hexc("#9aa3ad"))
        d.rectangle([lx - 4, 78, lx + 4, 90], fill=hexc("#3a3a44"), outline=INK)
        d.rectangle([lx - 2, 80, lx + 2, 88], fill=hexc("#ffd36a"))
        d.point((lx - 1, 81), fill=(255, 255, 230, 255))
    # the big open back doors behind the wagon: daylight outside
    bx0, bx1, by0 = 198, 282, 98
    for y in range(by0, FLOOR_Y):
        t = (y - by0) / (FLOOR_Y - by0)
        col = (int(126 + 70 * t), int(200 + 38 * t), int(242 - 10 * t), 255)
        d.line([bx0, y, bx1, y], fill=col)
    # hills, a fence, grass
    for x in range(bx0, bx1 + 1):
        h1 = 176 + int(6 * math.sin(x * 0.07)) + int(3 * math.sin(x * 0.19))
        d.line([x, h1, x, FLOOR_Y], fill=hexc("#8cc86a"))
        h2 = 192 + int(4 * math.sin(x * 0.11 + 1.0))
        d.line([x, h2, x, FLOOR_Y], fill=hexc("#6fb04e"))
    for fx in range(bx0 + 4, bx1, 10):
        d.rectangle([fx, 196, fx + 1, 210], fill=hexc("#f2ead2"))
    d.rectangle([bx0, 200, bx1, 201], fill=hexc("#f2ead2"))
    d.rectangle([bx0, 206, bx1, 207], fill=hexc("#f2ead2"))
    d.rectangle([bx0, 212, bx1, FLOOR_Y], fill=hexc("#5a9a40"))
    # door frame and the two red leaves swung open against the wall
    _beam(d, bx0 - 5, by0 - 6, bx1 + 5, by0 - 1)
    _beam(d, bx0 - 5, by0 - 6, bx0 - 1, FLOOR_Y)
    _beam(d, bx1 + 1, by0 - 6, bx1 + 5, FLOOR_Y)
    for lx0 in (bx0 - 22, bx1 + 6):
        d.rectangle([lx0, by0 + 8, lx0 + 15, FLOOR_Y - 1], fill=hexc("#a8452f"), outline=INK)
        d.line([lx0 + 1, by0 + 9, lx0 + 14, FLOOR_Y - 2], fill=hexc("#e8d8b0"))
        d.line([lx0 + 14, by0 + 9, lx0 + 1, FLOOR_Y - 2], fill=hexc("#e8d8b0"))
        d.rectangle([lx0 + 1, by0 + 9, lx0 + 14, by0 + 10], fill=hexc("#e8d8b0"))
    # stall area under the loft sits in shadow
    _blend(img, [0, LOFT_Y, bx0 - 23, FLOOR_Y], SHADOW, 0.28)
    _blend(img, [bx1 + 22, LOFT_Y, W, FLOOR_Y], SHADOW, 0.28)
    d = ImageDraw.Draw(img)
    # stall posts and rails
    for px in POSTS:
        if bx0 - 24 < px < bx1 + 24:
            continue
        _beam(d, px - 3, LOFT_Y, px + 2, FLOOR_Y - 1)
    for sx0, sx1 in ((0, 93), (99, 175), (305, 381), (387, W - 1)):
        d.rectangle([sx0, 204, sx1, 206], fill=BEAM)
        d.line([sx0, 204, sx1, 204], fill=BEAM_HI)
    # a line of loose hay along the loft edges
    d = ImageDraw.Draw(img)
    for x in range(10, W - 10, 3):
        if bx0 - 4 < x < bx1 + 4:
            continue
        if rng.random() < 0.55:
            h = rng.randrange(1, 4)
            d.line([x, LOFT_Y - h, x, LOFT_Y - 1], fill=hexc("#e3b448") if rng.random() < 0.6 else hexc("#c8963a"))
    # cobwebs in the top corners
    for (ox, sx) in ((2, 1), (W - 3, -1)):
        for k in range(0, 18, 4):
            d.line([ox, 2 + k, ox + sx * (18 - k), 2], fill=(220, 220, 230, 90))
    return img


def dresser() -> Image.Image:
    """The wardrobe: a little dresser with an oval mirror, 20x34."""
    img = Image.new("RGBA", (20, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wood, wood_hi, wood_sh = hexc("#a0663a"), hexc("#c8874a"), hexc("#6e4020")
    # mirror frame and glass
    d.ellipse([3, 0, 16, 19], fill=wood, outline=INK)
    d.ellipse([5, 2, 14, 17], fill=hexc("#8fcfe0"))
    d.line([7, 5, 8, 4], fill=(255, 255, 255, 255))
    d.line([7, 7, 10, 4], fill=(220, 245, 255, 255))
    d.line([9, 13, 12, 10], fill=(200, 235, 245, 255))
    d.rectangle([8, 18, 11, 20], fill=wood_sh, outline=INK)
    # the cabinet with two drawers
    d.rectangle([0, 20, 19, 33], fill=wood, outline=INK)
    d.line([1, 21, 18, 21], fill=wood_hi)
    for y in (23, 28):
        d.rectangle([2, y, 17, y + 3], fill=wood_sh)
        d.rectangle([9, y + 1, 10, y + 2], fill=hexc("#ffcc33"))
    d.rectangle([1, 33, 2, 33], fill=INK)
    d.rectangle([17, 33, 18, 33], fill=INK)
    return img


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    barn_bg().convert("RGB").save(out / "barn_bg.png")
    dresser().save(out / "lobby_dresser.png")
    print("lobby: 2")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        bg = barn_bg()
        bg.alpha_composite(dresser(), (8, 190))
        bg.resize((W * 2, H * 2), Image.Resampling.NEAREST).save(preview / "lobby.png")
