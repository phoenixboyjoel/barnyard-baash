"""Colour cleanup for the PixelLab bank: merge near-duplicate colours so banked
art matches the game's small palettes (Duck Game ducks: 8-9 colours a frame,
our props about 6). The raw files stay untouched as sources.

    python tools/bank_clean.py [--sprites 12] [--backdrops 32] [--sheet OUT.png]

Reads tools/art/pixellab/raw/bank/<set>/*.png and writes the same tree under
tools/art/pixellab/clean/. Per image (an animation strip counts as one image,
so every frame shares one palette):
- alpha becomes binary (>127 opaque);
- the two closest colours in OKLab, weighted by how much of the image each
  covers, are merged into the more common one, until the image is at or under
  the limit. Merging only ever picks an existing colour, so no new in-between
  colours appear, and a small accent of a distinct hue (a green stem on an
  orange pumpkin) survives because it is far from everything else.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "tools" / "art" / "pixellab" / "raw" / "bank"
OUT = ROOT / "tools" / "art" / "pixellab" / "clean"


def _oklab(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    l = 0.4122214708 * c[:, 0] + 0.5363325363 * c[:, 1] + 0.0514459929 * c[:, 2]
    m = 0.2119034982 * c[:, 0] + 0.6806995451 * c[:, 1] + 0.1073969566 * c[:, 2]
    s = 0.0883024619 * c[:, 0] + 0.2817188376 * c[:, 1] + 0.6299787005 * c[:, 2]
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    ], axis=1)


def clean(img: Image.Image, limit: int) -> tuple[Image.Image, int, int]:
    a = np.array(img.convert("RGBA"))
    opaque = a[:, :, 3] > 127
    a[:, :, 3] = np.where(opaque, 255, 0)
    a[~opaque] = 0
    px = a[opaque][:, :3]
    if len(px) == 0:
        return Image.fromarray(a), 0, 0
    cols, inv, counts = np.unique(px, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    before = len(cols)
    lab = _oklab(cols.astype(np.float64))
    target = np.arange(len(cols))          # where each original colour ends up
    alive = np.ones(len(cols), bool)
    weight = counts.astype(np.float64)
    while alive.sum() > limit:
        idx = np.flatnonzero(alive)
        d = np.linalg.norm(lab[idx, None, :] - lab[None, idx, :], axis=2)
        # small colours merge first: scale distance by the smaller share
        share = np.minimum(weight[idx][:, None], weight[idx][None, :]) / weight[idx].sum()
        cost = d * np.sqrt(share)
        np.fill_diagonal(cost, np.inf)
        i, j = np.unravel_index(np.argmin(cost), cost.shape)
        keep, drop = (idx[i], idx[j]) if weight[idx[i]] >= weight[idx[j]] else (idx[j], idx[i])
        alive[drop] = False
        weight[keep] += weight[drop]
        target[target == drop] = keep
    out = cols[target[inv]]
    a[opaque, :3] = out
    return Image.fromarray(a), before, int(alive.sum())


def main() -> None:
    args = sys.argv[1:]
    lim_s = int(args[args.index("--sprites") + 1]) if "--sprites" in args else 12
    lim_b = int(args[args.index("--backdrops") + 1]) if "--backdrops" in args else 32
    report = {}
    for f in sorted(RAW.rglob("*.png")):
        rel = f.relative_to(RAW)
        limit = lim_b if rel.parts[0] == "backdrops" else lim_s
        im, before, after = clean(Image.open(f), limit)
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, optimize=True)
        report[str(rel).replace("\\", "/")] = [before, after]
    (OUT / "report.json").write_text(json.dumps(report, indent=1))
    by: dict[str, list] = {}
    for k, (b, a) in report.items():
        by.setdefault(k.split("/")[0], []).append((b, a))
    for k, v in sorted(by.items()):
        bs = sorted(x[0] for x in v); as_ = sorted(x[1] for x in v)
        print(f"{k}: {len(v)} files, median colours {bs[len(bs) // 2]} -> {as_[len(as_) // 2]}")
    if "--sheet" in args:
        _sheet(Path(args[args.index("--sheet") + 1]))


def _sheet(path: Path) -> None:
    """Before/after for a fixed sample, at 4x."""
    sample = ["junk/pumpkin", "junk/haybale", "junk/rubber_chicken", "junk/garden_gnome", "hats/witch_hat",
              "hats/jack_o_lantern", "weapons/leaf_blower", "weapons/corn_cannon", "perks/jetpack_a",
              "effects/stink_cloud", "hayseed/neutral_a", "centrepieces/tractor_a"]
    cells = []
    for s in sample:
        r = Image.open(RAW / f"{s}.png").convert("RGBA")
        c = Image.open(OUT / f"{s}.png").convert("RGBA")
        sc = max(1, 128 // max(r.size))
        cells.append((r.resize((r.width * sc, r.height * sc), Image.Resampling.NEAREST),
                      c.resize((c.width * sc, c.height * sc), Image.Resampling.NEAREST)))
    w = max(a.width for a, _ in cells) * 2 + 24
    h = sum(max(a.height, b.height) + 8 for a, b in cells) + 8
    sheet = Image.new("RGBA", (w, h), (96, 104, 112, 255))
    y = 8
    for a, b in cells:
        sheet.alpha_composite(a, (8, y))
        sheet.alpha_composite(b, (w // 2 + 4, y))
        y += max(a.height, b.height) + 8
    sheet.save(path)


if __name__ == "__main__":
    main()
