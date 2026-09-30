"""Regenerate every Barnyard Baash audio asset from code.

    python tools/gen_audio.py                      # everything
    python tools/gen_audio.py --only cow_moo,music_title
    python tools/gen_audio.py --spectrograms DIR   # also write check spectrograms to DIR

Outputs go to assets/audio/{sfx,music}/ and assets/audio/AUDIO_MANIFEST.md. The manifest is always
rebuilt from the files on disk, so its numbers describe what was actually written.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from audio import dsp, io_check, music, music2, music3, sfx, sfx2, sfx3, sfx4, sfx5, voices, voices2, voices3, voices4  # noqa: E402

SFX_DIR = ROOT / "assets" / "audio" / "sfx"
MUSIC_DIR = ROOT / "assets" / "audio" / "music"
MANIFEST = ROOT / "assets" / "audio" / "AUDIO_MANIFEST.md"

# voice name -> YIN search range for the manifest's pitch check
VOICE_F0_RANGE = {"cow": (60, 400), "ram": (150, 700), "horse": (200, 2500), "chicken": (250, 2000),
                  "pig": (90, 2500), "goat": (200, 1200), "mouse": (1500, 6000), "voice": (80, 220), "voice_hey": (100, 320),
                  "crowd": (80, 500), "goose": (250, 600), "llama": (100, 400), "bunny": (1000, 4000),
                  "frog": (50, 400), "turkey": (300, 1500), "cat": (250, 1500),
                  "sheep": (250, 900), "skunk": (700, 3000), "possum": (80, 1500), "dog": (150, 1500),
                  "donkey": (100, 1200), "hedgehog": (600, 4000), "fox": (400, 2000), "raccoon": (200, 2000)}
EXPANSION = "2026-09-29"


def registry():
    reg = {}
    for name, (fn, desc, trig, loop, vol) in sfx.SFX.items():
        if name == "crowd_ooh":
            fn, desc, trig = voices.VOICES["crowd_ooh"]
        reg[name] = (fn, desc, trig, loop, vol)
    vol_default = {"voice": -8, "mouse": -8}
    for name, (fn, desc, trig) in voices.VOICES.items():
        if name == "crowd_ooh":
            continue
        reg[name] = (fn, desc, trig, False, vol_default.get(name.split("_")[0], -4))
    # expansion set: new modules only, so every original file stays byte-identical
    for name, (fn, desc, trig) in voices2.VOICES2.items():
        reg[name] = (fn, desc, trig, False, -4)
    for name, entry in sfx2.SFX2.items():
        reg[name] = entry
    # expansion 2: same approach, voices3.py / sfx3.py
    for name, (fn, desc, trig) in voices3.VOICES3.items():
        reg[name] = (fn, desc, trig, False, -4)
    for name, entry in sfx3.SFX3.items():
        reg[name] = entry
    # expansion 3: same approach, music3.py / sfx4.py
    for name, entry in sfx4.SFX4.items():
        reg[name] = entry
    # expansion 4: sfx5.py
    for name, entry in sfx5.SFX5.items():
        reg[name] = entry
    # expansion 5: the fox and the raccoon, voices4.py
    for name, (fn, desc, trig) in voices4.VOICES4.items():
        reg[name] = (fn, desc, trig, False, -4)
    for name, entry in voices4.SFX6.items():
        reg[name] = entry
    return reg


def all_songs():
    return [(fn, music.render, "original") for fn in music.SONGS] +            [(fn, music2.render, "expansion") for fn in music2.SONGS2] + \
        [(fn, music3.render, "expansion 3") for fn in music3.SONGS3]


def set_of(name):
    if name in voices4.VOICES4 or name in voices4.SFX6:
        return "expansion 5"
    if name in sfx5.SFX5:
        return "expansion 4"
    if name in sfx4.SFX4 or name in music3.META3:
        return "expansion 3"
    if name in sfx3.SFX3 or name in voices3.VOICES3:
        return "expansion 2"
    return "expansion" if (name in sfx2.SFX2 or name in voices2.VOICES2 or name in music2.META2) else "original"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="", help="comma-separated names to regenerate (manifest still covers all)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--spectrograms", default="", help="directory for check spectrogram PNGs")
    args = ap.parse_args(argv)
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    t_start = time.time()
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    reg = registry()
    problems = []

    # ---------------------------------------------------------------- SFX + voices
    if not args.no_sfx:
        for name, (fn, desc, trig, loop, vol) in reg.items():
            if only and name not in only:
                continue
            t0 = time.time()
            x = fn(dsp.rng_for(name))
            if not np.all(np.isfinite(x)):
                raise RuntimeError(f"{name}: non-finite samples")
            x = io_check.finish_loop(x) if loop else io_check.finish_oneshot(x)
            io_check.write_wav16(SFX_DIR / f"{name}.wav", x, loop=loop)
            print(f"  sfx  {name:20s} {len(x) / dsp.SR:6.3f}s  {time.time() - t0:5.2f}s", flush=True)

    # ---------------------------------------------------------------- music
    song_meta = {}
    for fn, render, _ in all_songs():
        name = fn.__name__.replace("song_", "music_")
        if args.no_music or (only and name not in only):
            continue
        t0 = time.time()
        s, mixv = render(fn)
        io_check.encode_ogg(MUSIC_DIR / f"{name}.ogg", mixv)
        print(f"  music {name:20s} {s.N / dsp.SR:6.2f}s  {s.bars} bars @ {s.bpm}  render {time.time() - t0:5.1f}s  "
              f"pre-encode LUFS {dsp.lufs(mixv):.2f}", flush=True)

    # ---------------------------------------------------------------- measure what is on disk
    sfx_rows, voice_f0 = [], []
    for name, (fn, desc, trig, loop, vol) in reg.items():
        p = SFX_DIR / f"{name}.wav"
        if not p.exists():
            problems.append(f"missing {p.name}")
            continue
        x = io_check.read_wav16(p)
        m = io_check.sfx_metrics(x)
        m.update(name=name, desc=desc, trigger=trig, loop=loop, vol=vol, set=set_of(name))
        sfx_rows.append(m)
        if m["peak_db"] > -0.5:
            problems.append(f"{name}: peak {m['peak_db']:.2f} dBFS")
        if m["rms_db"] < -60:
            problems.append(f"{name}: near silent (RMS {m['rms_db']:.1f})")
        if not loop and m["onset_ms"] > 5.0 and name not in ("wind_gust", "crowd_ooh", "applause", "charge"):
            problems.append(f"{name}: onset {m['onset_ms']:.1f} ms")
        smpl = io_check.read_smpl_loop(p)
        if loop and smpl != (0, 0, len(x)):
            problems.append(f"{name}: smpl loop chunk {smpl}, expected (0, 0, {len(x)})")
        if not loop and smpl is not None:
            problems.append(f"{name}: unexpected smpl loop chunk")
        if loop:
            lm = io_check.loop_metrics(x)
            m.update(seam_local_pct=lm["seam_local_pct"])
            if lm["seam_local_pct"] > 97.5:
                problems.append(f"{name}: loop seam step at {lm['seam_local_pct']:.1f} pct of nearby steps")
        if m["dc_db"] > -50:
            problems.append(f"{name}: DC {m['dc_db']:.0f} dBFS")
        key = name if name in VOICE_F0_RANGE else name.split("_")[0]
        if key in VOICE_F0_RANGE and (name in voices.VOICES or name in voices2.VOICES2 or name in voices3.VOICES3 or name in voices4.VOICES4):
            voice_f0.append((name, io_check.f0_summary(x, *VOICE_F0_RANGE[key]), set_of(name)))

    music_rows = []
    for fn, _, _ in all_songs():
        name = fn.__name__.replace("song_", "music_")
        p = MUSIC_DIR / f"{name}.ogg"
        if not p.exists():
            problems.append(f"missing {p.name}")
            continue
        info = SONG_INFO[name]
        x = io_check.decode_audio(p)
        expect = int(round(info["bars"] * 4 * 60 * dsp.SR / info["bpm"]))
        if len(x) != expect:
            problems.append(f"{name}: decoded {len(x)} samples, expected {expect}")
        lu, tp = io_check.ebur128(p)
        lm = io_check.loop_metrics(x, bar_len=4 * 60 * dsp.SR / info["bpm"])
        r = dict(name=name, dur=len(x) / dsp.SR, lufs=lu, tp=tp, peak_db=float(dsp.db(np.max(np.abs(x)))),
                 rms_db=float(dsp.db(np.sqrt(np.mean(x ** 2)))), set=set_of(name), **info, **lm)
        music_rows.append(r)
        if r["peak_db"] > -0.5:
            problems.append(f"{name}: decoded peak {r['peak_db']:.2f} dBFS")
        if abs(lu - music.TARGET_LUFS) > 1.0:
            problems.append(f"{name}: {lu:.1f} LUFS")
        if lm["seam_vs_max_db"] > 3.0:
            problems.append(f"{name}: loop point is {lm['seam_vs_max_db']:+.1f} dB above the loudest other downbeat")

    total = sum(f.stat().st_size for f in (ROOT / "assets" / "audio").rglob("*") if f.is_file())
    io_check.write_manifest(MANIFEST, sfx_rows, voice_f0, music_rows, total,
                            {"sfx": len(sfx_rows), "music": len(music_rows)}, time.time() - t_start)

    # ---------------------------------------------------------------- spectrograms
    if args.spectrograms:
        out = Path(args.spectrograms)
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in voices.VOICES]
        io_check.render_spectrogram_sheet(items, out / "voices_spectrogram.png",
                                          "Animal + announcer voices (log freq 50 Hz-12 kHz)")
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in voices2.VOICES2]
        io_check.render_spectrogram_sheet(items, out / "voices2_spectrogram.png",
                                          "Expansion animal voices (log freq 50 Hz-12 kHz)")
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in voices3.VOICES3]
        io_check.render_spectrogram_sheet(items, out / "voices3_spectrogram.png",
                                          "Expansion 2 animal voices (log freq 50 Hz-12 kHz)")
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in list(voices4.VOICES4) + list(voices4.SFX6)]
        io_check.render_spectrogram_sheet(items, out / "voices4_spectrogram.png",
                                          "Expansion 5: fox and raccoon (log freq 50 Hz-12 kHz)")
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in sfx3.SFX3]
        io_check.render_spectrogram_sheet(items, out / "sfx3_spectrogram.png",
                                          "Expansion 2 SFX (log freq 50 Hz-12 kHz)")
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in sfx4.SFX4]
        io_check.render_spectrogram_sheet(items, out / "sfx4_spectrogram.png",
                                          "Expansion 3 SFX (log freq 50 Hz-12 kHz)")
        items = [(n, io_check.read_wav16(SFX_DIR / f"{n}.wav")) for n in sfx5.SFX5]
        io_check.render_spectrogram_sheet(items, out / "sfx5_spectrogram.png",
                                          "Expansion 4 SFX (log freq 50 Hz-12 kHz)")
        pt = MUSIC_DIR / "music_title.ogg"
        if pt.exists():
            xt = io_check.decode_audio(pt).mean(axis=1)[: 10 * dsp.SR]
            io_check.render_spectrogram_sheet([("music_title 0-10s", xt)], out / "music_title_spectrogram.png",
                                              "music_title, first 10 s", px_per_s=180, rows=420, cols=1)
        print(f"  spectrograms -> {out}")

    print(f"\n{len(sfx_rows)} WAV, {len(music_rows)} OGG, {total / 1e6:.2f} MB, {time.time() - t_start:.0f} s")
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("all checks passed")
    return 0


SONG_INFO = {k: {"bpm": v[0], "key": v[1], "bars": v[2], "desc": v[3], "trigger": v[4]}
             for k, v in list(music.META.items()) + list(music2.META2.items()) + list(music3.META3.items())}

if __name__ == "__main__":
    sys.exit(main())
