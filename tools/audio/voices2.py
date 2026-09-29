"""Expansion animal voices (2026-09-29): goose, llama, bunny, frog, turkey, cat.
Built on the same additive formant engine as voices.py. New module so the original files stay
byte-identical."""
from __future__ import annotations

import numpy as np

from .dsp import SR, TWO_PI, curve, curve_exp, filt, ns, place, sat, smooth_noise, smoothstep, tvec
from .voices import VOWELS, _bkaw, _burst, _vib, formant_voice


def _pk(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


# ----------------------------------------------------------------------------- goose
def _honk(rng, dur=0.3, f=420.0, rise=1.18, warble=0.0):
    n = ns(dur + 0.02)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.85), (0.025, rise), (dur * 0.5, rise * 0.97), (dur, 0.9), (dur + 0.02, 0.88)])
    if warble:
        f0 = f0 * _vib(t, 13.0, warble, onset=0.05, ramp=0.1)
    close = smoothstep((t - dur * 0.7) / (dur * 0.3))  # "ho-NK": the beak closes into the nasal "nk"
    fm = [(750 - 350 * close, 150, 0.7), (1400, 220, 1.0), (2600, 300, 0.8), (3700, 400, 0.35)]
    amp = smoothstep(t / 0.008) * smoothstep((dur - t) / 0.04)
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.12, nasal=[(1000, 250, 0.6 + 0.3 * close)],
                         breath=0.15, jitter=0.012, sub=0.12, drive=4.5, maxf=10000)


def goose_honk(rng, variant=1):
    if variant == 1:
        return _honk(rng, 0.3)
    if variant == 2:  # HONK-HONK
        out = np.zeros(ns(0.6))
        place(out, _pk(_honk(rng, 0.2, 430, 1.2)), 0)
        place(out, _pk(_honk(rng, 0.24, 410, 1.15)), ns(0.28))
        return out
    return _honk(rng, 0.68, 400, 1.25, warble=0.9)  # long outraged HOOONNNK


def goose_hiss(rng):
    dur = 0.9
    n = ns(dur)
    t = tvec(n)
    x = rng.standard_normal(n)
    y = filt(x, ("bp", 3500, 0.8)) + 0.6 * filt(x, ("bp", 6500, 1.2)) + 0.3 * filt(x, ("bp", 1800, 2.0))
    rattle = 1.0 - 0.3 * (0.5 + 0.5 * np.sin(TWO_PI * 38 * t + 0.5 * smooth_noise(n, 5, rng)))
    whistle = np.sin(TWO_PI * np.cumsum(2200 * (1 + 0.01 * smooth_noise(n, 12, rng))) / SR) * 0.08
    env = smoothstep(t / 0.05) * smoothstep((dur - t) / 0.2)
    click = _burst(rng, 0.006, 1500, 8000, 0.0015)
    out = _pk(y) * rattle * env + whistle * env
    out[:len(click)] += 0.5 * _pk(click)
    return out


# ----------------------------------------------------------------------------- llama
def llama_hum(rng, variant=1):
    if variant == 1:
        dur = 0.8
        f0p = [(0, 185), (0.2, 205), (0.45, 215), (0.8, 178)]
        dips = []
    else:  # two-hump questioning "mm-mmm?"
        dur = 0.95
        f0p = [(0, 200), (0.15, 190), (0.3, 182), (0.42, 195), (0.75, 232), (0.95, 245)]
        dips = [0.36]
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, f0p) * _vib(t, 5.0, 0.12, onset=0.3, ramp=0.2)
    fm = [(260, 60, 1.0), (1000, 200, 0.08), (2200, 300, 0.03)]
    amp = smoothstep(t / 0.06) * smoothstep((dur - t) / 0.15)
    for d in dips:
        amp = amp * (1.0 - 0.75 * np.exp(-((t - d) / 0.035) ** 2))
    return formant_voice(n, f0, fm, rng, amp=amp, nasal=[(750, 200, 0.8)], tilt_db=-4.0, breath=0.05,
                         jitter=0.004, maxf=5000)


def llama_spit(rng):
    out = np.zeros(ns(0.45))
    pop = _burst(rng, 0.012, 300, 5000, 0.003)
    t = tvec(ns(0.05))
    low = np.sin(TWO_PI * np.cumsum(curve(t, [(0, 150), (0.05, 80)])) / SR) * np.exp(-t / 0.015)
    place(out, 0.8 * _pk(pop), 0)
    place(out, 0.5 * low, 0)
    n = ns(0.13)
    tt = tvec(n)
    too = formant_voice(n, curve(tt, [(0, 230), (0.13, 180)]), VOWELS["u"], rng,
                        amp=smoothstep(tt / 0.006) * smoothstep((0.13 - tt) / 0.05), breath=0.3, drive=2.5, maxf=6000)
    tburst = _burst(rng, 0.012, 3000, 9000, 0.004)
    place(out, 0.6 * _pk(tburst), ns(0.02))
    place(out, _pk(too), ns(0.028))
    m = ns(0.38)
    tm = tvec(m)
    spray = filt(rng.standard_normal(m), ("hp", 2500, 2), ("lp", 9000, 1)) * np.exp(-tm / 0.12) * smoothstep(tm / 0.01)
    k = int(0.35 * 150)
    drops = np.zeros(m)
    np.add.at(drops, rng.integers(0, m, k), rng.uniform(0.2, 1.0, k) * np.exp(-rng.uniform(0, 0.35, k) / 0.15))
    drops = filt(drops, ("hp", 1500, 2), ("lp", 8000, 1))
    place(out, 0.35 * _pk(spray) + 0.3 * _pk(drops), ns(0.04))
    return out


# ----------------------------------------------------------------------------- bunny
def _squeak(rng, f=1800.0, dur=0.1):
    n = ns(dur + 0.015)
    t = tvec(n)
    f0 = curve(t, [(0, f * 0.8), (0.02, f * 1.15), (dur, f * 0.9), (dur + 0.015, f * 0.85)])
    ph = TWO_PI * np.cumsum(f0) / SR
    y = np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)
    y *= 1.0 - 0.25 * (0.5 + 0.5 * np.sin(TWO_PI * 60 * t))
    br = filt(rng.standard_normal(n), ("bp", f, 3.0)) * 0.15
    return (y + br) * smoothstep(t / 0.005) * smoothstep((dur + 0.01 - t) / 0.04)


def bunny_squeak(rng, variant=1):
    if variant == 1:
        return _squeak(rng, 1800, 0.12)
    out = np.zeros(ns(0.26))
    place(out, _squeak(rng, 2000, 0.09), 0)
    place(out, _squeak(rng, 2300, 0.1), ns(0.12))
    return out


def bunny_thump(rng):
    n = ns(0.25)
    t = tvec(n)
    th = np.sin(TWO_PI * np.cumsum(curve(t, [(0, 95), (0.05, 45), (0.25, 40)])) / SR) * np.exp(-t / 0.05)
    lo = filt(rng.standard_normal(n), ("lp", 250, 2)) * np.exp(-t / 0.03)
    dirt = filt(rng.standard_normal(n), ("hp", 2500, 1)) * np.exp(-t / 0.04)
    return th + 0.5 * _pk(lo) + 0.06 * _pk(dirt)


# ----------------------------------------------------------------------------- frog
def _rib(rng, fa, fb, dur, rough_hz=55.0):
    n = ns(dur + 0.02)
    t = tvec(n)
    f0 = curve(t, [(0, fa), (dur, fb), (dur + 0.02, fb)])
    fm = [(450, 150, 1.0), (1700, 250, 0.6), (2600, 300, 0.25)]
    amp = smoothstep(t / 0.005) * smoothstep((dur - t) / 0.02)
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.08, rough=(rough_hz, 0.85), sub=0.2,
                         drive=3.0, breath=0.15, maxf=7000)


def frog_ribbit(rng, variant=1):
    out = np.zeros(ns(0.55))
    if variant == 1:  # rib-bit
        seq = [(0.0, 200, 175, 0.1), (0.15, 240, 200, 0.08)]
    elif variant == 2:  # lower, lazier rib-bit
        seq = [(0.0, 165, 148, 0.13), (0.19, 205, 178, 0.1)]
    else:  # ribbit-ribbit
        seq = [(0.0, 210, 185, 0.08), (0.11, 250, 215, 0.06), (0.26, 215, 190, 0.08), (0.37, 255, 220, 0.07)]
    for t0, a, b, d in seq:
        place(out, _pk(_rib(rng, a, b, d)), ns(t0))
    return out


def frog_croak(rng):
    dur = 1.0
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 85), (0.15, 95), (0.7, 80), (1.0, 60)])
    fm = [(350, 120, 1.0), (700, 150, 0.7), (1200, 200, 0.3)]
    amp = smoothstep(t / 0.03) * smoothstep((dur - t) / 0.2)
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.1, rough=(22.0, 0.9), sub=0.4, drive=3.5,
                      breath=0.2, maxf=6000)
    pouch = np.sin(TWO_PI * np.cumsum(f0) / SR) * amp * (0.5 + 0.5 * np.sin(TWO_PI * 22 * t))
    return _pk(y) + 0.35 * pouch


# ----------------------------------------------------------------------------- turkey
def turkey_gobble(rng, variant=1):
    dur, fa, fb, ra, rb = {1: (0.85, 950, 520, 15, 15), 2: (0.5, 1000, 650, 16, 16),
                           3: (1.15, 900, 480, 12, 18)}[variant]
    n = ns(dur)
    t = tvec(n)
    rate = curve(t, [(0, ra), (dur, rb)])
    pg = np.cumsum(rate) / SR  # gobble cycles
    fr = pg % 1.0
    f0 = curve_exp(t, [(0, fa), (dur, fb)]) * 2 ** (-3.0 * fr / 12)  # each "obble" drops ~3 semitones
    am = 1.0 - 0.85 * (1 - (0.5 - 0.5 * np.cos(TWO_PI * fr)) ** 0.7)
    fm = [(650, 180, 1.0), (1100, 220, 0.8), (2500, 350, 0.3)]
    amp = smoothstep(t / 0.01) * smoothstep((dur - t) / 0.1) * am
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.2, nasal=[(1500, 300, 0.5)],
                         drive=3.5, breath=0.25, jitter=0.02, maxf=9000)


# ----------------------------------------------------------------------------- cat
def cat_meow(rng, variant=1):
    if variant == 1:  # mee-ow
        dur = 0.75
        f0p = [(0, 480), (0.12, 620), (0.35, 700), (0.6, 560), (dur, 450)]
        F1p = [(0, 350), (0.35, 950), (dur, 450)]
        F2p = [(0, 2300), (0.3, 1600), (dur, 900)]
        op = [(0, 0.0), (0.1, 0.3), (0.35, 1.0), (0.6, 0.7), (dur, 0.2)]
    else:  # short rising "mew?"
        dur = 0.38
        f0p = [(0, 650), (0.25, 820), (dur, 900)]
        F1p = [(0, 350), (0.2, 600), (dur, 500)]
        F2p = [(0, 2300), (dur, 1900)]
        op = [(0, 0.0), (0.08, 0.5), (dur, 0.6)]
    n = ns(dur)
    t = tvec(n)
    o = curve(t, op)
    f0 = curve_exp(t, f0p) * _vib(t, 6.0, 0.2, onset=0.25, ramp=0.15)
    fm = [(curve(t, F1p), 140, 1.0), (curve(t, F2p), 200, 0.6), (3000, 300, 0.3)]
    amp = (0.3 * smoothstep(t / 0.01) + 0.7 * smoothstep(t / 0.12)) * smoothstep((dur - t) / 0.12)
    return formant_voice(n, f0, fm, rng, amp=amp, nasal=[(1000, 250, 0.8 * (1 - o))], breath=0.12, drive=1.8,
                         jitter=0.01, maxf=9000)


def cat_hiss(rng):
    dur = 0.75
    n = ns(dur)
    t = tvec(n)
    x = filt(rng.standard_normal(n), ("hp", 3000, 2), ("peak", 6000, 5.0, 1.0), ("lp", 12000, 1))
    rumble = 1.0 - 0.2 * (0.5 + 0.5 * np.sin(TWO_PI * 30 * t))
    env = smoothstep(t / 0.01) * smoothstep((dur - t) / 0.25)
    spit = _burst(rng, 0.03, 1000, 10000, 0.006)
    out = _pk(x) * rumble * env * 0.8
    out[:len(spit)] += _pk(spit)
    return out


def cat_yowl(rng):
    dur = 1.4
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 380), (0.2, 520), (0.6, 820), (1.0, 700), (dur, 350)]) * _vib(t, 5.0, 0.7, 0.3, 0.3)
    o = curve(t, [(0, 0.0), (0.25, 0.4), (0.6, 1.0), (1.1, 0.8), (dur, 0.1)])
    fm = [(350 + 600 * o, 150, 1.0), (2200 - 1100 * o, 220, 0.6), (3000, 300, 0.3)]
    growl = curve(t, [(0, 0.35), (0.25, 0.05), (1.1, 0.05), (dur, 0.35)])
    amp = smoothstep(t / 0.03) * smoothstep((dur - t) / 0.2)
    y = formant_voice(n, f0, fm, rng, amp=amp, nasal=[(1000, 250, 0.7 * (1 - o))], rough=(35.0, 0.0), breath=0.2,
                      drive=3.0, jitter=0.015, maxf=9500)
    return y * (1.0 - growl * (0.5 + 0.5 * np.sin(TWO_PI * 35 * t)))


VOICES2 = {
    "goose_honk": (lambda r: goose_honk(r, 1), "Loud nasal goose HONK", "Goose attack/taunt"),
    "goose_honk_2": (lambda r: goose_honk(r, 2), "HONK-HONK double", "Goose hurt / idle"),
    "goose_honk_3": (lambda r: goose_honk(r, 3), "Long outraged warbling HOOONNNK", "Goose knocked out"),
    "goose_hiss": (goose_hiss, "Open-beak aggressive hiss with throat rattle", "Goose wind-up / threat"),
    "llama_hum": (lambda r: llama_hum(r, 1), "Soft nasal 'mmm' hum", "Llama idle/taunt"),
    "llama_hum_2": (lambda r: llama_hum(r, 2), "Two-hump questioning 'mm-mmm?'", "Llama hurt / knocked out"),
    "llama_spit": (llama_spit, "Wet 'PTOO!' with spray", "Llama spit attack"),
    "bunny_squeak": (lambda r: bunny_squeak(r, 1), "Tiny high squeak", "Bunny attack/hurt"),
    "bunny_squeak_2": (lambda r: bunny_squeak(r, 2), "Two quick squeaks", "Bunny taunt / knocked out"),
    "bunny_thump": (bunny_thump, "Foot thump", "Bunny stomp / land"),
    "frog_ribbit": (lambda r: frog_ribbit(r, 1), "Croaky rib-bit", "Frog attack/taunt"),
    "frog_ribbit_2": (lambda r: frog_ribbit(r, 2), "Lower, lazier rib-bit", "Frog hurt"),
    "frog_ribbit_3": (lambda r: frog_ribbit(r, 3), "Fast ribbit-ribbit", "Frog jump / idle"),
    "frog_croak": (frog_croak, "Big deep pulsing croak", "Frog knocked out"),
    "turkey_gobble": (lambda r: turkey_gobble(r, 1), "Rapid gobble-obble-obble", "Turkey attack/taunt"),
    "turkey_gobble_2": (lambda r: turkey_gobble(r, 2), "Short high gobble", "Turkey hurt"),
    "turkey_gobble_3": (lambda r: turkey_gobble(r, 3), "Long accelerating gobble", "Turkey knocked out"),
    "cat_meow": (lambda r: cat_meow(r, 1), "Mee-ow", "Cat attack/taunt"),
    "cat_meow_2": (lambda r: cat_meow(r, 2), "Short rising 'mew?'", "Cat hurt / idle"),
    "cat_hiss": (cat_hiss, "Spitting hiss", "Cat threat / heavy wind-up"),
    "cat_yowl": (cat_yowl, "Indignant growl-into-yowl", "Cat knocked out"),
}
