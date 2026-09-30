"""Sprites made with PixelLab (pixellab.ai) for things the game used to draw
with code: the barn lobby and title-yard objects, sign planks and UI frames.

The raw PixelLab outputs live in tools/art/pixellab/raw/ as sources (see
tools/art/pixellab/SOURCES.md for tool, prompt, style references and job ids).
This step only crops them to their content (or to a given box) and checks that
alpha is on/off, so the game gets tight sprites. Re-running it is safe; to
change a sprite, regenerate it in PixelLab, replace the raw file, and log it.

Slice metadata (caps for planks that stretch sideways, margins for frames)
goes to assets/art/pixellab/slices.json for src/autoload/art.gd.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

RAW = Path(__file__).resolve().parent / "pixellab" / "raw"

# name -> (raw file, crop box (x0, y0, x1, y1) inclusive, or None for the alpha bbox)
SPRITES = {
    "stall_door_closed": ("stall_door_closed.png", None),
    "stall_door_open": ("stall_door_open.png", None),
    "chalkboard": ("chalkboard.png", None),
    "notice_board": ("notice_board.png", None),
    "shed": ("shed.png", None),
    "trophy": ("trophy.png", None),
    "gate": ("gate.png", None),
    "side_door": ("side_door.png", None),
    # the hanging sign without its ropes (the game draws ropes to the rafters)
    "sign_plank": ("hanging_sign.png", (8, 25, 54, 50)),
    "nameplate": ("nameplate.png", None),
    "panel_frame": ("panel_frame.png", None),
    "scarecrow": ("scarecrow_small.png", None),
    "plaque_blue": ("plaque_blue.png", None),
    "plaque_red": ("plaque_red.png", None),
}

# horizontal 3-slice: left cap and right cap widths (the middle tiles)
HSLICE = {
    "sign_plank": (8, 8),
    "nameplate": (6, 6),
    "plaque_blue": (5, 5),
    "plaque_red": (5, 5),
}
# 9-slice margins (left, top, right, bottom); edges and centre tile
NINE = {
    "panel_frame": (20, 20, 20, 20),
}


def _crop(img: Image.Image, box) -> Image.Image:
    if box is None:
        a = np.array(img)
        ys, xs = np.nonzero(a[:, :, 3] > 0)
        box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    x0, y0, x1, y1 = box
    return img.crop((x0, y0, x1 + 1, y1 + 1))


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    meta = {"hslice": {}, "nine": {}}
    for name, (raw, box) in SPRITES.items():
        img = Image.open(RAW / raw).convert("RGBA")
        a = np.array(img)
        semi = int(((a[:, :, 3] > 0) & (a[:, :, 3] < 255)).sum())
        if semi:
            # PixelLab sprites so far are clean; make alpha binary if one isn't
            a[:, :, 3] = np.where(a[:, :, 3] >= 128, 255, 0)
            img = Image.fromarray(a, "RGBA")
            print(f"  pixellab {name}: {semi} semi-transparent px made binary")
        spr = _crop(img, box)
        spr.save(out / f"{name}.png")
        if name in HSLICE:
            meta["hslice"][name] = list(HSLICE[name])
        if name in NINE:
            meta["nine"][name] = list(NINE[name])
    (out / "slices.json").write_text(json.dumps(meta, indent=1))
    print(f"pixellab: {len(SPRITES)}")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        ims = [Image.open(out / f"{n}.png") for n in SPRITES]
        w = sum(i.width for i in ims) + 4 * len(ims)
        h = max(i.height for i in ims)
        sheet = Image.new("RGBA", (w, h), (120, 170, 210, 255))
        x = 0
        for i in ims:
            sheet.alpha_composite(i, (x, h - i.height))
            x += i.width + 4
        sheet.resize((w * 3, h * 3), Image.Resampling.NEAREST).save(preview / "pixellab.png")
