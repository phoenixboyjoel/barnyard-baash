"""Tiny pixel-art toolkit: parts are boolean masks, composited with a hard ink
outline and top-light / bottom-shadow shading. Everything is 1x pixels.

Canvas(w, h, tidy=True) also records what each pixel is (a part's fill, a
part's outline ring, or a flat feature such as a pupil, mouth or nostril) so
resolve() can finish the frame the way a pixel artist would: ink only on the
outer silhouette, internal part edges as the shadow shade, one light for the
whole body, no orphan pixels, no doubled corners on the outline. tidy=False
(the default) draws exactly as before, for everything that is not an animal."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

INK = (28, 18, 35, 255)
# the player-scarf key colours (animals.py SCARF / SCARF_D); the shader swaps them
SCARF_KEYS = ((255, 0, 255), (170, 0, 170))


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


# Pixel roles recorded while compositing (Canvas.role).
EMPTY, FILL, RING, FLAT = 0, 1, 2, 3


class Canvas:
    def __init__(self, w: int, h: int, tidy: bool = False):
        self.w = w
        self.h = h
        self.px = np.zeros((h, w, 4), dtype=np.uint8)
        # tidy: 1-px lines are drawn pixel-perfect and resolve() may be used
        self.tidy = tidy
        self.role = np.zeros((h, w), dtype=np.uint8)
        self.mat_i = np.full((h, w), -1, dtype=np.int16)  # FILL: its material; RING: the part it outlines
        self.under = np.full((h, w), -1, dtype=np.int16)  # RING: the material it was drawn over
        self.st = np.zeros((h, w), dtype=np.uint8)  # shade_top / shade_bottom of the part that filled it
        self.sb = np.zeros((h, w), dtype=np.uint8)
        self.mats: list[Material] = []

    def _mi(self, mat: Material) -> int:
        for i, m in enumerate(self.mats):
            if m is mat:
                return i
        self.mats.append(mat)
        return len(self.mats) - 1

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
        path: list[tuple[int, int]] = []
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            xa, xb = int(round(x - half)), int(round(x + half))
            ya, yb = int(round(y - half)), int(round(y + half))
            if not path or path[-1] != (xa, ya):
                path.append((xa, ya))
            xa, ya = max(xa, 0), max(ya, 0)
            m[ya:yb + 1, xa:xb + 1] = True
        if self.tidy and w == 1 and len(path) > 2:
            # pixel-perfect: drop the elbow of every L step so a 1-px line stays 1 px thick
            keep = [path[0]]
            for i in range(1, len(path) - 1):
                a, b, c = keep[-1], path[i], path[i + 1]
                if (a[0] == b[0] or a[1] == b[1]) and (c[0] == b[0] or c[1] == b[1]) and a[0] != c[0] and a[1] != c[1]:
                    continue
                keep.append(b)
            keep.append(path[-1])
            m = self.pixels(keep)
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

    def put(self, m: np.ndarray, mat: Material, outline: bool = True, shade_top: int = 1, shade_bottom: int = 1, clip: np.ndarray | None = None, hard: bool = False):
        """hard=True: keep this part's ink ring and shading exactly as drawn (resolve()
        leaves it alone). For the player scarf, which has to read on every animal."""
        if clip is not None:
            m = m & clip
        if not m.any():
            return
        mi = self._mi(mat)
        if outline:
            ring = self.dilate(m) & ~m
            # an ink feature (pupil, mouth) under the ring stays a feature, not an outline
            r = ring & ~((self.role == FLAT) & np.all(self.px == INK, axis=-1))
            # what the ring covers: a fill (internal edge) or nothing / a flat detail (stays ink);
            # over an earlier ring it keeps what that ring covered
            self.under[r & (self.role == FILL)] = self.mat_i[r & (self.role == FILL)]
            self.under[r & (self.role != FILL) & (self.role != RING)] = -1
            self.role[r] = RING
            self.mat_i[r] = mi
            self.px[ring] = INK
        self.px[m] = mat.base
        self.role[m] = FILL
        self.mat_i[m] = mi
        self.st[m] = shade_top
        self.sb[m] = shade_bottom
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
        if hard:
            sel = m | (self.dilate(m) & ~m) if outline else m
            self.role[sel] = FLAT
            self.mat_i[sel] = -1

    def put_flat(self, m: np.ndarray, color: tuple, clip: np.ndarray | None = None):
        if clip is not None:
            m = m & clip
        self.px[m] = color
        self.role[m] = FLAT
        self.mat_i[m] = -1

    def retag(self, m: np.ndarray, mat: Material, top: int | None = None, bottom: int | None = None):
        """Fill pixels in m now belong to mat (a recolour that keeps the part's
        shading); top / bottom replace the part's shade_top / shade_bottom there."""
        sel = m & (self.role == FILL)
        self.mat_i[sel] = self._mi(mat)
        if top is not None:
            self.st[sel] = top
        if bottom is not None:
            self.sb[sel] = bottom

    def untag(self, m: np.ndarray):
        """Pixels in m were written directly: resolve() must treat them as flat."""
        self.role[m] = FLAT
        self.mat_i[m] = -1

    def flip_h(self):
        """Mirror the canvas left-right, bookkeeping included."""
        for name in ("px", "role", "mat_i", "under", "st", "sb"):
            setattr(self, name, np.ascontiguousarray(getattr(self, name)[:, ::-1]))

    def mask_opaque(self) -> np.ndarray:
        return self.px[:, :, 3] > 0

    def outline_all(self):
        m = self.mask_opaque()
        ring = self.dilate(m) & ~m
        self.px[ring] = INK

    def image(self) -> Image.Image:
        return Image.fromarray(self.px, "RGBA")

    # ---- finishing (tidy canvases) ---------------------------------------
    def _valid_roles(self) -> tuple[np.ndarray, np.ndarray]:
        """RING / FILL pixels whose colour is still what put() drew. A later direct
        px write (or put_flat) over them makes them plain pixels again."""
        rgb = self.px[:, :, :3]
        ink = np.all(rgb == np.array(INK[:3], dtype=np.uint8), axis=-1) & (self.px[:, :, 3] > 0)
        ring = (self.role == RING) & ink
        fill = np.zeros_like(ring)
        for i, mat in enumerate(self.mats):
            sel = (self.role == FILL) & (self.mat_i == i)
            if not sel.any():
                continue
            ok = np.zeros_like(ring)
            for c in mat.colors():
                ok |= np.all(rgb == np.array(c[:3], dtype=np.uint8), axis=-1)
            fill |= sel & ok
        return ring, fill

    def _outside(self) -> np.ndarray:
        """Transparent pixels, padded so the canvas border counts as outside."""
        return np.pad(self.px[:, :, 3] == 0, 1, constant_values=True)

    def resolve(self, edge: str = "darker", light: bool = True, orphans: bool = True, corners: bool = True, specks: bool = True):
        """Finish a tidy canvas. Every colour written is INK or a ramp colour of a
        material already on the canvas, so skins still recolour everything.

        edge     internal outline pixels (a part's ring drawn over another part's
                 fill, not touching transparency) become a shadow shade: of the
                 part underneath ("under", a contact shadow), of the part they
                 outline ("front", sel-out), or whichever of the two is darker
                 ("darker", the default: it separates best). Outline on the
                 silhouette, or drawn over empty space (gaps between legs), stays INK.
        light    one light from above for the whole body: highlight only on fill
                 pixels right under the outer outline, shadow only on fill pixels
                 just above it (depth = the part's shade_bottom). Per-part
                 shade_top / shade_bottom still switch this on or off per part.
        orphans  a fill pixel with no same-colour 8-neighbour takes the colour most
                 of its fill neighbours have (flat features are never touched).
        corners  remove the elbow pixel of an L on the outer outline.
        specks   highlight or shadow fragments of 1-2 px (4-connected) go back to
                 their material's base colour: the one-light rule leaves broken
                 bits of rim light at corners, which read as noise (PixelLab's
                 lint flagged them as orphan clusters, v0.14 pilot)."""
        ring, fill = self._valid_roles()
        out = self._outside()
        near_out = out[:-2, 1:-1] | out[2:, 1:-1] | out[1:-1, :-2] | out[1:-1, 2:]
        outer = ring & near_out
        # only outline drawn over another part's fill is an internal edge; outline
        # drawn over empty space stays ink even when later enclosed (gaps between legs)
        inner = ring & ~outer & (self.under >= 0)
        outer = ring & ~inner
        # 1. internal outlines -> shadow shade
        for y, x in zip(*np.nonzero(inner)):
            back, front = self.mats[int(self.under[y, x])].sh, self.mats[int(self.mat_i[y, x])].sh
            if edge == "under":
                c = back
            elif edge == "front":
                c = front
            else:  # "darker": whichever separates more
                c = back if sum(back[:3]) <= sum(front[:3]) else front
            self.px[y, x] = c
        # 2. one light for the whole silhouette
        if light:
            sky = (self.px[:, :, 3] == 0) | outer
            skyp = np.pad(sky, ((1, 3), (1, 1)), constant_values=True)
            fillp = np.pad(fill | inner, ((1, 3), (1, 1)), constant_values=False)

            def at(a, dy):  # value of the padded mask dy rows below each pixel
                return a[1 + dy:1 + dy + self.h, 1:-1]

            top = at(skyp, -1) & (self.st > 0)
            bot = ((at(skyp, 1) & (self.sb > 0))
                   | (at(fillp, 1) & at(skyp, 2) & (self.sb > 1))
                   | (at(fillp, 1) & at(fillp, 2) & at(skyp, 3) & (self.sb > 2)))
            for i, mat in enumerate(self.mats):
                sel = fill & (self.mat_i == i)
                if not sel.any():
                    continue
                self.px[sel] = mat.base
                self.px[sel & top] = mat.hi
                self.px[sel & bot] = mat.sh
        # 3. orphan fill pixels
        if orphans:
            self._orphans(fill, fill | inner)
        # 4. L-corners on the outer outline
        if corners:
            self._corners(outer)
        # 5. broken rim-light / shadow specks
        if specks:
            self._specks()

    def _orphans(self, cand: np.ndarray, fillish: np.ndarray):
        """Recolour lone fill pixels (no same-colour 8-neighbour) to the colour most
        of their fill neighbours share; ties keep the pixel's own material, then the
        darker colour. Decided on the frame as it was, then applied all at once."""
        px = self.px
        key = (px[:, :, 0].astype(np.int32) << 16) | (px[:, :, 1].astype(np.int32) << 8) | px[:, :, 2]
        changes = []
        for y, x in zip(*np.nonzero(cand)):
            counts: dict[int, int] = {}
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if not (dy or dx):
                        continue
                    yy, xx = y + dy, x + dx
                    if not (0 <= yy < self.h and 0 <= xx < self.w) or px[yy, xx, 3] == 0:
                        continue
                    if key[yy, xx] == key[y, x]:
                        same = True
                        break
                    if fillish[yy, xx]:
                        counts[int(key[yy, xx])] = counts.get(int(key[yy, xx]), 0) + 1
                if same:
                    break
            if same or not counts:
                continue
            own = {(c[0] << 16) | (c[1] << 8) | c[2] for c in self.mats[self.mat_i[y, x]].colors()} if self.mat_i[y, x] >= 0 else set()
            best = max(counts.items(), key=lambda kv: (kv[1], kv[0] in own, -((kv[0] >> 16) + ((kv[0] >> 8) & 255) + (kv[0] & 255))))
            changes.append((y, x, best[0]))
        for y, x, k in changes:
            px[y, x, :3] = ((k >> 16) & 255, (k >> 8) & 255, k & 255)

    def _specks(self, max_px: int = 2):
        """Highlight / shadow clusters of at most max_px same-colour pixels
        (4-connected) inside one material's fill become that material's base.
        Skips materials whose ramp is the scarf key (the player colour)."""
        _ring, fill = self._valid_roles()
        px = self.px
        scarf = {tuple(SCARF_KEYS[0]), tuple(SCARF_KEYS[1])}
        for i, mat in enumerate(self.mats):
            if tuple(mat.hi[:3]) in scarf or tuple(mat.sh[:3]) in scarf:
                continue
            mine = fill & (self.mat_i == i)
            for shade_c in (mat.hi, mat.sh):
                if tuple(shade_c[:3]) == tuple(mat.base[:3]):
                    continue
                m = mine & np.all(px[:, :, :3] == np.array(shade_c[:3], dtype=np.uint8), axis=-1)
                seen = np.zeros_like(m)
                for y, x in zip(*np.nonzero(m)):
                    if seen[y, x]:
                        continue
                    comp = [(y, x)]
                    seen[y, x] = True
                    k = 0
                    while k < len(comp) and len(comp) <= max_px:
                        cy, cx = comp[k]
                        k += 1
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < self.h and 0 <= nx < self.w and m[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                comp.append((ny, nx))
                    if len(comp) <= max_px:
                        for cy, cx in comp:
                            px[cy, cx] = mat.base

    def _corners(self, outer: np.ndarray):
        """An outer-outline pixel whose only opaque 4-neighbours are two ink pixels
        at a right angle, with the pixel between them filled, is the doubled elbow
        of an L: the outline stays closed (8-connected) without it."""
        px = self.px
        op = px[:, :, 3] > 0
        ink = np.all(px[:, :, :3] == np.array(INK[:3], dtype=np.uint8), axis=-1) & op
        for y, x in zip(*np.nonzero(outer)):
            n = {}
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                n[(dx, dy)] = 0 <= yy < self.h and 0 <= xx < self.w and op[yy, xx]
            on = [d for d, v in n.items() if v]
            if len(on) != 2:
                continue
            (ax, ay), (bx, by) = on
            if ax == -bx and ay == -by:  # straight through, not an elbow
                continue
            if not (ink[y + ay, x + ax] and ink[y + by, x + bx]):
                continue
            cy, cx = y + ay + by, x + ax + bx
            if not (0 <= cy < self.h and 0 <= cx < self.w and op[cy, cx]):
                continue
            px[y, x] = (0, 0, 0, 0)
            op[y, x] = False
            ink[y, x] = False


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
