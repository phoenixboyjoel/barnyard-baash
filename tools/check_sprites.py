"""Checks the generated animal sheets against the palette-swap shader's rules.

    python tools/check_sprites.py

The fighter shader recolours skins by EXACT colour match, first match wins,
22 slots (2 more are the scarf). So every opaque pixel on an animal must be:
- in its material ramps (base/hi/sh from tools/art),
- or INK, eye white, or a scarf key colour,
and every skin's `from` list must fit in 22 slots. A colour outside the ramps
never recolours: it keeps the default skin's hue on every other skin (the pig's
blush did this until v0.14). Also flags semi-transparent pixels.
Exit code 1 on any failure. From the v0.14 sprite cleanup pass.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "assets" / "art" / "animals"
SLOTS = 22
INK = (28, 18, 35)
WHITE = (255, 255, 255)
SCARF = (255, 0, 255)
SCARF_D = (170, 0, 170)


def _rgb(h: str) -> tuple[int, ...]:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def main() -> int:
    sys.path.insert(0, str(ROOT / "tools"))
    from art.pixel import Material  # noqa: E402
    import gen_art  # noqa: E402

    fixed = {INK, WHITE, SCARF, SCARF_D}
    ok_all = True
    for cls in gen_art.all_animals():
        key = cls.key
        ramps = {n: [tuple(c[:3]) for c in Material(hx).colors()] for n, hx in cls.materials.items()}
        sheet = np.array(Image.open(SHEETS / f"{key}.png").convert("RGBA"))
        meta = json.loads((SHEETS / f"{key}.json").read_text())
        opaque = sheet[:, :, 3] > 0
        cols = {tuple(int(v) for v in c) for c in sheet[opaque][:, :3]}
        problems = []
        partial = int(((sheet[:, :, 3] > 0) & (sheet[:, :, 3] < 255)).sum())
        if partial:
            problems.append(f"{partial} semi-transparent px")
        stray = cols - {c for r in ramps.values() for c in r} - fixed
        if stray:
            problems.append(f"{len(stray)} colours outside every ramp: {sorted('#%02x%02x%02x' % c for c in stray)[:6]}")
        for i, (name, overrides) in enumerate(cls.skins):
            sk = meta["skins"][i]
            if len(sk["from"]) > SLOTS:
                problems.append(f"{name}: {len(sk['from'])} swaps > {SLOTS} shader slots (extras are dropped)")
            kept = {c for n, r in ramps.items() if n not in (overrides or {}) for c in r}
            bad = cols - {_rgb(h) for h in sk["from"]} - fixed - kept
            if bad:
                problems.append(f"{name}: {len(bad)} colours not recoloured: {sorted('#%02x%02x%02x' % c for c in bad)[:6]}")
        ok = not problems
        ok_all &= ok
        print(f"{key:9s} {'PASS' if ok else 'FAIL'}  colours={len(cols):3d}  swaps={[len(s['from']) for s in meta['skins']]}")
        for p in problems:
            print("          " + p)
    print("OVERALL:", "PASS" if ok_all else "FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
