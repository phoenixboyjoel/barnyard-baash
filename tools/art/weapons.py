"""Usable farm weapons and their projectiles / effects. Same family as props.py:
1-px ink outline, top light / bottom shadow, saturated farm colours. Held
weapons face RIGHT (the game mirrors them when the holder faces left) and every
sprite is centred on its collision shape, like the throwable props."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from .pixel import INK, Canvas, Material, hexc

WHITE = (255, 255, 255, 255)


def _mat(base: str, hi: str | None = None, sh: str | None = None, hi_f: float = 0.3, sh_f: float = -0.25) -> Material:
    """Material with optional hand-picked highlight / shadow colours."""
    m = Material(base, hi=hi_f, sh=sh_f)
    if hi:
        m.hi = hexc(hi)
    if sh:
        m.sh = hexc(sh)
    return m


def _grid(cv: Canvas, rows: list[str], chars: str):
    """Mask of every cell in a little ASCII map whose character is in chars."""
    m = cv.blank()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in chars:
                m[y, x] = True
    return m


def _paint(cv: Canvas, rows: list[str], legend: dict):
    """Fill an ASCII map. legend: char -> (Material, shade_top, shade_bottom),
    or a flat RGBA tuple. Parts go down in legend order with no outline of
    their own; the caller rings the whole silhouette with outline_all()."""
    for ch, spec in legend.items():
        m = _grid(cv, rows, ch)
        if isinstance(spec[0], Material):
            mat, st, sb = spec
            cv.put(m, mat, outline=False, shade_top=st, shade_bottom=sb)
        else:
            cv.put_flat(m, spec)


# shared palette ---------------------------------------------------------------
WOOD = _mat("#b07a44")
LEATHER = _mat("#7a3a24", hi="#a04e30", sh="#56261a")
RED = _mat("#e8323a", hi="#ff7a6a", sh="#a01c2c")
ORANGE = _mat("#ff8a1e", hi="#ffc04a", sh="#d0601a")
CHAR = _mat("#46404e", hi="#77707e", sh="#2c2434")
LOG = _mat("#a8623a", hi="#d08a50", sh="#6e3a22")
CORN = _mat("#ffd23a", hi="#fff29a", sh="#e0a324")
HUSK = _mat("#9ad04a", hi="#d4f08a", sh="#5a9a32")
CREAM = _mat("#fff8ee", hi="#ffffff", sh="#d4d8ea")
TIN = _mat("#b9c6d4", hi_f=0.4, sh_f=-0.3)
CRUST = _mat("#e0a050", hi="#f8cc78", sh="#b0702e")
STONE = _mat("#9aa0ac", hi="#cdd1d9", sh="#666a78")
TWINE = hexc("#f0e2a8")
SPARK = (255, 190, 40, 255)


# ---- held weapons -------------------------------------------------------------

def slingshot() -> Canvas:
    # upright Y fork with the handle raked back to the bottom-left, red band
    # strung across the prongs, leather pouch sagging in the middle
    cv = Canvas(14, 12)
    rows = [
        "..............",
        "....ww.....ww.",
        "....wwrrprrww.",
        "....ww.ppp.ww.",
        ".....ww...ww..",
        "......ww.ww...",
        ".......www....",
        "......ww......",
        ".....ww.......",
        "....ww........",
        "...ww.........",
        "..............",
    ]
    _paint(cv, rows, {"w": (WOOD, 1, 1), "r": RED.base, "p": (LEATHER, 1, 0)})
    cv.outline_all()
    return cv


def leaf_blower() -> Canvas:
    cv = Canvas(20, 12)
    rows = [
        "....................",
        "..hhhhhhh...........",
        "..h.....h...........",
        "..ooooooo...........",
        ".ooooooooo..........",
        ".oooooooooojttttttnn",
        ".oooooooooojttttttnn",
        ".oooooooooojttttttnn",
        ".eeeeeeeee..........",
        ".eeeeeeeee..........",
        "..eeeeeee...........",
        "....................",
    ]
    rows = [r[:19] + "." for r in rows]
    _paint(cv, rows, {
        "h": (CHAR, 1, 0),
        "o": (ORANGE, 1, 0),
        "e": (CHAR, 0, 1),
        "j": (CHAR, 1, 1),
        "t": (ORANGE, 1, 1),
        "n": (CHAR, 1, 1),
    })
    cv.outline_all()
    # cooling fins on the engine, a glint on the housing
    cv.put_flat(cv.pixels([(3, 9), (5, 9), (7, 9)]), INK)
    cv.put_flat(cv.pixels([(3, 4), (4, 4)]), WHITE)
    return cv


def corn_cannon() -> Canvas:
    # log barrel wrapped in a corn-husk sleeve (pointy leaf tips at the breech,
    # tied with twine), flared yellow muzzle with the dark bore, fuse on top
    cv = Canvas(20, 11)
    rows = [
        "....................",
        ".G.............YYY..",
        "..GGG.G,,,,,,.yyyyy.",
        "..gggggt,,,,,yykkky.",
        ".ggggggt,,,,,ykkkkk.",
        "..vvvvvt,,,,,ykkkkk.",
        ".ggggggt,,,,,ykkkkk.",
        "..gggggt,,,,,yykkky.",
        "..SSS.S,,,,,,.yyyyy.",
        ".S.............sss..",
        "....................",
    ]
    _paint(cv, rows, {
        ",": (LOG, 1, 1),
        "g": (HUSK, 1, 1),
        "G": HUSK.hi,
        "S": HUSK.sh,
        "v": HUSK.sh,
        "t": TWINE,
        "y": (CORN, 1, 1),
        "Y": CORN.hi,
        "s": CORN.sh,
        "k": INK,
    })
    cv.outline_all()
    cv.put_flat(cv.pixels([(9, 5), (10, 5)]), LOG.sh)
    cv.put_flat(cv.pixels([(8, 1)]), INK)
    cv.put_flat(cv.pixels([(7, 0)]), SPARK)
    return cv


def cream_pie() -> Canvas:
    cv = Canvas(12, 8)
    rows = [
        "............",
        ".....Rr.....",
        "....Wrdc....",
        "...Wcsccs...",
        "..csscccss..",
        ".KkkkkkkkkJ.",
        "..TttttttU..",
        "............",
    ]
    _paint(cv, rows, {
        "W": CREAM.hi, "c": CREAM.base, "s": CREAM.sh,
        "R": RED.hi, "r": RED.base, "d": RED.sh,
        "K": CRUST.hi, "k": CRUST.base, "J": CRUST.sh,
        "T": TIN.hi, "t": TIN.base, "U": TIN.sh,
    })
    cv.outline_all()
    return cv


# ---- projectiles / fx ---------------------------------------------------------

def pebble() -> Canvas:
    cv = Canvas(4, 4)
    cv.put(cv.rect(1, 1, 2, 2), STONE, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(1, 1)]), STONE.hi)
    cv.put_flat(cv.pixels([(2, 1)]), STONE.base)
    return cv


def corn_shot() -> Canvas:
    cv = Canvas(9, 5)
    rows = [
        ".........",
        ".GG.YYY..",
        "..gYyYyy.",
        ".SS.sys..",
        ".........",
    ]
    _paint(cv, rows, {
        "Y": CORN.hi, "y": CORN.base, "s": CORN.sh,
        "G": HUSK.hi, "g": HUSK.base, "S": HUSK.sh,
    })
    cv.outline_all()
    return cv


def pie_splat() -> Canvas:
    # drawn over a pied animal's face: lumpy splash with flying flecks on
    # top, drips running off the bottom, crust crumbs, the cherry riding on top
    cv = Canvas(16, 10)
    rows = [
        "................",
        "..c....cc...c...",
        ".....cccc..cc.c.",
        "..ccccccccccc...",
        ".cccccccccccccc.",
        ".ccccccccccccc..",
        "..ccccccccccccc.",
        "...cc.ccc..cc...",
        "...c...c....c...",
        "................",
    ]
    _paint(cv, rows, {"c": (CREAM, 1, 1)})
    cv.outline_all()
    cv.put_flat(cv.pixels([(4, 4), (10, 6)]), CRUST.base)
    cv.put_flat(cv.pixels([(5, 4), (11, 6)]), CRUST.sh)
    cv.put_flat(cv.pixels([(7, 1)]), RED.hi)
    cv.put_flat(cv.pixels([(8, 1), (7, 2)]), RED.base)
    cv.put_flat(cv.pixels([(8, 2)]), RED.sh)
    return cv


def popcorn() -> Canvas:
    # three 4x4 frames: buttery popped kernels with a bit of golden hull
    cv = Canvas(12, 4)
    pop = _mat("#fff2b0", hi="#ffffff", sh="#ecd07c")
    kern = [
        [(1, 1, "W"), (2, 1, "c"), (1, 2, "c"), (2, 2, "h")],
        [(1, 1, "c"), (2, 1, "W"), (1, 2, "h"), (2, 2, "s")],
        [(1, 1, "h"), (2, 1, "c"), (1, 2, "W"), (2, 2, "c")],
    ]
    cols = {"W": pop.hi, "c": pop.base, "s": pop.sh, "h": CORN.sh}
    for i, cells in enumerate(kern):
        for (x, y, ch) in cells:
            cv.put_flat(cv.pixels([(4 * i + x, y)]), cols[ch])
    cv.outline_all()
    return cv


# ---- v0.13: lasso and rake ------------------------------------------------------

ROPE = _mat("#d9b36a", hi="#f4dc9a", sh="#a07a3a")
TINE = _mat("#9aa3ad", hi="#d0d6de", sh="#626a76")


def lasso() -> Canvas:
    # a coiled rope loop with the honda knot top-right and the tail hanging
    # out of the bottom-right, where the hand holds it
    cv = Canvas(14, 12)
    rows = [
        "..............",
        "....rrrrr.....",
        "...rr...rrk...",
        "..rr.....kk...",
        "..r.......r...",
        "..r.......r...",
        "..rr.....rr...",
        "...rr...rr.t..",
        "....rrrrr..t..",
        "...........t..",
        "..........tt..",
        "..............",
    ]
    _paint(cv, rows, {"r": (ROPE, 1, 1), "k": (LEATHER, 0, 0), "t": (ROPE, 0, 1)})
    cv.outline_all()
    return cv


def rake() -> Canvas:
    # lying on the ground, tines UP: step on them and the handle swings up
    # into your face. Handle runs left, iron head on the right end.
    cv = Canvas(22, 7)
    rows = [
        "......................",
        "...............t.t.t..",
        "...............t.t.t..",
        "..............mmmmmmm.",
        ".wwwwwwwwwwwwwwmmmmm..",
        ".wwwwwwwwwwwwww.......",
        "......................",
    ]
    _paint(cv, rows, {"w": (WOOD, 1, 1), "m": (TINE, 1, 0), "t": (TINE, 0, 0)})
    cv.outline_all()
    return cv


SPRITES = (
    ("slingshot", slingshot, (14, 12)),
    ("leaf_blower", leaf_blower, (20, 12)),
    ("corn_cannon", corn_cannon, (20, 11)),
    ("cream_pie", cream_pie, (12, 8)),
    ("pebble", pebble, (4, 4)),
    ("corn_shot", corn_shot, (9, 5)),
    ("pie_splat", pie_splat, (16, 10)),
    ("popcorn", popcorn, (12, 4)),
    ("lasso", lasso, (14, 12)),
    ("rake", rake, (22, 7)),
)

HELD = ("slingshot", "leaf_blower", "corn_cannon", "cream_pie", "lasso")


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    made: list = []
    for name, fn, size in SPRITES:
        cv = fn()
        assert (cv.w, cv.h) == size, (name, cv.w, cv.h)
        img = cv.image()
        img.save(out / f"{name}.png")
        made.append((name, img))
    print(f"weapons: {len(made)}")
    if preview:
        _preview(made, out, preview)


# ---- preview ------------------------------------------------------------------

def _preview(made, out: Path, preview: Path):
    """4x + 1x of every sprite beside a few existing props, a cow holding each
    weapon where prop.gd puts it (origin + (11, -0.55 * body_h)), the pie splat
    where fighter_visual.gd draws it, and everything at 1x on a stage."""
    art = Path(__file__).resolve().parent.parent.parent / "assets" / "art"
    bg = (120, 170, 210, 255)
    black = (0, 0, 0, 255)
    scale = 4
    refs = [(n, Image.open(out / f"{n}.png").convert("RGBA"))
            for n in ("air_horn", "firework", "egg") if (out / f"{n}.png").exists()]
    items = list(made) + refs
    cow = None
    cow_png, cow_json = art / "animals" / "cow.png", art / "animals" / "cow.json"
    if cow_png.exists() and cow_json.exists():
        cell = json.loads(cow_json.read_text())["cell"]
        cow = Image.open(cow_png).convert("RGBA").crop((0, 0, cell[0], cell[1]))
    origin = (24, 36)      # cow.json origin
    body_h = 17            # cow body_size.y in animals.gd
    mouth = (14, -10)      # AnimalDef default mouth (cow does not override)

    pw, ph = 1360, 700
    sheet = Image.new("RGBA", (pw, ph), bg)
    d = ImageDraw.Draw(sheet)

    # band 1: 4x with labels, 1x underneath
    x, y = 8, 8
    for name, img in items:
        big = img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)
        d.text((x, y), name, fill=black)
        sheet.paste(big, (x, y + 14), big)
        sheet.paste(img, (x, y + 14 + 12 * scale + 8), img)
        x += max(big.width, 60) + 16

    # band 2: cow holding each weapon (1x and 4x), plus the pie splat on its face
    y = 8 + 14 + 12 * scale + 8 + 24
    if cow is not None:
        x = 8
        shows = [(n, im, "held") for n, im in made if n in HELD] + [(n, im, "face") for n, im in made if n == "pie_splat"]
        for name, img, how in shows:
            cellimg = Image.new("RGBA", (64, 44), (0, 0, 0, 0))
            cellimg.paste(cow, (0, 2), cow)
            if how == "held":
                cx, cy = origin[0] + 11, origin[1] + 2 - round(body_h * 0.55)
            else:
                cx, cy = origin[0] + mouth[0] - 4, origin[1] + 2 + mouth[1] - 6
            cellimg.paste(img, (cx - img.width // 2, cy - img.height // 2), img)
            sheet.paste(cellimg, (x, y), cellimg)
            big = cellimg.resize((cellimg.width * scale, cellimg.height * scale), Image.Resampling.NEAREST)
            sheet.paste(big, (x, y + 50), big)
            x += big.width + 12

    # band 3: 1x on a real stage background, and that strip at 2x
    stage_png = art / "stages" / "barnyard_bg.png"
    if stage_png.exists():
        y3 = y + 50 + 44 * scale + 16
        tile = Image.open(stage_png).convert("RGBA").crop((0, 140, 480, 250))
        x = 8
        for name, img in items:
            tile.paste(img, (x, 50 - img.height // 2), img)
            x += img.width + 8
        if cow is not None:
            for k, (name, img) in enumerate([m for m in made if m[0] in HELD]):
                cx0 = x + k * 44
                tile.paste(cow, (cx0, 40), cow)
                cx, cy = cx0 + origin[0] + 11, 40 + origin[1] - round(body_h * 0.55)
                tile.paste(img, (cx - img.width // 2, cy - img.height // 2), img)
        sheet.paste(tile, (8, y3), tile)
        big = tile.resize((tile.width * 2, tile.height * 2), Image.Resampling.NEAREST)
        sheet.paste(big, (8, y3 + tile.height + 8), big)
    preview.mkdir(parents=True, exist_ok=True)
    sheet.save(preview / "weapons.png")
