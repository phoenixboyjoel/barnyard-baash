"""Expansion 2 animal voices (2026-09-29): sheep, skunk, possum, dog, donkey, hedgehog.
Built on the same additive formant engine as voices.py and voices2.py. New module so every existing
file stays byte-identical."""
from __future__ import annotations

import numpy as np

from .dsp import SR, TWO_PI, curve, curve_exp, filt, modal, ns, place, sat, smooth_noise, smoothstep, tvec
from .voices import _burst, _vib, formant_voice, horse_snort


def _pk(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


def _pts(v, t):
    """A scalar, or a list of (time, value) points evaluated on t."""
    return curve(t, v) if isinstance(v, list) else v


# ----------------------------------------------------------------------------- sheep
def _baa(rng, dur, f0p, rate, vib, trem, wob_on, drive=2.2, breath=0.18):
    """Woolly 'baa': a 'b' lip release into an open 'a', then the bleat. One LFO drives pitch and
    loudness together, so each wobble is louder on its pitch crest ('ba-a-a-a')."""
    n = ns(dur)
    t = tvec(n)
    ramp = smoothstep((t - wob_on) / 0.12)
    w = np.sin(TWO_PI * rate * t)
    f0 = curve_exp(t, f0p) * 2.0 ** (_pts(vib, t) * ramp * w / 12.0)
    op = 1.0 - np.exp(-t / 0.018)  # lips part: F1/F2 climb out of the 'b'
    fm = [(440, 200, 0.4), (300 + 550 * op, 110, 1.0), (1000 + 450 * op, 150, 0.65), (2650, 230, 0.3),
          (3600, 320, 0.1)]
    am = 1.0 - _pts(trem, t) * ramp * (0.5 - 0.5 * w)
    amp = smoothstep(t / 0.008) * smoothstep((dur - t) / 0.12) * am
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, nasal=[(1100, 260, 0.3)],
                         breath=breath, jitter=0.01, sub=0.05, drive=drive, maxf=9000)


def sheep_baa(rng, variant=1):
    if variant == 1:  # punchy "BAA!", a little bleat on the tail
        return _baa(rng, 0.62, [(0, 330), (0.035, 425), (0.25, 410), (0.5, 390), (0.62, 340)], 10.5, 0.5, 0.35,
                    0.16)
    # long wobbly "BAAAAAA": the wobble widens and the pitch sags as the sheep runs out of air
    return _baa(rng, 1.15, [(0, 330), (0.05, 440), (0.4, 425), (0.85, 370), (1.15, 285)], 7.5,
                [(0, 0.6), (1.15, 1.8)], [(0, 0.45), (1.15, 0.75)], 0.12, drive=2.5, breath=0.22)


def sheep_meh(rng):
    """Short hurt 'meh': a nasal 'm' opening into 'eh', pitch falling."""
    dur = 0.3
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 470), (0.03, 530), (dur, 395)]) * _vib(t, 12.0, 0.4, onset=0.08, ramp=0.06)
    op = smoothstep(t / 0.045)
    fm = [(260 + 300 * op, 100, 1.0), (1500 + 350 * op, 150, 0.15 + 0.4 * op), (2600, 220, 0.03 + 0.3 * op),
          (3500, 300, 0.08)]
    amp = (0.45 * smoothstep(t / 0.006) + 0.55 * smoothstep(t / 0.04)) * smoothstep((dur - t) / 0.1)
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.25,
                         nasal=[(1000, 250, 0.15 + 0.7 * (1 - op))], breath=0.2, jitter=0.015, drive=2.6, maxf=9000)


# ----------------------------------------------------------------------------- skunk
def _chit(rng, f, dur=0.03):
    """One squeaky chitter syllable: a tongue click and a tiny upward chirp."""
    n = ns(dur + 0.012)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.8), (dur * 0.4, 1.15), (dur, 0.95), (dur + 0.012, 0.9)])
    fm = [(2300, 600, 1.0), (3700, 700, 0.6), (5400, 900, 0.25)]
    amp = smoothstep(t / 0.002) * smoothstep((dur + 0.002 - t) / (0.5 * dur))
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, breath=0.3, jitter=0.02, shimmer=0.0,
                      drive=2.5, maxf=11000)
    click = _burst(rng, 0.003, 2500, 9000, 0.0008)
    y[:len(click)] += 0.4 * _pk(click)
    return _pk(y)


def _squeal(rng, dur, f0p, fm, vib=(8.0, 0.4), rough=(0.0, 0.0), drive=3.0, breath=0.2, nasal=(), jitter=0.015,
            attack=0.006, release=0.1):
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, f0p) * _vib(t, vib[0], vib[1], onset=0.05, ramp=0.1)
    amp = smoothstep(t / attack) * smoothstep((dur - t) / release)
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, nasal=list(nasal), rough=rough,
                         breath=breath, jitter=jitter, drive=drive, maxf=11000)


SKUNK_FM = [(2400, 600, 1.0), (3600, 700, 0.55), (5000, 900, 0.2)]


def skunk_chitter(rng):
    out = np.zeros(ns(0.55))
    x = 0.0
    for i in range(7):
        f = rng.uniform(1450, 1600) if i % 2 == 0 else rng.uniform(1200, 1320)
        place(out, _chit(rng, f, rng.uniform(0.018, 0.026)), ns(x), rng.uniform(0.6, 0.9))
        x += rng.uniform(0.05, 0.062)
    place(out, _chit(rng, 1750, 0.07), ns(x + 0.01), 1.0)  # ...chk-chk-CHEE
    return out


def skunk_chitter_2(rng):
    """Short hurt 'chk-EEK!'."""
    out = np.zeros(ns(0.3))
    place(out, _chit(rng, 1350, 0.025), 0, 0.6)
    eek = _squeal(rng, 0.23, [(0, 1400), (0.025, 2100), (0.1, 2000), (0.23, 1500)], SKUNK_FM, vib=(11.0, 0.3),
                  drive=3.0, nasal=[(1600, 350, 0.3)], attack=0.004, release=0.09)
    place(out, _pk(eek), ns(0.045))
    return out


def skunk_squeal(rng):
    """KO: a long falling 'EEEEE' that breaks up into chitters."""
    dur = 1.0
    y = _squeal(rng, dur, [(0, 1500), (0.06, 2150), (0.35, 1950), (0.8, 1350), (dur, 1050)], SKUNK_FM,
                vib=(9.0, 0.5), drive=3.2, nasal=[(1600, 350, 0.4)], release=0.15)
    t = tvec(len(y))
    brk = smoothstep((t - 0.45) / 0.25) * (0.5 - 0.5 * np.cos(TWO_PI * np.cumsum(curve(t, [(0, 18), (dur, 23)])) / SR))
    return y * (1.0 - 0.75 * brk)


# ----------------------------------------------------------------------------- possum
def possum_hiss(rng):
    """Open-mouth 'HKHHHH' hiss over a low throat growl."""
    dur = 0.7
    n = ns(dur)
    t = tvec(n)
    x = rng.standard_normal(n)
    hiss = filt(x, ("bp", 2900, 0.9)) + 0.7 * filt(x, ("bp", 5200, 1.3)) + 0.45 * filt(x, ("bp", 1250, 2.0))
    rattle = 1.0 - 0.35 * (0.5 + 0.5 * np.sin(TWO_PI * 36 * t + 0.6 * smooth_noise(n, 6, rng)))
    env = smoothstep(t / 0.006) * (0.8 + 0.2 * np.exp(-t / 0.05)) * smoothstep((dur - t) / 0.3)
    f0 = curve(t, [(0, 95), (0.1, 120), (0.5, 110), (dur, 90)]) * (1 + 0.03 * smooth_noise(n, 7, rng))
    growl = formant_voice(n, f0, [(720, 140, 1.0), (1150, 180, 0.6), (2500, 300, 0.25)], rng,
                          amp=smoothstep(t / 0.03) * smoothstep((dur - t) / 0.25), source="pulse", duty=0.15,
                          rough=(38.0, 0.75), sub=0.35, breath=0.35, jitter=0.03, drive=3.5, maxf=6000)
    kh = _burst(rng, 0.03, 1200, 9000, 0.008)
    out = 0.9 * _pk(hiss) * rattle * env + 0.55 * _pk(growl)
    out[:len(kh)] += 0.8 * _pk(kh)
    return out


def possum_hiss_2(rng):
    """Short hurt: a hiss spit and a raspy yelp."""
    m = ns(0.14)
    tm = tvec(m)
    spit = filt(rng.standard_normal(m), ("bp", 3200, 0.9), ("lp", 9000, 1)) * smoothstep(tm / 0.003) * np.exp(-tm / 0.05)
    spit *= smoothstep((0.14 - tm) / 0.03)
    dur = 0.28
    n = ns(dur)
    t = tvec(n)
    yelp = formant_voice(n, curve_exp(t, [(0, 420), (0.025, 520), (dur, 300)]),
                         [(900, 200, 1.0), (1500, 250, 0.7), (2700, 350, 0.3)], rng,
                         amp=smoothstep(t / 0.006) * smoothstep((dur - t) / 0.12), source="pulse", duty=0.25,
                         rough=(45.0, 0.35), breath=0.35, jitter=0.03, drive=3.5, maxf=9000)
    out = np.zeros(ns(0.31))
    place(out, 0.7 * _pk(spit), 0)
    place(out, _pk(yelp), ns(0.02))
    return out


def possum_screech(rng):
    """KO: harsh raspy screech that croaks out at the end."""
    dur = 1.0
    y = _squeal(rng, dur, [(0, 700), (0.08, 950), (0.5, 1050), (0.85, 850), (dur, 600)],
                [(1400, 400, 0.8), (2600, 500, 1.0), (3800, 600, 0.5)], vib=(6.5, 0.6), rough=(48.0, 0.3),
                drive=4.5, breath=0.4, nasal=[(1800, 300, 0.4)], jitter=0.025, attack=0.01, release=0.18)
    t = tvec(len(y))
    croak = smoothstep((t - 0.65) / 0.25) * (0.5 + 0.5 * np.sin(TWO_PI * 30 * t))
    hiss = filt(rng.standard_normal(len(y)), ("bp", 4000, 0.8)) * smoothstep(t / 0.01) * smoothstep((dur - t) / 0.2)
    return _pk(y) * (1.0 - 0.6 * croak) + 0.12 * _pk(hiss)


# ----------------------------------------------------------------------------- dog
def _woof(rng, dur=0.26, f=260.0, gruff=0.3):
    n = ns(dur + 0.08)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.8), (0.018, 1.12), (0.06, 1.05), (dur * 0.7, 0.8), (dur + 0.08, 0.65)])
    op = curve(t, [(0, 0.0), (0.03, 1.0), (dur * 0.55, 0.8), (dur, 0.2), (dur + 0.08, 0.2)])  # w - OO - (f)
    fm = [(330 + 330 * op, 120, 1.0), (750 + 450 * op, 160, 0.7), (2400, 280, 0.2 + 0.15 * op), (3300, 350, 0.08)]
    amp = smoothstep(t / 0.004) * curve(t, [(0, 1.0), (0.07, 0.95), (dur * 0.8, 0.35), (dur, 0.0), (dur + 0.08, 0.0)])
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, rough=(55.0, gruff), sub=0.25, breath=0.3,
                      jitter=0.02, drive=3.5, maxf=8000)
    fric = filt(rng.standard_normal(n), ("hp", 1400, 2), ("lp", 7000, 1)) * curve(
        t, [(0, 0), (dur * 0.55, 0), (dur * 0.8, 1), (dur + 0.07, 0), (dur + 0.08, 0)])
    chest = np.sin(TWO_PI * np.cumsum(curve(t, [(0, 140), (0.05, 95), (dur + 0.08, 90)])) / SR)
    chest *= np.exp(-t / 0.035) * smoothstep(t / 0.002)
    return _pk(y) + 0.18 * _pk(fric) + 0.35 * chest


def _yip(rng, f=780.0, dur=0.09):
    n = ns(dur + 0.03)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.8), (0.015, 1.2), (dur, 0.9), (dur + 0.03, 0.8)])
    op = smoothstep(t / 0.02)
    fm = [(400 + 250 * op, 150, 1.0), (1900, 250, 0.7), (2900, 300, 0.35), (4000, 400, 0.1)]
    amp = smoothstep(t / 0.003) * smoothstep((dur + 0.01 - t) / (0.7 * dur))
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, breath=0.25, jitter=0.015, drive=2.8,
                         maxf=10000)


def dog_bark(rng, variant=1):
    if variant == 1:
        return _woof(rng, 0.26, 260.0)
    out = np.zeros(ns(0.3))  # yip-yip
    place(out, _pk(_yip(rng, 780)), 0, 0.85)
    place(out, _pk(_yip(rng, 860, 0.11)), ns(0.15))
    return out


def dog_howl(rng):
    """KO: two little whimpers, then 'a-WOOOOO' climbing and sagging."""
    dur = 1.2
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 690), (0.07, 800), (0.13, 700), (0.2, 780), (0.27, 830), (0.36, 560), (0.55, 700),
                       (0.75, 800), (1.0, 770), (dur, 600)])
    whim = 1.0 - smoothstep((t - 0.3) / 0.05)
    quaver = 0.35 * whim * np.sin(TWO_PI * 11.0 * t)
    vib = 0.45 * smoothstep((t - 0.6) / 0.2) * np.sin(TWO_PI * 5.2 * t)
    f0 = f0 * 2.0 ** ((quaver + vib) / 12.0)
    F1 = curve(t, [(0, 780), (0.3, 800), (0.4, 620), (0.75, 430), (dur, 380)])
    F2 = curve(t, [(0, 1900), (0.33, 1900), (0.4, 1150), (0.75, 880), (dur, 850)])
    fm = [(F1, 130, 1.0), (F2, 170, 0.55), (2700, 280, 0.2), (3600, 350, 0.06)]
    nas = curve(t, [(0, 0.8), (0.33, 0.8), (0.42, 0.1), (dur, 0.3)])
    bump1 = smoothstep(t / 0.012) * smoothstep((0.13 - t) / 0.04)
    bump2 = smoothstep((t - 0.16) / 0.03) * smoothstep((0.34 - t) / 0.07)
    howl = smoothstep((t - 0.3) / 0.15) * smoothstep((dur - t) / 0.35)
    amp = 0.32 * bump1 + 0.42 * bump2 + howl
    return formant_voice(n, f0, fm, rng, amp=amp, nasal=[(1000, 260, nas)], breath=0.12, jitter=0.006, drive=1.8,
                         maxf=8000)


# ----------------------------------------------------------------------------- donkey
def _hee(rng, dur, f=820.0, wheeze=0.5):
    """Inhaled 'HEE': high, squeaky, noisy."""
    n = ns(dur + 0.02)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.72), (0.03, 1.05), (dur * 0.6, 1.0), (dur, 0.9), (dur + 0.02, 0.88)])
    fm = [(420, 150, 0.6), (2200, 300, 1.0), (3100, 400, 0.6), (4200, 500, 0.2)]
    amp = smoothstep(t / 0.01) * smoothstep((dur + 0.01 - t) / 0.04)
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.2, nasal=[(1300, 300, 0.5)], breath=wheeze,
                         jitter=0.02, rough=(70.0, 0.3), drive=3.5, maxf=11000)


def _haw(rng, dur, f=230.0, wheeze=0.3, drive=4.0, sag=0.78):
    """Exhaled 'HAW': low, brassy, rattling."""
    n = ns(dur + 0.03)
    t = tvec(n)
    f0 = f * curve(t, [(0, 1.25), (0.03, 1.1), (0.08, 1.12), (dur * 0.7, 0.9), (dur, sag), (dur + 0.03, sag * 0.97)])
    op = smoothstep(t / 0.04)
    fm = [(500 + 250 * op, 140, 1.0), (950 + 200 * op, 170, 0.8), (2500, 300, 0.35), (3400, 400, 0.12)]
    amp = smoothstep(t / 0.008) * smoothstep((dur + 0.02 - t) / (0.35 * dur))
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.35, rough=(33.0, 0.45), sub=0.3,
                         breath=wheeze, jitter=0.02, drive=drive, maxf=8000)


def donkey_heehaw(rng, variant=1):
    if variant == 1:  # HEE-HAW
        seq = [("hee", 0.0, 0.34, 820, 0.5, 0.85), ("haw", 0.36, 0.5, 230, 0.3, 1.0)]
        out = np.zeros(ns(0.95))
    elif variant == 2:  # snort-bray, "hnff-HAW"
        out = np.zeros(ns(0.5))
        place(out, 0.9 * sat(_pk(horse_snort(rng, 0.16, 30.0)) * 1.8, 1.5), 0)
        place(out, _pk(_haw(rng, 0.3, 250, 0.35)), ns(0.12))
        return out
    else:  # long wheezy HEE-HAW-HEE-HAW-hee-haaaw, running out of breath
        seq = [("hee", 0.0, 0.17, 800, 0.5, 1.0), ("haw", 0.18, 0.21, 235, 0.3, 1.0),
               ("hee", 0.40, 0.15, 760, 0.6, 0.9), ("haw", 0.56, 0.21, 220, 0.4, 0.95),
               ("hee", 0.78, 0.12, 700, 0.75, 0.75), ("haw", 0.91, 0.24, 190, 0.6, 0.85)]
        out = np.zeros(ns(1.2))
    for i, (kind, t0, d, f, wz, g) in enumerate(seq):
        if kind == "hee":
            y = _hee(rng, d, f, wz)
        else:
            last = (variant == 3 and i == len(seq) - 1)
            y = _haw(rng, d, f, wz, drive=3.0 if last else 4.0, sag=0.62 if last else 0.78)
        place(out, g * _pk(y), ns(t0))
    return out


# ----------------------------------------------------------------------------- hedgehog
def _sniff(rng, dur=0.03, fc=3500.0):
    n = ns(dur)
    t = tvec(n)
    y = filt(rng.standard_normal(n), ("bp", fc, 1.2), ("hp", 1200, 2))
    return _pk(y * smoothstep(t / 0.002) * np.exp(-t / (dur * 0.5)) * smoothstep((dur - t) / 0.008))


HOG_FM = [(2400, 500, 1.0), (3500, 600, 0.6), (5000, 800, 0.2)]


def _peep(rng, dur, f0p, vib=(9.0, 0.2), rasp=0.25, drive=2.5):
    return _pk(_squeal(rng, dur, f0p, HOG_FM, vib=vib, rough=(52.0, rasp), drive=drive, breath=0.2,
                       nasal=[(1500, 300, 0.3)], attack=0.004, release=0.4 * dur))


def hedgehog_squeak(rng):
    """Snuffle-snuffle-snuffle, squeak!"""
    out = np.zeros(ns(0.34))
    for t0, fc, g in ((0.0, 3200, 0.8), (0.045, 3800, 0.95), (0.085, 3400, 0.75)):
        place(out, _sniff(rng, 0.03, fc), ns(t0), g)
    place(out, _peep(rng, 0.2, [(0, 1400), (0.02, 1950), (0.1, 1850), (0.2, 1500)]), ns(0.12))
    return out


def _huff(rng, dur=0.1, big=1.0):
    n = ns(dur)
    t = tvec(n)
    x = rng.standard_normal(n)
    y = filt(x, ("bp", 900, 1.5)) + 0.7 * filt(x, ("bp", 2200, 1.8)) + 0.3 * filt(x, ("bp", 4500, 2.0))
    env = smoothstep(t / 0.003) * np.exp(-t / (0.035 * big)) * smoothstep((dur - t) / 0.03)
    flutter = 1.0 - 0.4 * (big > 1.0) * (0.5 + 0.5 * np.sin(TWO_PI * 45 * t))  # nose flutter on the big one
    grunt = formant_voice(n, curve(t, [(0, 260), (dur, 190)]), [(600, 150, 1.0), (1400, 250, 0.5)], rng, amp=env,
                          source="pulse", duty=0.2, rough=(45.0, 0.6), breath=0.3, drive=2.5, maxf=5000)
    return sat(_pk(y * env * flutter) * 1.4, 1.5) + 0.5 * _pk(grunt)


def hedgehog_huff(rng):
    """Huffy 'tsk-hff-HFFF'."""
    tsk = modal(ns(0.03), [(2800, 0.004, 1.0), (4400, 0.003, 0.5)], rng)
    out = np.zeros(ns(0.3))
    place(out, 0.5 * _pk(tsk), 0)
    place(out, _huff(rng, 0.09, 1.0), ns(0.01), 0.75)
    place(out, _huff(rng, 0.15, 1.4), ns(0.13))
    return out


def hedgehog_squeal(rng):
    """KO: eek - eek - EEEEEK falling."""
    out = np.zeros(ns(0.9))
    place(out, _peep(rng, 0.17, [(0, 1500), (0.02, 2100), (0.17, 1850)]), 0, 0.85)
    place(out, _peep(rng, 0.17, [(0, 1450), (0.02, 2000), (0.17, 1750)]), ns(0.21), 0.9)
    place(out, _peep(rng, 0.45, [(0, 1400), (0.03, 2000), (0.2, 1900), (0.45, 1150)], vib=(8.0, 0.5), rasp=0.35,
                     drive=3.0), ns(0.42))
    return out


VOICES3 = {
    "sheep_baa": (lambda r: sheep_baa(r, 1), "Punchy woolly 'BAA!' with a bleat on the tail", "Sheep attack/taunt"),
    "sheep_baa_2": (sheep_meh, "Short falling nasal 'meh'", "Sheep hurt"),
    "sheep_baa_3": (lambda r: sheep_baa(r, 3), "Long wobbly bleating 'BAAAAAA', sagging", "Sheep knocked out"),
    "skunk_chitter": (skunk_chitter, "Squeaky 'chk-chk-chk-CHEE' chitter", "Skunk attack/taunt"),
    "skunk_chitter_2": (skunk_chitter_2, "Short 'chk-EEK!'", "Skunk hurt"),
    "skunk_squeal": (skunk_squeal, "Falling squeal breaking into chitters", "Skunk knocked out"),
    "possum_hiss": (possum_hiss, "Open-mouth hiss over a throat growl", "Possum attack/taunt"),
    "possum_hiss_2": (possum_hiss_2, "Hiss spit and a raspy yelp", "Possum hurt"),
    "possum_screech": (possum_screech, "Harsh raspy screech that croaks out", "Possum knocked out"),
    "dog_bark": (lambda r: dog_bark(r, 1), "Gruff 'WOOF'", "Dog attack"),
    "dog_bark_2": (lambda r: dog_bark(r, 2), "Yip-yip", "Dog hurt / select"),
    "dog_howl": (dog_howl, "Two whimpers rising into 'a-WOOOO'", "Dog knocked out"),
    "donkey_heehaw": (lambda r: donkey_heehaw(r, 1), "Inhaled squeaky HEE, exhaled brassy HAW", "Donkey attack/taunt"),
    "donkey_heehaw_2": (lambda r: donkey_heehaw(r, 2), "Snort into a short HAW", "Donkey hurt"),
    "donkey_heehaw_3": (lambda r: donkey_heehaw(r, 3), "Three wheezing hee-haw cycles running out of breath",
                        "Donkey knocked out"),
    "hedgehog_squeak": (hedgehog_squeak, "Snuffle-snuffle-squeak", "Hedgehog attack/taunt"),
    "hedgehog_huff": (hedgehog_huff, "Huffy 'tsk-hff-HFFF' snort", "Hedgehog hurt"),
    "hedgehog_squeal": (hedgehog_squeal, "Eek-eek-EEEEK falling", "Hedgehog knocked out"),
}
