"""Expansion 5 (2026-09-29): fox and raccoon voices, and the fox's slip whoosh. Built on the same additive
formant engine as voices.py to voices3.py. New module so every existing file stays byte-identical.

What the real animals sound like, and what was kept:
- Red fox: a hoarse, barking "wow-wow" (kept as the attack yip), "gekkering", a stuttering throaty
  chatter the foxes make when they squabble (kept as the hurt / select voice), and the vixen's
  scream, a long harsh cry that is funny out of context (kept for the knockout).
- Raccoon: chittering, a purring "churr" trill, and a snarling screech when cornered."""
from __future__ import annotations

import numpy as np

from .dsp import SR, TWO_PI, curve, curve_exp, filt, ns, place, smoothstep, tvec
from .sfx import mix, pk, whoosh
from .voices import _burst, _vib, formant_voice


def _pk(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


def _fade(x, sec=0.015):
    n = len(x)
    return x * smoothstep((n / SR - tvec(n)) / max(min(sec, 0.3 * n / SR), 1e-4))


# ----------------------------------------------------------------------------- fox
FOX_FM = [(900, 220, 1.0), (1650, 260, 0.75), (2900, 380, 0.35), (4200, 500, 0.12)]


def _wow(rng, dur=0.16, f=720.0, rasp=0.45):
    """One hoarse fox bark: a 'w' opening into a harsh 'OW', pitch jumping up then sagging."""
    n = ns(dur + 0.04)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.75), (0.02, 1.15), (0.06, 1.1), (dur, 0.8), (dur + 0.04, 0.72)])
    op = curve(t, [(0, 0.0), (0.025, 1.0), (dur * 0.6, 0.85), (dur, 0.3), (dur + 0.04, 0.3)])
    fm = [(420 + 520 * op, 180, 1.0), (1000 + 700 * op, 240, 0.8), (2800, 360, 0.35), (4000, 480, 0.1)]
    amp = smoothstep(t / 0.004) * curve(t, [(0, 1.0), (dur * 0.5, 0.9), (dur, 0.15), (dur + 0.04, 0.0)])
    return _pk(formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, rough=(62.0, rasp), breath=0.4,
                             jitter=0.025, drive=3.6, maxf=10000))


def fox_yip(rng):
    """Attack: 'wow-WOW!', two hoarse barks, the second higher."""
    out = np.zeros(ns(0.42))
    place(out, _wow(rng, 0.13, 690), 0, 0.8)
    place(out, _wow(rng, 0.17, 800, 0.5), ns(0.19))
    return _fade(out)


def _gek(rng, f, dur=0.035):
    """One stuttered 'ek' of a gekker: a throaty click and a tight, rough pulse."""
    n = ns(dur + 0.015)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.85), (dur * 0.4, 1.1), (dur + 0.015, 0.9)])
    amp = smoothstep(t / 0.002) * smoothstep((dur + 0.004 - t) / (0.45 * dur))
    y = formant_voice(n, f0, FOX_FM, rng, amp=amp, source="pulse", duty=0.25, rough=(80.0, 0.5), breath=0.45,
                      jitter=0.03, shimmer=0.0, drive=3.8, maxf=10000)
    click = _burst(rng, 0.004, 1500, 7000, 0.001)
    y[:len(click)] += 0.5 * _pk(click)
    return _pk(y)


def fox_gekker(rng):
    """Hurt / select: 'ek-ek-ek-ek-EKK', the squabbling chatter, speeding up."""
    out = np.zeros(ns(0.5))
    x = 0.0
    gap = 0.07
    for i in range(6):
        f = rng.uniform(560, 640) + i * 25
        place(out, _gek(rng, f, rng.uniform(0.028, 0.036)), ns(x), rng.uniform(0.65, 0.9))
        x += gap
        gap *= 0.9
    place(out, _gek(rng, 820, 0.07), ns(x + 0.01), 1.0)
    return _fade(out)


def fox_scream(rng):
    """KO: the vixen scream, a long harsh 'AAAAAHH' that climbs, cracks and falls away."""
    dur = 1.15
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 620), (0.08, 980), (0.35, 1180), (0.55, 1120), (0.8, 900), (dur, 520)])
    f0 = f0 * _vib(t, 7.5, 0.6, onset=0.25, ramp=0.25)
    crack = smoothstep((t - 0.52) / 0.03) * smoothstep((0.6 - t) / 0.03)
    f0 = f0 * (1.0 + 0.35 * crack)
    op = curve(t, [(0, 0.3), (0.1, 1.0), (0.8, 0.9), (dur, 0.4)])
    fm = [(700 + 400 * op, 240, 1.0), (1500 + 500 * op, 300, 0.85), (3000, 420, 0.4), (4300, 520, 0.15)]
    amp = smoothstep(t / 0.02) * smoothstep((dur - t) / 0.3)
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, rough=(55.0, 0.4), breath=0.45,
                      nasal=[(1300, 300, 0.3)], jitter=0.03, drive=4.0, maxf=11000)
    hiss = filt(rng.standard_normal(n), ("bp", 3500, 0.7)) * amp
    return _pk(y) + 0.1 * _pk(hiss)


# ----------------------------------------------------------------------------- raccoon
COON_FM = [(1200, 350, 1.0), (2300, 450, 0.7), (3600, 550, 0.3)]


def _chk(rng, f, dur=0.028):
    """One chitter syllable: a tongue click and a short nasal chirp."""
    n = ns(dur + 0.012)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.85), (dur * 0.5, 1.12), (dur + 0.012, 0.92)])
    amp = smoothstep(t / 0.002) * smoothstep((dur + 0.003 - t) / (0.5 * dur))
    y = formant_voice(n, f0, COON_FM, rng, amp=amp, source="pulse", duty=0.3, breath=0.3, jitter=0.02, shimmer=0.0,
                      nasal=[(1600, 300, 0.4)], drive=2.8, maxf=10000)
    click = _burst(rng, 0.003, 2000, 8000, 0.0008)
    y[:len(click)] += 0.4 * _pk(click)
    return _pk(y)


def _churr(rng, dur, f0p, rate=26.0, depth=0.8):
    """The purring trill: a voiced tone chopped by a fast flutter."""
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, f0p)
    amp = smoothstep(t / 0.01) * smoothstep((dur - t) / 0.06)
    y = formant_voice(n, f0, [(700, 200, 1.0), (1500, 280, 0.6), (2600, 380, 0.25)], rng, amp=amp, source="pulse",
                      duty=0.3, rough=(rate, depth), breath=0.3, jitter=0.02, drive=2.6, maxf=8000)
    return _pk(y)


def raccoon_chitter(rng):
    """Attack: 'chk-chk-chk-chrrr', a quick chitter into a pleased purr."""
    out = np.zeros(ns(0.5))
    x = 0.0
    for i in range(4):
        f = rng.uniform(1050, 1180) if i % 2 == 0 else rng.uniform(900, 990)
        place(out, _chk(rng, f, rng.uniform(0.022, 0.03)), ns(x), rng.uniform(0.65, 0.9))
        x += rng.uniform(0.052, 0.062)
    place(out, _churr(rng, 0.22, [(0, 420), (0.1, 470), (0.22, 400)]), ns(x + 0.01), 0.85)
    return _fade(out)


def raccoon_hurt(rng):
    """Hurt / select: 'hrrr-EEK!', a growl-churr that snaps into a squeal."""
    out = np.zeros(ns(0.4))
    place(out, _churr(rng, 0.13, [(0, 300), (0.13, 340)], rate=30.0, depth=0.9), 0, 0.7)
    dur = 0.24
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 900), (0.025, 1400), (0.1, 1300), (dur, 950)]) * _vib(t, 10.0, 0.4, onset=0.05)
    eek = formant_voice(n, f0, COON_FM, rng, amp=smoothstep(t / 0.004) * smoothstep((dur - t) / 0.1), source="pulse",
                        duty=0.3, rough=(48.0, 0.3), breath=0.3, nasal=[(1600, 300, 0.3)], jitter=0.02, drive=3.4,
                        maxf=10000)
    place(out, _pk(eek), ns(0.12))
    return _fade(out)


def raccoon_screech(rng):
    """KO: a snarl that rips up into a screech, then breaks into chitters as it falls."""
    dur = 1.05
    n = ns(dur)
    t = tvec(n)
    f0 = curve_exp(t, [(0, 260), (0.12, 380), (0.2, 1100), (0.45, 1250), (0.8, 900), (dur, 620)])
    f0 = f0 * _vib(t, 8.0, 0.5, onset=0.3, ramp=0.2)
    snarl = 1.0 - smoothstep((t - 0.14) / 0.08)
    fm = [(900 - 300 * snarl, 260, 1.0), (2000 - 700 * snarl, 380, 0.8), (3400, 500, 0.35)]
    amp = smoothstep(t / 0.01) * smoothstep((dur - t) / 0.2)
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.3, rough=(40.0, 0.35), sub=0.2, breath=0.35,
                      nasal=[(1600, 300, 0.35)], jitter=0.03, drive=4.2, maxf=10000)
    brk = smoothstep((t - 0.6) / 0.2) * (0.5 - 0.5 * np.cos(TWO_PI * np.cumsum(curve(t, [(0, 16), (dur, 22)])) / SR))
    growl = 0.3 * snarl * (0.5 + 0.5 * np.sin(TWO_PI * 38 * t))
    return _pk(y) * (1.0 - 0.7 * brk) * (1.0 - growl)


# ----------------------------------------------------------------------------- fox slip
def fox_slip(rng):
    """Two tiptoe taps, then a fast, thin 'fwip' as the fox slips past."""
    taps = []
    for f in (2600, 3100):
        n = ns(0.03)
        tt = tvec(n)
        taps.append(filt(rng.standard_normal(n), ("bp", f, 2.5)) * smoothstep(tt / 0.001) * np.exp(-tt / 0.006))
    fwip = whoosh(rng, 0.2, [(0, 700), (0.1, 3200), (0.2, 5200)], peak=0.35, bw=0.55)
    y = mix((pk(taps[0]), 0.0, 0.45), (pk(taps[1]), 0.045, 0.5), (pk(fwip), 0.07, 1.0), dur=0.3)
    return _fade(y, 0.03)


VOICES4 = {
    "fox_yip": (fox_yip, "Two hoarse fox barks, 'wow-WOW!'", "Fox attack/taunt"),
    "fox_yip_2": (fox_gekker, "Stuttering gekker chatter speeding into 'EKK'", "Fox hurt / select"),
    "fox_scream": (fox_scream, "Vixen scream: a long harsh cry that cracks and falls", "Fox knocked out"),
    "raccoon_chitter": (raccoon_chitter, "Quick 'chk-chk-chk' chitter into a pleased purr", "Raccoon attack/taunt"),
    "raccoon_chitter_2": (raccoon_hurt, "Growl-churr snapping into a squeal, 'hrrr-EEK!'", "Raccoon hurt / select"),
    "raccoon_screech": (raccoon_screech, "Snarl ripping into a screech that breaks into chitters", "Raccoon knocked out"),
}

# name: (fn, description, trigger, loop, suggested volume_db)
SFX6 = {
    "fox_slip": (fox_slip, "Two tiptoe taps and a thin fast 'fwip'", "Fox slips through (heavy dash)", False, -5),
}
