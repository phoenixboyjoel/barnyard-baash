"""The six animals, drawn part by part and posed frame by frame.

Every animal faces right in a 48x40 cell with its feet on y=36 (the origin).
Skins remap each material's three colours (base, highlight, shadow). The
player scarf is pure magenta (#ff00ff / #aa00aa) and is swapped in-engine.
"""

from __future__ import annotations

import math

from PIL import Image

from .pixel import INK, Canvas, Material, hexc, leg_end, reoutline, shift

W, H = 48, 40
GROUND = 35
WHITE = (255, 255, 255, 255)
SCARF = (255, 0, 255, 255)
SCARF_D = (170, 0, 170, 255)


def scarf_mat() -> Material:
    m = Material("#ff00ff", flat=True)
    m.sh = SCARF_D
    m.hi = SCARF
    return m


class Animal:
    key = "animal"
    materials: dict[str, str] = {}
    skins: list[tuple[str, dict[str, str]]] = []

    def __init__(self, overrides: dict[str, str] | None = None):
        cols = dict(self.materials)
        if overrides:
            cols.update(overrides)
        self.m = {k: Material(v) for k, v in cols.items()}
        self.m["scarf"] = scarf_mat()

    # ------------------------------------------------------------ shared bits
    def _luma(self, cv: Canvas, pts) -> float:
        """Darkest mean luma (0..1), over every skin, of the opaque non-ink pixels at
        pts, read before the eye is drawn over them. Skins recolour in the shader, so
        an eye has to read on the darkest skin, not just the default one."""
        cols = [tuple(int(c) for c in cv.px[y, x, :3]) for x, y in pts
                if 0 <= x < cv.w and 0 <= y < cv.h and cv.px[y, x, 3] and tuple(cv.px[y, x, :3]) != INK[:3]]
        if not cols:
            return 0.5
        worst = 1.0
        for _name, over in self.skins or [("", {})]:
            remap = {}
            for key, hx in (over or {}).items():
                for a_, b_ in zip(Material(self.materials[key]).colors(), Material(hx).colors()):
                    remap.setdefault(tuple(a_[:3]), tuple(b_[:3]))
            ls = [(0.299 * r + 0.587 * g + 0.114 * b) / 255.0 for r, g, b in (remap.get(c, c) for c in cols)]
            worst = min(worst, sum(ls) / len(ls))
        return worst

    def eye(self, cv: Canvas, x: int, y: int, kind: str, pupil: tuple = INK):
        # Eyes must read at 1x on every face and every skin. If the pupil's front
        # edge touches a dark face on any skin it would merge with the fur, so the
        # white goes 3 wide with the pupil in the middle, enclosed on both sides.
        # (On a white face that reads exactly like the old 2x2: the pupil is a dot.)
        if kind in ("open", "angry", "wide") and pupil == INK and self._luma(cv, [(x + 1, y), (x + 1, y + 1)]) < 0.35:
            rows = (y - 1, y, y + 1) if kind == "wide" else (y, y + 1)
            cv.put_flat(cv.pixels([(xx, yy) for xx in (x - 1, x, x + 1) for yy in rows]), WHITE)
            cv.put_flat(cv.pixels([(x, y), (x, y + 1)]), pupil)
            if kind == "angry":
                cv.put_flat(cv.pixels([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
        elif kind == "x":
            cv.put_flat(cv.pixels([(x - 1, y - 1), (x + 1, y - 1), (x, y), (x - 1, y + 1), (x + 1, y + 1)]), INK)
        elif kind == "closed":
            cv.put_flat(cv.pixels([(x - 1, y), (x, y), (x + 1, y)]), INK)
        elif kind == "swirl":
            cv.put_flat(cv.pixels([(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x + 1, y), (x + 1, y + 1), (x, y + 1), (x - 1, y + 1), (x - 1, y)]), INK)
            cv.put_flat(cv.pixels([(x, y)]), WHITE)
        elif kind == "angry":
            cv.put_flat(cv.pixels([(x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(cv.pixels([(x, y), (x, y + 1)]), pupil)
            cv.put_flat(cv.pixels([(x - 2, y - 2), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1)]), INK)
        elif kind == "wide":
            cv.put_flat(cv.pixels([(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(cv.pixels([(x, y)]), pupil)
        else:
            cv.put_flat(cv.pixels([(x - 1, y), (x, y), (x - 1, y + 1), (x, y + 1)]), WHITE)
            cv.put_flat(cv.pixels([(x, y), (x, y + 1)]), pupil)

    def leg(self, cv: Canvas, hx: float, hy: float, length: float, ang: float, mat: str, hoof: str | None, width: int = 3):
        fx, fy = leg_end(hx, hy, length, ang)
        m = cv.thick_line(hx, hy, fx, fy, width)
        cv.put(m, self.m[mat], shade_top=0, shade_bottom=0)
        if hoof:
            hm = cv.thick_line(fx - math.sin(math.radians(ang)) * 1.0, fy - math.cos(math.radians(ang)) * 1.0, fx, fy, width)
            cv.put(hm, self.m[hoof], outline=False, shade_top=0, shade_bottom=0)
        return fx, fy

    def scarf(self, cv: Canvas, x0: int, y0: int, x1: int, y1: int, knot: tuple[int, int] | None = None, flap: int = 0):
        band = cv.rect(x0, y0, x1, y1)
        if knot:
            tip = cv.poly([(x0, y1 - 3), (x1 + 2, y1 - 3), (x1 + 1 - flap, y1 + 2)])
            band = band | tip
        cv.put(band, self.m["scarf"], shade_top=0, shade_bottom=1, hard=True)

    # Head offsets per head variant; subclasses match the shifts their draw() uses.
    HEAD_SHIFTS: dict[str, tuple[int, int]] = {"down": (2, 4), "up": (-1, -3), "fwd": (3, 1)}
    # Where a hat's bottom-centre sits on the head in the neutral pose (cell pixels).
    HAT: tuple[int, int] = (36, 12)

    def hat_point(self, pose: dict) -> tuple[float, float]:
        sx, sy = self.HEAD_SHIFTS.get(pose.get("head", "normal"), (0, 0))
        return (self.HAT[0] + pose.get("bx", 0) + pose.get("hx", 0) + sx,
                self.HAT[1] + pose.get("by", 0) + pose.get("hy", 0) + sy)

    def render(self, pose: dict) -> Image.Image:
        img, _hat = self.render_with_hat(pose)
        return img

    def render_with_hat(self, pose: dict) -> tuple[Image.Image, list[float]]:
        """Returns the frame and [hat_x, hat_y, hat_angle_degrees] in cell pixels."""
        cv = Canvas(W, H, tidy=True)
        self.draw(cv, pose)
        cv.resolve()  # ink only on the silhouette, one light, no orphans (see pixel.py)
        img = cv.image()
        hx, hy = self.hat_point(pose)
        angle = 0.0
        rot = pose.get("rot", 0)
        if rot:
            c = pose.get("rot_c", (24, 28))
            img = img.rotate(-rot, resample=Image.Resampling.NEAREST, center=c)
            img = reoutline(_strip_outline(img))
            a = math.radians(rot)
            dx, dy = hx - c[0], hy - c[1]
            hx, hy = c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a)
            angle += rot
        if pose.get("flip_v"):
            img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            hy = (H - 1) - hy
            angle = 180.0 - angle
            bbox = img.getbbox()
            if bbox:
                s = (GROUND + 1) - bbox[3]
                img = shift(img, 0, s)
                hy += s
        if pose.get("dx") or pose.get("dy"):
            img = shift(img, pose.get("dx", 0), pose.get("dy", 0))
            hx += pose.get("dx", 0)
            hy += pose.get("dy", 0)
        return img, [round(hx, 1), round(hy, 1), round(angle % 360.0, 1)]

    def draw(self, cv: Canvas, p: dict):
        raise NotImplementedError

    # ------------------------------------------------------------ animations
    def run_legs(self, i: int) -> tuple[float, float, float, float]:
        a = [28, 14, -6, -26, -10, 12]
        b = a[(i + 3) % 6]
        return a[i], b, b, a[i]

    def anims(self) -> dict:
        idle = [
            dict(by=0, hy=0, tail=0),
            dict(by=0, hy=1, tail=6),
            dict(by=1, hy=1, tail=10),
            dict(by=1, hy=0, tail=4),
            dict(by=0, hy=0, tail=0),
            dict(by=0, hy=0, tail=-4, eye="closed"),
        ]
        run = []
        for i in range(6):
            fl, ff, bl, bf = self.run_legs(i)
            run.append(dict(legs=(fl, ff, bl, bf), by=-1 if i in (1, 4) else 0, hy=0 if i % 3 else 1, tail=-20 + i * 4, run=True))
        jump = [dict(legs=(50, 40, -50, -40), by=-2, hy=-1, tail=-30, eye="wide"), dict(legs=(40, 30, -40, -30), by=-1, hy=-1, tail=-20)]
        fall = [dict(legs=(12, 4, -12, -4), by=0, hy=-2, tail=20, eye="wide", legs_extra=2), dict(legs=(18, 8, -18, -8), by=0, hy=-2, tail=26, eye="wide", legs_extra=2)]
        hurt = [dict(legs=(55, 30, -55, -30), by=0, hy=-2, eye="x", mouth=True, tail=40, head="up")]
        tumble = [dict(legs=(70, 50, -70, -50), eye="x", mouth=True, tail=50, head="up"), dict(legs=(40, 60, -40, -60), eye="x", mouth=True, tail=30, head="up")]
        dizzy = [dict(legs=(8, -4, -8, 4), bx=-1, eye="swirl", mouth=True, hy=1, head="down"), dict(legs=(-4, 8, 4, -8), bx=1, eye="swirl", mouth=True, hy=2, head="down")]
        held = [dict(legs=(60, 20, -60, -20), eye="x", mouth=True, tail=30, flip_v=True), dict(legs=(20, 60, -20, -60), eye="x", mouth=True, tail=10, flip_v=True)]
        throw = [dict(legs=(30, 20, -10, -5), by=-1, hy=-3, head="up", mouth=True), dict(legs=(10, 5, -5, 0), hx=2, hy=-1, mouth=True)]
        out = {
            "idle": (idle, 5, True),
            "run": (run, 12, True),
            "jump": (jump, 8, False),
            "fall": (fall, 6, True),
            "hurt": (hurt, 1, False),
            "tumble": (tumble, 10, True),
            "dizzy": (dizzy, 4, True),
            "held": (held, 6, True),
            "throw": (throw, 10, False),
            "dance": (self.dance_poses(), 8, True),
            # knocked out by the sheep's lullaby: the dizzy slump, eyes shut, breathing
            "sleep": ([dict(d, bx=0, eye="closed", hy=d.get("hy", 0) + 1) for d in dizzy], 2, True),
        }
        out.update(self.attack_anims())
        if "wall" not in out:
            out["wall"] = ([dict(legs=(-30, -40, -30, -40), hy=-1, eye="angry")], 1, False)
        return out

    def attack_anims(self) -> dict:
        return {}

    def dance_poses(self) -> list[dict]:
        """Victory hop: four frames, head up, mouth open."""
        return [
            dict(legs=(20, 10, -20, -10), by=-3, head="up", mouth=True, eye="closed", tail=-30),
            dict(legs=(0, 0, 0, 0), by=0, head="up", mouth=True, tail=20),
            dict(legs=(-20, -10, 20, 10), by=-3, head="up", mouth=True, eye="closed", tail=-30),
            dict(legs=(0, 0, 0, 0), by=0, hy=1, mouth=False, tail=20),
        ]


def _strip_outline(img: Image.Image) -> Image.Image:
    import numpy as np
    a = np.array(img)
    ink = (a[:, :, 0] == INK[0]) & (a[:, :, 1] == INK[1]) & (a[:, :, 2] == INK[2]) & (a[:, :, 3] > 0)
    m = a[:, :, 3] > 0
    interior = m & ~ink
    # only strip ink that is on the silhouette edge (not internal detail lines)
    near_empty = Canvas.dilate(~m) & ink
    a[near_empty & ~interior] = (0, 0, 0, 0)
    return Image.fromarray(a, "RGBA")


# =========================================================================== COW
class Cow(Animal):
    key = "cow"
    HEAD_SHIFTS = {"down": (2, 4), "up": (-1, -3), "fwd": (3, 1)}
    HAT = (38, 11)
    materials = {
        "body": "#f5f0e6", "far": "#d7cfc2", "spot": "#2d2632", "pink": "#f2a2b2",
        "horn": "#efe2bc", "hoof": "#4a3a34", "pattern": "#f5f0e7",
    }
    skins = [
        ("HOLSTEIN", {}),
        ("JERSEY", {"body": "#e8c894", "far": "#c9a877", "spot": "#8a5230", "pattern": "#e8c895"}),
        ("HIGHLAND", {"body": "#d8743a", "far": "#b45a28", "spot": "#8e3f1a", "horn": "#f5ecd6", "pattern": "#d8743b"}),
        ("CHOCOLATE", {"body": "#5a3a2c", "far": "#452a20", "spot": "#f0e6d6", "pink": "#e8909c", "pattern": "#5a3a2d"}),
        ("BELTED", {"body": "#2d2632", "far": "#221c26", "spot": "#2d2633", "pattern": "#f5f0e6", "pink": "#e89aa8"}),
    ]

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        hx, hy = p.get("hx", 0), p.get("hy", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        extra = p.get("legs_extra", 0)
        hip_y = 28 + by
        L = 7 + extra
        # far legs
        self.leg(cv, 17 + bx, hip_y, L, bf, "far", "hoof")
        self.leg(cv, 34 + bx, hip_y, L, ff, "far", "hoof")
        # near legs
        self.leg(cv, 14 + bx, hip_y, L, bl, "body", "hoof")
        self.leg(cv, 31 + bx, hip_y, L, fl, "body", "hoof")
        # tail
        t = math.radians(p.get("tail", 0))
        tx, ty = 12 + bx, 21 + by
        ex, ey = tx - 3 - math.sin(t) * 3, ty + 6 - abs(math.sin(t)) * 2
        cv.put(cv.thick_line(tx, ty, ex, ey, 1), self.m["far"], shade_top=0, shade_bottom=0)
        cv.put(cv.ellipse(ex - 1, ey - 1, ex + 1, ey + 2), self.m["spot"], shade_top=0, shade_bottom=0)
        # udder
        cv.put(cv.ellipse(21 + bx, 28 + by, 26 + bx, 32 + by), self.m["pink"], shade_top=0)
        # body
        body = cv.rrect(12 + bx, 18 + by, 36 + bx, 30 + by, 4)
        cv.put(body, self.m["body"], shade_top=1, shade_bottom=2)
        cv.put(cv.ellipse(14 + bx, 19 + by, 21 + bx, 25 + by), self.m["spot"], outline=False, shade_top=0, shade_bottom=0, clip=body)
        cv.put(cv.ellipse(25 + bx, 22 + by, 31 + bx, 29 + by), self.m["spot"], outline=False, shade_top=0, shade_bottom=0, clip=body)
        cv.put(cv.ellipse(27 + bx, 17 + by, 31 + bx, 20 + by), self.m["spot"], outline=False, shade_top=0, shade_bottom=0, clip=body)
        cv.put(cv.rect(18 + bx, 18 + by, 24 + bx, 30 + by), self.m["pattern"], outline=False, shade_top=0, shade_bottom=0, clip=body & ~cv.ellipse(14 + bx, 19 + by, 21 + bx, 25 + by))
        # head
        head = p.get("head", "normal")
        ox, oy = hx + bx, hy + by
        if head == "down":
            ox += 2
            oy += 4
        elif head == "up":
            ox -= 1
            oy -= 3
        elif head == "fwd":
            ox += 3
            oy += 1
        # ear (behind head)
        cv.put(cv.poly([(33 + ox, 14 + oy), (29 + ox, 13 + oy), (30 + ox, 16 + oy), (33 + ox, 17 + oy)]), self.m["body"], shade_top=0, shade_bottom=0)
        hm = cv.rrect(33 + ox, 11 + oy, 42 + ox, 22 + oy, 3)
        cv.put(hm, self.m["body"], shade_top=1, shade_bottom=1)
        cv.put(cv.ellipse(33 + ox, 11 + oy, 38 + ox, 17 + oy), self.m["spot"], outline=False, shade_top=0, shade_bottom=0, clip=hm)
        # horns
        cv.put(cv.thick_line(35 + ox, 11 + oy, 34 + ox, 8 + oy, 2), self.m["horn"], shade_top=0, shade_bottom=0)
        cv.put(cv.thick_line(40 + ox, 11 + oy, 41 + ox, 8 + oy, 2), self.m["horn"], shade_top=0, shade_bottom=0)
        # muzzle
        mz = cv.rrect(38 + ox, 17 + oy, 45 + ox, 24 + oy, 2)
        cv.put(mz, self.m["pink"], shade_top=1, shade_bottom=1)
        cv.put_flat(cv.pixels([(42 + ox, 20 + oy), (44 + ox, 20 + oy)]), INK)
        if p.get("mouth"):
            cv.put_flat(cv.rect(40 + ox, 23 + oy, 43 + ox, 23 + oy), INK)
        self.eye(cv, 38 + ox, 15 + oy, p.get("eye", "open"))
        # scarf
        self.scarf(cv, 31 + bx, 19 + by + max(0, oy - by) // 2, 33 + bx, 27 + by, knot=(31 + bx, 22 + by), flap=1 if p.get("run") else 0)

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-15, 0, -5, 5), hy=-1, eye="angry", bx=-1),
            dict(legs=(70, 5, -15, -5), bx=1, eye="angry", head="fwd", mouth=True),
            dict(legs=(30, 5, -5, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(40, 30, -40, -30), eye="angry", by=-1),
            dict(legs=(80, 70, -80, -70), eye="angry", mouth=True, rot=-12, rot_c=(24, 26)),
            dict(legs=(50, 40, -50, -40), eye="angry"),
        ]
        heavy = [
            dict(legs=(60, 50, 5, 10), rot=-18, rot_c=(14, 35), eye="angry", head="up", mouth=True),
            dict(legs=(80, 70, 10, 15), rot=-28, rot_c=(14, 35), eye="angry", head="up", mouth=True),
            dict(legs=(20, 25, -10, -5), eye="angry", head="down", mouth=True, by=1),
            dict(legs=(15, 20, -10, -5), eye="angry", head="down", by=1),
            dict(legs=(5, 5, -5, -5), eye="open", head="down"),
        ]
        heavy_air = [
            dict(legs=(40, 30, -40, -30), eye="angry", rot=-10, rot_c=(24, 26), by=-2),
            dict(legs=(10, 0, -10, 0), eye="angry", mouth=True, rot=12, rot_c=(24, 26), legs_extra=1, head="down"),
            dict(legs=(0, -10, 10, 0), eye="angry", mouth=True, rot=14, rot_c=(24, 26), legs_extra=1, head="down"),
            dict(legs=(30, 20, -30, -20), eye="open"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== RAM
class Ram(Animal):
    key = "ram"
    HEAD_SHIFTS = {"down": (2, 5), "up": (0, -3), "fwd": (3, 2)}
    HAT = (36, 11)
    materials = {
        "wool": "#f0e8d6", "curl": "#d8ccb0", "face": "#4a3b3a", "snout": "#6d5a57",
        "horn": "#c9a672", "leg": "#3b302f", "far": "#2d2524", "hoof": "#1f1818",
    }
    skins = [
        ("CLASSIC", {}),
        ("BLACK SHEEP", {"wool": "#3d3544", "curl": "#2c2632", "face": "#1f1a22", "snout": "#3a3038"}),
        ("BUBBLEGUM", {"wool": "#f7b8d6", "curl": "#e896bf"}),
        ("GOLDEN FLEECE", {"wool": "#f6d25a", "curl": "#dfae36", "horn": "#f7f0dc"}),
        ("STORM", {"wool": "#9aa6b8", "curl": "#7c889a", "face": "#2e2a36"}),
    ]

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        hx, hy = p.get("hx", 0), p.get("hy", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        L = 7 + p.get("legs_extra", 0)
        hip_y = 28 + by
        self.leg(cv, 17 + bx, hip_y, L, bf, "far", "hoof", 2)
        self.leg(cv, 32 + bx, hip_y, L, ff, "far", "hoof", 2)
        self.leg(cv, 14 + bx, hip_y, L, bl, "leg", "hoof", 2)
        self.leg(cv, 29 + bx, hip_y, L, fl, "leg", "hoof", 2)
        # tail puff
        cv.put(cv.circles([(11 + bx, 20 + by, 2)]), self.m["wool"], shade_top=0)
        # wool cloud body
        pts = [(15, 20, 5), (21, 18, 5), (27, 19, 5), (32, 21, 4), (14, 25, 4), (20, 25, 5), (27, 25, 5), (33, 25, 3)]
        body = cv.circles([(x + bx, y + by, r) for x, y, r in pts])
        cv.put(body, self.m["wool"], shade_top=1, shade_bottom=2)
        curls = cv.pixels([(x + bx, y + by) for x, y in [(16, 19), (19, 22), (23, 18), (26, 22), (29, 19), (17, 26), (22, 26), (28, 27), (31, 23), (13, 23)]])
        cv.put_flat(curls, self.m["curl"].base, clip=body)
        head = p.get("head", "normal")
        ox, oy = hx + bx, hy + by
        if head == "down":
            ox += 2
            oy += 5
        elif head == "up":
            oy -= 3
        elif head == "fwd":
            ox += 3
            oy += 2
        # face
        face = cv.rrect(32 + ox, 13 + oy, 40 + ox, 23 + oy, 3)
        cv.put(face, self.m["face"], shade_top=1, shade_bottom=1)
        cv.put(cv.rrect(37 + ox, 18 + oy, 42 + ox, 24 + oy, 2), self.m["snout"], shade_top=0, shade_bottom=1)
        cv.put_flat(cv.pixels([(40 + ox, 20 + oy)]), INK)
        # wool tuft
        cv.put(cv.circles([(33 + ox, 12 + oy, 2), (36 + ox, 11 + oy, 2)]), self.m["wool"], shade_top=1, shade_bottom=0)
        # curled horn
        horn = cv.circles([(33 + ox, 17 + oy, 4)]) & ~cv.circles([(33 + ox, 17 + oy, 1)])
        cv.put(horn, self.m["horn"], shade_top=1, shade_bottom=1)
        cv.put_flat(cv.pixels([(31 + ox, 15 + oy), (35 + ox, 19 + oy), (31 + ox, 19 + oy)]), self.m["horn"].sh)
        self.eye(cv, 39 + ox, 16 + oy, p.get("eye", "open"))  # was 38: half on the horn, unreadable
        if p.get("mouth"):
            cv.put_flat(cv.rect(39 + ox, 23 + oy, 41 + ox, 23 + oy), INK)
        self.scarf(cv, 30 + bx, 20 + by, 32 + bx, 27 + by, knot=(30 + bx, 23 + by), flap=1 if p.get("run") else 0)

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, 0, -10, 0), eye="angry", head="normal", bx=-1),
            dict(legs=(20, 10, -20, -10), eye="angry", head="fwd", bx=2, mouth=True),
            dict(legs=(5, 0, -5, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(60, 50, -60, -50), eye="angry", rot=-40, rot_c=(24, 24)),
            dict(legs=(80, 70, -80, -70), eye="closed", rot=-160, rot_c=(24, 24)),
            dict(legs=(60, 50, -60, -50), eye="angry", rot=-280, rot_c=(24, 24)),
        ]
        heavy = [
            dict(legs=(-20, -10, -30, -20), eye="angry", head="down", bx=-2),
            dict(legs=(-30, -20, -40, -30), eye="angry", head="down", bx=-3, by=1),
            dict(legs=(40, 10, -40, -10), eye="angry", head="down", bx=2, run=True),
            dict(legs=(-10, 35, 10, -35), eye="angry", head="down", bx=2, run=True),
            dict(legs=(10, 5, -5, 0), eye="open", head="down"),
        ]
        heavy_air = [
            dict(legs=(30, 20, -30, -20), eye="angry", head="down", bx=-2),
            dict(legs=(-60, -50, -70, -60), eye="angry", head="down", bx=2, rot=8, rot_c=(24, 26)),
            dict(legs=(-70, -60, -80, -70), eye="angry", head="down", bx=3, rot=8, rot_c=(24, 26)),
            dict(legs=(20, 10, -20, -10), eye="open"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== HORSE
class Horse(Animal):
    key = "horse"
    HEAD_SHIFTS = {"down": (0, 7), "up": (-1, -2), "fwd": (1, 2)}
    HAT = (38, 5)
    materials = {
        "coat": "#b5733c", "far": "#8e5629", "mane": "#43291c", "blaze": "#f3ead8",
        "hoof": "#3a302c", "muzzle": "#8a5a3a", "mono": "#f2c230",
    }
    skins = [
        ("CHESTNUT", {}),
        ("PALOMINO", {"coat": "#e0b25a", "far": "#bf9040", "mane": "#f5ecd6"}),
        ("DAPPLE GREY", {"coat": "#a8adb8", "far": "#868a96", "mane": "#4a4a56", "muzzle": "#6a6e7a"}),
        ("MIDNIGHT", {"coat": "#2e2838", "far": "#221d2a", "mane": "#6a5a7a", "muzzle": "#44384e"}),
        ("ROYAL", {"coat": "#f4efe4", "far": "#d6cfc0", "mane": "#c0a040", "muzzle": "#d8c8b8"}),
    ]

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        hx, hy = p.get("hx", 0), p.get("hy", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        L = 9 + p.get("legs_extra", 0)
        hip_y = 26 + by
        self.leg(cv, 17 + bx, hip_y, L, bf, "far", "hoof", 3)
        self.leg(cv, 31 + bx, hip_y, L, ff, "far", "hoof", 3)
        self.leg(cv, 14 + bx, hip_y, L, bl, "coat", "hoof", 3)
        self.leg(cv, 28 + bx, hip_y, L, fl, "coat", "hoof", 3)
        # tail
        t = math.radians(p.get("tail", 0))
        tx, ty = 12 + bx, 18 + by
        tail = cv.poly([(tx, ty), (tx - 4 - math.sin(t) * 3, ty + 4), (tx - 3 - math.sin(t) * 4, ty + 11), (tx - 1, ty + 9), (tx + 1, ty + 3)])
        cv.put(tail, self.m["mane"], shade_top=0, shade_bottom=1)
        body = cv.rrect(12 + bx, 16 + by, 32 + bx, 27 + by, 4)
        cv.put(body, self.m["coat"], shade_top=1, shade_bottom=2)
        head = p.get("head", "normal")
        ox, oy = hx + bx, hy + by
        if head == "down":
            ox += 0
            oy += 7
        elif head == "up":
            ox -= 1
            oy -= 2
        elif head == "fwd":
            ox += 1
            oy += 2
        # neck
        neck = cv.poly([(27 + bx, 17 + by), (32 + bx, 24 + by), (38 + ox, 13 + oy), (34 + ox, 7 + oy)])
        cv.put(neck, self.m["coat"], shade_top=1, shade_bottom=0)
        # mane along neck
        mane = cv.poly([(26 + bx, 17 + by), (33 + ox, 5 + oy), (35 + ox, 6 + oy), (29 + bx, 18 + by)])
        cv.put(mane, self.m["mane"], shade_top=0, shade_bottom=0)
        # head
        hm = cv.poly([(33 + ox, 6 + oy), (39 + ox, 5 + oy), (46 + ox, 11 + oy), (46 + ox, 15 + oy), (41 + ox, 15 + oy), (35 + ox, 12 + oy)])
        cv.put(hm, self.m["coat"], shade_top=1, shade_bottom=1)
        cv.put(cv.poly([(42 + ox, 11 + oy), (46 + ox, 11 + oy), (46 + ox, 15 + oy), (41 + ox, 15 + oy)]), self.m["muzzle"], outline=False, shade_top=0, shade_bottom=0, clip=hm)
        cv.put_flat(cv.pixels([(38 + ox, 6 + oy), (39 + ox, 7 + oy), (40 + ox, 8 + oy), (41 + ox, 9 + oy), (42 + ox, 10 + oy)]), self.m["blaze"].base)
        # ears
        cv.put(cv.poly([(35 + ox, 6 + oy), (35 + ox, 2 + oy), (37 + ox, 5 + oy)]), self.m["coat"], shade_top=0, shade_bottom=0)
        cv.put_flat(cv.pixels([(45 + ox, 13 + oy)]), INK)
        self.eye(cv, 39 + ox, 8 + oy, p.get("eye", "open"))
        if p.get("eye", "open") in ("open", "angry"):
            ring = cv.pixels([(37 + ox, 7 + oy), (37 + ox, 8 + oy), (37 + ox, 9 + oy), (38 + ox, 10 + oy), (39 + ox, 10 + oy), (40 + ox, 9 + oy), (40 + ox, 7 + oy), (38 + ox, 6 + oy)])
            cv.put_flat(ring, self.m["mono"].base)
            cv.put_flat(cv.pixels([(40 + ox, 11 + oy), (40 + ox, 12 + oy), (39 + ox, 13 + oy)]), self.m["mono"].sh)
        if p.get("mouth"):
            cv.put_flat(cv.rect(42 + ox, 14 + oy, 45 + ox, 14 + oy), INK)
        self.scarf(cv, 28 + bx, 17 + by, 30 + bx, 24 + by, knot=(28 + bx, 20 + by), flap=1 if p.get("run") else 0)

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(0, 0, 0, 0), eye="angry", head="up", bx=-1),
            dict(legs=(10, 5, -10, -5), eye="angry", head="fwd", hy=-2, bx=1, mouth=True),
            dict(legs=(0, 0, 0, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(40, 30, -30, -20), eye="angry", head="up"),
            dict(legs=(80, 60, -30, -20), eye="angry", head="up", mouth=True),
            dict(legs=(50, 70, -30, -20), eye="angry", head="up", mouth=True),
        ]
        heavy = [
            dict(legs=(10, 5, 20, 15), eye="angry", head="down", bx=1),
            dict(legs=(15, 10, 30, 25), eye="angry", head="down", bx=2, by=1),
            dict(legs=(10, 5, -80, -70), eye="closed", head="down", rot=10, rot_c=(30, 35), mouth=True),
            dict(legs=(10, 5, -90, -75), eye="closed", head="down", rot=12, rot_c=(30, 35), mouth=True),
            dict(legs=(5, 0, -20, -10), eye="open", head="down"),
        ]
        heavy_air = [
            dict(legs=(30, 20, 30, 20), eye="angry", head="down"),
            dict(legs=(40, 30, -85, -75), eye="closed", head="down", rot=12, rot_c=(24, 26), mouth=True),
            dict(legs=(40, 30, -95, -80), eye="closed", head="down", rot=14, rot_c=(24, 26), mouth=True),
            dict(legs=(20, 10, -30, -20), eye="open"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 2),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== CHICKEN
class Chicken(Animal):
    key = "chicken"
    HEAD_SHIFTS = {"down": (3, 5), "up": (0, -2), "fwd": (3, 1)}
    HAT = (30, 12)
    materials = {
        "feather": "#fbf6ea", "wing": "#e6dcc8", "comb": "#e8403a", "beak": "#f5b52e",
        "leg": "#f0a826", "tailf": "#e6dcc8",
    }
    skins = [
        ("WHITE LEGHORN", {}),
        ("RHODE ISLAND", {"feather": "#b8582c", "wing": "#8e3e1c", "tailf": "#3a2a2a"}),
        ("SILKIE", {"feather": "#3b3442", "wing": "#2a2430", "tailf": "#2a2430", "comb": "#b03a5a"}),
        ("GOLDEN", {"feather": "#f0bf46", "wing": "#d49a2a", "tailf": "#c47a1e"}),
        ("BLUE LACED", {"feather": "#8aa6c8", "wing": "#5f7ea6", "tailf": "#3d5478"}),
    ]

    def run_legs(self, i: int) -> tuple[float, float, float, float]:
        a = [35, 15, -15, -35, -15, 15]
        return a[i], a[(i + 3) % 6], 0, 0

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        hx, hy = p.get("hx", 0), p.get("hy", 0)
        fl, ff, _bl, _bf = p.get("legs", (0, 0, 0, 0))
        L = 5 + p.get("legs_extra", 0)
        hip_y = 30 + by
        for (lx, a, mat) in ((24 + bx, ff, "leg"), (21 + bx, fl, "leg")):
            fx, fy = leg_end(lx, hip_y, L, a * 0.8)
            cv.put(cv.thick_line(lx, hip_y, fx, fy, 1), self.m[mat], shade_top=0, shade_bottom=0)
            cv.put(cv.rect(int(fx) - 1, int(fy), int(fx) + 2, int(fy)), self.m[mat], shade_top=0, shade_bottom=0)
        # tail feathers
        t = p.get("tail", 0) * 0.1
        tail = cv.poly([(19 + bx, 24 + by), (13 + bx, 16 + by - t), (15 + bx, 15 + by - t), (18 + bx, 19 + by), (17 + bx, 14 + by - t), (21 + bx, 21 + by)])
        cv.put(tail, self.m["tailf"], shade_top=1, shade_bottom=0)
        body = cv.ellipse(16 + bx, 20 + by, 31 + bx, 31 + by)
        cv.put(body, self.m["feather"], shade_top=1, shade_bottom=2)
        # wing
        flap = p.get("wing", 0)
        if flap:
            wing = cv.poly([(20 + bx, 23 + by), (15 + bx, 14 + by), (22 + bx, 17 + by), (27 + bx, 23 + by)])
        else:
            wing = cv.ellipse(19 + bx, 23 + by, 27 + bx, 28 + by)
        cv.put(wing, self.m["wing"], shade_top=0, shade_bottom=1)
        head = p.get("head", "normal")
        ox, oy = hx + bx, hy + by
        if head == "down":
            ox += 3
            oy += 5
        elif head == "up":
            oy -= 2
        elif head == "fwd":
            ox += 3
            oy += 1
        # comb
        comb = cv.circles([(28 + ox, 13 + oy, 1), (30 + ox, 12 + oy, 1), (32 + ox, 13 + oy, 1)])
        cv.put(comb, self.m["comb"], shade_top=0, shade_bottom=0)
        headm = cv.ellipse(26 + ox, 13 + oy, 33 + ox, 21 + oy)
        cv.put(headm, self.m["feather"], shade_top=1, shade_bottom=0)
        beak_open = p.get("mouth")
        if beak_open:
            beak = cv.poly([(33 + ox, 16 + oy), (37 + ox, 15 + oy), (33 + ox, 17 + oy)]) | cv.poly([(33 + ox, 18 + oy), (36 + ox, 19 + oy), (33 + ox, 19 + oy)])
        else:
            beak = cv.poly([(33 + ox, 16 + oy), (37 + ox, 17 + oy), (33 + ox, 19 + oy)])
        cv.put(beak, self.m["beak"], shade_top=0, shade_bottom=0)
        cv.put(cv.ellipse(31 + ox, 19 + oy, 33 + ox, 22 + oy), self.m["comb"], shade_top=0, shade_bottom=0)
        self.eye(cv, 30 + ox, 16 + oy, p.get("eye", "open"))
        self.scarf(cv, 26 + bx, 21 + by, 29 + bx, 22 + by, knot=None)

    def anims(self) -> dict:
        out = super().anims()
        out["jump"] = ([dict(legs=(30, 20, 0, 0), wing=1, by=-1, eye="wide"), dict(legs=(20, 10, 0, 0), wing=0, by=-1)], 10, False)
        out["fall"] = ([dict(legs=(10, -10, 0, 0), wing=1, eye="wide"), dict(legs=(-10, 10, 0, 0), wing=0, eye="wide")], 10, True)
        return out

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(0, 0, 0, 0), eye="angry", head="up", bx=-1),
            dict(legs=(10, 0, 0, 0), eye="angry", head="down", bx=1, mouth=True),
            dict(legs=(0, 0, 0, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(20, 10, 0, 0), eye="angry", wing=1),
            dict(legs=(40, 20, 0, 0), eye="angry", wing=0, mouth=True, rot=-15, rot_c=(24, 26)),
            dict(legs=(20, 10, 0, 0), eye="angry", wing=1),
        ]
        heavy = [
            dict(legs=(0, 0, 0, 0), eye="angry", head="up", bx=-2),
            dict(legs=(-10, 0, 0, 0), eye="angry", head="up", bx=-3, wing=1),
            dict(legs=(10, 0, 0, 0), eye="angry", head="down", bx=1, mouth=True),
            dict(legs=(0, 10, 0, 0), eye="angry", head="fwd", bx=0, mouth=True, wing=1),
            dict(legs=(0, 0, 0, 0), eye="angry"),
        ]
        heavy_air = [
            dict(legs=(30, 20, 0, 0), eye="wide", wing=1, by=-1),
            dict(legs=(50, 40, 0, 0), eye="closed", wing=1, by=-2, mouth=True),
            dict(legs=(50, 40, 0, 0), eye="closed", wing=0, by=-2, mouth=True),
            dict(legs=(20, 10, 0, 0), eye="open", wing=1),
        ]
        return {
            "light": (light, 14, False, 1, 1),
            "light_air": (light_air, 14, False, 1, 1),
            "heavy": (heavy, 14, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
        }


# =========================================================================== PIG
class Pig(Animal):
    key = "pig"
    HEAD_SHIFTS = {"down": (2, 4), "up": (0, -3), "fwd": (3, 1)}
    HAT = (36, 17)
    materials = {
        "skin": "#f5a6b6", "far": "#d98496", "snout": "#e9869a", "hoof": "#8a4a58",
        "pattern": "#f5a6b7", "ear": "#e07a90",
    }
    skins = [
        ("PINK", {}),
        ("SPOTTED", {"pattern": "#4a3a42"}),
        ("BLACK HOG", {"skin": "#433842", "far": "#342a33", "snout": "#6a5260", "ear": "#5a4652", "pattern": "#433843", "hoof": "#221a20"}),
        ("MUDDY", {"skin": "#a8744c", "far": "#8a5a38", "snout": "#8e5e3c", "ear": "#7a4e30", "pattern": "#6a4428"}),
        ("TRUFFLE", {"skin": "#e0c49a", "far": "#c2a47a", "snout": "#caa27a", "ear": "#b88e62", "pattern": "#8a5a3a"}),
    ]

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        hx, hy = p.get("hx", 0), p.get("hy", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        L = 5 + p.get("legs_extra", 0)
        hip_y = 30 + by
        self.leg(cv, 17 + bx, hip_y, L, bf, "far", "hoof", 3)
        self.leg(cv, 32 + bx, hip_y, L, ff, "far", "hoof", 3)
        self.leg(cv, 14 + bx, hip_y, L, bl, "skin", "hoof", 3)
        self.leg(cv, 29 + bx, hip_y, L, fl, "skin", "hoof", 3)
        # curly tail
        tail = cv.pixels([(11 + bx, 23 + by), (10 + bx, 22 + by), (9 + bx, 21 + by), (9 + bx, 20 + by), (10 + bx, 19 + by), (11 + bx, 20 + by), (10 + bx, 21 + by)])
        cv.put(tail, self.m["skin"], shade_top=0, shade_bottom=0)
        body = cv.rrect(11 + bx, 20 + by, 35 + bx, 32 + by, 6)
        cv.put(body, self.m["skin"], shade_top=1, shade_bottom=2)
        spots = cv.ellipse(15 + bx, 22 + by, 19 + bx, 26 + by) | cv.ellipse(23 + bx, 25 + by, 28 + bx, 29 + by) | cv.ellipse(27 + bx, 21 + by, 30 + bx, 23 + by)
        cv.put(spots, self.m["pattern"], outline=False, shade_top=0, shade_bottom=0, clip=body)
        head = p.get("head", "normal")
        ox, oy = hx + bx, hy + by
        if head == "down":
            ox += 2
            oy += 4
        elif head == "up":
            oy -= 3
        elif head == "fwd":
            ox += 3
            oy += 1
        headm = cv.ellipse(31 + ox, 17 + oy, 42 + ox, 29 + oy)
        cv.put(headm, self.m["skin"], shade_top=1, shade_bottom=1)
        cv.put(cv.poly([(33 + ox, 19 + oy), (34 + ox, 14 + oy), (38 + ox, 18 + oy)]), self.m["ear"], shade_top=0, shade_bottom=0)
        snout = cv.rrect(40 + ox, 21 + oy, 45 + ox, 26 + oy, 2)
        cv.put(snout, self.m["snout"], shade_top=1, shade_bottom=1)
        cv.put_flat(cv.pixels([(42 + ox, 23 + oy), (44 + ox, 23 + oy)]), self.m["hoof"].base)
        # cheek blush: a ramp colour (it used to be a loose #ff96aa that no skin could recolour)
        cv.put_flat(cv.pixels([(36 + ox, 24 + oy), (37 + ox, 24 + oy)]), self.m["snout"].base)
        self.eye(cv, 37 + ox, 20 + oy, p.get("eye", "open"))
        if p.get("mouth"):
            cv.put_flat(cv.rect(40 + ox, 27 + oy, 43 + ox, 27 + oy), INK)
        self.scarf(cv, 31 + bx, 22 + by, 33 + bx, 29 + by, knot=(31 + bx, 25 + by), flap=1 if p.get("run") else 0)

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-10, -5, -10, -5), eye="angry", bx=-1),
            dict(legs=(15, 10, -20, -10), eye="angry", head="fwd", bx=2, mouth=True),
            dict(legs=(5, 0, -5, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(40, 30, -40, -30), eye="angry"),
            dict(legs=(60, 50, -60, -50), eye="angry", bx=2, mouth=True, rot=-10, rot_c=(24, 26)),
            dict(legs=(40, 30, -40, -30), eye="angry"),
        ]
        heavy = [
            dict(legs=(20, 15, -20, -15), eye="angry", by=1),
            dict(legs=(40, 30, -40, -30), eye="angry", by=-2, head="up"),
            dict(legs=(80, 70, -80, -70), eye="closed", by=2, mouth=True, rot=8, rot_c=(24, 30)),
            dict(legs=(85, 75, -85, -75), eye="closed", by=3, mouth=True, rot=6, rot_c=(24, 30)),
            dict(legs=(20, 15, -20, -15), eye="open"),
        ]
        heavy_air = [
            dict(legs=(60, 50, -60, -50), eye="angry", by=-2, rot=-20, rot_c=(24, 26)),
            dict(legs=(-20, -10, 20, 10), eye="closed", mouth=True, legs_extra=1),
            dict(legs=(-25, -15, 25, 15), eye="closed", mouth=True, legs_extra=1),
            dict(legs=(20, 10, -20, -10), eye="open"),
        ]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 10, False, 2, 2),
            "heavy_air": (heavy_air, 10, False, 1, 2),
        }


# =========================================================================== GOAT
class Goat(Animal):
    key = "goat"
    HEAD_SHIFTS = {"down": (3, 5), "up": (-1, -3), "fwd": (3, 2)}
    HAT = (35, 10)
    materials = {
        "coat": "#d6cebd", "far": "#b3aa98", "beard": "#8a7f6c", "horn": "#8e7a58",
        "hoof": "#3a302c", "eyec": "#e8c040", "muzzle": "#c2b8a4",
    }
    skins = [
        ("ALPINE", {}),
        ("SAANEN", {"coat": "#f5f1e8", "far": "#d8d2c4", "beard": "#c8c0b0", "muzzle": "#e2dccf"}),
        ("NUBIAN", {"coat": "#8e5a38", "far": "#70442a", "beard": "#4e3020", "muzzle": "#a8744c"}),
        ("BLACK BILLY", {"coat": "#3b3442", "far": "#2b2532", "beard": "#6a6070", "muzzle": "#4e4656"}),
        ("CONSPIRACY", {"coat": "#8ad08a", "far": "#62a862", "beard": "#3e7a3e", "muzzle": "#a8e0a8"}),
    ]

    def draw(self, cv: Canvas, p: dict):
        bx, by = p.get("bx", 0), p.get("by", 0)
        hx, hy = p.get("hx", 0), p.get("hy", 0)
        fl, ff, bl, bf = p.get("legs", (0, 0, 0, 0))
        L = 7 + p.get("legs_extra", 0)
        hip_y = 28 + by
        self.leg(cv, 17 + bx, hip_y, L, bf, "far", "hoof", 2)
        self.leg(cv, 30 + bx, hip_y, L, ff, "far", "hoof", 2)
        self.leg(cv, 15 + bx, hip_y, L, bl, "coat", "hoof", 2)
        self.leg(cv, 28 + bx, hip_y, L, fl, "coat", "hoof", 2)
        cv.put(cv.poly([(14 + bx, 20 + by), (11 + bx, 15 + by), (13 + bx, 15 + by), (16 + bx, 19 + by)]), self.m["coat"], shade_top=0, shade_bottom=0)
        body = cv.rrect(13 + bx, 18 + by, 32 + bx, 29 + by, 4)
        cv.put(body, self.m["coat"], shade_top=1, shade_bottom=2)
        head = p.get("head", "normal")
        ox, oy = hx + bx, hy + by
        if head == "down":
            ox += 3
            oy += 5
        elif head == "up":
            ox -= 1
            oy -= 3
        elif head == "fwd":
            ox += 3
            oy += 2
        # horns sweeping back
        cv.put(cv.thick_line(33 + ox, 11 + oy, 29 + ox, 6 + oy, 2), self.m["horn"], shade_top=0, shade_bottom=0)
        cv.put(cv.thick_line(29 + ox, 6 + oy, 27 + ox, 8 + oy, 2), self.m["horn"], shade_top=0, shade_bottom=0)
        headm = cv.poly([(31 + ox, 11 + oy), (37 + ox, 10 + oy), (42 + ox, 16 + oy), (41 + ox, 20 + oy), (36 + ox, 20 + oy), (31 + ox, 17 + oy)])
        cv.put(headm, self.m["coat"], shade_top=1, shade_bottom=1)
        cv.put(cv.poly([(38 + ox, 16 + oy), (42 + ox, 16 + oy), (41 + ox, 20 + oy), (37 + ox, 20 + oy)]), self.m["muzzle"], outline=False, shade_top=0, shade_bottom=0, clip=headm)
        # ear sticking sideways
        cv.put(cv.poly([(32 + ox, 13 + oy), (27 + ox, 14 + oy), (28 + ox, 16 + oy), (32 + ox, 15 + oy)]), self.m["coat"], shade_top=0, shade_bottom=0)
        # beard
        cv.put(cv.poly([(36 + ox, 20 + oy), (39 + ox, 20 + oy), (37 + ox, 25 + oy)]), self.m["beard"], shade_top=0, shade_bottom=0)
        cv.put_flat(cv.pixels([(41 + ox, 17 + oy)]), INK)
        ek = p.get("eye", "open")
        if ek in ("open", "angry", "wide"):
            ex, ey = 36 + ox, 13 + oy
            cv.put_flat(cv.rect(ex - 1, ey, ex + 1, ey + 1), self.m["eyec"].base)
            cv.put_flat(cv.rect(ex - 1, ey, ex + 1, ey), INK)
            if ek == "angry":
                cv.put_flat(cv.pixels([(ex - 2, ey - 2), (ex - 1, ey - 1), (ex, ey - 1), (ex + 1, ey - 1)]), INK)
        else:
            self.eye(cv, 36 + ox, 13 + oy, ek)
        if p.get("mouth"):
            cv.put_flat(cv.rect(38 + ox, 21 + oy, 40 + ox, 21 + oy), INK)
        self.scarf(cv, 29 + bx, 19 + by, 31 + bx, 26 + by, knot=(29 + bx, 22 + by), flap=1 if p.get("run") else 0)

    def attack_anims(self) -> dict:
        light = [
            dict(legs=(-5, 0, -5, 0), eye="angry", head="up", bx=-1),
            dict(legs=(20, 10, -20, -10), eye="angry", head="fwd", bx=2, mouth=True),
            dict(legs=(5, 0, -5, 0), eye="angry"),
        ]
        light_air = [
            dict(legs=(30, 20, -30, -20), eye="angry"),
            dict(legs=(60, 40, -10, 0), eye="angry", rot=15, rot_c=(24, 26), mouth=True),
            dict(legs=(30, 20, -30, -20), eye="angry"),
        ]
        heavy = [
            dict(legs=(-10, -5, 10, 5), eye="angry", head="up", bx=-2, rot=-8, rot_c=(15, 35)),
            dict(legs=(-15, -10, 15, 10), eye="angry", head="up", bx=-3, rot=-14, rot_c=(15, 35)),
            dict(legs=(30, 20, -40, -30), eye="closed", head="down", bx=3, mouth=True),
            dict(legs=(35, 25, -45, -35), eye="closed", head="down", bx=4, mouth=True),
            dict(legs=(10, 5, -10, -5), eye="open", head="down"),
        ]
        heavy_air = [
            dict(legs=(40, 30, -40, -30), eye="angry", head="down", rot=-45, rot_c=(24, 20), dy=-2),
            dict(legs=(60, 50, -60, -50), eye="closed", head="down", rot=-150, rot_c=(24, 20), dy=-4, mouth=True),
            dict(legs=(60, 50, -60, -50), eye="closed", head="down", rot=-260, rot_c=(24, 20), dy=-2, mouth=True),
            dict(legs=(30, 20, -30, -20), eye="open"),
        ]
        wall = [dict(legs=(-60, -50, -60, -50), eye="angry", head="up", rot=-70, rot_c=(24, 26), dx=-4)]
        return {
            "light": (light, 12, False, 1, 1),
            "light_air": (light_air, 12, False, 1, 1),
            "heavy": (heavy, 12, False, 2, 2),
            "heavy_air": (heavy_air, 12, False, 1, 2),
            "wall": (wall, 1, False),
        }


ALL = [Cow, Ram, Horse, Chicken, Pig, Goat]
