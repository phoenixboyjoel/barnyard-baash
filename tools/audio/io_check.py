"""File I/O, finishing, measurement ("listening with numbers"), spectrograms and the manifest."""
from __future__ import annotations

import os
import re
import shutil
import struct
import subprocess
import wave
from pathlib import Path

import numpy as np

from .dsp import SR, db, filt, mag_spec, ns, undb

PEAK_DB = -1.0


# ----------------------------------------------------------------------------- ffmpeg
def ffmpeg_exe() -> str:
    env = os.environ.get("FFMPEG")
    if env and Path(env).exists():
        return env
    try:
        import imageio_ffmpeg  # type: ignore
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    fallback = Path(r"C:\Users\phoen\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\imageio_ffmpeg"
                    r"\binaries\ffmpeg-win-x86_64-v7.1.exe")
    if fallback.exists():
        return str(fallback)
    found = shutil.which("ffmpeg")
    if found:
        return found
    raise RuntimeError("ffmpeg not found; set the FFMPEG environment variable")


def encode_ogg(path: Path, stereo: np.ndarray, quality: float = 5.0):
    """Encode float stereo (n, 2) to Ogg Vorbis through a pipe (no temp files). bitexact keeps the
    Ogg stream serial and headers stable so re-runs are byte-identical."""
    data = np.ascontiguousarray(stereo.astype("<f4")).tobytes()
    cmd = [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
           "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", str(quality), "-fflags", "+bitexact",
           "-flags:a", "+bitexact", "-map_metadata", "-1", str(path)]
    subprocess.run(cmd, input=data, check=True)


def decode_audio(path: Path, channels: int = 2) -> np.ndarray:
    cmd = [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", str(channels),
           "-ar", str(SR), "pipe:1"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, channels).astype(float)


def ebur128(path: Path):
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    summ = err[err.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", summ)
    p = re.search(r"Peak:\s+(-?[\d.inf]+) dBFS", summ)
    return (float(i.group(1)) if i else float("nan")), (float(p.group(1)) if p else float("nan"))


# ----------------------------------------------------------------------------- WAV
def write_wav16(path: Path, x: np.ndarray, loop: bool = False):
    """16-bit mono PCM. loop=True appends a standard RIFF 'smpl' chunk with one forward loop over the
    whole file (start 0, end = frame count). Godot's default WAV import ("Detect From WAV") reads it,
    and its playback treats loop_end as exclusive, so the loop period is exactly the file length."""
    q = np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.tobytes())
    if loop:
        smpl = struct.pack("<4sI9I6I", b"smpl", 60, 0, 0, int(round(1e9 / SR)), 60, 0, 0, 0, 1, 0,
                           0, 0, 0, len(q), 0, 0)
        with open(path, "r+b") as f:
            f.seek(0, 2)
            f.write(smpl)
            size = f.tell()
            f.seek(4)
            f.write(struct.pack("<I", size - 8))


def read_smpl_loop(path: Path):
    """Return (type, start, end) of the first loop in a 'smpl' chunk, or None."""
    data = Path(path).read_bytes()
    i = 12
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], struct.unpack("<I", data[i + 4:i + 8])[0]
        if cid == b"smpl":
            body = data[i + 8:i + 8 + size]
            if struct.unpack("<I", body[28:32])[0] >= 1:
                return struct.unpack("<3I", body[40:52])
            return None
        i += 8 + size + (size & 1)
    return None


def read_wav16(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert w.getsampwidth() == 2 and w.getframerate() == SR
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    return np.frombuffer(raw, dtype="<i2").astype(float).reshape(-1, ch)[:, 0] / 32768.0


# ----------------------------------------------------------------------------- finishing
def finish_oneshot(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    x = filt(x, ("hp", 20, 2), full=True)  # DC / subsonic removal, keeps the filter tail
    a = np.abs(x)
    pk = a.max()
    if pk <= 0:
        raise ValueError("silent sound")
    on = int(np.argmax(a > pk * undb(-50)))
    x = x[max(0, on - ns(0.001)):]
    a = np.abs(x)
    last = len(a) - int(np.argmax(a[::-1] > pk * undb(-60)))
    x = x[:min(len(x), last + ns(0.005))]
    x = x - x.mean()
    fi = ns(0.0005)
    fo = int(min(ns(0.02), 0.1 * len(x)))
    x[:fi] *= np.sin(0.5 * np.pi * np.linspace(0, 1, fi, endpoint=False)) ** 2
    x[-fo:] *= np.cos(0.5 * np.pi * np.linspace(0, 1, fo)) ** 2
    return x * (undb(PEAK_DB) / np.max(np.abs(x)))


def finish_loop(x: np.ndarray) -> np.ndarray:
    """Loops: zero-phase circular high-pass (removes DC without touching the seam), no fades."""
    x = np.asarray(x, dtype=float)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    X *= mag_spec((("hp", 20, 2),), f)
    X[0] = 0.0
    x = np.fft.irfft(X, len(x))
    return x * (undb(PEAK_DB) / np.max(np.abs(x)))


# ----------------------------------------------------------------------------- measurement
def sfx_metrics(x: np.ndarray) -> dict:
    a = np.abs(x)
    pk = a.max()
    onset = int(np.argmax(a > pk * undb(-40)))
    return {"dur": len(x) / SR, "peak_db": float(db(pk)), "rms_db": float(db(np.sqrt(np.mean(x * x)))),
            "onset_ms": 1000.0 * onset / SR, "dc_db": float(db(abs(x.mean()))),
            "seam_db": float(db(abs(x[0] - x[-1]))), "end_db": float(db(max(abs(x[0]), abs(x[-1])))),
            "seam_pct": float(np.mean(np.abs(np.diff(x)) < abs(x[0] - x[-1])) * 100.0)}


def loop_metrics(x: np.ndarray, bar_len: float | None = None) -> dict:
    """Seam checks on a loop (x: (n,) or (n, ch)).
    step_pct: |last - first sample| ranked against every adjacent-sample step (continuity).
    For music (bar_len in samples) the loop point is also a downbeat, so it is compared with every
    other bar line: 50 ms RMS and 10 ms high-passed (click-sensitive) RMS centred on the line,
    relative to the median over the other bar lines. For non-musical loops it is compared with
    windows spread evenly through the loop."""
    m = x.mean(axis=1) if x.ndim > 1 else x
    n = len(m)
    d = np.abs(np.diff(np.concatenate((m, m[:1]))))
    seam = d[-1]
    hp = np.concatenate((m[-1:], m))
    hp = np.diff(hp)  # hp[i] = m[i] - m[i-1], circular

    def win_rms(sig, c, w):
        idx = (np.arange(c - w // 2, c + w // 2)) % n
        return np.sqrt(np.mean(sig[idx] ** 2))

    if bar_len:
        k = int(round(n / bar_len))
        centres = [int(round(i * bar_len)) % n for i in range(k)]
    else:
        centres = [int(i * n / 16) for i in range(16)]
    w50, w10 = ns(0.05), ns(0.01)
    r50 = np.array([win_rms(m, c, w50) for c in centres])
    r10 = np.array([win_rms(hp, c, w10) for c in centres])
    loc = np.concatenate((d[:ns(0.02)], d[-ns(0.02) - 1:-1]))
    return {"seam_jump": float(seam), "seam_pct": float(np.mean(d < seam) * 100.0),
            "seam_local_pct": float(np.mean(loc < seam) * 100.0),
            "seam_rms_delta_db": float(db(r50[0]) - db(np.median(r50[1:]))),
            "seam_hf_delta_db": float(db(r10[0]) - db(np.median(r10[1:]))),
            "seam_hf_rank": int(np.sum(r10[1:] > r10[0])) + 1, "lines": len(centres),
            "seam_vs_max_db": float(max(db(r10[0]) - db(r10[1:].max()), db(r50[0]) - db(r50[1:].max())))}


def yin_track(x: np.ndarray, fmin=60.0, fmax=5000.0, W=2048, hop=441):
    tmin, tmax = max(2, int(SR / fmax)), min(W - 1, int(SR / fmin))
    L = 4 * W
    out = []
    xa = np.concatenate((x, np.zeros(2 * W)))
    frame_rms = []
    for s in range(0, len(x) - W // 2, hop):
        seg = xa[s:s + 2 * W]
        a = seg[:W]
        corr = np.fft.irfft(np.fft.rfft(seg, L) * np.conj(np.fft.rfft(a, L)), L)[:W]
        cs = np.concatenate(([0.0], np.cumsum(seg ** 2)))
        tau = np.arange(W)
        dd = cs[W] + (cs[tau + W] - cs[tau]) - 2 * corr
        dd[0] = 0
        cm = np.ones(W)
        cum = np.cumsum(dd[1:])
        cm[1:] = dd[1:] * np.arange(1, W) / np.maximum(cum, 1e-12)
        rng_ = cm[tmin:tmax]
        below = np.where(rng_ < 0.15)[0]
        if len(below):
            i = below[0]
            while i + 1 < len(rng_) and rng_[i + 1] < rng_[i]:
                i += 1
        else:
            i = int(np.argmin(rng_))
        t0 = i + tmin
        if 1 <= t0 < W - 1:
            y0, y1, y2 = cm[t0 - 1], cm[t0], cm[t0 + 1]
            den = y0 - 2 * y1 + y2
            t0f = t0 + (0.5 * (y0 - y2) / den if abs(den) > 1e-12 else 0.0)
        else:
            t0f = t0
        out.append((s / SR, SR / t0f, cm[t0]))
        frame_rms.append(np.sqrt(np.mean(a ** 2)))
    fr = np.array(frame_rms)
    res = []
    for (tt, f, c), r in zip(out, fr):
        if c < 0.3 and r > fr.max() * undb(-30):
            res.append((tt, f))
    return res


def f0_summary(x: np.ndarray, fmin, fmax) -> str:
    tr = yin_track(x, fmin, fmax)
    if len(tr) < 3:
        return "n/a (unvoiced/noisy)"
    f = np.array([v for _, v in tr])
    k = len(f)
    q = [np.median(f[max(0, int(k * p) - 1):int(k * p) + 2]) for p in (0.05, 0.5, 0.95)]
    return f"{q[0]:.0f} > {q[1]:.0f} > {q[2]:.0f} Hz (range {f.min():.0f}-{f.max():.0f})"


# ----------------------------------------------------------------------------- spectrograms
_CMAP = np.array([[0, 0, 4], [40, 11, 84], [101, 21, 110], [159, 42, 99], [212, 72, 66], [245, 125, 21],
                  [250, 193, 39], [252, 255, 164]], dtype=float)


def _colour(v):
    v = np.clip(v, 0, 1) * (len(_CMAP) - 1)
    i = np.minimum(v.astype(int), len(_CMAP) - 2)
    fr = (v - i)[..., None]
    return (_CMAP[i] * (1 - fr) + _CMAP[i + 1] * fr).astype(np.uint8)


def spectrogram_rgb(x, px_per_s=320, rows=220, fmin=50.0, fmax=12000.0, nfft=4096, hop=None, dyn=70.0):
    hop = hop or max(32, int(SR / px_per_s))
    xp = np.concatenate((np.zeros(nfft // 2), x, np.zeros(nfft)))
    fr = np.lib.stride_tricks.sliding_window_view(xp, nfft)[::hop]
    S = np.abs(np.fft.rfft(fr * np.hanning(nfft), axis=1))
    f = np.fft.rfftfreq(nfft, 1.0 / SR)
    target = np.geomspace(fmin, fmax, rows)
    M = np.stack([np.interp(target, f, s) for s in S], axis=1)
    L = 20 * np.log10(M + 1e-9)
    L = (L - (L.max() - dyn)) / dyn
    return _colour(L[::-1])  # low frequencies at the bottom


def render_spectrogram_sheet(items, path: Path, title: str, px_per_s=200, rows=160, cols=4):
    """items: list of (label, signal). Grid of strips, each with a log-frequency axis (50 Hz-12 kHz)."""
    from PIL import Image, ImageDraw
    strips = [(lab, spectrogram_rgb(sig, px_per_s, rows)) for lab, sig in items]
    lw = 44
    cw = lw + max(s.shape[1] for _, s in strips) + 12
    cols = min(cols, len(strips))
    nrow = (len(strips) + cols - 1) // cols
    rh = rows + 34
    img = Image.new("RGB", (cols * cw, 26 + nrow * rh), (20, 20, 24))
    d = ImageDraw.Draw(img)
    d.text((8, 6), title + "   (y: log freq, ticks 100/200/500/1k/2k/5k/10k Hz; x: 0.1 s minor, 1 s major)",
           fill=(230, 230, 230))
    ticks = [100, 200, 500, 1000, 2000, 5000, 10000]
    for k, (lab, s) in enumerate(strips):
        x0 = (k % cols) * cw
        y0 = 26 + (k // cols) * rh
        d.text((x0 + lw, y0), lab, fill=(250, 240, 160))
        y = y0 + 14
        img.paste(Image.fromarray(s), (x0 + lw, y))
        for tk in ticks:
            yy = y + rows - 1 - int((np.log(tk / 50.0) / np.log(12000 / 50.0)) * (rows - 1))
            d.line([(x0 + lw - 5, yy), (x0 + lw - 1, yy)], fill=(170, 170, 170))
            d.text((x0 + 4, yy - 5), f"{tk // 1000}k" if tk >= 1000 else str(tk), fill=(150, 150, 150))
        for dec in range(0, int(10 * s.shape[1] / px_per_s) + 1):
            xx = x0 + lw + int(dec * px_per_s / 10)
            d.line([(xx, y + rows), (xx, y + rows + (5 if dec % 10 == 0 else 2))], fill=(170, 170, 170))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


# ----------------------------------------------------------------------------- manifest


from .manifest import write_manifest  # noqa: E402,F401  (kept importable as io_check.write_manifest)
