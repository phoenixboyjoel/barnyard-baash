"""Exports a touch-up kit for hand or AI cleanup (Aseprite, PixelLab) of the
generated art, without losing what makes it ours: exact 1x frames plus the
animal's exact palette.

    python tools/touchup_kit.py OUT_DIR [animal ...] [--frames idle,run,heavy]

For each animal writes, into OUT_DIR/<animal>/:
- <anim>_<n>.png         the 48x40 frame at 1x, transparent (feed these to tools);
                         the same name is what tools/touchup_apply.py expects back
- <anim>_<n>_x8.png      the same at 8x nearest, for looking at
- palette.png            every colour the skins can recolour (material ramps,
                         ink, eye white, scarf keys), one pixel each; use it as
                         the palette / colour image so results stay in-palette
- palette_x16.png        the palette, big
- kit.json               frame indices, anims and the palette as hex

Touched-up frames must come back in exactly these colours and at 1x, or
palette-swap skins break (see docs/art-process.md, tools/check_sprites.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "assets" / "art" / "animals"
FIXED = ["#1c1223", "#ffffff", "#ff00ff", "#aa00aa"]  # ink, eye white, scarf keys


def _hex(c) -> str:
    return "#%02x%02x%02x" % tuple(c[:3])


def ramps(key: str) -> dict[str, list[str]]:
    """Each material's ramp (base, highlight, shadow) as hex, plus the fixed
    colours as their own groups."""
    sys.path.insert(0, str(ROOT / "tools"))
    from art.pixel import Material  # noqa: E402
    import gen_art  # noqa: E402
    cls = {c.key: c for c in gen_art.all_animals()}[key]
    out = {name: [_hex(c) for c in Material(hx).colors()] for name, hx in cls.materials.items()}
    out["_ink"] = [FIXED[0]]
    out["_eye"] = [FIXED[1]]
    out["_scarf"] = FIXED[2:]
    return out


def palette(key: str) -> list[str]:
    sys.path.insert(0, str(ROOT / "tools"))
    from art.pixel import Material  # noqa: E402
    import gen_art  # noqa: E402
    cls = {c.key: c for c in gen_art.all_animals()}[key]
    cols: list[str] = []
    for _name, hx in cls.materials.items():
        for c in Material(hx).colors():
            h = _hex(c)
            if h not in cols:
                cols.append(h)
    for h in FIXED:
        if h not in cols:
            cols.append(h)
    return cols


def export(out: Path, key: str, anims: list[str]) -> None:
    meta = json.loads((SHEETS / f"{key}.json").read_text())
    cw, ch = meta["cell"]
    sheet = Image.open(SHEETS / f"{key}.png").convert("RGBA")
    cols = sheet.width // cw
    d = out / key
    d.mkdir(parents=True, exist_ok=True)
    frames = []
    for a in anims:
        if a not in meta["anims"]:
            continue
        for k, n in enumerate(meta["anims"][a]["frames"]):
            x, y = (n % cols) * cw, (n // cols) * ch
            cell = sheet.crop((x, y, x + cw, y + ch))
            cell.save(d / f"{a}_{k}.png")
            cell.resize((cw * 8, ch * 8), Image.Resampling.NEAREST).save(d / f"{a}_{k}_x8.png")
            frames.append({"name": f"{a}_{k}", "sheet_index": n})
    pal = palette(key)
    img = Image.new("RGBA", (len(pal), 1))
    for i, h in enumerate(pal):
        img.putpixel((i, 0), (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255))
    img.save(d / "palette.png")
    img.resize((len(pal) * 16, 16), Image.Resampling.NEAREST).save(d / "palette_x16.png")
    (d / "kit.json").write_text(json.dumps({"animal": key, "cell": [cw, ch], "frames": frames, "palette": pal}, indent=1))
    print(f"{key}: {len(frames)} frames, {len(pal)} colours -> {d}")


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    anims = ["idle", "run", "heavy"]
    if "--frames" in args:
        i = args.index("--frames")
        anims = args[i + 1].split(",")
        del args[i:i + 2]
    out = Path(args[0])
    keys = args[1:] or ["cow", "chicken", "frog"]
    for k in keys:
        export(out, k, anims)


if __name__ == "__main__":
    main()
