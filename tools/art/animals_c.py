"""Three more animals: Bunny (Pom Pom), Frog (Ribbert) and Cat (Mr. Whiskers).

Same conventions as animals.py: 48x40 cell, facing right, feet on y=35, a 1-px
ink outline, top highlight and bottom shadow. Heads are placed only by
bx/by/hx/hy and the head variant, so hat_point() always lands on the drawn head.
Grounded legs shorten when the body squats (by > 0) so feet stay on y=35.

Skin notes. The in-engine palette swap (fighter.gdshader) has 24 slots (22 for
skins, 2 for the scarf) and matches colours exactly, first match wins. These
animals were first written for a 14-slot, 5-unit-tolerance shader, which is why
"pattern" materials sit a few units off their base instead of sharing it.
Keep that: two materials on one colour can't be recoloured separately.
Run tools/check_sprites.py after any change.
"""

from __future__ import annotations

import math

import numpy as np

from .animals import GROUND, INK, WHITE, Animal, H, W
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


def _chain(pts, r0, r1=None) -> np.ndarray:
    r1 = r0 if r1 is None else r1
    lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = max(sum(lens), 1e-6)
    m = np.zeros((H, W), dtype=bool)
    acc = 0.0
    for (a, b), ln in zip(zip(pts, pts[1:]), lens):
        ra = r0 + (r1 - r0) * acc / total
        acc += ln
        rb = r0 + (r1 - r0) * acc / total
        m |= _seg(a[0], a[1], b[0], b[1], ra, rb)
    return m


def _ell(cx, cy, rx, ry) -> np.ndarray:
    return ((_XX - cx) / rx) ** 2 + ((_YY - cy) / ry) ** 2 <= 1.0 + 1e-6


def _px(pts) -> np.ndarray:
    m = np.zeros((H, W), dtype=bool)
    for x, y in pts:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            m[y, x] = True
    return m


def _poly(cv: Canvas, pts, ox=0.0, oy=0.0) -> np.ndarray:
    return cv.poly([(x + ox, y + oy) for x, y in pts])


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


def _ring(m: np.ndarray) -> np.ndarray:
    return Canvas.dilate(m) & ~m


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


def _up_half(k, deg) -> np.ndarray:
    """Pixels on the far side of the line through k perpendicular to direction deg (where a bent tip lies)."""
    dx, dy = _up(deg)
    return ((_XX - k[0]) * dx + (_YY - k[1]) * dy) > 0.5


def _lerp(a, b, t):
    return a + (b - a) * t


class _Base(Animal):
    def head_origin(self, p: dict) -> tuple[float, float]:
        sx, sy = self.HEAD_SHIFTS.get(p.get("head", "normal"), (0, 0))
        return p.get("bx", 0) + p.get("hx", 0) + sx, p.get("by", 0) + p.get("hy", 0) + sy


# =========================================================================== BUNNY
class Bunny(_Base):
    """POM POM. Tiny, fluffy, and absolutely feral.

    Extra pose keys: ears (deg, negative sweeps back; they also sweep back on
    their own when the cell top is near), ear_wig, nose (twitch), stretch (the
    uppercut), arm_extra (front paw length), dirt (1-2 digging, 3-4 bursting
    out), burrow (1-2: underground, only the ear tips show)."""

    key = "bunny"
    HEAD_SHIFTS = {"down": (2, 4), "up": (-1, -3), "fwd": (3, 1)}
    HAT = (29, 13)
    materials = {
        "fur": "#f2ede4", "far": "#cfc6bb", "pattern": "#e9e4dc", "tail": "#fdfbf6",
        "earin": "#f5a3b4", "nose": "#ea6f8c", "eyec": "#3a2331", "dirt": "#8e5c34",
    }
    skins = [
        ("SNOWBALL", {}),
        ("CHOCOLATE", {"fur": "#7c4e33", "far": "#5f3a26", "pattern": "#86573a"}),
        ("LOP GREY", {"fur": "#9c9aa8", "far": "#797786", "pattern": "#a4a2b0"}),
        ("DUTCH", {"fur": "#34303c", "far": "#25212c", "pattern": "#f4f0e8"}),
        ("CARROT", {"fur": "#f08a30", "far": "#c86a20", "pattern": "#f4a45a"}),
    ]

    # ---------------------------------------------------------------- parts
    @staticmethod
    def _foot_phi(a: float) -> float:
        """Foot direction (0 = toes forward, 90 = toes down, 180 = toes back) for a leg angle."""
        if a >= 0:
            return -0.35 * a
        if a >= -30:
            return -3.0 * a
        return min(180.0, 90.0 + (-a - 30.0) * 1.5)

    def _hind(self, cv, hx, hy, a, L, mat, toe=None, part="all", floor=35.4):
        """Big back foot hanging off a short hock. part = "leg", "foot" or "all".
        The foot flattens against `floor` instead of poking through it."""
        ca = math.cos(math.radians(a))
        if ca > 0.05:
            L = max(0.5, min(L, (floor - 1.4 - hy) / ca))
        kx, ky = leg_end(hx, hy, L, a)
        phi_d = self._foot_phi(a)
        for _ in range(40):
            s = math.sin(math.radians(phi_d))
            if max(ky + s * 6.5, ky - s * 1.5) + 1.2 <= floor:
                break
            phi_d += -5 if phi_d < 90 else 5
        phi = math.radians(phi_d)
        c, s = math.cos(phi), math.sin(phi)
        if part in ("leg", "all") and (abs(a) > 15 or L > 4):
            cv.put(_seg(hx, hy, kx, ky, 2.0, 1.4), self.m[mat], shade_top=1, shade_bottom=1)
        if part in ("foot", "all"):
            foot = _seg(kx - c * 1.5, ky - s * 1.5, kx + c * 6.5, ky + s * 6.5, 1.3, 1.1)
            cv.put(foot, self.m[mat], shade_top=1, shade_bottom=1)
            if toe:
                _overlay(cv, _seg(kx + c * 3.8, ky + s * 3.8, kx + c * 6.5, ky + s * 6.5, 1.6), foot, self.m[toe])

    def _front(self, cv, sx, sy, a, L, mat):
        fx, fy = leg_end(sx, sy, L, a)
        cv.put(_seg(sx, sy, fx, fy, 1.0), self.m[mat], shade_top=0, shade_bottom=1)

    @staticmethod
    def _ear_masks(ox, oy, theta, wig=0.0):
        # far ear: straight, behind
        fbx, fby = 27.5 + ox, 15.5 + oy
        dx, dy = _up(theta - 12 + wig)
        far = _seg(fbx, fby, fbx + dx * 10, fby + dy * 10, 1.6, 1.8)
        # near ear: tall, and it flops over backwards at the tip
        nbx, nby = 30.5 + ox, 15.5 + oy
        dx, dy = _up(theta + 4 - wig)
        k = (nbx + dx * 7.5, nby + dy * 7.5)
        dx2, dy2 = _up(theta + 4 - wig - 115)
        tip = (k[0] + dx2 * 3.5, k[1] + dy2 * 3.5)
        near = _seg(nbx, nby, k[0], k[1], 1.6, 1.9) | _seg(k[0], k[1], tip[0], tip[1], 1.9, 1.3)
        inner = _seg(nbx + dx * 3 + 0.6, nby + dy * 3, k[0] - dx * 0.5 + 0.6, k[1] - dy * 0.5, 0.6)
        crease = _ring(near) & _seg(k[0], k[1], tip[0], tip[1], 3.5) & _up_half(k, theta + 4 - wig)
        return far, near, inner, crease

    def _ears(self, cv, ox, oy, theta, wig=0.0):
        """Ears sweep back on their own when the cell top is close."""
        while True:
            far, near, inner, crease = self._ear_masks(ox, oy, theta, wig)
            rows = np.where((far | near).any(axis=1))[0]
            if theta <= -85 or not len(rows) or rows.min() >= 2:
                break
            theta -= 5
        cv.put(far, self.m["far"], shade_top=1, shade_bottom=0)
        cv.put(near, self.m["fur"], shade_top=1, shade_bottom=0)
        cv.put_flat(inner & _inner(near, 1, 0), self.m["earin"].base)
        cv.put_flat(crease, INK)

    def _eye(self, cv, x, y, kind):
        e = self.m["eyec"].base
        if kind == "open":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), e)
            cv.put_flat(_px([(x, y - 1)]), WHITE)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 2), (x, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1)]), e)
            cv.put_flat(_px([(x, y - 2), (x - 1, y + 1)]), WHITE)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1)]), e)
            cv.put_flat(_px([(x, y)]), WHITE)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _dirt(self, cv, kind, bx, by):
        d = self.m["dirt"]
        spots = {
            1: [(15, 21, 1), (11, 17, 0), (19, 14, 0), (8, 23, 1), (13, 12, 0), (6, 18, 0), (37, 33, 1), (40, 31, 0)],
            2: [(12, 18, 1), (8, 21, 0), (16, 11, 0), (9, 13, 1), (17, 19, 0), (5, 25, 0), (37, 30, 1), (40, 31, 0)],
            3: [(11, 33, 1), (14, 29, 0), (8, 30, 0), (36, 33, 1), (39, 29, 0), (34, 26, 0), (41, 32, 0)],
            4: [(9, 30, 0), (12, 25, 1), (6, 27, 0), (38, 30, 0), (40, 25, 1), (35, 22, 0), (42, 31, 0)],
        }.get(kind, [])
        for x, y, big in spots:
            if big:
                cv.put(_px([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]), d, shade_top=1, shade_bottom=0)
            else:
                cv.put(_px([(x, y)]), d, shade_top=0, shade_bottom=0)
        if kind in (3, 4):
            # the hole she burst out of
            rim = (_ell(24, 37, 10, 3.6) & (_YY <= GROUND)) & ~_ell(24, 37, 6, 2.6)
            cv.put(rim, d, shade_top=1, shade_bottom=0)

    def _draw_burrow(self, cv, p):
        f = p.get("burrow", 1)
        wig = 9 if f == 1 else -9
        d = self.m["dirt"]
        # ear tips poking out of the mound, wiggling
        for bx0, ang, mat, ln in ((21.5, -14 - wig * 0.6, "far", 6.0), (25.5, 6 + wig, "fur", 7.0)):
            dx, dy = _up(ang)
            tip = (bx0 + dx * ln, 31 + dy * ln)
            ear = _seg(bx0, 31, tip[0], tip[1], 1.5, 1.7)
            cv.put(ear, self.m[mat], shade_top=1, shade_bottom=0)
            if mat == "fur":
                cv.put_flat(_seg(bx0 + dx * 2 + 0.6, 31 + dy * 2, tip[0] - dx * 1.5 + 0.6, tip[1] - dy * 1.5, 0.6) & _inner(ear, 1, 0), self.m["earin"].base)
        mound = _ell(23.5, 35.5, 9, 6.5) & (_YY <= GROUND)
        cv.put(mound, d, shade_top=1, shade_bottom=1)
        cv.put_flat(_px([(19, 32), (26, 31), (23, 34), (29, 33), (17, 34)]), d.sh)
        cv.put_flat(_px([(21, 31), (27, 33), (16, 33)]), d.hi)
        for x, y in ((12, 34), (35, 34), (33, 31) if f == 1 else (36, 32)):
            cv.put(_px([(x, y)]), d, shade_top=0, shade_bottom=0)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        if p.get("burrow"):
            self._draw_burrow(cv, p)
            return
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        st = p.get("stretch", 0)
        sq = max(0, by)  # squat: keep planted feet on the ground
        ox, oy = self.head_origin(p)
        L = 3.5 + ext - sq
        AL = 4 + p.get("arm_extra", 0) - sq
        resting = abs(bl) <= 25 and ext <= 0
        kick = bl > 60
        floor = p.get("floor", 35.4)
        if p.get("dirt"):
            self._dirt(cv, p["dirt"], bx, by)
        # far limbs, then the near leg (behind the body when she sits)
        self._hind(cv, 22 + bx, 30.5 + by, bf, L, "far", floor=floor)
        if ff <= 90:
            self._front(cv, 30.5 + bx, 29.5 + by - st, ff, AL, "far")
        if not kick:
            self._hind(cv, 19 + bx, 30.5 + by, bl, L, "fur", toe="pattern", part="all" if resting else "leg", floor=floor)
        # body + haunch + neck as one fluffy silhouette
        body = _ell(22 + bx, 27 + by - st * 0.5, 7.5 - st * 0.4, 5.5 + st * 0.5)
        haunch = _ell(18 + bx, 29 + by, 5.2, 3.9)
        neck = _seg(25.5 + bx, 26 + by - st, 29.5 + ox, 22 + oy, 3.3)
        sil = body | haunch | neck
        cv.put(sil, self.m["fur"], shade_top=1, shade_bottom=2)
        _overlay(cv, _XX >= 24.5 + bx, sil, self.m["pattern"], 1, 2)
        cv.put_flat(_ring(haunch) & _inner(sil, 2, 2) & (_YY <= 29 + by) & (_XX >= 16 + bx), INK)
        # cotton tail
        tw = math.sin(math.radians(p.get("tail", 0))) * 1.5
        tail = _ell(13.2 + bx - tw, 24.5 + by + abs(tw) * 0.5, 2.7, 2.6) | _ell(12.2 + bx - tw, 25.7 + by, 1.8, 1.8)
        cv.put(tail, self.m["tail"], shade_top=1, shade_bottom=1)
        # near hind foot (in front when kicking) and front paw
        if not resting:
            self._hind(cv, 19 + bx, 30.5 + by, bl, L, "fur", toe="pattern", part="all" if kick else "foot", floor=floor)
        if fl <= 90:
            self._front(cv, 28.5 + bx, 30 + by - st, fl, AL, "pattern")
        # scarf under the big head
        self.scarf(cv, 25 + bx, 23 + by - st, 27 + bx, 28 + by - st, knot=(25 + bx, 26 + by), flap=1 if p.get("run") else 0)
        self._ears(cv, ox, oy, p.get("ears", 0.0), p.get("ear_wig", 0.0))
        # head
        head = _ell(31 + ox, 18.5 + oy, 6.5, 6) | _ell(30 + ox, 21.5 + oy, 5.5, 3.2)
        cv.put(head, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, (_XX >= 35.5 + ox) | (_YY >= 22.5 + oy), head, self.m["pattern"], 1, 1)
        # face
        cv.put_flat(_px([(33 + ox, 21 + oy), (34 + ox, 21 + oy)]), self.m["earin"].base)
        ny = -1 if p.get("nose") else 0
        cv.put_flat(_px([(36 + ox, 18 + oy + ny), (37 + ox, 18 + oy + ny), (37 + ox, 19 + oy + ny)]), self.m["nose"].base)
        if p.get("mouth"):
            cv.put_flat(_px([(35 + ox, 21 + oy), (36 + ox, 21 + oy), (35 + ox, 22 + oy), (36 + ox, 22 + oy), (37 + ox, 21 + oy)]), INK)
            cv.put_flat(_px([(36 + ox, 21 + oy)]), WHITE)
        else:
            cv.put_flat(_px([(36 + ox, 20 + oy), (35 + ox, 21 + oy)]), INK)
        self._eye(cv, 33 + ox, 16 + oy, p.get("eye", "open"))
        # paws raised up in front of the face (uppercut, boxing)
        if ff > 90:
            self._front(cv, 30.5 + bx, 29.5 + by - st, ff, AL, "far")
        if fl > 90:
            self._front(cv, 28.5 + bx, 30 + by - st, fl, AL, "pattern")

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle, fps, loop = out["idle"]
        idle = [dict(f) for f in idle]
        for i, extra in enumerate([{}, {"nose": 1}, {"ear_wig": 4}, {"ear_wig": 4, "nose": 1}, {}, {}]):
            idle[i].update(extra)
        out["idle"] = (idle, fps, loop)
        # run is a hop: squash, push off, fly, tuck, reach, land
        hop = [
            dict(by=1, legs=(0, 0, 0, 0), ears=-6, tail=0, run=True),
            dict(by=-3, legs=(40, 30, -60, -55), ears=-18, tail=20, run=True, rot=-10, rot_c=(22, 30)),
            dict(by=-5, legs=(60, 50, -80, -75), ears=-30, tail=30, run=True, rot=-4, rot_c=(22, 30)),
            dict(by=-6, legs=(-40, -30, 30, 25), ears=-34, tail=10, run=True),
            dict(by=-3, legs=(15, 10, 40, 35), arm_extra=3, ears=-24, tail=0, run=True, rot=10, rot_c=(22, 30)),
            dict(by=0, legs=(10, 5, 20, 15), ears=-12, tail=-10, run=True),
        ]
        out["run"] = (hop, 12, True)
        out["jump"] = ([dict(legs=(60, 50, -65, -60), by=-3, ears=-20, eye="wide", rot=-8, rot_c=(22, 30)),
                        dict(legs=(40, 30, -40, -35), by=-3, ears=-14, tail=10)], 8, False)
        out["fall"] = ([dict(legs=(30, 20, -20, -15), by=-2, ears=12, eye="wide", tail=20),
                        dict(legs=(35, 25, -25, -20), by=-2, ears=18, eye="wide", tail=26)], 6, True)
        out["held"] = ([dict(legs=(40, 30, 20, 15), eye="x", mouth=True, tail=30, flip_v=True),
                        dict(legs=(20, 40, 30, 10), eye="x", mouth=True, tail=10, flip_v=True)], 6, True)
        out["burrow"] = ([dict(burrow=1, hx=-5, hy=15), dict(burrow=2, hx=-5, hy=15)], 8, True)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-30, -20, -70, -60), bx=-1, by=1, eye="angry", ears=-10, head="down"),
            dict(legs=(-40, -30, 92, -10), legs_extra=11, bx=-2, eye="angry", mouth=True, ears=-25, head="up"),
            dict(legs=(20, 10, 30, 10), legs_extra=2, eye="angry", ears=-8),
        ]
        light_air = [
            dict(legs=(60, 50, 40, 30), eye="angry", ears=-30, rot=-30, rot_c=(22, 26), by=-3, bx=1),
            dict(legs=(-40, -30, 5, 0), legs_extra=4, eye="angry", mouth=True, ears=-70, rot=-80, rot_c=(22, 25), by=-4, bx=3, floor=38.4),
            dict(legs=(60, 50, 50, 40), eye="angry", ears=-20, rot=-15, rot_c=(22, 26), by=-3),
        ]
        heavy = [
            dict(legs=(45, -20, -20, -15), head="down", bx=1, eye="angry", ears=-15, dirt=1, rot=10, rot_c=(24, 35)),
            dict(legs=(-20, 45, -25, -20), head="down", bx=1, eye="angry", ears=-20, dirt=2, rot=12, rot_c=(24, 35)),
            dict(legs=(130, 120, -10, -5), arm_extra=3, stretch=3, by=-2, hy=-2, head="up", eye="angry", mouth=True, ears=-35, dirt=3),
            dict(legs=(150, 140, -20, -10), arm_extra=4, stretch=4, by=-4, hy=-2, head="up", eye="closed", mouth=True, ears=-40, dirt=4),
            dict(legs=(10, 5, 5, 5), eye="open", ears=-5),
        ]
        heavy_air = [
            dict(legs=(50, 40, 40, 30), by=-4, eye="angry", ears=-15, rot=-15, rot_c=(22, 28)),
            dict(legs=(130, 120, -25, -22), legs_extra=3, by=-6, eye="angry", mouth=True, ears=10, floor=37.4),
            dict(legs=(140, 130, -22, -20), legs_extra=3, by=-6, eye="closed", mouth=True, ears=14, floor=37.4),
            dict(legs=(10, 5, 5, 5), eye="open", ears=0),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 14, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== FROG
class Frog(_Base):
    """RIBBERT. Sticky, slimy, and weirdly confident.

    Extra pose keys: gape (1 open, 2 BIG MOUTH; mouth=True means 1), throat
    (1-2 puffed pouch). The tongue starts at MOUTH in the neutral pose."""

    key = "frog"
    HEAD_SHIFTS = {"down": (2, 1), "up": (0, -2), "fwd": (2, 0)}
    HAT = (28, 16)
    MOUTH = (36, 29)  # front of the mouth in the neutral pose: where the engine should start the tongue
    materials = {
        "skin": "#6cc04c", "far": "#4c963a", "belly": "#e2eeac", "spot": "#5aa840",
        "pouch": "#f6eec0", "maw": "#8a2440", "tongue": "#ff7aa8",
    }
    skins = [
        ("POND GREEN", {}),
        ("POISON DART", {"skin": "#2f7fe8", "far": "#1f58b4", "belly": "#8ec2f6", "spot": "#1c1a2a"}),
        ("GOLDEN", {"skin": "#f2c230", "far": "#c8961c", "belly": "#faeaa6", "spot": "#e2ae24"}),
        ("TOMATO", {"skin": "#e64a3a", "far": "#b0322a", "belly": "#f8caa4", "spot": "#cc3a2c"}),
        ("MUD BROWN", {"skin": "#8e6c46", "far": "#6a4e32", "belly": "#dac69c", "spot": "#7a5a38"}),
    ]

    # joint offsets (knee, ankle, toe) from the hip for the back leg, keyed by leg angle
    _KEYS = [
        (-90, [(-5, 0.5), (-10, 1.5), (-15, 2.0)]),     # kicked straight back
        (-45, [(-2.5, 4.5), (-5, 8.5), (-4, 12.0)]),    # dangling
        (0, [(5, 3.5), (-2, 6.5), (6.5, 6.5)]),         # folded, sitting
        (90, [(6, -1), (2, 3), (8, 2)]),                # tucked up
    ]

    def _hind(self, cv, hx, hy, a, ext, sq, mat, near, floor=35.4):
        a = max(-90.0, min(90.0, a))
        joints = self._KEYS[-1][1]
        for (a0, k0), (a1, k1) in zip(self._KEYS, self._KEYS[1:]):
            if a0 <= a <= a1:
                t = (a - a0) / (a1 - a0)
                joints = [(_lerp(p[0], q[0], t), _lerp(p[1], q[1], t)) for p, q in zip(k0, k1)]
                break
        s = 1.0 + 0.12 * ext
        (kx, ky), (ax, ay), (tx, ty) = [(hx + jx * s, hy + jy * s) for jx, jy in joints]
        ky, ay, ty = ky - sq * 0.5, ay - sq, ty - sq
        low = max(ky, ay, ty)
        if low + 1.3 > floor and low > hy:
            f = max(0.0, (floor - 1.3 - hy) / (low - hy))
            ky, ay, ty = [hy + (v - hy) * f if v > hy else v for v in (ky, ay, ty)]
        m = self.m[mat]
        shin = _seg(kx, ky, ax, ay, 1.2)
        foot = _seg(ax, ay, tx, ty, 0.8, 1.3)
        cv.put(foot | shin, m, shade_top=1, shade_bottom=1)
        # the near thigh is the same green as the body it folds over: keep its ink
        # outline (hard) or it melts into one blob (v0.14 PixelLab pilot)
        cv.put(_seg(hx, hy, kx, ky, 2.8 if near else 2.2, 2.0), m, shade_top=1, shade_bottom=1, hard=near)

    def _arm(self, cv, sx, sy, a, L, mat):
        fx, fy = leg_end(sx, sy, L, a * 0.8)
        cv.put(_seg(sx, sy, fx, fy, 1.0) | _seg(fx - 1, fy + 0.3, fx + 1.6, fy, 0.7), self.m[mat], shade_top=0, shade_bottom=1)

    def _eye(self, cv, x, y, kind):
        x, y = int(round(x)), int(round(y))
        if kind in ("open", "wide", "angry"):
            white = _ell(x + 0.3, y, 2.3, 2.4)
            cv.put_flat(white, WHITE)
            if kind == "wide":
                cv.put_flat(_px([(x + 1, y)]), INK)
            else:
                cv.put_flat(_px([(x, y - 1), (x + 1, y - 1), (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]), INK)
                cv.put_flat(_px([(x + 1, y - 1)]), WHITE)
            if kind == "angry":
                cv.put_flat(white & (_YY <= y - 1), self.m["skin"].base)
                cv.put_flat(_px([(x - 2, y - 1), (x - 1, y - 1), (x, y), (x + 1, y), (x + 2, y)]), INK)
        elif kind == "closed":
            cv.put_flat(_px([(x - 2, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1), (x + 2, y)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        sq = max(0, by)
        ox, oy = self.head_origin(p)
        gape = p.get("gape", 1 if p.get("mouth") else 0)
        throat = p.get("throat", 0)
        # far limbs and the far eye bump sit behind
        self._hind(cv, 20.5 + bx, 27 + by, bf, ext, sq, "far", False)
        self._arm(cv, 30.5 + bx, 30 + by, ff, 3.5 - sq, "far")
        cv.put(_ell(25 + ox, 18.5 + oy, 3.3, 3.3), self.m["far"], shade_top=1, shade_bottom=0)
        # body + big head: one squat blob
        body = _ell(20.5 + bx, 28.5 + by, 9.5, 6)
        head = _ell(29.5 + ox, 24.5 + oy, 8.5, 6.8)
        sil = body | head
        cv.put(sil, self.m["skin"], shade_top=1, shade_bottom=2)
        spots = (_ell(14.5 + bx, 26.5 + by, 2.2, 1.7) | _ell(19.5 + bx, 24.2 + by, 1.8, 1.4) | _ell(23.5 + ox, 21.5 + oy, 1.5, 1.3)
                 | _ell(12.5 + bx, 30.5 + by, 1.3, 1.2) | _ell(27 + ox, 25.5 + oy, 1.4, 1.2) | _ell(33.5 + ox, 23.5 + oy, 1.2, 1.0))
        cv.put_flat(spots & _inner(sil, 1, 2), self.m["spot"].base)
        belly = ((_YY >= 28.5 + oy) & (_XX >= 25 + ox)) | ((_YY >= 32.5 + by) & (_XX >= 17 + bx))
        _overlay(cv, belly, sil, self.m["belly"], 0, 2)
        # near leg + arm
        self._hind(cv, 18 + bx, 27.5 + by, bl, ext, sq, "skin", True)
        self._arm(cv, 27.5 + bx, 30.5 + by, fl, 3.5 - sq, "skin")
        if throat:
            pouch = _ell(32.5 + ox, 31 + oy, 1.6 + 1.5 * throat, 1.3 + 1.0 * throat)
            cv.put(pouch, self.m["pouch"], shade_top=1, shade_bottom=1)
        # mouth: a wide smile, a gob, or the BIG MOUTH
        if gape >= 2:
            cv.put(_ell(31.5 + ox, 32.3 + oy, 7, 2.5), self.m["belly"], shade_top=0, shade_bottom=1)
            cv.put(_ell(32.5 + ox, 21 + oy, 8, 4.2), self.m["skin"], shade_top=1, shade_bottom=0)
            maw = _poly(cv, [(24.5, 27.5), (39.5, 23.5), (41, 27.5), (40, 32), (26, 29.5)], ox, oy)
            cv.put(maw, self.m["maw"], shade_top=0, shade_bottom=0)
            cv.put_flat(_ell(34 + ox, 30.5 + oy, 5, 1.5) & _inner(maw, 1, 1), self.m["tongue"].base)
            cv.put_flat(_px([(38 + ox, 20 + oy)]), INK)
        elif gape == 1:
            cv.put(_ell(31 + ox, 30.8 + oy, 6, 2.3), self.m["belly"], shade_top=0, shade_bottom=1)
            maw = _poly(cv, [(25.5, 27.5), (38, 27.5), (37.5, 30.5), (27, 29)], ox, oy)
            cv.put(maw, self.m["maw"], shade_top=0, shade_bottom=0)
            cv.put_flat(_px([(33 + ox, 29 + oy), (34 + ox, 29 + oy), (35 + ox, 29 + oy)]) & maw, self.m["tongue"].base)
            cv.put_flat(_px([(36 + ox, 24 + oy)]), INK)
        else:
            smile = [(37, 27)] + [(x, 28) for x in range(27, 37)] + [(26, 27), (25, 26)]
            cv.put_flat(_px([(x + ox, y + oy) for x, y in smile]), INK)
            cv.put_flat(_px([(36 + ox, 24 + oy)]), INK)
        # near eye bump + eye
        cv.put(_ell(30.5 + ox, 19 + oy, 4, 3.8), self.m["skin"], shade_top=1, shade_bottom=0)
        self._eye(cv, 30.5 + ox, 18.5 + oy, p.get("eye", "open"))
        self.scarf(cv, 21 + bx, 24 + by, 23 + bx, 29 + by, knot=(21 + bx, 26 + by), flap=1 if p.get("run") else 0)

    def anims(self) -> dict:
        out = super().anims()
        idle, fps, loop = out["idle"]
        idle = [dict(f) for f in idle]
        idle[2]["throat"] = 1
        idle[3]["throat"] = 1
        out["idle"] = (idle, fps, loop)
        hop = [
            dict(by=1, legs=(0, 0, 0, 0), run=True),
            dict(by=-3, legs=(40, 30, -60, -55), run=True, rot=-12, rot_c=(22, 30), eye="wide"),
            dict(by=-6, legs=(60, 50, -90, -85), run=True, rot=-4, rot_c=(22, 30)),
            dict(by=-6, legs=(30, 25, -25, -20), run=True),
            dict(by=-2, legs=(15, 10, -8, -5), run=True, rot=6, rot_c=(22, 32)),
            dict(by=0, legs=(5, 0, 0, 0), run=True),
        ]
        out["run"] = (hop, 12, True)
        out["jump"] = ([dict(legs=(50, 40, -90, -85), by=-4, eye="wide", rot=-10, rot_c=(22, 30)),
                        dict(legs=(40, 30, -70, -65), by=-4)], 8, False)
        out["fall"] = ([dict(legs=(60, 50, -45, -35), by=-5, eye="wide"),
                        dict(legs=(70, 60, -40, -30), by=-5, eye="wide")], 6, True)
        return out

    def attack_anims(self) -> dict:
        # the engine draws the tongue from MOUTH, so the open-mouth frames keep the head near neutral
        light = [
            dict(legs=(-10, -5, 0, 0), bx=-1, by=1, eye="angry"),
            dict(legs=(30, 20, -20, -15), bx=1, mouth=True, eye="angry"),
            dict(legs=(10, 5, 0, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(40, 30, 60, 50), by=-4, eye="angry"),
            dict(legs=(-40, -30, -90, -85), mouth=True, eye="angry"),
            dict(legs=(30, 20, -45, -40), by=-4, eye="angry"),
        ]
        heavy = [
            dict(legs=(-10, -5, 0, 0), throat=1, eye="angry", by=1),
            dict(legs=(-15, -10, 0, 0), throat=2, eye="closed", head="up"),
            dict(legs=(20, 15, -10, -5), gape=2, head="fwd", eye="wide"),
            dict(legs=(25, 20, -15, -10), gape=2, head="fwd", bx=1, eye="wide"),
            dict(legs=(5, 0, 0, 0), eye="open"),
        ]
        heavy_air = [
            dict(legs=(50, 40, 40, 30), by=-4, throat=2, eye="closed"),
            dict(legs=(70, -40, -50, -30), by=-5, gape=2, head="fwd", eye="wide"),
            dict(legs=(75, -45, -55, -35), by=-5, gape=2, head="fwd", bx=1, eye="wide"),
            dict(legs=(30, 20, -30, -20), by=-4, eye="open"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== CAT
class Cat(_Base):
    """MR. WHISKERS. Knocks things off ledges. On purpose.

    Material roles (four at most per skin, for the swap shader):
      fur     body, head, near legs        stripe  tabby stripes AND the far legs
      points  ears, tail, face mask        patch   calico saddle on the rump
      chest   white bib and socks (never recoloured)
    Extra pose keys: ears (deg back), stretch (zoomies/pounce length), curl
    (ball for the spin), claws (1 swiping front paw, 2 both near paws), cling (wall)."""

    key = "cat"
    HEAD_SHIFTS = {"down": (2, 4), "up": (-1, -3), "fwd": (3, 1)}
    HAT = (33, 15)
    materials = {
        "fur": "#ec973e", "stripe": "#b45a1e", "points": "#e58f34", "patch": "#f29e46",
        "chest": "#f7f1e6", "eyec": "#86d24e", "earin": "#f2a0aa", "nose": "#e6708a",
    }
    skins = [
        ("ORANGE TABBY", {}),
        ("TUXEDO", {"fur": "#34303c", "stripe": "#46404f", "points": "#302c38", "patch": "#34303d"}),
        ("SMOKE", {"fur": "#8e92a2", "stripe": "#626678", "points": "#888c9c", "patch": "#8e92a3"}),
        ("CALICO", {"fur": "#f4efe6", "stripe": "#ddd6cc", "points": "#3a3440"}),
        ("SIAMESE", {"fur": "#f0e4cc", "stripe": "#dccdb0", "points": "#5a3c2e", "patch": "#f0e4cd"}),
    ]

    # ---------------------------------------------------------------- parts
    def _leg(self, cv, hx, hy, a, L, mat):
        fx, fy = leg_end(hx, hy, L, a)
        m = _seg(hx, hy, fx, fy, 1.0)
        cv.put(m, self.m[mat], shade_top=0, shade_bottom=0)
        u = math.sin(math.radians(a)), math.cos(math.radians(a))
        cv.put(_seg(fx - u[0] * 1.2, fy - u[1] * 1.2, fx, fy, 1.0) & m, self.m["chest"], outline=False, shade_top=0, shade_bottom=1)
        return fx, fy

    def _claws(self, cv, x, y, a):
        u = math.sin(math.radians(a)), math.cos(math.radians(a))
        n = -u[1], u[0]
        cv.put_flat(_px([(x + u[0] * 2 + n[0] * k, y + u[1] * 2 + n[1] * k) for k in (-1.3, 0, 1.3)]), WHITE)

    def _tail(self, x0, y0, ang, curl=False):
        segs = [(-50, 4), (-15, 4), (20, 4), (55, 3)] if not curl else [(-160, 3), (160, 4), (110, 4), (75, 3)]
        pts = [(x0, y0)]
        for i, (a, ln) in enumerate(segs):
            dx, dy = _up(a + ang * (0.4 + 0.25 * i))
            pts.append((pts[-1][0] + dx * ln, pts[-1][1] + dy * ln))
        return _chain(pts, 1.4, 1.0)

    def _head(self, cv, p, ox, oy):
        def tri(pts, piv):
            a = math.radians(-p.get("ears", 0.0))
            out = []
            for (x, y) in pts:
                dx, dy = x - piv[0], y - piv[1]
                out.append((piv[0] + dx * math.cos(a) - dy * math.sin(a), piv[1] + dx * math.sin(a) + dy * math.cos(a)))
            return _poly(cv, out, ox, oy)
        far = tri([(28.2, 18), (29.8, 10.5), (33, 15.2)], (30.5, 16.5))
        near = tri([(34.2, 15.2), (37.6, 10.5), (39.6, 18)], (37, 16.5))
        inner = tri([(35.6, 15.6), (37.5, 12.8), (38.5, 16.6)], (37, 16.5))
        cv.put(far, self.m["points"], shade_top=1, shade_bottom=0)
        cv.put(near, self.m["points"], shade_top=1, shade_bottom=0)
        cv.put_flat(inner & _inner(near, 1, 0), self.m["earin"].base)
        head = _ell(33.5 + ox, 20 + oy, 6.4, 5.6) | _ell(38.3 + ox, 22.2 + oy, 2.6, 2.0)
        cv.put(head, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, _ell(39 + ox, 21.5 + oy, 4.2, 3.6), head, self.m["points"], 1, 1)
        _overlay(cv, _ell(37 + ox, 25 + oy, 3, 1.6), head, self.m["chest"], 1, 1)
        hin = _inner(head, 1, 1)
        for (x0, y0, x1, y1) in ((31, 15, 31, 17), (33, 14.8, 33, 16.5), (29, 21, 31, 21.5)):
            cv.put_flat(_seg(x0 + ox, y0 + oy, x1 + ox, y1 + oy, 0.5) & hin, self.m["stripe"].base)
        cv.put_flat(_px([(38 + ox, 20 + oy), (39 + ox, 20 + oy)]), self.m["nose"].base)
        if p.get("mouth"):
            cv.put_flat(_px([(37 + ox, 22 + oy), (38 + ox, 22 + oy), (39 + ox, 22 + oy), (37 + ox, 23 + oy), (38 + ox, 23 + oy)]), INK)
            cv.put_flat(_px([(39 + ox, 22 + oy)]), WHITE)
        else:
            cv.put_flat(_px([(39 + ox, 21 + oy), (38 + ox, 22 + oy)]), INK)
        cv.put_flat(_px([(x + ox, y + oy) for x, y in [(42, 21), (43, 20), (42, 23), (43, 24)]]), INK)
        self._eye(cv, 36 + ox, 18 + oy, p.get("eye", "open"))

    def _eye(self, cv, x, y, kind):
        g = self.m["eyec"].base
        if kind in ("open", "angry", "wide"):
            if kind == "wide":
                cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1), (x, y - 2), (x, y + 2)]), g)
                cv.put_flat(_px([(x, y)]), INK)
            else:
                cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y), (x - 1, y + 1), (x + 1, y + 1)]), g)
                cv.put_flat(_px([(x, y - 1), (x, y), (x, y + 1)]), INK)
                if kind == "angry":
                    cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 2), (x, y - 1), (x + 1, y - 1), (x + 2, y - 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _coat(self, cv, body, bx, by, top, s=0, curl=False):
        """Fur with the calico saddle, white bib and tabby stripes."""
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        patch = _ell(15.5 + bx - s, 24 + by, 5, 3.8) if not curl else _ell(17 + bx, 23 + by, 4.5, 4)
        chest = (_ell(32.5 + bx + int(s * 0.6), 28 + by, 3.4, 6) | _ell(27 + bx, 32 + by, 6, 1.6)) if not curl else _ell(28.5 + bx, 30 + by, 3.5, 4)
        _overlay(cv, patch, body, self.m["patch"], 1, 2)
        _overlay(cv, chest, body, self.m["chest"], 1, 2)
        ins = _inner(body, 0, 2) & ~patch & ~chest
        for i, (sx, ln) in enumerate(((19.5, 4), (22.5, 5.5), (25.5, 5), (28.2, 3.5))):
            sx = sx + bx - s * (1 - 0.3 * i)
            cv.put_flat(_seg(sx, top, sx - 1.2, top + ln, 0.9, 0.2) & ins, self.m["stripe"].base)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        if p.get("cling"):
            self._draw_cling(cv, p)
            return
        if p.get("curl"):
            self._draw_curl(cv, p)
            return
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        s = p.get("stretch", 0)
        sf = int(s * 0.6)
        reach = fl > 90  # a front paw raised past horizontal comes up in front of the face
        L = 3.5 + ext - max(0, by)
        ox, oy = self.head_origin(p)
        cv.put(self._tail(14 + bx - s, 25 + by, p.get("tail", 0)), self.m["points"], shade_top=1, shade_bottom=1)
        hips = (17.5 + bx - s, 30.5 + by), (29.5 + bx + sf, 30.5 + by)
        self._leg(cv, hips[0][0] + 1.5, hips[0][1], bf, L, "stripe")
        if ff <= 90:
            self._leg(cv, hips[1][0] + 1.5, hips[1][1], ff, L, "stripe")
        # body + neck so the head never floats
        body = cv.rrect(13 + bx - s, 22 + by + s // 3, 33 + bx + sf, 32 + by, 4)
        body |= _seg(29.5 + bx + sf, 25.5 + by, 32.5 + ox, 22.5 + oy, 3.4)
        self._coat(cv, body, bx, by, 22 + by + s // 3, s)
        f1 = self._leg(cv, hips[0][0], hips[0][1] + 0.5, bl, L, "fur")
        if not reach:
            f2 = self._leg(cv, hips[1][0], hips[1][1] + 0.5, fl, L, "fur")
            if p.get("claws"):
                self._claws(cv, f2[0], f2[1], fl)
        if p.get("claws") == 2:
            self._claws(cv, f1[0], f1[1], bl)
        self.scarf(cv, 28 + bx + sf, 22 + by, 30 + bx + sf, 27 + by, knot=(28 + bx, 24 + by), flap=1 if p.get("run") else 0)
        self._head(cv, p, ox, oy)
        arm = 5 + p.get("arm_extra", 3)
        if ff > 90:
            f3 = self._leg(cv, 32 + bx + sf, 26.5 + by, ff, arm, "stripe")
            if p.get("claws"):
                self._claws(cv, f3[0], f3[1], ff)
        if reach:
            # swipes and pounces: the paw comes up in front of her face, claws out
            f2 = self._leg(cv, 30.5 + bx + sf, 27 + by, fl, arm, "fur")
            if p.get("claws"):
                self._claws(cv, f2[0], f2[1], fl)

    def _draw_curl(self, cv, p):
        """A tight ball for the claw spin: tail wrapped round, head tucked in front."""
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        L = 2.5 + p.get("legs_extra", 0)
        ox, oy = self.head_origin(p)
        self._leg(cv, 20 + bx, 30 + by, bf, L, "stripe")
        self._leg(cv, 27 + bx, 30 + by, ff, L, "stripe")
        body = _ell(22 + bx, 27 + by, 7.5, 6.8)
        self._coat(cv, body, bx, by, 20.5 + by, curl=True)
        cv.put(self._tail(15.5 + bx, 29 + by, p.get("tail", 0), curl=True), self.m["points"], shade_top=1, shade_bottom=1)
        f1 = self._leg(cv, 18.5 + bx, 30.5 + by, bl, L, "fur")
        f2 = self._leg(cv, 25.5 + bx, 30.5 + by, fl, L, "fur")
        if p.get("claws"):
            self._claws(cv, f2[0], f2[1], fl)
            self._claws(cv, f1[0], f1[1], bl)
        self.scarf(cv, 25 + bx, 21 + by, 27 + bx, 25 + by)
        self._head(cv, p, ox, oy)

    def _draw_cling(self, cv, p):
        """Wall cling. In-engine the wall is BEHIND her (a clinging fighter faces away
        from it), so her belly and claws press left against it and she glares right."""
        bx, by = p.get("bx", 0), p.get("by", 0)
        ox, oy = self.head_origin(p)
        pts = [(25 + bx, 32 + by), (28 + bx, 35.5 + by), (32 + bx, 35 + by), (34 + bx, 31.5 + by), (33.5 + bx, 28 + by)]
        cv.put(_chain(pts, 1.4, 1.0), self.m["points"], shade_top=1, shade_bottom=1)
        self._grip(cv, 22 + bx, 21 + by, 17.5 + bx, 16.5 + by, "stripe")
        self._grip(cv, 22.5 + bx, 31 + by, 18 + bx, 34.5 + by, "stripe")
        body = cv.rrect(19 + bx, 17 + by, 27 + bx, 34 + by, 4)
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        patch = _ell(26 + bx, 30.5 + by, 3.5, 4)
        chest = _ell(19 + bx, 25 + by, 3, 6.5)
        _overlay(cv, patch, body, self.m["patch"], 1, 2)
        _overlay(cv, chest, body, self.m["chest"], 1, 2)
        ins = _inner(body, 1, 2) & ~patch & ~chest
        for sy in (21, 24.5, 28):
            cv.put_flat(_seg(27 + bx, sy + by, 22.5 + bx, sy + 1 + by, 0.9, 0.2) & ins, self.m["stripe"].base)
        self._grip(cv, 21.5 + bx, 23 + by, 17.5 + bx, 20 + by, "fur", claws=True)
        self._grip(cv, 21.5 + bx, 30 + by, 17.5 + bx, 31.5 + by, "fur", claws=True)
        self.scarf(cv, 19 + bx, 20 + by, 27 + bx, 22 + by)
        self._head(cv, p, ox, oy)

    def _grip(self, cv, x0, y0, x1, y1, mat, claws=False):
        m = _seg(x0, y0, x1, y1, 1.0)
        cv.put(m, self.m[mat], shade_top=0, shade_bottom=0)
        cv.put(_seg(x1 + 1, y1, x1, y1, 1.0) & m, self.m["chest"], outline=False, shade_top=0, shade_bottom=0)
        if claws:
            cv.put_flat(_px([(x1 - 2, y1 - 1), (x1 - 2, y1 + 1)]), WHITE)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        run = []
        for i, (fr, bk) in enumerate([(40, -10), (20, -30), (-5, -45), (-30, 20), (-15, 40), (15, 10)]):
            run.append(dict(legs=(fr, fr - 12, bk, bk - 12), by=-1 if i in (1, 2) else 0, hy=1 if i in (0, 3) else 0,
                            stretch=2 if i in (1, 2) else 0, hx=1 if i in (1, 2) else 0, tail=-25 + (i % 3) * 5, ears=-10, run=True))
        out["run"] = (run, 12, True)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-40, 0, -10, 0), bx=-1, eye="angry", ears=-15, tail=10),
            dict(legs=(112, 5, -20, -5), arm_extra=4, eye="angry", mouth=True, claws=1, ears=-20, tail=20),
            dict(legs=(30, 5, -5, 0), eye="angry", ears=-8),
        ]
        ball = dict(curl=True, head="down", hx=-4, hy=1, by=-3, ears=-20)
        light_air = [
            dict(ball, legs=(60, 50, -60, -50), eye="angry", rot=-60, rot_c=(22, 24)),
            dict(ball, legs=(100, 60, -100, -60), legs_extra=2, eye="angry", mouth=True, claws=2, rot=-190, rot_c=(22, 24)),
            dict(ball, legs=(60, 50, -60, -50), eye="angry", rot=-320, rot_c=(22, 24)),
        ]
        heavy = [
            dict(legs=(30, 20, 30, 20), legs_extra=-1, by=2, bx=-1, head="down", eye="angry", ears=-25, tail=30, rot=-6, rot_c=(22, 35)),
            dict(legs=(35, 25, 25, 15), legs_extra=-1, by=2, bx=1, head="down", eye="wide", ears=-25, tail=-10, rot=-10, rot_c=(22, 35)),
            dict(legs=(60, 75, -60, -75), legs_extra=3, stretch=5, hx=3, by=-3, eye="wide", mouth=True, ears=-40, tail=-20, run=True),
            dict(legs=(75, 60, -75, -60), legs_extra=3, stretch=5, hx=3, by=-4, eye="wide", mouth=True, ears=-45, tail=-10, run=True),
            dict(legs=(10, 5, -10, -5), eye="open", ears=-5),
        ]
        heavy_air = [
            dict(legs=(60, 50, 60, 50), by=-2, eye="angry", ears=-20, rot=-12, rot_c=(22, 28), tail=20),
            dict(legs=(115, 100, -80, -70), legs_extra=1, stretch=3, hx=1, bx=-1, eye="wide", mouth=True, claws=2, ears=-35, rot=22, rot_c=(22, 28), tail=-20),
            dict(legs=(120, 105, -85, -75), legs_extra=1, stretch=3, hx=1, bx=-2, eye="wide", mouth=True, claws=2, ears=-35, rot=26, rot_c=(22, 28), tail=-25),
            dict(legs=(20, 10, -20, -10), eye="open"),
        ]
        wall = [dict(cling=True, hx=-9, hy=-6, eye="angry", ears=-5)]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
            "wall": (wall, 1, False),
        }


ALL = [Bunny, Frog, Cat]
