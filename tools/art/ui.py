"""UI art: MC Hayseed portrait (2 frames), the logo, the window icon."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .pixel import INK, Canvas, Material, hexc, shade

ROOT = Path(__file__).resolve().parent.parent.parent
FONT_BIG = ROOT / "assets" / "fonts" / "barnyard_big.ttf"


def hayseed_frame(mouth_open: bool) -> Image.Image:
    cv = Canvas(24, 24)
    fur = Material("#a3a3b4", hi=0.3, sh=-0.25)
    pink = Material("#f2a0b8")
    red = Material("#e8413c", hi=0.3, sh=-0.3)
    gold = Material("#ffcc33", hi=0.5, sh=-0.3)
    ears = cv.circles([(4, 8, 4), (19, 8, 4)])
    cv.put(ears, fur, shade_top=1, shade_bottom=0)
    cv.put(cv.circles([(4, 8, 2), (19, 8, 2)]), pink, outline=False, shade_top=0, shade_bottom=0)
    head = cv.ellipse(5, 6, 18, 21)
    cv.put(head, fur, shade_top=1, shade_bottom=1)
    # backwards cap
    cap = cv.rrect(6, 3, 17, 8, 2)
    cv.put(cap, red, shade_top=1, shade_bottom=0)
    cv.put(cv.rect(4, 7, 8, 8), red, shade_top=0, shade_bottom=0)
    cv.put_flat(cv.pixels([(11, 4), (12, 4), (11, 5), (12, 5)]), (255, 244, 214, 255))
    # sunglasses
    cv.put_flat(cv.rect(6, 11, 17, 11), INK)
    cv.put_flat(cv.rect(6, 12, 10, 14) | cv.rect(13, 12, 17, 14), INK)
    cv.put_flat(cv.pixels([(7, 12), (14, 12)]), (140, 200, 255, 255))
    # nose and whiskers
    cv.put_flat(cv.rect(11, 15, 12, 16), pink.base)
    cv.put_flat(cv.pixels([(3, 15), (4, 15), (5, 16), (18, 16), (19, 15), (20, 15)]), shade(fur.base, -0.5))
    if mouth_open:
        cv.put_flat(cv.rect(9, 17, 14, 20), INK)
        cv.put_flat(cv.rect(10, 19, 13, 20), (230, 90, 110, 255))
        cv.put_flat(cv.rect(11, 17, 12, 18), (255, 255, 255, 255))
    else:
        cv.put_flat(cv.pixels([(10, 18), (11, 18), (12, 18), (13, 18)]), INK)
        cv.put_flat(cv.rect(11, 18, 12, 19), (255, 255, 255, 255))
    # gold chain with a hay bale pendant
    chain = cv.pixels([(7, 21), (8, 22), (9, 22), (10, 23), (13, 23), (14, 22), (15, 22), (16, 21)])
    cv.put_flat(chain, gold.base)
    cv.put(cv.rect(10, 21, 13, 23), gold, shade_top=1, shade_bottom=0)
    return cv.image()


def hayseed() -> Image.Image:
    sheet = Image.new("RGBA", (48, 24), (0, 0, 0, 0))
    sheet.paste(hayseed_frame(False), (0, 0))
    sheet.paste(hayseed_frame(True), (24, 0))
    return sheet


def _text_mask(text: str, size: int) -> np.ndarray:
    font = ImageFont.truetype(str(FONT_BIG), size)
    bbox = font.getbbox(text)
    w, h = bbox[2] - bbox[0] + 4, bbox[3] - bbox[1] + 4
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.text((2 - bbox[0], 2 - bbox[1]), text, font=font, fill=255)
    return np.array(img) > 127


def _stylize(mask: np.ndarray, top: str, bottom: str, shadow: str, pad: int = 6) -> Image.Image:
    h, w = mask.shape
    H, W = h + pad * 2, w + pad * 2
    m = np.zeros((H, W), dtype=bool)
    m[pad:pad + h, pad:pad + w] = mask
    out = np.zeros((H, W, 4), dtype=np.uint8)
    # drop shadow (3 px down-right), then 2 px ink outline, then fill
    sh = np.zeros_like(m)
    sh[3:, 2:] = m[:-3, :-2]
    for _ in range(2):
        sh = Canvas.dilate(sh)
    out[sh] = hexc(shadow)
    ring = m.copy()
    for _ in range(2):
        ring = Canvas.dilate(ring)
    out[ring] = INK
    rows = np.where(m.any(axis=1))[0]
    y0, y1 = rows.min(), rows.max()
    tc, bc = np.array(hexc(top)), np.array(hexc(bottom))
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        band = round(t * 3) / 3
        col = (tc * (1 - band) + bc * band).astype(np.uint8)
        out[y][m[y]] = col
    up = np.zeros_like(m)
    up[1:, :] = m[:-1, :]
    edge = m & ~up
    out[edge] = shade(hexc(top), 0.5)
    return Image.fromarray(out, "RGBA")


def logo() -> Image.Image:
    a = _stylize(_text_mask("BARNYARD", 24), "#fff4c8", "#f2c230", "#6a2018")
    b = _stylize(_text_mask("BAASH!", 40), "#ff6a4d", "#b8231c", "#3a1020")
    w = max(a.width, b.width)
    h = a.height + b.height - 10
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.paste(a, ((w - a.width) // 2, 0), a)
    img.paste(b, ((w - b.width) // 2, a.height - 10), b)
    return img


def icon() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 63, 63], radius=12, fill=INK)
    d.rounded_rectangle([2, 2, 61, 61], radius=10, fill=hexc("#c0392f"))
    for x in range(4, 60, 6):
        d.line([(x, 4), (x, 59)], fill=hexc("#a8302a"))
    cow = Image.open(ROOT / "assets" / "art" / "animals" / "cow.png").crop((0, 0, 48, 40))
    head = cow.crop((26, 4, 48, 32)).resize((44, 56), Image.Resampling.NEAREST)
    img.paste(head, (12, 6), head)
    return img


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    hs = hayseed()
    hs.save(out / "hayseed.png")
    lg = logo()
    lg.save(out / "logo.png")
    ic = icon()
    ic.save(out / "icon.png")
    print(f"ui: hayseed {hs.size}, logo {lg.size}, icon {ic.size}")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        hs.resize((hs.width * 8, hs.height * 8), Image.Resampling.NEAREST).save(preview / "hayseed.png")
        bg = Image.new("RGBA", (lg.width + 20, lg.height + 20), (110, 190, 240, 255))
        bg.paste(lg, (10, 10), lg)
        bg.resize((bg.width * 3, bg.height * 3), Image.Resampling.NEAREST).save(preview / "logo.png")
        ic.resize((256, 256), Image.Resampling.NEAREST).save(preview / "icon.png")
