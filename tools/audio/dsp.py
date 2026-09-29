"""Core DSP for the Barnyard Baash audio generator.

numpy only (no scipy). Recursive filters are avoided on purpose: static filters are
minimum-phase FIRs designed from a magnitude curve and applied by FFT convolution,
time-varying filters run in the STFT domain, and Karplus-Strong is vectorised one
delay-line period at a time. Everything is deterministic given the seed.
"""
from __future__ import annotations

import functools
import zlib

import numpy as np

SR = 44100
TWO_PI = 2.0 * np.pi


# ----------------------------------------------------------------------------- basics
def seed_for(name: str) -> int:
    """Stable per-name seed (Python's hash() is salted per process, crc32 is not)."""
    return zlib.crc32(name.encode("utf-8")) & 0xFFFFFFFF


def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng(seed_for(name))


def ns(sec: float) -> int:
    return int(round(sec * SR))


def tvec(n: int) -> np.ndarray:
    return np.arange(n) / SR


def midi_hz(m):
    return 440.0 * 2.0 ** ((np.asarray(m, dtype=float) - 69.0) / 12.0)


def db(x):
    return 20.0 * np.log10(np.maximum(np.abs(x), 1e-12))


def undb(d):
    return 10.0 ** (np.asarray(d, dtype=float) / 20.0)


def curve(t, pts):
    """Piecewise-linear curve through (time, value) points."""
    ts, vs = zip(*pts)
    return np.interp(t, ts, vs)


def curve_exp(t, pts):
    """Piecewise-geometric curve (linear in log space). Good for pitch and cutoff."""
    ts, vs = zip(*pts)
    return np.exp(np.interp(t, ts, np.log(vs)))


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def place(buf: np.ndarray, sig: np.ndarray, start: int, gain: float = 1.0, wrap: bool = False):
    """Add sig into buf at sample offset start. wrap=True folds overflow to the start (loops)."""
    n = len(buf)
    if wrap:
        idx = (start + np.arange(len(sig))) % n
        np.add.at(buf, idx, sig * gain)
        return buf
    if start >= n:
        return buf
    s0 = max(start, 0)
    k0 = s0 - start
    k1 = min(len(sig), n - start)
    if k1 > k0:
        buf[s0:start + k1] += sig[k0:k1] * gain
    return buf


# ----------------------------------------------------------------------------- noise
def white(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.standard_normal(n)


def smooth_noise(n: int, rate: float, rng: np.random.Generator) -> np.ndarray:
    """Band-limited random signal (unit RMS, zero mean), bandwidth ~rate Hz.
    Built in the frequency domain, so it is exactly periodic over n samples."""
    spec = rng.standard_normal(n // 2 + 1) + 1j * rng.standard_normal(n // 2 + 1)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= np.exp(-0.5 * (f / max(rate, 1e-3)) ** 2)
    spec[0] = 0.0
    x = np.fft.irfft(spec, n)
    s = x.std()
    return x / s if s > 0 else x


# ----------------------------------------------------------------------------- oscillators
def phase_of(freq, n: int, phase0: float = 0.0) -> np.ndarray:
    """Phase in cycles (unwrapped) for a scalar or per-sample frequency."""
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    inc = f / SR
    return phase0 + np.concatenate(([0.0], np.cumsum(inc[:-1])))


def _blep(t, dt):
    out = np.zeros_like(t)
    m = t < dt
    x = t[m] / dt[m]
    out[m] = x + x - x * x - 1.0
    m2 = t > 1.0 - dt
    x = (t[m2] - 1.0) / dt[m2]
    out[m2] = x * x + x + x + 1.0
    return out


def saw(freq, n: int, phase0: float = 0.0) -> np.ndarray:
    ph = phase_of(freq, n, phase0) % 1.0
    dt = np.clip(np.broadcast_to(np.asarray(freq, float), (n,)) / SR, 1e-6, 0.5)
    return 2.0 * ph - 1.0 - _blep(ph, dt)


def pulse(freq, n: int, duty=0.5, phase0: float = 0.0) -> np.ndarray:
    ph = phase_of(freq, n, phase0) % 1.0
    dt = np.clip(np.broadcast_to(np.asarray(freq, float), (n,)) / SR, 1e-6, 0.5)
    d = np.broadcast_to(np.asarray(duty, float), (n,))
    s1 = 2.0 * ph - 1.0 - _blep(ph, dt)
    ph2 = (ph - d) % 1.0
    s2 = 2.0 * ph2 - 1.0 - _blep(ph2, dt)
    return 0.5 * (s1 - s2)


def tri(freq, n: int, phase0: float = 0.0) -> np.ndarray:
    ph = phase_of(freq, n, phase0 + 0.25) % 1.0
    return 2.0 * np.abs(2.0 * ph - 1.0) - 1.0


def sine(freq, n: int, phase0: float = 0.0) -> np.ndarray:
    return np.sin(TWO_PI * phase_of(freq, n, phase0))


def modal(n: int, modes, rng=None) -> np.ndarray:
    """Sum of exponentially decaying sinusoids. modes = [(freq, tau_s, amp), ...]."""
    t = tvec(n)
    out = np.zeros(n)
    for i, (f, tau, a) in enumerate(modes):
        if f >= 0.49 * SR:
            continue
        ph = rng.uniform(0, TWO_PI) if rng is not None else 0.0
        out += a * np.exp(-t / tau) * np.sin(TWO_PI * f * t + ph)
    return out


# ----------------------------------------------------------------------------- envelopes
def env_ad(n: int, attack: float, decay_tau: float) -> np.ndarray:
    t = tvec(n)
    a = np.clip(t / max(attack, 1e-5), 0.0, 1.0)
    return a * np.exp(-np.maximum(t - attack, 0.0) / decay_tau)


def env_pts(n: int, pts) -> np.ndarray:
    return curve(tvec(n), pts)


def fade(x: np.ndarray, fin: float = 0.0, fout: float = 0.0) -> np.ndarray:
    x = x.copy()
    a = ns(fin)
    b = ns(fout)
    if a > 0:
        x[:a] *= np.sin(0.5 * np.pi * np.linspace(0, 1, a, endpoint=False)) ** 2
    if b > 0:
        x[-b:] *= np.cos(0.5 * np.pi * np.linspace(0, 1, b)) ** 2
    return x


# ----------------------------------------------------------------------------- filter design
def _safe(f):
    return np.maximum(f, 1e-6)


def mag_spec(spec, f: np.ndarray) -> np.ndarray:
    """Magnitude response of a filter spec: tuple of stages, e.g.
    (('hp', 80, 2), ('lp', 4000, 2), ('peak', 3000, 4.0, 1.5), ('bp', 1000, 4))."""
    m = np.ones_like(f)
    for st in spec:
        kind = st[0]
        if kind == "lp":
            _, fc, order = st
            m = m / np.sqrt(1.0 + (f / fc) ** (2 * order))
        elif kind == "hp":
            _, fc, order = st
            m = m / np.sqrt(1.0 + (fc / _safe(f)) ** (2 * order))
        elif kind == "bp":  # resonant bandpass, peak gain 1, 'q' = fc/bandwidth
            _, fc, q = st
            x = f / fc - fc / _safe(f)
            m = m / np.sqrt(1.0 + (q * x) ** 2)
        elif kind == "peak":
            _, fc, gdb, q = st
            x = f / fc - fc / _safe(f)
            bump = 1.0 / (1.0 + (q * x) ** 2)
            m = m * 10.0 ** (gdb / 20.0 * bump)
        elif kind == "hs":
            _, fc, gdb = st
            s = 1.0 / (1.0 + (fc / _safe(f)) ** 2)
            m = m * 10.0 ** (gdb / 20.0 * s)
        elif kind == "ls":
            _, fc, gdb = st
            s = 1.0 / (1.0 + (f / fc) ** 2)
            m = m * 10.0 ** (gdb / 20.0 * s)
        elif kind == "notch":
            _, fc, q, depth_db = st
            x = f / fc - fc / _safe(f)
            bump = 1.0 / (1.0 + (q * x) ** 2)
            m = m * 10.0 ** (-abs(depth_db) / 20.0 * bump)
        elif kind == "gain":
            m = m * 10.0 ** (st[1] / 20.0)
        else:
            raise ValueError(kind)
    return m


def _ring_time(spec) -> float:
    """Rough time for the filter's impulse response to die away."""
    T = 0.0
    for st in spec:
        kind = st[0]
        if kind in ("lp", "hp", "hs", "ls"):
            T = max(T, 3.0 * max(1, st[2] if kind in ("lp", "hp") else 1) / st[1])
        elif kind == "bp":
            T = max(T, 3.0 * max(1.0, st[2]) / st[1])
        elif kind in ("peak", "notch"):
            q = st[3] if kind == "peak" else st[2]
            T = max(T, 3.0 * max(1.0, q) / st[1])
    return T


@functools.lru_cache(maxsize=512)
def minphase_ir(spec: tuple, ntaps: int = 0) -> np.ndarray:
    """Minimum-phase FIR (real cepstrum method) matching mag_spec(spec)."""
    if ntaps <= 0:
        ntaps = int(np.clip(2.5 * _ring_time(spec) * SR, 256, 65536))
        ntaps = 1 << int(np.ceil(np.log2(ntaps)))
    nfft = ntaps * 8
    f = np.fft.rfftfreq(nfft, 1.0 / SR)
    mag = np.maximum(mag_spec(spec, f), 1e-7)
    cep = np.fft.irfft(np.log(mag), nfft)
    w = np.zeros(nfft)
    w[0] = 1.0
    w[1:nfft // 2] = 2.0
    w[nfft // 2] = 1.0
    h = np.fft.irfft(np.exp(np.fft.rfft(cep * w, nfft)), nfft)[:ntaps]
    tail = max(8, ntaps // 8)
    h[-tail:] *= np.cos(0.5 * np.pi * np.linspace(0, 1, tail)) ** 2
    return h


def _fast_len(n: int) -> int:
    best = 1 << int(np.ceil(np.log2(max(n, 2))))
    p5 = 1
    while p5 < best:
        p35 = p5
        while p35 < best:
            p = p35
            while p < n:
                p *= 2
            best = min(best, p)
            p35 *= 3
        p5 *= 5
    return best


def fftconv(x: np.ndarray, h: np.ndarray, circular: bool = False, full: bool = False) -> np.ndarray:
    """Linear (or circular over len(x)) convolution. Works on 1-D arrays."""
    if circular:
        n = len(x)
        hh = np.zeros(n)
        if len(h) <= n:
            hh[:len(h)] = h
        else:  # fold a long IR onto the loop
            for i in range(0, len(h), n):
                seg = h[i:i + n]
                hh[:len(seg)] += seg
        return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(hh), n)
    m = len(x) + len(h) - 1
    L = _fast_len(m)
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(h, L), L)[:m]
    return y if full else y[:len(x)]


def filt(x: np.ndarray, *spec, circular: bool = False, full: bool = False, ntaps: int = 0) -> np.ndarray:
    return fftconv(x, minphase_ir(tuple(spec), ntaps), circular=circular, full=full)


# ----------------------------------------------------------------------------- STFT tools
def stft_filter(x: np.ndarray, gain_fn, nfft: int = 1024, hop: int = 256, circular: bool = False) -> np.ndarray:
    """Time-varying zero-phase filter. gain_fn(t[:,None] seconds, f[None,:] Hz) -> gains."""
    n = len(x)
    if circular:
        xp = np.concatenate((x[-nfft:], x, x[:nfft + hop]))
    else:
        xp = np.concatenate((np.zeros(nfft), x, np.zeros(nfft + hop)))
    win = np.sqrt(np.hanning(nfft + 1)[:-1])
    frames = np.lib.stride_tricks.sliding_window_view(xp, nfft)[::hop]
    nfr = frames.shape[0]
    spec = np.fft.rfft(frames * win, axis=1)
    tc = (np.arange(nfr) * hop + nfft / 2 - nfft) / SR  # frame centre in x time
    if circular:
        tc = tc % (n / SR)
    f = np.fft.rfftfreq(nfft, 1.0 / SR)
    g = gain_fn(tc[:, None], f[None, :])
    spec = spec * g
    y_fr = np.fft.irfft(spec, nfft, axis=1) * win
    out = np.zeros(len(xp) + nfft)
    wsum = np.zeros(len(xp) + nfft)
    idx = (np.arange(nfr) * hop)[:, None] + np.arange(nfft)[None, :]
    np.add.at(out, idx.ravel(), y_fr.ravel())
    np.add.at(wsum, idx.ravel(), np.broadcast_to(win * win, (nfr, nfft)).ravel())
    out = out / np.maximum(wsum, 1e-3)
    return out[nfft:nfft + n]


def shaped_noise(n: int, gain_fn, rng: np.random.Generator, nfft: int = 1024, hop: int = 256,
                 circular: bool = False) -> np.ndarray:
    return stft_filter(rng.standard_normal(n), gain_fn, nfft, hop, circular)


def res(f, fc, bw):
    """Two-pole resonance magnitude, peak 1 at fc, -3 dB bandwidth bw (all may be arrays)."""
    f = np.maximum(f, 1e-3)
    return 1.0 / np.sqrt(1.0 + ((f * f - fc * fc) / (f * bw)) ** 2)


# ----------------------------------------------------------------------------- plucked strings
def ks_pluck(freq: float, dur: float, rng: np.random.Generator, t60: float = 1.5, stretch: float = 0.5,
             bright: float = 0.5, pick: float = 0.13, exc: np.ndarray | None = None) -> np.ndarray:
    """Karplus-Strong string, vectorised per period. stretch in (0, 0.5]: 0.5 = darkest loop filter.
    bright in [0, 1] shapes the excitation; pick = pluck position (fraction of the string)."""
    n = ns(dur)
    P = SR / freq
    S = float(np.clip(stretch, 0.02, 0.5))
    D = P - S
    L = int(np.floor(D))
    fr = D - L
    if L < 3:
        L, fr = 3, 0.0
    g = 10.0 ** (-3.0 / (t60 * freq))
    c0 = g * (1 - S) * (1 - fr)
    c1 = g * ((1 - S) * fr + S * (1 - fr))
    c2 = g * S * fr
    if exc is None:
        m = max(int(round(P)), 4)
        e = rng.uniform(-1, 1, m)
        # brightness: blend raw noise with a smoothed copy
        sm = np.convolve(e, np.ones(4) / 4, mode="same")
        e = bright * e + (1 - bright) * sm
        k = int(round(pick * P))
        if 1 <= k < m:
            e = e - np.concatenate((np.zeros(k), e[:-k]))
        e -= e.mean()
        exc = e
    pad = L + 3
    y = np.zeros(pad + n)
    x = np.zeros(pad + n)
    x[pad:pad + min(len(exc), n)] = exc[:n]
    for m0 in range(pad, pad + n, L):
        m1 = min(m0 + L, pad + n)
        y[m0:m1] = (x[m0:m1] + c0 * y[m0 - L:m1 - L] + c1 * y[m0 - L - 1:m1 - L - 1]
                    + c2 * y[m0 - L - 2:m1 - L - 2])
    return y[pad:]


# ----------------------------------------------------------------------------- nonlinear / misc
def sat(x: np.ndarray, drive: float = 1.0) -> np.ndarray:
    if drive <= 1e-6:
        return x
    return np.tanh(drive * x) / np.tanh(drive)


def softclip(x: np.ndarray, ceiling: float) -> np.ndarray:
    """Transparent below 0.5*ceiling, smooth tanh knee above, never exceeds ceiling."""
    knee = 0.5 * ceiling
    a = np.abs(x)
    over = a > knee
    y = x.copy()
    y[over] = np.sign(x[over]) * (knee + (ceiling - knee) * np.tanh((a[over] - knee) / (ceiling - knee)))
    return y


def pan_gains(p: float):
    """Constant-power pan, p in [-1, 1]."""
    ang = (p + 1.0) * 0.25 * np.pi
    return np.cos(ang), np.sin(ang)


def read_at(src: np.ndarray, pos: np.ndarray) -> np.ndarray:
    """Read src at fractional sample positions (linear interpolation, zero outside)."""
    return np.interp(pos, np.arange(len(src)), src, left=0.0, right=0.0)


def normalize(x: np.ndarray, peak_db: float = -1.0) -> np.ndarray:
    p = np.max(np.abs(x))
    return x if p <= 0 else x * (undb(peak_db) / p)


def rms_db(x: np.ndarray) -> float:
    return float(db(np.sqrt(np.mean(np.square(x)))))


def active_rms(x: np.ndarray, floor_db: float = -45.0, win: int = 2048) -> float:
    """RMS over the windows that are not near-silent (for levelling sparse parts)."""
    if x.ndim > 1:
        x = x.mean(axis=1)
    m = len(x) // win
    if m == 0:
        return float(np.sqrt(np.mean(x * x)))
    blocks = np.sqrt(np.mean(x[:m * win].reshape(m, win) ** 2, axis=1))
    top = blocks.max()
    act = blocks[blocks > top * undb(floor_db)]
    return float(np.sqrt(np.mean(act ** 2))) if len(act) else float(top)


def echo_ir(delays_s, gains) -> np.ndarray:
    n = ns(max(delays_s)) + 1
    h = np.zeros(n)
    for d, g in zip(delays_s, gains):
        h[ns(d)] += g
    return h


def room_ir(t60: float = 1.0, seed: int = 1, predelay: float = 0.012, hf_ratio: float = 0.45,
            early=True) -> np.ndarray:
    """Synthetic stereo room impulse response, shape (n, 2), unit energy per channel."""
    rng = np.random.default_rng(seed)
    n = ns(t60 * 1.3 + predelay)
    t = tvec(n)
    out = np.zeros((n, 2))
    for ch in range(2):
        nz = rng.standard_normal(n)
        lo = filt(nz, ("lp", 600, 2))
        hi = filt(nz, ("hp", 4000, 2))
        mid = nz - lo - hi
        k = 6.91
        ir = (lo * np.exp(-k * t / (t60 * 1.15)) + mid * np.exp(-k * t / t60)
              + hi * np.exp(-k * t / (t60 * hf_ratio)))
        ir *= smoothstep((t - predelay) / 0.03)
        ir[t < predelay] = 0.0
        if early:
            pk = np.max(np.abs(ir))
            for d, g in zip(rng.uniform(0.003, 0.028, 6), rng.uniform(0.3, 0.8, 6)):
                ir[ns(d + predelay * 0.3)] += g * pk * rng.choice((-1.0, 1.0))
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, ch] = ir
    return out


# ----------------------------------------------------------------------------- loudness
def _biquad_mag(b, a, f):
    w = TWO_PI * f / SR
    z1 = np.exp(-1j * w)
    z2 = z1 * z1
    return np.abs((b[0] + b[1] * z1 + b[2] * z2) / (a[0] + a[1] * z1 + a[2] * z2))


def kweight_mag(f):
    # BS.1770 pre-filter (high shelf) + RLB high-pass, coefficients re-derived for 44.1 kHz
    G, Q, fc = 4.0, 1 / np.sqrt(2), 1500.0
    A = 10 ** (G / 40)
    w0 = TWO_PI * fc / SR
    al = np.sin(w0) / (2 * Q)
    cw = np.cos(w0)
    b = [A * ((A + 1) + (A - 1) * cw + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * cw),
         A * ((A + 1) + (A - 1) * cw - 2 * np.sqrt(A) * al)]
    a = [(A + 1) - (A - 1) * cw + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * cw),
         (A + 1) - (A - 1) * cw - 2 * np.sqrt(A) * al]
    m1 = _biquad_mag(b, a, f)
    fc2, Q2 = 38.0, 0.5
    w0 = TWO_PI * fc2 / SR
    al = np.sin(w0) / (2 * Q2)
    cw = np.cos(w0)
    b2 = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
    a2 = [1 + al, -2 * cw, 1 - al]
    return m1 * _biquad_mag(b2, a2, f)


def lufs(x: np.ndarray, circular: bool = True) -> float:
    """Integrated loudness (BS.1770-4 gating). x shape (n,) or (n, ch)."""
    if x.ndim == 1:
        x = x[:, None]
    n = x.shape[0]
    f = np.fft.rfftfreq(n, 1.0 / SR)
    km = kweight_mag(f)
    y = np.fft.irfft(np.fft.rfft(x, axis=0) * km[:, None], n, axis=0)
    blk, hop = ns(0.4), ns(0.1)
    if circular:
        y = np.concatenate((y, y[:blk]), axis=0)
    ms = []
    for s in range(0, y.shape[0] - blk + 1, hop):
        if circular and s >= n:
            break
        ms.append(np.sum(np.mean(y[s:s + blk] ** 2, axis=0)))
    ms = np.array(ms)
    lk = -0.691 + 10 * np.log10(np.maximum(ms, 1e-20))
    g1 = ms[lk > -70]
    if len(g1) == 0:
        return -70.0
    rel = -0.691 + 10 * np.log10(np.mean(g1)) - 10
    g2 = ms[(lk > -70) & (lk > rel)]
    return float(-0.691 + 10 * np.log10(np.mean(g2)))
