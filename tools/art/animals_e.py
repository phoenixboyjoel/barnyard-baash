"""Three more animals: Dog (Biscuit), Donkey (Doug) and Hedgehog (Prickles).

Same conventions as animals.py / animals_c.py: 48x40 cell, facing right, feet
on y=35, a 1-px ink outline, top highlight and bottom shadow, pure magenta
scarf. Heads are placed only by bx/by/hx/hy and the head variant, so
hat_point() lands on the drawn head. Two poses draw the head somewhere the
formula cannot know, and override hat_point(): the dog's tail chase (head
mirrored, looking back) and the hedgehog's rolled-up ball (hat on top of the
ball). The hedgehog also clamps the hat to the top of its dome when it hunches.

Skin notes. fighter.gdshader swaps up to 24 colours by exact match and keeps
two slots for the scarf, so a skin may list at most 22 colours: at most seven
materials. Every colour any material here produces is distinct from every
other one; "pattern" materials (spots, blaze, patches, zebra legs, spike tips)
sit a few RGB units off the colour they hide in, so the default skin looks
plain and the swap can still find them.

Effects drawn after rotation (dirt, breath puffs) go through fx(), so they stay
in cell space whatever the body is doing.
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


def _shift_mask(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(m)
    ys, xs = np.nonzero(m)
    ys, xs = ys + dy, xs + dx
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
    out[ys[ok], xs[ok]] = True
    return out


class _Base(Animal):
    def head_origin(self, p: dict) -> tuple[float, float]:
        sx, sy = self.HEAD_SHIFTS.get(p.get("head", "normal"), (0, 0))
        return p.get("bx", 0) + p.get("hx", 0) + sx, p.get("by", 0) + p.get("hy", 0) + sy

    def fx(self, cv: Canvas, p: dict):
        """Cell-space effects drawn after rotation / flips. Override."""

    def render_with_hat(self, pose: dict):
        img, hat = super().render_with_hat(pose)
        cv = Canvas(W, H)
        cv.px = np.array(img, dtype=np.uint8)
        before = cv.px.copy()
        self.fx(cv, pose)
        if not np.array_equal(before, cv.px):
            img = cv.image()
        return img, hat

    def _speck(self, cv: Canvas, mat, x, y, big):
        if big:
            cv.put(_px([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]), mat, shade_top=1, shade_bottom=0)
        else:
            cv.put(_px([(x, y)]), mat, shade_top=0, shade_bottom=0)


# =========================================================================== DOG
class Dog(_Base):
    """BISCUIT. Good boy. Best boy.

    Material roles (seven at most per skin):
      fur    body, head, near legs          far    far legs
      ear    floppy ears                    chest  muzzle, bib, socks, tail tip
      blaze  forehead stripe (hidden in the default skin)
      spot   dalmatian spots (hidden in the default skin)
    Extra pose keys: flap (ears swing back / up, deg), pant (tongue 0-2),
    tongue (False hides it), bite (jaws open with fangs), rise_r / rise_f (rear /
    front end lifted, px; the legs under a lifted end stretch to stay planted,
    hind_extra / fore_extra adjust), stretch (dive length), chase (head turned
    back snapping at the tail), dirt (1-2 digging, 3-4 bursting out)."""

    key = "dog"
    HEAD_SHIFTS = {"down": (2, 4), "up": (-1, -3), "fwd": (2, 1)}
    HAT = (32, 11)
    MOUTH = (40, 20)  # front of the mouth in the neutral pose (cell px)
    X0 = -1  # the whole rig is drawn 1 px left of its design coordinates
    materials = {
        "fur": "#c9955b", "far": "#a3723f", "ear": "#7a4b2d", "chest": "#f1dcb3",
        "blaze": "#c9955f", "spot": "#cd955b", "nose": "#3b2d34", "tongue": "#f27b93",
        "dirt": "#8e5c34",
    }
    skins = [
        ("BISCUIT", {}),
        ("BORDER COLLIE", {"fur": "#2f2b36", "far": "#221e28", "ear": "#2a2630", "spot": "#2f2b37",
                           "chest": "#f4f0e8", "blaze": "#f4f0e9"}),
        ("DALMATIAN", {"fur": "#f3f0e8", "far": "#d1ccc2", "ear": "#34303a", "spot": "#2e2a34",
                       "chest": "#f7f4ee", "blaze": "#f3f0e9"}),
        ("CHOCOLATE", {"fur": "#6d4531", "far": "#523222", "ear": "#48291c", "chest": "#8c6048",
                       "blaze": "#6d4532", "spot": "#6d4533", "nose": "#5a3634"}),
        ("CORGI", {"fur": "#e3893a", "far": "#bb6926", "ear": "#c5702c", "chest": "#f7f1e5",
                   "blaze": "#f7f1e6", "spot": "#e3893b"}),
    ]

    # ---------------------------------------------------------------- parts
    def _leg(self, cv, hx, hy, a, L, mat):
        L = max(1.0, L)
        ca = math.cos(math.radians(a))
        if ca > 0.05 and hy < 34:  # paws stop at the ground
            L = max(1.0, min(L, (34.0 - hy) / ca))
        fx, fy = leg_end(hx, hy, L, a)
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        leg = _seg(hx, hy, fx, fy, 1.25)
        paw = _ell(fx + 0.7 * c, fy - 0.7 * s, 1.8, 1.25)
        m = leg | paw
        cv.put(m, self.m[mat], shade_top=0, shade_bottom=1)
        sock = _seg(fx - s * 1.8, fy - c * 1.8, fx + c, fy - s, 2.2)
        if mat == "far":
            cv.put_flat(sock & m & _inner(m, 0, 1), self.m["chest"].sh)
        else:
            _overlay(cv, sock, m, self.m["chest"], 0, 1)
        return fx, fy

    def _tail(self, bx, by, t, rise=0.0, s=0.0):
        base = (14.0 + bx - s, 22.8 + by - rise)
        d1 = _up(-55 + t * 0.4)
        p1 = (base[0] + d1[0] * 3.0, base[1] + d1[1] * 3.0)
        d2 = _up(-20 + t)
        p2 = (p1[0] + d2[0] * 3.4, p1[1] + d2[1] * 3.4)
        return _chain([base, p1, p2], 1.9, 1.2), p2

    @staticmethod
    def _ear_mask(x, y, deg, ln=6.8):
        d = _up(deg)
        k = (x + d[0] * 2.2, y + d[1] * 2.2)
        tip = (x + d[0] * ln, y + d[1] * ln)
        return _seg(x, y, k[0], k[1], 1.5, 1.8) | _seg(k[0], k[1], tip[0], tip[1], 1.8, 2.25)

    def _eye(self, cv, x, y, kind):
        x, y = int(round(x)), int(round(y))
        if kind == "open":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), INK)
            cv.put_flat(_px([(x, y - 1)]), WHITE)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 2), (x, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1)]), INK)
            cv.put_flat(_px([(x, y - 2), (x - 1, y + 1)]), WHITE)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1)]), INK)
            cv.put_flat(_px([(x, y)]), WHITE)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
        elif kind == "closed":  # happy ^
            cv.put_flat(_px([(x - 2, y + 1), (x - 1, y), (x, y), (x + 1, y + 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p, ox, oy):
        flap = p.get("flap", 0)
        mouth = bool(p.get("mouth") or p.get("bite"))
        # far ear peeks out behind when it flaps
        cv.put(self._ear_mask(35.2 + ox, 12.3 + oy, 200 + flap * 1.1, 5.8), self.m["ear"], shade_top=1, shade_bottom=1)
        if mouth:
            jaw = _seg(35 + ox, 21.8 + oy, 40.6 + ox, 22.8 + oy, 1.4)
            cv.put(jaw, self.m["fur"], shade_top=0, shade_bottom=1)
            _overlay(cv, _XX >= 36.5 + ox, jaw, self.m["chest"], 0, 1)
            maw = _poly(cv, [(34.5, 19.5), (43.5, 19.5), (42, 21.5), (35, 21.5)], ox, oy)
            cv.put_flat(maw, INK)
        skull = _ell(33.5 + ox, 16.2 + oy, 6.0, 5.3)
        muzzle = _ell(38.8 + ox, 18.4 + oy, 4.2, 2.2) if mouth else _ell(38.8 + ox, 19.0 + oy, 4.2, 2.8)
        head = skull | muzzle
        cv.put(head, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, (_XX >= 36.5 + ox) & (_YY >= 17.5 + oy), head, self.m["chest"], 1, 1)
        _overlay(cv, _seg(36.8 + ox, 17.6 + oy, 35.4 + ox, 10.5 + oy, 0.9), head, self.m["blaze"], 1, 1)
        _overlay(cv, _ell(32.5 + ox, 13.2 + oy, 1.6, 1.2) | _ell(34.0 + ox, 19.4 + oy, 1.1, 0.9) | _ell(37.2 + ox, 12.6 + oy, 0.9, 0.8), head, self.m["spot"], 1, 1)
        # big black nose
        nose = _ell(42.3 + ox, 17.5 + oy, 1.6, 1.2)
        cv.put(nose, self.m["nose"], shade_top=1, shade_bottom=0)
        if mouth:
            if p.get("bite"):
                cv.put_flat(_px([(41 + ox, 20 + oy), (39 + ox, 21 + oy)]), WHITE)
            elif p.get("tongue", True):
                tg = _seg(38.6 + ox, 21 + oy, 39.4 + ox, 23.5 + oy + p.get("pant", 0) * 0.7, 1.15)
                cv.put(tg, self.m["tongue"], shade_top=0, shade_bottom=1)
                cv.put_flat(_px([(39 + ox, 21 + oy)]) & tg, self.m["tongue"].sh)
        else:
            cv.put_flat(_px([(x + ox, y + oy) for x, y in [(36, 20), (37, 21), (38, 21), (39, 21), (40, 20), (41, 20)]]), INK)
            if p.get("tongue", True):
                tg = _seg(38.5 + ox, 21.6 + oy, 38.8 + ox, 22.4 + oy + p.get("pant", 0) * 0.8, 1.15)
                cv.put(tg, self.m["tongue"], shade_top=0, shade_bottom=1)
                cv.put_flat(_px([(39 + ox, 22 + oy)]) & tg, self.m["tongue"].sh)
        self._eye(cv, 36 + ox, 15 + oy, p.get("eye", "open"))
        # near ear: floppy, hangs down the side of the head
        ear = self._ear_mask(30.6 + ox, 12.4 + oy, 188 + flap)
        cv.put(ear, self.m["ear"], shade_top=1, shade_bottom=1)

    def _dirt(self, cv, kind):
        d = self.m["dirt"]
        spots = {
            1: [(22, 17, 1), (16, 14, 0), (11, 19, 1), (8, 13, 0), (13, 9, 0), (5, 18, 0), (27, 20, 0)],
            2: [(19, 12, 1), (13, 15, 0), (9, 11, 1), (15, 20, 0), (5, 14, 0), (24, 16, 0), (10, 22, 0)],
            3: [(39, 26, 1), (43, 21, 0), (42, 29, 0), (9, 27, 1), (6, 22, 0), (12, 31, 0), (45, 25, 0)],
            4: [(41, 30, 0), (43, 27, 1), (39, 33, 0), (7, 31, 0), (4, 27, 1), (10, 33, 0)],
        }.get(kind, [])
        for x, y, big in spots:
            self._speck(cv, d, x, y, big)
        if kind in (1, 2):
            # the hole he is excavating, and the pile behind it
            pile = (_ell(35, 36.5, 5.5, 2.8) & (_YY <= GROUND))
            cv.put(pile, d, shade_top=1, shade_bottom=0)
            cv.put_flat(_px([(33, 34), (36, 34), (38, 35)]) & pile, d.sh)
        elif kind == 3:
            rim = (_ell(24, 37, 10, 3.2) & (_YY <= GROUND)) & ~_ell(24, 37, 6, 2.2)
            cv.put(rim, d, shade_top=1, shade_bottom=0)

    def fx(self, cv, p):
        if p.get("dirt"):
            self._dirt(cv, p["dirt"])

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0) + self.X0, p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        s = p.get("stretch", 0)
        rr, rf = p.get("rise_r", 0), p.get("rise_f", 0)
        sq = max(0, by)
        ox, oy = self.head_origin(p)
        ox += self.X0
        L = 5 + ext - sq
        Lh = L + rr + p.get("hind_extra", 0)
        Lf = L + rf + p.get("fore_extra", 0)
        hip_r = (16.5 + bx - s, 29 + by - rr)
        hip_f = (27.0 + bx + s * 0.5, 29 + by - rf)
        # tail and far legs behind everything
        chase = p.get("chase")
        if chase:
            tx, ty = self._chase_shift(p)
            ox, oy = bx, by
            neck_to = (15.0 + tx, 19.0 + ty)
            pts = [(14 + bx, 23 + by), (11.5 + bx, 19 + by), (12.5 + bx, 15.2 + by), (15.8 + bx, 14.8 + by)]
            tail, tip = _chain(pts, 1.9, 1.2), pts[-1]
        else:
            tail, tip = self._tail(bx, by, p.get("tail", 0), rr, s)
            neck_to = (31.5 + ox, 19.0 + oy)
        cv.put(tail, self.m["fur"], shade_top=1, shade_bottom=1)
        _overlay(cv, _ell(tip[0], tip[1], 1.7, 1.7), tail, self.m["chest"], 1, 1)
        self._leg(cv, hip_r[0] + 2, hip_r[1], bf, Lh, "far")
        self._leg(cv, hip_f[0] + 2, hip_f[1], ff, Lf, "far")
        # chunky barrel + deep chest + neck as one silhouette
        rc = (18.0 + bx - s, 25.0 + by - rr)
        fc = (25.8 + bx + s * 0.5, 24.8 + by - rf)
        body = _seg(rc[0], rc[1], fc[0], fc[1], 5.5)
        body |= _ell(fc[0] + 1.4, fc[1] + 0.5, 4.3, 5.2)
        body |= _seg(fc[0] + 1.5, fc[1] - 1.5, neck_to[0], neck_to[1], 3.5)
        cv.put(body, self.m["fur"], shade_top=1, shade_bottom=2)
        spots = _ell(rc[0] - 1, rc[1] - 2, 2.2, 1.6) | _ell(rc[0] + 5, rc[1] + 1.5, 1.8, 1.4) | _ell(fc[0] - 1.5, fc[1] - 3, 1.6, 1.2) | _ell(rc[0] + 2, rc[1] + 4, 1.4, 1.0)
        _overlay(cv, spots, body, self.m["spot"], 1, 2)
        _overlay(cv, _ell(fc[0] + 4.4, fc[1] + 2.5, 2.6, 4.4), body, self.m["chest"], 1, 2)
        # near legs (a digging front paw comes in front of the face)
        self._leg(cv, hip_r[0], hip_r[1] + 0.5, bl, Lh, "fur")
        if not p.get("paw_front"):
            self._leg(cv, hip_f[0], hip_f[1] + 0.5, fl, Lf, "fur")
        # collar scarf at the base of the neck
        x0 = int(round(fc[0] + 2.2 - max(0, oy - by - 2) * 0.5))
        y0 = int(round(fc[1] - 5 + max(0, oy - by + rf) * 0.4))
        y1 = int(round(fc[1] + 1))
        self.scarf(cv, x0, y0, x0 + 2, max(y1, y0 + 4), knot=(x0, y0 + 3), flap=1 if p.get("run") else 0)
        if chase:
            self._chase_head(cv, p)
        else:
            self._head(cv, p, ox, oy)
        if p.get("paw_front"):
            self._leg(cv, hip_f[0], hip_f[1] + 0.5, fl, Lf, "fur")

    def _chase_shift(self, p) -> tuple[int, int]:
        """Tail chase: the head is drawn at the neutral spot, mirrored, then moved by this."""
        return int(round(13.5 + p.get("bx", 0) + self.X0)), int(round(-1.5 + p.get("by", 0)))

    def _chase_head(self, cv, p):
        tmp = Canvas(W, H)
        self._head(tmp, p, 0, 0)
        tx, ty = self._chase_shift(p)
        arr = np.roll(np.roll(tmp.px[:, ::-1], ty, axis=0), tx, axis=1)
        sel = arr[:, :, 3] > 0
        cv.px[sel] = arr[sel]
        cv.untag(sel)

    def hat_point(self, pose: dict) -> tuple[float, float]:
        if pose.get("chase"):
            tx, ty = self._chase_shift(pose)
            return (47 - self.HAT[0] + tx, self.HAT[1] + ty)
        return super().hat_point(pose)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle = [dict(f) for f in out["idle"][0]]
        for i, f in enumerate(idle):
            f["pant"] = (0, 1, 2, 1, 0, 0)[i]
            f["tail"] = (-20, 15, -20, 15, -20, 15)[i]
        out["idle"] = (idle, 6, True)
        for i, f in enumerate(out["run"][0]):
            f["flap"] = (35, 55, 45, 35, 55, 45)[i]
            f["pant"] = 1
            f["tail"] = -35 + (i % 2) * 20
        for f in out["jump"][0]:
            f["flap"] = 70
        for i, f in enumerate(out["fall"][0]):
            f["flap"] = (85, 95)[i]
        out["hurt"][0][0]["flap"] = 90
        for f in out["tumble"][0]:
            f["flap"] = 80
        for f in out["held"][0]:
            f["flap"] = 40
        for i, f in enumerate(out["dance"][0]):
            f["flap"] = (70, 0, 70, 0)[i]
            f["pant"] = 2
            f["tail"] = (-30, 20, -30, 20)[i]
        out["dig"] = (self.dig_poses(), 10, True)
        return out

    def dig_poses(self) -> list[dict]:
        base = dict(rise_r=4, rise_f=-2, head="down", hx=1, hy=3, eye="wide", tongue=False, flap=-10, paw_front=True)
        return [
            dict(base, legs=(50, -30, 12, 8), fore_extra=1, tail=35, dirt=1),
            dict(base, legs=(-25, 45, 12, 8), fore_extra=1, tail=0, dirt=2),
        ]

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, 0, -5, 0), bx=-1, hx=-1, eye="angry", tongue=False, flap=10, tail=10),
            dict(legs=(35, 15, -20, -10), bx=1, head="fwd", bite=True, eye="angry", flap=40, tail=30),
            dict(legs=(10, 5, -5, 0), hx=1, eye="angry", tongue=False, tail=0),
        ]
        chase = dict(chase=True, by=-2, legs_extra=-1, flap=30)
        light_air = [
            dict(chase, legs=(60, 50, -60, -50), eye="wide", rot=-30, rot_c=(23, 22)),
            dict(chase, legs=(75, 65, -75, -65), eye="angry", bite=True, rot=-170, rot_c=(23, 22)),
            dict(chase, legs=(60, 50, -60, -50), eye="wide", mouth=True, rot=-310, rot_c=(23, 22)),
        ]
        dig = self.dig_poses()
        heavy = [
            dig[0],
            dig[1],
            dict(legs=(80, 60, -10, -5), fore_extra=-7, rise_f=5, by=-1, head="up", mouth=True, pant=2, eye="closed", flap=45, tail=40, dirt=3),
            dict(legs=(70, 50, -5, -5), fore_extra=-7, rise_f=4, head="up", mouth=True, pant=2, eye="wide", flap=15, tail=-20, dirt=4),
            dict(legs=(5, 0, -5, 0), eye="open", pant=1, tail=20),
        ]
        heavy_air = [
            dict(legs=(60, 50, 60, 50), legs_extra=-1, by=-2, eye="wide", flap=70, tail=20, rot=-10, rot_c=(24, 26)),
            dict(legs=(100, 92, -95, -88), legs_extra=1, fore_extra=2, paw_front=True, stretch=2, bx=-1, head="fwd", mouth=True, pant=1, eye="angry", flap=65, tail=-45, rot=24, rot_c=(24, 26)),
            dict(legs=(106, 96, -92, -84), legs_extra=1, fore_extra=2, paw_front=True, stretch=2, bx=-1, head="fwd", mouth=True, pant=2, eye="angry", flap=80, tail=-35, rot=26, rot_c=(24, 26)),
            dict(legs=(30, 20, -30, -20), eye="open", flap=40),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 14, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== DONKEY
class Donkey(_Base):
    """DOUG. Stubborn. Will not move. Will kick.

    Material roles:
      coat   body, head, near legs          far    far legs, far ear
      pale   muzzle, belly, inner ear, eye ring
      mane   mane, dorsal stripe, ear tips, tail tuft
      patch  pinto patches (hidden in the default skin)
      zebra / zebra_far  leg stripes (hidden in the default skin)
    Extra pose keys: ears (deg, negative pins them back; they also sweep back on
    their own near the cell top), bray (big open mouth), brace (legs stretch so
    the hooves stay planted at any angle), puff (1-2 breath from the nose)."""

    key = "donkey"
    HEAD_SHIFTS = {"down": (1, 5), "up": (-1, -3), "fwd": (2, 2)}
    HAT = (34, 12)
    MOUTH = (42, 20)  # front of the mouth in the neutral pose (cell px)
    X0 = -3  # the whole rig is drawn 3 px left of its design coordinates
    materials = {
        "coat": "#928577", "far": "#716558", "pale": "#ece4d6", "mane": "#3e3338",
        "hoof": "#56494a", "patch": "#958577", "zebra": "#928a77", "zebra_far": "#71655e",
        "tongue": "#e0788a", "puff": "#e6eef3",
    }
    skins = [
        ("CLASSIC", {}),
        ("CHESTNUT", {"coat": "#9a5637", "far": "#793f26", "pale": "#efdcc6", "mane": "#3f2420",
                      "patch": "#9a5638", "zebra": "#9a5639", "zebra_far": "#793f27"}),
        ("CREAM", {"coat": "#e6d9bc", "far": "#c6b89a", "pale": "#fbf6ec", "mane": "#a88a68",
                   "patch": "#e6d9bd", "zebra": "#e6d9be", "zebra_far": "#c6b89b"}),
        ("SPOTTED", {"coat": "#f1ece3", "far": "#d0c8bb", "pale": "#faf7f1", "mane": "#6a4630",
                     "patch": "#8e5a38", "zebra": "#f1ece4", "zebra_far": "#d0c8bc"}),
        ("ZONKEY", {"coat": "#a19ea4", "far": "#7f7c84", "pale": "#eeebe6", "mane": "#29252d",
                    "zebra": "#2c2830", "zebra_far": "#221e27", "patch": "#a19ea5"}),
    ]

    # ---------------------------------------------------------------- parts
    def _leg(self, cv, hx, hy, a, L, mat, zebra):
        L = max(1.0, L)
        fx, fy = leg_end(hx, hy, L, a)
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        leg = _seg(hx, hy, fx, fy, 1.2)
        cv.put(leg, self.m[mat], shade_top=0, shade_bottom=0)
        proj = (_XX - hx) * s + (_YY - hy) * c
        bands = np.zeros_like(leg)
        for t in (0.3, 0.5, 0.7):
            bands |= np.abs(proj - L * t) < 0.55
        cv.put_flat(bands & leg, self.m[zebra].base)
        hoof = leg & (proj >= L - 1.3)
        cv.put_flat(hoof, self.m["hoof"].base)
        cv.put_flat(hoof & (proj >= L - 0.3), self.m["hoof"].sh)
        return fx, fy

    @staticmethod
    def _ear_masks(x, y, deg, ln):
        d = _up(deg)
        m = (x + d[0] * ln * 0.42, y + d[1] * ln * 0.42)
        tip = (x + d[0] * ln, y + d[1] * ln)
        ear = _seg(x, y, m[0], m[1], 1.5, 2.1) | _seg(m[0], m[1], tip[0], tip[1], 2.1, 0.45)
        inner = _seg(x + d[0] * 1.5 + 0.4, y + d[1] * 1.5, x + d[0] * (ln - 3.2) + 0.4, y + d[1] * (ln - 3.2), 0.75)
        tipz = _ell(tip[0], tip[1], 2.8, 2.8)
        return ear, inner, tipz

    def _ears(self, cv, ox, oy, theta):
        while True:
            far = self._ear_masks(38.0 + ox, 12.8 + oy, theta + 16, 9.5)
            near = self._ear_masks(35.2 + ox, 13.2 + oy, theta - 24, 10.5)
            rows = np.where((far[0] | near[0]).any(axis=1))[0]
            if theta <= -80 or not len(rows) or rows.min() >= 2:
                break
            theta -= 5
        return far, near

    def _eye(self, cv, x, y, kind):
        x, y = int(round(x)), int(round(y))
        if kind == "open":  # sleepy-grumpy: heavy lid over a half eye
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y)]), INK)
            cv.put_flat(_px([(x - 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y + 1)]), INK)
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), self.m["coat"].sh)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x - 1, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x, y + 1)]), INK)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x + 1, y)]), INK)
        elif kind == "closed":  # squeezed shut
            cv.put_flat(_px([(x - 2, y - 1), (x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1)]), INK)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(_px([(x, y), (x, y + 1)]), INK)
        else:
            self.eye(cv, x, y, kind)

    def _head(self, cv, p, ox, oy):
        bray = p.get("bray") or p.get("mouth")
        far, near = self._ears(cv, ox, oy, p.get("ears", 0.0))
        cv.put(far[0], self.m["far"], shade_top=1, shade_bottom=0)
        _overlay(cv, far[2], far[0], self.m["mane"], 1, 0)
        if bray:
            jaw = _seg(38.5 + ox, 21 + oy, 43.2 + ox, 23.2 + oy, 1.6)
            cv.put(jaw, self.m["coat"], shade_top=0, shade_bottom=1)
            _overlay(cv, _XX >= 40.5 + ox, jaw, self.m["pale"], 0, 1)
            maw = _poly(cv, [(37.5, 19), (45.5, 18.5), (44.5, 22), (38.5, 21.5)], ox, oy)
            cv.put_flat(maw, INK)
            cv.put_flat(_px([(40 + ox, 21 + oy), (41 + ox, 21 + oy), (42 + ox, 21 + oy)]), self.m["tongue"].base)
        skull = _ell(37 + ox, 16 + oy, 4.6, 4.2)
        if bray:
            muzzle = _seg(39 + ox, 17.2 + oy, 42.8 + ox, 17.4 + oy, 2.4)
        else:
            muzzle = _seg(39 + ox, 17.8 + oy, 42.5 + ox, 18.6 + oy, 2.9)
        head = skull | muzzle
        cv.put(head, self.m["coat"], shade_top=1, shade_bottom=1)
        _overlay(cv, _ell(37 + ox, 12.5 + oy, 3.0, 1.5), head, self.m["patch"], 1, 1)
        _overlay(cv, _XX >= 41 + ox, head, self.m["pale"], 1, 1)
        # nostril and the set, grumpy mouth
        cv.put_flat(_px([(44 + ox, 16 + oy), (44 + ox, 17 + oy)]), INK)
        if bray:
            cv.put_flat(_px([(42 + ox, 19 + oy), (43 + ox, 19 + oy), (44 + ox, 19 + oy)]), WHITE)
        else:
            cv.put_flat(_px([(x + ox, y + oy) for x, y in [(45, 20), (44, 20), (43, 20), (42, 20), (41, 21)]]), INK)
        ek = p.get("eye", "open")
        ex, ey = 38.5 + ox, 15 + oy
        if ek in ("open", "angry", "wide"):
            ring = _ell(ex - 0.3, ey + 0.4, 2.4, 2.2) & _inner(head, 1, 0)
            cv.put_flat(ring, self.m["pale"].base)
        self._eye(cv, ex, ey, ek)
        # near ear on top: pale inside, dark tip
        cv.put(near[0], self.m["coat"], shade_top=1, shade_bottom=0)
        cv.put_flat(near[1] & _inner(near[0], 1, 0), self.m["pale"].base)
        _overlay(cv, near[2], near[0], self.m["mane"], 1, 0)

    def _puff(self, cv, k, p):
        """Angry snort from the nostril (unrotated poses only)."""
        ox, oy = self.head_origin(p)
        nx, ny = 44 + ox + self.X0, 16.5 + oy
        if k == 1:
            m = _ell(nx + 2.5, ny + 7.0, 1.6, 1.3)
        else:
            m = _ell(nx + 1.6, ny + 7.8, 2.0, 1.6) | _ell(nx + 4.2, ny + 6.2, 1.3, 1.1)
        m &= (_XX <= W - 3) & (_YY <= GROUND - 1)
        cv.put(m & ~Canvas.dilate(cv.mask_opaque()), self.m["puff"], shade_top=1, shade_bottom=1)

    def fx(self, cv, p):
        if p.get("puff"):
            self._puff(cv, p["puff"], p)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0) + self.X0, p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        sq = max(0, by)
        ox, oy = self.head_origin(p)
        ox += self.X0
        hip_y = 26 + by
        L = 8 + ext - sq

        def ln(a):
            if p.get("brace"):
                return (34 - hip_y) / max(0.3, math.cos(math.radians(a)))
            return L

        # tufted tail
        t = math.radians(p.get("tail", 0))
        tx, ty = 12.5 + bx, 19.5 + by
        tip = (tx - 2.5 - math.sin(t) * 3.5, ty + 8.0 - abs(math.sin(t)) * 2.5)
        cv.put(_chain([(tx, ty), (tx - 2.2 - math.sin(t) * 1.5, ty + 3.5), tip], 0.8, 0.7), self.m["coat"], shade_top=0, shade_bottom=0)
        cv.put(_ell(tip[0], tip[1] + 1.0, 1.4, 2.1), self.m["mane"], shade_top=1, shade_bottom=1)
        self._leg(cv, 18 + bx, hip_y, bf, ln(bf), "far", "zebra_far")
        self._leg(cv, 31 + bx, hip_y, ff, ln(ff), "far", "zebra_far")
        # barrel body + thick neck
        body = cv.rrect(12 + bx, 17 + by, 33 + bx, 28 + by, 5)
        body |= _seg(29 + bx, 21.5 + by, 35 + ox, 16.5 + oy, 3.8)
        cv.put(body, self.m["coat"], shade_top=1, shade_bottom=2)
        pats = _ell(17 + bx, 20.5 + by, 3.8, 3.0) | _ell(25.5 + bx, 24.5 + by, 3.2, 2.2) | _ell(31 + bx, 19.5 + by, 2.0, 2.5)
        _overlay(cv, pats, body, self.m["patch"], 1, 2)
        _overlay(cv, (_YY >= 25.5 + by) & (_XX <= 32 + bx), body, self.m["pale"], 1, 2)
        # dorsal stripe and shoulder cross
        stripe = (_inner(body, 1, 0) & ~_inner(body, 2, 0)) & (_XX >= 14 + bx) & (_XX <= 27 + bx)
        stripe |= _px([(26 + bx, 19 + by), (26 + bx, 20 + by), (26 + bx, 21 + by)]) & body
        cv.put_flat(stripe, self.m["mane"].base)
        self._leg(cv, 15 + bx, hip_y, bl, ln(bl), "coat", "zebra")
        self._leg(cv, 28 + bx, hip_y, fl, ln(fl), "coat", "zebra")
        # short upright mane along the neck top
        a0 = (29 + bx, 21.5 + by)
        a1 = (35 + ox, 16.5 + oy)
        dx, dy = a1[0] - a0[0], a1[1] - a0[1]
        dl = math.hypot(dx, dy) or 1.0
        nx, ny = dy / dl, -dx / dl
        if ny > 0:
            nx, ny = -nx, -ny
        m0 = (a0[0] + nx * 2.8 - dx / dl * 1.5, a0[1] + ny * 2.8 - dy / dl * 1.5)
        m1 = (a1[0] + nx * 2.8, a1[1] + ny * 2.8)
        mane = _seg(m0[0], m0[1], m1[0], m1[1], 1.25)
        for k in range(4):
            tt = 0.15 + 0.25 * k
            cx, cy = m0[0] + (m1[0] - m0[0]) * tt, m0[1] + (m1[1] - m0[1]) * tt
            mane |= _seg(cx, cy, cx + nx * 2.3 - 0.4, cy + ny * 2.3, 0.7)
        cv.put(mane, self.m["mane"], shade_top=1, shade_bottom=0)
        # scarf round the neck, below the mane
        sx = int(round(29.5 + bx + (ox - bx) * 0.15))
        y0 = int(round(19 + by + max(0, oy - by) * 0.4))
        self.scarf(cv, sx, y0, sx + 2, 26 + by, knot=(sx, y0 + 3), flap=1 if p.get("run") else 0)
        self._head(cv, p, ox, oy)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle = [dict(f) for f in out["idle"][0]]
        for i, f in enumerate(idle):
            f["ears"] = (0, 0, -6, -6, 0, 4)[i]
        out["idle"] = (idle, 5, True)
        for f in out["run"][0]:
            f["ears"] = -18
        for f in out["jump"][0]:
            f["ears"] = -30
        for f in out["fall"][0]:
            f["ears"] = 10
        out["hurt"][0][0]["ears"] = -40
        for f in out["tumble"][0]:
            f["ears"] = -40
        for f in out["dizzy"][0]:
            f["ears"] = -35
        for i, f in enumerate(out["dance"][0]):
            f["ears"] = (-20, 0, -20, 0)[i]
            f["eye"] = "closed" if f.get("eye") == "closed" else "open"
        out["plant"] = (self.plant_poses(), 8, True)
        return out

    def plant_poses(self) -> list[dict]:
        base = dict(legs=(42, 32, -40, -30), brace=True, by=1, head="down", hx=-1, hy=-1, ears=-75, eye="angry", tail=-10)
        return [dict(base, puff=1), dict(base, bx=1, hx=-2, puff=2, tail=10)]

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-5, 0, -5, 0), bx=-1, hx=-1, head="up", eye="angry", ears=-30),
            dict(legs=(25, 15, -20, -10), bx=1, head="fwd", eye="closed", ears=-60),
            dict(legs=(5, 0, -5, 0), eye="angry", ears=-20),
        ]
        light_air = [
            dict(legs=(40, 30, -40, -30), head="up", hy=1, eye="angry", ears=-60, rot=-10, rot_c=(24, 26), dy=1),
            dict(legs=(60, 50, -50, -40), head="down", hx=1, eye="closed", ears=-70, mouth=True, rot=18, rot_c=(24, 26)),
            dict(legs=(40, 30, -40, -30), eye="angry", ears=-30),
        ]
        heavy = [
            dict(legs=(15, 10, 25, 20), by=1, head="down", eye="angry", ears=-80, tail=-20),
            dict(legs=(20, 15, 35, 28), by=2, bx=1, head="down", hx=1, eye="angry", ears=-80, tail=-30),
            dict(legs=(10, 5, -62, -78), legs_extra=1, head="down", eye="closed", ears=-70, bray=True, tail=40, rot=12, rot_c=(29, 35)),
            dict(legs=(105, 85, 12, 6), eye="angry", ears=-70, bray=True, tail=-20, hy=2, rot=-16, rot_c=(14, 35)),
            dict(legs=(5, 0, -5, 0), head="down", eye="open", ears=-10),
        ]
        heavy_air = [
            dict(legs=(40, 30, -40, -30), legs_extra=-1, by=-1, eye="angry", ears=-60, tail=-20),
            dict(legs=(58, 42, -62, -46), eye="closed", bray=True, head="up", ears=-30, tail=40, rot=-8, rot_c=(24, 26), dy=2),
            dict(legs=(35, 18, -100, -82), eye="closed", bray=True, ears=-45, tail=-30, rot=12, rot_c=(24, 26)),
            dict(legs=(30, 20, -30, -20), eye="open", ears=-10),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== HEDGEHOG
class Hedgehog(_Base):
    """PRICKLES. Small, round, pointy.

    Material roles:
      spike  the spiky coat             tip / tip2  alternating spike tips
      face   face and belly             nose, feet (also the cheek blush), eyec
    Extra pose keys: bristle (longer spikes), hunch (0-1 rounder body, the half
    curl), sniff (nose twitch), ball (rolled up; spin = clockwise degrees)."""

    key = "hedgehog"
    HEAD_SHIFTS = {"down": (1, 2), "up": (0, -2), "fwd": (2, 0)}
    HAT = (27, 24)
    MOUTH = (33, 32)  # front of the mouth in the neutral pose (cell px)
    BALL_R = 4.8
    materials = {
        "spike": "#7c5a3e", "tip": "#e8d4ae", "tip2": "#e8d4b3", "face": "#f3e3c6",
        "nose": "#3c2c33", "feet": "#f2a2ad", "eyec": "#2b1f26",
    }
    skins = [
        ("CLASSIC", {}),
        ("ALBINO", {"spike": "#f1ede6", "tip": "#fffdf8", "tip2": "#fffdf8", "face": "#fbe7e6",
                    "nose": "#e8889a", "feet": "#f7b3bd", "eyec": "#d8344c"}),
        ("CINNAMON", {"spike": "#b8692f", "tip": "#f6dcae", "tip2": "#f6dcae", "face": "#f8ead2"}),
        ("SALT AND PEPPER", {"spike": "#5b545d", "tip": "#f5f2ec", "tip2": "#27232b"}),
        ("PUNK", {"spike": "#6e4c34", "tip": "#72f24a", "tip2": "#72f24a", "eyec": "#1c1620"}),
    ]

    # ---------------------------------------------------------------- parts
    def _spikes(self, cx, cy, rx, ry, a0, a1, n, sl, lean=12.0, skip=None):
        """Spike triangles round an ellipse from angle a0 to a1 (0 = +x, 90 = up)."""
        spikes = np.zeros((H, W), dtype=bool)
        tips = []
        step = (a1 - a0) / n
        for k in range(n):
            a = a0 + step * (k + 0.5)
            if skip is not None and skip(a):
                continue
            b0, b1 = math.radians(a - step * 0.62), math.radians(a + step * 0.62)
            tr = math.radians(a + lean)
            p0 = (cx + rx * 0.8 * math.cos(b0), cy - ry * 0.8 * math.sin(b0))
            p1 = (cx + rx * 0.8 * math.cos(b1), cy - ry * 0.8 * math.sin(b1))
            tp = (cx + (rx + sl) * math.cos(tr), cy - (ry + sl) * math.sin(tr))
            tri = Canvas(W, H).poly([p0, tp, p1])
            spikes |= tri | _seg(tp[0], tp[1], (p0[0] + p1[0]) / 2 * 0.3 + tp[0] * 0.7, (p0[1] + p1[1]) / 2 * 0.3 + tp[1] * 0.7, 0.5)
            tips.append((tp, k))
        return spikes, tips

    def _paint_tips(self, cv, mask, tips):
        for tp, k in tips:
            cv.put_flat(_ell(tp[0], tp[1], 1.6, 1.6) & mask, self.m["tip" if k % 2 == 0 else "tip2"].base)

    def _foot(self, cv, hx, hy, a, L, mat_col=None):
        L = max(0.3, L)
        fx, fy = leg_end(hx, hy, L, a)
        m = _seg(hx, hy, fx, fy, 0.9) | _ell(fx + 0.8, fy, 1.5, 0.9)
        cv.put(m, self.m["feet"], shade_top=0, shade_bottom=1)
        if mat_col is not None:
            cv.put_flat(m & _inner(m, 0, 1), mat_col)

    def _eye(self, cv, x, y, kind):
        x, y = int(round(x)), int(round(y))
        e = self.m["eyec"].base
        if kind == "open":
            cv.put_flat(_px([(x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), e)
            cv.put_flat(_px([(x, y)]), WHITE)
        elif kind == "wide":
            cv.put_flat(_px([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1)]), e)
            cv.put_flat(_px([(x, y - 1), (x - 1, y + 1)]), WHITE)
        elif kind == "angry":
            cv.put_flat(_px([(x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), e)
            cv.put_flat(_px([(x, y)]), WHITE)
            cv.put_flat(_px([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
        elif kind == "closed":
            cv.put_flat(_px([(x - 1, y), (x, y), (x + 1, y)]), INK)
        else:
            self.eye(cv, x, y, kind)

    # ---------------------------------------------------------------- draw
    def draw(self, cv: Canvas, p: dict):
        if p.get("ball"):
            self._draw_ball(cv, p)
            return
        bx, by = p.get("bx", 0), p.get("by", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        ext = p.get("legs_extra", 0)
        hunch = p.get("hunch", 0.0)
        br = p.get("bristle", 0)
        sn = -1 if p.get("sniff") else 0
        sq = max(0, by)
        ox, oy = self.head_origin(p)
        L = 1.6 + ext - sq
        (cx, cy, rx, ry), core, head = self._geom(p)
        self._foot(cv, 19.5 + bx, 32.6 + by, bf, L, self.m["feet"].sh)
        self._foot(cv, 26.0 + bx, 32.6 + by, ff, L, self.m["feet"].sh)
        # one silhouette: round body, the head at the front, pointy snout, spikes
        snout = _seg(30.5 + ox, 30.0 + oy, 35.4 + ox, 30.8 + oy + sn, 2.3, 0.9)
        sp1, t1 = self._spikes(cx, cy, rx, ry, 72, 206 + hunch * 12, 6, 3.4 + br + hunch * 0.5, lean=14)
        sp2, t2 = self._spikes(27.5 + ox, 28.4 + oy, 4.8, 4.3, 38, 118, 3, 2.9 + br, lean=18)
        spikes = sp1 | sp2
        sil = core | head | snout | spikes
        cv.put(sil, self.m["spike"], shade_top=1, shade_bottom=1)
        t2 = [(tp, k + 1) for tp, k in t2 if not _ell(cx, cy, rx - 1.5, ry - 1.5)[int(round(tp[1])) % H, int(round(tp[0])) % W]]
        self._paint_tips(cv, sil, t1 + t2)
        # quills
        tex = np.zeros((H, W), dtype=bool)
        for (x0, y0, x1, y1) in ((16, 26.5, 14.5, 28), (20, 25, 18.5, 26.5), (18, 29.5, 16.5, 31), (23.5, 25.5, 22, 27)):
            tex |= _seg(x0 + bx, y0 + by, x1 + bx, y1 + by, 0.45)
        cv.put_flat(tex & _inner(core, 1, 1) & ~head, self.m["spike"].sh)
        # cream face and belly under the spiky coat
        face = ((_YY - (28.6 + oy)) >= -(_XX - (28.2 + ox)) * 0.75) & (_XX >= 23.5 + ox)
        belly = (_YY >= 31.8 + by + (_XX - cx) * -0.25) & (_XX >= 13 + bx)
        _overlay(cv, ((face & (head | snout)) | belly) & ~spikes, sil, self.m["face"], 1, 1)
        cv.put(_ell(35.8 + ox, 30.6 + oy + sn, 1.2, 1.0), self.m["nose"], shade_top=1, shade_bottom=0)
        # mouth, blush, eye
        if p.get("mouth"):
            cv.put_flat(_px([(33 + ox, 32 + oy), (32 + ox, 32 + oy), (32 + ox, 33 + oy)]), INK)
        else:
            cv.put_flat(_px([(33 + ox, 32 + oy), (32 + ox, 32 + oy)]), INK)
        cv.put_flat(_px([(29 + ox, 31 + oy)]), self.m["feet"].hi)
        self._eye(cv, 30.5 + ox, 28 + oy, p.get("eye", "open"))
        self._foot(cv, 18.0 + bx, 33.0 + by, bl, L)
        self._foot(cv, 24.5 + bx, 33.0 + by, fl, L)
        # collar where the head meets the body
        sx = int(round(23 + ox * 0.6 + bx * 0.4))
        sy = int(round(29 + oy * 0.6 + by * 0.4))
        self.scarf(cv, sx, sy, sx + 1, max(sy + 2, 32 + by))

    def _geom(self, p):
        """Body ellipse, body mask and head mask (the head is the front of the dome)."""
        bx, by = p.get("bx", 0), p.get("by", 0)
        hunch = p.get("hunch", 0.0)
        ox, oy = self.head_origin(p)
        e = (21.0 + bx, 28.8 + by - hunch * 1.0, 7.3 - hunch * 1.2, 5.6 + hunch * 0.7)
        return e, _ell(*e), _ell(27.5 + ox, 28.4 + oy, 4.8, 4.3)

    def _ball_geom(self, p):
        """Mask pieces for the rolled-up ball, already shifted so it rests on y=35."""
        spin = p.get("spin", 0.0)
        bx, by = p.get("bx", 0), p.get("by", 0)
        R = self.BALL_R + p.get("bristle", 0) * 0.3
        cx, cy = 24 + bx, 28.0 + by
        fa = -60 - spin  # where the tucked face / belly points (math angle)
        core = _ell(cx, cy, R, R)

        def near_face(a):
            d = (a - fa + 180) % 360 - 180
            return abs(d) < 26

        sp, tips = self._spikes(cx, cy, R, R, 90 - spin, 450 - spin, 11, 2.7 + p.get("bristle", 0), lean=14, skip=near_face)
        return cx, cy, R, fa, core, sp, tips

    def _ball_drop(self, p):
        if p.get("float"):
            return 0
        cx, cy, R, fa, core, sp, tips = self._ball_geom(p)
        rows = np.where((core | sp).any(axis=1))[0]
        return int(GROUND - rows.max()) if len(rows) else 0

    def _draw_ball(self, cv, p):
        cx, cy, R, fa, core, sp, tips = self._ball_geom(p)
        dy = self._ball_drop(p)
        coat = core | sp
        belly = core & (np.hypot(_XX - cx, _YY - cy) > R * 0.2)
        ang = (np.degrees(np.arctan2(cy - _YY, _XX - cx)) - fa + 180) % 360 - 180
        belly &= np.abs(ang) < 34
        f = lambda m: _shift_mask(m, 0, dy)  # noqa: E731
        cv.put(f(coat), self.m["spike"], shade_top=1, shade_bottom=1)
        self._paint_tips(cv, f(coat), [((x, y + dy), k) for (x, y), k in tips])
        cv.put(f(belly), self.m["face"], shade_top=0, shade_bottom=0)
        a = math.radians(fa)
        # tucked snout, a squeezed eye and a scrap of scarf
        nx, ny = cx + math.cos(a) * (R - 0.6), cy - math.sin(a) * (R - 0.6) + dy
        cv.put(_ell(nx, ny, 1.0, 1.0), self.m["nose"], shade_top=0, shade_bottom=0)
        b = math.radians(fa + 38)
        sx, sy = cx + math.cos(b) * (R - 1.2), cy - math.sin(b) * (R - 1.2) + dy
        cv.put(_ell(sx, sy, 1.3, 1.3), self.m["scarf"], shade_top=0, shade_bottom=1, hard=True)
        c = math.radians(fa - 34)
        fx, fy = cx + math.cos(c) * (R - 0.4), cy - math.sin(c) * (R - 0.4) + dy
        cv.put(_ell(fx, fy, 1.0, 0.9), self.m["feet"], shade_top=0, shade_bottom=0)
        e = math.radians(fa + 12)
        ex, ey = cx + math.cos(e) * (R * 0.55), cy - math.sin(e) * (R * 0.55) + dy
        cv.put_flat(_px([(ex, ey), (ex - 1, ey)]), INK)

    def hat_point(self, pose: dict) -> tuple[float, float]:
        if pose.get("ball"):
            cx, cy, R, *_ = self._ball_geom(pose)
            return (cx, cy - R + self._ball_drop(pose))
        x, y = super().hat_point(pose)
        _e, core, head = self._geom(pose)
        col = (core | head)[:, int(round(x))]
        if col.any():
            y = min(y, float(np.argmax(col)))
        return (x, y)

    # ---------------------------------------------------------------- animations
    def anims(self) -> dict:
        out = super().anims()
        idle = [dict(f) for f in out["idle"][0]]
        for i, f in enumerate(idle):
            if i in (1, 3):
                f["sniff"] = 1
        out["idle"] = (idle, 5, True)
        run = []
        for i in range(6):
            a = (40, 15, -20, -40, -15, 20)[i]
            b = (-40, -15, 20, 40, 15, -20)[i]
            run.append(dict(legs=(a, b, b, a), legs_extra=1, by=-1 if i in (1, 4) else 0, run=True, sniff=i % 3 == 0))
        out["run"] = (run, 14, True)
        out["jump"] = ([dict(legs=(60, 50, -60, -50), legs_extra=1, by=-2, eye="wide", bristle=1),
                        dict(legs=(40, 30, -40, -30), legs_extra=1, by=-1)], 8, False)
        out["fall"] = ([dict(legs=(20, 10, -20, -10), legs_extra=1, by=-1, eye="wide", bristle=1),
                        dict(legs=(30, 15, -30, -15), legs_extra=1, by=-1, eye="wide", bristle=1)], 6, True)
        out["ball"] = ([self.ball_pose(i * 90) for i in range(4)], 12, True)
        return out

    def ball_pose(self, spin, **kw) -> dict:
        d = dict(ball=True, spin=spin, legs=(0, 0, 0, 0))
        d.update(kw)
        return d

    def attack_anims(self) -> dict:
        half = dict(hunch=1.0, head="down", hx=-3, hy=1, bristle=1, legs=(40, 30, -40, -30), legs_extra=-1)
        light = [
            dict(legs=(-20, -10, -20, -10), bx=-1, by=1, eye="angry"),
            dict(legs=(50, 30, -40, -30), legs_extra=1, bx=2, bristle=2, eye="angry", mouth=True),
            dict(legs=(10, 5, -5, 0), bristle=1, eye="angry"),
        ]
        light_air = [
            dict(half, eye="closed", rot=-80, rot_c=(22, 27), dy=-4),
            dict(half, eye="closed", rot=-200, rot_c=(22, 27), dy=-4),
            dict(half, eye="angry", rot=-320, rot_c=(22, 27), dy=-3),
        ]
        heavy = [
            dict(half, eye="angry"),
            self.ball_pose(0),
            self.ball_pose(60, bristle=1),
            self.ball_pose(150, bristle=1),
            dict(half, eye="open", bristle=0, hy=-1),
        ]
        heavy_air = [
            dict(half, eye="angry", by=-2),
            self.ball_pose(30, bristle=1, float=True, by=-2),
            self.ball_pose(120, bristle=1, float=True, by=-2),
            dict(half, eye="wide", bristle=0, by=-1),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 14, False, 1, 1),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


ALL = [Dog, Donkey, Hedgehog]
