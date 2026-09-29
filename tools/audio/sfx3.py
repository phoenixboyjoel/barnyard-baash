"""Expansion 2 sound effects (2026-09-29): sheep, skunk, possum, dog, donkey and hedgehog moves, the
final-KO impact and the "Barnyard Happenings" party events. New module so every existing file stays
byte-identical. Loops follow the sfx2 rules: whole-cycle oscillators, circular filtering, periodic
modulation and events wrapped modulo the loop length."""
from __future__ import annotations

import numpy as np

from . import instruments as ins
from .dsp import (SR, TWO_PI, curve, curve_exp, filt, fftconv, midi_hz, modal, ns, place, pulse, res, room_ir,
                  saw, sat, shaped_noise, smooth_noise, smoothstep, stft_filter, tvec)
from .sfx import (_bloop, _rustle, _stick_slip, bell, burst, clicks, mix, nz, pk, poisson_times, record_scratch,
                  sweep_sine, whoosh)
from .sfx2 import periodic, pnoise
from .voices import _cluck, formant_voice


# ----------------------------------------------------------------------------- shared helpers
def _tail(x, sec=0.02):
    """Fade the last sec seconds so a decay cut short never ends on a step (a click)."""
    n = len(x)
    return x * smoothstep((n / SR - tvec(n)) / max(min(sec, 0.3 * n / SR), 1e-4))


def _sw(pts, dur, tau=None):
    return _tail(sweep_sine(pts, dur, tau))


def _bu(rng, dur, tau, *spec, attack=0.0005):
    return _tail(burst(rng, dur, tau, *spec, attack=attack))


def _md(sec, modes, rng):
    return _tail(modal(ns(sec), modes, rng))


def _bl(rng, f, dur=0.6, tau=0.35, bright=1.0):
    return _tail(bell(rng, f, dur, tau, bright))


def _blp(rng, f0, dur=0.03):
    return _tail(_bloop(rng, f0, dur), 0.008)


def _glide_whistle(rng, dur, fpts, vib=(7.0, 0.012), breath=0.3, level_pts=None):
    """Slide whistle: a near-sine plus breath noise that tracks the pitch."""
    n = ns(dur)
    t = tvec(n)
    f = curve_exp(t, fpts) * (1 + vib[1] * np.sin(TWO_PI * vib[0] * t))
    ph = TWO_PI * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.06 * np.sin(2 * ph)
    br = stft_filter(rng.standard_normal(n), lambda tc, fq: res(fq, np.interp(tc[:, 0], t, f)[:, None],
                                                                 0.25 * np.interp(tc[:, 0], t, f)[:, None]),
                     nfft=512, hop=128)
    amp = curve(t, level_pts) if level_pts else smoothstep(t / 0.012) * smoothstep((dur - t) / 0.05)
    return (tone + breath * pk(br)) * amp


def _boing(rng, dur, f_lo, f_hi, rise=0.03, wob=0.12, wob_hz=13.0, tau=0.15, twang=0.5, lp=2400):
    """Jaw-harp / spring boing: pitch springs up, wobbles, decays."""
    n = ns(dur)
    t = tvec(n)
    f = (f_lo + (f_hi - f_lo) * (1 - np.exp(-t / rise))) * (1 + wob * np.sin(TWO_PI * wob_hz * t) * np.exp(-t / (1.3 * tau)))
    y = np.sin(TWO_PI * np.cumsum(f) / SR) + twang * filt(pulse(f, n, 0.3), ("lp", lp, 2))
    return y * smoothstep(t / 0.003) * np.exp(-t / tau) * smoothstep((dur - t) / 0.03)


def _lp_sweep(n, pts, rng, order=4):
    """Noise through a low-pass whose cutoff follows pts [(t, Hz), ...] (geometric interpolation)."""
    ts, vs = zip(*pts)

    def g(tc, f):
        fc = np.exp(np.interp(tc[:, 0], ts, np.log(vs)))[:, None]
        return 1.0 / np.sqrt(1 + (f / fc) ** order)

    return shaped_noise(n, g, rng, nfft=512, hop=128)


def _verb(y, t60, seed, wet):
    ir = room_ir(t60, seed=seed)[:, 0]
    return y + wet * fftconv(y, ir)[:len(y)]


# ----------------------------------------------------------------------------- sheep
def _tine(rng, midi, dur, vel=1.0):
    """Music-box comb tine: clean fundamental, a tuned octave, a quick inharmonic 'tink'."""
    f = float(midi_hz(midi))
    n = ns(dur)
    t = tvec(n)
    tau = float(np.interp(midi, [60, 96], [1.3, 0.45]))
    y = modal(n, [(f, tau, 1.0), (f * 1.0013, tau * 0.8, 0.3), (f * 2.0, tau * 0.3, 0.2), (f * 5.93, 0.04, 0.12),
                  (f * 9.7, 0.015, 0.05)], rng)
    tk = filt(rng.standard_normal(ns(0.003)), ("hp", 3000, 2)) * np.linspace(1, 0, ns(0.003)) ** 2
    y[:len(tk)] += 0.05 * tk
    return y * smoothstep(t / 0.0008) * vel


def _pad(n, midis, rng):
    t = tvec(n)
    y = np.zeros(n)
    for m in midis:
        f = float(midi_hz(m))
        for d in (0.997, 1.003):
            vib = 1 + 0.002 * np.sin(TWO_PI * rng.uniform(4.0, 5.5) * t + rng.uniform(0, TWO_PI))
            ph = TWO_PI * np.cumsum(f * d * vib) / SR + rng.uniform(0, TWO_PI)
            y += np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
    return filt(y, ("lp", 1600, 2))


def lullaby(rng):
    """Original waltz phrase on a music box, G major: D6 | G6 . F#6 E6 D6 . | B5 over a soft G pad."""
    dur = 1.4
    e = 0.14  # eighth note
    n = ns(dur)
    t = tvec(n)
    mel = [(0, 86, 0.9), (1, 91, 1.0), (3, 90, 0.8), (4, 88, 0.72), (5, 86, 0.85), (7, 83, 0.95)]
    acc = [(1, 67, 0.45), (3, 71, 0.22), (3, 74, 0.2), (5, 71, 0.22), (5, 74, 0.2), (7, 67, 0.42), (7, 74, 0.25)]
    parts = [(_tine(rng, m, dur - s * e, v), s * e, 1.0) for s, m, v in mel + acc]
    pad = pk(_pad(n, (55, 59, 62, 67), rng)) * curve(t, [(0, 0.0), (0.35, 1.0), (1.0, 0.9), (dur, 0.0)])
    y = mix(*parts, (pad, 0, 0.13), dur=dur)
    return _verb(y, 1.1, 51, 0.22) * smoothstep((dur - t) / 0.3)


def snore(rng):
    """Snorty 'HHNNGK' inhale (soft-palate flutter), a beat, then a whistling 'fweee-zzz' exhale."""
    dur = 1.35
    m = ns(0.66)
    tm = tvec(m)
    env_in = (0.2 * smoothstep(tm / 0.008) + 0.8 * smoothstep(tm / 0.45)) * smoothstep((0.64 - tm) / 0.04)
    inhale = formant_voice(m, curve(tm, [(0, 80), (0.4, 92), (0.6, 110)]),
                           [(420, 150, 1.0), (950, 200, 0.55), (2300, 300, 0.12)], rng, amp=env_in, source="pulse",
                           duty=0.15, nasal=[(1000, 250, 0.6)], rough=(28.0, 0.85), sub=0.3, breath=0.8, jitter=0.03,
                           drive=2.5, maxf=5000)
    hnk = _bu(rng, 0.04, 0.01, ("bp", 700, 1.2))
    k = ns(0.62)
    tk = tvec(k)
    env_out = smoothstep(tk / 0.08) * smoothstep((0.62 - tk) / 0.3)
    fw = curve_exp(tk, [(0, 1350), (0.18, 1750), (0.62, 1250)]) * (1 + 0.01 * np.sin(TWO_PI * 6 * tk))
    whis = np.sin(TWO_PI * np.cumsum(fw) / SR) * env_out
    air = nz(rng, k, ("hp", 1200, 2), ("lp", 6000, 1)) * env_out
    zz = nz(rng, k, ("bp", 4500, 1.0)) * (0.5 + 0.5 * np.sin(TWO_PI * 115 * tk)) ** 2 * env_out
    return mix((pk(inhale), 0, 1.0), (pk(hnk), 0.6, 0.35), (whis, 0.72, 0.3), (pk(air), 0.72, 0.3),
               (pk(zz), 0.72, 0.22), dur=dur)


def wake_up(rng):
    """Startled 'HUH?!': a spring jolt and a two-step slide-whistle rise."""
    dur = 0.42
    jolt = _boing(rng, 0.3, 130, 430, rise=0.03, wob=0.12, wob_hz=14.0, tau=0.1, twang=0.5, lp=2200)
    wh = _glide_whistle(rng, dur, [(0, 520), (0.08, 820), (0.13, 760), (0.3, 1750), (dur, 1850)], vib=(9.0, 0.012),
                        level_pts=[(0, 0), (0.012, 0.9), (0.09, 1.0), (0.12, 0.35), (0.16, 0.9), (0.33, 1.0), (dur, 0)])
    return mix((jolt, 0, 0.7), (wh, 0, 0.8), dur=dur)


def wool_poof(rng):
    dur = 0.36
    n = ns(dur)
    t = tvec(n)
    puff = _lp_sweep(n, [(0, 3000), (0.05, 1400), (dur, 450)], rng) * curve(t, [(0, 0), (0.006, 1), (0.05, 0.6),
                                                                                  (dur, 0)]) ** 1.5
    whump = _sw([(0, 160), (0.08, 70)], 0.2, 0.05)
    ts = rng.uniform(0.0, 0.2, 10)
    tufts = clicks(rng, n, ts, rng.uniform(0.2, 1.0, 10), lo=400, hi=2500, dur=0.012)
    return mix((pk(puff), 0, 1.0), (whump, 0, 0.35), (pk(tufts), 0.01, 0.15), dur=dur)


# ----------------------------------------------------------------------------- skunk
def stink_spray(rng):
    """Valve pop, pressurised hiss, sputtering wet finish."""
    dur = 0.62
    n = ns(dur)
    t = tvec(n)
    hiss = nz(rng, n, ("hp", 1800, 2), ("peak", 4500, 5.0, 1.0), ("lp", 11000, 1))
    press = curve(t, [(0, 0), (0.004, 1.0), (0.3, 0.85), (0.45, 0.5), (dur, 0)])
    flutter = 1 + 0.25 * smooth_noise(n, 25, rng)
    pop = _bu(rng, 0.02, 0.004, ("bp", 1200, 0.8))
    ts = poisson_times(rng, lambda x: 40 + 110 * smoothstep((x - 0.25) / 0.25), dur - 0.04, 150)
    spits = [(_blp(rng, rng.uniform(700, 2200), rng.uniform(0.01, 0.025)), x, rng.uniform(0.1, 0.3)) for x in ts]
    rate = 30 + 10 * smooth_noise(n, 5, rng)
    gurgle = nz(rng, n, ("bp", 500, 1.5)) * (0.5 + 0.5 * np.sin(TWO_PI * np.cumsum(rate) / SR))
    gurgle *= curve(t, [(0, 0), (0.05, 0.3), (0.4, 0.6), (dur, 0)])
    return mix((pk(hiss) * press * flutter, 0, 0.8), (pk(pop), 0, 0.6), *spits, (pk(gurgle), 0, 0.2), dur=dur)


def fart(rng):
    """Brassy cartoon raspberry: a buzzy lip-reed tone with pitch wobble, sputtering out 'prrr-t-t-t'."""
    dur = 0.52
    n = ns(dur)
    t = tvec(n)
    wob = 2.2 * np.sin(TWO_PI * np.cumsum(9 + 3 * smooth_noise(n, 3, rng)) / SR) + 1.2 * smooth_noise(n, 14, rng)
    f0 = curve_exp(t, [(0, 150), (0.05, 118), (0.3, 100), (0.42, 85), (dur, 115)]) * 2.0 ** (wob / 12.0)
    fm = [(480, 160, 1.0), (1050, 220, 0.75), (2100, 320, 0.35), (3200, 450, 0.12)]
    ph = np.cumsum(curve(t, [(0, 18), (dur, 26)])) / SR
    sput = 1 - 0.8 * smoothstep((t - 0.36) / 0.06) * (0.5 - 0.5 * np.cos(TWO_PI * ph))
    amp = smoothstep(t / 0.006) * smoothstep((dur - t) / 0.05) * sput * curve(t, [(0, 1.0), (0.3, 0.9), (dur, 0.7)])
    return formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.12, rough=(31.0, 0.35), sub=0.25,
                         breath=0.15, jitter=0.03, shimmer=0.1, drive=3.5, maxf=7000)


def _cough(rng, f=330.0, dur=0.12, size=1.2):
    n = ns(dur + 0.03)
    t = tvec(n)
    f0 = f * curve(t, [(0, 1.15), (0.02, 1.0), (dur, 0.8), (dur + 0.03, 0.75)])
    fm = [(650 * size, 180, 1.0), (1400 * size, 250, 0.6), (2600 * size, 350, 0.3)]
    amp = smoothstep(t / 0.002) * np.exp(-t / (0.35 * dur)) * smoothstep((dur + 0.02 - t) / 0.03)
    kh = smoothstep(t / 0.001) * np.exp(-t / 0.02)
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.2, breath=1.0, breath_env=1.2 * kh + 0.5 * amp,
                      rough=(50.0, 0.3), jitter=0.04, drive=3.0, maxf=8000)
    return pk(y)


def cough(rng):
    out = np.zeros(ns(0.6))
    for t0, f, d, g in ((0.0, 340, 0.12, 1.0), (0.19, 320, 0.11, 0.8), (0.37, 300, 0.14, 0.65)):
        place(out, _cough(rng, f, d), ns(t0), g)
    return out


def _glug(f0, d):
    m = ns(d + 0.02)
    tt = tvec(m)
    f = curve_exp(tt, [(0, f0), (d, f0 * 1.9), (d + 0.02, f0 * 2.0)])
    ph = TWO_PI * np.cumsum(f) / SR
    return _tail((np.sin(ph) + 0.25 * np.sin(2 * ph)) * smoothstep(tt / 0.003) * np.exp(-tt / (0.45 * d)), 0.01)


def stink_loop(rng):  # seamless 2.0 s loop of thick bubbling gas
    T = 2.0
    n = ns(T)
    t = tvec(n)
    gas = pnoise(n, rng, ("hp", 600, 2), ("lp", 3500, 1)) * (0.55 + 0.45 * (0.5 + 0.5 * periodic(t, T, 3, 0.4)))
    rum = pnoise(n, rng, ("lp", 180, 2)) * (1 + 0.3 * periodic(t, T, 2, 1.0))
    out = np.zeros(n)
    for x in rng.uniform(0, T, 30):
        place(out, _glug(rng.uniform(120, 420), rng.uniform(0.04, 0.09)), ns(x), rng.uniform(0.35, 1.0), wrap=True)
    return 0.2 * pk(gas) + 0.35 * pk(rum) + pk(out)


# ----------------------------------------------------------------------------- possum
def play_dead(rng):
    """'Wooooo-BONK': slide whistle down, body thud, hollow bonk."""
    wh = _glide_whistle(rng, 0.46, [(0, 1700), (0.05, 1750), (0.46, 330)], vib=(7.0, 0.015))
    thud = mix((_sw([(0, 110), (0.12, 45)], 0.3, 0.07), 0, 1.0), (_bu(rng, 0.2, 0.04, ("lp", 350, 2)), 0, 0.7),
               (_bu(rng, 0.15, 0.03, ("hp", 2000, 1)), 0.003, 0.08))
    m = ns(0.22)
    tt = tvec(m)
    ph = TWO_PI * np.cumsum(curve_exp(tt, [(0, 640), (0.04, 340), (0.22, 320)])) / SR
    bonk = _tail((np.sin(ph) + 0.4 * np.sin(2.7 * ph) + 0.15 * np.sin(4.1 * ph)) * smoothstep(tt / 0.002) * np.exp(-tt / 0.07))
    return mix((wh, 0, 0.75), (sat(pk(thud) * 1.3, 1.5), 0.45, 1.0), (bonk, 0.452, 0.5), dur=0.72)


def surprise(rng):
    """Spring BOING with a bright major stab landing on it."""
    dur = 0.52
    boing = _boing(rng, dur, 140, 500, rise=0.035, wob=0.14, wob_hz=13.0, tau=0.16, twang=0.55)
    n = ns(0.32)
    t = tvec(n)
    blip = 1 + 0.06 * np.exp(-t / 0.01)
    stab = sum(saw(midi_hz(m) * blip * d, n, rng.random()) for m in (72, 76, 79, 84) for d in (1.0, 1.005))
    stab = filt(stab, ("hp", 200, 2), ("peak", 2500, 5.0, 1.0), ("lp", 8000, 2))
    stab = _tail(stab * smoothstep(t / 0.002) * np.exp(-t / 0.1))
    crack = _bu(rng, 0.02, 0.004, ("hp", 2000, 1))
    return mix((boing, 0, 0.85), (pk(stab), 0.05, 1.0), (pk(crack), 0.05, 0.35), (_bl(rng, midi_hz(96), 0.3, 0.08), 0.055, 0.3),
               dur=dur)


# ----------------------------------------------------------------------------- dog
def dig_dirt(rng):
    """Paws scrabbling ~14 strokes/s, dirt flung and pattering down."""
    dur = 0.62
    out = np.zeros(ns(dur))
    x = 0.0
    i = 0
    while x < dur - 0.08:
        m = ns(0.05)
        tt = tvec(m)
        sc = _tail(nz(rng, m, ("bp", rng.uniform(1300, 2800), 0.9)) * smoothstep(tt / 0.003) * np.exp(-tt / 0.014))
        paw = _sw([(0, 180), (0.02, 110)], 0.05, 0.012)
        place(out, pk(sc) + 0.35 * paw, ns(x), rng.uniform(0.55, 1.0) * (1.0 if i % 2 == 0 else 0.8))
        x += 1 / 14 + rng.uniform(-0.008, 0.008)
        i += 1
    ts = poisson_times(rng, lambda v: 300 * smoothstep((v - 0.08) / 0.1), dur - 0.02, 300)
    grit = clicks(rng, len(out), ts, rng.uniform(0.1, 0.7, len(ts)), tmpl_count=24, lo=1200, hi=6000, dur=0.005)
    clods = [(pk(_bu(rng, 0.04, 0.01, ("lp", 900, 2))), v, rng.uniform(0.15, 0.35)) for v in rng.uniform(0.12, dur - 0.05, 7)]
    fling = [(pk(whoosh(rng, 0.09, [(0, 900), (0.09, 2400)], peak=0.4, bw=0.9)), v + 0.02, 0.18) for v in (0.0, 0.14, 0.28, 0.42)]
    crumble = nz(rng, len(out), ("lp", 400, 2))
    return mix((out, 0, 1.0), (pk(grit), 0, 0.3), *clods, *fling, (pk(crumble), 0, 0.12), dur=dur)


def item_pop(rng):
    """'Ploop!' out of the ground, a rising whistle and a tiny sparkle at the top."""
    dur = 0.42
    m = ns(0.08)
    tt = tvec(m)
    ph = TWO_PI * np.cumsum(curve_exp(tt, [(0, 260), (0.03, 800), (0.08, 850)])) / SR
    ploop = _tail((np.sin(ph) + 0.3 * np.sin(2 * ph)) * smoothstep(tt / 0.001) * np.exp(-tt / 0.025))
    pop = _bu(rng, 0.01, 0.002, ("bp", 1500, 0.8))
    n = ns(0.3)
    t = tvec(n)
    ph2 = TWO_PI * np.cumsum(curve_exp(t, [(0, 900), (0.22, 2300), (0.3, 2400)]) * (1 + 0.01 * np.sin(TWO_PI * 11 * t))) / SR
    wh = (np.sin(ph2) + 0.05 * np.sin(2 * ph2)) * curve(t, [(0, 0), (0.02, 0.8), (0.2, 1.0), (0.3, 0)])
    dirt = [(pk(_bu(rng, 0.03, 0.008, ("lp", 1200, 2))), v, 0.2) for v in (0.005, 0.045)]
    return mix((ploop, 0, 1.0), (pk(pop), 0, 0.5), (wh, 0.06, 0.45), *dirt, (_bl(rng, midi_hz(100), 0.3, 0.08, 0.6), 0.28, 0.2),
               dur=dur)


# ----------------------------------------------------------------------------- donkey
def _hoof(rng, f=380.0):
    clok = _md(0.12, [(f, 0.03, 1.0), (f * 2.3, 0.018, 0.55), (f * 3.9, 0.01, 0.3), (f * 0.55, 0.04, 0.4)], rng)
    clok[:ns(0.002)] += pk(nz(rng, ns(0.002), ("hp", 2500, 2))) * 0.4
    return mix((clok, 0, 0.7), (_sw([(0, 100), (0.08, 42)], 0.25, 0.06), 0, 1.0),
               (_bu(rng, 0.15, 0.03, ("lp", 450, 2)), 0, 0.6), (_bu(rng, 0.08, 0.02, ("hp", 2200, 1)), 0.002, 0.12))


def hoof_plant(rng):
    """Clunk-CLUNK: two heavy hooves planted in dirt."""
    grit = _rustle(rng, 0.2, lambda x: 1500 * np.exp(-x / 0.05), 1500, lo=1500)
    y = mix((pk(_hoof(rng, 400)), 0, 0.8), (pk(_hoof(rng, 355)), 0.085, 1.0), (pk(grit), 0.09, 0.2), dur=0.36)
    return sat(pk(y) * 1.3, 1.6)


def _whack(rng, weight=1.0):
    slap = _bu(rng, 0.08, 0.012, ("bp", 1600, 0.8))
    crack = _bu(rng, 0.006, 0.0012, ("hp", 3500, 2))
    body = _sw([(0, 170), (0.05, 70)], 0.22, 0.045 * weight)
    knock = _md(0.1, [(520, 0.03, 1.0), (1250, 0.02, 0.5)], rng)  # hard hoof keratin
    y = mix((pk(slap), 0, 1.0), (pk(crack), 0, 0.5), (body, 0, 0.9 * weight), (knock, 0, 0.35))
    return sat(pk(y) * 1.6, 2.5)


def buck_kick(rng):
    """WHACK-WHACK: both back hooves connect a beat apart."""
    boom = _sw([(0, 90), (0.15, 40)], 0.28, 0.07)
    return mix((_whack(rng, 0.8), 0, 0.8), (_whack(rng, 1.2), 0.075, 1.0), (boom, 0.075, 0.5), dur=0.36)


# ----------------------------------------------------------------------------- hedgehog
def spin_roll(rng):
    """Spiky ball: spine ticks on every third of a turn, rolling rumble, whoosh; spins up."""
    dur = 0.8
    n = ns(dur)
    t = tvec(n)
    rot = np.cumsum(curve(t, [(0, 12), (0.5, 20), (dur, 22)])) / SR
    fire = np.nonzero(np.diff(np.floor(3 * rot)) > 0)[0] / SR
    tk = clicks(rng, n, fire, rng.uniform(0.3, 1.0, len(fire)), tmpl_count=16, lo=2500, hi=10000, dur=0.004)
    rum = nz(rng, n, ("lp", 250, 2)) * (0.7 + 0.3 * np.sin(TWO_PI * rot))
    grit = nz(rng, n, ("bp", 1200, 0.8)) * (0.5 + 0.5 * np.sin(TWO_PI * rot)) ** 4
    w = whoosh(rng, dur, [(0, 500), (0.35, 1800), (dur, 1000)], bw=0.9, level_pts=[(0, 0.3), (0.3, 1.0), (dur, 0.2)])
    whirr = np.sin(TWO_PI * np.cumsum(curve(t, [(0, 12), (0.5, 20), (dur, 22)]) * 30.0) / SR)  # 360 -> 660 Hz
    env = smoothstep(t / 0.005) * curve(t, [(0, 0.6), (0.05, 1.0), (0.6, 1.0), (dur, 0)])
    return (0.7 * pk(rum) + 0.6 * pk(grit) + 0.8 * pk(tk) + 0.45 * pk(w) + 0.1 * whirr) * env


def spike_poke(rng):
    """Sharp 'tink' then a small 'boing'."""
    tink = _md(0.15, [(3400, 0.035, 1.0), (3400 * 2.4, 0.015, 0.5), (3400 * 4.1, 0.008, 0.25), (1800, 0.02, 0.3)], rng)
    tink[:ns(0.0015)] += pk(nz(rng, ns(0.0015), ("hp", 4000, 2))) * 0.5
    boing = _boing(rng, 0.23, 240, 600, rise=0.02, wob=0.15, wob_hz=17.0, tau=0.07, twang=0.5, lp=2500)
    return mix((tink, 0, 1.0), (boing, 0.025, 0.7), dur=0.26)


# ----------------------------------------------------------------------------- final KO
def final_ko(rng):
    """Match-winning KO: huge boom, blast, slow-motion falling whoosh and groan, long reverb tail."""
    dur = 1.6
    n = ns(dur)
    t = tvec(n)
    boom = sat(_sw([(0, 58), (0.5, 26), (dur, 24)], dur, 0.45) * 1.7, 2.0)
    blast = _lp_sweep(n, [(0, 7000), (0.5, 400), (dur, 150)], rng) * smoothstep(t / 0.002) * np.exp(-t / 0.35)
    crunch = sat(pk(_bu(rng, 0.3, 0.07, ("bp", 650, 0.7))) * 3, 3.0)
    crack = _bu(rng, 0.05, 0.008, ("hp", 1500, 1))
    w = whoosh(rng, 1.2, [(0, 3500), (1.2, 180)], bw=0.9, level_pts=[(0, 0.2), (0.12, 1.0), (1.2, 0)])
    m = ns(1.1)
    tt = tvec(m)
    groan = filt(saw(curve_exp(tt, [(0, 200), (1.1, 45)]), m), ("lp", 900, 2)) * curve(tt, [(0, 0), (0.05, 1), (1.1, 0)])
    dry = mix((boom, 0, 0.8), (pk(blast), 0, 1.0), (crunch, 0, 0.6), (pk(crack), 0, 0.5), (pk(w), 0.02, 0.5),
              (pk(groan), 0.02, 0.18), dur=dur)
    return _verb(dry, 2.4, 41, 0.4) * smoothstep((dur - t) / 0.4)


# ----------------------------------------------------------------------------- Barnyard Happenings
def _boot(rng):
    th = sat(_sw([(0, 95), (0.2, 36)], 0.6, 0.13) * 1.5, 1.5)
    sole = _bu(rng, 0.12, 0.025, ("bp", 500, 1.0))
    boom = _bu(rng, 0.5, 0.15, ("lp", 150, 2))
    grit = _bu(rng, 0.2, 0.05, ("hp", 1800, 1), ("lp", 7000, 1))
    return mix((th, 0, 1.0), (pk(sole), 0, 0.7), (pk(boom), 0, 0.5), (pk(grit), 0.004, 0.06), dur=0.6)


def _buckles(rng):
    out = np.zeros(ns(0.3))
    for x in (0.0, 0.03, 0.075):
        f = rng.uniform(2600, 4200)
        p = _md(0.2, [(f, 0.06, 1.0), (f * 1.52, 0.04, 0.5), (f * 2.63, 0.025, 0.3)], rng)
        place(out, p, ns(x + rng.uniform(0, 0.01)), rng.uniform(0.4, 1.0))
    return out


def _creak(rng, dur=0.22):
    y = _stick_slip(rng, dur, [(0, 60), (dur * 0.5, 140), (dur, 90)], [(520, 3, 1.0), (1250, 4, 0.6), (2100, 5, 0.3)])
    return pk(y) * curve(tvec(len(y)), [(0, 0), (0.03, 1), (dur * 0.7, 0.8), (dur, 0)])


def farmer_steps(rng):
    """Three giant boot stomps approaching: duller and quieter far away, buckle jingle, leather creak."""
    dur = 1.4
    out = np.zeros(ns(dur))
    for t0, g, lp in ((0.0, 0.42, 1800), (0.47, 0.68, 4500), (0.94, 1.0, 0)):
        step = mix((_boot(rng), 0, 1.0), (_buckles(rng), 0.01, 0.18), (_creak(rng), 0.16, 0.18), dur=0.6)
        if lp:
            step = filt(step, ("lp", lp, 1))
        place(out, step, ns(t0), g)
    t = tvec(len(out))
    return _verb(out, 0.9, 61, 0.18) * smoothstep((dur - t) / 0.25)


def freeze_sting(rng):
    """Record scratch, then one tense low stab (diminished C cluster, brassy strings + timpani)."""
    dur = 0.8
    scr = record_scratch(rng)[:ns(0.2)]  # cut where the scratch rate crosses zero, so it ends in silence
    m = ns(0.56)
    t = tvec(m)
    y = sum(saw(midi_hz(k) * d, m, rng.random()) for k in (36, 48, 51, 54) for d in (0.996, 1.0, 1.004))
    bright = pk(filt(y, ("hp", 60, 2), ("peak", 900, 5.0, 1.0), ("lp", 4500, 2)))
    dark = pk(filt(y, ("hp", 60, 2), ("lp", 700, 2)))
    xf = np.exp(-t / 0.06)
    env = smoothstep(t / 0.004) * (0.35 + 0.65 * np.exp(-t / 0.12)) * smoothstep((0.56 - t) / 0.25)
    stab = sat(pk((bright * xf + 0.8 * dark * (1 - xf)) * env) * 1.5, 1.5)
    timp = mix((_sw([(0, 105), (0.05, 88), (0.5, 85)], 0.5, 0.2), 0, 1.0),
               (_bu(rng, 0.05, 0.01, ("lp", 1500, 2)), 0, 0.3))
    out = mix((pk(scr), 0, 1.0), (stab, 0.21, 0.85), (pk(timp), 0.21, 0.6), dur=dur)
    return _verb(out, 1.0, 62, 0.2) * smoothstep((dur - tvec(len(out))) / 0.15)


def farmer_hey(rng):
    """Gruff cartoon 'HEY!' (formant synthesis, lower and rougher than MC Hayseed) in a small barn."""
    dur = 0.5
    n = ns(dur)
    t = tvec(n)
    f0 = curve(t, [(0, 125), (0.05, 128), (0.13, 195), (0.24, 180), (dur, 118)]) * (1 + 0.012 * np.sin(TWO_PI * 5.5 * t))
    k = smoothstep((t - 0.1) / 0.25)  # "eh" gliding into "ee"
    fm = [(620 - 250 * k, 100, 1.0), (1750 + 450 * k, 130, 0.55), (2550 + 250 * k, 180, 0.3), (3400, 260, 0.1)]
    amp = smoothstep((t - 0.04) / 0.015) * smoothstep((dur - t) / 0.16)
    h_env = smoothstep(t / 0.02) * (1 - smoothstep((t - 0.04) / 0.03))
    y = formant_voice(n, f0, fm, rng, amp=amp, breath=1.0, breath_env=0.7 * h_env + 0.12 * amp, sub=0.3,
                      rough=(36.0, 0.25), drive=4.0, maxf=8500, jitter=0.012)
    out = mix((y, 0, 1.0), dur=0.62)
    return _verb(out, 0.7, 63, 0.15)


def sack_grab(rng):
    """Whoosh down, burlap 'fwump', rope cinch, yanked up."""
    down = whoosh(rng, 0.22, [(0, 2600), (0.22, 500)], bw=0.9, level_pts=[(0, 0), (0.004, 0.35), (0.13, 1.0), (0.22, 0)])
    fwump = mix((_sw([(0, 130), (0.08, 60)], 0.25, 0.06), 0, 1.0), (_bu(rng, 0.15, 0.035, ("lp", 700, 2)), 0, 0.8),
                (_rustle(rng, 0.2, lambda x: 1800 * np.exp(-x / 0.05), 1800, lo=1500), 0, 0.35))
    cinch = _stick_slip(rng, 0.13, [(0, 90), (0.13, 260)], [(900, 3, 1.0), (2000, 4, 0.6), (3500, 5, 0.3)])
    cinch = pk(cinch) * curve(tvec(len(cinch)), [(0, 0), (0.01, 1), (0.11, 1), (0.13, 0)])
    up = whoosh(rng, 0.3, [(0, 500), (0.3, 3200)], peak=0.7, bw=0.9)
    rus = _rustle(rng, 0.3, lambda x: 900 * np.ones_like(x), 900, lo=1500)
    return mix((pk(down), 0, 0.7), (sat(pk(fwump) * 1.2, 1.4), 0.2, 1.0), (cinch, 0.33, 0.7), (pk(up), 0.4, 0.8),
               (pk(rus), 0.4, 0.2), dur=0.7)


def all_clear(rng):
    """Relieved 'ding-ding' V to I on banjo (D6, then G6 over B5) with a soft whistle."""
    dur = 0.62
    d1 = ins.banjo_pluck(86, rng, 0.5)
    d2 = ins.banjo_pluck(91, rng, 0.48) + 0.6 * ins.banjo_pluck(83, rng, 0.48)
    n = ns(0.42)
    t = tvec(n)
    semis = 91 - 3.0 * (1 - smoothstep(t / 0.05)) + 0.12 * smoothstep((t - 0.1) / 0.1) * np.sin(TWO_PI * 5.5 * t)
    ph = TWO_PI * np.cumsum(midi_hz(semis)) / SR
    wh = (np.sin(ph) + 0.03 * np.sin(2 * ph)) * smoothstep(t / 0.03) * smoothstep((0.42 - t) / 0.15)
    y = mix((d1, 0, 0.9), (d2, 0.14, 1.0), (wh, 0.15, 0.35), (_bl(rng, midi_hz(98), 0.4, 0.12), 0.15, 0.1), dur=dur)
    return sat(pk(y) * 1.8, 1.8)


def dinner_bell(rng):
    """Triangle dinner bell: the beater rattles round the inside ~15 strikes/s, then it rings."""
    dur = 1.2
    n = ns(dur)
    t = tvec(n)
    f0 = 1180.0
    ratios = (1.0, 2.71, 3.18, 4.92, 5.53, 7.07, 8.13, 9.41, 11.2, 13.3)
    taus = (1.6, 1.3, 1.2, 1.0, 0.9, 0.75, 0.65, 0.55, 0.45, 0.35)
    sides = ((1.0, 0.7, 0.5, 0.55, 0.4, 0.45, 0.3, 0.3, 0.2, 0.15), (0.6, 0.9, 0.3, 0.7, 0.55, 0.3, 0.45, 0.2, 0.3, 0.1))
    irs = [modal(n, [(f0 * r, ta, a) for r, ta, a in zip(ratios, taus, w)], rng) * smoothstep(t / 0.0004)
           for w in sides]
    trains = [np.zeros(n), np.zeros(n)]
    times, amps = [], []
    x = 0.0
    for i in range(10):
        a = 1.0 if i == 0 else rng.uniform(0.55, 0.9)
        trains[i % 2][ns(x)] += a
        times.append(x)
        amps.append(a)
        x += 0.064 + rng.uniform(-0.008, 0.008)
    y = fftconv(trains[0], irs[0]) + fftconv(trains[1], irs[1])
    ticks = clicks(rng, n, times, amps, lo=3000, hi=12000, dur=0.002)
    return (pk(y) + 0.15 * pk(ticks)) * smoothstep((dur - t) / 0.35)


def shuffle(rng):
    """Swirling whoosh and a sparkly pentatonic glissando up and back down."""
    dur = 0.8
    n = ns(dur)
    t = tvec(n)

    def g(tc, f):
        tt = tc[:, 0]
        fc = ((900 + 1800 * smoothstep(tt / 0.5)) * 2 ** (0.9 * np.sin(TWO_PI * 6.0 * tt)))[:, None]
        return res(f, fc, 0.6 * fc)

    sw = shaped_noise(n, g, rng, nfft=512, hop=128) * curve(t, [(0, 0), (0.005, 0.45), (0.3, 1.0), (0.6, 0.8), (dur, 0)])
    scale = [79, 81, 83, 86, 88, 91, 93, 95, 98, 100, 103, 105]
    seq = scale + scale[-2::-1][:6]
    parts = [(_bl(rng, midi_hz(m), 0.3, 0.07, 0.6), 0.02 + 0.033 * i, 0.3) for i, m in enumerate(seq)]
    shim = nz(rng, n, ("hp", 7000, 2)) * curve(t, [(0, 0), (0.1, 0.5), (0.6, 0.4), (dur, 0)]) * (0.5 + 0.5 * np.sin(TWO_PI * 16 * t))
    return mix((pk(sw), 0, 0.8), *parts, (pk(shim), 0, 0.08), dur=dur)


def _buzz(n, fpts, rng):
    t = tvec(n)
    f = curve_exp(t, fpts)
    return pk(filt(saw(f, n, rng.random()), ("lp", 1000, 2)) + 0.5 * np.sin(TWO_PI * np.cumsum(f) / SR))


def lights_out(rng):
    """Big breaker CLUNK, then the mains hum and a whine spin down."""
    dur = 0.72
    clunk = mix((_md(0.25, [(190, 0.06, 1.0), (430, 0.04, 0.7), (960, 0.025, 0.5), (2300, 0.01, 0.3)], rng), 0, 1.0),
                (_bu(rng, 0.03, 0.005, ("hp", 1500, 1)), 0, 0.5), (_sw([(0, 90), (0.06, 50)], 0.2, 0.05), 0, 0.8))
    n = ns(0.65)
    t = tvec(n)
    whine = np.sin(TWO_PI * np.cumsum(curve_exp(t, [(0, 1800), (0.6, 250)])) / SR)
    env = smoothstep(t / 0.004) * curve(t, [(0, 1.0), (0.1, 0.8), (0.65, 0)]) ** 1.3
    pd = (0.8 * _buzz(n, [(0, 120), (0.6, 28)], rng) + 0.18 * whine) * env
    return mix((sat(pk(clunk) * 1.3, 1.5), 0, 1.0), (pd, 0.01, 0.8), dur=dur)


def lights_on(rng):
    """Switch click, the hum and whine spin up, two little starter ticks."""
    dur = 0.5
    click = mix((modal(ns(0.1), [(1400, 0.015, 1.0), (3100, 0.01, 0.6), (620, 0.02, 0.4)], rng), 0, 1.0),
                (_bu(rng, 0.01, 0.002, ("hp", 2500, 1)), 0, 0.6))
    n = ns(0.47)
    t = tvec(n)
    whine = np.sin(TWO_PI * np.cumsum(curve_exp(t, [(0, 300), (0.3, 2200), (0.47, 2300)])) / SR)
    env = smoothstep(t / 0.12) * smoothstep((0.47 - t) / 0.12)
    hum = (0.8 * _buzz(n, [(0, 35), (0.3, 120), (0.47, 120)], rng) + 0.15 * whine) * env
    tink = modal(ns(0.05), [(3800, 0.008, 1.0), (5900, 0.005, 0.5)], rng)
    return mix((pk(click), 0, 1.0), (hum, 0.02, 0.55), (tink, 0.14, 0.2), (tink, 0.21, 0.15), dur=dur)


def cow_whistle(rng):
    """Falling-bomb slide whistle, high to low, getting louder as it arrives."""
    return _glide_whistle(rng, 1.0, [(0, 2400), (0.1, 2300), (1.0, 650)], vib=(6.0, 0.006), breath=0.2,
                          level_pts=[(0, 0), (0.01, 0.45), (0.7, 0.9), (0.93, 1.0), (1.0, 0)])


def cow_impact(rng):
    """Heavy comic body slam: thud, squashy 'flomp', rubbery 'bwomp', a little dust."""
    dur = 0.6
    thud = sat(_sw([(0, 95), (0.15, 36)], 0.5, 0.12) * 1.6, 1.8)
    body = _bu(rng, 0.3, 0.06, ("lp", 350, 2))
    slap = _bu(rng, 0.06, 0.012, ("bp", 1400, 0.8))
    n = ns(0.3)
    t = tvec(n)
    flomp = stft_filter(rng.standard_normal(n), lambda tc, f: res(f, np.interp(tc[:, 0], [0, 0.15, 0.3], [900, 280, 220])[:, None], 220),
                        nfft=512, hop=128)
    flomp *= (0.6 + 0.4 * np.sin(TWO_PI * 26 * t)) * smoothstep(t / 0.004) * np.exp(-t / 0.08)
    flomp = _tail(flomp)
    fb = curve_exp(t, [(0, 230), (0.12, 95), (0.3, 90)]) * (1 + 0.05 * np.sin(TWO_PI * 14 * t))
    bwomp = _tail(np.sin(TWO_PI * np.cumsum(fb) / SR) * np.exp(-t / 0.09) * smoothstep(t / 0.003))
    ts = poisson_times(rng, lambda x: 250 * np.exp(-x / 0.12), 0.45, 250)
    debris = clicks(rng, ns(dur), 0.03 + ts, rng.uniform(0.1, 0.6, len(ts)), lo=1500, hi=7000, dur=0.004)
    dust = _bu(rng, 0.5, 0.15, ("hp", 2500, 1), ("lp", 8000, 1), attack=0.02)
    y = mix((thud, 0, 1.0), (pk(body), 0, 0.7), (pk(slap), 0, 0.5), (pk(flomp), 0.005, 0.85), (bwomp, 0.005, 0.6),
            (pk(debris), 0, 0.15), (pk(dust), 0.02, 0.07), dur=dur)
    return sat(pk(y) * 1.2, 1.4)


def _brass(rng, midi, dur):
    """Brassy synth note: detuned saws, a lip scoop into the pitch, filter bright on the attack."""
    n = ns(dur + 0.08)
    t = tvec(n)
    semis = midi - 0.8 * np.exp(-t / 0.025) + 0.12 * smoothstep((t - 0.2) / 0.15) * np.sin(TWO_PI * 5.5 * t)
    f = midi_hz(semis)
    y = sum(saw(f * d, n, rng.random()) for d in (0.997, 1.0, 1.003))
    bright = pk(filt(y, ("hp", 150, 2), ("peak", 1200, 6.0, 1.0), ("peak", 2800, 4.0, 1.5), ("lp", 6000, 2)))
    dark = pk(filt(y, ("hp", 150, 2), ("lp", 1100, 2)))
    y = bright * (0.55 + 0.45 * np.exp(-t / 0.08)) + 0.5 * dark
    env = smoothstep(t / 0.008) * (0.8 + 0.2 * np.exp(-t / 0.05)) * smoothstep((dur + 0.06 - t) / 0.08)
    return sat(y * env * 1.2, 1.5)


def hay_king(rng):
    """Ta-ta-ta-TAAA in G: brass triplet G4 B4 D5 into a G major chord, banjo strum, kick and cymbal."""
    dur = 1.2
    big = 0.28
    parts = [(_brass(rng, m, 0.08), 0.09 * i, 1.0) for i, m in enumerate((67, 71, 74))]
    parts += [(_brass(rng, m, 0.62), big, g) for m, g in ((79, 1.0), (74, 0.55), (71, 0.5), (67, 0.55))]
    parts += [(_tail(ins.banjo_pluck(m, rng, 0.3), 0.06), 0.09 * i, 0.5) for i, m in enumerate((67, 71, 74))]
    parts += [(ins.banjo_pluck(m, rng, 0.9), big + 0.012 * i, 0.55) for i, m in enumerate((67, 71, 74, 79, 83))]
    parts += [(ins.bass_note(43, 0.7, 1.0, rng=rng), big, 0.9), (_tail(ins.kick(rng, 1.0, "punch"), 0.08), big, 0.8),
              (_tail(ins.cymbal(rng, 1.0, 0.9), 0.05), big, 0.25)]
    y = mix(*parts, dur=dur)
    t = tvec(len(y))
    return _verb(y, 1.0, 64, 0.15) * smoothstep((dur - t) / 0.25)


def chicken_curse(rng):
    """Magic zap, a wobbling 'bwoing', then POOF with a few sparkles."""
    dur = 0.8
    n = ns(0.14)
    t = tvec(n)
    fz = curve_exp(t, [(0, 3200), (0.14, 700)])
    zap = np.sin(TWO_PI * np.cumsum(fz) / SR + 2.5 * np.sin(TWO_PI * np.cumsum(0.5 * fz) / SR))
    zap *= (0.6 + 0.4 * np.sin(TWO_PI * 70 * t)) * smoothstep(t / 0.002) * smoothstep((0.14 - t) / 0.03)
    crackle = clicks(rng, n, rng.uniform(0, 0.12, 40), rng.uniform(0.2, 1.0, 40), lo=3000, hi=11000, dur=0.002)
    bwoing = _boing(rng, 0.42, 160, 520, rise=0.05, wob=0.22, wob_hz=9.0, tau=0.2, twang=0.6)
    m = ns(0.35)
    tm = tvec(m)
    poof = _tail(_lp_sweep(m, [(0, 5000), (0.35, 500)], rng) * smoothstep(tm / 0.004) * np.exp(-tm / 0.09))
    thump = _sw([(0, 140), (0.06, 70)], 0.15, 0.04)
    sparkles = [(_bl(rng, midi_hz(k), 0.25, 0.06, 0.6), 0.48 + 0.04 * i, 0.15) for i, k in enumerate((96, 100, 103))]
    return mix((zap, 0, 0.7), (pk(crackle), 0, 0.3), (bwoing, 0.08, 0.8), (pk(poof), 0.45, 1.0), (thump, 0.45, 0.5),
               *sparkles, dur=dur)


def flood_rush(rng):
    """Water rushes in (a darkening noise swell with spray and glugs), then sloshes and settles."""
    dur = 1.5
    n = ns(dur)
    t = tvec(n)
    level = curve(t, [(0, 0), (0.004, 0.35), (0.35, 1.0), (0.7, 0.85), (1.0, 0.4), (dur, 0)])
    body = _lp_sweep(n, [(0, 2800), (0.35, 1500), (0.9, 700), (dur, 450)], rng) * (1 + 0.25 * smooth_noise(n, 9, rng))
    spray = nz(rng, n, ("bp", 3500, 0.7)) * curve(t, [(0, 0.6), (0.3, 1.0), (0.7, 0.3), (dur, 0.0)])
    rum = nz(rng, n, ("lp", 120, 2))
    slosh = 1 + 0.3 * np.sin(TWO_PI * 2.2 * t) * smoothstep((t - 0.7) / 0.3)
    y = (pk(body) + 0.3 * pk(spray) + 0.5 * pk(rum)) * level * slosh
    ts = poisson_times(rng, lambda x: 40 * smoothstep((x - 0.3) / 0.3) * np.exp(-np.maximum(x - 0.9, 0) / 0.3), dur - 0.1, 40)
    glugs = [(_blp(rng, rng.uniform(250, 900), rng.uniform(0.02, 0.05)), x, rng.uniform(0.15, 0.4)) for x in ts]
    return mix((y, 0, 1.0), *glugs, dur=dur) * smoothstep((dur - t) / 0.3)


def stampede_loop(rng):  # seamless 2.0 s loop
    """Dozens of tiny chicken feet pattering, dirt taps and a bed of clucky chatter."""
    T = 2.0
    n = ns(T)
    t = tvec(n)
    ts = poisson_times(rng, lambda x: 110 * (0.8 + 0.2 * periodic(x, T, 3, 0.5)), T, 140)
    tmpl = []
    for _ in range(16):
        f = rng.uniform(1800, 3500)
        tap = modal(ns(0.03), [(f, 0.005, 1.0), (f * 1.9, 0.003, 0.4)], rng)
        tap[:ns(0.001)] += pk(nz(rng, ns(0.001), ("hp", 2500, 2))) * 0.3
        tmpl.append(pk(tap))
    feet = np.zeros(n)
    dirt = np.zeros(n)
    for i, x in enumerate(ts):
        place(feet, tmpl[i % 16], ns(x), rng.uniform(0.2, 1.0), wrap=True)
        if i % 2 == 0:
            place(dirt, _bu(rng, 0.03, 0.006, ("lp", 800, 2)), ns(x), rng.uniform(0.2, 0.8), wrap=True)
    chat = np.zeros(n)
    for x in rng.uniform(0, T, 22):
        c = _cluck(rng, rng.uniform(460, 780), rng.uniform(0.035, 0.055), rng.uniform(0.7, 0.85))
        place(chat, pk(c), ns(x), rng.uniform(0.25, 0.7), wrap=True)
    bed = pnoise(n, rng, ("bp", 2500, 0.8)) * (0.8 + 0.2 * periodic(t, T, 4, 1.1))
    return 0.8 * pk(feet) + 0.35 * pk(dirt) + 0.55 * pk(chat) + 0.05 * pk(bed)


# name: (fn, description, trigger, loop, suggested volume_db)
SFX3 = {
    "lullaby": (lullaby, "Music-box waltz phrase over a soft pad (original tune)", "Sheep sleep attack", False, -6),
    "snore": (snore, "Snorty inhale, whistling 'fweee-zzz' exhale", "Sleeping fighter (one cycle)", False, -8),
    "wake_up": (wake_up, "Spring jolt and a 'huh?!' slide-whistle rise", "Fighter wakes up", False, -6),
    "wool_poof": (wool_poof, "Soft fluffy poof", "Wool puff / sheep cushion hit", False, -8),
    "stink_spray": (stink_spray, "Pressurised wet hiss burst with sputter", "Skunk spray attack", False, -5),
    "fart": (fart, "Brassy cartoon raspberry with pitch wobble", "Skunk rocket jump", False, -4),
    "cough": (cough, "Three small animal coughs", "Fighter caught in stink", False, -6),
    "stink_loop": (stink_loop, "Thick bubbling gas (loop)", "Stink cloud active", True, -12),
    "play_dead": (play_dead, "Slide whistle down into a thud-bonk", "Possum plays dead", False, -5),
    "surprise": (surprise, "Spring BOING with a bright major stab", "Possum counterattack", False, -4),
    "dig_dirt": (dig_dirt, "Rapid paw scratching with flung dirt", "Dog digging", False, -8),
    "item_pop": (item_pop, "'Ploop!' pop-out with a rising whistle", "Dug-up item pops out", False, -6),
    "hoof_plant": (hoof_plant, "Heavy clunk-CLUNK on dirt", "Donkey plants hooves (buck wind-up)", False, -4),
    "buck_kick": (buck_kick, "Double heavy whack", "Donkey buck kick connects", False, -3),
    "spin_roll": (spin_roll, "Spiky rolling rumble with whoosh, spinning up", "Hedgehog spin-ball roll", False, -6),
    "spike_poke": (spike_poke, "Sharp tink-boing", "Hedgehog spikes poke", False, -6),
    "final_ko": (final_ko, "Huge boom, falling whoosh, long reverb tail", "Match-winning KO (slow motion)", False, 0),
    "farmer_steps": (farmer_steps, "Three giant approaching boot stomps with buckle jingle", "Farmer approaches (Happening)",
                     False, -3),
    "freeze_sting": (freeze_sting, "Record scratch into a tense low stab", "Farmer shouts FREEZE", False, -3),
    "farmer_hey": (farmer_hey, "Gruff cartoon 'HEY!' shout", "Farmer spots someone moving", False, -4),
    "sack_grab": (sack_grab, "Whoosh down, burlap fwump, cinch, yank up", "Farmer bags a fighter", False, -5),
    "all_clear": (all_clear, "Relieved banjo ding-ding with a soft whistle", "Happening ends safely", False, -5),
    "dinner_bell": (dinner_bell, "Rattling triangle dinner bell with ring-out", "Dinner bell Happening", False, -5),
    "shuffle": (shuffle, "Magic swirl with a sparkly glissando", "Everyone swaps places", False, -5),
    "lights_out": (lights_out, "Breaker CLUNK and a power-down hum", "Lights go out", False, -4),
    "lights_on": (lights_on, "Switch click and a rising hum", "Lights come back on", False, -6),
    "cow_whistle": (cow_whistle, "Falling-bomb slide whistle", "Cow falls from the sky", False, -5),
    "cow_impact": (cow_impact, "Heavy body slam with a squashy flomp and dust", "Falling cow lands", False, -3),
    "hay_king": (hay_king, "Ta-ta-ta-TAAA brass and banjo fanfare in G", "Hay King crowned", False, -4),
    "chicken_curse": (chicken_curse, "Magic zap and bwoing into a poof", "Fighter turned into a chicken", False, -5),
    "flood_rush": (flood_rush, "Water rushing in, then settling", "Flood Happening starts", False, -4),
    "stampede_loop": (stampede_loop, "Tiny chicken feet pattering and clucky chatter (loop)", "Chicken stampede active",
                      True, -8),
}
