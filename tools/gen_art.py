"""Generates every sprite in the game. Run from the project root:

    python tools/gen_art.py            # everything
    python tools/gen_art.py animals    # one group
    python tools/gen_art.py --preview DIR   # also write 4x contact sheets

Outputs go to assets/art/. Deterministic: no randomness without a fixed seed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))

from art import animals as A  # noqa: E402
from art.pixel import Material  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "art"


def hexstr(c) -> str:
    return "#%02x%02x%02x" % (c[0], c[1], c[2])


TOUCHUP = Path(__file__).resolve().parent / "art" / "touchup" / "animals"


def _apply_touchups(key: str, meta: dict, frames: list) -> None:
    """Hand or AI touch-ups (tools/touchup_apply.py) replace generated frames.
    Named <anim>_<n>.png so they follow the animation if frames are added."""
    d = TOUCHUP / key
    if not d.is_dir():
        return
    for f in sorted(d.glob("*.png")):
        anim, _, n = f.stem.rpartition("_")
        if anim not in meta or not n.isdigit() or int(n) >= len(meta[anim]["frames"]):
            print(f"  touchup {key}/{f.name}: no such frame, skipped")
            continue
        img = Image.open(f).convert("RGBA")
        if img.size != (A.W, A.H):
            print(f"  touchup {key}/{f.name}: {img.size} is not {A.W}x{A.H}, skipped")
            continue
        frames[meta[anim]["frames"][int(n)]] = img
        print(f"  touchup {key}/{f.name}")


def build_animal(cls, preview: Path | None):
    base = cls()
    anims = base.anims()
    frames: list[Image.Image] = []
    meta: dict = {}
    hats: list = []
    for name, spec in anims.items():
        poses, fps, loop = spec[0], spec[1], spec[2]
        idxs = []
        for pose in poses:
            idxs.append(len(frames))
            img, hat = base.render_with_hat(pose)
            frames.append(img)
            hats.append(hat)
        entry = {"frames": idxs, "fps": fps, "loop": loop}
        if len(spec) > 3:
            entry["wind"] = spec[3]
            entry["act"] = spec[4]
        meta[name] = entry
    _apply_touchups(cls.key, meta, frames)
    cols = 8
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * A.W, rows * A.H), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, ((i % cols) * A.W, (i // cols) * A.H))
    skins = []
    for skin_name, overrides in cls.skins:
        frm, to = [], []
        if overrides:
            for key, new_hex in overrides.items():
                old = Material(cls.materials[key])
                new = Material(new_hex)
                for oc, nc in zip(old.colors(), new.colors()):
                    if hexstr(oc) not in frm:
                        frm.append(hexstr(oc))
                        to.append(hexstr(nc))
        entry = {"name": skin_name, "from": frm, "to": to}
        hat = getattr(cls, "skin_hats", {}).get(skin_name, "")
        if hat:
            entry["hat"] = hat
        skins.append(entry)
    out_dir = OUT / "animals"
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet.save(out_dir / f"{cls.key}.png")
    data = {"cell": [A.W, A.H], "origin": [24, 36], "anims": meta, "skins": skins, "hat": hats}
    (out_dir / f"{cls.key}.json").write_text(json.dumps(data, indent=1))
    if preview:
        _preview_animal(cls, frames, meta, skins, sheet, preview)
    return len(frames)


def _preview_animal(cls, frames, meta, skins, sheet, preview: Path):
    preview.mkdir(parents=True, exist_ok=True)
    scale = 4
    names = list(meta.keys())
    maxn = max(len(meta[n]["frames"]) for n in names)
    pw = (maxn * A.W + 60) * scale
    ph = len(names) * A.H * scale + A.H * scale * 2
    img = Image.new("RGBA", (pw, ph), (120, 170, 210, 255))
    d = ImageDraw.Draw(img)
    for r, n in enumerate(names):
        d.text((4, r * A.H * scale + 4), n, fill=(0, 0, 0, 255))
        for c, fi in enumerate(meta[n]["frames"]):
            fr = frames[fi].resize((A.W * scale, A.H * scale), Image.Resampling.NEAREST)
            x = 60 * scale // 4 * 4 + c * A.W * scale
            y = r * A.H * scale
            d.line([(x, y + 36 * scale), (x + A.W * scale, y + 36 * scale)], fill=(80, 140, 60, 255))
            img.paste(fr, (x, y), fr)
    # skins row: idle frame 0 in each skin
    y = len(names) * A.H * scale
    for si, sk in enumerate(skins):
        fr = frames[meta["idle"]["frames"][0]].copy()
        px = fr.load()
        remap = {tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)): tuple(int(t[i:i + 2], 16) for i in (1, 3, 5)) for h, t in zip(sk["from"], sk["to"])}
        remap[(255, 0, 255)] = (230, 65, 60)
        remap[(170, 0, 170)] = (140, 30, 40)
        for yy in range(fr.height):
            for xx in range(fr.width):
                p = px[xx, yy]
                if p[3] and (p[0], p[1], p[2]) in remap:
                    q = remap[(p[0], p[1], p[2])]
                    px[xx, yy] = (q[0], q[1], q[2], 255)
        big = fr.resize((A.W * scale, A.H * scale), Image.Resampling.NEAREST)
        img.paste(big, (60 + si * A.W * scale, y), big)
        d.text((60 + si * A.W * scale + 4, y + A.H * scale - 14), sk["name"], fill=(0, 0, 0, 255))
    img.save(preview / f"animal_{cls.key}.png")


def all_animals() -> list:
    """Base six plus any extra animal modules (animals_b.py, animals_c.py, ...)."""
    import importlib
    out = list(A.ALL)
    for mod in ("animals_b", "animals_c", "animals_d", "animals_e", "animals_f"):
        try:
            m = importlib.import_module(f"art.{mod}")
        except ImportError:
            continue
        out.extend(getattr(m, "ALL", []))
    return out


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = Path(args[i + 1])
        del args[i:i + 2]
    groups = args or ["animals", "props", "tiles", "stages", "ui", "hats", "events", "perks", "weapons", "lobby", "pixellab"]
    only: set[str] = set()
    for g_ in list(groups):
        if g_.startswith("animals:"):
            only = set(g_.split(":", 1)[1].split(","))
            groups.append("animals")
    if "animals" in groups:
        for cls in all_animals():
            if only and cls.key not in only:
                continue
            n = build_animal(cls, preview)
            print(f"animal {cls.key}: {n} frames")
    if "hats" in groups:
        try:
            from art import hats as HT
        except ImportError:
            HT = None
        if HT is not None:
            HT.build(OUT / "hats", preview)
    if "events" in groups:
        try:
            from art import events as EV
        except ImportError:
            EV = None
        if EV is not None:
            EV.build(OUT / "events", preview)
    if "weapons" in groups:
        from art import weapons as WP
        WP.build(OUT / "props", preview)
    if "perks" in groups:
        from art import perks as PK
        PK.build(OUT / "ui", preview)
    if "props" in groups:
        from art import props as P
        P.build(OUT / "props", preview)
    if "tiles" in groups:
        from art import tiles as T
        T.build(OUT / "stages", preview)
    if "stages" in groups:
        from art import stages as S
        S.build(OUT / "stages", preview)
        import importlib
        for mod in ("stages2", "stages3"):
            try:
                m = importlib.import_module(f"art.{mod}")
            except ImportError:
                continue
            m.build(OUT / "stages", preview)
    if "ui" in groups:
        from art import ui as U
        U.build(OUT / "ui", preview)
    if "lobby" in groups:
        from art import lobby as LB
        LB.build(OUT / "stages", preview)
    if "pixellab" in groups:
        from art import pixellab as PL
        PL.build(OUT / "pixellab", preview)


if __name__ == "__main__":
    main()
