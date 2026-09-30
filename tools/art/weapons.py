"""Usable farm weapons and their projectiles / effects. Same family as props.py:
1-px ink outline, top light / bottom shadow, saturated farm colours. Every held
weapon faces RIGHT (the game mirrors it when the holder faces left) and is
centred on its collision shape, like the throwable props."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .pixel import INK, Canvas, Material, hexc

WHITE = (255, 255, 255, 255)
FLAT = dict(outline=False, shade_top=0, shade_bottom=0)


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


# shared palette ---------------------------------------------------------------
WOOD = _mat("#b07a44")
RED = _mat("#e8323a", hi="#ff7a6a", sh="#a01c2c")
ORANGE = _mat("#ff8a1e", hi="#ffc04a", sh="#d0601a")
CHAR = _mat("#46404e", hi="#77707e", sh="#2c2434")
CORN = _mat("#ffd23a", hi="#fff29a", sh="#e0a324")
HUSK = _mat("#9ad04a", hi="#d4f08a", sh="#5a9a32")
CREAM = _mat("#fff8ee", hi="#ffffff", sh="#d4d8ea")
TIN = _mat("#b9c6d4", hi_f=0.4, sh_f=-0.3)
CRUST = _mat("#e0a050", hi="#f8cc78", sh="#b0702e")
STONE = _mat("#9aa0ac", hi="#cdd1d9", sh="#666a78")
YELLOW = (255, 214, 60, 255)


# ---- held weapons -------------------------------------------------------------

def slingshot() -> Canvas:
    # Y fork tilted 45 deg: handle bottom-left, arms open up-right, red band
    # strung tip to tip with a leather pouch in the middle.
    cv = Canvas(14, 12)
    rows = [
        "..............",
        ".......ww.....",
        ".......ww.....",
        "......ww..pp..",
        "......ww.rpp..",
        ".....ww.r..www",
        ".....wwwwwww..",
        "....ww........",
        "...ww.........",
        "..ww..........",
        ".ww...........",
        "..............",
    ]
    cv.put(_grid(cv, rows, "w"), WOOD, **FLAT)
    cv.put(_grid(cv, rows, "r"), RED, **FLAT)
    cv.put(_grid(cv, rows, "p"), _mat("#7a4424", hi="#a8683a"), **FLAT)
    cv.outline_all()
    return cv


def leaf_blower() -> Canvas:
    cv = Canvas(20, 12)
    # carry / pull handle on top
    handle = cv.rect(3, 1, 9, 1) | cv.rect(3, 1, 3, 3) | cv.rect(9, 1, 9, 3)
    cv.put(handle, CHAR, shade_top=1, shade_bottom=0)
    # engine housing
    body = cv.rrect(1, 3, 11, 9, 2)
    cv.put(body, ORANGE, shade_top=1, shade_bottom=1)
    engine = cv.rect(2, 7, 10, 9)
    cv.put(engine, CHAR, outline=False, shade_top=0, shade_bottom=1, clip=body)
    # long nozzle tube
    tube = cv.rect(12, 5, 17, 7)
    cv.put(tube, ORANGE, shade_top=1, shade_bottom=1)
    tip = cv.rect(17, 4, 18, 8)
    cv.put(tip, CHAR, shade_top=1, shade_bottom=1)
    # pull-start grip + fuel cap
    cv.put_flat(cv.pixels([(5, 5), (6, 5)]), INK)
    cv.put_flat(cv.pixels([(2, 4)]), ORANGE.hi)
    return cv


def corn_cannon() -> Canvas:
    cv = Canvas(20, 11)
    log = _mat("#a8623a", hi="#d08a50", sh="#6e3a22")
    body = cv.rrect(3, 2, 16, 8, 2)
    cv.put(body, log, shade_top=1, shade_bottom=1)
    # grain lines
    cv.put_flat(cv.pixels([(6, 4), (7, 4), (8, 4), (11, 6), (12, 6), (13, 6)]), log.sh)
    # husks tied on top and bottom
    husk = cv.poly([(5, 2), (9, 0), (12, 2)]) | cv.poly([(9, 8), (13, 10), (14, 8)])
    cv.put(husk, HUSK, shade_top=1, shade_bottom=0)
    twine = hexc("#e8d8a0")
    cv.put_flat(cv.rect(10, 2, 10, 8), twine)
    # yellow muzzle ring and dark bore
    ring = cv.ellipse(15, 1, 18, 9)
    cv.put(ring, CORN, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.ellipse(16, 3, 17, 7), INK)
    # fuse at the back
    cv.put_flat(cv.pixels([(2, 4), (1, 3)]), INK)
    cv.put_flat(cv.pixels([(0, 2)]), YELLOW)
    return cv


def cream_pie() -> Canvas:
    cv = Canvas(12, 8)
    tin = cv.poly([(1, 5), (10, 5), (9, 6), (2, 6)])
    cv.put(tin, TIN, shade_top=1, shade_bottom=0)
    crust = cv.rect(1, 4, 10, 4)
    cv.put(crust, CRUST, **FLAT)
    cream = cv.ellipse(2, 2, 9, 5) | cv.rect(4, 1, 7, 3)
    cv.put(cream, CREAM, shade_top=1, shade_bottom=0)
    cv.outline_all()
    cv.put_flat(cv.pixels([(6, 0), (7, 0)]), RED.base)
    return cv


# ---- projectiles / fx ---------------------------------------------------------

def pebble() -> Canvas:
    cv = Canvas(4, 4)
    cv.put(cv.rect(1, 1, 2, 2), STONE, shade_top=1, shade_bottom=1)
    return cv


def corn_shot() -> Canvas:
    cv = Canvas(9, 5)
    rows = [
        ".........",
        ".h..ccc..",
        ".hhccccc.",
        ".h..ccc..",
        ".........",
    ]
    cv.put(_grid(cv, rows, "c"), CORN, shade_top=1, shade_bottom=1)
    cv.put(_grid(cv, rows, "h"), HUSK, **FLAT)
    cv.outline_all()
    return cv


def pie_splat() -> Canvas:
    cv = Canvas(16, 10)
    blob = cv.ellipse(2, 1, 13, 6) | cv.rect(3, 6, 4, 8) | cv.rect(8, 6, 9, 7) | cv.rect(12, 5, 12, 8)
    cv.put(blob, CREAM, shade_top=1, shade_bottom=1)
    cv.put(cv.rect(9, 0, 10, 1), RED, shade_top=1, shade_bottom=0)
    return cv


def popcorn() -> Canvas:
    cv = Canvas(12, 4)
    for i in range(3):
        cv.put(cv.rect(4 * i + 1, 1, 4 * i + 2, 2), CREAM, shade_top=1, shade_bottom=1)
    return cv


SPRITES = (
    ("slingshot", slingshot),
    ("leaf_blower", leaf_blower),
    ("corn_cannon", corn_cannon),
    ("cream_pie", cream_pie),
    ("pebble", pebble),
    ("corn_shot", corn_shot),
    ("pie_splat", pie_splat),
    ("popcorn", popcorn),
)

SIZES = {
    "slingshot": (14, 12), "leaf_blower": (20, 12), "corn_cannon": (20, 11),
    "cream_pie": (12, 8), "pebble": (4, 4), "corn_shot": (9, 5),
    "pie_splat": (16, 10), "popcorn": (12, 4),
}


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    made: list = []
    for name, fn in SPRITES:
        cv = fn()
        assert (cv.w, cv.h) == SIZES[name], (name, cv.w, cv.h)
        img = cv.image()
        img.save(out / f"{name}.png")
        made.append((name, img))
    print(f"weapons: {len(made)}")
    if preview:
        _preview(made, out, preview)


# ---- preview ------------------------------------------------------------------

# where a held weapon's grip sits relative to its centre, and the cow's front
# hoof height, only used to lay out the preview sheet
HELD = ("slingshot", "leaf_blower", "corn_cannon", "cream_pie")


def _preview(made, out: Path, preview: Path):
    root = Path(__file__).resolve().parent.parent.parent / "assets" / "art"
    bg = (120, 170, 210, 255)
    scale = 4
    ref_names = ("air_horn", "firework", "egg")
    refs = [(n, Image.open(out / f"{n}.png").convert("RGBA")) for n in ref_names if (out / f"{n}.png").exists()]
    cow = None
    cj = root / "animals" / "cow.png"
    if cj.exists():
        cow = Image.open(cj).convert("RGBA").crop((0, 0, 48, 40))

    row_items = list(made) + refs
    pw = 1400
    ph = 1100
    sheet = Image.new("RGBA", (pw, ph), bg)
    d = ImageDraw.Draw(sheet)
    # row 1: every sprite at 4x with name, refs at the end
    x, y = 8, 8
    for name, img in row_items:
        big = img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)
        if x + big.width > pw - 8:
            x, y = 8, y + 100
        sheet.paste(big, (x, y + 14), big)
        d.text((x, y), name, fill=(0, 0, 0, 255))
        x += big.width + 24
    # row 2: 1x strip
    y += 110
    x = 8
    for name, img in row_items:
        sheet.paste(img, (x, y), img)
        x += img.width + 6
    # row 3: cow holding each held weapon, 1x and 4x
    y += 30
    if cow is not None:
        hand = (40, 27)  # cow frame: just in front of the chest at hoof-ish height
        x = 8
        for name, img in made:
            if name not in HELD:
                continue
            cell = Image.new("RGBA", (72, 44), (0, 0, 0, 0))
            cell.paste(cow, (0, 2), cow)
            cx = hand[0] + img.width // 2 - 4
            cy = hand[1] + 2
            cell.paste(img, (cx - img.width // 2, cy - img.height // 2), img)
            sheet.paste(cell, (x, y), cell)
            big = cell.resize((cell.width * scale, cell.height * scale), Image.Resampling.NEAREST)
            sheet.paste(big, (x, y + 50), big)
            x += big.width + 16
    # row 4: 1x on a real stage background
    bgp = root / "stages" / "barnyard_bg.png"
    if bgp.exists():
        stage = Image.open(bgp).convert("RGBA").crop((0, 150, 480, 270))
        y2 = y + 50 + 44 * scale + 16
        tile = stage.copy()
        x = 10
        for name, img in row_items:
            tile.paste(img, (x, 60), img)
            x += img.width + 8
        if cow is not None:
            tile.paste(cow, (x + 4, 40), cow)
        big = tile.resize((tile.width * 2, tile.height * 2), Image.Resampling.NEAREST)
        sheet.paste(big, (8, y2), big)
        sheet.paste(tile, (8 + big.width + 8, y2), tile)
    preview.mkdir(parents=True, exist_ok=True)
    sheet.save(preview / "weapons.png")
