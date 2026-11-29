"""PixelLab bank helper: download a review pack's candidates and build a labelled
contact sheet, or copy picked candidates into tools/art/pixellab/raw/bank/.

    python tools/bank_sheet.py fetch OBJECT_ID COUNT OUT_DIR [--scale 4] [--labels labels.json]
    python tools/bank_sheet.py keep OUT_DIR SET "idx:name" "idx:name" ...
    python tools/bank_sheet.py image JOB_ID OUT_DIR [--count N]

`fetch` saves frame_<i>.png into OUT_DIR, checks each one (opaque pixels,
bounding box, colours, how much of it is outline-dark) and writes sheet.png plus
checks.json. Candidates that are blank or outline-only are marked on the sheet
and left out of keep's defaults.
`keep` copies OUT_DIR/frame_<i>.png to raw/bank/SET/<name>.png (no resampling,
no colour changes) and appends a row per file to raw/bank/ledger.json.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "tools" / "art" / "pixellab" / "raw" / "bank"
FRAME_URL = ("https://backblaze.pixellab.ai/file/pixellab-characters/objects/"
             "6bb1d963-b06c-458a-a509-7e65012624b7/{oid}/rotations/frame_{i}.png")
IMAGE_URL = "https://api.pixellab.ai/mcp/images/{jid}/download?index={i}"


def _get(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "bank_sheet/1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        dst.write_bytes(r.read())


def check(img: Image.Image) -> dict:
    """Blank / outline-only test on one candidate."""
    a = img.convert("RGBA")
    w0, h0 = a.size
    raw = a.tobytes()
    px: list[tuple[int, int, int, int]] = [
        (raw[i], raw[i + 1], raw[i + 2], raw[i + 3]) for i in range(0, w0 * h0 * 4, 4) if raw[i + 3] > 127]
    bb = a.getbbox()
    n = len(px)
    if n == 0 or bb is None:
        return {"opaque": 0, "bbox": None, "colors": 0, "dark": 0.0, "fill": 0.0, "flag": "blank"}
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    dark = sum(1 for p in px if (p[0] * 299 + p[1] * 587 + p[2] * 114) / 1000 < 60) / n
    fill = n / max(1, w * h)
    colors = len({p[:3] for p in px})
    flag = ""
    if n < 12 or w < 4 or h < 3:
        flag = "blank"
    elif dark > 0.75 and (colors <= 4 or fill < 0.2):
        flag = "outline-only"
    elif colors <= 2:
        flag = "outline-only"
    return {"opaque": n, "bbox": [w, h], "colors": colors, "dark": round(dark, 2), "fill": round(fill, 2), "flag": flag}


def sheet(frames: list[Path], checks: list[dict], labels: list[str], out: Path, scale: int) -> None:
    ims = [Image.open(f).convert("RGBA") for f in frames]
    cw = max(i.width for i in ims) * scale + 8
    ch = max(i.height for i in ims) * scale + 22
    cols = 8 if len(ims) > 16 else 4
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGBA", (cols * cw, rows * ch), (96, 104, 112, 255))
    d = ImageDraw.Draw(s)
    for k, (im, c) in enumerate(zip(ims, checks)):
        x, y = (k % cols) * cw, (k // cols) * ch
        # checker behind each cell so outlines on dark show
        for yy in range(0, im.height * scale, 8):
            for xx in range(0, im.width * scale, 8):
                if (xx // 8 + yy // 8) % 2 == 0:
                    d.rectangle([x + 4 + xx, y + 4 + yy, x + 4 + xx + 7, y + 4 + yy + 7], fill=(120, 128, 136, 255))
        big = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
        s.alpha_composite(big, (x + 4, y + 4))
        lab = f"{k} {labels[k][:22] if k < len(labels) else ''}"
        col = (255, 120, 120, 255) if c["flag"] else (255, 255, 255, 255)
        d.text((x + 4, y + ch - 17), lab + (f" [{c['flag']}]" if c["flag"] else ""), fill=col)
    s.save(out)


def main() -> None:
    a = sys.argv[1:]
    if a[0] in ("fetch", "image"):
        oid, out = a[1], Path(a[3] if a[0] == "fetch" else a[2])
        n = int(a[2]) if a[0] == "fetch" else 1
        if "--count" in a:
            n = int(a[a.index("--count") + 1])
        scale = int(a[a.index("--scale") + 1]) if "--scale" in a else 4
        labels = json.loads(Path(a[a.index("--labels") + 1]).read_text()) if "--labels" in a else []
        out.mkdir(parents=True, exist_ok=True)
        frames, checks = [], []
        for i in range(n):
            f = out / f"frame_{i}.png"
            if not f.exists():
                _get((FRAME_URL.format(oid=oid, i=i) if a[0] == "fetch" else IMAGE_URL.format(jid=oid, i=i)), f)
            frames.append(f)
            checks.append(check(Image.open(f)))
        (out / "checks.json").write_text(json.dumps({"id": oid, "labels": labels, "checks": checks}, indent=1))
        sheet(frames, checks, labels, out / "sheet.png", scale)
        bad = [i for i, c in enumerate(checks) if c["flag"]]
        print(f"{n} frames, flagged {bad}")
    elif a[0] == "keep":
        out, set_ = Path(a[1]), a[2]
        meta = json.loads((out / "checks.json").read_text())
        dst = BANK / set_
        dst.mkdir(parents=True, exist_ok=True)
        ledger_f = BANK / "ledger.json"
        ledger = json.loads(ledger_f.read_text()) if ledger_f.exists() else []
        for spec in a[3:]:
            i, name = spec.split(":", 1)
            i = int(i)
            src = out / f"frame_{i}.png"
            (dst / f"{name}.png").write_bytes(src.read_bytes())
            c = meta["checks"][i]
            ledger.append({"file": f"bank/{set_}/{name}.png", "id": meta["id"], "index": i,
                           "prompt": meta["labels"][i] if i < len(meta["labels"]) else "",
                           "bbox": c["bbox"], "colors": c["colors"]})
        ledger_f.write_text(json.dumps(ledger, indent=1))
        print(f"kept {len(a) - 3} into {dst}")


if __name__ == "__main__":
    main()
