"""Expansion sound effects (2026-09-29). New module so the original files stay byte-identical.
Loops follow the same rules as sfx.py: whole-cycle oscillators (see loop_phase), circular
filtering, periodic modulation and events wrapped modulo the loop length."""
from __future__ import annotations

import numpy as np

from . import instruments as ins
from .dsp import (SR, TWO_PI, curve, curve_exp, filt, fftconv, midi_hz, modal, ns, place, pulse, res, room_ir,
                  saw, sat, shaped_noise, smooth_noise, smoothstep, stft_filter, tri, tvec)
from .sfx import (_bloop, _clap_tmpl, _rustle, _thud, _tweet, bell, burst, clicks, mix, nz, pk, poisson_times,
                  sweep_sine, whoosh)
from .voices import VOWELS, _bkaw, formant_voice, voice_hey


# ----------------------------------------------------------------------------- loop helpers
def loop_phase(f, rng=None):
    """Phase (radians) of an oscillator whose frequency track f spans exactly one loop. The track is
    scaled by a tiny factor so it completes a whole number of cycles, which makes the loop seamless."""
    f = np.asarray(f, dtype=float)
    total = f.sum() / SR
    k = max(1, round(total))
    f = f * (k / total)
    ph0 = rng.uniform(0, TWO_PI) if rng is not None else 0.0
    return ph0 + TWO_PI * np.concatenate(([0.0], np.cumsum(f[:-1]))) / SR


def pnoise(n, rng, *spec):
    """Exactly periodic filtered noise."""
    return filt(rng.standard_normal(n), *spec, circular=True)


def periodic(t, T, k, phase=0.0):
    return np.sin(TWO_PI * k * t / T + phase)


# ----------------------------------------------------------------------------- tongue, slapstick
def tongue_shoot(rng):
    zip_ = sweep_sine([(0, 400), (0.06, 2500)], 0.09) * curve(tvec(ns(0.09)), [(0, 0), (0.01, 1), (0.09, 0)])
    w = whoosh(rng, 0.1, [(0, 1500), (0.1, 5000)], peak=0.5, bw=0.8)
    smack = mix((burst(rng, 0.03, 0.006, ("bp", 1800, 1.0)), 0, 1.0), (_bloop(rng, 350, 0.02), 0.002, 0.8))
    return mix((zip_, 0, 0.8), (pk(w), 0, 0.35), (pk(smack), 0.075, 1.0), dur=0.2)


def tongue_slurp(rng):
    dur = 0.45
    n = ns(dur)
    t = tvec(n)
    sl = stft_filter(rng.standard_normal(n), lambda tc, f: res(f, np.interp(tc[:, 0], [0, dur], [2500, 400])[:, None], 350),
                     nfft=512, hop=128)
    sl *= (0.55 + 0.45 * np.sin(TWO_PI * 34 * t)) * curve(t, [(0, 0), (0.03, 1), (0.35, 0.8), (dur, 0)])
    pop = _bloop(rng, 260, 0.025)
    return mix((pk(sl), 0, 0.9), (pop, 0.36, 0.8), dur=dur)


def squeak(rng):
    """Rubber chicken: a strangled, wheezy, reedy scream."""
    dur = 0.75
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 600), (0.05, 900), (0.5, 1100), (dur, 850)]) * (1 + 0.02 * smooth_noise(n, 18, rng))
    fm = [(1200, 300, 0.8), (2400, 400, 1.0), (3500, 500, 0.6), (5000, 700, 0.2)]
    amp = smoothstep(t / 0.015) * smoothstep((dur - t) / 0.06)
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.1, nasal=[(1700, 300, 0.6)], breath=0.35,
                      jitter=0.02, rough=(47.0, 0.25), drive=5.0, maxf=11000)
    wheeze = filt(rng.standard_normal(n), ("bp", 3000, 1.0)) * amp * 0.15
    return pk(y) + wheeze


def banana_slip(rng):
    slip = sweep_sine([(0, 1800), (0.06, 2600)], 0.08, 0.03)
    n = ns(0.5)
    t = tvec(n)
    f = curve_exp(t, [(0, 2000), (0.5, 300)]) * (1 + 0.012 * np.sin(TWO_PI * 9 * t))
    ph = TWO_PI * np.cumsum(f) / SR
    down = (np.sin(ph) + 0.08 * np.sin(2 * ph)) * smoothstep(t / 0.02) * smoothstep((0.5 - t) / 0.04)
    br = filt(rng.standard_normal(n), ("bp", 900, 0.8)) * 0.08 * smoothstep(t / 0.02)
    thud = mix((sweep_sine([(0, 85), (0.2, 38)], 0.4, 0.1), 0, 1.0), (burst(rng, 0.25, 0.07, ("lp", 300, 2)), 0, 0.8),
               (burst(rng, 0.3, 0.1, ("hp", 2000, 1)), 0.005, 0.05))
    return mix((slip, 0, 0.5), (down + br, 0.06, 0.8), (sat(pk(thud) * 1.3, 1.5), 0.58, 1.0), dur=1.0)


def watermelon_splat(rng):
    hol = modal(ns(0.3), [(120, 0.07, 1.0), (300, 0.05, 0.6), (650, 0.03, 0.3)], rng)
    spl = burst(rng, 0.4, 0.07, ("bp", 1600, 0.5), attack=0.002)
    n = ns(0.5)
    t = tvec(n)
    sq = stft_filter(rng.standard_normal(n), lambda tc, f: res(f, np.interp(tc[:, 0], [0, 0.4], [1400, 350])[:, None], 300),
                     nfft=512, hop=128) * np.exp(-t / 0.14) * (0.6 + 0.4 * np.sin(TWO_PI * 28 * t))
    ts = poisson_times(rng, lambda x: 70 * np.exp(-x / 0.18), 0.5, 70)
    drops = [(_bloop(rng, rng.uniform(600, 2000), rng.uniform(0.015, 0.03)), 0.03 + x, rng.uniform(0.2, 0.5)) for x in ts]
    return mix((hol, 0, 1.0), (pk(spl), 0, 0.8), (pk(sq), 0.01, 0.6), *drops, dur=0.7)


# ----------------------------------------------------------------------------- bowling, balloons, fireworks
def bowling_roll(rng):  # seamless 1.5 s loop
    T = 1.5
    n = ns(T)
    t = tvec(n)
    rum = pnoise(n, rng, ("lp", 220, 2))
    lane = pnoise(n, rng, ("bp", 150, 2.0)) + 0.6 * pnoise(n, rng, ("bp", 350, 3.0))
    roll = 0.75 + 0.25 * periodic(t, T, 9)  # ball seams: 6 rotations per second
    tick_t = (np.arange(9) + 0.5) * T / 9
    ticks = clicks(rng, n, tick_t, np.full(9, 0.4), lo=400, hi=2500, dur=0.006, wrap=True)
    hum = np.sin(loop_phase(np.full(n, 58.0), rng)) * 0.3
    return (pk(rum) + 0.6 * pk(lane) + hum) * roll + 0.15 * pk(ticks)


def bowling_strike(rng):
    dur = 1.3
    ball = mix((sweep_sine([(0, 110), (0.08, 55)], 0.3, 0.08), 0, 1.0), (burst(rng, 0.1, 0.02, ("bp", 700, 1.0)), 0, 0.6))
    out = np.zeros(ns(dur))
    place(out, ball, 0)
    ts = np.sort(np.concatenate(([0.02, 0.035, 0.05], rng.uniform(0.05, 0.3, 14), rng.uniform(0.3, 0.9, 8))))
    for i, x in enumerate(ts):
        f = rng.uniform(650, 1400)
        pin = modal(ns(0.25), [(f, 0.05, 1.0), (f * 2.31, 0.03, 0.5), (f * 3.9, 0.015, 0.3)], rng)
        pin[:ns(0.002)] += pk(nz(rng, ns(0.002), ("hp", 2000, 2))) * 0.5
        place(out, pin, ns(x), rng.uniform(0.3, 1.0) * (1.0 if x < 0.3 else 0.45))
    rattle = burst(rng, dur, 0.25, ("bp", 2500, 0.7)) * 0.2
    return out + pk(rattle) * 0.25


def balloon_pop(rng):
    crack = burst(rng, 0.05, 0.005, ("hp", 300, 1), attack=0.0001)
    th = sweep_sine([(0, 150), (0.05, 60)], 0.2, 0.04)
    y = mix((pk(crack), 0, 1.0), (th, 0, 0.5), dur=0.35)
    ir = room_ir(0.4, seed=5)[:, 0]
    return y + 0.15 * fftconv(y, ir)[:len(y)]


def balloon_float(rng):  # seamless 1.0 s loop of rubbery squeak-stretches and airy hiss
    T = 1.0
    n = ns(T)
    t = tvec(n)
    out = pnoise(n, rng, ("hp", 1500, 1), ("lp", 7000, 1)) * 0.08 * (1 + 0.3 * periodic(t, T, 2))
    for s0, d, fa, fb in ((0.1, 0.28, 900, 1500), (0.55, 0.22, 1300, 1000), (0.8, 0.12, 1100, 1600)):
        m = ns(d)
        tt = tvec(m)
        f = curve(tt, [(0, fa), (d, fb)]) * (1 + 0.03 * np.sin(TWO_PI * 45 * tt))
        ph = TWO_PI * np.cumsum(f) / SR
        sq = (np.sin(ph) + 0.4 * np.sin(2 * ph)) * (0.6 + 0.4 * np.sin(TWO_PI * 38 * tt))
        sq *= smoothstep(tt / 0.02) * smoothstep((d - tt) / 0.04)
        place(out, 0.35 * sq, ns(s0), wrap=True)
    return out


def firework_launch(rng):
    dur = 1.0
    n = ns(dur)
    t = tvec(n)
    f = curve_exp(t, [(0, 800), (0.9, 3000), (dur, 3100)])
    wh = np.sin(TWO_PI * np.cumsum(f) / SR) * curve(t, [(0, 0), (0.1, 0.6), (0.9, 1.0), (dur, 0)])
    w = whoosh(rng, dur, [(0, 600), (0.9, 4000), (dur, 4000)], bw=1.0, level_pts=[(0, 0), (0.1, 0.5), (0.85, 1), (dur, 0)])
    ts = poisson_times(rng, lambda x: 400 * smoothstep(x / 0.2), dur - 0.05, 400)
    fizz = clicks(rng, n, ts, rng.uniform(0.2, 1.0, len(ts)), lo=3000, hi=11000, dur=0.002)
    return mix((0.3 * wh, 0, 1.0), (pk(w), 0, 0.7), (pk(fizz), 0, 0.35), dur=dur)


def firework_boom(rng):
    dur = 1.7
    n = ns(dur)
    boom = sat(sweep_sine([(0, 60), (0.3, 30)], 0.8, 0.2) * 1.5, 1.5)
    blast = burst(rng, 0.6, 0.12, ("lp", 2500, 2), attack=0.002)
    ts = poisson_times(rng, lambda x: 180 * smoothstep((x - 0.15) / 0.2) * np.exp(-np.maximum(x - 0.4, 0) / 0.4), dur - 0.1, 180)
    crackle = clicks(rng, n, ts, rng.uniform(0.3, 1.0, len(ts)), tmpl_count=24, lo=1500, hi=9000, dur=0.008)
    pops = [(bell(rng, rng.uniform(1500, 3500), 0.15, 0.03, 0.4), x, 0.15) for x in ts[::9]]
    y = mix((boom, 0, 1.0), (pk(blast), 0, 0.7), (pk(crackle), 0, 0.45), *pops, dur=dur)
    ir = room_ir(1.2, seed=9)[:, 0]
    return y + 0.2 * fftconv(y, ir)[:n]


def fuse_hiss(rng):  # seamless 1.0 s loop
    T = 1.0
    n = ns(T)
    t = tvec(n)
    hiss = pnoise(n, rng, ("hp", 2500, 2), ("peak", 6000, 4.0, 1.0), ("lp", 11000, 1))
    flick = 1.0 + 0.25 * periodic(t, T, 7, rng.uniform(0, 6)) + 0.15 * periodic(t, T, 13, rng.uniform(0, 6))
    ts = rng.uniform(0, T, 90)
    sp = clicks(rng, n, ts, rng.uniform(0.2, 1.0, 90), lo=3000, hi=11000, dur=0.002, wrap=True)
    return pk(hiss) * flick * 0.6 + 0.45 * pk(sp)


def egg_tick(rng):  # seamless 1.0 s loop, tick-tock
    T = 1.0
    out = np.zeros(ns(T))
    for s0, f in ((0.25, 2400), (0.75, 1900)):
        tk = modal(ns(0.08), [(f, 0.012, 1.0), (f * 1.73, 0.008, 0.5), (f * 0.5, 0.02, 0.3)], rng)
        tk[:ns(0.001)] += pk(nz(rng, ns(0.001), ("hp", 3000, 2))) * 0.3
        place(out, tk, ns(s0), wrap=True)
    return out


def hot_egg_boom(rng):
    dur = 1.7
    n = ns(dur)
    t = tvec(n)
    boom = sat(sweep_sine([(0, 75), (0.4, 30)], 1.2, 0.3) * 1.6, 2.0)

    def g(tc, f):
        fc = np.exp(np.interp(tc[:, 0], [0, 0.6, 1.2], np.log([7000, 300, 200])))[:, None]
        return 1.0 / np.sqrt(1 + (f / fc) ** 4)

    m = ns(1.2)
    blast = shaped_noise(m, g, rng, nfft=512, hop=128) * smoothstep(tvec(m) / 0.003) * np.exp(-tvec(m) / 0.25)
    ts = poisson_times(rng, lambda x: 220 * np.exp(-x / 0.3) * (x > 0.04), 1.0, 220)
    deb = clicks(rng, n, ts, rng.uniform(0.2, 1.0, len(ts)) * np.exp(-ts / 0.4), lo=1500, hi=8000, dur=0.006)
    squawk = _bkaw(rng, 900, 0.38, drive=4.5, panic=0.6)
    return mix((boom, 0, 1.0), (pk(blast), 0, 0.8), (pk(deb), 0, 0.3), (pk(squawk), 1.1, 0.7), dur=dur)


# ----------------------------------------------------------------------------- stadium
def golden_chime(rng):
    notes = (84, 88, 91, 96, 100)
    parts = [(bell(rng, midi_hz(m), 0.6, 0.25), 0.045 * i, 0.9 - 0.08 * i) for i, m in enumerate(notes)]
    n = ns(0.95)
    t = tvec(n)
    shim = nz(rng, n, ("hp", 7000, 2)) * curve(t, [(0, 0), (0.1, 0.5), (0.95, 0)]) * (0.5 + 0.5 * np.sin(TWO_PI * 14 * t))
    return mix(*parts, (shim, 0, 0.06), dur=0.95)


def goal_horn(rng):
    dur = 2.4
    n = ns(dur)
    t = tvec(n)
    gate = smoothstep(t / 0.1) * smoothstep((2.0 - t) / 0.3)
    wob = 1 + 0.004 * np.sin(TWO_PI * 5 * t)
    y = sum(saw(f * d * wob, n, rng.random()) for f in (130.8, 164.8, 196.0) for d in (1.0, 1.004, 0.996))
    y = filt(y, ("hp", 90, 2), ("peak", 600, 6.0, 1.0), ("peak", 1500, 4.0, 1.5), ("lp", 4000, 2))
    y = sat(pk(y) * 2.0, 2.5) * gate
    ir = room_ir(2.2, seed=21)[:, 0]
    return y + 0.35 * fftconv(y, ir)[:n]


def crowd_cheer(rng):
    dur = 2.5
    n = ns(dur)
    t = tvec(n)
    out = np.zeros(n)
    for i in range(18):
        fb = rng.uniform(120, 360)
        d0 = rng.uniform(0.0, 0.5)
        m = ns(rng.uniform(0.6, 1.6))
        tt = tvec(m)
        v = VOWELS["e" if i % 3 else "a"]
        f0 = fb * curve(tt, [(0, 0.9), (0.15, 1.15), (m / SR, 0.85)]) * (1 + 0.02 * smooth_noise(m, 5, rng))
        amp = smoothstep(tt / 0.08) * smoothstep((m / SR - tt) / 0.3)
        y = formant_voice(m, f0, [(F * (1.15 if fb > 200 else 1.0), B, g) for F, B, g in v[:3]], rng, amp=amp,
                          breath=0.35, jitter=0.02, drive=1.5, maxf=5000)
        place(out, y * rng.uniform(0.5, 1.0), ns(d0))
    tm = [_clap_tmpl(rng) for _ in range(30)]
    claps = np.zeros(n)
    for x in poisson_times(rng, lambda x: 500 * smoothstep((x - 0.3) / 0.4) * smoothstep((dur - x) / 0.8), dur, 500):
        place(claps, tm[int(rng.integers(30))], ns(x), rng.uniform(0.3, 1.0))
    bed = nz(rng, n, ("bp", 700, 0.6)) * 0.5 + nz(rng, n, ("bp", 2200, 0.8)) * 0.3
    wh = []
    for x in (0.6, 1.1):
        m = ns(0.5)
        tt = tvec(m)
        f = curve(tt, [(0, 1800), (0.1, 2600), (0.5, 2400)])
        wh.append((np.sin(TWO_PI * np.cumsum(f) / SR) * smoothstep(tt / 0.03) * smoothstep((0.5 - tt) / 0.1), x, 0.12))
    swell = curve(t, [(0, 0.35), (0.6, 1.0), (1.6, 0.9), (dur, 0)])  # erupts at once, keeps swelling
    y = mix((pk(out) * swell, 0, 1.0), (pk(claps) * swell, 0, 0.5), (pk(bed) * swell, 0, 0.25), *wh, dur=dur)
    ir = room_ir(1.5, seed=31)[:, 0]
    return (y + 0.3 * fftconv(y, ir)[:n]) * smoothstep((dur - t) / 0.2)


def whistle(rng):
    dur = 0.65
    n = ns(dur)
    t = tvec(n)
    pea = 40 + 4 * smooth_noise(n, 3, rng)
    f = 2900 * (1 + 0.06 * np.sin(TWO_PI * np.cumsum(pea) / SR)) * curve(t, [(0, 0.95), (0.03, 1.0), (dur, 0.99)])
    ph = TWO_PI * np.cumsum(f) / SR
    y = np.sin(ph) + 0.15 * np.sin(2 * ph)
    trill_am = 0.75 + 0.25 * np.sin(TWO_PI * np.cumsum(pea) / SR)
    br = filt(rng.standard_normal(n), ("hp", 2000, 1), ("lp", 9000, 1)) * 0.12
    env = smoothstep(t / 0.012) * smoothstep((dur - t) / 0.04)
    return (y * trill_am + br) * env


def ball_kick(rng):
    th = sweep_sine([(0, 140), (0.06, 70)], 0.3, 0.05)
    slap = burst(rng, 0.05, 0.01, ("bp", 1200, 0.9))
    n = ns(0.3)
    t = tvec(n)
    ring = np.sin(TWO_PI * np.cumsum(curve(t, [(0, 280), (0.05, 320), (0.3, 310)])) / SR) * np.exp(-t / 0.06)
    return sat(pk(mix((th, 0, 1.0), (pk(slap), 0, 0.8), (ring, 0.004, 0.25), dur=0.3)) * 1.3, 1.6)


# ----------------------------------------------------------------------------- water
def _splash(rng, dur, size=1.0):
    n = ns(dur)
    sp = burst(rng, dur, 0.25 * size, ("bp", 1800, 0.45), attack=0.005)
    plunge = mix((sweep_sine([(0, 200), (0.1, 80)], 0.3, 0.07), 0, 1.0), (burst(rng, 0.25, 0.06, ("lp", 400, 2)), 0, 0.7))
    ts = poisson_times(rng, lambda x: 60 * size * np.exp(-x / (0.25 * size)), dur - 0.1, 60 * size)
    drops = [(_bloop(rng, rng.uniform(500, 2200), rng.uniform(0.015, 0.035)), 0.04 + x, rng.uniform(0.15, 0.5)) for x in ts]
    return mix((pk(sp), 0, 0.8), (plunge, 0, 0.6 * size), *drops, dur=dur)


def splash(rng):
    return _splash(rng, 0.9, 1.0)


def swim(rng):
    sp = burst(rng, 0.25, 0.05, ("bp", 2500, 0.7), attack=0.01)
    drops = [(_bloop(rng, rng.uniform(800, 2000), 0.02), x, 0.4) for x in (0.05, 0.11, 0.17)]
    return mix((pk(sp), 0, 1.0), *drops, dur=0.3)


def bubbles(rng):  # seamless 2.0 s loop
    T = 2.0
    n = ns(T)
    t = tvec(n)
    out = pnoise(n, rng, ("lp", 300, 2)) * 0.05 * (1 + 0.3 * periodic(t, T, 1))
    for x in rng.uniform(0, T, 26):
        f0 = rng.uniform(300, 1400)
        d = rng.uniform(0.02, 0.05)
        place(out, _bloop(rng, f0, d) * rng.uniform(0.3, 1.0), ns(x), wrap=True)
    return out


def catfish_gulp(rng):
    n = ns(0.25)
    t = tvec(n)
    f = curve_exp(t, [(0, 420), (0.15, 95), (0.25, 85)])
    ph = TWO_PI * np.cumsum(f) / SR
    glunk = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * smoothstep(t / 0.004) * np.exp(-t / 0.09)
    m = ns(0.22)
    tt = tvec(m)
    ulp = formant_voice(m, curve(tt, [(0, 110), (0.22, 80)]), [(curve(tt, [(0, 600), (0.22, 250)]), 100, 1.0),
                                                                (900, 150, 0.4)], rng,
                        amp=smoothstep(tt / 0.01) * np.exp(-tt / 0.08), rough=(30.0, 0.5), drive=2.0, maxf=3000)
    gurgle = burst(rng, 0.3, 0.08, ("bp", 500, 2.0)) * (0.5 + 0.5 * np.sin(TWO_PI * 25 * tvec(ns(0.3))))
    return mix((glunk, 0, 1.0), (pk(ulp), 0.22, 0.8), (pk(gurgle), 0.2, 0.3), dur=0.62)


def catfish_leap(rng):
    w = whoosh(rng, 0.35, [(0, 500), (0.2, 1500), (0.35, 900)], bw=0.9, level_pts=[(0, 0.35), (0.2, 1.0), (0.35, 0)])
    big = _splash(rng, 1.2, 1.6)
    return mix((pk(w), 0, 0.4), (big, 0.2, 1.0), dur=1.4)


# ----------------------------------------------------------------------------- springs, sci-fi, weather
def trampoline_boing(rng):
    dur = 0.85
    n = ns(dur)
    t = tvec(n)
    f = (120 + 260 * (1 - np.exp(-t / 0.04))) * (1 + 0.15 * np.sin(TWO_PI * 11 * t) * np.exp(-t / 0.25))
    tw = filt(pulse(f, n, 0.3), ("lp", 2500, 2))
    y = (0.6 * tw + np.sin(TWO_PI * np.cumsum(f) / SR)) * smoothstep(t / 0.003) * np.exp(-t / 0.3)
    tz = np.sin(TWO_PI * np.cumsum(1800 * (1 + 0.02 * np.sin(TWO_PI * 30 * t))) / SR) * np.exp(-t / 0.2) * 0.15
    canvas = burst(rng, 0.08, 0.015, ("lp", 600, 2))
    return mix((y + tz, 0, 1.0), (pk(canvas), 0, 0.6), dur=dur)


def ufo_hum(rng):  # seamless 2.0 s theremin warble
    T = 2.0
    n = ns(T)
    t = tvec(n)
    semis = 1.0 * periodic(t, T, 1) + 0.6 * periodic(t, T, 12)  # slow wander + 6 Hz wide vibrato
    ph = loop_phase(520.0 * 2 ** (semis / 12), rng)
    th = np.sin(ph) + 0.1 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
    drone = sum(a * np.sin(loop_phase(np.full(n, 60.0 * k), rng)) for k, a in ((1, 1.0), (2, 0.5), (3, 0.3), (5, 0.15)))
    trem = 1 - 0.15 * (0.5 + 0.5 * periodic(t, T, 8))
    return (0.8 * th + 0.35 * pk(drone)) * trem


def ufo_beam(rng):  # seamless 2.0 s loop
    T = 2.0
    n = ns(T)
    t = tvec(n)
    buzz = pulse(np.full(n, 180.0), n, 0.3, rng.random())  # 360 whole cycles
    swept = stft_filter(buzz, lambda tc, f: res(f, 1200 * 2 ** periodic(tc, T, 4), 400),
                        nfft=1024, hop=256, circular=True)
    shim = sum(np.sin(loop_phase(np.full(n, fr), rng)) for fr in (2400, 3150, 3900)) * (0.5 + 0.5 * periodic(t, T, 32))
    hiss = pnoise(n, rng, ("hp", 5000, 1)) * 0.3
    return pk(swept) + 0.25 * pk(shim) + 0.1 * pk(hiss)


def abducted(rng):
    zip_ = sweep_sine([(0, 300), (0.35, 3000)], 0.4) * curve(tvec(ns(0.4)), [(0, 0), (0.02, 1), (0.33, 1), (0.4, 0)])
    m = ns(0.3)
    tt = tvec(m)
    woop = formant_voice(m, curve_exp(tt, [(0, 250), (0.2, 520), (0.3, 480)]),
                         [(curve(tt, [(0, 320), (0.3, 600)]), 90, 1.0), (curve(tt, [(0, 850), (0.3, 950)]), 110, 0.5),
                          (2400, 180, 0.1)], rng, amp=smoothstep(tt / 0.01) * smoothstep((0.3 - tt) / 0.08),
                         breath=0.1, drive=1.8, maxf=6000)
    return mix((zip_, 0, 0.6), (pk(woop), 0.36, 1.0), dur=0.7)


def tornado_loop(rng):  # seamless 3.0 s howling wind
    T = 3.0
    n = ns(T)
    t = tvec(n)

    def g(tc, f):
        c1 = 500 * 2 ** (0.8 * periodic(tc, T, 1))
        c2 = 1400 * 2 ** (0.6 * periodic(tc, T, 2, 1.3))
        return res(f, c1, c1 * 0.5) + 0.6 * res(f, c2, c2 * 0.3) + 0.3 * res(f, 150, 150)

    w = stft_filter(rng.standard_normal(n), g, nfft=1024, hop=256, circular=True)
    howl = sum(a * np.sin(loop_phase(fc * 2 ** (0.3 * periodic(t, T, k, p)), rng)) for fc, a, k, p in
               ((620, 0.12, 1, 0.0), (910, 0.08, 2, 2.0)))
    rum = pnoise(n, rng, ("lp", 90, 2))
    amp = 1 + 0.25 * periodic(t, T, 3, 0.7)
    return (pk(w) + howl + 0.4 * pk(rum)) * amp


def thunder(rng):
    dur = 2.6
    n = ns(dur)
    t = tvec(n)
    crack = burst(rng, 0.4, 0.05, ("hp", 800, 1), attack=0.001)
    rum = nz(rng, n, ("lp", 160, 2))
    swells = np.zeros(n)
    for x, a in ((0.05, 1.0), (0.4, 0.7), (0.9, 0.8), (1.5, 0.5)):
        swells += a * np.exp(-np.maximum(t - x, 0) / 0.5) * smoothstep((t - x) / 0.08)
    roll = pk(rum) * swells * (0.8 + 0.2 * smooth_noise(n, 12, rng))
    return mix((pk(crack), 0, 0.7), (pk(roll), 0, 1.0), dur=dur) * smoothstep((dur - t) / 0.3)


# ----------------------------------------------------------------------------- games and gags
def prize_wheel_tick(rng):
    y = modal(ns(0.06), [(2200, 0.008, 1.0), (3500, 0.005, 0.6), (1200, 0.01, 0.3)], rng)
    y[:ns(0.0015)] += pk(nz(rng, ns(0.0015), ("hp", 3000, 2))) * 0.5
    return y


def prize_wheel_ding(rng):
    big = mix((bell(rng, midi_hz(84), 1.3, 0.6), 0, 1.0), (bell(rng, midi_hz(88), 1.3, 0.6), 0, 0.8),
              (bell(rng, midi_hz(91), 1.3, 0.6), 0, 0.7), dur=1.3)
    sp = [(bell(rng, midi_hz(m), 0.4, 0.12), 0.12 + 0.05 * i, 0.3) for i, m in enumerate((96, 100, 103, 108))]
    return mix((big, 0, 1.0), *sp, dur=1.3)


def burrow_dig(rng):
    out = np.zeros(ns(0.55))
    for i in range(5):
        x = 0.11 * i + rng.uniform(-0.01, 0.01)
        m = ns(0.07)
        tt = tvec(m)
        sc = nz(rng, m, ("bp", rng.uniform(1200, 2600), 0.8)) * smoothstep(tt / 0.005) * np.exp(-tt / 0.025)
        place(out, pk(sc) * rng.uniform(0.6, 1.0), ns(max(x, 0)))
    ts = poisson_times(rng, lambda x: 500 * np.ones_like(x), 0.5, 500)
    grit = clicks(rng, len(out), ts, rng.uniform(0.1, 0.6, len(ts)), lo=1500, hi=7000)
    crumble = nz(rng, len(out), ("lp", 300, 2)) * 0.3
    return out + 0.35 * pk(grit) + 0.25 * pk(crumble)


def pop_up(rng):
    pop = sweep_sine([(0, 380), (0.035, 900)], 0.1, 0.03)
    n = ns(0.45)
    t = tvec(n)
    f = (150 + 330 * (1 - np.exp(-t / 0.03))) * (1 + 0.1 * np.sin(TWO_PI * 13 * t) * np.exp(-t / 0.15))
    boing = (np.sin(TWO_PI * np.cumsum(f) / SR) + 0.4 * filt(pulse(f, n, 0.3), ("lp", 2000, 2))) * np.exp(-t / 0.15)
    puff = burst(rng, 0.2, 0.05, ("bp", 800, 0.8))
    return mix((pop, 0, 0.8), (boing * smoothstep(t / 0.003), 0.03, 1.0), (pk(puff), 0, 0.2), dur=0.5)


def zoomies(rng):
    dur = 0.6
    out = np.zeros(ns(dur))
    x = 0.0
    i = 0
    while x < dur - 0.03:
        f = 1500 if i % 2 else 1100
        tap = modal(ns(0.03), [(f * rng.uniform(0.9, 1.1), 0.006, 1.0), (f * 2.2, 0.004, 0.4)], rng)
        tap[:ns(0.001)] += pk(nz(rng, ns(0.001), ("hp", 2000, 2))) * 0.4
        place(out, tap, ns(x), rng.uniform(0.5, 1.0))
        x += 1 / 20 + rng.uniform(-0.008, 0.008)
        i += 1
    scr = nz(rng, len(out), ("bp", 3000, 0.7)) * 0.12 * (0.5 + 0.5 * np.sin(TWO_PI * 20 * tvec(len(out))))
    dash = whoosh(rng, 0.25, [(0, 800), (0.25, 2500)], peak=0.7, bw=0.8)
    return mix((out + scr, 0, 1.0), (pk(dash), dur - 0.25, 0.4), dur=dur)


def puff_up(rng):
    dur = 0.6
    n = ns(dur)
    t = tvec(n)
    f = curve_exp(t, [(0, 300), (dur, 900)])
    ph = TWO_PI * np.cumsum(f) / SR
    slip = 0.5 + 0.5 * np.sin(TWO_PI * np.cumsum(curve(t, [(0, 30), (dur, 60)])) / SR)
    sq = (np.sin(ph) + 0.35 * np.sin(2 * ph)) * slip
    air = nz(rng, n, ("hp", 1500, 1), ("lp", 7000, 1)) * 0.15
    return (sq + air) * smoothstep(t / 0.02) * smoothstep((dur - t) / 0.05)


def confused(rng):
    dur = 0.95
    n = ns(dur)
    t = tvec(n)
    base = curve(t, [(0, 520), (0.75, 480), (dur, 640)])
    a = base * 2 ** (2.0 * np.sin(TWO_PI * 5 * t) / 12)
    b = base * 1.5 * 2 ** (-2.0 * np.sin(TWO_PI * 5 * t) / 12)
    y = tri(a, n) + 0.5 * np.sin(TWO_PI * np.cumsum(b) / SR)
    return filt(y, ("lp", 4000, 1)) * smoothstep(t / 0.02) * smoothstep((dur - t) / 0.1)


def steal(rng):
    pl = ins.banjo_pluck(79, rng, 0.3)
    n = ns(0.24)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 300), (0.14, 900), (0.24, 950)])
    fm = [(curve(t, [(0, 450), (0.24, 350)]), 120, 1.0), (curve(t, [(0, 900), (0.24, 2200)]), 180, 0.6),
          (2800, 250, 0.2)]
    amp = smoothstep(t / 0.008) * smoothstep((0.2 - t) / 0.02)
    yo = formant_voice(n, f0, fm, rng, amp=amp, nasal=[(1000, 250, 0.4)], drive=2.5, maxf=8000)
    return mix((pl, 0, 0.6), (pk(yo), 0.01, 1.0), dur=0.3)


def slime(rng):
    dur = 0.6
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 140), (0.3, 90), (dur, 70)])
    goo = formant_voice(n, f0, [(curve(t, [(0, 700), (0.3, 300), (dur, 450)]), 120, 1.0), (1100, 200, 0.4)], rng,
                        amp=smoothstep(t / 0.02) * smoothstep((dur - t) / 0.15), rough=(28.0, 0.6), sub=0.4,
                        jitter=0.03, breath=0.4, drive=2.0, maxf=3500)
    bl = [(_bloop(rng, rng.uniform(150, 450), 0.03), x, 0.4) for x in rng.uniform(0.05, 0.45, 6)]
    return mix((pk(goo), 0, 0.8), *bl, dur=dur)


def point_tick(rng):
    a = ins.square_note(83, 0.04, 1.0, duty=0.5, vib=False, blip=False)
    b = ins.square_note(88, 0.08, 1.0, duty=0.5, vib=False, blip=False)
    return filt(mix((a, 0, 1.0), (b, 0.045, 1.0), dur=0.14), ("lp", 7000, 1))


# name: (fn, description, trigger, loop, suggested volume_db)
SFX2 = {
    "tongue_shoot": (tongue_shoot, "Sticky 'thwip' zip with a smack", "Frog tongue attack fires", False, -5),
    "tongue_slurp": (tongue_slurp, "Wet slurp retract", "Tongue retracts / reels a prop in", False, -6),
    "squeak": (squeak, "Rubber-chicken strangled squeal", "Rubber chicken prop squeezed", False, -2),
    "banana_slip": (banana_slip, "Slip squeak, slide-whistle down, thud", "Slipping on a banana peel", False, -3),
    "watermelon_splat": (watermelon_splat, "Hollow wet splat with juice droplets", "Watermelon smashes", False, -4),
    "bowling_roll": (bowling_roll, "Rumbling ball roll (loop)", "Bowling ball rolling", True, -10),
    "bowling_strike": (bowling_strike, "Ball hit and pins crashing", "Bowling ball hits fighters/pins", False, -3),
    "balloon_pop": (balloon_pop, "Sharp pop", "Balloon pops", False, -4),
    "balloon_float": (balloon_float, "Rubbery squeak-stretches over air (loop)", "Balloon floating / held", True, -12),
    "firework_launch": (firework_launch, "Rising whistle, whoosh and fizz", "Firework launches", False, -5),
    "firework_boom": (firework_boom, "Boom then crackling burst", "Firework explodes", False, -3),
    "fuse_hiss": (fuse_hiss, "Sparkling fuse hiss (loop)", "Lit fuse burning", True, -12),
    "egg_tick": (egg_tick, "Tick-tock clock, 2 ticks/s (loop)", "Hot egg countdown", True, -10),
    "hot_egg_boom": (hot_egg_boom, "Cartoon explosion ending in a squawk", "Hot egg explodes", False, 0),
    "golden_chime": (golden_chime, "Ascending sparkle arpeggio", "Golden item collected", False, -6),
    "goal_horn": (goal_horn, "Stadium goal horn with arena reverb", "Goal scored (Barnball)", False, -3),
    "crowd_cheer": (crowd_cheer, "Big crowd swell with claps and whistles", "Goal, match win, big KO", False, -5),
    "whistle": (whistle, "Referee pea whistle", "Kick-off / foul / round end", False, -6),
    "ball_kick": (ball_kick, "Bouncy leather thump", "Ball kicked", False, -4),
    "splash": (splash, "Entering water", "Fighter/prop falls in the pond", False, -4),
    "swim": (swim, "Small paddle splash", "Swim stroke (per paddle)", False, -12),
    "bubbles": (bubbles, "Bubbling water (loop)", "Underwater / pond bubbles", True, -12),
    "catfish_gulp": (catfish_gulp, "Huge comic gulp", "Catfish swallows something", False, -3),
    "catfish_leap": (catfish_leap, "Whoosh into a big splash", "Catfish leaps out of the pond", False, -3),
    "trampoline_boing": (trampoline_boing, "Springy boing with metal spring ring", "Trampoline bounce", False, -5),
    "ufo_hum": (ufo_hum, "Theremin warble over a hum (loop)", "UFO hovering", True, -10),
    "ufo_beam": (ufo_beam, "Sweeping sci-fi tractor beam (loop)", "UFO beam active", True, -10),
    "abducted": (abducted, "Zip upward then a comic 'woop'", "Fighter abducted by the UFO", False, -4),
    "tornado_loop": (tornado_loop, "Howling tornado wind (loop)", "Tornado hazard active", True, -8),
    "thunder": (thunder, "Crack then rolling rumble", "Storm stage lightning", False, -3),
    "prize_wheel_tick": (prize_wheel_tick, "Single clicky flapper tick", "Prize wheel passes a peg", False, -10),
    "prize_wheel_ding": (prize_wheel_ding, "Jackpot bell chord with sparkle", "Prize wheel lands", False, -4),
    "burrow_dig": (burrow_dig, "Dirt scratching", "Burrowing", False, -8),
    "pop_up": (pop_up, "Pop plus a boing out of the ground", "Popping out of a burrow", False, -5),
    "zoomies": (zoomies, "Frantic paw-scramble then dash", "Zoomies dash start", False, -6),
    "puff_up": (puff_up, "Rising balloon-inflate squeak", "Puffing up", False, -6),
    "confused": (confused, "Warbly dizzy two-voice tone", "Confused status", False, -8),
    "steal": (steal, "Comedic 'yoink' pluck", "Stealing an item", False, -5),
    "slime": (slime, "Goopy squelch", "Slime hit / walking in slime", False, -6),
    "point_tick": (point_tick, "Tiny two-note coin blip", "Score point", False, -10),
}
