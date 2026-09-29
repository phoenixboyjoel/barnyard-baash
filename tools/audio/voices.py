"""Cartoon animal voices, MC Hayseed's babble, and crowd voices.

Engine: additive source-filter synthesis. Each harmonic k of a (possibly gliding, wobbling)
fundamental is weighted by a parallel bank of formant resonances evaluated at k*f0(t), so
formants and pitch can move independently and everything stays vectorised. Aspiration and
breath noise are shaped in the STFT domain with the same formant tracks.
"""
from __future__ import annotations

import numpy as np

from .dsp import (SR, TWO_PI, curve, curve_exp, filt, fftconv, ns, place, res, room_ir, sat, shaped_noise,
                  smooth_noise, smoothstep, tvec)

VOWELS = {  # (F, bandwidth, gain)
    "a": [(730, 90, 1.0), (1090, 110, 0.55), (2440, 170, 0.28), (3400, 250, 0.1)],
    "e": [(530, 80, 1.0), (1840, 110, 0.5), (2480, 160, 0.32), (3500, 250, 0.1)],
    "i": [(290, 60, 1.0), (2290, 110, 0.4), (3010, 170, 0.32), (3700, 250, 0.1)],
    "o": [(570, 80, 1.0), (840, 90, 0.65), (2410, 170, 0.15), (3400, 250, 0.05)],
    "u": [(310, 70, 1.0), (870, 90, 0.42), (2240, 170, 0.1), (3300, 250, 0.03)],
}


def _arr(x, n):
    return np.broadcast_to(np.asarray(x, dtype=float), (n,))


def formant_voice(n, f0, formants, rng, *, amp=None, source="saw", duty=0.3, tilt_db=0.0, breath=0.0,
                  breath_env=None, sub=0.0, rough=(0.0, 0.0), jitter=0.004, shimmer=0.04, drive=0.0,
                  maxf=9000.0, nasal=(), floor=0.012):
    t = tvec(n)
    f0 = _arr(f0, n).copy()
    if jitter:
        f0 *= 1.0 + jitter * smooth_noise(n, 28.0, rng)
    phase = TWO_PI * np.cumsum(f0) / SR
    fm = [(_arr(F, n), _arr(B, n), _arr(g, n)) for F, B, g in formants]
    nz = [(_arr(F, n), _arr(B, n), _arr(d, n)) for F, B, d in nasal]
    fmax = min(maxf, 0.45 * SR)
    kmax = int(fmax / max(f0.min(), 20.0)) + 1
    out = np.zeros(n)
    for k in range(1, kmax + 1):
        fk = k * f0
        lim = np.clip((fmax - fk) / (0.12 * fmax), 0.0, 1.0)
        if lim.max() <= 0:
            break
        if source == "saw":
            s = 1.0 / k
        elif source == "pulse":
            s = 2.0 * abs(np.sin(np.pi * k * duty)) / k
        else:  # "tri": odd harmonics only
            s = (1.0 / (k * k)) if k % 2 else 0.0
        if s == 0.0:
            continue
        env = floor + sum(g * res(fk, F, B) for F, B, g in fm)
        for F, B, d in nz:
            env = env * (1.0 - d * res(fk, F, B))
        if tilt_db:
            env = env * k ** (tilt_db / 6.02)
        out += s * env * lim * np.sin(k * phase)
    if sub:
        out *= 1.0 + sub * np.sin(0.5 * phase)
    if rough[1]:
        out *= 1.0 - rough[1] * (0.5 + 0.5 * np.sin(TWO_PI * rough[0] * t + 0.3 * smooth_noise(n, 8, rng)))
    if shimmer:
        out *= 1.0 + shimmer * smooth_noise(n, 30.0, rng)
    out /= max(np.sqrt(np.mean(out ** 2)), 1e-9)
    a = _arr(1.0 if amp is None else amp, n)
    y = out * a
    if breath:
        be = a if breath_env is None else _arr(breath_env, n)

        def gain(tc, f):
            tt = tc[:, 0]
            g = np.full((len(tt), f.shape[1]), floor)
            for F, B, gg in fm:
                g = g + np.interp(tt, t, gg)[:, None] * res(f, np.interp(tt, t, F)[:, None],
                                                           np.interp(tt, t, B)[:, None] * 1.6)
            return g * (f > 150)

        hn = shaped_noise(n, gain, rng, nfft=512, hop=128)
        hn /= max(np.sqrt(np.mean(hn ** 2)), 1e-9)
        y = y + breath * hn * be
    if drive:
        y = sat(y / max(np.max(np.abs(y)), 1e-9), drive)
    return y


def _vib(t, rate, depth_semi, onset=0.0, ramp=0.15, phase=0.0):
    d = depth_semi * smoothstep((t - onset) / max(ramp, 1e-3))
    return 2.0 ** (d * np.sin(TWO_PI * rate * t + phase) / 12.0)


def _burst(rng, dur, lo, hi, tau):
    n = ns(dur)
    y = filt(rng.standard_normal(n), ("hp", lo, 2), ("lp", hi, 2))
    return y * np.exp(-tvec(n) / tau)


# ----------------------------------------------------------------------------- cow
def cow_moo(rng, variant=1):
    if variant == 1:
        dur = 1.15
        f0p = [(0, 98), (0.15, 112), (0.5, 132), (0.85, 124), (1.15, 88)]
        opp = [(0, 0.0), (0.2, 0.25), (0.45, 1.0), (0.85, 0.8), (1.15, 0.1)]
    elif variant == 2:  # shorter, curious, rising
        dur = 0.85
        f0p = [(0, 106), (0.2, 116), (0.55, 136), (0.85, 148)]
        opp = [(0, 0.0), (0.15, 0.3), (0.5, 1.0), (0.85, 0.7)]
    else:  # long indignant MOOOO for knockouts
        dur = 1.9
        f0p = [(0, 118), (0.2, 150), (0.55, 168), (1.1, 160), (1.55, 120), (1.9, 78)]
        opp = [(0, 0.0), (0.18, 0.5), (0.45, 1.0), (1.3, 1.0), (1.9, 0.15)]
    n = ns(dur)
    t = tvec(n)
    op = curve(t, opp)
    f0 = curve_exp(t, f0p) * _vib(t, 4.8, 0.25 if variant == 3 else 0.12, onset=0.35, ramp=0.4)
    F1 = 260 + 110 * op
    F2 = 700 + 150 * op
    fm = [(F1, 80 + 40 * op, 1.0), (F2, 120, 0.22 + 0.4 * op), (2300, 200, 0.02 + 0.14 * op),
          (3200, 300, 0.05 * op)]
    # quick nasal "m" onset so the moo starts instantly, then the slow swell
    amp = (0.4 * smoothstep(t / 0.008) + 0.6 * smoothstep(t / 0.3)) * smoothstep((dur - t) / 0.28) * (0.6 + 0.4 * op)
    y = formant_voice(n, f0, fm, rng, amp=amp, tilt_db=-1.5, breath=0.14 if variant < 3 else 0.2,
                      nasal=[(950, 260, 0.85 * (1 - op))], sub=0.12 if variant < 3 else 0.3,
                      rough=(24.0, 0.1 if variant < 3 else 0.22), drive=1.5 if variant < 3 else 2.4, maxf=6000)
    return y


# ----------------------------------------------------------------------------- ram
def ram_baa(rng, variant=1):
    dur, fb, fend, vr, tr, dep = {1: (0.8, 300, 262, 8.0, 20.0, 0.6), 2: (0.55, 345, 320, 9.0, 21.0, 0.55),
                                  3: (1.05, 262, 215, 7.2, 18.0, 0.65)}[variant]
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, fb * 0.9), (0.06, fb * 1.04), (dur * 0.6, fb), (dur, fend)])
    f0 = f0 * _vib(t, vr, 1.0, onset=0.05, ramp=0.1)
    op = 1.0 - np.exp(-t / 0.02)  # "b" release: F1 rises from the lip closure
    fm = [(300 + 400 * op, 110, 1.0), (900 + 300 * op, 140, 0.6), (2600, 250, 0.25), (3600, 300, 0.08)]
    trem = 1.0 - dep * smoothstep((t - 0.07) / 0.08) * (0.5 - 0.5 * np.cos(TWO_PI * tr * t))
    amp = smoothstep(t / 0.012) * smoothstep((dur - t) / 0.16) * trem
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.38, breath=0.16, sub=0.05,
                         drive=1.8, maxf=8000, jitter=0.008)


# ----------------------------------------------------------------------------- horse
def horse_snort(rng, dur=0.45, flutter=34.0):
    n = ns(dur)
    t = tvec(n)
    x = rng.standard_normal(n)
    y = (filt(x, ("bp", 380, 1.4)) + 0.6 * filt(x, ("bp", 950, 1.8)) + 0.25 * filt(x, ("bp", 2200, 2.0)))
    lips = (0.5 + 0.5 * np.sin(TWO_PI * np.cumsum(flutter * (1 - 0.3 * t / dur)) / SR)) ** 2
    whoof = filt(rng.standard_normal(n), ("lp", 220, 2)) * 1.5
    env = smoothstep(t / 0.006) * np.exp(-t / (dur * 0.35))
    return (y * (0.35 + 0.65 * lips) + whoof) * env


def horse_neigh(rng, variant=1):
    if variant == 1:
        wd, pts, sn = 0.95, [(0, 600), (0.22, 1200), (0.5, 1000), (0.75, 700), (0.95, 400)], (0.46, 0.98)
    else:
        wd, pts, sn = 0.72, [(0, 700), (0.16, 1100), (0.4, 900), (0.72, 500)], (0.34, 0.74)
    n = ns(wd + 0.02)
    t = tvec(n)
    f0 = curve_exp(t, pts) * _vib(t, 11.0, 1.3, onset=0.04, ramp=0.12) * _vib(t, 4.0, 0.3)
    fm = [(1000, 260, 1.0), (1700, 300, 0.8), (2800, 400, 0.5), (4000, 500, 0.2)]
    trem = 1.0 - 0.45 * (0.5 - 0.5 * np.cos(TWO_PI * 11.0 * t))
    amp = smoothstep(t / 0.04) * smoothstep((wd - t) / 0.12) * trem
    wh = formant_voice(n, f0, fm, rng, amp=amp, breath=0.28, drive=2.6, maxf=9500, jitter=0.012, sub=0.08)
    snort = horse_snort(rng, sn[0])
    out = np.zeros(ns(sn[1] + sn[0]) + 1)
    place(out, wh, 0)
    place(out, 0.9 * snort / np.max(np.abs(snort)), ns(sn[1]))
    return out


# ----------------------------------------------------------------------------- chicken
def _cluck(rng, f=540, dur=0.05, drop=0.8):
    n = ns(dur + 0.035)
    t = tvec(n)
    f0 = f * curve(t, [(0, 1.06), (dur, drop), (dur + 0.035, drop * 0.95)])
    fm = [(1000, 320, 1.0), (1800, 380, 0.6), (3000, 450, 0.25)]
    amp = smoothstep(t / 0.002) * np.exp(-t / (dur * 0.38))
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, breath=0.3, drive=2.0, maxf=9000,
                      shimmer=0.0)
    click = _burst(rng, 0.004, 1800, 7000, 0.0012)
    y[:len(click)] += 0.6 * click / np.max(np.abs(click))
    return y


def _bkaw(rng, f=620, dur=0.22, drive=2.5, panic=0.0):
    n = ns(dur + 0.02)
    t = tvec(n)
    f0 = curve(t, [(0, f * 0.95), (0.035, f * 1.35), (0.1, f * 1.25), (dur, f * 0.82)])
    if panic:
        f0 = f0 * _vib(t, 12.0, panic, onset=0.05, ramp=0.05)
    fm = [(800, 220, 1.0), (1250, 260, 0.75), (2600, 350, 0.3), (3600, 450, 0.1)]
    amp = smoothstep(t / 0.004) * smoothstep((dur - t) / (dur * 0.55))
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.35, breath=0.22 + 0.2 * (panic > 0),
                      drive=drive, maxf=9500, jitter=0.01)
    click = _burst(rng, 0.004, 1800, 7000, 0.0012)
    y[:len(click)] += 0.5 * click / np.max(np.abs(click))
    return y


def chicken_cluck(rng, variant=1):
    out = np.zeros(ns(0.9))
    if variant == 1:  # b'k b'k b'kaw
        seq = [(0.0, "c", 560), (0.15, "c", 540), (0.3, "k", 620, 0.22)]
    elif variant == 2:  # b'k b'k b'k b'k
        seq = [(0.0, "c", 600), (0.1, "c", 530), (0.22, "c", 585), (0.33, "c", 505)]
    else:  # b'k b'k b'k b'kaaaw
        seq = [(0.0, "c", 580), (0.09, "c", 560), (0.18, "c", 600), (0.3, "k", 650, 0.34)]
    for ev in seq:
        y = _cluck(rng, ev[2]) if ev[1] == "c" else _bkaw(rng, ev[2], ev[3])
        place(out, y / np.max(np.abs(y)) * (0.8 if ev[1] == "c" else 1.0), ns(ev[0]))
    return out


def chicken_bawk(rng):
    out = np.zeros(ns(0.75))
    for t0, f in ((0.0, 700), (0.07, 760)):
        y = _cluck(rng, f, 0.04)
        place(out, 0.7 * y / np.max(np.abs(y)), ns(t0))
    y = _bkaw(rng, 820, 0.42, drive=4.0, panic=0.45)
    place(out, y / np.max(np.abs(y)), ns(0.15))
    return out


# ----------------------------------------------------------------------------- pig
def _grunt(rng, f_hi=210, f_lo=150, dur=0.16, noise=0.3):
    n = ns(dur + 0.03)
    t = tvec(n)
    f0 = curve(t, [(0, f_hi * 0.93), (0.02, f_hi), (dur, f_lo), (dur + 0.03, f_lo * 0.95)])
    fm = [(420, 150, 1.0), (1300, 260, 0.5), (2400, 320, 0.22)]
    amp = smoothstep(t / 0.008) * smoothstep((dur - t) / (dur * 0.5))
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.12, nasal=[(850, 260, 0.85)],
                      rough=(42.0, 0.5), sub=0.35, jitter=0.02, breath=noise, drive=2.2, maxf=7000)
    sn = _burst(rng, 0.03, 250, 900, 0.012)
    y[:len(sn)] += 0.5 * sn / np.max(np.abs(sn))
    return y


def pig_oink(rng, variant=1):
    out = np.zeros(ns(0.62))
    if variant == 1:
        seq = [(0.0, 210, 150, 0.15, 0.3), (0.2, 195, 140, 0.17, 0.3)]
    elif variant == 2:
        seq = [(0.0, 222, 172, 0.12, 0.25), (0.15, 214, 165, 0.12, 0.25), (0.3, 205, 150, 0.14, 0.3)]
    else:
        seq = [(0.0, 190, 128, 0.28, 0.55)]
    for t0, a, b, d, nzv in seq:
        y = _grunt(rng, a, b, d, nzv)
        place(out, y / np.max(np.abs(y)), ns(t0))
    return out


def pig_squeal(rng):
    dur = 1.1
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 850), (0.08, 1100), (0.45, 1500), (0.8, 1350), (1.1, 950)]) * _vib(t, 7.0, 0.3)
    fm = [(1500, 400, 0.6), (2600, 500, 1.0), (3600, 600, 0.5)]
    amp = smoothstep(t / 0.03) * smoothstep((dur - t) / 0.15)
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.2, nasal=[(1100, 300, 0.7)],
                         jitter=0.012, breath=0.15, drive=3.0, maxf=10000)


# ----------------------------------------------------------------------------- goat
def goat_bleat(rng, variant=1):
    dur, fb, vr = {1: (0.8, 480, 8.0), 2: (0.6, 560, 9.0)}[variant]
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, fb * 0.9), (0.08, fb * 1.04), (dur * 0.6, fb), (dur, fb * 0.86)])
    f0 = f0 * _vib(t, vr, 0.8, onset=0.05, ramp=0.08)
    op = smoothstep(t / 0.05)  # "m" onset opening into "eh"
    fm = [(300 + 300 * op, 120, 1.0), (1900, 180, 0.5 * op + 0.05), (2800, 250, 0.35 * op)]
    trem = 1.0 - 0.7 * smoothstep((t - 0.08) / 0.06) * (0.5 - 0.5 * np.cos(TWO_PI * vr * t))
    amp = smoothstep(t / 0.015) * smoothstep((dur - t) / 0.14) * trem
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.2, nasal=[(1100, 250, 0.6)],
                         breath=0.2, jitter=0.015, sub=0.1, drive=3.0, maxf=9000)


def goat_scream(rng):
    dur = 1.15
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 430), (0.06, 520), (0.25, 560), (0.8, 540), (1.15, 440)]) * _vib(t, 6.0, 0.8, onset=0.1,
                                                                                         ramp=0.2)
    fm = [(900, 150, 1.0), (1400, 180, 0.8), (2800, 250, 0.5), (3800, 350, 0.2)]
    amp = smoothstep(t / 0.02) * smoothstep((dur - t) / 0.2)
    return formant_voice(n, f0, fm, rng, amp=amp, breath=0.35, jitter=0.02, sub=0.1, drive=3.5, maxf=10000,
                         shimmer=0.08)


# ----------------------------------------------------------------------------- mouse
def mouse_squeak(rng):
    dur = 0.17
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 3000), (0.02, 4200), (0.09, 3900), (dur, 3300)]) * (1 + 0.012 * np.sin(TWO_PI * 30 * t))
    ph = TWO_PI * np.cumsum(f0) / SR
    y = np.sin(ph) + 0.15 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
    return y * smoothstep(t / 0.004) * np.exp(-t / 0.08)


# ----------------------------------------------------------------------------- MC Hayseed
def voice_syllable(rng, vowel, dur=0.082):
    n = ns(dur + 0.012)
    t = tvec(n)
    f0 = curve(t, [(0, 142), (0.015, 158), (dur, 134), (dur + 0.012, 130)])
    tv = VOWELS[vowel]
    starts = (250, 1700, 2600, 3400)  # alveolar-ish consonant locus, gives a "d/b" punch
    fm = []
    for (F, B, g), F0 in zip(tv, starts):
        fm.append((F + (F0 - F) * np.exp(-t / 0.014), B, g))
    amp = smoothstep(t / 0.004) * smoothstep((dur - t) / 0.03)
    y = formant_voice(n, f0, fm, rng, amp=amp, sub=0.18, rough=(31.0, 0.1), drive=2.8, breath=0.06,
                      maxf=8000, jitter=0.006)
    click = _burst(rng, 0.006, 1500, 6000, 0.0015)
    y[:len(click)] += 0.35 * click / np.max(np.abs(click))
    return y


def voice_hey(rng):
    dur = 0.31
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 185), (0.05, 185), (0.12, 245), (0.2, 236), (dur, 188)])
    k = smoothstep((t - 0.1) / 0.18)
    fm = [(600 - 220 * k, 90, 1.0), (1850 + 400 * k, 120, 0.5), (2600 + 300 * k, 170, 0.35),
          (3500, 260, 0.12)]
    amp = smoothstep((t - 0.045) / 0.012) * smoothstep((dur - t) / 0.09)
    h_env = smoothstep(t / 0.03) * (1 - smoothstep((t - 0.045) / 0.02))
    return formant_voice(n, f0, fm, rng, amp=amp, breath=1.0, breath_env=0.9 * h_env + 0.1 * amp, sub=0.15,
                         drive=3.2, maxf=8500, jitter=0.008)


# ----------------------------------------------------------------------------- crowd
def crowd_ooh(rng):
    dur = 1.1
    n = ns(1.25)
    out = np.zeros(n)
    bases = [110, 122, 138, 150, 165, 180, 200, 215, 232, 250, 270, 290]
    for i, fb in enumerate(bases):
        fb *= rng.uniform(0.97, 1.03)
        d0 = rng.uniform(0.0, 0.12)
        m = ns(dur - d0)
        t = tvec(m)
        semis = curve(t, [(0, -1.0), (0.38, 2.5), (dur - d0, -3.5)]) + 0.15 * smooth_noise(m, 3, rng)
        f0 = fb * 2 ** (semis / 12) * _vib(t, rng.uniform(4.5, 6.0), 0.25, 0.3, 0.3, rng.uniform(0, 6))
        k = smoothstep((t - 0.2) / 0.5)
        female = fb > 180
        sc = 1.15 if female else 1.0
        fm = [((310 + 140 * k) * sc, 80, 1.0), ((820 + 80 * k) * sc, 100, 0.5), (2300 * sc, 180, 0.08)]
        amp = smoothstep(t / 0.35) * smoothstep((dur - d0 - t) / 0.45)
        y = formant_voice(m, f0, fm, rng, amp=amp, breath=0.25, jitter=0.01, maxf=5000)
        place(out, y * rng.uniform(0.7, 1.0), ns(d0))
    ir = room_ir(0.8, seed=77)[:, 0]
    out = out + 0.25 * fftconv(out, ir)
    return out * smoothstep((n / SR - tvec(n)) / 0.15)


VOICES = {
    "cow_moo": (lambda r: cow_moo(r, 1), "Cow moo, swelling mmm-OOO with a pitch arc", "Cow jump/attack/taunt"),
    "cow_moo_2": (lambda r: cow_moo(r, 2), "Cow moo, short and curious, rising pitch", "Cow hurt or idle"),
    "cow_moo_3": (lambda r: cow_moo(r, 3), "Long indignant MOOOO with a big pitch sag", "Cow knocked out"),
    "ram_baa": (lambda r: ram_baa(r, 1), "Ram bleat ba-a-a-a, 8 Hz vibrato + 20 Hz tremolo", "Ram attack/taunt"),
    "ram_baa_2": (lambda r: ram_baa(r, 2), "Ram bleat, short and higher", "Ram hurt"),
    "ram_baa_3": (lambda r: ram_baa(r, 3), "Ram bleat, long and falling", "Ram knocked out"),
    "horse_neigh": (lambda r: horse_neigh(r, 1), "Whinny glissando 600-1200-400 Hz, then a snort",
                    "Horse attack/taunt, Horse knocked out"),
    "horse_neigh_2": (lambda r: horse_neigh(r, 2), "Shorter whinny with a quick snort", "Horse hurt"),
    "horse_snort": (horse_snort, "Lip-flutter snort", "Horse idle, heavy attack wind-up"),
    "chicken_cluck": (lambda r: chicken_cluck(r, 1), "b'k b'k b'kaw", "Chicken attack/taunt"),
    "chicken_cluck_2": (lambda r: chicken_cluck(r, 2), "b'k b'k b'k b'k", "Chicken hurt"),
    "chicken_cluck_3": (lambda r: chicken_cluck(r, 3), "b'k b'k b'k b'kaaaw", "Chicken jump/idle"),
    "chicken_bawk": (chicken_bawk, "Panicked b'k-b'k-BAWK!", "Chicken knocked out"),
    "pig_oink": (lambda r: pig_oink(r, 1), "Nasal double grunt oink-oink", "Pig attack/taunt"),
    "pig_oink_2": (lambda r: pig_oink(r, 2), "Triple oink", "Pig hurt"),
    "pig_oink_3": (lambda r: pig_oink(r, 3), "Single long snorty hronk", "Pig bellyflop / idle"),
    "pig_squeal": (pig_squeal, "High rising-falling squeal", "Pig knocked out"),
    "goat_bleat": (lambda r: goat_bleat(r, 1), "Nasal harsh meh-eh-eh", "Goat attack/taunt"),
    "goat_bleat_2": (lambda r: goat_bleat(r, 2), "Higher, faster bleat", "Goat hurt"),
    "goat_scream": (goat_scream, "Human-like AAAAHHH screaming-goat meme", "Goat knocked out"),
    "mouse_squeak": (mouse_squeak, "Tiny high squeak", "MC Hayseed appears / punctuates a line"),
    "voice_a": (lambda r: voice_syllable(r, "a"), "Announcer babble syllable 'ah'",
                "MC Hayseed text blip (random pitch_scale 0.9-1.15)"),
    "voice_e": (lambda r: voice_syllable(r, "e"), "Announcer babble syllable 'eh'", "MC Hayseed text blip"),
    "voice_i": (lambda r: voice_syllable(r, "i"), "Announcer babble syllable 'ee'", "MC Hayseed text blip"),
    "voice_o": (lambda r: voice_syllable(r, "o"), "Announcer babble syllable 'oh'", "MC Hayseed text blip"),
    "voice_u": (lambda r: voice_syllable(r, "u"), "Announcer babble syllable 'oo'", "MC Hayseed text blip"),
    "voice_hey": (voice_hey, "Shouted HEY!", "MC Hayseed hype on KO / match start"),
    "crowd_ooh": (crowd_ooh, "Crowd 'ooooh' from 12 detuned formant voices", "Near-miss, big hit, ledge save"),
}
