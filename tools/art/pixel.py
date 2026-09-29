"""Tiny pixel-art toolkit: parts are boolean masks, composited with a hard ink
outline and top-light / bottom-shadow shading. Everything is 1x pixels."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

INK = (28, 18, 35, 255)


def hexc(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade(c: tuple, f: float) -> tuple[int, int, int, int]:
    """f > 0 lightens toward a warm white, f < 0 darkens toward a cool ink."""
    r, g, b = c[0], c[1], c[2]
    if f >= 0:
        tr, tg, tb = 255, 250, 235
        return (round(r + (tr - r) * f), round(g + (tg - g) * f), round(b + (tb - b) * f), 255)
    f = -f
    tr, tg, tb = 40, 24, 56
    return (round(r + (tr - r) * f), round(g + (tg - g) * f), round(b + (tb - b) * f), 255)


class Material:
    def __init__(self, base: str, hi: float = 0.28, sh: float = -0.22, flat: bool = False):
        self.base = hexc(base)
        self.hi = shade(self.base, hi) if not flat else self.base
        self.sh = shade(self.base, sh) if not flat else self.base

    def colors(self) -> list[tuple]:
        return [self.base, self.hi, self.sh]


class Canvas:
    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        self.px = np.zeros((h, w, 4), dtype=np.uint8)

    # ---- mask helpers -------------------------------------------------
    def blank(self) -> np.ndarray:
        return np.zeros((self.h, self.w), dtype=bool)

    def _from_pil(self, fn) -> np.ndarray:
        img = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(img)
        fn(d)
        return np.array(img) > 127

    def rect(self, x0, y0, x1, y1) -> np.ndarray:
        return self._from_pil(lambda d: d.rectangle([x0, y0, x1, y1], fill=255))

    def rrect(self, x0, y0, x1, y1, r) -> np.ndarray:
        return self._from_pil(lambda d: d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=255))

    def ellipse(self, x0, y0, x1, y1) -> np.ndarray:
        return self._from_pil(lambda d: d.ellipse([x0, y0, x1, y1], fill=255))

    def poly(self, pts) -> np.ndarray:
        return self._from_pil(lambda d: d.polygon([tuple(p) for p in pts], fill=255))

    def circles(self, pts_r) -> np.ndarray:
        m = self.blank()
        for (cx, cy, r) in pts_r:
            m |= self.ellipse(cx - r, cy - r, cx + r, cy + r)
        return m

    def thick_line(self, x0, y0, x1, y1, w) -> np.ndarray:
        m = self.blank()
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        half = (w - 1) / 2.0
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            xa, xb = int(round(x - half)), int(round(x + half))
            ya, yb = int(round(y - half)), int(round(y + half))
            xa, ya = max(xa, 0), max(ya, 0)
            m[ya:yb + 1, xa:xb + 1] = True
        return m

    def pixels(self, pts) -> np.ndarray:
        m = self.blank()
        for (x, y) in pts:
            if 0 <= x < self.w and 0 <= y < self.h:
                m[int(y), int(x)] = True
        return m

    # ---- compositing ---------------------------------------------------
    @staticmethod
    def dilate(m: np.ndarray) -> np.ndarray:
        o = m.copy()
        o[1:, :] |= m[:-1, :]
        o[:-1, :] |= m[1:, :]
        o[:, 1:] |= m[:, :-1]
        o[:, :-1] |= m[:, 1:]
        return o

    def put(self, m: np.ndarray, mat: Material, outline: bool = True, shade_top: int = 1, shade_bottom: int = 1, clip: np.ndarray | None = None):
        if clip is not None:
            m = m & clip
        if not m.any():
            return
        if outline:
            ring = self.dilate(m) & ~m
            self.px[ring] = INK
        self.px[m] = mat.base
        if shade_top > 0:
            top = m.copy()
            up = np.zeros_like(m)
            up[1:, :] = m[:-1, :]
            edge = m & ~up
            for _ in range(shade_top - 1):
                nxt = np.zeros_like(edge)
                nxt[1:, :] = edge[:-1, :]
                edge |= nxt & m
            self.px[edge] = mat.hi
            del top
        if shade_bottom > 0:
            down = np.zeros_like(m)
            down[:-1, :] = m[1:, :]
            edge = m & ~down
            for _ in range(shade_bottom - 1):
                nxt = np.zeros_like(edge)
                nxt[:-1, :] = edge[1:, :]
                edge |= nxt & m
            self.px[edge] = mat.sh

    def put_flat(self, m: np.ndarray, color: tuple, clip: np.ndarray | None = None):
        if clip is not None:
            m = m & clip
        self.px[m] = color

    def mask_opaque(self) -> np.ndarray:
        return self.px[:, :, 3] > 0

    def outline_all(self):
        m = self.mask_opaque()
        ring = self.dilate(m) & ~m
        self.px[ring] = INK

    def image(self) -> Image.Image:
        return Image.fromarray(self.px, "RGBA")


def rot_point(px, py, cx, cy, deg):
    a = math.radians(deg)
    dx, dy = px - cx, py - cy
    return (cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a))


def leg_end(hx, hy, length, angle_deg):
    """angle 0 = straight down, positive swings forward (to +x)."""
    a = math.radians(angle_deg)
    return (hx + math.sin(a) * length, hy + math.cos(a) * length)


def rotate_image(img: Image.Image, deg: float, center: tuple[float, float]) -> Image.Image:
    return img.rotate(-deg, resample=Image.Resampling.NEAREST, center=center)


def flip_v(img: Image.Image) -> Image.Image:
    return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def shift(img: Image.Image, dx: int, dy: int) -> Image.Image:
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (dx, dy), img)
    return out


def reoutline(img: Image.Image) -> Image.Image:
    """Rotation can leave gaps in the outline; rebuild a clean 1-px ring."""
    a = np.array(img)
    m = a[:, :, 3] > 0
    ring = Canvas.dilate(m) & ~m
    a[ring] = INK
    return Image.fromarray(a, "RGBA")
