"""Throwable props. Each sprite is centred on its collision shape."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from .pixel import INK, Canvas, Material, hexc


def _save(cv: Canvas, out: Path, name: str, preview_list: list):
    img = cv.image()
    img.save(out / f"{name}.png")
    preview_list.append((name, img))


def haybale(out, pv):
    cv = Canvas(16, 13)
    hay = Material("#e8c04e", hi=0.35, sh=-0.25)
    cv.put(cv.rrect(1, 1, 14, 11, 2), hay, shade_top=1, shade_bottom=2)
    straw = Material("#c99a32").base
    for (x, y) in [(3, 3), (5, 5), (9, 4), (11, 7), (4, 8), (8, 9), (12, 3), (7, 6), (2, 6), (10, 9)]:
        cv.put_flat(cv.pixels([(x, y), (x + 1, y)]), straw)
    twine = Material("#8a4a2a").base
    cv.put_flat(cv.rect(4, 1, 4, 11), twine)
    cv.put_flat(cv.rect(11, 1, 11, 11), twine)
    cv.put_flat(cv.pixels([(0, 4), (15, 7), (6, 0), (13, 12)]), Material("#e8c04e").hi)
    _save(cv, out, "haybale", pv)


def pitchfork(out, pv):
    cv = Canvas(22, 7)
    wood = Material("#b07a44")
    metal = Material("#b8c0cc", hi=0.4, sh=-0.3)
    cv.put(cv.rect(1, 3, 13, 4), wood, shade_top=1, shade_bottom=0)
    head = cv.rect(14, 1, 15, 5) | cv.rect(16, 1, 20, 1) | cv.rect(16, 3, 20, 3) | cv.rect(16, 5, 20, 5)
    cv.put(head, metal, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.pixels([(20, 1), (20, 3), (20, 5)]), metal.hi)
    _save(cv, out, "pitchfork", pv)


def milk_pail(out, pv):
    cv = Canvas(13, 14)
    tin = Material("#b9c6d4", hi=0.4, sh=-0.3)
    handle = cv.pixels([(2, 3), (2, 2), (3, 1), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0), (9, 1), (10, 2), (10, 3)])
    cv.put_flat(handle, INK)
    body = cv.poly([(1, 4), (11, 4), (10, 12), (2, 12)])
    cv.put(body, tin, shade_top=0, shade_bottom=1)
    cv.put_flat(cv.rect(2, 4, 10, 5), (250, 250, 255, 255))
    cv.put_flat(cv.rect(2, 8, 10, 8), tin.sh)
    cv.put_flat(cv.pixels([(3, 7), (3, 9), (3, 10)]), tin.hi)
    _save(cv, out, "milk_pail", pv)


def egg(out, pv):
    cv = Canvas(8, 9)
    shell = Material("#fff4dc", hi=0.5, sh=-0.12)
    cv.put(cv.ellipse(1, 1, 6, 7), shell, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(2, 2), (2, 3)]), (255, 255, 255, 255))
    _save(cv, out, "egg", pv)


def pumpkin(out, pv):
    cv = Canvas(15, 14)
    pk = Material("#f08a24", hi=0.3, sh=-0.25)
    body = cv.ellipse(1, 3, 13, 12)
    cv.put(body, pk, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.rect(4, 4, 4, 11) | cv.rect(10, 4, 10, 11), pk.sh, clip=body)
    cv.put_flat(cv.rect(7, 3, 7, 12), pk.sh, clip=body)
    stem = Material("#5a8a32")
    cv.put(cv.rect(6, 0, 8, 3), stem, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.pixels([(9, 1), (10, 1), (11, 2)]), Material("#6ab040").base)
    cv.put_flat(cv.pixels([(3, 5), (3, 6)]), pk.hi)
    _save(cv, out, "pumpkin", pv)


def beehive(out, pv):
    cv = Canvas(13, 15)
    straw = Material("#d9a238", hi=0.3, sh=-0.3)
    rings = [(4, 1, 8, 3), (2, 3, 10, 6), (1, 6, 11, 9), (1, 9, 11, 13)]
    m = cv.blank()
    for r in rings:
        m |= cv.rrect(*r, 1)
    cv.put(m, straw, shade_top=1, shade_bottom=1)
    for y in (3, 6, 9):
        cv.put_flat(cv.rect(1, y, 11, y), straw.sh, clip=m)
    cv.put_flat(cv.ellipse(5, 9, 7, 11), INK)
    cv.put_flat(cv.pixels([(10, 2), (11, 2)]), (255, 214, 40, 255))
    cv.put_flat(cv.pixels([(11, 2)]), INK)
    _save(cv, out, "beehive", pv)


def horseshoe(out, pv):
    cv = Canvas(12, 11)
    iron = Material("#aab2bd", hi=0.45, sh=-0.3)
    outer = cv.ellipse(1, 1, 10, 10)
    inner = cv.ellipse(4, 4, 7, 7)
    gap = cv.rect(4, 7, 7, 10)
    shoe = outer & ~inner & ~gap
    cv.put(shoe, iron, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(2, 5), (9, 5), (3, 3), (8, 3)]), INK)
    cv.put_flat(cv.pixels([(5, 1), (6, 1)]), (255, 230, 120, 255))
    _save(cv, out, "horseshoe", pv)


# ---- second wave: party junk ------------------------------------------------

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


FLAT = dict(outline=False, shade_top=0, shade_bottom=0)


def rubber_chicken(out, pv):
    # flat on its back, feet in the air, beak open mid-squawk
    cv = Canvas(18, 10)
    rows = [
        "..................",
        "..f.f..f.f..r.r...",
        "...l....l...rrr...",
        "...l....l...hh....",
        "..yyyyyyy..hhhhb..",
        ".yyyyyyyyynhhhhbb.",
        ".yyyyyyyyynhhhh...",
        ".yyyyyyyyy.hhhhbb.",
        "..yyyyyyy...hhw...",
        "..................",
    ]
    rub = _mat("#ffd23a", hi_f=0.45, sh="#e0962a")
    orange = _mat("#ff8a1e", hi="#ffc04a", sh="#d0601a")
    red = _mat("#ee3b3b")
    cv.put(_grid(cv, rows, "y"), rub, shade_top=1, shade_bottom=1)
    cv.put(_grid(cv, rows, "hn"), rub, shade_top=1, shade_bottom=1)
    cv.put(_grid(cv, rows, "l"), rub, **FLAT)
    cv.put(_grid(cv, rows, "f"), orange, **FLAT)
    cv.put(_grid(cv, rows, "b"), orange, **FLAT)
    cv.put(_grid(cv, rows, "rw"), red, **FLAT)
    cv.outline_all()
    cv.put_flat(cv.pixels([(9, 5), (9, 6)]), rub.base)
    cv.put_flat(cv.pixels([(13, 5)]), INK)
    cv.put_flat(cv.pixels([(4, 6), (5, 7), (6, 7)]), rub.sh)
    _save(cv, out, "rubber_chicken", pv)


def banana_peel(out, pv):
    # stem nub on top, three floppy flaps draped over the floor
    cv = Canvas(14, 8)
    peel = _mat("#ffd93a", hi="#fff29a", sh="#e0a324")
    inner = _mat("#fff6cc", hi_f=0.5, sh="#f0d888")
    brown = hexc("#7a4a24")
    rows = [
        "..............",
        "......ss......",
        ".....tttt.....",
        "..LLLttttRRR..",
        ".LL..tttt..RR.",
        ".L....cc....R.",
        ".L....cc....R.",
        "..............",
    ]
    cv.put(_grid(cv, rows, "L") | _grid(cv, rows, "R"), peel, shade_top=1, shade_bottom=0)
    cv.put(_grid(cv, rows, "ts"), peel, shade_top=1, shade_bottom=1)
    cv.put(_grid(cv, rows, "c"), inner, shade_top=0, shade_bottom=1)
    cv.put_flat(_grid(cv, rows, "s"), brown)
    cv.put_flat(cv.pixels([(1, 6), (12, 6)]), brown)
    _save(cv, out, "banana_peel", pv)


def watermelon(out, pv):
    cv = Canvas(16, 12)
    rind = _mat("#56c23e", hi="#a6ec6a", sh="#2f8a36")
    dark = hexc("#1f6a2c")
    body = cv.ellipse(1, 1, 14, 10)
    cv.put(body, rind, shade_top=1, shade_bottom=1)
    for x0 in (3, 6):
        ring = cv.ellipse(x0, 1, 15 - x0, 10) & ~cv.ellipse(x0 + 1, 1, 14 - x0, 10)
        cv.put_flat(ring, dark, clip=body & ~cv.rect(0, 1, 15, 1) & ~cv.rect(0, 10, 15, 10))
    cv.put_flat(cv.pixels([(3, 3), (4, 2), (5, 2)]), rind.hi)
    _save(cv, out, "watermelon", pv)


def bowling_ball(out, pv):
    cv = Canvas(13, 13)
    ball = _mat("#2e45b8", hi="#5c7ae6", sh="#1a2470")
    body = cv.ellipse(1, 1, 11, 11)
    cv.put(body, ball, shade_top=1, shade_bottom=2)
    cv.put_flat(cv.pixels([(7, 3), (9, 4), (8, 6)]), INK)
    cv.put_flat(cv.pixels([(3, 3), (4, 3), (3, 4)]), (220, 232, 255, 255))
    cv.put_flat(cv.pixels([(2, 6)]), ball.hi)
    _save(cv, out, "bowling_ball", pv)


def balloon(out, pv):
    cv = Canvas(11, 16)
    rubber = _mat("#f0303a", hi="#ff7a6a", sh="#a8182e")
    body = cv.ellipse(1, 1, 9, 10) | cv.pixels([(5, 11)])
    cv.put(body, rubber, shade_top=1, shade_bottom=1)
    cv.put(cv.rect(4, 12, 6, 12), rubber, **FLAT)
    cv.outline_all()
    cv.put_flat(cv.pixels([(5, 13), (4, 14)]), INK)
    cv.put_flat(cv.pixels([(3, 3), (3, 4), (4, 2)]), WHITE)
    _save(cv, out, "balloon", pv)


def air_horn(out, pv):
    cv = Canvas(13, 12)
    can = _mat("#e8323a", hi="#ff7a6a", sh="#a01c2c")
    horn = _mat("#f8f6f2", hi_f=0.5, sh="#c4c8d4")
    metal = _mat("#8a92a0", hi_f=0.45, sh_f=-0.3)
    cv.put(cv.rrect(1, 5, 5, 10, 1), can, shade_top=0, shade_bottom=1)
    cv.put_flat(cv.rect(1, 8, 5, 8), (255, 214, 60, 255))
    rows = [
        ".............",
        ".........hhh.",
        "........hhhh.",
        "..hhhhhhhhhh.",
        "..hhhhhhhhhh.",
        "........hhhh.",
        ".........hhh.",
    ]
    cv.put(cv.rect(3, 1, 4, 2), metal, shade_top=1, shade_bottom=0)
    cv.put(_grid(cv, rows, "h"), horn, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.rect(11, 2, 11, 5), horn.sh)
    _save(cv, out, "air_horn", pv)


def firework(out, pv):
    cv = Canvas(16, 7)
    wood = _mat("#b07a44")
    red = _mat("#ea3434", hi="#ff8272", sh="#a01c2c")
    cv.put(cv.rect(1, 5, 8, 5), wood, shade_top=0, shade_bottom=0)
    rocket = cv.rect(5, 1, 11, 3) | cv.poly([(12, 1), (14, 2), (12, 3)])
    cv.put(rocket, red, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.rect(7, 1, 7, 3) | cv.rect(10, 1, 10, 3), WHITE)
    cv.put_flat(cv.pixels([(13, 2), (14, 2)]), (255, 214, 60, 255))
    cv.put_flat(cv.pixels([(3, 2), (2, 1)]), INK)
    cv.put_flat(cv.pixels([(1, 1)]), (255, 190, 40, 255))
    _save(cv, out, "firework", pv)


def _egg_shape(cv: Canvas, top: int, tall: bool):
    """Row spans for an egg 7 px wide: fuller below the middle than above."""
    spans = [(3, 5), (2, 6), (2, 6), (1, 7), (1, 7), (1, 7), (2, 6), (3, 5)] if tall else             [(3, 5), (2, 6), (2, 6), (1, 7), (1, 7), (2, 6), (3, 5)]
    m = cv.blank()
    for k, (a, b) in enumerate(spans):
        m[top + k, a:b + 1] = True
    return m


def hot_egg(out, pv):
    # hot-potato bomb: glowing, cracking, fuse fizzing on top
    cv = Canvas(9, 11)
    hot = _mat("#ff5a26", hi="#ffd23a", sh="#c01e2a")
    body = _egg_shape(cv, 3, tall=False)
    cv.put(body, hot, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(3, 5), (3, 6), (4, 5), (2, 7)]), (255, 214, 60, 255))
    cv.put_flat(cv.pixels([(3, 5)]), (255, 246, 190, 255))
    crack = hexc("#7a1020")
    cv.put_flat(cv.pixels([(5, 4), (5, 5), (6, 6), (5, 7), (4, 8)]), crack, clip=body)
    cv.put_flat(cv.pixels([(4, 2), (5, 1)]), INK)
    cv.put_flat(cv.pixels([(6, 0)]), (255, 240, 120, 255))
    cv.put_flat(cv.pixels([(5, 0), (6, 1)]), (255, 140, 30, 255))
    _save(cv, out, "hot_egg", pv)


def golden_egg(out, pv):
    cv = Canvas(9, 11)
    gold = _mat("#f5c21e", hi="#fff29a", sh="#c47a12")
    body = _egg_shape(cv, 2, tall=True)
    cv.put(body, gold, shade_top=1, shade_bottom=1)
    cv.put_flat(cv.pixels([(2, 5), (2, 6), (3, 4)]), WHITE)
    cv.put_flat(cv.pixels([(2, 7), (4, 3)]), gold.hi)
    cv.put_flat(cv.pixels([(6, 6), (6, 7), (5, 8)]), gold.sh)
    cv.put_flat(cv.pixels([(7, 0), (7, 1), (6, 1), (8, 1), (7, 2)]), WHITE)
    _save(cv, out, "golden_egg", pv)


def barn_ball(out, pv):
    import math
    cv = Canvas(19, 19)
    red = _mat("#e23c32", hi="#ff7e62", sh="#a01c2c")
    cream = _mat("#fff0cc", hi_f=0.5, sh="#e0c48a")
    seam = hexc("#6a2a1c")
    body = cv.ellipse(1, 1, 17, 17)
    cv.put(body, red, shade_top=0, shade_bottom=0)
    # leather panels: tilted lens-shaped strips, like a stitched ball
    idx = cv.blank().astype(int)
    a = math.radians(-28)
    for yy in range(19):
        for xx in range(19):
            dx, dy = xx - 9, yy - 9
            u = dx * math.cos(a) - dy * math.sin(a)
            v = dx * math.sin(a) + dy * math.cos(a)
            k = 0
            for half in (6.2, 2.4):
                if (u / half) ** 2 + (v / 9.2) ** 2 <= 1:
                    k += 1
            idx[yy, xx] = k
    creamm = body & (idx % 2 == 1)
    cv.put_flat(creamm, cream.base)
    up = cv.blank()
    up[1:, :] = body[:-1, :]
    top = body & ~up
    dn = cv.blank()
    dn[:-1, :] = body[1:, :]
    bot = body & ~dn
    dn2 = cv.blank()
    dn2[:-1, :] = bot[1:, :]
    bot |= dn2 & body
    for m, mat in ((body & ~creamm, red), (creamm, cream)):
        cv.put_flat(top & m, mat.hi)
        cv.put_flat(bot & m, mat.sh)
    edge = cv.blank()
    edge[:, :-1] |= idx[:, :-1] != idx[:, 1:]
    edge[:-1, :] |= idx[:-1, :] != idx[1:, :]
    cv.put_flat(edge & body, seam)
    cv.put_flat(cv.pixels([(5, 4), (6, 4), (4, 5), (4, 6)]), WHITE)
    _save(cv, out, "barn_ball", pv)


PROPS = (haybale, pitchfork, milk_pail, egg, pumpkin, beehive, horseshoe,
         rubber_chicken, banana_peel, watermelon, bowling_ball, balloon,
         air_horn, firework, hot_egg, golden_egg, barn_ball)


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    pv: list = []
    for fn in PROPS:
        fn(out, pv)
    print(f"props: {len(pv)}")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        cols = 9
        rows = (len(pv) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * 30 * 4, rows * 30 * 4), (120, 170, 210, 255))
        for i, (_n, img) in enumerate(pv):
            big = img.resize((img.width * 4, img.height * 4), Image.Resampling.NEAREST)
            sheet.paste(big, ((i % cols) * 120 + 4, (i // cols) * 120 + 20), big)
        sheet.save(preview / "props.png")
