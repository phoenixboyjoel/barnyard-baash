"""Three more animals: Sheep (Woolbert), Skunk (Stanley) and Possum (Ophelia).

Same conventions as animals.py / animals_c.py: 48x40 cell, facing right, the
lowest fill row is y=35 (ink outline on 36), a 1-px ink outline, top highlight
and bottom shadow. Heads are placed only by bx/by/hx/hy and the head variant
(head_origin), so hat_point() always lands on the drawn head. Poses that draw
the head somewhere else (the possum lying on its back, the skunk handstand)
carry their own hat point and hat angle (hat_at / hat_rot, see _Base).

Skins: the swap shader (fighter.gdshader) matches colours exactly, 24 slots
minus 2 for the scarf. Every colour of every material here is distinct, the
"pattern" materials (sheep spots, skunk spots) sit a few units off their base,
and no skin overrides more than seven materials (21 colours).

The mask helpers are copied from animals_c.py on purpose (no cross-module
private imports).
"""

from __future__ import annotations

import math

import numpy as np

from .animals import GROUND, INK, WHITE, Animal, H, W
from .pixel import Canvas, leg_end

_YY, _XX = np.mgrid[0:H, 0:W]
_XX = _XX.astype(float)
_YY = _YY.astype(float)
FLOOR = GROUND + 0.4  # fill pixels stay on or above y=35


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


def _lerp(a, b, t):
    return a + (b - a) * t


def _rell(cx, cy, rx, ry, deg=0.0) -> np.ndarray:
    """Ellipse rotated clockwise (screen) by deg."""
    if not deg:
        return _ell(cx, cy, rx, ry)
    a = math.radians(deg)
    dx, dy = _XX - cx, _YY - cy
    u = dx * math.cos(a) + dy * math.sin(a)
    v = -dx * math.sin(a) + dy * math.cos(a)
    return (u / rx) ** 2 + (v / ry) ** 2 <= 1.0 + 1e-6


def _rot(x, y, piv, deg):
    """Point rotated clockwise (screen) by deg about piv."""
    if not deg:
        return x, y
    a = math.radians(deg)
    dx, dy = x - piv[0], y - piv[1]
    return piv[0] + dx * math.cos(a) - dy * math.sin(a), piv[1] + dx * math.sin(a) + dy * math.cos(a)


def _clamp_len(hy: float, L: float, ang: float, r: float, floor: float = FLOOR) -> float:
    """Shorten a limb hanging from hy so its tip (radius r) stays on or above the floor."""
    ca = math.cos(math.radians(ang))
    if ca > 0.05:
        L = min(L, (floor - r - hy) / ca)
    return max(0.5, L)


def _bake_shift(pose: dict) -> dict:
    """A rotated pose's dx/dy folded into its rotation centre. Rotating about
    c + (I - R)^-1 t equals rotating about c and then moving by t, but nothing is
    pushed off the 48x40 canvas mid-rotation and clipped (a plain dx/dy shift
    after the rotation would only hide the cut)."""
    p = dict(pose)
    tx, ty = p.pop("dx", 0), p.pop("dy", 0)
    a = math.radians(p["rot"])
    c, s = math.cos(a), math.sin(a)
    det = 2.0 - 2.0 * c
    ox = ((1 - c) * tx - s * ty) / det
    oy = (s * tx + (1 - c) * ty) / det
    cx, cy = p.get("rot_c", (24, 28))
    p["rot_c"] = (cx + ox, cy + oy)
    return p


class _Base(Animal):
    """Head offsets from the pose, plus two escape hatches for poses that draw the
    head away from its usual place: hat_at=(x, y) replaces the hat point (before
    rot / flip / dx), hat_rot adds to the hat angle. Rotated poses may use dx/dy
    freely: they are folded into the rotation centre (_bake_shift)."""

    def head_origin(self, p: dict) -> tuple[float, float]:
        sx, sy = self.HEAD_SHIFTS.get(p.get("head", "normal"), (0, 0))
        return p.get("bx", 0) + p.get("hx", 0) + sx, p.get("by", 0) + p.get("hy", 0) + sy

    def hat_point(self, pose: dict) -> tuple[float, float]:
        if "hat_at" in pose:
            return pose["hat_at"]
        return super().hat_point(pose)

    def render_with_hat(self, pose: dict):
        if pose.get("rot") and (pose.get("dx") or pose.get("dy")) and not pose.get("flip_v"):
            pose = _bake_shift(pose)
        img, hat = super().render_with_hat(pose)
        if pose.get("hat_rot"):
            hat[2] = round((hat[2] + pose["hat_rot"]) % 360.0, 1)
        return img, hat


# =========================================================================== SHEEP
class Sheep(_Base):
    """WOOLBERT. Soft, round, sleepy. A cumulus cloud on four thin black legs.

    Extra pose keys: puff (0 normal .. 3 float cloud), chest (inhale: the front
    of the fleece swells), tilt (-1 nose up .. 1 nose down), sing (round "o"
    mouth), smile, tuck (legs pulled into the wool), limp (legs hang loose)."""

    key = "sheep"
    HEAD_SHIFTS = {"down": (2, 4), "up": (-1, -3), "fwd": (3, 1)}
    HAT = (36, 13)
    MOUTH = (40, 25)
    materials = {
        "wool": "#f3eddb", "spot": "#efe9d6", "face": "#3a3342", "far": "#2a2531",
        "pink": "#f29aae", "maw": "#b8405c",
    }
    skins = [
        ("CLASSIC", {}),
        ("BLACK SHEEP", {"wool": "#4a4450", "spot": "#454049", "face": "#4f3a30", "far": "#3a2a22"}),
        ("JACOB", {"spot": "#8a5a3c"}),
        ("COTTON CANDY", {"wool": "#f8bcd4", "spot": "#f4b6cf"}),
        ("BLUE RIBBON", {"wool": "#bcd8f2", "spot": "#b6d2ec"}),
    ]

    # ---------------------------------------------------------------- parts
    # cloud bumps around the fleece centre: (dx, dy, r); big lumps on top, a flatter belly
    _BUMPS = [(-5.0, -4.6, 3.2), (0.1, -5.3, 3.4), (5.1, -4.3, 3.0), (-8.0, -0.8, 2.9), (7.7, -0.6, 2.8),
              (-6.5, 3.2, 2.6), (-2.2, 4.1, 2.6), (2.2, 4.1, 2.6), (6.3, 3.2, 2.5)]
    # inner lumps whose lower rims are drawn as little shadow scallops
    _CURLS = [(-5.0, -2.0, 1.8), (0.2, -2.8, 1.9), (4.6, -1.6, 1.7), (-2.6, 1.4, 1.7), (2.8, 1.6, 1.6)]

    def _fleece(self, bx, by, puff=0.0, chest=0.0):
        """The cloud: a core ellipse ringed with bumps. Returns (mask, scallops, centre+radii)."""
        cx, cy = 22 + bx, 23.4 + by - puff * 0.7
        k, kr = 1 + puff * 0.17, 1 + puff * 0.11
        rx, ry = 6.2 * k, 3.8 * k
        m = _ell(cx, cy, rx, ry)
        for (dx, dy, r) in self._BUMPS:
            m |= _ell(cx + dx * k, cy + dy * k, r * kr, r * kr)
        if chest:
            m |= _ell(cx + 8.4 * k, cy - 2.4 * k, 2.6 + chest * 0.7, 2.6 + chest * 0.7)
            m |= _ell(cx + 6.0 * k, cy - 5.2 * k, 2.4 + chest * 0.5, 2.4 + chest * 0.5)
        sc = np.zeros((H, W), dtype=bool)
        for (dx, dy, r) in self._CURLS:
            x, y, rr = cx + dx * k, cy + dy * k, r * kr
            d = np.hypot(_XX - x, _YY - y)
            ang = np.degrees(np.arctan2(_YY - y, _XX - x))
            sc |= (np.abs(d - rr) < 0.55) & (ang > 30) & (ang < 150)
        return m, sc & _inner(m, 2, 3), (cx, cy, rx, ry)

    def _leg(self, cv, hx, hy, a, L, mat):
        L = _clamp_len(hy, L, a, 0.6)
        fx, fy = leg_end(hx, hy, L, a)
        cv.put(_seg(hx, hy, fx, fy, 0.6), self.m[mat], shade_top=0, shade_bottom=0)

    def _eye(self, cv, x, y, kind):
        light = self.m["face"].hi
        if kind == "open":  # sleepy: a heavy flat lid over the top half of the eye
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y)]), light)
            cv.put_flat(_px([(x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(_px([(x + 1, y + 1)]), INK)
        elif kind == "closed":
            cv.put_flat(_px([(x - 1, y), (x, y + 1), (x + 1, y + 1), (x + 2, y)]), light)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x + 1, y)]), INK)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x + 1, y), (x + 1, y + 1)]), INK)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), light)
        elif kind == "x":
            cv.put_flat(_px([(x - 1, y - 1), (x + 1, y - 1), (x, y), (x - 1, y + 1), (x + 1, y + 1)]), WHITE)
        elif kind == "swirl":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x + 1, y), (x + 1, y + 1), (x, y + 1), (x - 1, y + 1), (x - 1, y)]), WHITE)
            cv.put_flat(_px([(x, y)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p, ox, oy):
        tilt = p.get("tilt", 0.0)
        face = self.m["face"]
        # ear sticking out sideways, behind the head
        ear = _seg(32.5 + ox, 18 + oy, 28.5 + ox, 19.2 + oy + tilt * 0.5, 1.4, 1.0)
        cv.put(ear, face, shade_top=1, shade_bottom=0)
        cv.put_flat(_seg(31.5 + ox, 18.4 + oy, 29.5 + ox, 19 + oy + tilt * 0.5, 0.4) & _inner(ear, 1, 1), self.m["pink"].base)
        # skull and a long nose poking out of the wool
        nx, ny = 40 + ox + tilt * 0.4, 23 + oy + tilt * 2.6
        head = _ell(35.5 + ox, 19.5 + oy, 4.3, 4.2) | _seg(37 + ox, 20.5 + oy, nx, ny, 3.3, 2.5)
        cv.put(head, face, shade_top=1, shade_bottom=1)
        # nostril glint and mouth
        cv.put_flat(_px([(nx + 1.5, ny - 1.2)]) & _inner(head, 1, 1), face.hi)
        if p.get("sing"):  # a round "o" under the nose
            mx, my = int(round(nx)) - 1, int(round(ny)) + 1
            o = _px([(mx, my), (mx + 1, my), (mx, my + 1), (mx + 1, my + 1), (mx, my + 2), (mx + 1, my + 2)])
            cv.put(o, self.m["maw"], shade_top=0, shade_bottom=1)
            cv.put_flat(_px([(mx + 1, my + 2)]), self.m["pink"].base)
        elif p.get("mouth"):
            cv.put_flat(_px([(nx - 1, ny + 1), (nx, ny + 1), (nx + 1, ny + 1), (nx - 1, ny + 2), (nx, ny + 2)]) & head, self.m["maw"].base)
        elif p.get("smile"):
            cv.put_flat(_px([(nx - 2, ny + 1), (nx - 1, ny + 2), (nx, ny + 2), (nx + 1, ny + 1)]) & head, face.hi)
        # blush
        cv.put_flat(_px([(36 + ox, 22 + oy), (37 + ox, 22 + oy)]) & _inner(head, 1, 1), self.m["pink"].base)
        self._eye(cv, 37 + ox, 19 + oy, p.get("eye", "open"))
        # wool tuft on top of the head
        tuft = _ell(33.4 + ox, 16.4 + oy, 1.7, 1.7) | _ell(35.8 + ox, 15.2 + oy, 1.9, 1.9) | _ell(38.1 + ox, 16.3 + oy, 1.5, 1.5)
        cv.put(tuft, self.m["wool"], shade_top=1, shade_bottom=0)
        cv.put_flat(_px([(34.4 + ox, 17 + oy), (36.9 + ox, 16.4 + oy)]) & _inner(tuft, 1, 0), self.m["wool"].sh)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        puff = p.get("puff", 0.0)
        ext = p.get("legs_extra", 0)
        L = 5.6 + ext - max(0, by) - p.get("tuck", 0) * 3
        hip = 29 + by
        ox, oy = self.head_origin(p)
        if p.get("limp"):  # dangling: legs hang loose and a little longer
            ext += 1.5
        # far legs, near legs
        self._leg(cv, 19 + bx, hip, bf, L, "far")
        self._leg(cv, 30 + bx, hip, ff, L, "far")
        self._leg(cv, 15 + bx, hip + 0.5, bl, L, "face")
        self._leg(cv, 26 + bx, hip + 0.5, fl, L, "face")
        # little wool tail
        tw = math.sin(math.radians(p.get("tail", 0))) * 1.2
        fleece, curls, (cx, cy, rx, ry) = self._fleece(bx, by, puff, p.get("chest", 0))
        tail = _ell(cx - rx - 4.6 - tw, cy - 2.6 + abs(tw) * 0.4, 2.0, 1.9)
        cv.put(tail, self.m["wool"], shade_top=1, shade_bottom=1)
        cv.put(fleece, self.m["wool"], shade_top=1, shade_bottom=2)
        # Jacob spots (pattern material: invisible in the default skin)
        spots = (_ell(cx - 3.5, cy - 1.5, 2.8, 2.3) | _ell(cx + 2.5, cy + 2.2, 2.4, 1.8) | _ell(cx - 6.5, cy + 2.5, 1.6, 1.4)
                 | _ell(cx + 4.5, cy - 3.2, 1.5, 1.2))
        _overlay(cv, spots, fleece, self.m["spot"], 1, 2)
        # curls: the lower rims of inner lumps, in the fleece's own shadow colour
        cv.put_flat(curls & ~spots, self.m["wool"].sh)
        cv.put_flat(curls & spots, self.m["spot"].sh)
        # scarf at the throat, then the head poking out of the fleece
        self.scarf(cv, 29 + bx, 21 + by, 31 + bx, 27 + by, knot=(29 + bx, 24 + by), flap=1 if p.get("run") else 0)
        self._head(cv, p, ox, oy)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle, fps, loop = out["idle"]
        idle = [dict(f) for f in idle]
        for i, pf in enumerate([0, 0.15, 0.3, 0.3, 0.15, 0]):
            idle[i]["puff"] = pf
        out["idle"] = (idle, 4, loop)
        out["float"] = ([dict(puff=3, limp=True, legs=(24, 10, -2, -14), eye="closed", smile=True, by=-4, tilt=-0.4),
                         dict(puff=3, limp=True, legs=(14, 0, -10, -22), eye="closed", smile=True, by=-3, hy=1, tilt=-0.4)], 6, True)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, -5, -10, -5), bx=-1, head="up", hx=-1, eye="angry"),
            dict(legs=(30, 20, -25, -15), bx=1, head="fwd", hx=-1, hy=1, eye="closed", mouth=True, tilt=0.6),
            dict(legs=(5, 0, -5, 0), eye="angry"),
        ]
        spin = dict(tuck=1, puff=0.6, legs=(40, 30, -40, -30), head="down", hx=-5, hy=-3, by=-1)
        light_air = [
            dict(spin, eye="angry", rot=-40, rot_c=(23, 22)),
            dict(spin, eye="closed", mouth=True, rot=-170, rot_c=(23, 22)),
            dict(spin, eye="angry", rot=-290, rot_c=(23, 22), dy=-2),
        ]
        heavy = [
            dict(legs=(-5, 0, 5, 0), chest=1, head="up", hx=-1, eye="closed", tilt=-0.6),
            dict(legs=(-10, -5, 10, 5), chest=2, puff=0.4, head="up", hx=-2, by=-1, eye="closed", tilt=-1),
            dict(legs=(5, 0, -5, 0), puff=0.2, head="up", hx=1, eye="closed", sing=True, tilt=-1),
            dict(legs=(5, 0, -5, 0), puff=0.3, head="up", hx=1, hy=-1, eye="closed", sing=True, tilt=-1),
            dict(legs=(0, 0, 0, 0), eye="open", smile=True),
        ]
        heavy_air = [
            dict(legs=(20, 10, -20, -10), puff=1.2, eye="wide"),
            dict(legs=(22, 8, -4, -16), puff=2.6, limp=True, eye="closed", smile=True, by=-3, tilt=-0.4),
            dict(legs=(12, -2, -12, -24), puff=2.8, limp=True, eye="closed", smile=True, by=-3, hy=1, tilt=-0.4),
            dict(legs=(20, 10, -20, -10), puff=0.8, eye="open"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 8, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== SKUNK
class Skunk(_Base):
    """STANLEY. Polite, well-groomed, absolutely lethal.

    Extra pose keys: plume (tail shape: "up" raised over the back, "wind" cocked
    back, "fwd" whipped over the head, "back" straight out like an exhaust,
    "fan" fanned for the stink bomb), quiver (little shake ticks round the tail),
    pitch (body rotated clockwise about the front shoulders, the rear goes up),
    face ("side" or "front": looking at the viewer), turn (the whole frame is
    mirrored so the rear aims at +x), wink, smirk."""

    key = "skunk"
    HEAD_SHIFTS = {"down": (1, 3), "up": (0, -2), "fwd": (2, 1)}
    HAT = (32, 23)
    HEAD_C = (32.5, 26.0)  # skull centre in the neutral pose
    materials = {
        "fur": "#36323f", "far": "#28242f", "stripe": "#f5f2ea", "tip": "#efebe2",
        "spot": "#3a3643", "nose": "#f28aa4", "eyec": "#2b1f2c",
    }
    skins = [
        ("CLASSIC", {}),
        ("CHOCOLATE", {"fur": "#5a3a2c", "far": "#452a20", "stripe": "#f2e2c4", "tip": "#ecdcbd", "spot": "#5e3e30"}),
        ("SPOTTED", {"stripe": "#36323e", "spot": "#f5f2ea"}),
        ("ALBINO", {"fur": "#f4f0ea", "far": "#d6d0c8", "stripe": "#f2e6c8", "tip": "#eee0c0", "spot": "#f0ece6",
                    "nose": "#ff9ab8", "eyec": "#e0506a"}),
        ("PUNK", {"stripe": "#ff4fa8", "tip": "#ff6ab6"}),
    ]

    PLUMES = {
        #        angles (0 = up, + forward)          segment lengths          radii at the joints
        "up": ([-55, -15, 20, 55, 95], [4, 4, 4, 3.5, 3], [2.0, 3.2, 4.2, 4.6, 4.2, 3.0]),
        "wind": ([-78, -48, -14, 20, 55], [4, 4, 4, 3.5, 3], [2.0, 3.2, 4.2, 4.6, 4.2, 3.0]),
        "fwd": ([12, 48, 80, 106, 130], [5, 5.5, 5.5, 5, 3.5], [2.0, 3.0, 3.8, 4.0, 3.6, 2.6]),
        "back": ([-104, -110, -108, -102], [2.8, 2.8, 2.6, 2.2], [2.0, 3.1, 3.7, 3.7, 2.8]),
        "fan": ([-100, -122, -142, -160], [4, 4.2, 4.2, 3.5], [2.2, 3.6, 4.8, 5.2, 4.2]),
    }

    # ---------------------------------------------------------------- parts
    def _plume(self, x0, y0, mode, off=0.0):
        angs, lens, radii = self.PLUMES[mode]
        pts = [(x0, y0)]
        for a, ln in zip(angs, lens):
            dx, dy = _up(a + off)
            pts.append((pts[-1][0] + dx * ln, pts[-1][1] + dy * ln))
        m = np.zeros((H, W), dtype=bool)
        stripe = np.zeros((H, W), dtype=bool)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            r0, r1 = radii[i], radii[i + 1]
            m |= _seg(a[0], a[1], b[0], b[1], r0, r1)
            stripe |= _seg(a[0], a[1], b[0], b[1], r0 * 0.26, r1 * 0.26)
            # fluff: little tufts poking out of both flanks
            if i >= 1:
                tx, ty = b[0] - a[0], b[1] - a[1]
                ln = math.hypot(tx, ty) or 1.0
                nx, ny = -ty / ln, tx / ln
                for t in (0.2, 0.7):
                    mx, my = a[0] + tx * t, a[1] + ty * t
                    r = _lerp(r0, r1, t)
                    for side in (1, -1):
                        m |= _ell(mx + nx * side * (r + 0.4), my + ny * side * (r + 0.4), 1.2, 1.2)
        ex, ey = pts[-1]
        px, py = pts[-2]
        m |= _ell(ex, ey, radii[-1] + 0.6, radii[-1] + 0.6)
        dx, dy = ex - px, ey - py
        tip = (((_XX - px) * dx + (_YY - py) * dy) / max(dx * dx + dy * dy, 1e-6)) > 0.55
        return m, stripe, tip & m, pts

    def _draw_plume(self, cv, x0, y0, mode, off, quiver=0):
        tail, stripe, tip, pts = self._plume(x0, y0, mode, off)
        cv.put(tail, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, stripe & ~tip, tail, self.m["stripe"], 1, 1)
        _overlay(cv, tip, tail, self.m["tip"], 1, 1)
        spots = _ell(pts[2][0], pts[2][1], 1.6, 1.2) | _ell(pts[3][0] + 1.5, pts[3][1] + 1.0, 1.3, 1.0)
        _overlay(cv, spots & ~tip & ~stripe, tail, self.m["spot"], 1, 1)
        if quiver:
            ys, xs = np.where(tail)
            top, left, right = ys.min(), xs.min(), xs.max()
            k = 1 if quiver > 0 else 0
            marks = [(left - 2, top + 3 + k), (left - 3, top + 4 + k), (right + 2, top + 2 - k), (right + 3, top + 3 - k),
                     (left - 2, top + 8 - k), (left - 3, top + 9 - k)]
            cv.put_flat(_px(marks) & ~cv.mask_opaque(), INK)
        return pts

    def _leg(self, cv, hx, hy, a, L, mat):
        L = _clamp_len(hy, L, a, 0.8)
        fx, fy = leg_end(hx, hy, L, a)
        cv.put(_seg(hx, hy, fx, fy, 0.8), self.m[mat], shade_top=0, shade_bottom=0)
        return fx, fy

    def _eye(self, cv, x, y, kind):
        light = self.m["fur"].hi
        pupil = self.m["eyec"].base
        if kind == "open":  # smug: heavy lid, pupil to the front
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y)]), light)
            cv.put_flat(_px([(x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(_px([(x + 1, y + 1)]), pupil)
        elif kind == "closed":
            cv.put_flat(_px([(x - 1, y), (x, y + 1), (x + 1, y + 1), (x + 2, y)]), light)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x + 1, y)]), pupil)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x + 1, y), (x + 1, y + 1)]), pupil)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), light)
        elif kind == "x":
            cv.put_flat(_px([(x - 1, y - 1), (x + 1, y - 1), (x, y), (x - 1, y + 1), (x + 1, y + 1)]), WHITE)
        elif kind == "swirl":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x + 1, y), (x + 1, y + 1), (x, y + 1), (x - 1, y + 1), (x - 1, y)]), WHITE)
            cv.put_flat(_px([(x, y)]), pupil)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p, ox, oy):
        """Side view, facing +x: small skull, pointy snout, round ear, white blaze."""
        cx, cy = self.HEAD_C[0] + ox, self.HEAD_C[1] + oy
        fur = self.m["fur"]
        cv.put(_ell(cx - 1.6, cy - 3.3, 1.5, 1.5), self.m["far"], shade_top=1, shade_bottom=0)
        ear = _ell(cx - 2.6, cy - 3.0, 1.6, 1.6)
        skull = _ell(cx, cy, 4.0, 3.5)
        snout = _seg(cx + 1.5, cy + 0.8, cx + 6.0, cy + 2.2, 2.5, 1.2)
        head = skull | snout
        cv.put(ear, fur, shade_top=1, shade_bottom=0)
        cv.put(head, fur, shade_top=1, shade_bottom=1)
        # white cap over the crown, and the blaze running down to the nose
        cap = _ell(cx - 1.2, cy - 3.2, 3.2, 1.6) | _seg(cx + 0.2, cy - 3.4, cx + 5.2, cy + 0.5, 0.55)
        _overlay(cv, cap, head, self.m["stripe"], 1, 1)
        cv.put_flat(_px([(cx + 6.5, cy + 1.6), (cx + 6.5, cy + 2.6), (cx + 5.5, cy + 1.6)]), self.m["nose"].base)
        if p.get("mouth"):
            cv.put_flat(_px([(cx + 3, cy + 3), (cx + 4, cy + 3), (cx + 3, cy + 4)]) & head, self.m["nose"].sh)
        elif p.get("smirk", True):
            cv.put_flat(_px([(cx + 2, cy + 2.4), (cx + 3, cy + 3), (cx + 4, cy + 3)]) & _inner(head, 1, 1), fur.hi)
        self._eye(cv, int(round(cx + 1.2)), int(round(cy - 0.2)), p.get("eye", "open"))

    def _head_front(self, cv, p, ox, oy):
        """Looking straight at the viewer: round face, two ears, blaze down the middle."""
        cx, cy = self.HEAD_C[0] + ox, self.HEAD_C[1] + oy
        fur = self.m["fur"]
        for ex in (-3.3, 3.3):
            cv.put(_ell(cx + ex, cy - 3.2, 1.6, 1.6), fur, shade_top=1, shade_bottom=0)
        head = _ell(cx, cy, 4.3, 3.6) | _ell(cx, cy + 1.8, 2.4, 2.2)
        cv.put(head, fur, shade_top=1, shade_bottom=1)
        blaze = _seg(cx, cy - 4, cx, cy + 1.5, 0.7)
        _overlay(cv, blaze, head, self.m["stripe"], 1, 1)
        x0, y0 = int(math.floor(cx)), int(round(cy))
        cv.put_flat(_px([(x0, y0 + 2), (x0 + 1, y0 + 2)]), self.m["nose"].base)
        # smug grin, off to one side
        cv.put_flat(_px([(x0 - 1, y0 + 3), (x0, y0 + 4), (x0 + 1, y0 + 4), (x0 + 2, y0 + 3), (x0 + 3, y0 + 2)]) & _inner(head, 1, 0), fur.hi)
        light = fur.hi
        pupil = self.m["eyec"].base
        for i, ex in enumerate((x0 - 2, x0 + 3)):
            if p.get("wink") and i == 1:
                cv.put_flat(_px([(ex - 1, y0 - 1), (ex, y0), (ex + 1, y0 - 1)]), light)
                continue
            cv.put_flat(_px([(ex - 1, y0 - 1), (ex, y0 - 1)]), light)
            cv.put_flat(_px([(ex - 1, y0), (ex, y0)]), WHITE)
            cv.put_flat(_px([(ex, y0)]), pupil)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        pitch = p.get("pitch", 0)
        piv = (28.5 + bx, 30.5 + by)
        L = 4.0 + ext - max(0, by)

        def R(x, y):
            return _rot(x + bx, y + by, piv, pitch)

        ox, oy = self.head_origin(p)
        mode = p.get("plume", "up")
        off = p.get("tail", 0) * 0.3 + p.get("wag", 0) + pitch
        t0 = R(15, 25.5)
        tail_front = mode == "fwd"
        # far legs (hind legs swing with the body)
        h1, h2 = R(19.5, 31), R(17, 31.5)
        self._leg(cv, h1[0], h1[1], bf - pitch, L + (2 if pitch else 0), "far")
        self._leg(cv, 30.5 + bx, 31 + by, ff, L, "far")
        if not tail_front:
            self._draw_plume(cv, t0[0], t0[1], mode, off, p.get("quiver", 0))
        # body: a rump hump and a lower chest
        rear = _rell(*R(19.5, 27.5), 6.2, 5.3, pitch)
        front = _rell(*R(26, 29), 5.6, 4.2, pitch)
        nk = R(27.5, 28)
        neck = _seg(nk[0], nk[1], self.HEAD_C[0] - 1 + ox, self.HEAD_C[1] + 0.5 + oy, 3.0)
        body = rear | front | neck
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        sc = R(21.5, 23.6)
        band = _rell(sc[0], sc[1], 8.6, 2.7, pitch)
        n0 = R(26, 24.6)
        band |= _seg(n0[0], n0[1], self.HEAD_C[0] - 1.5 + ox, self.HEAD_C[1] - 2.6 + oy, 1.4)
        _overlay(cv, band, body, self.m["stripe"], 1, 2)
        spots = np.zeros((H, W), dtype=bool)
        for (x, y, rx, ry) in ((16.5, 27, 1.8, 1.2), (21.5, 26.5, 1.7, 1.1), (25.5, 28.2, 1.5, 1.0), (19, 30.2, 1.6, 0.9), (23.5, 31, 1.3, 0.8)):
            spots |= _rell(*R(x, y), rx, ry, pitch)
        _overlay(cv, spots & ~band, body, self.m["spot"], 1, 2)
        # near legs
        self._leg(cv, h2[0], h2[1], bl - pitch, L + (2 if pitch else 0), "fur")
        self._leg(cv, 28 + bx, 31.5 + by, fl, L, "fur")
        if tail_front:
            self._draw_plume(cv, t0[0], t0[1], mode, off, p.get("quiver", 0))
        # scarf at the neck, head on top (a chin band when she looks at the viewer)
        if p.get("face") == "front":
            self._head_front(cv, p, ox, oy)
            fx, fy = int(math.floor(self.HEAD_C[0] + ox)), int(round(self.HEAD_C[1] + oy))
            band = _px([(x, y) for x in range(fx - 3, fx + 4) for y in (fy + 4, fy + 5)])
            band |= _px([(fx - 4, fy + 5), (fx - 5, fy + 6), (fx - 4, fy + 6)])
            cv.put(band, self.m["scarf"], shade_top=0, shade_bottom=1, hard=True)
        else:
            # the head sits right on the shoulders, so the scarf is a collar round
            # the back of the head and under the chin, drawn over the head's edge
            self._head(cv, p, ox, oy)
            hx0, hy0 = int(round(self.HEAD_C[0] + ox)), int(round(self.HEAD_C[1] + oy))
            sx, sy = hx0 - 5, hy0 - 1
            collar = [(x, y) for x in (sx, sx + 1) for y in range(sy, sy + 6)]
            collar += [(x, y) for x in range(sx + 2, sx + 6) for y in (hy0 + 3, hy0 + 4)]
            flap = 1 if p.get("run") else 0
            collar += [(sx - 1, sy + 3), (sx - 1, sy + 4), (sx - 2 - flap, sy + 5)]
            cv.put(_px(collar), self.m["scarf"], shade_top=0, shade_bottom=1, hard=True)
        if p.get("turn"):
            cv.flip_h()

    def hat_point(self, pose: dict):
        x, y = super().hat_point(pose)
        if pose.get("face") == "front":
            x = self.HEAD_C[0] + (x - self.HAT[0]) - 0.5
            y += -0.5
        if pose.get("turn"):
            x = (W - 1) - x
        return x, y

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle, fps, loop = out["idle"]
        idle = [dict(f) for f in idle]
        for i, w in enumerate([0, 3, 6, 3, 0, -3]):
            idle[i]["wag"] = w
        out["idle"] = (idle, fps, loop)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, -5, -15, -10), by=1, plume="wind", tail=10, eye="angry"),
            dict(legs=(25, 15, -25, -15), bx=1, plume="fwd", head="down", eye="closed", smirk=False, mouth=True),
            dict(legs=(5, 0, -5, 0), plume="up", tail=10, eye="angry"),
        ]
        light_air = [
            dict(legs=(40, 30, -40, -30), legs_extra=-1, plume="up", eye="angry", rot=-80, rot_c=(23, 21), dy=-2),
            dict(legs=(60, 50, -60, -50), legs_extra=-1, plume="up", eye="closed", rot=-190, rot_c=(23, 21)),
            dict(legs=(40, 30, -40, -30), legs_extra=-1, plume="up", eye="angry", rot=-315, rot_c=(23, 21), dy=-2),
        ]
        heavy = [
            dict(legs=(-5, 0, 5, 10), plume="up", quiver=1, wag=-5, face="front", hx=-1),
            dict(legs=(-5, 0, 5, 10), plume="up", quiver=-1, wag=5, face="front", hx=-1, wink=True),
            dict(legs=(0, 0, 60, 40), pitch=58, plume="fan", face="front", turn=True, hx=1, hy=1),
            dict(legs=(0, 0, 70, 50), pitch=62, plume="fan", face="front", turn=True, hx=1, hy=1, wink=True, wag=-4),
            dict(legs=(5, 0, -5, 0), plume="up", eye="open"),
        ]
        heavy_air = [
            dict(legs=(30, 20, -30, -20), plume="back", eye="wide", rot=-30, rot_c=(24, 26), dy=-5),
            dict(legs=(-40, -50, -70, -80), legs_extra=-1, plume="back", eye="wide", mouth=True, smirk=False, rot=-54, rot_c=(24, 26), dy=-10),
            dict(legs=(-45, -55, -75, -85), legs_extra=-1, plume="back", eye="closed", rot=-57, rot_c=(24, 26), dy=-10, wag=-4),
            dict(legs=(20, 10, -20, -10), plume="up", eye="open", rot=-15, rot_c=(24, 26), dy=-1),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 8, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== POSSUM
class Possum(_Base):
    """OPHELIA. Plays dead. Is not dead.

    The head is built along its snout direction, so it can tilt, gape and lie
    upside down; the hat point and hat angle come from the same geometry.
    Extra pose keys: snout (head angle in degrees, 0 = level, + tips the nose
    down; neutral 8), gape (1 bite, 2 huge), tongue, bristle (fur stands on
    end), tail_mode ("curl", "whip", "stiff", "up"), arms (front paws raised:
    drawn in front of the chest), dead (lying on its back; 2 = the back leg
    twitches), crouch."""

    key = "possum"
    HEAD_SHIFTS = {"down": (2, 3), "up": (-1, -2), "fwd": (3, 1)}
    HEAD_C = (33.0, 25.5)
    SNOUT0 = 8.0
    HAT = (33, 22)
    materials = {
        "fur": "#9d9aa6", "limb": "#433e4a", "face": "#f4f0e8", "ear": "#2e2934",
        "pink": "#f4a2b2", "tail": "#eba8b4", "tongue": "#e2506e",
    }
    skins = [
        ("CLASSIC", {}),
        ("MIDNIGHT", {"fur": "#45414e", "limb": "#2a2631", "face": "#d9d4de", "ear": "#1f1b25"}),
        ("SNOWY", {"fur": "#ece6d8", "limb": "#b8ae9e", "face": "#fcfaf5", "ear": "#e6aab6"}),
        ("GINGER", {"fur": "#c67c40", "limb": "#6a3e24", "face": "#f6e6d2", "ear": "#4a2a1c"}),
        ("TRASH QUEEN", {"fur": "#ab9dbd", "limb": "#5c4a6e", "face": "#f8eef8", "ear": "#e2489a",
                         "pink": "#ff6ec4", "tail": "#b98ee6", "tongue": "#7ad26a"}),
    ]

    TAILS = {
        "curl": [(0, 0), (-4, 1.2), (-7.5, 1.6), (-9.8, 0.6), (-10.6, -1.4), (-9.6, -3.0), (-8.0, -2.8), (-7.8, -1.6)],
        "whip": [(0, 0), (-4, -1.2), (-6.8, -4.2), (-7.2, -8.2), (-5.2, -11.4), (-2.0, -12.8), (0.8, -12.6)],
        "stiff": [(0, 0), (-2.6, -2.6), (-5.0, -5.4), (-7.0, -8.2)],
        "up": [(0, 0), (-2.4, -3.2), (-3.6, -7.0), (-3.4, -10.4), (-2.0, -12.4), (-0.4, -12.2)],
    }

    # ---------------------------------------------------------------- geometry
    def _hgeom(self, p):
        """(centre x, centre y, snout angle, upside down) of the head in the pre-rotation frame."""
        if p.get("dead"):
            bx, by = p.get("bx", 0), p.get("by", 0)
            return 34.5 + bx, 30.6 + by, -16.0, False
        ox, oy = self.head_origin(p)
        return self.HEAD_C[0] + ox, self.HEAD_C[1] + oy, p.get("snout", self.SNOUT0), False

    @staticmethod
    def _uv(th, flip):
        a = math.radians(th)
        u = (math.cos(a), math.sin(a))
        v = (-math.sin(a), math.cos(a))
        if flip:
            v = (-v[0], -v[1])
        return u, v

    def hat_point(self, pose: dict):
        cx, cy, th, flip = self._hgeom(pose)
        u, v = self._uv(th, flip)
        x, y = cx - v[0] * 3.4, cy - v[1] * 3.4
        if not flip and abs(th - self.SNOUT0) < 1e-6:
            return float(round(x)), float(round(y))
        return round(x, 1), round(y, 1)

    def render_with_hat(self, pose: dict):
        img, hat = super().render_with_hat(pose)
        cx, cy, th, flip = self._hgeom(pose)
        u, v = self._uv(th, flip)
        tilt = math.degrees(math.atan2(-v[0], v[1])) - self.SNOUT0
        if abs(tilt) > 0.5:
            hat[2] = round((hat[2] + (tilt if not pose.get("flip_v") else -tilt)) % 360.0, 1)
        return img, hat

    # ---------------------------------------------------------------- parts
    def _eye(self, cv, x, y, kind):
        if kind == "open":  # beady
            cv.put_flat(_px([(x, y), (x, y + 1)]), INK)
        elif kind == "closed":
            cv.put_flat(_px([(x - 1, y), (x, y + 1), (x + 1, y)]), INK)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1)]), INK)
            cv.put_flat(_px([(x, y)]), WHITE)
        elif kind == "angry":
            cv.put_flat(_px([(x, y), (x, y + 1), (x + 1, y + 1)]), INK)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p):
        cx, cy, th, flip = self._hgeom(p)
        u, v = self._uv(th, flip)

        def P(a, b):
            return cx + u[0] * a + v[0] * b, cy + u[1] * a + v[1] * b

        gape = p.get("gape", 1 if p.get("mouth") else 0)
        ear, face = self.m["ear"], self.m["face"]
        cv.put(_ell(*P(-0.2, -3.9), 1.6, 1.6), ear, shade_top=1, shade_bottom=0)
        jaw_a = 0.0 if not gape else (20.0 if gape == 1 else 38.0)
        skull = _rell(cx, cy, 4.0, 3.5, th) | _rell(*P(1.5, 1.0), 3.2, 2.4, th)
        s0, s1 = P(2.0, 0.6), P(7.2, 1.2 if gape else 1.9)
        snout = _seg(s0[0], s0[1], s1[0], s1[1], 2.4, 0.9)
        head = skull | snout
        if gape:
            # lower jaw hinged at the cheek, dropped by jaw_a
            ja = th + (jaw_a if not flip else -jaw_a)
            ju, jv = self._uv(ja, flip)
            j0 = P(2.2, 1.6)
            j1 = (j0[0] + ju[0] * 4.6 + jv[0] * 0.8, j0[1] + ju[1] * 4.6 + jv[1] * 0.8)
            jaw = _seg(j0[0], j0[1], j1[0], j1[1], 1.3, 0.7)
            maw = cv.poly([P(2.0, 1.0), P(7.6, 1.4), (j1[0] + ju[0], j1[1] + ju[1]), P(2.0, 2.6)])
            cv.put(maw, self.m["tongue"], shade_top=0, shade_bottom=0)
            cv.put(head, face, shade_top=1, shade_bottom=1)
            cv.put(jaw, face, shade_top=0, shade_bottom=1)
            mm = maw & ~head & ~jaw
            cv.put_flat(mm, self.m["tongue"].sh)
            teeth = [P(4.6, 1.9 + (0.5 if gape == 1 else 0.9)), P(6.4, 1.6 + (0.5 if gape == 1 else 0.9))]
            cv.put_flat(mm & _px(teeth), WHITE)
        else:
            cv.put(head, face, shade_top=1, shade_bottom=1)
            m0, m1 = P(3.6, 2.9), P(6.0, 2.4)
            cv.put_flat(_seg(m0[0], m0[1], m1[0], m1[1], 0.5) & _inner(head, 0, 0), INK)
        # grey smudge round the eye, and the round black ear
        ex, ey = P(1.9, -0.7)
        ex, ey = int(round(ex)), int(round(ey))
        if p.get("eye", "open") in ("open", "angry"):
            cv.put_flat(_ell(ex - 0.5, ey + 0.5, 2.0, 1.6) & _inner(head, 1, 1), self.m["fur"].base)
        near_ear = _ell(*P(-2.0, -3.3), 1.9, 1.9)
        cv.put(near_ear, ear, shade_top=1, shade_bottom=0)
        cv.put_flat(_ell(*P(-1.6, -2.9), 0.7, 0.7) & _inner(near_ear, 1, 0), self.m["pink"].sh)
        nx, ny = P(7.7, 1.2 if gape else 1.8)
        cv.put(_ell(nx, ny, 1.1, 1.0), self.m["pink"], shade_top=0, shade_bottom=1)
        self._eye(cv, ex, ey, p.get("eye", "open"))
        if p.get("tongue"):
            t0 = P(5.2, 2.5) if not gape else P(4.5, 2.2)
            tl = min(3.4, FLOOR - 1.0 - t0[1]) if not p.get("rot") else 3.4
            tongue = _seg(t0[0], t0[1], t0[0] + 0.8, t0[1] + max(1.5, tl), 1.0, 0.9)
            cv.put(tongue, self.m["tongue"], shade_top=0, shade_bottom=1)

    def _shag(self, cx, cy, rx, ry, a0=200, a1=340, n=8, bristle=False, deg=0.0):
        """Tufts round the upper outline of an ellipse (spikes when bristling)."""
        m = np.zeros((H, W), dtype=bool)
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * k / (n - 1))
            px, py = math.cos(a) * rx, math.sin(a) * ry
            nx, ny = math.cos(a) / rx, math.sin(a) / ry
            ln = math.hypot(nx, ny)
            nx, ny = nx / ln, ny / ln
            if deg:
                px, py = _rot(px, py, (0, 0), deg)
                nx, ny = _rot(nx, ny, (0, 0), deg)
            x, y = cx + px, cy + py
            if bristle:
                L = 2.6 if k % 2 else 1.8
                m |= _seg(x, y, x + nx * L, y + ny * L, 0.9, 0.5)
            else:
                r = 1.3 if k % 2 else 1.0
                m |= _ell(x + nx * 0.4, y + ny * 0.4, r, r)
        return m

    def _tail(self, cv, x0, y0, mode, swing=0.0, bristle=False):
        pts = [_rot(x0 + dx, y0 + dy, (x0, y0), swing) for dx, dy in self.TAILS[mode]]
        tail = _chain(pts, 1.15, 0.6)
        cv.put(tail, self.m["tail"], shade_top=1, shade_bottom=1)
        # furry base
        root = _seg(pts[0][0], pts[0][1], _lerp(pts[0][0], pts[1][0], 0.6), _lerp(pts[0][1], pts[1][1], 0.6), 1.9, 1.3)
        cv.put(root, self.m["fur"], shade_top=1, shade_bottom=1)
        if bristle:
            cv.put(self._shag(pts[0][0] - 1, pts[0][1], 1.8, 1.8, 90, 360, 5, True), self.m["fur"], shade_top=0, shade_bottom=0)

    def _leg(self, cv, hx, hy, a, L, mat, foot=True, floor=FLOOR):
        L = _clamp_len(hy, L, a, 0.75, floor)
        fx, fy = leg_end(hx, hy, L, a)
        cv.put(_seg(hx, hy, fx, fy, 0.75), self.m[mat], shade_top=0, shade_bottom=0)
        if foot:
            s = math.sin(math.radians(a))
            c = math.cos(math.radians(a))
            # little pink hand / foot, toes forward (or up when the leg points up)
            tx, ty = (fx + 1.3, fy) if c > 0.3 else (fx + s * 1.3, fy + c * 1.3)
            cv.put(_seg(fx, fy, tx, ty, 0.7), self.m["pink"], shade_top=0, shade_bottom=0)
        return fx, fy

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        if p.get("dead"):
            self._draw_dead(cv, p)
            return
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        L = 3.6 + ext - max(0, by)
        AL = 3.6 + p.get("arm_extra", 0) - max(0, by)
        bristle = p.get("bristle", False)
        hcx, hcy, th, _f = self._hgeom(p)
        # far legs
        self._leg(cv, 18 + bx, 31.5 + by, bf, L, "limb")
        if -90 <= ff <= 90:
            self._leg(cv, 28.5 + bx, 31.5 + by, ff, AL, "limb")
        self._tail(cv, 13.5 + bx, 29 + by, p.get("tail_mode", "curl"), -p.get("tail", 0) * 0.35, bristle)
        # shaggy body
        cx, cy = 21 + bx, 28.5 + by
        body = _ell(cx, cy, 8.4, 4.9)
        body |= self._shag(cx, cy - 0.3, 8.2, 4.7, 195, 345, 9, bristle)
        neck = _seg(26.5 + bx, 27.5 + by, hcx - 1.5, hcy + 1.0, 3.0)
        body |= neck
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        ins = _inner(body, 2, 3)
        streaks = np.zeros((H, W), dtype=bool)
        for (x, y) in ((15, 26), (19, 25.5), (23, 26), (17, 29), (21.5, 29.5), (25.5, 28.5)):
            streaks |= _seg(x + bx, y + by, x + bx + 1, y + by + 1.2, 0.45)
        cv.put_flat(streaks & ins, self.m["fur"].sh)
        if ff < -90:  # far arm flung up and back, over the shoulders
            self._leg(cv, 27 + bx, 27.5 + by, ff, AL + 2, "limb", floor=99)
        # near legs
        self._leg(cv, 15.5 + bx, 32 + by, bl, L, "limb")
        if fl <= 90:
            self._leg(cv, 26 + bx, 32 + by, fl, AL, "limb")
        self.scarf(cv, 27 + bx, 23 + by, 29 + bx, 29 + by, knot=(27 + bx, 26 + by), flap=1 if p.get("run") else 0)
        self._head(cv, p)
        # raised front paws come up in front of the chest
        if ff > 90:
            self._leg(cv, 28.5 + bx, 30 + by, ff, AL + 1, "limb", floor=99)
        if fl > 90:
            self._leg(cv, 27 + bx, 30.5 + by, fl, AL + 1, "limb", floor=99)

    def _draw_dead(self, cv, p):
        """Flat on her back, four stiff legs in the air, tongue out."""
        bx, by = p.get("bx", 0), p.get("by", 0)
        twitch = p.get("dead") == 2
        # tail lying limp along the ground
        pts = [(14 + bx, 31.5 + by), (10 + bx, 33.6 + by), (6 + bx, 34.2 + by), (3.2 + bx, 33.2 + by), (2.8 + bx, 31.2 + by), (4.4 + bx, 30.6 + by), (5.0 + bx, 32.0 + by)]
        cv.put(_chain(pts, 1.1, 0.6), self.m["tail"], shade_top=1, shade_bottom=1)
        # far legs up, stiff
        self._leg(cv, 19 + bx, 28 + by, 186, 6, "limb", floor=99)
        self._leg(cv, 28 + bx, 28 + by, 176, 6, "limb", floor=99)
        cx, cy = 21.5 + bx, 31.2 + by
        body = _ell(cx, cy, 8.6, 4.2) | self._shag(cx, cy + 0.2, 8.4, 4.0, 150, 210, 3)
        neck = _seg(28 + bx, 31 + by, 32 + bx, 31 + by, 2.8)
        body |= neck
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        _overlay(cv, _ell(cx + 0.5, cy - 3.4, 5.5, 1.6), body, self.m["face"], 1, 2)  # pale belly up
        # near legs up (one back leg twitches in frame 2)
        self._leg(cv, 16 + bx, 28.5 + by, 146 if twitch else 178, 6 if not twitch else 5, "limb", floor=99)
        self._leg(cv, 25 + bx, 28.5 + by, 184, 6, "limb", floor=99)
        if twitch:
            cv.put_flat(_px([(10 + bx, 22 + by), (9 + bx, 23 + by), (12 + bx, 20 + by), (13 + bx, 19 + by)]) & ~cv.mask_opaque(), INK)
        self.scarf(cv, 29 + bx, 27 + by, 31 + bx, 33 + by)
        self._head(cv, p)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        out["dead"] = ([dict(dead=1, eye="x", tongue=True), dict(dead=2, eye="x", tongue=True)], 6, True)
        spring = dict(bristle=True, gape=2, eye="wide", tail_mode="up", snout=-28, rot=-24, rot_c=(16, 35))
        out["surprise"] = ([dict(spring, legs=(72, -112, 10, 5), arm_extra=2.5, legs_extra=1, by=-2, dy=-1),
                            dict(spring, legs=(58, -128, 20, 10), arm_extra=3.5, legs_extra=2, by=-3, dy=-2)], 8, True)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, -5, -10, -5), bx=-1, hx=-1, snout=-6, eye="angry"),
            dict(legs=(35, 25, -30, -20), bx=2, head="fwd", hx=-1, snout=2, gape=2, eye="angry"),
            dict(legs=(10, 5, -5, 0), eye="angry", gape=0),
        ]
        spin = dict(tail_mode="whip", legs=(50, 40, -50, -40), legs_extra=-1, eye="angry", head="down", hx=-3, snout=30)
        light_air = [
            dict(spin, rot=-70, rot_c=(22, 22), dy=-2),
            dict(spin, rot=-190, rot_c=(22, 22), gape=1),
            dict(spin, rot=-322, rot_c=(22, 22), dy=-5),
        ]
        heavy = [
            dict(legs=(100, -140, 10, 5), eye="closed", snout=-30, gape=1, rot=-22, rot_c=(16, 35), tail=30, bx=3, arm_extra=-1),
            dict(legs=(106, -156, 40, 30), eye="closed", snout=-45, gape=1, rot=-45, rot_c=(16, 35), tail=60, bx=5, dy=-2, arm_extra=-1),
            dict(dead=1, eye="x", tongue=True),
            dict(dead=2, eye="x", tongue=True),
            dict(legs=(20, 10, -10, -5), by=2, head="down", snout=16, eye="open", tail=10),
        ]
        plank = dict(legs=(0, 0, 0, 0), legs_extra=0.5, tail_mode="stiff", eye="x", tongue=True)
        heavy_air = [
            dict(legs=(10, 5, -10, -5), eye="wide", tail_mode="stiff", rot=20, rot_c=(22, 26), dy=-1),
            dict(plank, legs_extra=0, rot=52, rot_c=(22, 25), dy=-6.5),
            dict(plank, legs_extra=0, rot=55, rot_c=(22, 25), dy=-7, dx=1),
            dict(legs=(20, 10, -20, -10), eye="open", rot=15, rot_c=(22, 26), dy=-1, dx=1),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 8, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


ALL = [Sheep, Skunk, Possum]
