"""Three more animals: the goose, the llama and the turkey.

Same contract as animals.py: 48x40 cells facing right, feet on y=35, a 1-px
transparent margin on every edge, and pure magenta reserved for the player
scarf. Pose keys beyond the shared ones:

    goose   wing (0 folded, 1 raised, 2 spread, 3 swept back), chest, beak
    llama   cheeks (0-2), fluff, eye "sassy" (also what "open" draws)
    turkey  fan (0 relaxed .. 1 full display), chest, ruffle, snood, wing, flat
"""

from __future__ import annotations

import math

import numpy as np

from .animals import H, INK, W, WHITE, Animal
from .pixel import Canvas, Material

__all__ = ["Goose", "Llama", "Turkey", "ALL", "W", "H"]


# =========================================================================== helpers
def disc(cv: Canvas, cx: float, cy: float, r: float) -> np.ndarray:
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + 0.3


def bez(p0, p1, p2, p3, n: int = 24) -> list[tuple[float, float]]:
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def s_curve(p0, p3, amp: float) -> list[tuple[float, float]]:
    """Cubic from p0 to p3 that bows forward low and back high (a goose neck)."""
    vx, vy = p3[0] - p0[0], p3[1] - p0[1]
    ln = math.hypot(vx, vy) or 1.0
    nx, ny = -vy / ln, vx / ln
    p1 = (p0[0] + vx / 3 + nx * amp, p0[1] + vy / 3 + ny * amp)
    p2 = (p0[0] + 2 * vx / 3 - nx * amp, p0[1] + 2 * vy / 3 - ny * amp)
    return bez(p0, p1, p2, p3)


def tube(cv: Canvas, pts, r0: float, r1: float) -> np.ndarray:
    m = cv.blank()
    n = max(1, len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        m |= disc(cv, x, y, r0 + (r1 - r0) * i / n)
    return m


def recolor(cv: Canvas, mask: np.ndarray, src: Material, dst: Material):
    """Swap one material's three colours for another's inside mask (keeps shading)."""
    for a, b in zip(src.colors(), dst.colors()):
        sel = mask & np.all(cv.px == np.array(a, dtype=np.uint8), axis=-1)
        cv.px[sel] = b
        cv.retag(sel, dst)


def dark_of(mat: Material) -> Material:
    """A darker read of a material that only uses that material's own colours."""
    m = Material("#000000")
    m.base, m.hi, m.sh = mat.sh, mat.base, mat.sh
    return m


def arc_mask(ang: np.ndarray, a0: float, a1: float) -> np.ndarray:
    if a1 - a0 >= 360:
        return np.ones_like(ang, dtype=bool)
    lo, hi = a0 % 360, a1 % 360
    if lo <= hi:
        return (ang >= lo) & (ang <= hi)
    return (ang >= lo) | (ang <= hi)


def _px(cv: Canvas, pts) -> np.ndarray:
    return cv.pixels([(int(round(x)), int(round(y))) for x, y in pts])


def cap_rise(anims: dict, shifts: dict, max_rise: int):
    """Tall heads: stop the head rising more than max_rise px above neutral."""
    for spec in anims.values():
        for pose in spec[0]:
            if pose.get("flip_v") or pose.get("rot"):
                continue
            sy = shifts.get(pose.get("head", "normal"), (0, 0))[1]
            rise = pose.get("by", 0) + pose.get("hy", 0) + sy
            if rise < -max_rise:
                pose["hy"] = pose.get("hy", 0) + (-max_rise - rise)


class _Rig(Animal):
    """Shared head-offset maths: draw() and HEAD_SHIFTS can never disagree."""

    def _head_off(self, p: dict) -> tuple[int, int]:
        sx, sy = self.HEAD_SHIFTS.get(p.get("head", "normal"), (0, 0))
        return p.get("bx", 0) + p.get("hx", 0) + sx, p.get("by", 0) + p.get("hy", 0) + sy


# =========================================================================== GOOSE
class Goose(_Rig):
    key = "goose"
    HEAD_SHIFTS = {"down": (3, 5), "up": (-1, -3), "fwd": (4, 2)}
    HAT = (31, 7)
    MAX_RISE = 5
    materials = {
        "body": "#f5f2ea", "neck": "#f5f2eb", "chin": "#f4f2ea", "wing": "#dbd5c9",
        "beak": "#f08a2a", "bbase": "#f08a2b", "foot": "#f7a53d", "tongue": "#e0506a",
    }
    skins = [
        ("CLASSIC", {}),
        ("CANADA", {"body": "#8c6d52", "wing": "#6a5140", "neck": "#2e2830", "chin": "#f3efe6",
                    "beak": "#3b3438", "bbase": "#3b3438", "foot": "#3b3438"}),
        ("GREY GOOSE", {"body": "#a7a9b0", "neck": "#9c9ea6", "chin": "#9c9ea6", "wing": "#7b7e88"}),
        ("SWAN WANNABE", {"body": "#fdfcf9", "neck": "#fdfcf9", "chin": "#fdfcf9", "wing": "#ebe9e4",
                          "bbase": "#2a2430", "foot": "#2e2a32"}),
        ("GOLDEN", {"body": "#f3c84c", "neck": "#f3c84c", "chin": "#f3c84c", "wing": "#d9a631", "beak": "#e8702a"}),
    ]

    def __init__(self, overrides=None):
        super().__init__(overrides)
        self.m["wing_far"] = dark_of(self.m["wing"])

    def run_legs(self, i: int) -> tuple[float, float, float, float]:
        a = [35, 15, -15, -35, -15, 15]
        return a[i], a[(i + 3) % 6], 0, 0

    # ---------------------------------------------------------------- parts
    def _leg(self, cv: Canvas, hx: float, hy: float, L: float, ang: float):
        a = math.radians(ang * 0.8)
        dx, dy = math.sin(a), math.cos(a)
        fx, fy = hx + dx * L, hy + dy * L
        fw = (dy, -dx)
        leg = cv.thick_line(hx, hy, fx, fy, 1)
        web = cv.thick_line(fx - fw[0], fy - fw[1], fx + fw[0] * 3.4, fy + fw[1] * 3.4, 1)
        web |= cv.thick_line(fx - dx * 0.9, fy - dy * 0.9, fx - dx * 0.9 + fw[0] * 1.6, fy - dy * 0.9 + fw[1] * 1.6, 1)
        cv.put(leg | web, self.m["foot"], shade_top=0, shade_bottom=0)

    def _wing(self, cv: Canvas, x: float, y: float, kind: int, mat: Material):
        if kind == 0:  # folded along the side, tips crossing the tail
            m = cv.poly([(26 + x, 23 + y), (21 + x, 21.5 + y), (14 + x, 21.5 + y), (9 + x, 20 + y),
                         (12 + x, 23.5 + y), (18 + x, 26 + y), (24 + x, 26 + y)])
            cv.put(m, mat, shade_top=1, shade_bottom=1)
            cv.put_flat(_px(cv, [(13 + x, 22 + y), (15 + x, 23 + y), (17 + x, 24 + y)]) & m, mat.sh)
            return
        # leading edge shoulder -> wrist -> tip, scalloped trailing edge back to the body
        lead, trail = {
            1: ([(25, 23), (24, 19), (22, 15), (17, 12), (12, 12)], [(13, 15), (15, 18), (18, 21), (21, 23)]),
            2: ([(26, 22), (25, 15), (21, 9), (15, 7), (9, 8)], [(10, 11), (11, 14), (13, 17), (16, 20), (20, 22)]),
            3: ([(26, 22), (22, 20), (17, 19), (10, 19), (4, 20)], [(7, 22), (11, 24), (16, 25), (21, 26)]),
        }[kind]
        lead = [(px + x, py + y) for px, py in lead]
        trail = [(px + x, py + y) for px, py in trail]
        m = cv.poly(lead + trail)
        for tx, ty in trail:
            m |= disc(cv, tx, ty, 1.3)
        wx, wy = lead[2]
        quills = cv.blank()
        for tx, ty in trail[:-1]:
            quills |= cv.thick_line(wx + (tx - wx) * 0.6, wy + (ty - wy) * 0.6, wx + (tx - wx) * 0.85, wy + (ty - wy) * 0.85, 1)
        cv.put(m, mat, shade_top=1, shade_bottom=1)
        cv.put_flat(quills & m, mat.sh)

    def _beak(self, cv: Canvas, ox: int, oy: int, kind: str):
        def P(pts):
            return cv.poly([(px + ox, py + oy) for px, py in pts])
        beak = self.m["beak"]
        if kind == "wide":
            inner = P([(34, 9), (37, 5), (39, 6), (40, 15), (38, 17), (34, 13)])
            cv.put_flat(inner, INK)
            up = P([(34, 9), (36, 5), (38, 4), (39, 5), (35, 10)])
            lo = P([(34, 12), (35, 12), (39, 16), (38, 17), (34, 14)])
            cv.put(up, beak, shade_top=1, shade_bottom=0)
            cv.put(lo, beak, shade_top=0, shade_bottom=1)
            cv.put_flat(_px(cv, [(35 + ox, 11 + oy), (36 + ox, 11 + oy), (36 + ox, 12 + oy), (37 + ox, 12 + oy)]), self.m["tongue"].base)
            cv.put_flat(_px(cv, [(37 + ox, 7 + oy), (38 + ox, 15 + oy)]), WHITE)
            base = P([(34, 8), (36, 7), (36, 10), (34, 10)]) & up
        elif kind == "open":
            inner = P([(34, 9), (38, 9), (38, 13), (34, 13)])
            cv.put_flat(inner, INK)
            up = P([(34, 8), (36, 7), (39, 8), (38, 10), (34, 10)])
            lo = P([(34, 12), (37, 13), (36, 14), (34, 14)])
            cv.put(up, beak, shade_top=1, shade_bottom=0)
            cv.put(lo, beak, shade_top=0, shade_bottom=1)
            cv.put_flat(_px(cv, [(35 + ox, 11 + oy), (36 + ox, 11 + oy)]), self.m["tongue"].base)
            base = P([(34, 8), (35, 8), (35, 10), (34, 10)]) & up
        else:
            up = P([(34, 9), (36, 9), (39, 11), (39, 12), (34, 13)])
            cv.put(up, beak, shade_top=1, shade_bottom=1)
            cv.put_flat(_px(cv, [(36 + ox, 11 + oy), (37 + ox, 11 + oy)]), beak.sh)
            base = P([(34, 9), (35, 9), (35, 13), (34, 13)]) & up
        recolor(cv, base, beak, self.m["bbase"])

    def _eye(self, cv: Canvas, ox: int, oy: int, kind: str):
        ex, ey = 30 + ox, 10 + oy
        self.eye(cv, ex, ey, kind)
        if kind == "open":  # the resting mean brow
            cv.put_flat(_px(cv, [(ex - 2, ey - 2), (ex - 1, ey - 2), (ex, ey - 1), (ex + 1, ey - 1)]), INK)
        elif kind == "angry":
            cv.put_flat(_px(cv, [(ex + 1, ey), (ex - 3, ey - 3), (ex - 2, ey - 2)]), INK)
        elif kind == "wide":
            cv.put_flat(_px(cv, [(ex - 2, ey - 3), (ex - 1, ey - 3), (ex, ey - 3)]), INK)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        ox, oy = self._head_off(p)
        fl, ff = p.get("legs", (0, 0, 0, 0))[:2]
        L = 5 + p.get("legs_extra", 0)
        wing = p.get("wing", 0)
        chest = p.get("chest", 0)
        hip_y = 30 + by
        if wing in (1, 2):
            self._wing(cv, bx + 3, by - 2, wing, self.m["wing_far"])
        for lx, a in ((23 + bx, ff), (20 + bx, fl)):
            self._leg(cv, lx, hip_y, L, a)
        # perky tail
        tw = p.get("tail", 0) * 0.05
        tail = cv.poly([(16 + bx, 21 + by), (9 + bx, 17 + by - tw), (8 + bx, 19 + by - tw), (13 + bx, 26 + by)])
        cv.put(tail, self.m["body"], shade_top=1, shade_bottom=1)
        # body, S-neck and head share one silhouette
        body = cv.ellipse(12 + bx, 20 + by, 30 + bx + chest, 31 + by)
        n0 = (26.5 + bx + chest * 0.5, 24.0 + by)
        n3 = (29.5 + ox, 12.5 + oy)
        ln = math.hypot(n3[0] - n0[0], n3[1] - n0[1])
        amp = max(1.5, min(9.0, 7.5 - (ln - 11.0) * 1.5))
        spine = s_curve(n0, n3, amp)
        neck = tube(cv, spine, 2.2, 1.7)
        head = cv.ellipse(27 + ox, 7 + oy, 35 + ox, 14 + oy)
        cv.put(body | neck | head, self.m["body"], shade_top=1, shade_bottom=2)
        recolor(cv, (neck | head) & ~body, self.m["body"], self.m["neck"])
        strap = (disc(cv, 29 + ox, 11.5 + oy, 1.3) | cv.rect(28 + ox, 12 + oy, 30 + ox, 14 + oy)) & head
        recolor(cv, strap, self.m["neck"], self.m["chin"])
        self._wing(cv, bx, by, wing, self.m["wing"])
        beak = p.get("beak") or ("open" if p.get("mouth") else "closed")
        self._beak(cv, ox, oy, beak)
        self._eye(cv, ox, oy, p.get("eye", "open"))
        # scarf round the base of the neck
        sx, sy = spine[6]
        tx, ty = spine[9][0] - spine[3][0], spine[9][1] - spine[3][1]
        sx, sy = int(round(sx)), int(round(sy))
        if abs(ty) >= abs(tx):
            self.scarf(cv, sx - 2, sy, sx + 2, sy + 1, knot=None)
        else:
            self.scarf(cv, sx, sy - 2, sx + 1, sy + 2, knot=None)

    # ---------------------------------------------------------------- animation
    def anims(self) -> dict:
        out = super().anims()
        out["jump"] = ([dict(legs=(30, 20, 0, 0), wing=2, by=-1, hy=-1, eye="wide"),
                        dict(legs=(20, 10, 0, 0), wing=1, by=-1)], 10, False)
        out["fall"] = ([dict(legs=(10, -10, 0, 0), wing=2, eye="wide", hy=-1),
                        dict(legs=(-10, 10, 0, 0), wing=1, eye="wide", hy=-1)], 10, True)
        for i, pose in enumerate(out["tumble"][0]):
            pose["wing"] = 1 + i % 2
        for i, pose in enumerate(out["held"][0]):
            pose["wing"] = 2 - i % 2
        out["hurt"][0][0]["wing"] = 1
        for i, pose in enumerate(out["dance"][0]):
            pose["wing"] = (2, 0, 2, 0)[i]
        cap_rise(out, self.HEAD_SHIFTS, self.MAX_RISE)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, 0, 0, 0), eye="angry", hx=-2, hy=1, bx=-1),
            dict(legs=(25, 10, 0, 0), eye="angry", head="fwd", hx=1, hy=1, beak="open"),
            dict(legs=(5, 0, 0, 0), eye="angry", hx=1),
        ]
        light_air = [
            dict(legs=(30, 20, 0, 0), eye="angry", wing=2, hy=3, rot=-35, rot_c=(24, 21)),
            dict(legs=(40, 30, 0, 0), eye="angry", wing=2, hy=3, beak="open", rot=-180, rot_c=(24, 21)),
            dict(legs=(30, 20, 0, 0), eye="angry", wing=1, hy=3, rot=-310, rot_c=(24, 21)),
        ]
        heavy = [
            dict(legs=(-5, 5, 0, 0), eye="angry", hx=-3, hy=2, chest=2, bx=-1),
            dict(legs=(-15, 10, 0, 0), eye="closed", hx=-4, hy=3, chest=3, bx=-2, by=1, wing=1),
            dict(legs=(20, -10, 0, 0), eye="angry", hx=10, hy=8, beak="wide", wing=2, bx=-4, chest=1),
            dict(legs=(25, -15, 0, 0), eye="angry", hx=10, hy=7, beak="wide", wing=2, bx=-4, chest=1, tail=-40),
            dict(legs=(5, 0, 0, 0), eye="open", hx=2, hy=2, wing=1),
        ]
        heavy_air = [
            dict(legs=(40, 30, 0, 0), eye="angry", wing=1, rot=12, rot_c=(22, 24), hy=1),
            dict(legs=(-75, -65, 0, 0), eye="angry", wing=3, hx=3, hy=4, beak="open", rot=35, rot_c=(22, 24), bx=-2),
            dict(legs=(-85, -70, 0, 0), eye="angry", wing=3, hx=3, hy=4, beak="open", rot=35, rot_c=(22, 24), bx=-2, tail=-30),
            dict(legs=(20, 10, 0, 0), eye="open", wing=1),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 14, False, 1, 1),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== LLAMA
class Llama(_Rig):
    key = "llama"
    HEAD_SHIFTS = {"down": (3, 4), "up": (-2, -1), "fwd": (3, 2)}
    HAT = (31, 9)
    MAX_RISE = 2  # tall ears
    materials = {
        "wool": "#f3e8d0", "curl": "#ddcfb1", "face": "#ecdcbd", "far": "#c7b796",
        "hoof": "#5a4640", "ear": "#d9998a",
    }
    skins = [
        ("CLASSIC", {}),
        ("CAPPUCCINO", {"wool": "#9c6b48", "curl": "#7f5537", "face": "#bb8a6a", "far": "#86604a", "ear": "#e0a08e"}),
        ("PASTEL", {"wool": "#f8c6da", "curl": "#eba7c3", "face": "#fadde8", "far": "#d9a6ba", "ear": "#ee86a8"}),
        ("STORMCLOUD", {"wool": "#a6aeba", "curl": "#8a92a0", "face": "#c6ccd4", "far": "#8d94a0", "ear": "#c89aa4"}),
        ("MIDNIGHT", {"wool": "#35303c", "curl": "#48424f", "face": "#8e8e98", "far": "#6a6a74", "ear": "#b88a96", "hoof": "#2a2428"}),
    ]

    def _eye(self, cv: Canvas, x: int, y: int, kind: str):
        if kind in ("open", "sassy"):
            # heavy upper lid: shaded lid over a half-closed eye, one long lash
            cv.put_flat(_px(cv, [(x - 1, y), (x, y), (x + 1, y), (x + 2, y - 1)]), INK)
            cv.put_flat(_px(cv, [(x - 1, y + 1)]), WHITE)
            cv.put_flat(_px(cv, [(x, y + 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _leg(self, cv: Canvas, hx: float, hy: float, L: float, ang: float, mat: str):
        a = math.radians(ang)
        dx, dy = math.sin(a), math.cos(a)
        fx, fy = hx + dx * L, hy + dy * L
        leg = cv.thick_line(hx, hy, fx, fy, 3)
        cv.put(leg, self.m[mat], shade_top=0, shade_bottom=0)
        yy, xx = np.mgrid[0:cv.h, 0:cv.w]
        pad = leg & ((xx - hx) * dx + (yy - hy) * dy >= L + 0.5)
        cv.put(pad, self.m["hoof"], outline=False, shade_top=0, shade_bottom=0)

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        ox, oy = self._head_off(p)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        L = 8 + p.get("legs_extra", 0)
        hip_y = 26 + by
        fluff = p.get("fluff", 0)
        cheeks = p.get("cheeks", 0)
        # long legs (the square brush adds a pixel, so the pads land on y=35)
        self._leg(cv, 17 + bx, hip_y, L, bf, "far")
        self._leg(cv, 29 + bx, hip_y, L, ff, "far")
        self._leg(cv, 14 + bx, hip_y, L, bl, "face")
        self._leg(cv, 26 + bx, hip_y, L, fl, "face")
        # fluffy tail
        t = p.get("tail", 0) * 0.04
        cv.put(disc(cv, 10 + bx, 20 + by - t, 2.0) | disc(cv, 9 + bx, 22 + by - t, 1.5), self.m["wool"], shade_top=1, shade_bottom=0)
        # wool body and woolly neck as one fleece
        pts = [(14, 23, 3.5), (19, 22.5, 4), (24, 23, 3.5), (14, 25.5, 3), (19, 25.5, 3.2), (24, 25.5, 3), (27, 24, 2.5)]
        fleece = cv.blank()
        for x, y, r in pts:
            fleece |= disc(cv, x + bx, y + by, r + fluff)
        n0 = (26.0 + bx, 23.0 + by)
        n3 = (29.5 + ox, 12.5 + oy)
        spine = bez(n0, (n0[0] + 1.5, n0[1] - 5), (n3[0] - 1, n3[1] + 3), n3, 16)
        fleece |= tube(cv, spine, 2.7 + fluff * 0.5, 2.2 + fluff * 0.5)
        fleece |= disc(cv, spine[6][0] + 2.2, spine[6][1], 1.2) | disc(cv, spine[10][0] + 2.0, spine[10][1], 1.2)
        cv.put(fleece, self.m["wool"], shade_top=1, shade_bottom=2)
        curls = [(13, 22), (17, 21), (22, 20), (25, 23), (18, 25), (23, 26), (12, 26), (16, 27), (21, 27)]
        cv.put_flat(_px(cv, [(x + bx, y + by) for x, y in curls]) & fleece, self.m["curl"].base)
        cv.put_flat(_px(cv, [(spine[4][0] - 1, spine[4][1]), (spine[9][0] + 1, spine[9][1] + 1), (spine[13][0] - 1, spine[13][1])]) & fleece, self.m["curl"].base)
        # far ear behind the head
        self._ear(cv, ox + 2, oy + 1, self.m["far"], None)
        # head: skull plus long muzzle
        drop = 2 if p.get("mouth") else 0
        skull = cv.rrect(27 + ox, 9 + oy, 34 + ox, 15 + oy, 3)
        muzzle = cv.rrect(32 + ox, 11 + oy, 39 + ox, 16 + oy, 2)
        jaw = cv.rrect(32 + ox, 13 + oy + drop, 38 + ox, 16 + oy + drop, 1) if drop else cv.blank()
        cv.put(skull | muzzle | jaw, self.m["face"], shade_top=1, shade_bottom=1)
        if cheeks:
            r = 2.3 if cheeks == 1 else 3.0
            ch = disc(cv, 33.5 + ox, 14.5 + oy, r)
            cv.put(ch, self.m["face"], shade_top=0, shade_bottom=1)
            cv.put_flat(_px(cv, [(33 + ox, 14 + oy), (34 + ox, 14 + oy)]) & ch, self.m["ear"].base)
        # nose and mouth
        cv.put_flat(_px(cv, [(38 + ox, 12 + oy)]), INK)
        if drop:
            cv.put_flat(cv.rect(35 + ox, 15 + oy, 38 + ox, 16 + oy), INK)
            cv.put_flat(_px(cv, [(36 + ox, 16 + oy)]), self.m["ear"].base)
        elif cheeks:
            cv.put_flat(_px(cv, [(37 + ox, 15 + oy), (38 + ox, 14 + oy)]), INK)
        else:
            cv.put_flat(_px(cv, [(36 + ox, 15 + oy), (37 + ox, 15 + oy), (38 + ox, 14 + oy)]), INK)
        # near ear and the wool tuft
        self._ear(cv, ox, oy, self.m["face"], self.m["ear"])
        cv.put(disc(cv, 31 + ox, 9 + oy, 1.6) | disc(cv, 32.8 + ox, 9.6 + oy, 1.1), self.m["wool"], shade_top=1, shade_bottom=0)
        self._eye(cv, 34 + ox, 12 + oy, p.get("eye", "sassy"))
        # scarf round the base of the neck
        sx, sy = int(round(spine[4][0])), int(round(spine[4][1]))
        self.scarf(cv, sx - 3, sy - 1, sx + 2, sy, knot=None)
        if p.get("run"):
            tail = cv.poly([(sx - 3, sy - 1), (sx - 6, sy + 1), (sx - 5, sy + 2), (sx - 3, sy + 1)])
            cv.put(tail, self.m["scarf"], shade_top=0, shade_bottom=1, hard=True)

    def _ear(self, cv: Canvas, ox: int, oy: int, mat: Material, inner: Material | None):
        pts = bez((29 + ox, 10 + oy), (27.5 + ox, 7.5 + oy), (28 + ox, 5.5 + oy), (30 + ox, 4.5 + oy), 10)
        ear = tube(cv, pts, 1.4, 0.9)
        cv.put(ear, mat, shade_top=1, shade_bottom=0)
        if inner is not None:
            cv.put_flat(_px(cv, [(29 + ox, 6 + oy), (28 + ox, 7 + oy), (28 + ox, 8 + oy)]) & ear, inner.base)

    # ---------------------------------------------------------------- animation
    def anims(self) -> dict:
        out = super().anims()
        out["idle"][0][2]["eye"] = "sassy"
        out["fall"] = ([dict(legs=(12, 4, -12, -4), by=-1, hy=-1, tail=20, eye="wide", legs_extra=1),
                        dict(legs=(18, 8, -18, -8), by=-1, hy=-1, tail=26, eye="wide", legs_extra=1)], 6, True)
        cap_rise(out, self.HEAD_SHIFTS, self.MAX_RISE)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, -5, -10, -5), eye="angry", head="up", bx=-1),
            dict(legs=(25, 15, -20, -10), eye="angry", head="fwd", hx=1, bx=1),
            dict(legs=(5, 0, -5, 0), eye="sassy"),
        ]
        light_air = [
            dict(legs=(60, 50, -60, -50), legs_extra=-3, eye="closed", head="down", fluff=1, rot=-60, rot_c=(23, 21)),
            dict(legs=(70, 60, -70, -60), legs_extra=-3, eye="closed", head="down", fluff=1, rot=-180, rot_c=(23, 21)),
            dict(legs=(60, 50, -60, -50), legs_extra=-3, eye="sassy", head="down", fluff=1, rot=-300, rot_c=(23, 21)),
        ]
        heavy = [
            dict(legs=(-5, 0, 5, 10), eye="angry", head="up", hx=-1, cheeks=1, bx=-1),
            dict(legs=(-10, -5, 10, 15), eye="closed", head="up", hx=-2, cheeks=2, bx=-2),
            dict(legs=(30, 20, -25, -15), eye="angry", head="fwd", hx=1, mouth=True, bx=1),
            dict(legs=(30, 20, -25, -15), eye="sassy", head="fwd", hx=1, mouth=True, bx=1),
            dict(legs=(5, 0, -5, 0), eye="sassy"),
        ]
        heavy_air = [
            dict(legs=(40, 30, -40, -30), eye="angry", head="up", cheeks=2, bx=-1),
            dict(legs=(20, 10, -20, -10), eye="angry", head="down", mouth=True, rot=22, rot_c=(22, 30), dy=-2),
            dict(legs=(25, 15, -25, -15), eye="sassy", head="down", mouth=True, rot=24, rot_c=(22, 30), dy=-2),
            dict(legs=(30, 20, -30, -20), eye="sassy"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== TURKEY
class Turkey(_Rig):
    key = "turkey"
    HEAD_SHIFTS = {"down": (3, 4), "up": (-1, -2), "fwd": (3, 1)}
    HAT = (32, 10)
    materials = {
        "body": "#6f4b32", "wing": "#553a2a", "tail1": "#8a5c3a", "tail2": "#cda270", "tail3": "#a9532e",
        "tip": "#f3ecdc", "head": "#93c2df", "wattle": "#e2403c", "beak": "#e9d3a0", "leg": "#cf8f80",
    }
    skins = [
        ("WILD", {}),
        ("HERITAGE WHITE", {"body": "#f2eee5", "wing": "#dad3c5", "tail1": "#ebe5d8", "tail2": "#e2dacb",
                            "tail3": "#d6cebe", "tip": "#faf7f0", "head": "#f0a8b0"}),
        ("BOURBON RED", {"body": "#93402a", "wing": "#72301e", "tail1": "#a54a2e", "tail2": "#eadfcb",
                         "tail3": "#b9623a", "tip": "#f7f1e4"}),
        ("BLUE SLATE", {"body": "#6b7789", "wing": "#525c6c", "tail1": "#7a8698", "tail2": "#a3adba",
                        "tail3": "#56606f", "tip": "#e3e7ec"}),
        ("GOLDEN", {"body": "#d9a142", "wing": "#b8802a", "tail1": "#e2b052", "tail2": "#f2d484",
                    "tail3": "#c27a30", "tip": "#fff2c6"}),
    ]

    def run_legs(self, i: int) -> tuple[float, float, float, float]:
        a = [32, 14, -14, -32, -14, 14]
        return a[i], a[(i + 3) % 6], 0, 0

    # ---------------------------------------------------------------- parts
    def _leg(self, cv: Canvas, hx: float, hy: float, L: float, ang: float):
        a = math.radians(ang)
        dx, dy = math.sin(a), math.cos(a)
        fx, fy = hx + dx * L, hy + dy * L
        fw = (dy, -dx)
        m = cv.thick_line(hx, hy, fx, fy, 1)
        m |= cv.thick_line(fx - fw[0] * 1.5, fy - fw[1] * 1.5, fx + fw[0] * 2.5, fy + fw[1] * 2.5, 1)
        cv.put(m, self.m["leg"], shade_top=0, shade_bottom=0)

    def _fan(self, cv: Canvas, cx: float, cy: float, r: float, a0: float, a1: float, n: int):
        yy, xx = np.mgrid[0:cv.h, 0:cv.w]
        dist = np.hypot(xx - cx, cy - yy)
        ang = np.degrees(np.arctan2(cy - yy, xx - cx)) % 360
        step = (a1 - a0) / n
        rc = r - 1.5
        fan = (dist <= rc) & arc_mask(ang, a0, a1)
        tipr = max(1.3, rc * math.radians(step) * 0.5 + 0.2)
        for k in range(n):
            ak = math.radians(a0 + step * (k + 0.5))
            fan |= disc(cv, cx + math.cos(ak) * rc, cy - math.sin(ak) * rc, tipr)
        cv.put(fan, self.m["tail1"], shade_top=0, shade_bottom=0)
        wt = 2.5 + (r - 10) * 0.12
        wb = 2.0 + (r - 10) * 0.12
        tip = fan & (dist >= r - wt)
        rust = fan & (dist >= r - wt - wb) & ~tip
        tan = fan & (dist >= r - wt - 2 * wb) & ~tip & ~rust
        cv.put_flat(tan, self.m["tail2"].base)
        cv.put_flat(rust, self.m["tail3"].base)
        cv.put_flat(tip, self.m["tip"].base)
        # feather quills between the bands
        quill = cv.blank()
        for k in range(1, n):
            ak = math.radians(a0 + step * k)
            quill |= cv.thick_line(cx + math.cos(ak) * 2, cy - math.sin(ak) * 2, cx + math.cos(ak) * (r - wt), cy - math.sin(ak) * (r - wt), 1)
        quill &= fan
        for band, mat in ((tan, "tail2"), (rust, "tail3"), (fan & ~tip & ~rust & ~tan, "tail1")):
            cv.put_flat(quill & band, self.m[mat].sh)
        cv.put_flat(tip & (dist >= r - 0.9), self.m["tip"].hi)

    def _wing(self, cv: Canvas, x: float, y: float, kind: int):
        def P(pts):
            return cv.poly([(px + x, py + y) for px, py in pts])
        if kind == 0:
            m = cv.ellipse(18 + x, 22 + y, 28 + x, 28 + y) | P([(19, 25), (15, 28), (20, 28)])
            bars = [(19, 26), (20, 26), (22, 27), (23, 27), (21, 24), (22, 24)]
        elif kind == 1:  # flapping up
            m = P([(27, 23), (24, 16), (19, 12), (14, 12), (15, 15), (13, 17), (18, 21), (22, 26)])
            bars = [(16, 14), (17, 15), (16, 17), (17, 18), (19, 19)]
        elif kind == 2:  # spread
            m = P([(27, 23), (27, 16), (23, 10), (16, 8), (10, 10), (12, 13), (9, 15), (13, 18), (12, 21), (19, 24), (23, 27)])
            bars = [(12, 11), (13, 11), (11, 15), (12, 15), (14, 19), (15, 19), (18, 13), (19, 17)]
        else:  # drooped to the ground for the display
            m = P([(28, 23), (20, 22), (15, 26), (13, 32), (17, 33), (20, 31), (23, 33), (27, 29)])
            bars = [(15, 30), (16, 30), (18, 31), (19, 28), (20, 28), (22, 30)]
        cv.put(m, self.m["wing"], shade_top=1, shade_bottom=1)
        cv.put_flat(_px(cv, [(bx_ + x, by_ + y) for bx_, by_ in bars]) & m, self.m["tip"].sh)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        ox, oy = self._head_off(p)
        fl, ff = p.get("legs", (0, 0, 0, 0))[:2]
        L = 6 + p.get("legs_extra", 0)
        f = float(p.get("fan", 0.0))
        flat = p.get("flat", False)
        chest = p.get("chest", 0)
        ruffle = p.get("ruffle", 0)
        wing = p.get("wing", 3 if f >= 0.99 else 0)
        hip_y = 29 + by
        # tail fan behind everything
        if flat:
            self._fan(cv, 14 + bx, 25 + by, 11, 140, 215, 7)
        else:
            self._fan(cv, 17 + bx + 2 * f, 25 + by - 5 * f, 11 + 5.5 * f, 100 - 85 * f, 200 - 35 * f, int(round(7 + 4 * f)))
        if not flat:
            for lx, a in ((23 + bx, ff), (20 + bx, fl)):
                self._leg(cv, lx, hip_y, L, a)
        # round body
        if flat:
            body = cv.ellipse(13 + bx, 22 + by, 33 + bx, 31 + by)
        else:
            body = cv.ellipse(15 + bx, 18 + by - chest, 31 + bx + chest, 30 + by)
        if ruffle:
            cx, cy = 23 + bx + chest * 0.5, 24 + by - chest * 0.5
            rx, ry = 8 + chest * 0.5, 6 + chest * 0.5
            for k in range(14):
                a = math.radians(k * 360 / 14 + ruffle * 9)
                body |= disc(cv, cx + math.cos(a) * (rx + 0.8), cy - math.sin(a) * (ry + 0.8), 1.0)
        cv.put(body, self.m["body"], shade_top=1, shade_bottom=2)
        # breast feather scallops
        sc = [(27, 22), (29, 24), (26, 25), (28, 27), (24, 27)]
        cv.put_flat(_px(cv, [(x + bx + chest, y + by) for x, y in sc]) & body, self.m["body"].sh)
        self._wing(cv, bx, by, wing)
        if flat:  # belly flop: legs kicked up behind
            for lx, a in ((19 + bx, ff), (16 + bx, fl)):
                self._leg(cv, lx, 24 + by, L, a)
        # bare neck, small blue head
        n0 = (27.5 + bx + chest, 22.0 + by)
        n3 = (31.0 + ox, 14.5 + oy)
        neck = tube(cv, bez(n0, (n0[0] + 1.5, n0[1] - 2), (n3[0] - 1.5, n3[1] + 2), n3, 12), 1.9, 1.5)
        cv.put(neck & ~body, self.m["head"], shade_top=0, shade_bottom=0)
        head = cv.ellipse(29 + ox, 10 + oy, 35 + ox, 16 + oy)
        cv.put(head, self.m["head"], shade_top=1, shade_bottom=1)
        # wattle hangs off the throat
        wat = disc(cv, 32.5 + ox, 17 + oy, 1.4) | disc(cv, 32 + ox, 19 + oy, 1.1)
        cv.put(wat, self.m["wattle"], shade_top=0, shade_bottom=1)
        # beak
        if p.get("mouth"):
            beak = cv.poly([(35 + ox, 11 + oy), (38 + ox, 12 + oy), (35 + ox, 13 + oy)]) | cv.poly([(35 + ox, 14 + oy), (37 + ox, 15 + oy), (35 + ox, 15 + oy)])
            cv.put_flat(_px(cv, [(35 + ox, 13 + oy), (36 + ox, 13 + oy)]), INK)
        else:
            beak = cv.poly([(35 + ox, 12 + oy), (38 + ox, 13 + oy), (35 + ox, 14 + oy)])
        cv.put(beak, self.m["beak"], shade_top=0, shade_bottom=1)
        # snood: from the forehead, over the beak, dangling past it
        sw = p.get("snood", 0)
        snood = tube(cv, bez((34 + ox, 11 + oy), (36 + ox, 10 + oy), (37 + ox + sw * 0.4, 11 + oy), (37 + ox + sw, 16 + oy), 10), 0.55, 0.8)
        snood |= disc(cv, 37 + ox + sw, 16.5 + oy, 0.9)
        cv.put(snood, self.m["wattle"], shade_top=0, shade_bottom=1)
        ek = p.get("eye", "open")
        ex, ey = 32 + ox, 12 + oy
        if ek == "open":  # beady
            cv.put_flat(_px(cv, [(ex, ey), (ex, ey + 1)]), INK)
            cv.put_flat(_px(cv, [(ex - 1, ey)]), WHITE)
        else:
            self.eye(cv, ex, ey, ek)
        # scarf
        self.scarf(cv, int(26 + bx + chest), 21 + by, int(29 + bx + chest), 22 + by, knot=None)

    # ---------------------------------------------------------------- animation
    def puff_pose(self, i: int) -> dict:
        return dict(legs=(-5, 5, 0, 0), fan=1.0, chest=2, ruffle=1 + i, eye="angry", hx=-2, hy=2,
                    snood=(-2, 2)[i % 2], tail=0)

    def anims(self) -> dict:
        out = super().anims()
        out["jump"] = ([dict(legs=(30, 20, 0, 0), wing=1, by=-1, eye="wide", fan=0.3),
                        dict(legs=(20, 10, 0, 0), wing=0, by=-1, fan=0.2)], 10, False)
        out["fall"] = ([dict(legs=(10, -10, 0, 0), wing=2, eye="wide", mouth=True, snood=2),
                        dict(legs=(-10, 10, 0, 0), wing=1, eye="wide", mouth=True, snood=-1)], 10, True)
        for i, pose in enumerate(out["tumble"][0]):
            pose["wing"] = 1 + i % 2
        for i, pose in enumerate(out["held"][0]):
            pose["wing"] = 2 - i % 2
        for i, pose in enumerate(out["dizzy"][0]):
            pose["snood"] = (-2, 2)[i]
        for i, pose in enumerate(out["run"][0]):
            pose["snood"] = (-1, -2, -1, 0, -1, -2)[i]
        out["puff"] = ([self.puff_pose(0), self.puff_pose(1)], 6, True)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-5, 0, 0, 0), eye="angry", head="up", bx=-1, snood=-1),
            dict(legs=(20, 5, 0, 0), eye="angry", head="down", bx=1, mouth=True, snood=2),
            dict(legs=(5, 0, 0, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(30, 20, 0, 0), eye="wide", wing=1, rot=-30, rot_c=(23, 23)),
            dict(legs=(40, 30, 0, 0), eye="closed", wing=2, mouth=True, rot=-180, rot_c=(23, 23), snood=2),
            dict(legs=(30, 20, 0, 0), eye="wide", wing=1, rot=-320, rot_c=(23, 23)),
        ]
        heavy = [
            dict(legs=(0, 0, 0, 0), eye="wide", fan=0.35, chest=1, hx=-1, hy=1, snood=-1),
            dict(legs=(-5, 5, 0, 0), eye="angry", fan=0.7, chest=1, hx=-2, hy=2, ruffle=1, snood=1),
            dict(legs=(-5, 5, 0, 0), eye="angry", fan=1.0, chest=2, hx=-2, hy=2, ruffle=1, snood=-2, mouth=True),
            dict(legs=(5, -5, 0, 0), eye="angry", fan=1.0, chest=2, hx=-2, hy=2, ruffle=2, snood=2, mouth=True),
            dict(legs=(0, 0, 0, 0), eye="open", fan=0.4, chest=0, snood=1),
        ]
        heavy_air = [
            dict(legs=(40, 30, 0, 0), eye="wide", wing=1, by=-1, fan=0.4),
            dict(legs=(-165, -145, 0, 0), eye="wide", wing=0, flat=True, mouth=True, hx=1, hy=5, snood=3),
            dict(legs=(-175, -140, 0, 0), eye="wide", wing=1, flat=True, mouth=True, hx=1, hy=5, snood=-1),
            dict(legs=(10, 0, 0, 0), eye="wide", wing=0, fan=0.2),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


ALL = [Goose, Llama, Turkey]
