"""Sound effects and jingles. Each generator takes a numpy Generator and returns a mono float array.
Loopable effects are built on exactly periodic signals (whole-cycle oscillators, circular filtering,
events wrapped modulo the loop), so they need no crossfade."""
from __future__ import annotations

import numpy as np

from . import instruments as ins
from .dsp import (SR, TWO_PI, curve, curve_exp, env_ad, filt, fftconv, midi_hz, modal, ns, place, pulse, res,
                  room_ir, saw, sat, shaped_noise, sine, smooth_noise, smoothstep, stft_filter, tri, tvec,
                  read_at, echo_ir)
from .voices import formant_voice, VOWELS


# ----------------------------------------------------------------------------- helpers
def nz(rng, n, *spec):
    x = rng.standard_normal(n)
    return filt(x, *spec) if spec else x


def burst(rng, dur, tau, *spec, attack=0.0005):
    n = ns(dur)
    t = tvec(n)
    return nz(rng, n, *spec) * np.exp(-t / tau) * smoothstep(t / max(attack, 1e-5))


def sweep_sine(pts, dur, tau=None, exp_curve=True):
    n = ns(dur)
    t = tvec(n)
    f = curve_exp(t, pts) if exp_curve else curve(t, pts)
    y = np.sin(TWO_PI * np.cumsum(f) / SR)
    if tau:
        y *= np.exp(-t / tau)
    return y


def whoosh(rng, dur, fpts, peak=0.4, bw=0.8, level_pts=None):
    n = ns(dur)
    ts, vs = zip(*fpts)

    def g(t, f):
        fc = np.exp(np.interp(t, ts, np.log(vs)))
        return res(f, fc, fc * bw)

    y = shaped_noise(n, g, rng, nfft=512, hop=128)
    t = tvec(n)
    if level_pts is None:
        a = np.where(t < peak * dur, np.sin(0.5 * np.pi * t / (peak * dur)),
                     np.cos(0.5 * np.pi * (t - peak * dur) / ((1 - peak) * dur)) ** 2)
    else:
        a = curve(t, level_pts)
    return y * a


def bell(rng, f, dur=0.6, tau=0.35, bright=1.0):
    return modal(ns(dur), [(f, tau, 1.0), (f * 2.76, tau * 0.4, 0.3 * bright), (f * 5.40, tau * 0.2, 0.12 * bright),
                           (f * 2.0, tau * 0.6, 0.15), (f * 1.004, tau, 0.4)], rng) * smoothstep(tvec(ns(dur)) / 0.001)


def mix(*parts, dur=None):
    """parts: (signal, start_seconds, gain)."""
    n = ns(dur) if dur else max(ns(s) + len(x) for x, s, g in parts)
    out = np.zeros(n)
    for x, s, g in parts:
        place(out, x, ns(s), g)
    return out


def pk(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


def clicks(rng, n, times, amps, tmpl_count=12, lo=2000, hi=9000, dur=0.003, wrap=False):
    tm = [burst(rng, dur, dur * 0.3, ("hp", lo, 2), ("lp", hi, 1)) for _ in range(tmpl_count)]
    tm = [pk(x) for x in tm]
    out = np.zeros(n)
    for i, (tt, a) in enumerate(zip(times, amps)):
        place(out, tm[i % tmpl_count], ns(tt), a, wrap=wrap)
    return out


def poisson_times(rng, rate_fn, dur, rmax):
    k = rng.poisson(rmax * dur)
    ts = np.sort(rng.uniform(0, dur, k))
    keep = rng.uniform(0, 1, k) < rate_fn(ts) / rmax
    return ts[keep]


# ----------------------------------------------------------------------------- UI
def ui_move(rng):
    n = ns(0.035)
    t = tvec(n)
    y = np.sin(TWO_PI * 2400 * t) * np.exp(-t / 0.006) + 0.5 * np.sin(TWO_PI * 3650 * t) * np.exp(-t / 0.004)
    y[:ns(0.002)] += 0.3 * pk(nz(rng, ns(0.002), ("hp", 3000, 2)))
    return y


def ui_confirm(rng):
    y = ins.banjo_pluck(88, rng, 0.45) + 0.4 * ins.banjo_pluck(83, rng, 0.45)
    return y + 0.25 * bell(rng, midi_hz(100), 0.45, 0.12)


def ui_back(rng):
    return ins.banjo_pluck(74, rng, 0.4) * np.exp(-tvec(ns(0.4)) / 0.14)


def ui_join(rng):
    parts = [(ins.banjo_pluck(m, rng, 0.6), i * 0.06, 1.0 - 0.1 * i) for i, m in enumerate((79, 83, 86))]
    parts.append((ins.banjo_pluck(91, rng, 0.5), 0.18, 0.5))
    return mix(*parts, dur=0.75)


def ui_ready(rng):
    return mix((bell(rng, midi_hz(84), 0.5, 0.25), 0.0, 0.8), (bell(rng, midi_hz(91), 0.6, 0.3), 0.09, 1.0))


def ui_unready(rng):
    y = mix((bell(rng, midi_hz(88), 0.4, 0.16, 0.5), 0.0, 0.8), (bell(rng, midi_hz(81), 0.45, 0.18, 0.5), 0.1, 1.0))
    return filt(y, ("lp", 4000, 1))


def ui_start(rng):
    cache = ins.PluckCache(7)
    parts = [(ins.banjo_pluck(m, rng, 0.5), i * 0.05, 0.8) for i, m in enumerate((55, 59, 62, 67))]
    hit = 0.22
    parts += [(ins.strum(ins.guitar_voicing("G"), cache, rng, spread=0.008), hit, 1.0),
              (ins.banjo_pluck(79, rng, 0.8), hit, 0.9), (ins.banjo_pluck(86, rng, 0.8), hit + 0.012, 0.8),
              (ins.bass_note(43, 0.5, 1.0, rng=rng), hit, 1.3), (ins.kick(rng, 1.0, "punch"), hit, 1.0),
              (ins.cymbal(rng, 1.0, 0.8), hit, 0.35)]
    fid = sum(saw(midi_hz(m) * (1 + 0.002 * np.sin(TWO_PI * 6 * tvec(ns(0.6)))), ns(0.6)) for m in (67, 71, 74, 79))
    fid = filt(fid, *ins.FIDDLE_EQ) * env_ad(ns(0.6), 0.02, 0.18)
    parts.append((fid, hit, 0.35))
    parts.append((ins.square_note(91, 0.25, 1.0), hit, 0.25))
    return mix(*parts, dur=1.05)


def ui_pause(rng):
    a = ins.square_note(88, 0.06, 1.0, duty=0.5, vib=False, blip=False)
    b = ins.square_note(83, 0.1, 1.0, duty=0.5, vib=False, blip=False)
    return filt(mix((a, 0, 1.0), (b, 0.075, 1.0), dur=0.26), ("lp", 3500, 2))


# ----------------------------------------------------------------------------- countdown
def countdown_beep(rng):
    n = ns(0.16)
    t = tvec(n)
    y = pulse(880.0, n, 0.5) * 0.6 + np.sin(TWO_PI * 880 * t)
    return filt(y * smoothstep(t / 0.002) * np.exp(-t / 0.09), ("lp", 6000, 2))


def countdown_go(rng):
    n = ns(0.9)
    t = tvec(n)
    blip = 12.0 * (t < 0.02)
    y = sum(pulse(midi_hz(m + blip), n, 0.25) for m in (81, 85, 88)) + 0.8 * saw(midi_hz(69 + blip), n)
    y = y + 0.8 * np.sin(TWO_PI * 220 * t)
    y = filt(y, ("lp", 7000, 2)) * smoothstep(t / 0.003) * np.exp(-t / 0.3)
    cym = ins.cymbal(rng, 1.0, 0.9)
    return mix((pk(y), 0, 0.8), (pk(cym), 0, 0.5), (ins.kick(rng, 1.0, "punch"), 0, 0.7), dur=0.9)


# ----------------------------------------------------------------------------- movement
def jump(rng):
    n = ns(0.26)
    t = tvec(n)
    f = curve_exp(t, [(0, 180), (0.12, 620), (0.26, 700)]) * (1 + 0.06 * np.sin(TWO_PI * 18 * t) * np.exp(-t / 0.08))
    ph = TWO_PI * np.cumsum(f) / SR
    tone = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * smoothstep(t / 0.004) * np.exp(-t / 0.09)
    w = whoosh(rng, 0.26, [(0, 900), (0.12, 2400), (0.26, 2600)], peak=0.25, bw=0.9)
    return tone + 0.5 * pk(w)


def air_jump(rng):
    n = ns(0.32)
    t = tvec(n)
    w = pk(whoosh(rng, 0.32, [(0, 800), (0.15, 2400), (0.32, 2000)], peak=0.3, bw=1.0))
    flap = (0.5 + 0.5 * np.sin(TWO_PI * 24 * t)) ** 2
    ping = sweep_sine([(0, 700), (0.12, 1150)], 0.32, 0.05)
    return w * (0.3 + 0.7 * flap) + 0.25 * ping


def land(rng):
    th = sweep_sine([(0, 110), (0.08, 55)], 0.16, 0.04)
    return mix((th, 0, 1.0), (burst(rng, 0.1, 0.02, ("lp", 400, 2)), 0, 0.6),
               (burst(rng, 0.12, 0.03, ("hp", 2000, 1)), 0.003, 0.08))


def land_heavy(rng):
    th = sweep_sine([(0, 85), (0.2, 38)], 0.45, 0.12)
    y = mix((th, 0, 1.0), (burst(rng, 0.3, 0.08, ("lp", 300, 2)), 0, 0.8),
            (burst(rng, 0.1, 0.03, ("bp", 1500, 1.2)), 0, 0.25), (burst(rng, 0.4, 0.15, ("hp", 2000, 1)), 0.01, 0.06))
    return sat(pk(y) * 1.2, 1.5)


def wall_cling(rng):
    n = ns(0.22)
    t = tvec(n)
    rate = 80 + 30 * smooth_noise(n, 10, rng)
    grit = (0.5 + 0.5 * np.sin(TWO_PI * np.cumsum(rate) / SR)) ** 4
    y = nz(rng, n, ("bp", 2300, 1.2), ("lp", 6000, 1)) * (0.3 + 0.7 * grit)
    env = smoothstep(t / 0.01) * np.exp(-t / 0.08)
    return y * env + 0.3 * sweep_sine([(0, 160), (0.05, 90)], 0.22, 0.03)


def fastfall(rng):
    w = pk(whoosh(rng, 0.36, [(0, 3000), (0.36, 350)], peak=0.35, bw=0.7))
    wh = sweep_sine([(0, 1400), (0.36, 300)], 0.36) * curve(tvec(ns(0.36)), [(0, 0), (0.05, 1), (0.36, 0)])
    return w + 0.18 * wh


def step(rng):
    return mix((burst(rng, 0.03, 0.004, ("bp", 1200, 1.5)), 0, 1.0),
               (sweep_sine([(0, 180), (0.02, 120)], 0.04, 0.01), 0, 0.5))


# ----------------------------------------------------------------------------- combat
def swing_light(rng):
    return whoosh(rng, 0.18, [(0, 900), (0.06, 2600), (0.18, 1400)], peak=0.35, bw=0.7)


def swing_heavy(rng):
    w = pk(whoosh(rng, 0.38, [(0, 350), (0.17, 1100), (0.38, 500)], peak=0.45, bw=0.8))
    rum = sweep_sine([(0, 70), (0.17, 110), (0.38, 60)], 0.38) * curve(tvec(ns(0.38)), [(0, 0), (0.17, 1), (0.38, 0)])
    return w + 0.3 * rum


def hit_light(rng):
    th = sweep_sine([(0, 190), (0.06, 85)], 0.18, 0.045)
    y = mix((th, 0, 1.0), (burst(rng, 0.06, 0.012, ("bp", 1100, 0.8)), 0, 0.8),
            (burst(rng, 0.005, 0.001, ("hp", 3000, 2)), 0, 0.4))
    return sat(pk(y) * 1.4, 2.0)


def hit_heavy(rng):
    boom = sweep_sine([(0, 120), (0.25, 42)], 0.55, 0.14)
    crunch = sat(pk(burst(rng, 0.15, 0.05, ("bp", 900, 0.6))) * 2.5, 3.0)
    n = ns(0.4)
    t = tvec(n)
    f = curve_exp(t, [(0, 880), (0.12, 420), (0.4, 400)])
    ph = TWO_PI * np.cumsum(f) / SR
    bonk = (np.sin(ph) + 0.45 * np.sin(2.7 * ph) + 0.2 * np.sin(4.1 * ph)) * np.exp(-t / 0.13) * smoothstep(t / 0.002)
    y = mix((boom, 0, 1.0), (crunch, 0, 0.55), (bonk, 0.01, 0.6), (burst(rng, 0.3, 0.08, ("hp", 2500, 1)), 0, 0.12))
    return sat(pk(y) * 1.3, 1.8)


def launch(rng):
    dur = 0.72
    n = ns(dur)
    t = tvec(n)
    f = curve_exp(t, [(0, 450), (0.55, 2100), (0.62, 2250), (dur, 2150)]) * (1 + 0.012 * np.sin(TWO_PI * 9 * t))
    ph = TWO_PI * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.08 * np.sin(2 * ph)
    fr_t = f.copy()
    br = stft_filter(rng.standard_normal(n), lambda tc, fq: res(fq, np.interp(tc[:, 0], t, fr_t)[:, None],
                                                                 0.3 * np.interp(tc[:, 0], t, fr_t)[:, None]),
                     nfft=512, hop=128)
    amp = smoothstep(t / 0.03) * smoothstep((dur - t) / 0.07)
    return (tone + 0.35 * pk(br)) * amp


def charge(rng):  # seamless loop: Shepard-Risset riser, one octave per 0.8 s
    T = 0.8
    n = ns(T)
    t = tvec(n)
    fmin = 110.0
    out = np.zeros(n)
    phi = 0.0
    for k in range(7):
        f = fmin * 2 ** (k + t / T)
        ph = phi + TWO_PI * fmin * 2 ** k * T / np.log(2) * (2 ** (t / T) - 1)
        g = np.exp(-0.5 * (np.log2(f / 800.0) / 1.0) ** 2)
        out += g * (np.sin(ph) + 0.3 * np.sin(3 * ph))
        phi = (phi + TWO_PI * fmin * 2 ** k * T / np.log(2)) % TWO_PI
    trem = 1 - 0.3 * (0.5 + 0.5 * np.cos(TWO_PI * 15 * t))
    rat = clicks(rng, n, np.arange(24) * T / 24, np.ones(24) * 0.5, lo=2500, wrap=True)
    return pk(out) * trem + 0.25 * rat


def charge_full(rng):
    b = bell(rng, 1760, 0.8, 0.4)
    sp = mix(*[(bell(rng, f, 0.3, 0.08), 0.03 + 0.03 * i, 0.3) for i, f in enumerate((2637, 3136, 3520))], dur=0.8)
    return b + sp + 0.3 * modal(ns(0.8), [(3520, 0.3, 1.0)], rng)


def stomp(rng):
    th = sat(sweep_sine([(0, 60), (0.3, 30)], 0.95, 0.2) * 1.5, 1.5)
    rum = burst(rng, 0.95, 0.35, ("lp", 120, 2))
    y = mix((th, 0, 1.0), (pk(rum), 0, 0.6), (burst(rng, 0.2, 0.05, ("lp", 400, 2)), 0, 0.5),
            (burst(rng, 0.1, 0.02, ("bp", 1200, 1.0)), 0, 0.15))
    return y


def shockwave(rng):
    n = ns(0.6)
    t = tvec(n)
    f = curve_exp(t, [(0, 45), (0.18, 90), (0.6, 40)])
    tone = np.sin(TWO_PI * np.cumsum(f) / SR) * curve(t, [(0, 0), (0.15, 1), (0.6, 0)])

    def g(tc, fq):
        fc = np.exp(np.interp(tc[:, 0], [0, 0.18, 0.6], np.log([200, 2500, 200])))[:, None]
        return 1.0 / np.sqrt(1 + (fq / fc) ** 4)

    w = shaped_noise(n, g, rng, nfft=512, hop=128) * curve(t, [(0, 0), (0.17, 1), (0.6, 0)])
    return pk(tone) + 0.6 * pk(w)


def _thud(rng, f0=90, f1=50, tau=0.035):
    return mix((sweep_sine([(0, f0), (0.05, f1)], 0.12, tau), 0, 1.0), (burst(rng, 0.08, 0.02, ("lp", 800, 2)), 0, 0.5),
               (burst(rng, 0.06, 0.015, ("hp", 2500, 1)), 0.002, 0.12))


def ram_charge(rng):
    times = [0.0, 0.07, 0.14, 0.25, 0.32, 0.39, 0.5]
    parts = [(_thud(rng, rng.uniform(80, 100)), tt, 0.55 + 0.45 * tt / 0.5) for tt in times]
    rum = burst(rng, 0.62, 10.0, ("lp", 150, 2)) * curve(tvec(ns(0.62)), [(0, 0.2), (0.45, 1.0), (0.62, 0)])
    parts.append((pk(rum), 0, 0.4))
    return mix(*parts, dur=0.62)


def bellyflop(rng):
    th = sweep_sine([(0, 100), (0.06, 50)], 0.3, 0.06)
    slap = burst(rng, 0.08, 0.018, ("bp", 1800, 0.7))
    n = ns(0.32)
    t = tvec(n)
    sq = stft_filter(rng.standard_normal(n), lambda tc, f: res(f, np.interp(tc[:, 0], [0, 0.15, 0.32], [1200, 500, 400])[:, None], 300),
                     nfft=512, hop=128)
    sq *= (0.5 + 0.5 * np.sin(TWO_PI * 30 * t)) * np.exp(-t / 0.09)
    y = mix((th, 0, 1.0), (pk(slap), 0, 0.8), (pk(sq), 0.01, 0.4))
    return sat(pk(y) * 1.3, 1.6)


def peck(rng, f=2600):
    n = ns(0.05)
    y = modal(n, [(f, 0.008, 1.0), (f * 2.3, 0.004, 0.5), (f * 0.52, 0.01, 0.3)], rng)
    y[:ns(0.0015)] += 0.5 * pk(nz(rng, ns(0.0015), ("hp", 4000, 2)))
    return y


def kick_sfx(rng):
    y = mix((burst(rng, 0.1, 0.02, ("bp", 1500, 0.7)), 0, 1.0), (sweep_sine([(0, 150), (0.05, 70)], 0.22, 0.04), 0, 0.8),
            (burst(rng, 0.004, 0.001, ("hp", 4000, 2)), 0, 0.5))
    return sat(pk(y) * 1.6, 2.5)


def headbutt(rng):
    n = ns(0.32)
    y = modal(n, [(520, 0.05, 1.0), (1340, 0.035, 0.6), (2100, 0.02, 0.3), (890, 0.04, 0.4)], rng)
    y[:ns(0.004)] += 0.4 * pk(nz(rng, ns(0.004), ("bp", 3000, 1.0)))
    echo = modal(n, [(525, 0.03, 0.3), (1350, 0.02, 0.2)], rng)
    return mix((y, 0, 1.0), (echo, 0.07, 0.4), dur=0.32)


def _tweet(rng, f0=2800, f1=4600, dur=0.055):
    n = ns(dur + 0.02)
    t = tvec(n)
    f = curve_exp(t, [(0, f0), (dur, f1), (dur + 0.02, f1 * 0.95)])
    ph = TWO_PI * np.cumsum(f) / SR
    return (np.sin(ph) + 0.1 * np.sin(2 * ph)) * smoothstep(t / 0.003) * smoothstep((dur + 0.02 - t) / 0.03)


def dizzy(rng):  # seamless 1.5 s loop of three cartoon birds circling
    T = 1.5
    out = np.zeros(ns(T))
    birds = [(1.0, [0.0, 0.1, 0.75, 0.85]), (1.18, [0.38, 0.47, 1.12]), (0.86, [0.22, 0.6, 1.3, 1.38])]
    for sc, times in birds:
        for i, tt in enumerate(times):
            up = (i % 2 == 0)
            y = _tweet(rng, 2800 * sc if up else 4300 * sc, 4600 * sc if up else 3000 * sc, 0.05 if up else 0.07)
            place(out, y, ns(tt), rng.uniform(0.6, 1.0), wrap=True)
    return out


def grab(rng):
    n = ns(0.1)
    t = tvec(n)
    hup = formant_voice(n, curve(t, [(0, 170), (0.1, 150)]), VOWELS["u"][:3], rng,
                        amp=smoothstep(t / 0.01) * np.exp(-t / 0.03), breath=0.6,
                        breath_env=np.exp(-t / 0.015), drive=2.0, maxf=5000)
    pop = sweep_sine([(0, 700), (0.03, 180)], 0.06, 0.02)
    return mix((pk(hup), 0, 0.7), (pop, 0.045, 0.9), dur=0.14)


def throw(rng):
    return whoosh(rng, 0.3, [(0, 500), (0.1, 1800), (0.3, 700)], peak=0.35, bw=0.8)


def catch(rng):
    y = mix((burst(rng, 0.05, 0.01, ("bp", 2000, 0.8)), 0, 1.0), (sweep_sine([(0, 500), (0.03, 220)], 0.1, 0.03), 0.004, 0.8),
            (sweep_sine([(0, 130), (0.05, 100)], 0.12, 0.04), 0, 0.5))
    return sat(pk(y) * 1.3, 1.6)


def bounce(rng):
    n = ns(0.55)
    t = tvec(n)
    f = (180 + 170 * (1 - np.exp(-t / 0.03))) * (1 + 0.12 * np.sin(TWO_PI * 14 * t) * np.exp(-t / 0.18))
    tw = filt(pulse(f, n, 0.3), ("lp", 2000, 2))
    y = (0.6 * tw + np.sin(TWO_PI * np.cumsum(f) / SR)) * smoothstep(t / 0.003) * np.exp(-t / 0.2)
    return y


def whiff(rng):
    return whoosh(rng, 0.11, [(0, 1500), (0.04, 3500), (0.11, 2200)], peak=0.4, bw=0.6)


# ----------------------------------------------------------------------------- KO and round
def ko_blast(rng):
    dur = 1.25
    n = ns(dur)
    t = tvec(n)
    boom = sat(sweep_sine([(0, 70), (0.4, 32)], dur, 0.3) * 1.6, 2.0)

    def g(tc, f):
        fc = np.exp(np.interp(tc[:, 0], [0, 0.6, dur], np.log([6000, 300, 200])))[:, None]
        return 1.0 / np.sqrt(1 + (f / fc) ** 4)

    blast = shaped_noise(n, g, rng, nfft=512, hop=128) * smoothstep(t / 0.003) * np.exp(-t / 0.25)
    crunch = sat(pk(burst(rng, 0.25, 0.06, ("bp", 700, 0.7))) * 3, 3.0)
    ts = poisson_times(rng, lambda x: 250 * np.exp(-x / 0.35) * (x > 0.04), dur - 0.1, 250)
    deb = clicks(rng, n, ts, rng.uniform(0.2, 1.0, len(ts)) * np.exp(-ts / 0.5), lo=1500, hi=8000, dur=0.006)
    return mix((boom, 0, 1.0), (pk(blast), 0, 0.8), (crunch, 0, 0.5), (pk(deb), 0, 0.3), dur=dur)


def ko_star(rng):
    y = mix((bell(rng, 2637, 0.5, 0.18), 0, 1.0), (bell(rng, 3520, 0.5, 0.2), 0.08, 0.8), dur=0.95)
    y = filt(y, ("lp", 7000, 1))
    return fftconv(y, echo_ir([0, 0.13, 0.26], [1.0, 0.35, 0.15]))[:ns(0.95)]


def respawn(rng):
    poof = whoosh(rng, 0.28, [(0, 2500), (0.28, 500)], peak=0.08, bw=1.2)
    notes = (84, 86, 88, 91, 93, 96)
    sp = [(bell(rng, midi_hz(m), 0.35, 0.12), 0.1 + 0.04 * i, 0.35) for i, m in enumerate(notes)]
    n = ns(0.85)
    t = tvec(n)
    shim = nz(rng, n, ("hp", 6000, 2)) * curve(t, [(0, 0), (0.12, 0.5), (0.85, 0)]) * (0.5 + 0.5 * np.sin(TWO_PI * 18 * t))
    return mix((pk(poof), 0, 1.0), *sp, (shim, 0, 0.08), dur=0.85)


def last_stock(rng):
    a = ins.square_note(76, 0.2, 1.0, duty=0.5, blip=False)
    b = ins.square_note(70, 0.36, 1.0, duty=0.5, blip=False)
    ta = tri(midi_hz(64), ns(0.2)) * smoothstep((0.2 - tvec(ns(0.2))) / 0.02)
    tb = tri(midi_hz(58), ns(0.36)) * smoothstep((0.36 - tvec(ns(0.36))) / 0.03)
    return filt(mix((a, 0, 0.8), (ta, 0, 0.5), (b, 0.24, 0.8), (tb, 0.24, 0.5), dur=0.66), ("lp", 5000, 2))


def sudden_death(rng):
    dur = 1.5
    n = ns(dur)
    t = tvec(n)
    f = (500 + 400 * t / dur) * (1 + 0.3 * np.sin(TWO_PI * 3.6 * t - np.pi / 2))
    y = 0.6 * saw(f, n) + tri(f, n) + 0.3 * pulse(f * 0.5, n, 0.5)
    y = filt(y, ("lp", 3000, 2))
    return y * smoothstep(t / 0.05) * smoothstep((dur - t) / 0.15)


def _clap_tmpl(rng):
    n = ns(0.04)
    t = tvec(n)
    fc = rng.uniform(700, 2600)
    y = nz(rng, n, ("hp", 400, 2), ("bp", fc, rng.uniform(0.8, 2.0)))
    env = np.exp(-t / 0.007)
    if rng.random() < 0.4:
        d = rng.uniform(0.004, 0.009)
        env = env + 0.6 * np.exp(-np.maximum(t - d, 0) / 0.006) * (t >= d)
    return pk(y * env)


def applause(rng):
    dur = 2.2
    n = ns(2.5)
    tm = [_clap_tmpl(rng) for _ in range(40)]
    rate = lambda x: 900 * smoothstep(x / 0.35) * np.exp(-np.maximum(x - 0.6, 0) / 0.55)
    ts = poisson_times(rng, rate, dur, 900)
    out = np.zeros(n)
    for i, tt in enumerate(ts):
        place(out, tm[int(rng.integers(40))], ns(tt), rng.uniform(0.3, 1.0))
    ir = room_ir(0.9, seed=11)[:, 0]
    out = out + 0.35 * fftconv(out, ir)
    return out * smoothstep((2.5 - tvec(n)) / 0.35)


def airhorn(rng):
    dur = 1.55
    n = ns(dur)
    t = tvec(n)
    blasts = [(0.0, 0.2), (0.27, 0.2), (0.54, 0.92)]
    gate = np.zeros(n)
    scoop = np.ones(n)
    for s0, d in blasts:
        m = (t >= s0) & (t < s0 + d + 0.04)
        tt = t[m] - s0
        gate[m] = smoothstep(tt / 0.012) * smoothstep((d + 0.03 - tt) / 0.03)
        scoop[m] = 0.92 + 0.08 * smoothstep(tt / 0.04) - 0.01 * smoothstep((tt - d + 0.1) / 0.1)
    f = 466.0 * scoop
    y = sum(saw(f * dt, n, rng.random()) for dt in (1.0, 1.007, 0.993, 1.013, 0.987))
    y = y + 0.5 * saw(f * 0.5, n) + 0.45 * sum(saw(f * 0.84 * dt, n, rng.random()) for dt in (1.0, 1.006))
    y = filt(y, ("hp", 250, 2), ("peak", 1400, 8.0, 1.0), ("peak", 3200, 5.0, 1.5), ("lp", 6500, 2))
    y = sat(pk(y) * 2.5, 4.0)
    y = filt(y, ("lp", 7500, 2)) * gate
    return y


def record_scratch(rng):
    sl = ns(1.4)
    st = tvec(sl)
    src = sum(saw(midi_hz(m), sl, rng.random()) for m in (45, 52, 57, 61)) * np.exp(-st / 0.8)
    vox = formant_voice(sl, 180 * (1 + 0.02 * np.sin(TWO_PI * 5 * st)), VOWELS["a"], rng, breath=0.2, drive=2.0,
                        maxf=7000)
    src = filt(src, ("lp", 5000, 2)) / 3 + 0.8 * vox + 0.3 * rng.standard_normal(sl)
    dur = 0.5
    n = ns(dur)
    t = tvec(n)
    r = curve(t, [(0, 0), (0.02, 2.8), (0.07, 2.8), (0.1, 0), (0.12, -2.8), (0.17, -2.8), (0.2, 0), (0.22, 2.2),
                  (0.28, 2.4), (0.31, 0), (0.33, -1.6), (0.45, -0.6), (dur, 0)])
    pos = ns(0.35) + np.cumsum(r)
    y = read_at(src, pos)
    y = y * smoothstep(np.abs(r) / 0.6)
    return filt(y, ("hp", 120, 2), ("lp", 6000, 1))


# ----------------------------------------------------------------------------- props
def prop_pickup(rng):
    pop = sweep_sine([(0, 380), (0.04, 950)], 0.12, 0.035)
    return mix((pop, 0, 1.0), (burst(rng, 0.01, 0.003, ("bp", 1500, 1.0)), 0, 0.5))


def _rustle(rng, dur, rate_fn, rmax, lo=2500):
    ts = poisson_times(rng, rate_fn, dur, rmax)
    return clicks(rng, ns(dur), ts, rng.uniform(0.2, 1.0, len(ts)), tmpl_count=24, lo=lo, hi=10000, dur=0.004)


def hay_hit(rng):
    th = sweep_sine([(0, 130), (0.06, 70)], 0.2, 0.05)
    ru = _rustle(rng, 0.36, lambda x: 2500 * np.exp(-x / 0.08), 2500)
    hs = burst(rng, 0.36, 0.06, ("hp", 3000, 1))
    return mix((th, 0, 1.0), (pk(ru), 0, 0.6), (pk(hs), 0, 0.2))


def hay_break(rng):
    th = sweep_sine([(0, 120), (0.08, 55)], 0.3, 0.08)
    ru = _rustle(rng, 0.72, lambda x: 4000 * smoothstep(x / 0.005) * np.exp(-x / 0.2), 4000, lo=2000)
    w = burst(rng, 0.72, 0.2, ("hp", 2000, 1), ("lp", 9000, 1))
    return mix((th, 0, 0.9), (pk(ru), 0, 0.8), (pk(w), 0, 0.25))


def metal_clang(rng):
    n = ns(1.3)
    ring = modal(n, [(620, 0.9, 1.0), (626, 0.9, 0.6), (1705, 0.4, 0.5), (3890, 0.15, 0.35), (2480, 0.3, 0.2),
                     (5120, 0.06, 0.2)], rng)
    clank = modal(ns(0.08), [(1830, 0.02, 1.0), (2930, 0.015, 0.8), (4410, 0.01, 0.5)], rng)
    return mix((ring, 0, 1.0), (clank, 0, 0.6), (burst(rng, 0.01, 0.004, ("hp", 3000, 2)), 0, 0.5))


def fork_stick(rng):
    thunk = modal(ns(0.15), [(180, 0.04, 1.0), (430, 0.03, 0.6), (1100, 0.015, 0.3)], rng)
    n = ns(0.42)
    t = tvec(n)
    tw = filt(pulse(140 * (1 + 0.01 * np.sin(TWO_PI * 30 * t)), n, 0.3), ("lp", 1200, 2))
    tw *= (0.5 + 0.5 * np.sin(TWO_PI * 32 * t)) * np.exp(-t / 0.12) * smoothstep((t - 0.005) / 0.01)
    return mix((thunk, 0, 1.0), (tw, 0, 0.45), (burst(rng, 0.005, 0.0015, ("bp", 3000, 1.0)), 0, 0.5), dur=0.45)


def _bloop(rng, f0, dur=0.03):
    return sweep_sine([(0, f0), (dur, f0 * 1.6)], dur + 0.01, dur * 0.5)


def milk_splash(rng):
    sp = burst(rng, 0.6, 0.12, ("bp", 2000, 0.4), attack=0.003)
    lo = burst(rng, 0.2, 0.05, ("lp", 500, 2))
    ts = poisson_times(rng, lambda x: 90 * np.exp(-x / 0.2), 0.5, 90)
    drops = [(_bloop(rng, rng.uniform(900, 2500), rng.uniform(0.015, 0.035)), 0.02 + tt, rng.uniform(0.2, 0.6))
             for tt in ts]
    return mix((pk(sp), 0, 0.7), (pk(lo), 0, 0.6), *drops, dur=0.65)


def egg_crack(rng):
    cr = clicks(rng, ns(0.05), rng.uniform(0, 0.025, 6), rng.uniform(0.4, 1.0, 6), lo=2000, hi=10000, dur=0.002)
    splat = burst(rng, 0.2, 0.03, ("bp", 900, 0.8))
    bl = _bloop(rng, 300, 0.03)
    return mix((pk(cr), 0, 1.0), (pk(splat), 0.05, 0.7), (bl, 0.055, 0.5), dur=0.4)


def pumpkin_smash(rng):
    hol = modal(ns(0.35), [(150, 0.08, 1.0), (390, 0.05, 0.6), (820, 0.03, 0.3)], rng)
    low = sweep_sine([(0, 90), (0.1, 45)], 0.3, 0.07)
    n = ns(0.55)
    t = tvec(n)
    sq = stft_filter(rng.standard_normal(n), lambda tc, f: res(f, np.interp(tc[:, 0], [0, 0.3, 0.55], [1500, 400, 300])[:, None], 350),
                     nfft=512, hop=128)
    sq *= (0.6 + 0.4 * np.sin(TWO_PI * 25 * t + 3 * smooth_noise(n, 10, rng))) * np.exp(-t / 0.15)
    return mix((hol, 0, 1.0), (low, 0, 0.8), (pk(sq), 0.01, 0.6), dur=0.6)


def _buzzers(rng, n, count, lo, hi, T):
    t = tvec(n)
    out = np.zeros(n)
    for i in range(count):
        fb = round(rng.uniform(lo, hi) * T) / T
        m1, m2 = rng.integers(1, 4), rng.integers(2, 6)
        f = fb * (1 + 0.03 * np.sin(TWO_PI * m1 * t / T + rng.uniform(0, 6)) + 0.015 * np.sin(TWO_PI * m2 * t / T + rng.uniform(0, 6))
                  + 0.008 * smooth_noise(n, 6.0, rng))
        a = 0.4 + 0.6 * (0.5 + 0.5 * np.sin(TWO_PI * rng.integers(1, 4) * t / T + rng.uniform(0, 6)))
        out += pulse(f, n, 0.3, rng.random()) * a  # random phase: no coincident edges at the seam
    return out


def bees(rng):  # seamless 3 s loop
    T = 3.0
    n = ns(T)
    y = _buzzers(rng, n, 14, 190, 300, T)
    return filt(y, ("hp", 120, 2), ("peak", 250, 4.0, 2.0), ("peak", 1200, 5.0, 1.5), ("peak", 3000, 3.0, 2.0),
                ("lp", 6000, 2), circular=True)


def hive_break(rng):
    n = ns(0.9)
    t = tvec(n)
    ru = _rustle(rng, 0.3, lambda x: 3000 * np.exp(-x / 0.1), 3000, lo=1500)
    paper = nz(rng, ns(0.3), ("bp", 2500, 0.7)) * np.exp(-tvec(ns(0.3)) / 0.08)
    bz = _buzzers(rng, n, 6, 200, 290, 0.9)
    bz = filt(bz, ("peak", 1200, 5.0, 1.5), ("lp", 6000, 2)) * smoothstep((t - 0.08) / 0.4) * smoothstep((0.9 - t) / 0.2)
    return mix((pk(ru), 0, 0.8), (pk(paper), 0, 0.6), (pk(bz), 0, 0.5), dur=0.9)


def horseshoe_ring(rng):
    ting = modal(ns(1.1), [(1850, 0.7, 1.0), (1862, 0.7, 0.5), (1850 * 2.76, 0.25, 0.4), (1850 * 5.4, 0.1, 0.15)], rng)
    notes = (91, 95, 98, 103)
    sp = [(bell(rng, midi_hz(m), 0.5, 0.2), 0.1 + 0.08 * i, 0.3) for i, m in enumerate(notes)]
    n = ns(1.1)
    t = tvec(n)
    shim = nz(rng, n, ("hp", 7000, 2)) * curve(t, [(0, 0), (0.15, 0.4), (1.1, 0)]) * (0.5 + 0.5 * np.sin(TWO_PI * 11 * t))
    return mix((ting, 0, 1.0), *sp, (shim, 0, 0.06), dur=1.1)


def horseshoe_whirr(rng):  # seamless 0.8 s loop, 12.5 rotations/s
    T = 0.8
    n = ns(T)
    t = tvec(n)
    am = (0.5 - 0.5 * np.cos(TWO_PI * 12.5 * t)) ** 3  # seam sits in a trough
    swish = filt(rng.standard_normal(n), ("bp", 1800, 0.8), circular=True)
    f = 950 * (1 + 0.05 * np.sin(TWO_PI * 12.5 * t))
    tone = np.sin(TWO_PI * np.cumsum(f) / SR)
    return pk(swish) * am + 0.35 * tone * (0.6 + 0.4 * am)


# ----------------------------------------------------------------------------- stage
def tractor_horn(rng):
    def honk(d):
        n = ns(d + 0.03)
        t = tvec(n)
        sc = curve(t, [(0, 0.88), (0.03, 1.0), (d, 0.97)]) * (1 + 0.01 * np.sin(TWO_PI * 6 * t))
        y = pulse(330 * sc, n, 0.3) + 0.6 * pulse(415 * sc, n, 0.3)
        y = filt(y, ("bp", 900, 1.2), ("peak", 1800, 6.0, 2.0), ("lp", 5000, 2))
        y = sat(pk(y) * 2, 3.0)
        return y * smoothstep(t / 0.01) * smoothstep((d + 0.02 - t) / 0.03)

    return mix((honk(0.26), 0, 1.0), (honk(0.34), 0.36, 1.0), dur=0.76)


def tractor_engine(rng):  # seamless 2 s loop, 6.5 Hz firing
    T = 2.0
    n = ns(T)
    t = tvec(n)
    out = np.zeros(n)
    k = 13
    amps = 0.75 + 0.25 * rng.random(k)
    for i in range(k):
        tt = (i + 0.5) * T / k + rng.normal(0, 0.004)  # seam falls between two putts
        putt = mix((burst(rng, 0.12, 0.03, ("lp", 500, 2)), 0, 1.0), (sweep_sine([(0, 70), (0.06, 50)], 0.12, 0.05), 0, 0.8),
                   (burst(rng, 0.004, 0.001, ("bp", 2500, 1.0)), 0, 0.3))
        place(out, putt, ns(tt), amps[i], wrap=True)
    rum = filt(rng.standard_normal(n), ("lp", 150, 2), circular=True)
    rat = filt(rng.standard_normal(n), ("hp", 2000, 2), ("lp", 7000, 1), circular=True) * (0.5 - 0.5 * np.cos(TWO_PI * 13 * t)) ** 4
    drone = filt(saw(52.0, n), ("lp", 400, 2), circular=True)
    return pk(out) + 0.25 * pk(rum) + 0.12 * pk(rat) + 0.15 * pk(drone)


def silo_burst(rng):
    dur = 1.6
    n = ns(dur)
    t = tvec(n)
    w = whoosh(rng, 0.7, [(0, 400), (0.1, 3000), (0.7, 1000)], level_pts=[(0, 0), (0.02, 1), (0.1, 0.9), (0.7, 0)], bw=1.2)
    boom = sweep_sine([(0, 80), (0.15, 40)], 0.3, 0.08)
    ts = poisson_times(rng, lambda x: 3000 * smoothstep((x - 0.12) / 0.1) * np.exp(-np.maximum(x - 0.3, 0) / 0.8), dur, 3000)
    grain = clicks(rng, n, ts, rng.uniform(0.1, 1.0, len(ts)), tmpl_count=24, lo=1500, hi=7000, dur=0.003)
    hiss = nz(rng, n, ("hp", 2000, 1), ("lp", 8000, 1)) * curve(t, [(0, 0), (0.2, 1), (dur, 0.2)])
    y = mix((pk(w), 0, 0.9), (boom, 0, 0.6), (pk(grain), 0, 0.5), (pk(hiss), 0, 0.1), dur=dur)
    return y * smoothstep((dur - t) / 0.3)


def _stick_slip(rng, dur, rate_pts, reson, jitter=0.1):
    n = ns(dur)
    t = tvec(n)
    rate = curve(t, rate_pts) * (1 + jitter * smooth_noise(n, 8, rng))
    ph = np.cumsum(rate) / SR + (1.0 - 1e-9)  # first slip fires on sample 0
    fire = np.diff(np.floor(ph), prepend=0) > 0
    imp = np.zeros(n)
    imp[fire] = rng.uniform(0.5, 1.0, fire.sum())
    y = sum(g * filt(imp, ("bp", f, q)) for f, q, g in reson)
    return y


def lantern_creak(rng):
    y = _stick_slip(rng, 0.55, [(0, 45), (0.25, 110), (0.55, 70)], [(600, 3, 1.0), (1400, 4, 0.7), (2300, 5, 0.4)])
    t = tvec(len(y))
    return y * curve(t, [(0, 0), (0.08, 1), (0.4, 0.8), (0.55, 0)])


def lantern_crash(rng):
    n = ns(0.9)
    ts = np.concatenate((rng.uniform(0, 0.25, 45), rng.uniform(0.25, 0.7, 15)))
    glass = np.zeros(n)
    for tt in ts:
        f = rng.uniform(2500, 9000)
        p = modal(ns(0.12), [(f, rng.uniform(0.02, 0.08), 1.0), (f * rng.uniform(1.4, 2.3), 0.02, 0.4)], rng)
        place(glass, p, ns(tt), rng.uniform(0.2, 1.0) * (1.0 if tt < 0.25 else 0.4))
    clank = modal(ns(0.6), [(820, 0.25, 1.0), (1990, 0.15, 0.6), (3100, 0.1, 0.4)], rng)
    y = mix((pk(glass), 0, 0.8), (burst(rng, 0.2, 0.04, ("hp", 3000, 1)), 0, 0.5), (clank, 0.01, 0.6),
            (sweep_sine([(0, 120), (0.05, 60)], 0.15, 0.04), 0, 0.5), dur=0.9)
    return y


def hose_spray(rng):  # seamless 1.5 s loop
    T = 1.5
    n = ns(T)
    t = tvec(n)
    hiss = filt(rng.standard_normal(n), ("hp", 1500, 2), ("peak", 5000, 6.0, 1.0), ("lp", 12000, 1), circular=True)
    gurg = filt(rng.standard_normal(n), ("lp", 400, 2), circular=True) * (1 + 0.8 * smooth_noise(n, 8, rng))
    ts = rng.uniform(0, T, int(200 * T))
    spl = clicks(rng, n, ts, rng.uniform(0.1, 1.0, len(ts)), lo=2000, hi=9000, wrap=True)
    wob = 1 + 0.15 * np.sin(TWO_PI * 2 * t / T)
    return (pk(hiss) + 0.25 * pk(gurg) + 0.2 * pk(spl)) * wob


def mud_squelch(rng):
    dur = 0.45
    n = ns(dur)
    t = tvec(n)
    sq = stft_filter(rng.standard_normal(n), lambda tc, f: res(f, np.interp(tc[:, 0], [0, 0.12, 0.35], [400, 1100, 300])[:, None], 250),
                     nfft=512, hop=128)
    buzz = formant_voice(n, curve(t, [(0, 90), (0.2, 110), (dur, 70)]),
                         [(curve(t, [(0, 300), (0.15, 650), (dur, 350)]), 120, 1.0), (900, 200, 0.3)], rng,
                         rough=(35.0, 0.6), sub=0.4, jitter=0.03, breath=0.5, drive=2.0, maxf=3000)
    env = smoothstep(t / 0.02) * smoothstep((dur - t) / 0.12)
    bl = [(_bloop(rng, rng.uniform(200, 600), 0.025), rng.uniform(0.05, 0.35), 0.4) for _ in range(5)]
    return mix((pk(sq) * env, 0, 0.8), (pk(buzz) * env, 0, 0.5), *bl, dur=dur)


def wind_gust(rng):
    dur = 2.0
    y = whoosh(rng, dur, [(0, 300), (0.9, 900), (dur, 400)], bw=1.4,
               level_pts=[(0, 0), (0.4, 0.5), (0.9, 1.0), (1.5, 0.5), (dur, 0)])
    n = ns(dur)
    t = tvec(n)
    wh = np.sin(TWO_PI * np.cumsum(curve(t, [(0, 700), (0.9, 1000), (dur, 750)]) * (1 + 0.01 * smooth_noise(n, 3, rng))) / SR)
    return pk(y) + 0.05 * wh * curve(t, [(0, 0), (0.9, 1.0), (dur, 0)])


def windmill_creak(rng):
    y = _stick_slip(rng, 1.3, [(0, 18), (0.5, 40), (1.0, 30), (1.3, 22)], [(180, 2, 1.0), (420, 3, 0.8), (900, 4, 0.4)])
    t = tvec(len(y))
    rum = nz(rng, len(y), ("lp", 90, 2))
    y = pk(y) * curve(t, [(0, 0.4), (0.15, 0.8), (0.6, 1.0), (1.3, 0)]) + 0.15 * pk(rum) * curve(t, [(0, 0), (0.3, 1), (1.3, 0)])
    return y


# ----------------------------------------------------------------------------- jingles (mono)
def jingle_round_win(rng):
    cache = ins.PluckCache(3)
    notes = [74, 76, 74, 71, 67, 69, 71, 74, 76, 79, 76, 74]
    parts = [(ins.banjo_pluck(m, rng, 0.6), i * 0.1, 0.85 + 0.15 * (i % 4 == 0)) for i, m in enumerate(notes)]
    end = 1.2
    parts += [(ins.banjo_pluck(m, rng, 1.0), end + 0.015 * i, 0.8) for i, m in enumerate((67, 71, 74, 79))]
    parts += [(ins.strum(ins.guitar_voicing("G"), cache, rng, spread=0.012), end, 0.8),
              (ins.cymbal(rng, 1.0, 0.9), end, 0.2), (ins.kick(rng, 1.0), end, 0.6)]
    for tt, m in ((0, 43), (0.4, 38), (0.8, 43), (end, 43)):
        parts.append((ins.bass_note(m, 0.35 if tt < end else 0.8, 1.0, rng=rng), tt, 1.0))
    y = mix(*parts, dur=2.1)
    return y * smoothstep((2.1 - tvec(len(y))) / 0.5)


def jingle_match_win(rng):
    cache = ins.PluckCache(4)
    e = 60 / 156 / 2  # 8th note
    mel = [("G4", 0), ("B4", 1), ("D5", 2), ("G5", 3), ("D5", 5), ("G5", 6), ("B5", 7), ("C6", 8), ("B5", 10),
                   ("A5", 11), ("A5", 12), ("G5", 14), ("F#5", 15)]
    ev = []
    for i, (nm, st) in enumerate(mel):
        nxt = mel[i + 1][1] if i + 1 < len(mel) else 16
        ev.append((st * e, (nxt - st) * e, ins.note_midi(nm), 1.0, ""))
    fin = 16 * e
    ev.append((fin, 1.2, 79, 1.0, "~"))
    fid = ins.fiddle_track(ev, ns(fin + 1.6), rng)
    fid = filt(fid, *ins.FIDDLE_EQ)
    parts = [(pk(fid), 0, 0.7)]
    for nm, st in mel:
        parts.append((ins.square_note(ins.note_midi(nm), e * 0.9, 1.0, duty=0.25), st * e, 0.25))
    parts.append((ins.square_note(79, 1.1, 1.0), fin, 0.25))
    for k in range(16):  # banjo roll under the fanfare
        sym = "G" if k < 8 else ("C" if k < 12 else "D")
        tones = ins.chord_tones(sym, 55, 76)
        m = [tones[0], tones[1], tones[2], 67][[0, 1, 2, 3, 1, 2, 3, 2][k % 8]]
        parts.append((ins.banjo_pluck(m, rng, 0.6), k * e, 0.35))
    for st, sym, dn in ((0, "G", True), (2, "G", True), (4, "G", True), (6, "G", False), (8, "C", True), (10, "C", True),
                        (12, "D", True), (14, "D", True)):
        parts.append((ins.strum(ins.guitar_voicing(sym), cache, rng, down=dn), st * e, 0.45))
    for st, m in ((0, 43), (2, 38), (4, 43), (6, 47), (8, 48), (12, 50)):
        parts.append((ins.bass_note(m, 1.5 * e, 1.0, rng=rng), st * e, 0.9))
    parts += [(ins.strum(ins.guitar_voicing("G"), cache, rng, spread=0.015), fin, 0.7),
              (ins.bass_note(43, 1.0, 1.0, rng=rng), fin, 1.0), (ins.bass_note(31, 1.0, 1.0, rng=rng), fin, 0.6),
              (ins.cymbal(rng, 1.0, 1.4), fin, 0.3), (ins.kick(rng, 1.0, "boom"), fin, 0.8),
              (ins.banjo_pluck(79, rng, 1.2), fin, 0.6), (ins.banjo_pluck(86, rng, 1.2), fin + 0.02, 0.5)]
    dur = fin + 1.1
    y = mix(*parts, dur=dur)
    return y * smoothstep((dur - tvec(len(y))) / 0.6)


def jingle_lose(rng):
    dur = 2.15
    n = ns(dur)
    t = tvec(n)
    notes = [(0.0, 0.36, 57), (0.42, 0.36, 56), (0.84, 1.2, 55)]
    semis = np.full(n, 57.0)
    w = np.zeros(n)
    amp = np.zeros(n)
    for i, (s0, d, m) in enumerate(notes):
        seg = (t >= s0) & (t < s0 + d + 0.06)
        tt = t[seg] - s0
        semis[seg] = m
        if i == 2:
            semis[seg] += 0.5 * smoothstep((tt - 0.25) / 0.3) * np.sin(TWO_PI * 5.5 * tt) - 1.0 * smoothstep((tt - 0.8) / 0.4)
        w[seg] = smoothstep(tt / 0.12) * smoothstep((d - tt) / 0.12)
        if i == 2:
            w[seg] *= 0.75 + 0.25 * np.sin(TWO_PI * 5.5 * tt)
        amp[seg] = smoothstep(tt / 0.03) * smoothstep((d + 0.05 - tt) / 0.08)
    f0 = midi_hz(semis)
    fm = [(450 + 750 * w, 150, 1.0), (1000 + 800 * w, 200, 0.7), (2500, 300, 0.35 * (0.3 + w)), (3500, 400, 0.12)]
    return formant_voice(n, f0, fm, rng, amp=amp, breath=0.08, drive=1.8, maxf=7000, jitter=0.003)


# ----------------------------------------------------------------------------- registry
# name: (fn, description, trigger, loop, suggested volume_db)
SFX = {
    "ui_move": (ui_move, "Tiny cursor tick", "Menu focus change", False, -10),
    "ui_confirm": (ui_confirm, "Bright banjo pluck (E6 + B5)", "Menu confirm", False, -6),
    "ui_back": (ui_back, "Lower, shorter banjo pluck (D5)", "Menu back / cancel", False, -6),
    "ui_join": (ui_join, "Happy G-B-D banjo arpeggio", "Player joins on character select", False, -4),
    "ui_ready": (ui_ready, "Two-tone rising bell ding", "Player locks in", False, -6),
    "ui_unready": (ui_unready, "Two-tone falling, darker ding", "Player un-readies", False, -8),
    "ui_start": (ui_start, "Banjo run into full-band G chord hit with cymbal", "Match start stinger", False, -2),
    "ui_pause": (ui_pause, "Two muffled chip blips, high to low", "Pause menu opens", False, -8),
    "countdown_beep": (countdown_beep, "880 Hz square beep", "Countdown 3, 2, 1", False, -6),
    "countdown_go": (countdown_go, "A-major chip chord hit + cymbal splash + kick", "Countdown GO", False, -3),
    "jump": (jump, "Rising boing with a whoosh", "Ground jump", False, -8),
    "air_jump": (air_jump, "Fluttery wing-flap whoosh", "Air / double jump", False, -8),
    "land": (land, "Soft thud", "Landing", False, -10),
    "land_heavy": (land_heavy, "Big thud with dust", "Landing from a fastfall or high drop", False, -6),
    "wall_cling": (wall_cling, "Short gritty scrape", "Grabbing a wall/ledge", False, -8),
    "fastfall": (fastfall, "Downward whoosh with falling whistle", "Fastfall input", False, -8),
    "step": (step, "Very quiet tiny tick", "Running footstep (per step)", False, -20),
    "swing_light": (swing_light, "Short whoosh", "Light attack start", False, -8),
    "swing_heavy": (swing_heavy, "Longer, lower whoosh", "Heavy attack release", False, -6),
    "hit_light": (hit_light, "Punchy cartoon thump", "Light attack connects", False, -4),
    "hit_heavy": (hit_heavy, "Crunchy impact with a pitch-down bonk", "Heavy attack connects", False, -2),
    "launch": (launch, "Slide-whistle fweeee rising", "Fighter launched by a strong hit", False, -5),
    "charge": (charge, "Endless rising Shepard wind-up with ratchet (loop)", "While holding a charge", True, -10),
    "charge_full": (charge_full, "Bright bell ding with sparkle", "Charge reaches max", False, -6),
    "stomp": (stomp, "Boomy ground thud with rumble tail", "Cow stomp", False, -3),
    "shockwave": (shockwave, "Whoomp", "Stomp shockwave expands", False, -5),
    "ram_charge": (ram_charge, "Galloping hoof rumble", "Ram charge attack", False, -5),
    "bellyflop": (bellyflop, "Fleshy splat-thud", "Pig bellyflop lands", False, -4),
    "peck": (lambda r: peck(r, 2600), "Tiny sharp tick", "Chicken peck", False, -8),
    "peck_2": (lambda r: peck(r, 3100), "Tiny sharp tick, higher", "Chicken peck (variant)", False, -8),
    "peck_3": (lambda r: peck(r, 2200), "Tiny sharp tick, lower", "Chicken peck (variant)", False, -8),
    "kick": (kick_sfx, "Sharp thwack", "Horse back-kick connects", False, -4),
    "headbutt": (headbutt, "Hollow coconut clonk", "Goat/ram headbutt connects", False, -4),
    "dizzy": (dizzy, "Cartoon birdies tweeting (loop)", "While a fighter is stunned", True, -10),
    "grab": (grab, "Grippy 'hup' pop", "Grab / pick up a fighter", False, -6),
    "throw": (throw, "Whoosh", "Throw release", False, -6),
    "catch": (catch, "Smack-pop", "Catching a thrown prop", False, -5),
    "bounce": (bounce, "Jaw-harp boing", "Bouncing off a bumper/haybale", False, -6),
    "whiff": (whiff, "Tiny air swipe", "Attack misses", False, -10),
    "ko_blast": (ko_blast, "Cartoon explosion boom with debris crackle", "Ring-out KO blast", False, 0),
    "ko_star": (ko_star, "Distant twinkle ping with echo", "KO off the top of the screen", False, -6),
    "respawn": (respawn, "Poof plus ascending sparkle", "Respawn platform appears", False, -5),
    "last_stock": (last_stock, "Tense tritone two-note warning", "A player drops to last stock", False, -5),
    "sudden_death": (sudden_death, "Cartoony siren wobble", "Sudden death begins", False, -4),
    "applause": (applause, "Crowd applause swell and decay", "Match end, big KO", False, -6),
    "crowd_ooh": (None, "", "", False, -6),  # filled from voices
    "airhorn": (airhorn, "Hype air horn, three blasts", "MC Hayseed hype, first blood, match win", False, -6),
    "record_scratch": (record_scratch, "DJ record scratch", "Comedic interrupt (self-KO, sudden stop)", False, -6),
    "prop_pickup": (prop_pickup, "Pop", "Prop picked up", False, -6),
    "hay_hit": (hay_hit, "Crunchy straw rustle-thump", "Haybale hits something", False, -5),
    "hay_break": (hay_break, "Straw burst", "Haybale breaks", False, -4),
    "metal_clang": (metal_clang, "Pitchfork tang with long ring", "Pitchfork hits metal/fighter", False, -5),
    "fork_stick": (fork_stick, "Wooden thunk with handle twang", "Pitchfork sticks into wood/ground", False, -5),
    "milk_splash": (milk_splash, "Liquid splash with droplets", "Milk pail spills/hits", False, -5),
    "egg_crack": (egg_crack, "Crack plus a small wet splat", "Egg breaks", False, -5),
    "pumpkin_smash": (pumpkin_smash, "Hollow squelch", "Pumpkin smashes", False, -4),
    "bees": (bees, "Angry buzzing swarm (loop)", "Bee swarm active", True, -8),
    "hive_break": (hive_break, "Papery crunch into rising buzz", "Beehive breaks", False, -4),
    "horseshoe_ring": (horseshoe_ring, "Metal ting with lucky shimmer", "Horseshoe lands/rings a peg", False, -6),
    "horseshoe_whirr": (horseshoe_whirr, "Spinning whirr (loop)", "Horseshoe in flight", True, -10),
    "tractor_horn": (tractor_horn, "Goofy two-tone honk honk", "Tractor hazard warning", False, -4),
    "tractor_engine": (tractor_engine, "Chugging diesel putt-putt (loop)", "Tractor hazard driving", True, -10),
    "silo_burst": (silo_burst, "Pressure whoosh then pouring grain hiss", "Silo grain burst event", False, -4),
    "lantern_creak": (lantern_creak, "Rope creak", "Hanging lantern swings", False, -10),
    "lantern_crash": (lantern_crash, "Glass-and-metal crash", "Lantern falls and breaks", False, -4),
    "hose_spray": (hose_spray, "Water hiss (loop)", "Hose hazard spraying", True, -10),
    "mud_squelch": (mud_squelch, "Wet shlorp", "Walking/landing in mud", False, -8),
    "wind_gust": (wind_gust, "Whoosh swell", "Wind gust stage event", False, -6),
    "windmill_creak": (windmill_creak, "Big wooden creak", "Windmill blades turn / stage shift", False, -6),
    "jingle_round_win": (jingle_round_win, "2 s banjo lick resolving on G", "Round won", False, -4),
    "jingle_match_win": (jingle_match_win, "Triumphant fiddle/banjo fanfare in G", "Match won (before results)", False, -3),
    "jingle_lose": (jingle_lose, "Comic wah-wah-wahhh trombone", "Losing player / self-KO gag", False, -4),
}
