"""Synthesised bluegrass-meets-chiptune instrument palette."""
from __future__ import annotations

import numpy as np

from .dsp import (SR, TWO_PI, filt, fftconv, midi_hz, ns, pulse, saw, sine, smooth_noise, smoothstep,
                  tvec, ks_pluck, sat, modal)

# Bus EQs (applied once per bus in the mixer, not per note)
BANJO_EQ = (("hp", 150, 2), ("peak", 290, 5.0, 3.0), ("peak", 1900, 3.0, 2.0), ("peak", 3600, 4.5, 2.5),
            ("notch", 700, 1.5, 3.0), ("lp", 9500, 2))
GUITAR_EQ = (("hp", 85, 2), ("peak", 110, 3.0, 2.0), ("peak", 230, 2.0, 2.0), ("notch", 450, 1.2, 3.0),
             ("peak", 2600, 2.0, 1.5), ("lp", 6500, 2))
FIDDLE_EQ = (("hp", 190, 2), ("peak", 480, 4.0, 1.8), ("notch", 1300, 1.5, 3.0), ("peak", 2900, 5.0, 1.6),
             ("lp", 5200, 2))
SQUARE_EQ = (("hp", 180, 1), ("lp", 7000, 2))
BASS_EQ = (("hp", 35, 2), ("lp", 1100, 2))  # noqa
WHISTLE_EQ = (("hp", 400, 2), ("lp", 7000, 2))


def ATTACK(n: int, sec: float) -> np.ndarray:
    """Sub-millisecond onset ramp: keeps the punch but avoids a hard step on sample 0."""
    return smoothstep(tvec(n) / sec)


# ----------------------------------------------------------------------------- note helpers
NOTE_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_midi(tok: str) -> int:
    """'F#5' -> 78, 'Bb3' -> 58."""
    pc = NOTE_PC[tok[0].upper()]
    i = 1
    while i < len(tok) and tok[i] in "#b":
        pc += 1 if tok[i] == "#" else -1
        i += 1
    octv = int(tok[i:])
    return 12 * (octv + 1) + pc


CHORD_Q = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11),
           "dim": (0, 3, 6), "sus4": (0, 5, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "5": (0, 7)}


def parse_chord(sym: str):
    """'F#m7/C#' -> (root_pc, intervals, bass_pc)."""
    bass = None
    if "/" in sym:
        sym, b = sym.split("/")
        bass = note_midi(b + "0") % 12
    root = NOTE_PC[sym[0]]
    i = 1
    while i < len(sym) and sym[i] in "#b":
        root += 1 if sym[i] == "#" else -1
        i += 1
    q = CHORD_Q[sym[i:]]
    root %= 12
    return root, q, (root if bass is None else bass)


def chord_tones(sym: str, lo: int, hi: int):
    root, q, _ = parse_chord(sym)
    pcs = {(root + iv) % 12 for iv in q}
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]


def guitar_voicing(sym: str):
    root, q, bass = parse_chord(sym)
    b = 40 + ((bass - 40) % 12)  # lowest bass >= E2
    if b > 47:
        b -= 12
    pcs = [(root + iv) % 12 for iv in q]
    notes = [b]
    cur = b
    while len(notes) < 6:
        cands = [m for m in range(cur + 3, cur + 10) if m % 12 in pcs]
        if not cands or cands[0] > 67:
            break
        cur = cands[0]
        notes.append(cur)
    return notes


# ----------------------------------------------------------------------------- plucked
class PluckCache:
    """Caches rendered plucks per (instrument, midi, variant) so long tracks render fast.
    Variants keep repeated notes from sounding machine-identical."""

    def __init__(self, seed: int):
        self.seed = seed
        self.cache = {}

    def get(self, key, fn):
        if key not in self.cache:
            self.cache[key] = fn(np.random.default_rng(abs(hash_key(key, self.seed))))
        return self.cache[key]


def hash_key(key, seed):
    import zlib
    return zlib.crc32(repr((key, seed)).encode()) & 0x7FFFFFFF


def banjo_pluck(midi: int, rng, length: float = None) -> np.ndarray:
    f = float(midi_hz(midi))
    t60 = float(np.interp(midi, [48, 88], [1.7, 0.55]))
    n_len = length or min(t60 * 1.05, 2.2)
    y = ks_pluck(f, n_len, rng, t60=t60, stretch=0.2, bright=0.9, pick=0.09)
    click = filt(rng.standard_normal(ns(0.005)), ("hp", 2500, 2)) * np.linspace(1, 0, ns(0.005)) ** 2
    y[:len(click)] += 0.5 * click
    # the tension "twang": a tiny inharmonic metallic ring riding the attack
    ring = modal(len(y), [(f * 2.76, 0.05, 0.08), (f * 5.40, 0.03, 0.05)], rng)
    return (y + ring) * ATTACK(len(y), 0.0006)


def guitar_pluck(midi: int, rng, mute: bool = False) -> np.ndarray:
    f = float(midi_hz(midi))
    if mute:
        y = ks_pluck(f, 0.3, rng, t60=0.25, stretch=0.5, bright=0.25, pick=0.2)
        return y * np.exp(-tvec(len(y)) / 0.05) * ATTACK(len(y), 0.001)
    y = ks_pluck(f, 2.0, rng, t60=2.0, stretch=0.42, bright=0.4, pick=0.18)
    return y * ATTACK(len(y), 0.001)


def strum(notes, cache: PluckCache, rng, down=True, mute=False, spread=0.011, vel=1.0, var=0):
    ordered = notes if down else notes[::-1]
    parts = []
    for i, m in enumerate(ordered):
        y = cache.get(("gtr", m, mute, (var + i) % 3), lambda r, m=m: guitar_pluck(m, r, mute))
        off = ns(i * spread * rng.uniform(0.8, 1.2))
        g = vel * (0.8 + 0.2 * rng.random()) * (0.85 if (down and i == 0) else 1.0)
        parts.append((off, y * g))
    n = max(o + len(y) for o, y in parts)
    out = np.zeros(n)
    for o, y in parts:
        out[o:o + len(y)] += y
    return out


# ----------------------------------------------------------------------------- bass and drums
def bass_note(midi: int, dur: float, vel: float = 1.0, deep: bool = False, rng=None) -> np.ndarray:
    f = float(midi_hz(midi))
    n = ns(dur + (0.25 if deep else 0.08))
    t = tvec(n)
    fr = f * (1.0 + 0.012 * np.exp(-t / 0.02))
    ph = TWO_PI * np.cumsum(fr) / SR
    tau = 0.9 if deep else float(np.clip(0.28 + dur * 0.3, 0.2, 0.6))
    y = (np.sin(ph) + 0.45 * np.exp(-t / (tau * 0.6)) * np.sin(2 * ph)
         + 0.2 * np.exp(-t / (tau * 0.4)) * np.sin(3 * ph) + 0.08 * np.exp(-t / 0.08) * np.sin(4 * ph))
    if deep:
        y = sat(np.sin(ph) + 0.25 * np.sin(2 * ph) * np.exp(-t / 0.3), 1.6)
    env = np.minimum(t / 0.004, 1.0) * np.exp(-t / tau)
    rel = smoothstep((dur + 0.06 - t) / 0.06) if not deep else smoothstep((dur + 0.2 - t) / 0.2)
    y = y * env * rel
    if rng is not None:
        th = filt(rng.standard_normal(ns(0.012)), ("lp", 900, 2)) * np.linspace(1, 0, ns(0.012)) * ATTACK(ns(0.012), 0.001)
        y[:len(th)] += 0.25 * th
    return y * vel


def kick(rng, vel=1.0, kind="soft") -> np.ndarray:
    if kind == "boom":
        n, f_lo, f_hi, tf, ta = ns(0.5), 46.0, 120.0, 0.035, 0.32
    elif kind == "punch":
        n, f_lo, f_hi, tf, ta = ns(0.35), 52.0, 150.0, 0.025, 0.2
    else:
        n, f_lo, f_hi, tf, ta = ns(0.3), 55.0, 110.0, 0.02, 0.14
    t = tvec(n)
    fr = f_lo + f_hi * np.exp(-t / tf)
    y = np.sin(TWO_PI * np.cumsum(fr) / SR) * np.exp(-t / ta)
    y *= smoothstep(t / 0.002)
    click = filt(rng.standard_normal(ns(0.004)), ("hp", 1500, 2), ("lp", 6000, 1)) * np.linspace(1, 0, ns(0.004))
    y[:len(click)] += 0.35 * click * ATTACK(len(click), 0.0005)
    return sat(y * 1.2, 1.5) * vel


def snare(rng, vel=1.0, kind="light") -> np.ndarray:
    dec = {"light": 0.09, "boombap": 0.16, "roll": 0.06}[kind]
    n = ns(dec * 5)
    t = tvec(n)
    tone = np.sin(TWO_PI * 185 * t) * np.exp(-t / 0.05) + 0.5 * np.sin(TWO_PI * 330 * t) * np.exp(-t / 0.03)
    nz = filt(rng.standard_normal(n), ("hp", 900, 2), ("peak", 4000, 3.0, 1.0), ("lp", 10000, 2))
    y = 0.55 * tone + nz * np.exp(-t / dec)
    y *= smoothstep(t / 0.001)
    return sat(y, 1.3) * vel


def brush(rng, vel=1.0, swish=False) -> np.ndarray:
    n = ns(0.35 if swish else 0.12)
    t = tvec(n)
    nz = filt(rng.standard_normal(n), ("hp", 1800, 2), ("lp", 7000, 2))
    if swish:
        env = smoothstep(t / 0.05) * np.exp(-np.maximum(t - 0.05, 0) / 0.09)
    else:
        env = smoothstep(t / 0.003) * np.exp(-t / 0.03)
    return nz * env * vel


def washboard(rng, vel=1.0, scrape=False) -> np.ndarray:
    if scrape:
        n = ns(0.09)
        t = tvec(n)
        ridges = 0.5 + 0.5 * np.sin(TWO_PI * 110 * t) ** 8
        nz = filt(rng.standard_normal(n), ("hp", 2500, 2), ("peak", 5500, 5.0, 2.0), ("lp", 11000, 2))
        return nz * ridges * smoothstep(t / 0.01) * np.exp(-t / 0.035) * vel
    n = ns(0.06)
    t = tvec(n)
    nz = filt(rng.standard_normal(n), ("hp", 3000, 2), ("peak", 6200, 6.0, 3.0), ("lp", 12000, 2))
    return nz * np.exp(-t / 0.012) * smoothstep(t / 0.0007) * vel


def clap(rng, vel=1.0) -> np.ndarray:
    n = ns(0.25)
    t = tvec(n)
    nz = filt(rng.standard_normal(n), ("hp", 700, 2), ("peak", 1300, 6.0, 1.2), ("lp", 7000, 2))
    env = np.zeros(n)
    for d in (0.0, 0.009, 0.019):
        m = t >= d
        env[m] += np.exp(-(t[m] - d) / 0.006)
    m = t >= 0.026
    env[m] += 0.9 * np.exp(-(t[m] - 0.026) / 0.06)
    return nz * env * ATTACK(n, 0.0005) * vel


def hat(rng, vel=1.0, open_=False) -> np.ndarray:
    n = ns(0.25 if open_ else 0.06)
    t = tvec(n)
    nz = filt(rng.standard_normal(n), ("hp", 7000, 2), ("peak", 10000, 3.0, 1.5))
    return nz * np.exp(-t / (0.09 if open_ else 0.014)) * ATTACK(n, 0.0005) * vel


def cymbal(rng, vel=1.0, dur=1.2) -> np.ndarray:
    n = ns(dur)
    t = tvec(n)
    metal = sum(pulse(f * 2.0, n, 0.5, rng.random()) for f in (205.3, 304.4, 369.6, 522.7, 540.0, 800.0))
    nz = rng.standard_normal(n)
    y = filt(0.25 * metal + nz, ("hp", 5200, 2), ("peak", 8500, 4.0, 1.2), ("lp", 15000, 1))
    return y * np.exp(-t / (dur * 0.3)) * smoothstep(t / 0.001) * vel


def vinyl_crackle(n: int, rng, rate=14.0) -> np.ndarray:
    out = np.zeros(n)
    k = int(rate * n / SR)
    pos = rng.integers(0, n, k)
    amp = rng.pareto(3.0, k) * 0.15
    np.add.at(out, pos, amp * rng.choice((-1.0, 1.0), k))
    out = filt(out, ("hp", 1200, 2), ("lp", 9000, 1), circular=True)
    hiss = filt(rng.standard_normal(n), ("hp", 3000, 1), ("lp", 9000, 2), circular=True) * 0.012
    return out + hiss


# ----------------------------------------------------------------------------- melodic voices
def square_note(midi: float, dur: float, vel=1.0, duty=0.25, vib=True, blip=True) -> np.ndarray:
    n = ns(dur + 0.05)
    t = tvec(n)
    semis = np.full(n, float(midi))
    if blip:
        semis += 12.0 * (t < 0.018)
    if vib:
        semis += 0.14 * smoothstep((t - 0.14) / 0.12) * np.sin(TWO_PI * 5.6 * t)
    y = pulse(midi_hz(semis), n, duty)
    env = np.minimum(t / 0.003, 1) * (0.72 + 0.28 * np.exp(-t / 0.08)) * smoothstep((dur + 0.03 - t) / 0.03)
    return y * env * vel


def _phrases(events, gap=0.03):
    ph = []
    for e in sorted(events, key=lambda e: e[0]):
        if ph and e[0] - (ph[-1][-1][0] + ph[-1][-1][1]) < gap:
            ph[-1].append(e)
        else:
            ph.append([e])
    return ph


def bowed_phrase(phrase, rng, kind="fiddle", step_s=0.1):
    """Render a legato phrase as one continuous voice.
    phrase: list of (start_s, dur_s, midi, vel, flags). Returns (start_sample, signal)."""
    t0 = phrase[0][0]
    t_end = phrase[-1][0] + phrase[-1][1]
    rel = 0.09 if kind == "fiddle" else 0.07
    n = ns(t_end - t0 + rel + 0.02)
    t = tvec(n) + t0
    semis = np.zeros(n)
    vib_d = np.zeros(n)
    amp = np.zeros(n)
    art = np.ones(n)
    burst = np.zeros(n)
    glide = 0.018 if kind == "fiddle" else 0.045
    prev = None
    for i, (s, d, m, v, fl) in enumerate(phrase):
        e = s + d if i == len(phrase) - 1 else phrase[i + 1][0]
        seg = (t >= s) & (t < e + (rel if i == len(phrase) - 1 else 0))
        semis[seg] = m
        if prev is not None and s - prev[1] < 0.03:
            gm = (t >= s) & (t < s + glide)
            semis[gm] = prev[0] + (m - prev[0]) * smoothstep((t[gm] - s) / glide)
        if "~" in fl:
            gm = (t >= s) & (t < s + 0.08)
            semis[gm] -= 2.0 * (1 - smoothstep((t[gm] - s) / 0.08))
        vd = 0.24 if kind == "fiddle" else 0.3
        onset = 0.13 if d > 0.3 else 0.08
        vib_d[seg] = vd * smoothstep((t[seg] - s - onset) / 0.22) * (1.0 if d > 0.22 else 0.35)
        amp[seg] = v
        if i > 0:
            art *= 1.0 - 0.45 * np.exp(-((t - s) / 0.010) ** 2)
        burst += np.exp(-np.maximum(t - s, 0) / 0.022) * (t >= s)
        if "*" in fl:  # measured tremolo: re-bow every step
            k = s + step_s
            while k < e - 0.01:
                art *= 1.0 - 0.55 * np.exp(-((t - k) / 0.009) ** 2)
                burst += 0.6 * np.exp(-np.maximum(t - k, 0) / 0.015) * (t >= k)
                k += step_s
        if "^" in fl:  # staccato
            cut = (t > s + d * 0.5)
            amp[seg & cut] *= 0.0
        prev = (m, e)
    # smooth amplitude steps (a bow cannot jump)
    k = np.hanning(ns(0.012))
    amp = np.convolve(amp, k / k.sum(), mode="same")
    tt = tvec(n)
    env = smoothstep(tt / (0.035 if kind == "fiddle" else 0.05)) * smoothstep((n / SR - tt) / rel)
    rate = 5.7 + 0.3 * smooth_noise(n, 1.5, rng) if kind == "fiddle" else 5.0
    lfo = np.sin(TWO_PI * np.cumsum(np.broadcast_to(rate, (n,))) / SR + rng.uniform(0, TWO_PI))
    f0 = midi_hz(semis + vib_d * lfo + 0.03 * smooth_noise(n, 6.0, rng))
    if kind == "fiddle":
        y = saw(f0, n) + 0.35 * saw(f0 * 1.0021, n, rng.random())
        bow = filt(rng.standard_normal(n), ("hp", 2200, 2), ("lp", 8000, 1))
        y = y + bow * (0.07 + 0.35 * np.minimum(burst, 1.5))
    else:  # whistle
        y = np.sin(TWO_PI * np.cumsum(f0) / SR) + 0.03 * np.sin(2 * TWO_PI * np.cumsum(f0) / SR)
        br = filt(rng.standard_normal(n), ("bp", float(np.median(f0)), 3.0))
        y = y + 0.12 * br
    return ns(t0), y * amp * art * env


def fiddle_track(events, total_n: int, rng, step_s: float = 0.1, kind="fiddle") -> np.ndarray:
    out = np.zeros(total_n)
    for ph in _phrases(events):
        s, y = bowed_phrase(ph, rng, kind, step_s)
        e = min(total_n, s + len(y))
        out[s:e] += y[:e - s]
    return out
