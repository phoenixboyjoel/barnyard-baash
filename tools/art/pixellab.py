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
    "panel_thin": ("panel_thin.png", None),
    "scarecrow": ("scarecrow_small.png", None),
    "plaque_blue": ("plaque_blue.png", None),
    "plaque_red": ("plaque_red.png", None),
    "plaque_wood": ("plaque_wood.png", None),
    # MC Hayseed's box: the sign body; its tail is cut out as speech_tail
    "speech_sign": ("speech_sign.png", None),
    "ribbon": ("ribbon.png", None),
    "podium": ("podium_tall.png", None),
    "wood_frame": ("wood_frame.png", None),
    "wagon_bed": ("wagon_bed.png", None),
    "lantern": ("lantern_small.png", None),
    "crown": ("crown.png", None),
    # the title yard's sky (drawn over barnyard_bg.png by stage_yard.gd)
    "sun": ("sun.png", None),
    "cloud_1": ("cloud_1.png", None),
    "cloud_2": ("cloud_2.png", None),
    "cloud_3": ("cloud_3.png", None),
    "cloud_4": ("cloud_4.png", None),
    "cloud_5": ("cloud_5.png", None),
    "cloud_6": ("cloud_6.png", None),
    "silo": ("silo.png", None),
    # the screen-transition door, full size (right leaf is this mirrored)
    "barn_leaf": ("barn_leaf.png", (0, 0, 239, 269)),
}

# horizontal 3-slice: left cap and right cap widths (the middle tiles)
HSLICE = {
    "sign_plank": (8, 8),
    "nameplate": (6, 6),
    "plaque_blue": (5, 5),
    "plaque_red": (5, 5),
    "plaque_wood": (5, 5),
}
# 9-slice margins (left, top, right, bottom); edges and centre tile
NINE = {
    "panel_frame": (20, 20, 20, 20),
    "panel_thin": (12, 12, 12, 12),
    # speech sign: the plank marks sit in the corners, the middle is plain
    "speech_sign": (10, 7, 8, 7),
    # ribbon: forked ends in the side caps; one row of the ends repeats to
    # make it taller
    "ribbon": (11, 5, 11, 10),
    # podium: lintel on top, cream posts at the sides, red planks tiled
    "podium": (7, 8, 7, 1),
    # thin dark wood frame, 5 px border with a nail in each corner
    "wood_frame": (5, 5, 5, 5),
}
# frames whose flat centre is cut out (flood fill from the middle), so the
# game draws each panel's own fill colour inside
HOLLOW = {"panel_frame", "panel_thin"}
# sprites made grey (brightest = white) so the game can tint them with a
# player's or event's colour; their hollow middle is filled with FACE grey
TINT = {"ribbon"}
# sprites made taller by repeating a band of rows [y0, y1) n extra times
# (the silo came out squat; one corrugated section repeats seamlessly)
VREPEAT = {"silo": (76, 100, 1)}
# the speech sign's tail: rows from 23 down, columns 23..33 (sign coords)
SPEECH_TAIL = (23, 23, 33)


def _crop(img: Image.Image, box) -> Image.Image:
    if box is None:
        a = np.array(img)
        ys, xs = np.nonzero(a[:, :, 3] > 0)
        box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    x0, y0, x1, y1 = box
    return img.crop((x0, y0, x1 + 1, y1 + 1))


def _hollow(img: Image.Image, tol: int = 24) -> Image.Image:
    a = np.array(img)
    h, w = a.shape[:2]
    seed = a[h // 2, w // 2, :3].astype(int)
    near = (np.abs(a[:, :, :3].astype(int) - seed).sum(axis=2) <= tol) & (a[:, :, 3] > 0)
    seen = np.zeros((h, w), bool)
    stack = [(h // 2, w // 2)]
    while stack:
        y, x = stack.pop()
        if not (0 <= y < h and 0 <= x < w) or seen[y, x] or not near[y, x]:
            continue
        seen[y, x] = True
        stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    a[seen, 3] = 0
    return Image.fromarray(a, "RGBA")


def _tint(img: Image.Image) -> tuple[Image.Image, float]:
    a = np.array(img).astype(float)
    lum = a[:, :, 0] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 2] * 0.114
    solid = a[:, :, 3] > 0
    g = np.clip(lum / lum[solid].max() * 255.0, 0, 255)
    # the ribbon's face is its main red; match that grey for the filled middle
    vals, counts = np.unique(np.round(g[solid]), return_counts=True)
    bright = vals >= 0.6 * 255
    face = float(vals[bright][np.argmax(counts[bright])])
    out = a.copy()
    out[:, :, 0] = out[:, :, 1] = out[:, :, 2] = np.round(g)
    im = Image.fromarray(out.astype(np.uint8), "RGBA")
    im = _fill_middle(im, (int(face),) * 3)
    return im, face / 255.0


def _fill_middle(img: Image.Image, rgb) -> Image.Image:
    a = np.array(img)
    h, w = a.shape[:2]
    seen = np.zeros((h, w), bool)
    stack = [(h // 2 - 2, w // 2)]
    while stack:
        y, x = stack.pop()
        if not (0 <= y < h and 0 <= x < w) or seen[y, x] or a[y, x, 3] > 0:
            continue
        seen[y, x] = True
        stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    if seen[0].any() or seen[-1].any() or seen[:, 0].any() or seen[:, -1].any():
        raise SystemExit("pixellab: middle fill leaked to the edge")
    a[seen, :3] = rgb
    a[seen, 3] = 255
    return Image.fromarray(a, "RGBA")


def _speech(spr: Image.Image) -> tuple[Image.Image, Image.Image]:
    a = np.array(spr)
    top, x0, x1 = SPEECH_TAIL
    # the tail, mirrored so it leans left toward MC Hayseed's portrait
    tail = Image.fromarray(a[top:, x0 : x1 + 1].copy(), "RGBA").transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    body = a[: top + 2].copy()
    # close the bottom edge where the tail joined, copying a plain run of it
    body[top : top + 2, x0 - 1 : x1 - 1] = body[top : top + 2, 10 : 10 + x1 - x0]
    return Image.fromarray(body, "RGBA"), tail


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    meta = {"hslice": {}, "nine": {}, "tint_face": {}}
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
        if name in HOLLOW:
            spr = _hollow(spr)
        if name in VREPEAT:
            y0, y1, n = VREPEAT[name]
            a = np.array(spr)
            spr = Image.fromarray(np.concatenate([a[:y1]] + [a[y0:y1]] * n + [a[y1:]]), "RGBA")
        if name in TINT:
            spr, face = _tint(spr)
            meta["tint_face"][name] = round(face, 3)
        if name == "speech_sign":
            spr, tail = _speech(spr)
            tail.save(out / "speech_tail.png")
        spr.save(out / f"{name}.png")
        if name in HSLICE:
            meta["hslice"][name] = list(HSLICE[name])
        if name in NINE:
            meta["nine"][name] = list(NINE[name])
    (out / "slices.json").write_text(json.dumps(meta, indent=1) + "\n", newline="\n")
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
