"""Throwable props. Each sprite is centred on its collision shape."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from .pixel import INK, Canvas, Material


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


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    pv: list = []
    for fn in (haybale, pitchfork, milk_pail, egg, pumpkin, beehive, horseshoe):
        fn(out, pv)
    print(f"props: {len(pv)}")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        sheet = Image.new("RGBA", (len(pv) * 30 * 4, 30 * 4), (120, 170, 210, 255))
        for i, (_n, img) in enumerate(pv):
            big = img.resize((img.width * 4, img.height * 4), Image.Resampling.NEAREST)
            sheet.paste(big, (i * 120 + 4, 20), big)
        sheet.save(preview / "props.png")
