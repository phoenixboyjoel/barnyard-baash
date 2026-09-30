"""Two more animals (2026-09-29, the even 20): Fox (Roxy) and Raccoon (Ringo).

Same conventions as animals.py and animals_e.py: 48x40 cell, facing right, the
lowest fill row is y=35 (ink outline on 36), one closed ink outline, one light
from above (Canvas.resolve), a pure magenta scarf. Heads are placed only by
bx/by/hx/hy and the head variant, so hat_point() lands on the drawn head.

Both are kept deliberately simple, per Joel's "cleaner, not more detailed":
four materials each, flat fills, one identifying feature drawn big (the fox's
tall ears, low bushy tail and dark stockings; the raccoon's bandit mask and
ringed tail). Every colour of every material is distinct, and no skin
overrides more than four materials (12 of the shader's 22 slots).

The mask helpers are copied from animals_e.py on purpose (no cross-module
private imports).
"""

from __future__ import annotations

import math

import numpy as np

from .animals import INK, WHITE, Animal, H, W
from .pixel import Canvas, leg_end

_YY, _XX = np.mgrid[0:H, 0:W]
_XX = _XX.astype(float)
_YY = _YY.astype(float)


# ---------------------------------------------------------------- mask helpers
def _seg(x0, y0, x1, y1, r0, r1=None) -> np.ndarray:
    """Capsule from (x0, y0) to (x1, y1); radius tapers from r0 to r1. Pixel centres are integers."""
    r1 = r0 if r1 is None else r1
    dx, dy = x1 - x0, y1 - y0
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        t = np.zeros_like(_XX)
    else:
        t = np.clip(((_XX - x0) * dx + (_YY - y0) * dy) / l2, 0.0, 1.0)
    d = np.hypot(_XX - (x0 + t * dx), _YY - (y0 + t * dy))
    return d <= r0 + (r1 - r0) * t + 1e-6


def _ell(cx, cy, rx, ry) -> np.ndarray:
    return ((_XX - cx) / rx) ** 2 + ((_YY - cy) / ry) ** 2 <= 1.0 + 1e-6


def _px(pts) -> np.ndarray:
    m = np.zeros((H, W), dtype=bool)
    for x, y in pts:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            m[y, x] = True
    return m


def _inner(m: np.ndarray, top: int = 1, bottom: int = 1) -> np.ndarray:
    """m minus the rows Canvas.put() shades (top highlight, bottom shadow)."""
    out = m.copy()
    for _ in range(top):
        up = np.zeros_like(out)
        up[1:, :] = out[:-1, :]
        out &= up
    for _ in range(bottom):
        dn = np.zeros_like(out)
        dn[:-1, :] = out[1:, :]
        out &= dn
    return out


def _overlay(cv: Canvas, region: np.ndarray, part: np.ndarray, mat, top: int = 1, bottom: int = 1):
    """Recolour region-of-part with mat, copying the shading the part itself got."""
    m = region & part
    cv.px[m] = mat.base
    if top:
        cv.px[m & ~_inner(part, top, 0)] = mat.hi
    if bottom:
        cv.px[m & ~_inner(part, 0, bottom)] = mat.sh
    cv.retag(m, mat, top, bottom)


def _up(deg: float) -> tuple[float, float]:
    """Unit vector: 0 = straight up, positive leans forward (+x), negative leans back."""
    a = math.radians(deg)
    return math.sin(a), -math.cos(a)


def _tri(base: tuple[float, float], deg: float, ln: float, half: float) -> np.ndarray:
    """A pointed ear: base centre, direction (0 = up), length and half base width."""
    d = _up(deg)
    n = (-d[1], d[0])
    tip = (base[0] + d[0] * ln, base[1] + d[1] * ln)
    b0 = (base[0] - n[0] * half, base[1] - n[1] * half)
    b1 = (base[0] + n[0] * half, base[1] + n[1] * half)
    return Canvas(W, H).poly([b0, tip, b1]) | _seg(base[0], base[1], tip[0] - d[0] * 0.6, tip[1] - d[1] * 0.6, 0.7)


def _chain_mask(pts, radii) -> np.ndarray:
    m = np.zeros((H, W), dtype=bool)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        m |= _seg(a[0], a[1], b[0], b[1], radii[i], radii[i + 1])
    return m


def _walk(base, angs, lens):
    pts = [base]
    for a, ln in zip(angs, lens):
        dx, dy = _up(a)
        pts.append((pts[-1][0] + dx * ln, pts[-1][1] + dy * ln))
    return pts


class _Base(Animal):
    def head_origin(self, p: dict) -> tuple[float, float]:
        sx, sy = self.HEAD_SHIFTS.get(p.get("head", "normal"), (0, 0))
        return p.get("bx", 0) + p.get("hx", 0) + sx, p.get("by", 0) + p.get("hy", 0) + sy

    def _limb(self, cv, hx, hy, a, L, mat, r=1.0, dark=None, floor=34.0):
        """A leg from the hip (hx, hy) at angle a (0 = down, + forward), paw at the
        end, the last `dark` px in the dark material (stockings, paws). Paws stop
        at the ground."""
        L = max(1.0, L)
        ca = math.cos(math.radians(a))
        if ca > 0.05 and hy < floor:
            L = max(1.0, min(L, (floor - hy) / ca))
        fx, fy = leg_end(hx, hy, L, a)
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        leg = _seg(hx, hy, fx, fy, r)
        paw = _ell(fx + 0.6 * c, fy - 0.6 * s, r + 0.5, r + 0.1)
        m = leg | paw
        cv.put(m, self.m[mat], shade_top=0, shade_bottom=1)
        if dark:
            proj = (_XX - hx) * s + (_YY - hy) * c
            sock = m & (proj >= L - dark[1])
            if mat == "far":
                cv.put_flat(sock, self.m[dark[0]].sh)
            else:
                _overlay(cv, sock, m, self.m[dark[0]], 0, 1)
        return fx, fy


# =========================================================================== FOX
class Fox(_Base):
    """ROXY. Henhouse raider. Slips right through you.

    Material roles (four, so every skin fits easily):
      fur    body, head, near legs, near ear, tail
      far    far legs, far ear
      chest  white bib, cheeks and jaw, tail tip
      sock   dark stockings, ear tips, nose
      top    shoulders and upper chest. Every look but one paints it the fur
             colour (the shader maps it there); the Keytar Queen look makes
             it a red crop top. Its own default is one step off the fur so
             the shader can tell the two apart.
    Extra pose keys: ears (deg, negative pins them back), stretch (dash length),
    slink (body low to the ground), bite (jaws open), smirk (sly grin), lift
    (tail raised, deg)."""

    key = "fox"
    HEAD_SHIFTS = {"down": (2, 4), "up": (-1, -3), "fwd": (2, 1)}
    HAT = (33, 13)
    materials = {
        "fur": "#dc6a2b", "far": "#ab4b1f", "chest": "#f5ecdb", "sock": "#4d3036", "top": "#dd6b2c",
    }
    skins = [
        ("RED FOX", {"top": "#dc6a2b"}),
        ("ARCTIC", {"fur": "#eeeeea", "far": "#cfccc6", "chest": "#fbfaf5", "sock": "#9a96a2", "top": "#eeeeea"}),
        ("SILVER", {"fur": "#4a4552", "far": "#36323d", "chest": "#ece9e4", "sock": "#25212a", "top": "#4a4552"}),
        ("FENNEC", {"fur": "#e9c68e", "far": "#c9a46c", "chest": "#fbf3e1", "sock": "#b98a5a", "top": "#e9c68e"}),
        ("TWILIGHT", {"fur": "#7a62b8", "far": "#5b4890", "chest": "#f2e8ff", "sock": "#2e2448", "top": "#7a62b8"}),
        # Joel's ask (2026-09-30): a Roxanne Wolf inspired costume. Glam rock
        # wolf colours: grey fur, silver muzzle, chest and tail tip, purple
        # leg warmers (and lips on the nose), red crop top; the rocker mane
        # (silver hair, green bangs) goes on with it.
        ("KEYTAR QUEEN", {"fur": "#8e8c99", "far": "#6c6a78", "chest": "#dfe2ea", "sock": "#7b3fa8", "top": "#d8323a"}),
    ]
    # a look that puts a hat on when picked (and takes it off when changed)
    skin_hats = {"KEYTAR QUEEN": "rocker_mane"}

    def _tail(self, bx, by, t, s=0.0, slink=0.0):
        base = (15.8 + bx - s, 23.2 + by + slink * 0.5)
        angs = [-114 + t * 0.3, -96 + t * 0.6, -80 + t]
        pts = _walk(base, angs, [3.0, 3.4, 3.1])
        radii = [1.6, 2.6, 3.0, 2.3]
        m = _chain_mask(pts, radii)
        ex, ey = pts[-1]
        px, py = pts[-2]
        m |= _ell(ex, ey, radii[-1] + 0.4, radii[-1] + 0.4)
        dx, dy = ex - px, ey - py
        tip = (((_XX - px) * dx + (_YY - py) * dy) / max(dx * dx + dy * dy, 1e-6)) > 0.5
        return m, tip & m

    def _eye(self, cv, x, y, kind):
        x, y = int(round(x)), int(round(y))
        if kind == "open":  # sly: a heavy lid over a white eye, pupil to the front
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
            cv.put_flat(_px([(x - 1, y), (x - 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x, y + 1)]), INK)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x, y + 1)]), INK)
            cv.put_flat(_px([(x - 2, y - 1), (x - 1, y - 1), (x, y - 1), (x + 1, y)]), INK)
        elif kind == "closed":  # smug ^
            cv.put_flat(_px([(x - 1, y + 1), (x, y), (x + 1, y + 1)]), INK)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x, y + 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p, ox, oy):
        ears = p.get("ears", 0.0)
        bite = bool(p.get("bite") or p.get("mouth"))
        fur, chest, sock = self.m["fur"], self.m["chest"], self.m["sock"]
        far_ear = _tri((31.0 + ox, 14.2 + oy), -14 + ears, 5.4, 2.0)
        cv.put(far_ear, self.m["far"], shade_top=1, shade_bottom=0)
        _overlay(cv, _ell(*self._tip(31.0 + ox, 14.2 + oy, -14 + ears, 5.4), 1.9, 1.9), far_ear, sock, 1, 0)
        if bite:
            jaw = _seg(35.5 + ox, 21.2 + oy, 41.2 + ox, 22.0 + oy, 1.2)
            cv.put(jaw, chest, shade_top=0, shade_bottom=1)
            maw = Canvas(W, H).poly([(35.5 + ox, 19.4 + oy), (43.5 + ox, 19.0 + oy), (42.0 + ox, 21.0 + oy), (36 + ox, 21.0 + oy)])
            cv.put_flat(maw, INK)
        skull = _ell(33.4 + ox, 16.9 + oy, 4.6, 4.0)
        if bite:
            snout = _seg(36.5 + ox, 17.9 + oy, 42.8 + ox, 18.3 + oy, 2.2, 0.9)
        else:
            snout = _seg(36.5 + ox, 18.4 + oy, 42.6 + ox, 19.5 + oy, 2.6, 1.0)
        head = skull | snout
        cv.put(head, fur, shade_top=1, shade_bottom=1)
        # white cheek and jaw: the lower face, sloping up toward the nose
        low = (_YY >= 18.9 + oy - (_XX - (34.0 + ox)) * 0.12) & (_XX >= 30.5 + ox)
        _overlay(cv, low, head, chest, 1, 1)
        nose = _ell(43.0 + ox, 18.9 + oy, 1.1, 1.0) if not bite else _ell(43.1 + ox, 17.9 + oy, 1.1, 1.0)
        cv.put(nose, sock, shade_top=1, shade_bottom=0)
        if bite:
            cv.put_flat(_px([(41 + ox, 19 + oy), (38 + ox, 21 + oy)]), WHITE)
        elif p.get("smirk"):
            cv.put_flat(_px([(37 + ox, 20 + oy), (38 + ox, 21 + oy), (39 + ox, 21 + oy), (40 + ox, 21 + oy)]), INK)
        else:
            cv.put_flat(_px([(38 + ox, 21 + oy), (39 + ox, 21 + oy), (40 + ox, 21 + oy)]), INK)
        self._eye(cv, 36 + ox, 16 + oy, p.get("eye", "open"))
        near_ear = _tri((34.8 + ox, 13.4 + oy), 8 + ears, 6.0, 2.2)
        cv.put(near_ear, fur, shade_top=1, shade_bottom=0)
        _overlay(cv, _ell(*self._tip(34.8 + ox, 13.4 + oy, 8 + ears, 6.0), 2.0, 2.0), near_ear, sock, 1, 0)

    @staticmethod
    def _tip(x, y, deg, ln):
        d = _up(deg)
        return x + d[0] * ln, y + d[1] * ln

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        s = p.get("stretch", 0)
        slink = p.get("slink", 0)
        sq = max(0, by)
        ox, oy = self.head_origin(p)
        L = 6.4 + ext - sq
        hip_r = (17.0 + bx - s, 27.6 + by)
        hip_f = (26.5 + bx + s * 0.5, 27.6 + by)
        tail, tip = self._tail(bx, by, p.get("tail", 0), s, slink)
        cv.put(tail, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, tip, tail, self.m["chest"], 1, 1)
        dark = ("sock", 2.4)
        self._limb(cv, hip_r[0] + 2.5, hip_r[1], bf, L, "far", dark=dark)
        self._limb(cv, hip_f[0] + 2.5, hip_f[1], ff, L, "far", dark=dark)
        # slim body, deep chest, neck up to the head
        rc = (19.0 + bx - s, 24.4 + by)
        fc = (26.2 + bx + s * 0.5, 24.0 + by)
        neck_to = (31.8 + ox, 18.2 + oy)
        body = _seg(rc[0], rc[1], fc[0], fc[1], 4.3)
        body |= _ell(fc[0] + 1.0, fc[1] + 0.9, 3.5, 4.3)
        body |= _seg(fc[0] + 1.2, fc[1] - 1.2, neck_to[0], neck_to[1], 2.8)
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        # shoulders and upper chest: the top material (a crop top on one look)
        mid_x = (rc[0] + fc[0]) * 0.5 - 2.0
        top = body & (_XX >= mid_x) & (_XX <= fc[0] + 4.0) & (_YY <= fc[1] + 2.5)
        _overlay(cv, top, body, self.m["top"], 1, 1)
        _overlay(cv, _ell(fc[0] + 3.0, fc[1] + 3.4, 2.6, 3.0), body, self.m["chest"], 1, 2)
        self._limb(cv, hip_r[0], hip_r[1] + 0.5, bl, L, "fur", dark=dark)
        self._limb(cv, hip_f[0], hip_f[1] + 0.5, fl, L, "fur", dark=dark)
        # scarf at the base of the neck
        x0 = int(round(fc[0] + 2.0 - max(0, oy - by - 2) * 0.5))
        y0 = int(round(fc[1] - 4.5 + max(0, oy - by) * 0.4))
        self.scarf(cv, x0, y0, x0 + 2, max(int(round(fc[1] + 1)), y0 + 4), knot=(x0, y0 + 3), flap=1 if p.get("run") else 0)
        self._head(cv, p, ox, oy)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle = [dict(f) for f in out["idle"][0]]
        for i, f in enumerate(idle):
            f["ears"] = (0, 0, -4, -4, 0, 3)[i]
            f["tail"] = (0, 4, 8, 4, 0, -4)[i]
            if i in (2, 3):
                f["smirk"] = True
        out["idle"] = (idle, 5, True)
        run = []
        for i in range(6):
            fl, ff, bl, bf = self.run_legs(i)
            run.append(dict(legs=(fl, ff, bl, bf), by=-1 if i in (1, 4) else 0, hy=0 if i % 3 else 1, tail=-8 + (i % 2) * 6,
                            ears=-22, stretch=1 if i in (1, 4) else 0, run=True))
        out["run"] = (run, 13, True)
        for f in out["jump"][0]:
            f["ears"] = -25
        for f in out["fall"][0]:
            f["ears"] = 12
        out["hurt"][0][0]["ears"] = -40
        for f in out["tumble"][0]:
            f["ears"] = -40
        for f in out["dizzy"][0]:
            f["ears"] = -30
        for i, f in enumerate(out["dance"][0]):
            f["ears"] = (-15, 0, -15, 0)[i]
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, 0, -10, 0), bx=-1, hx=-1, eye="angry", ears=-10, tail=10),
            dict(legs=(35, 15, -20, -10), bx=1, head="fwd", bite=True, eye="angry", ears=-30, tail=20),
            dict(legs=(10, 5, -5, 0), hx=1, eye="angry", ears=-10),
        ]
        light_air = [
            dict(legs=(60, 50, -60, -50), legs_extra=-1, eye="angry", ears=-40, rot=-40, rot_c=(24, 24)),
            dict(legs=(80, 70, -80, -70), legs_extra=-1, eye="closed", ears=-40, tail=30, rot=-165, rot_c=(24, 24)),
            dict(legs=(60, 50, -60, -50), legs_extra=-1, eye="angry", ears=-40, rot=-290, rot_c=(24, 24)),
        ]
        crouch = dict(legs=(35, 25, -35, -25), legs_extra=0, by=2, slink=1, head="down", hx=-1, eye="open", smirk=True,
                      ears=-45, tail=-6)
        dash = dict(legs_extra=1, stretch=2, by=2, slink=1, head="fwd", hy=0, eye="open", smirk=True, ears=-60, run=True)
        kick = dict(legs=(12, 6, -98, -82), legs_extra=2, head="down", hy=-1, eye="closed", smirk=True, ears=-30, tail=30,
                    rot=9, rot_c=(30, 35))
        heavy = [
            crouch,
            dict(dash, legs=(55, 38, -55, -38), tail=-14),
            dict(dash, legs=(25, 50, -25, -50), tail=-10),
            kick,
        ]
        heavy_air = [
            dict(legs=(50, 40, -50, -40), legs_extra=-1, by=-1, eye="open", smirk=True, ears=-45, tail=-4),
            dict(dash, by=-1, legs=(70, 55, -70, -55), tail=-14),
            dict(dash, by=-1, legs=(50, 65, -50, -65), tail=-10),
            dict(kick, legs=(40, 30, -100, -86), rot=10, rot_c=(26, 28)),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 14, False, 1, 1),
            "heavy": (heavy, 12, False, 1, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== RACCOON
class Raccoon(_Base):
    """RINGO. Masked bandit. Your stuff is his stuff now.

    Material roles (four):
      fur    body, head, near legs, tail     far    far legs, far ear
      mask   bandit mask, tail rings, paws, nose
      pale   brow, muzzle, ear rims
    Extra pose keys: reach (near front arm swung from the shoulder, deg, 0 =
    down, 90 = straight ahead), arm_extra (longer arm), clutch (both hands held
    to the chest), rise_f (front end lifted, px), grin, ears (deg)."""

    key = "raccoon"
    HEAD_SHIFTS = {"down": (2, 3), "up": (-1, -3), "fwd": (2, 1)}
    HAT = (33, 16)
    materials = {
        "fur": "#8f877e", "far": "#6e6760", "mask": "#322c34", "pale": "#eee7da",
    }
    skins = [
        ("BANDIT", {}),
        ("MIDNIGHT", {"fur": "#4c4756", "far": "#3a3643", "mask": "#1f1b25", "pale": "#c9c2d2"}),
        ("RUSTY", {"fur": "#b0643a", "far": "#8a4a28", "mask": "#3c2428", "pale": "#f4e4cc"}),
        ("ALBINO", {"fur": "#efebe4", "far": "#d0cbc2", "mask": "#c8b6b8", "pale": "#fbf9f4"}),
        ("GOLD DIGGER", {"fur": "#d2a45a", "far": "#ad8240", "mask": "#5a3c24", "pale": "#fbf0d8"}),
    ]

    def _tail(self, bx, by, t, rise=0.0):
        base = (14.2 + bx, 24.6 + by - rise * 0.6)
        angs = [-114 + t * 0.2, -94 + t * 0.4, -72 + t * 0.7, -50 + t]
        lens = [2.6, 2.8, 2.6, 2.2]
        pts = _walk(base, angs, lens)
        radii = [1.8, 2.3, 2.6, 2.5, 2.0]
        m = _chain_mask(pts, radii)
        m |= _ell(pts[-1][0], pts[-1][1], 2.2, 2.2)
        rings = np.zeros_like(m)
        for i in (1, 2, 3):
            a, b = pts[i], pts[i + 1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1.0
            proj = ((_XX - a[0]) * dx + (_YY - a[1]) * dy) / ln
            rings |= np.abs(proj - ln * 0.55) < 0.75
        ex, ey = pts[-1]
        px, py = pts[-2]
        dx, dy = ex - px, ey - py
        tip = (((_XX - px) * dx + (_YY - py) * dy) / max(dx * dx + dy * dy, 1e-6)) > 1.05
        return m, (rings | tip) & m

    def _eye(self, cv, x, y, kind):
        """The eye sits in the dark mask, so it is always white with a pupil."""
        x, y = int(round(x)), int(round(y))
        if kind in ("open", "angry"):
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y)]), WHITE)
            cv.put_flat(_px([(x, y)]), INK)
            if kind == "angry":
                cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), self.m["mask"].base)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x, y), (x + 1, y)]), WHITE)
            cv.put_flat(_px([(x, y), (x, y - 1)]), INK)
        elif kind == "closed":
            cv.put_flat(_px([(x - 1, y), (x, y - 1), (x + 1, y)]), self.m["pale"].base)
        elif kind == "x":
            cv.put_flat(_px([(x - 1, y - 1), (x + 1, y - 1), (x, y), (x - 1, y + 1), (x + 1, y + 1)]), WHITE)
        elif kind == "swirl":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x + 1, y), (x + 1, y + 1), (x, y + 1), (x - 1, y + 1), (x - 1, y)]), WHITE)
            cv.put_flat(_px([(x, y)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p, ox, oy):
        fur, pale, mask = self.m["fur"], self.m["pale"], self.m["mask"]
        ears = p.get("ears", 0.0)
        ed = _up(-10 + ears)
        cv.put(_ell(30.2 + ox + ed[0], 16.4 + oy + ed[1], 1.8, 2.0), self.m["far"], shade_top=1, shade_bottom=0)
        mouth = bool(p.get("mouth") or p.get("grin"))
        skull = _ell(33.2 + ox, 20.2 + oy, 4.7, 4.1)
        snout = _seg(36.0 + ox, 21.2 + oy, 40.6 + ox, 22.4 + oy, 2.4, 1.3)
        head = skull | snout
        cv.put(head, fur, shade_top=1, shade_bottom=1)
        # pale muzzle and cheek, a pale brow, then the bandit mask between them
        _overlay(cv, ((_XX >= 36.6 + ox) & (_YY >= 20.0 + oy)) | ((_YY >= 22.4 + oy) & (_XX >= 30.5 + ox)), head, pale, 1, 1)
        _overlay(cv, _seg(31.0 + ox, 17.6 + oy, 37.2 + ox, 18.4 + oy, 0.7), head, pale, 1, 1)
        band = _seg(29.2 + ox, 20.0 + oy, 37.6 + ox, 20.4 + oy, 1.35)
        _overlay(cv, band, head, mask, 1, 1)
        cv.put(_ell(41.0 + ox, 21.7 + oy, 1.1, 1.0), mask, shade_top=1, shade_bottom=0)
        if mouth:
            cv.put_flat(_px([(37 + ox, 24 + oy), (38 + ox, 24 + oy), (39 + ox, 23 + oy)]), INK)
            if p.get("grin"):
                cv.put_flat(_px([(38 + ox, 23 + oy)]), WHITE)
        else:
            cv.put_flat(_px([(37 + ox, 23 + oy), (38 + ox, 24 + oy), (39 + ox, 24 + oy)]), INK)
        self._eye(cv, 35 + ox, 20 + oy, p.get("eye", "open"))
        # near ear: round, pale rim on top
        near = _ell(32.3 + ox + ed[0] * 1.2, 16.0 + oy + ed[1] * 1.2, 1.9, 2.1)
        cv.put(near, fur, shade_top=1, shade_bottom=0)
        _overlay(cv, near & ~_inner(near, 1, 0), near, pale, 1, 0)

    def _arm(self, cv, sx, sy, a, L, mat):
        return self._limb(cv, sx, sy, a, L, mat, r=1.2, dark=("mask", 1.8), floor=40.0)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        rf = p.get("rise_f", 0)
        sq = max(0, by)
        ox, oy = self.head_origin(p)
        L = 4.2 + ext - sq
        hip_r = (16.0 + bx, 29.8 + by)
        hip_f = (26.2 + bx, 30.0 + by - rf)
        reach = p.get("reach")
        clutch = p.get("clutch")
        tail, rings = self._tail(bx, by, p.get("tail", 0), rf)
        cv.put(tail, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, rings, tail, self.m["mask"], 1, 1)
        dark = ("mask", 1.8)
        self._limb(cv, hip_r[0] + 2.2, hip_r[1], bf, L, "far", r=1.2, dark=dark)
        if clutch:
            self._arm(cv, hip_f[0] + 3.0, hip_f[1] - 4.0, 150, 3.0, "far")
        else:
            self._limb(cv, hip_f[0] + 2.2, hip_f[1], ff, L + rf, "far", r=1.2, dark=dark)
        # a hunched, round body: high rump, lower chest, short neck
        rump = _ell(19.8 + bx, 25.2 + by - rf * 0.3, 6.8, 6.0)
        front = _ell(26.4 + bx, 27.8 + by - rf * 0.8, 4.4, 3.8)
        neck = _seg(27.0 + bx, 26.0 + by - rf, 31.0 + ox, 22.6 + oy, 3.2)
        body = rump | front | neck
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        self._limb(cv, hip_r[0], hip_r[1] + 0.5, bl, L, "fur", r=1.2, dark=dark)
        if reach is None and not clutch:
            self._limb(cv, hip_f[0], hip_f[1] + 0.5, fl, L + rf, "fur", r=1.2, dark=dark)
        sx = int(round(27.6 + bx + (ox - bx) * 0.3))
        sy = int(round(22.8 + by - rf * 0.8 + max(0, oy - by) * 0.4))
        self.scarf(cv, sx, sy, sx + 2, sy + 5, knot=(sx, sy + 3), flap=1 if p.get("run") else 0)
        self._head(cv, p, ox, oy)
        if clutch:
            self._arm(cv, 27.5 + bx, 27.0 + by - rf, 140, 3.4, "fur")
        elif reach is not None:
            # swipes: the paw comes up in front of the face
            self._arm(cv, 28.5 + bx, 26.0 + by - rf, reach, 6.5 + p.get("arm_extra", 0), "fur")

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle = [dict(f) for f in out["idle"][0]]
        for i, f in enumerate(idle):
            f["tail"] = (0, 4, 8, 4, 0, -4)[i]
            if i in (1, 2):
                f["clutch"] = True
                f["grin"] = True
        out["idle"] = (idle, 5, True)
        for f in out["jump"][0]:
            f["ears"] = -20
        for i, f in enumerate(out["dance"][0]):
            f["clutch"] = i % 2 == 0
            f["grin"] = True
        out["wall"] = ([dict(legs=(-60, -50, -60, -50), eye="angry", head="up", rot=-70, rot_c=(24, 26), dx=-4)], 1, False)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, 0, -10, 0), bx=-1, reach=160, arm_extra=0, eye="angry"),
            dict(legs=(25, 10, -20, -10), bx=1, reach=92, arm_extra=4, head="fwd", eye="angry", mouth=True),
            dict(legs=(10, 5, -5, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(60, 50, -60, -50), legs_extra=-1, eye="angry", rot=-40, rot_c=(24, 25)),
            dict(legs=(80, 70, -80, -70), legs_extra=-1, eye="closed", tail=30, rot=-165, rot_c=(24, 25)),
            dict(legs=(60, 50, -60, -50), legs_extra=-1, eye="angry", rot=-290, rot_c=(24, 25)),
        ]
        heavy = [
            dict(legs=(10, 5, -10, -5), rise_f=2, bx=-1, reach=165, arm_extra=0, head="up", eye="angry", grin=True, tail=20),
            dict(legs=(5, 0, -15, -10), rise_f=3, bx=-2, reach=172, arm_extra=1, head="up", eye="angry", grin=True, tail=26),
            dict(legs=(45, 25, -35, -20), bx=2, reach=94, arm_extra=6, head="fwd", eye="wide", mouth=True, tail=-10),
            dict(legs=(40, 20, -30, -15), bx=2, reach=86, arm_extra=6, head="fwd", eye="angry", mouth=True, tail=-10),
            dict(legs=(5, 0, -5, 0), clutch=True, grin=True, eye="closed", tail=10),
        ]
        heavy_air = [
            dict(legs=(40, 30, -40, -30), legs_extra=-1, by=-1, reach=170, arm_extra=1, eye="angry", grin=True),
            dict(legs=(55, 45, -50, -40), legs_extra=-1, bx=1, reach=74, arm_extra=6, head="down", eye="wide", mouth=True),
            dict(legs=(55, 45, -50, -40), legs_extra=-1, bx=1, reach=54, arm_extra=6, head="down", eye="angry", mouth=True),
            dict(legs=(30, 20, -30, -20), clutch=True, grin=True, eye="closed"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


ALL = [Fox, Raccoon]
