"""Brings a touched-up animal frame (from Aseprite, PixelLab, anything) back
into the generated art safely.

    python tools/touchup_apply.py ANIMAL ANIM_N INPUT.png [--preview DIR] [--dry]

- INPUT may be 1x (48x40) or an exact integer upscale of it (e.g. 384x320);
  upscales are shrunk by taking the most common colour of each block.
- Alpha becomes on/off at 50%. A pixel that came back within a small drift of
  the generated frame's pixel keeps that exact colour. Every other opaque pixel
  snaps, in OKLab, to the nearest colour of the materials that were already around that spot in the
  generated frame (its 3x3 neighbourhood), plus ink and eye white. Snapping to
  the nearest colour of the whole palette would pass the skin check but could
  turn a cow spot into hoof colour, which then recolours wrongly on other
  skins. Pixels outside the old silhouette may use any palette colour.
- The silhouette is compared with the generated frame: hats and hitboxes are
  tuned to it, so anything more than 2 px away is reported.
- Writes tools/art/touchup/animals/ANIMAL/ANIM_N.png, which tools/gen_art.py
  puts over the generated frame on the next `python tools/gen_art.py animals`.
  Delete the file to go back to the generated frame.
Then run tools/check_sprites.py and look at the frame in game.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from touchup_kit import palette, ramps  # noqa: E402

SHEETS = ROOT / "assets" / "art" / "animals"
TOUCHUP = ROOT / "tools" / "art" / "touchup" / "animals"
## OKLab distance under which a pixel counts as unchanged (about 6 RGB units).
KEEP = 0.03


def _oklab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lms = c @ np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                        [0.2119034982, 0.6806995451, 0.1073969566],
                        [0.0883024619, 0.2817188376, 0.6299787005]]).T
    lms = np.cbrt(lms)
    return lms @ np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                           [1.9779984951, -2.4285922050, 0.4505937099],
                           [0.0259040371, 0.7827717662, -0.8086757660]]).T


def _shrink(img: Image.Image, w: int, h: int) -> Image.Image:
    if img.size == (w, h):
        return img
    sx, sy = img.width / w, img.height / h
    if sx != sy or sx != int(sx):
        raise SystemExit(f"{img.size} is not {w}x{h} or an exact integer upscale of it")
    k = int(sx)
    a = np.array(img)
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            block = a[y * k:(y + 1) * k, x * k:(x + 1) * k].reshape(-1, 4)
            out[y, x] = Counter(map(tuple, block)).most_common(1)[0][0]
    return Image.fromarray(out, "RGBA")


def generated_frame(key: str, name: str) -> Image.Image:
    meta = json.loads((SHEETS / f"{key}.json").read_text())
    anim, _, n = name.rpartition("_")
    idx = meta["anims"][anim]["frames"][int(n)]
    cw, ch = meta["cell"]
    sheet = Image.open(SHEETS / f"{key}.png").convert("RGBA")
    cols = sheet.width // cw
    return sheet.crop(((idx % cols) * cw, (idx // cols) * ch, (idx % cols + 1) * cw, (idx // cols + 1) * ch))


def main() -> None:
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = Path(args[i + 1])
        del args[i:i + 2]
    dry = "--dry" in args
    args = [a for a in args if a != "--dry"]
    if len(args) != 3:
        print(__doc__)
        sys.exit(1)
    key, name, src = args
    before = generated_frame(key, name)
    w, h = before.size
    img = _shrink(Image.open(src).convert("RGBA"), w, h)
    a = np.array(img)
    opaque = a[:, :, 3] >= 128
    pal = palette(key)
    pal_rgb = np.array([[int(p[1:3], 16), int(p[3:5], 16), int(p[5:7], 16)] for p in pal], np.uint8)
    lab_pal = _oklab(pal_rgb)
    groups = ramps(key)
    group_of: dict[str, set[str]] = {}
    for g, cols in groups.items():
        for c in cols:
            group_of.setdefault(c, set()).add(g)
    always = {groups["_ink"][0], groups["_eye"][0]}
    orig = np.array(before)
    ow, oh = orig.shape[1], orig.shape[0]
    out = np.zeros_like(a)
    moved = 0
    worst = 0.0
    for y, x in zip(*np.nonzero(opaque)):
        # unchanged (within a small drift): keep the exact original colour, so
        # near-twin colours (a pattern 1 unit off its body) never swap
        if orig[y, x, 3] > 0:
            drift = float(np.linalg.norm(_oklab(orig[y, x, :3][None, :])[0] - _oklab(a[y, x, :3][None, :])[0]))
            if drift < KEEP:
                out[y, x, :3] = orig[y, x, :3]
                out[y, x, 3] = 255
                if (orig[y, x, :3] != a[y, x, :3]).any():
                    moved += 1
                continue
        near: set[str] = set()
        for yy in range(max(0, y - 1), min(oh, y + 2)):
            for xx in range(max(0, x - 1), min(ow, x + 2)):
                if orig[yy, xx, 3] > 0:
                    near |= group_of.get("#%02x%02x%02x" % tuple(orig[yy, xx, :3]), set())
        allowed = pal if not near else sorted({c for g in near for c in groups[g]} | always)
        idx = [pal.index(c) for c in allowed]
        d = np.linalg.norm(lab_pal[idx] - _oklab(a[y, x, :3][None, :])[0], axis=1)
        best = int(idx[int(d.argmin())])
        worst = max(worst, float(d.min()))
        if (pal_rgb[best] != a[y, x, :3]).any():
            moved += 1
        out[y, x, :3] = pal_rgb[best]
        out[y, x, 3] = 255
    result = Image.fromarray(out, "RGBA")
    # silhouette drift against the generated frame
    old = np.array(before)[:, :, 3] > 0
    grown = old.copy()
    for _ in range(2):
        g = grown.copy()
        g[1:, :] |= grown[:-1, :]
        g[:-1, :] |= grown[1:, :]
        g[:, 1:] |= grown[:, :-1]
        g[:, :-1] |= grown[:, 1:]
        grown = g
    far = int((opaque & ~grown).sum())
    print(f"{key} {name}: {int(opaque.sum())} px, {moved} snapped to the palette (worst OKLab distance {worst:.3f}), "
          f"{far} px more than 2 px outside the generated silhouette")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        s = 8
        sheet = Image.new("RGBA", (w * s * 3 + 16, h * s), (120, 170, 210, 255))
        for i, im in enumerate((before, img, result)):
            sheet.alpha_composite(im.resize((w * s, h * s), Image.Resampling.NEAREST), (i * (w * s + 8), 0))
        sheet.save(preview / f"{key}_{name}_compare.png")
    if not dry:
        d = TOUCHUP / key
        d.mkdir(parents=True, exist_ok=True)
        result.save(d / f"{name}.png")
        print(f"wrote {d / (name + '.png')}")


if __name__ == "__main__":
    main()
