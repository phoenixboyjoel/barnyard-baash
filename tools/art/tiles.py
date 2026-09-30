"""8x8 terrain tileset. tiles.json maps "<style>_<part>" to a list of [col, row]
variants. Solid parts: top, topleft, topright, left, right, fill. One-way
plank parts: left, top, right (drawn one pixel above the collision top)."""

from __future__ import annotations

import json
import random
from pathlib import Path

from PIL import Image

from .pixel import INK, hexc, shade

T = 8


class Sheet:
    def __init__(self, cols: int = 16, rows: int = 16):
        self.img = Image.new("RGBA", (cols * T, rows * T), (0, 0, 0, 0))
        self.px = self.img.load()
        self.index: dict[str, list] = {}
        self.next = 0
        self.cols = cols

    def new(self, key: str):
        c, r = self.next % self.cols, self.next // self.cols
        self.next += 1
        self.index.setdefault(key, []).append([c, r])
        return c * T, r * T

    def put(self, ox, oy, x, y, col):
        if 0 <= x < T and 0 <= y < T:
            self.px[ox + x, oy + y] = col


def solid_style(sh: Sheet, name: str, top_cols: list, body: str, speck: str, dark: str, rng: random.Random, top_h: int = 3, blades: bool = True):
    b = hexc(body)
    s = hexc(speck)
    d = hexc(dark)
    tc = [hexc(c) for c in top_cols]

    def body_px(ox, oy, x, y, v):
        col = b
        h = (x * 7 + y * 13 + v * 31) % 23
        if h == 0 or h == 11:
            col = s
        elif h == 5:
            col = d
        sh.put(ox, oy, x, y, col)

    def top_px(ox, oy, x, y, v):
        if y < top_h:
            sh.put(ox, oy, x, y, tc[min(y, len(tc) - 1)])
        elif y == top_h:
            sh.put(ox, oy, x, y, shade(tc[-1], -0.35))
        else:
            body_px(ox, oy, x, y, v)

    for part in ("fill",):
        for v in range(3):
            ox, oy = sh.new(f"{name}_{part}")
            for y in range(T):
                for x in range(T):
                    body_px(ox, oy, x, y, v)
    for v in range(3):
        ox, oy = sh.new(f"{name}_top")
        for y in range(T):
            for x in range(T):
                top_px(ox, oy, x, y, v)
        sh.put(ox, oy, 0, 0, INK)
        for x in range(T):
            sh.put(ox, oy, x, 0, INK)
        if blades:
            for x in range(T):
                if (x + v) % 3 == 0:
                    sh.put(ox, oy, x, 0, tc[0])
                    sh.put(ox, oy, x, 1, shade(tc[0], 0.3))
            for x in range(T):
                if (x + v) % 3 == 0:
                    sh.put(ox, oy, x, 0, INK)
    for side in ("left", "right"):
        for v in range(2):
            ox, oy = sh.new(f"{name}_{side}")
            for y in range(T):
                for x in range(T):
                    body_px(ox, oy, x, y, v)
            ex = 0 if side == "left" else T - 1
            for y in range(T):
                sh.put(ox, oy, ex, y, INK)
                sh.put(ox, oy, ex + (1 if side == "left" else -1), y, shade(b, 0.25 if side == "left" else -0.25))
    for side in ("topleft", "topright"):
        ox, oy = sh.new(f"{name}_{side}")
        for y in range(T):
            for x in range(T):
                top_px(ox, oy, x, y, 1)
        for x in range(T):
            sh.put(ox, oy, x, 0, INK)
        ex = 0 if side == "topleft" else T - 1
        for y in range(T):
            sh.put(ox, oy, ex, y, INK)
        # round the corner
        cx = 1 if side == "topleft" else T - 2
        sh.put(ox, oy, cx, 1, INK)
        sh.put(ox, oy, ex, 0, (0, 0, 0, 0))


def plank_style(sh: Sheet, name: str, base: str, grain: str, thick: int = 6, rail: bool = False):
    b = hexc(base)
    g = hexc(grain)
    hi = shade(b, 0.3)
    lo = shade(b, -0.3)
    for part in ("left", "top", "right"):
        for v in range(2):
            ox, oy = sh.new(f"{name}_{part}")
            for y in range(thick):
                for x in range(T):
                    col = b
                    if y == 0 or y == thick - 1:
                        col = INK
                    elif y == 1:
                        col = hi
                    elif y == thick - 2:
                        col = lo
                    elif (x + v * 3) % 5 == 0 and y == 2:
                        col = g
                    sh.put(ox, oy, x, y, col)
            if part == "left":
                for y in range(thick):
                    sh.put(ox, oy, 0, y, INK)
            if part == "right":
                for y in range(thick):
                    sh.put(ox, oy, T - 1, y, INK)
            if part == "top" and v == 1 and not rail:
                sh.put(ox, oy, 3, 2, hexc("#3a2a24"))
            if rail and part != "top" or (rail and v == 1):
                px = 1 if part == "left" else (T - 3 if part == "right" else 3)
                for y in range(thick, T):
                    sh.put(ox, oy, px, y, INK)
                    sh.put(ox, oy, px + 1, y, b)
                    sh.put(ox, oy, px + 2, y, INK)


def build(out: Path, preview: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(4)
    sh = Sheet()
    solid_style(sh, "grass", ["#7cd04e", "#5fb043", "#4a9a36"], "#8a5a36", "#a0704a", "#6b4128", rng)
    solid_style(sh, "dirt", ["#b07a4a", "#9a6a40", "#8a5a36"], "#7e4f30", "#946038", "#5e3a22", rng, top_h=2, blades=False)
    solid_style(sh, "planks", ["#d09456", "#b07a44", "#b07a44"], "#8e5c32", "#a46a3a", "#5e3a1e", rng, top_h=2, blades=False)
    solid_style(sh, "hay", ["#f6d766", "#f0cf5a", "#e3bb44"], "#d9a93a", "#f0cf5a", "#a67a22", rng, top_h=2, blades=True)
    solid_style(sh, "trough", ["#b07a44", "#6aa8d8", "#4a88c0"], "#8e5a32", "#a06a3a", "#5e3a1e", rng, top_h=3, blades=False)
    solid_style(sh, "stone", ["#b7b9c3", "#a7a9b3", "#969aa6"], "#868894", "#9a9ca8", "#5c5e6a", rng, top_h=2, blades=False)
    plank_style(sh, "wood", "#c8874a", "#8e5a2e")
    plank_style(sh, "beam", "#9c6a3c", "#6e4424", thick=7)
    plank_style(sh, "fence", "#efe2c4", "#c9b48c", rail=True)
    # v0.11 winter farm: appended after the originals so their cells never move
    solid_style(sh, "ice", ["#eef9ff", "#c6ecfa", "#a8dcf0"], "#8cc8e6", "#a6d8ee", "#5a8fb0", rng, top_h=2, blades=False)
    solid_style(sh, "snow", ["#ffffff", "#f2f6fa", "#dfe8f0"], "#cfdbe6", "#e6eef5", "#8fa3b8", rng, top_h=3, blades=False)
    plank_style(sh, "icebeam", "#bfe6f5", "#7fb8d6")
    sh.img.save(out / "tiles.png")
    (out / "tiles.json").write_text(json.dumps(sh.index))
    print(f"tiles: {sh.next}")
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
        sh.img.resize((sh.img.width * 6, sh.img.height * 6), Image.Resampling.NEAREST).save(preview / "tiles.png")
