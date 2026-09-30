"""Wearable hats. Each hat is its own PNG plus an anchor: the hat pixel that sits
exactly on the animal's hat point (the top-centre of the head, `hat[i]` in the
animal's json). For most hats that is the bottom-centre pixel of the brim or
band, outline included, so the brim swallows the head's top outline.

Hats are drawn for an animal facing right (+x); fronts and bills point right.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .pixel import INK, Canvas, Material, hexc

WHITE = (255, 255, 255, 255)
FLAT = dict(outline=False, shade_top=0, shade_bottom=0)


def _mat(base: str, hi: str | None = None, sh: str | None = None, hi_f: float = 0.3, sh_f: float = -0.25) -> Material:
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


def _canvas(rows: list[str]) -> Canvas:
    w = max(len(r) for r in rows)
    return Canvas(w, len(rows))


def _bottom(cv: Canvas, x: int) -> tuple[int, int]:
    """Anchor at column x on the lowest opaque row."""
    ys = np.nonzero(cv.mask_opaque().any(axis=1))[0]
    return (x, int(ys.max()))


# ---- palette -----------------------------------------------------------------

LEATHER = _mat("#b8743a", hi="#e0a262", sh="#8a5028")
LEATHER_DK = _mat("#5e3422", hi="#7a4a30", sh="#44241a")
SILK = _mat("#453d5c", hi="#6e6690", sh="#2e2840")
RED = _mat("#e8323a", hi="#ff7a6a", sh="#a01c2c")
GOLD = _mat("#f5c21e", hi="#fff29a", sh="#c47a12")
STRAW = _mat("#f0c860", hi="#fff0a8", sh="#c89a38")
WHITE_M = _mat("#fbf8f2", hi_f=0.6, sh="#c9c6d6")
STEEL = _mat("#aab4c4", hi="#e4ecf6", sh="#6e7890")
HORN = _mat("#f4e6c4", hi="#fffaf0", sh="#c8b48a")
YELLOW = _mat("#ffd23a", hi="#fff29a", sh="#e0962a")
ORANGE = _mat("#ff7a1a", hi="#ffb04a", sh="#c8501a")
GREEN = _mat("#4cb844", hi="#9ae66a", sh="#2c7a34")
BLUE = _mat("#3a86e8", hi="#8ac0ff", sh="#2456a8")
PINK = _mat("#ff5aa8", hi="#ff9ccc", sh="#c02a78")
TEAL = _mat("#22b8a0", hi="#7ae6cc", sh="#16806e")


# ---- hats --------------------------------------------------------------------

def cowboy():
    rows = [
        "...............",
        ".....cc.cc.....",
        "....ccccccc....",
        "....ccccccc....",
        "....bbbbbbb....",
        ".r...........r.",
        ".rrrrrrrrrrrrr.",
        "..rrrrrrrrrrr..",
        "...............",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "cb"), LEATHER, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "b"), LEATHER_DK.base)
    cv.put(_grid(cv, rows, "r"), LEATHER, shade_top=1, shade_bottom=1)
    return cv, _bottom(cv, 7)


def top_hat():
    rows = [
        "...........",
        "..ttttttt..",
        "..ttttttt..",
        "..ttttttt..",
        "..ttttttt..",
        "..ttttttt..",
        "..rrrrrrr..",
        "..ttttttt..",
        ".bbbbbbbbb.",
        "...........",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "tr"), SILK, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "r"), RED.base)
    cv.put(_grid(cv, rows, "b"), SILK, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.pixels([(3, 2), (3, 3), (3, 4)]), SILK.hi)
    return cv, _bottom(cv, 5)


def tiny_top_hat():
    rows = [
        ".......",
        "..ttt..",
        "..ttt..",
        "..rrr..",
        ".bbbbb.",
        ".......",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "tr"), SILK, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "r"), RED.base)
    cv.put(_grid(cv, rows, "b"), SILK, shade_top=1, shade_bottom=0)
    return cv, _bottom(cv, 3)


def party_hat():
    rows = [
        ".........",
        "...ppp...",
        "...ppp...",
        "....c....",
        "...ccc...",
        "...ccc...",
        "..ccccc..",
        "..ccccc..",
        ".ccccccc.",
        ".ccccccc.",
        ".........",
    ]
    cv = _canvas(rows)
    cone = _grid(cv, rows, "c")
    cv.put(cone, PINK, shade_top=0, shade_bottom=1)
    stripes = cv.blank()
    for y in range(cv.h):
        for x in range(cv.w):
            if (x + y) % 4 in (0, 1):
                stripes[y, x] = True
    cv.put_flat(stripes & cone & ~cv.rect(0, 9, cv.w, 9), YELLOW.base)
    cv.put_flat(stripes & cone & cv.rect(0, 9, cv.w, 9), YELLOW.sh)
    cv.put(_grid(cv, rows, "p"), _mat("#5ad8ff", hi="#c0f4ff", sh="#2a98d0"), shade_top=1, shade_bottom=1)
    return cv, _bottom(cv, 4)


def crown():
    rows = [
        "...........",
        ".g...g...g.",
        ".gg.ggg.gg.",
        ".ggggggggg.",
        ".ggggggggg.",
        ".ggggggggg.",
        "...........",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "g"), GOLD, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(5, 4)]), hexc("#e8203a"))
    cv.put_flat(cv.pixels([(2, 4), (8, 4)]), hexc("#3a8ae8"))
    cv.put_flat(cv.pixels([(1, 1), (5, 1), (9, 1)]), WHITE)
    return cv, _bottom(cv, 5)


def flower_crown():
    rows = [
        ".............",
        ".............",
        ".............",
        ".............",
        ".lvvvvvvvvvl.",
        ".............",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "vl"), GREEN, shade_top=1, shade_bottom=0)
    flowers = [(2, 3, PINK, YELLOW), (6, 2, _mat("#fff4f8", hi_f=0.5, sh="#e0c8d8"), ORANGE), (10, 3, _mat("#8a7cff", hi="#c0b8ff", sh="#5a4cc8"), YELLOW)]
    for cx, cy, petal, mid in flowers:
        plus = cv.pixels([(cx, cy - 1), (cx - 1, cy), (cx, cy), (cx + 1, cy), (cx, cy + 1)])
        cv.put(plus, petal, shade_top=0, shade_bottom=0)
        cv.put_flat(cv.pixels([(cx, cy)]), mid.base)
    cv.put_flat(cv.pixels([(4, 3), (8, 3)]), GREEN.hi)
    return cv, _bottom(cv, 6)


def beanie():
    rows = [
        "...........",
        "....ppp....",
        "....ppp....",
        "...kkkkk...",
        "..kkkkkkk..",
        "..sssssss..",
        "..kkkkkkk..",
        ".ccccccccc.",
        ".ccccccccc.",
        "...........",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "ks"), TEAL, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "s"), WHITE_M.base)
    cv.put(_grid(cv, rows, "p"), WHITE_M, **FLAT)
    cv.outline_all()
    cv.put_flat(cv.pixels([(4, 1)]), WHITE)
    cv.put_flat(cv.pixels([(6, 2)]), WHITE_M.sh)
    cv.put(_grid(cv, rows, "c"), TEAL, shade_top=1, shade_bottom=1)
    rib = cv.blank()
    rib[7:9, 2:10:2] = True
    cv.put_flat(rib, TEAL.sh)
    return cv, _bottom(cv, 5)


def propeller():
    rows = [
        ".............",
        "..LLLLhRRRR..",
        "......s......",
        "....abbbc....",
        "...aabbbcc...",
        "...aabbbccvv.",
        ".............",
    ]
    cv = _canvas(rows)
    cap = _grid(cv, rows, "abc")
    cv.put(cap, RED, shade_top=1, shade_bottom=0)
    cv.put(_grid(cv, rows, "s"), STEEL, **FLAT)
    cv.put(_grid(cv, rows, "L"), RED, **FLAT)
    cv.put(_grid(cv, rows, "R"), BLUE, **FLAT)
    cv.put(_grid(cv, rows, "h"), YELLOW, **FLAT)
    cv.put(_grid(cv, rows, "v"), GREEN, **FLAT)
    cv.outline_all()
    for ch, mat in (("b", YELLOW), ("c", BLUE)):
        m = _grid(cv, rows, ch)
        cv.put_flat(m, mat.base)
        cv.put_flat(m & cv.rect(0, 3, cv.w, 3), mat.hi)
    cv.put_flat(cv.pixels([(5, 1), (7, 1)]), (255, 255, 255, 255))
    return cv, _bottom(cv, 6)


def chef():
    cv = Canvas(11, 12)
    puff = cv.circles([(3, 4, 2), (5, 3, 2), (7, 4, 2)]) | cv.rect(2, 4, 8, 8)
    cv.put(puff, WHITE_M, shade_top=1, shade_bottom=0)
    cv.put_flat(cv.pixels([(4, 7), (4, 8), (6, 7), (6, 8)]), WHITE_M.sh)
    cv.put(cv.rect(2, 9, 8, 10), WHITE_M, shade_top=1, shade_bottom=1)
    return cv, _bottom(cv, 5)


def viking():
    rows = [
        "...............",
        ".h...........h.",
        ".hh.........hh.",
        "..hh..ggg..hh..",
        "...hhggggghh...",
        "....ggggggg....",
        "....bbbbbbb....",
        "...............",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "h"), HORN, shade_top=1, shade_bottom=1)
    cv.put(_grid(cv, rows, "g"), STEEL, shade_top=1, shade_bottom=0)
    cv.put(_grid(cv, rows, "b"), _mat("#c8903a", hi="#f0c060", sh="#8a5a22"), shade_top=0, shade_bottom=0)
    cv.put_flat(cv.pixels([(5, 6), (7, 6), (9, 6)]), GOLD.hi)
    cv.put_flat(cv.rect(7, 3, 7, 5), STEEL.hi)
    return cv, _bottom(cv, 7)


def pirate():
    rows = [
        "...............",
        ".t...........t.",
        ".tt..ttttt..tt.",
        ".ttttttttttttt.",
        "..ttttttttttt..",
        "..ggggggggggg..",
        "...............",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "tg"), SILK, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "g"), GOLD.base)
    cv.put_flat(cv.pixels([(1, 1), (13, 1)]), GOLD.base)
    cv.put_flat(cv.pixels([(6, 2), (7, 2), (8, 2), (7, 3), (6, 4), (8, 4)]), WHITE)
    cv.put_flat(cv.pixels([(6, 3), (8, 3)]), INK)
    return cv, _bottom(cv, 7)


def bucket_hat():
    rows = [
        ".............",
        "....ccccc....",
        "...ccccccc...",
        "...ccccccc...",
        "...bbbbbbb...",
        "..rrrrrrrrr..",
        ".rrrrrrrrrrr.",
        ".............",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "cb"), BLUE, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "b"), BLUE.sh)
    cv.put(_grid(cv, rows, "r"), BLUE, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(3, 6), (5, 6), (7, 6), (9, 6)]), BLUE.hi)
    return cv, _bottom(cv, 6)


def bow():
    cv = Canvas(13, 8)
    loops = cv.ellipse(1, 1, 5, 6) | cv.ellipse(7, 1, 11, 6)
    cv.put(loops, RED, shade_top=1, shade_bottom=1)
    knot = cv.rect(5, 2, 7, 6)
    cv.put(knot, RED, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(2, 3), (4, 5), (9, 2), (10, 4), (3, 2)]), WHITE)
    return cv, _bottom(cv, 6)


def traffic_cone():
    rows = [
        "...........",
        ".....o.....",
        "....ooo....",
        "....www....",
        "....ooo....",
        "...ooooo...",
        "...wwwww...",
        "...ooooo...",
        "..ooooooo..",
        ".bbbbbbbbb.",
        "...........",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "ow"), ORANGE, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "w"), WHITE)
    cv.put(_grid(cv, rows, "b"), SILK, shade_top=1, shade_bottom=0)
    return cv, _bottom(cv, 5)


def halo():
    # a thin floating ring: the anchor sits 3 px below the ring
    rows = [
        "...........",
        "...bbbbb...",
        ".ss.....ss.",
        "...fffff...",
        "...........",
        "...........",
        "...........",
        "...........",
    ]
    cv = _canvas(rows)
    ring = _grid(cv, rows, "bsf")
    solid = ring | cv.rect(3, 2, 7, 2)
    # outline only the outside so the middle of the ring stays see-through
    cv.put_flat(cv.dilate(solid) & ~solid, INK)
    cv.put_flat(_grid(cv, rows, "b"), GOLD.sh)
    cv.put_flat(_grid(cv, rows, "s"), GOLD.base)
    cv.put_flat(_grid(cv, rows, "f"), GOLD.hi)
    cv.put_flat(cv.pixels([(4, 3)]), WHITE)
    ys = np.nonzero(cv.mask_opaque().any(axis=1))[0]
    return cv, (5, int(ys.max()) + 3)


def straw_hat():
    rows = [
        "...............",
        ".....sssss.....",
        ".....sssss.....",
        ".....rrrrr.....",
        ".sssssssssssss.",
        "..sssssssssss..",
        "...............",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "sr") & cv.rect(0, 0, 15, 3), STRAW, shade_top=1, shade_bottom=0)
    cv.put_flat(_grid(cv, rows, "r"), RED.base)
    brim = _grid(cv, rows, "s") & cv.rect(0, 4, 15, 6)
    cv.put(brim, STRAW, shade_top=1, shade_bottom=1)
    # woven look: a sparse diagonal of darker straw
    weave = cv.blank()
    weave[1:3, 5:10] = True
    weave[4:6, :] = True
    chk = np.indices((cv.h, cv.w)).sum(axis=0) % 3 == 0
    cv.put_flat(weave & chk & _grid(cv, rows, "s") & ~cv.rect(0, 4, 15, 4), STRAW.sh)
    return cv, _bottom(cv, 7)


def sombrero():
    rows = [
        "................",
        ".......cc.......",
        "......cccc......",
        ".....cccccc.....",
        ".....zzzzzz.....",
        ".....cccccc.....",
        ".b............b.",
        ".bbbbbbbbbbbbbb.",
        "..bbbbbbbbbbbb..",
        "................",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "cz"), STRAW, shade_top=1, shade_bottom=0)
    zig = cv.blank()
    for x in range(5, 11):
        zig[4 - (x % 2), x] = True
    cv.put_flat(_grid(cv, rows, "z"), GREEN.base)
    cv.put_flat(zig & (_grid(cv, rows, "cz")), RED.base)
    cv.put(_grid(cv, rows, "b"), STRAW, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(3, 8), (6, 8), (9, 8), (12, 8)]), RED.base)
    cv.put_flat(cv.pixels([(1, 6), (14, 6)]), GREEN.base)
    return cv, _bottom(cv, 8)


def duck_float():
    cv = Canvas(13, 11)
    outer = cv.ellipse(1, 5, 11, 9)
    hole = cv.rect(4, 6, 8, 7)
    ring = outer & ~hole
    head = cv.ellipse(7, 1, 10, 5)
    edge = cv.dilate(outer | head) & ~(outer | head)
    cv.put_flat(edge, INK)
    cv.put_flat(ring, YELLOW.base)
    cv.put_flat(ring & cv.rect(0, 5, 13, 5), YELLOW.sh)
    cv.put_flat(ring & cv.rect(0, 9, 13, 9), YELLOW.sh)
    cv.put(head, YELLOW, shade_top=1, shade_bottom=0)
    cv.put(cv.pixels([(11, 3)]), ORANGE, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.pixels([(9, 2)]), INK)
    cv.put_flat(cv.pixels([(2, 8), (3, 8)]), WHITE)
    return cv, _bottom(cv, 6)


SILVER_HAIR = _mat("#d6dae4", hi="#f4f6fb", sh="#9ea4b8")
GREEN_HAIR = _mat("#4cc86a", hi="#a6f0a8", sh="#2a8a44")


def rocker_mane():
    # big 80s glam hair: a silver dome over the head, a long fall down the
    # back of the neck, and green bangs over the forehead (stopping above the
    # eye). Ears poke out of the top on tall-eared animals, which suits it.
    rows = [
        "................",
        "....sssss.......",
        "..sssssssss.....",
        ".ssssssssssg....",
        ".ssssssssgggg...",
        ".sssssss.ggggg..",
        ".ssssss...ggg...",
        ".sssss..........",
        ".ssss...........",
        ".ssss...........",
        "..sss...........",
        "..ss............",
        "................",
    ]
    cv = _canvas(rows)
    cv.put(_grid(cv, rows, "s"), SILVER_HAIR, shade_top=1, shade_bottom=1)
    cv.put(_grid(cv, rows, "g"), GREEN_HAIR, shade_top=1, shade_bottom=0)
    # a couple of strands of shine
    cv.put_flat(cv.pixels([(4, 2), (4, 5), (3, 8)]), SILVER_HAIR.hi)
    return cv, (8, 4)


HATS = [
    ("cowboy", "COWBOY", cowboy),
    ("top_hat", "TOP HAT", top_hat),
    ("tiny_top_hat", "TINY HAT", tiny_top_hat),
    ("party_hat", "PARTY HAT", party_hat),
    ("crown", "CROWN", crown),
    ("flower_crown", "FLOWER CROWN", flower_crown),
    ("beanie", "BEANIE", beanie),
    ("propeller", "PROPELLER CAP", propeller),
    ("chef", "CHEF HAT", chef),
    ("viking", "VIKING", viking),
    ("pirate", "PIRATE", pirate),
    ("bucket_hat", "BUCKET HAT", bucket_hat),
    ("bow", "BIG BOW", bow),
    ("traffic_cone", "TRAFFIC CONE", traffic_cone),
    ("halo", "HALO", halo),
    ("straw_hat", "STRAW HAT", straw_hat),
    ("sombrero", "SOMBRERO", sombrero),
    ("duck_float", "POOL FLOAT", duck_float),
    ("rocker_mane", "ROCKER MANE", rocker_mane),
]


def wear(frame: Image.Image, hat: Image.Image, anchor, point) -> Image.Image:
    """Composite a hat onto a frame: anchor pixel on the hat point, rotated by
    the point's angle (degrees, clockwise-positive like the animal rotation)."""
    hx, hy = point[0], point[1]
    ang = point[2] if len(point) > 2 else 0.0
    out = frame.copy()
    img = hat
    ax, ay = anchor
    if ang:
        pad = max(hat.width, hat.height) * 2
        big = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
        big.paste(hat, (pad - ax, pad - ay))
        img = big.rotate(-ang, resample=Image.Resampling.NEAREST, center=(pad, pad))
        ax, ay = pad, pad
    layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
    layer.paste(img, (int(round(hx)) - ax, int(round(hy)) - ay), img)
    return Image.alpha_composite(out, layer)


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    meta = []
    made = []
    for hid, name, fn in HATS:
        cv, anchor = fn()
        assert 6 <= cv.w <= 16 and cv.h <= 14, (hid, cv.w, cv.h)
        img = cv.image()
        img.save(out / f"{hid}.png")
        meta.append({"id": hid, "name": name, "anchor": [int(anchor[0]), int(anchor[1])]})
        made.append((hid, name, img, anchor))
    (out / "hats.json").write_text(json.dumps(meta, indent=1))
    print(f"hats: {len(made)}")
    if preview:
        _preview(made, preview)


def _preview(made, preview: Path):
    root = Path(__file__).resolve().parent.parent.parent / "assets" / "art" / "animals"
    sheet_path = root / "cow.png"
    json_path = root / "cow.json"
    if not sheet_path.exists() or not json_path.exists():
        print("hats: no cow sheet, preview skipped")
        return
    data = json.loads(json_path.read_text())
    cw, ch = data["cell"]
    frame0 = Image.open(sheet_path).convert("RGBA").crop((0, 0, cw, ch))
    point = data["hat"][0]
    top = 14
    cell_w, cell_h = cw, ch + top
    scale = 4
    cols = 6
    rows = (len(made) + cols - 1) // cols
    pw, ph = cols * cell_w * scale, rows * (cell_h * scale + 14)
    sheet = Image.new("RGBA", (pw, ph), (120, 170, 210, 255))
    d = ImageDraw.Draw(sheet)
    for i, (hid, name, img, anchor) in enumerate(made):
        base = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
        base.paste(frame0, (0, top))
        worn = wear(base, img, anchor, (point[0], point[1] + top, point[2]))
        big = worn.resize((cell_w * scale, cell_h * scale), Image.Resampling.NEAREST)
        x = (i % cols) * cell_w * scale
        y = (i // cols) * (cell_h * scale + 14)
        sheet.paste(big, (x, y), big)
        sheet.paste(worn, (x + 4, y + 4), worn)
        d.text((x + 4, y + cell_h * scale), name, fill=(0, 0, 0, 255))
    preview.mkdir(parents=True, exist_ok=True)
    sheet.save(preview / "hats.png")
