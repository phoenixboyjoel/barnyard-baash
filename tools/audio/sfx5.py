"""Expansion 4 sound effects (2026-09-29): slingshot, leaf blower, corn cannon, pie, ghosts, the egg drop,
the cursed perk card, the lucky clover and the jetpack. New module so every existing file stays
byte-identical. Loops follow the sfx2 rules: whole-cycle oscillators, circular filtering, periodic
modulation and events wrapped modulo the loop length."""
from __future__ import annotations

import numpy as np

from .dsp import (SR, TWO_PI, curve, curve_exp, filt, midi_hz, ns, place, pulse, res, saw, sat, smooth_noise,
                  smoothstep, stft_filter, tvec)
from .sfx import _bloop, clicks, mix, nz, pk, poisson_times, whoosh
from .sfx2 import periodic, pnoise
from .sfx3 import _bu, _glide_whistle, _lp_sweep, _md, _sw, _tail, _verb
from .voices import formant_voice


# ----------------------------------------------------------------------------- slingshot
def slingshot_twang(rng):
    """Rubber band 'thwung' (pitch sagging, band flapping on the fork), the release snap, a whip of air."""
    dur = 0.3
    n = ns(0.25)
    t = tvec(n)
    f = curve_exp(t, [(0, 240), (0.03, 175), (0.25, 150)])
    band = filt(pulse(f, n, 0.22, rng.random()), ("hp", 90, 2), ("peak", 700, 4.0, 1.5), ("lp", 1800, 2))
    band = _tail(band * (0.7 + 0.3 * np.sin(TWO_PI * 38 * t)) * np.exp(-t / 0.07) * smoothstep(t / 0.001))
    snap = _bu(rng, 0.006, 0.0012, ("hp", 2000, 2))
    whip = whoosh(rng, 0.12, [(0, 1500), (0.12, 6000)], peak=0.3, bw=0.7)
    y = mix((pk(band), 0, 1.0), (pk(snap), 0, 0.55), (pk(whip), 0.008, 0.45), dur=dur)
    return y * smoothstep((dur - tvec(len(y))) / 0.04)


def pebble_hit(rng):
    """Small hard stone tock, then two tiny bounces."""
    tock = _md(0.1, [(2650, 0.012, 1.0), (4380, 0.008, 0.6), (6900, 0.005, 0.35), (1150, 0.015, 0.4)], rng)
    click = _bu(rng, 0.004, 0.0008, ("hp", 3000, 2))
    body = _bu(rng, 0.03, 0.006, ("bp", 900, 1.0))

    def bounce():
        f = rng.uniform(2900, 3400)
        return _md(0.05, [(f, 0.007, 1.0), (f * 1.68, 0.004, 0.5)], rng)

    return mix((tock, 0, 1.0), (pk(click), 0, 0.6), (pk(body), 0, 0.4), (bounce(), 0.075, 0.3), (bounce(), 0.125, 0.15),
               dur=0.2)


# ----------------------------------------------------------------------------- leaf blower
def _whole(f):
    """Scale a frequency track so it spans a whole number of cycles (keeps a loop seamless)."""
    f = np.asarray(f, dtype=float)
    total = f.sum() / SR
    return f * (max(1, round(total)) / total)


def _two_stroke(f, rng, circular):
    """Small two-stroke engine on a firing-rate track f (Hz): exhaust pulses through muffler resonances,
    a combustion rasp on every firing, cycle-to-cycle roughness, and the fan's 14-blade whine.
    Returns (exhaust, rasp, whine). circular=True keeps everything periodic over len(f)."""
    n = len(f)
    cyc = np.concatenate(([0.0], np.cumsum(f[:-1]))) / SR  # firing phase in cycles, same convention as saw()
    ex = saw(f, n) + 0.6 * pulse(f, n, 0.2)
    ex = filt(ex, ("hp", 60, 2), ("peak", 380, 8.0, 2.0), ("peak", 950, 5.0, 2.0), ("lp", 2600, 2), circular=circular)
    k = max(1, int(round(cyc[-1] + f[-1] / SR)))
    rough = 1.0 + 0.2 * np.clip(rng.standard_normal(k), -2, 2)
    g = rough[np.floor(cyc).astype(int) % k]
    fire = (0.5 + 0.5 * np.cos(TWO_PI * cyc)) ** 6
    noise = pnoise(n, rng, ("bp", 2200, 0.6)) if circular else nz(rng, n, ("bp", 2200, 0.6))
    whine = np.sin(TWO_PI * 14 * cyc) + 0.3 * np.sin(TWO_PI * 28 * cyc)
    return pk(ex) * g, pk(noise) * fire * g, whine


def leaf_blower_loop(rng):  # seamless 1.0 s loop, ~118 firings/s
    """Revving two-stroke roar with fan whine and a steady rush of air."""
    T = 1.0
    n = ns(T)
    t = tvec(n)
    f = _whole(118.0 * (1 + 0.012 * periodic(t, T, 2, rng.uniform(0, 6)) + 0.006 * periodic(t, T, 5, rng.uniform(0, 6))))
    ex, rasp, whine = _two_stroke(f, rng, circular=True)
    air = pnoise(n, rng, ("hp", 500, 2), ("peak", 2500, 3.0, 0.7), ("lp", 9000, 1)) * (1 + 0.08 * periodic(t, T, 3, 0.4))
    return 0.8 * ex + 0.35 * rasp + 0.08 * whine + 0.45 * pk(air)


def leaf_blower_start(rng):
    """Pull cord: rope whizz over a ratchet and compression chugs, two pops, then the engine sputters,
    catches and revs up. The last 60 ms fade, so start the loop about 0.5 s in to overlap."""
    dur = 0.6
    n = ns(dur)
    t = tvec(n)
    fc = np.interp(t, [0, 0.2, dur], [900, 3000, 3000])
    rope = stft_filter(rng.standard_normal(n), lambda tc, fq: res(fq, np.interp(tc[:, 0], t, fc)[:, None], 800),
                       nfft=512, hop=128)
    rope *= curve(t, [(0, 0), (0.01, 0.8), (0.18, 1.0), (0.24, 0), (dur, 0)])
    rate = curve(t, [(0, 50), (0.2, 160), (0.22, 160), (0.23, 0), (dur, 0)])
    fire = np.nonzero(np.diff(np.floor(np.cumsum(rate) / SR + 0.999)) > 0)[0] / SR
    ratchet = clicks(rng, n, fire, rng.uniform(0.5, 1.0, len(fire)), lo=2000, hi=8000, dur=0.002)
    chugs = [(mix((_sw([(0, 140), (0.04, 70)], 0.1, 0.025), 0, 1.0), (pk(_bu(rng, 0.05, 0.012, ("bp", 600, 1.0))), 0, 0.4)),
              x, g) for x, g in ((0.03, 0.6), (0.1, 0.75), (0.155, 0.85), (0.2, 0.9))]
    pops = [(mix((pk(_bu(rng, 0.04, 0.008, ("lp", 1200, 2))), 0, 1.0), (pk(_bu(rng, 0.004, 0.001, ("hp", 2500, 2))), 0, 0.4)),
             x, g) for x, g in ((0.24, 0.7), (0.275, 0.85))]
    f = curve(t, [(0, 30), (0.28, 30), (0.34, 55), (0.42, 105), (0.5, 128), (dur, 120)])
    ex, rasp, whine = _two_stroke(f, rng, circular=False)
    env = curve(t, [(0, 0), (0.27, 0), (0.29, 0.5), (0.31, 0.15), (0.33, 0.6), (0.36, 0.3), (0.39, 0.85), (0.45, 1.0),
                    (0.54, 1.0), (dur, 0)])
    air = nz(rng, n, ("hp", 500, 2), ("peak", 2500, 3.0, 0.7), ("lp", 9000, 1)) * curve(t, [(0, 0), (0.3, 0), (0.5, 1.0),
                                                                                           (dur, 0.9)])
    engine = (0.8 * ex + 0.35 * rasp + 0.08 * whine) * env + 0.45 * pk(air) * smoothstep((dur - t) / 0.06)
    return mix((pk(rope), 0, 0.35), (pk(ratchet), 0, 0.3), *chugs, *pops, (engine, 0, 1.0), dur=dur)


# ----------------------------------------------------------------------------- corn cannon
def corn_cannon_boom(rng):
    """Comedic air cannon: a muffled 'FOOMP' (puff, hollow barrel 'oomp', thump) and a little rising whistle."""
    dur = 0.6
    m = ns(0.3)
    tm = tvec(m)
    puff = _tail(_lp_sweep(m, [(0, 2500), (0.2, 300), (0.3, 250)], rng) * smoothstep(tm / 0.003) * np.exp(-tm / 0.08))
    f = curve_exp(tm, [(0, 170), (0.12, 80), (0.3, 70)])
    ph = TWO_PI * np.cumsum(f) / SR
    oomp = _tail(sat((np.sin(ph) + 0.35 * np.sin(2 * ph)) * np.exp(-tm / 0.1) * smoothstep(tm / 0.004) * 1.5, 1.5))
    barrel = _tail(filt(rng.standard_normal(m), ("bp", 230, 3.0)) * np.exp(-tm / 0.09) * smoothstep(tm / 0.003))
    foomp = filt(mix((pk(puff), 0, 0.8), (oomp, 0, 1.0), (pk(barrel), 0, 0.45), dur=0.32), ("lp", 1600, 2))
    wh = _glide_whistle(rng, 0.5, [(0, 1000), (0.35, 1900), (0.5, 2000)], vib=(8.0, 0.01), breath=0.25,
                        level_pts=[(0, 0), (0.03, 0.6), (0.35, 0.5), (0.5, 0)])
    y = mix((pk(foomp), 0, 1.0), (wh, 0.08, 0.3), dur=dur)
    return y * smoothstep((dur - tvec(len(y))) / 0.06)


def popcorn_burst(rng):
    """Soft blast, then a flurry of popcorn pops that thins out."""
    dur = 0.7
    m = ns(0.4)
    tm = tvec(m)
    blast = _tail(_lp_sweep(m, [(0, 3000), (0.4, 300)], rng) * smoothstep(tm / 0.003) * np.exp(-tm / 0.08))
    thump = _sw([(0, 110), (0.1, 50)], 0.3, 0.06)
    ts = poisson_times(rng, lambda x: 220 * smoothstep((x - 0.02) / 0.03) * np.exp(-np.maximum(x - 0.1, 0) / 0.25),
                       dur - 0.03, 220)
    pops = []
    for x in ts:
        fp = rng.uniform(900, 2600)
        p = _md(0.04, [(fp, 0.006, 1.0), (fp * 1.7, 0.004, 0.4)], rng)
        p[:ns(0.001)] += pk(nz(rng, ns(0.001), ("hp", 2000, 2))) * 0.6
        pops.append((p, x, rng.uniform(0.4, 1.0)))
    y = mix((pk(blast), 0, 0.6), (thump, 0, 0.5), *pops, dur=dur)
    return y * smoothstep((dur - tvec(len(y))) / 0.05)


# ----------------------------------------------------------------------------- pie
def pie_splat(rng):
    """Cream pie in the face: a wet slap, a squelch closing down, a soft thud, flecks and a slow slide."""
    dur = 0.4
    n = ns(dur)
    t = tvec(n)
    slap = _bu(rng, 0.03, 0.006, ("bp", 1300, 0.8))
    cream = stft_filter(rng.standard_normal(n),
                        lambda tc, f: res(f, np.interp(tc[:, 0], [0, 0.08, 0.3], [1800, 700, 380])[:, None], 300),
                        nfft=512, hop=128)
    cream *= (0.55 + 0.45 * np.sin(TWO_PI * 32 * t + 2.0 * smooth_noise(n, 6.0, rng))) * smoothstep(t / 0.003)
    cream *= np.exp(-t / 0.07)
    thud = _sw([(0, 150), (0.06, 70)], 0.2, 0.04)
    flecks = [(_tail(_bloop(rng, rng.uniform(500, 1400), rng.uniform(0.015, 0.03)), 0.008), x, rng.uniform(0.1, 0.25))
              for x in np.sort(rng.uniform(0.05, 0.25, 5))]
    slide = filt(rng.standard_normal(n), ("bp", 420, 1.5)) * (0.5 + 0.5 * np.sin(TWO_PI * 12 * t))
    slide *= curve(t, [(0, 0), (0.12, 0), (0.18, 1.0), (dur, 0)])
    y = mix((pk(slap), 0, 0.9), (pk(cream), 0, 1.0), (thud, 0, 0.5), *flecks, (pk(slide), 0, 0.12), dur=dur)
    return y * smoothstep((dur - t) / 0.05)


# ----------------------------------------------------------------------------- ghosts
def ghost_woo(rng):
    """Silly cartoon ghost 'wooOOoo': an 'oo' that opens and swoops up, then sinks, with a wide wobble,
    a slightly detuned twin and a theremin-like sine underneath."""
    dur = 0.9
    n = ns(0.8)
    t = tvec(n)
    k = curve(t, [(0, 0), (0.15, 0.3), (0.42, 1.0), (0.7, 0.3), (0.8, 0.1)])
    semis = curve(t, [(0, 0), (0.42, 8.5), (0.75, 1.0), (0.8, 0.5)])
    f0 = 280.0 * 2.0 ** ((semis + 0.6 * smoothstep((t - 0.1) / 0.2) * np.sin(TWO_PI * 5.2 * t)) / 12.0)
    fm = [(320 + 180 * k, 90, 1.0), (800 + 150 * k, 110, 0.5), (2300, 200, 0.08), (3300, 280, 0.03)]
    amp = (0.15 + 0.85 * smoothstep(t / 0.08)) * smoothstep(t / 0.01) * curve(t, [(0, 0.5), (0.42, 1.0), (0.8, 0.6)])
    amp *= smoothstep((0.8 - t) / 0.25)
    v1 = formant_voice(n, f0, fm, rng, amp=amp, source="saw", breath=0.35, jitter=0.004, shimmer=0.03, maxf=6000)
    v2 = formant_voice(n, f0 * 1.006, fm, rng, amp=amp, source="saw", breath=0.2, jitter=0.004, shimmer=0.03, maxf=6000)
    sine = np.sin(TWO_PI * np.cumsum(f0) / SR) * amp
    y = mix((pk(v1 + 0.7 * v2), 0, 1.0), (sine, 0, 0.3), dur=dur)
    return _verb(y, 1.3, 91, 0.3) * smoothstep((dur - tvec(len(y))) / 0.12)


def ghost_boo(rng):
    """Cheeky cartoon 'BOO!': lips part from a 'b' into an 'oo' that jumps up in pitch."""
    dur = 0.4
    n = ns(0.36)
    t = tvec(n)
    f0 = curve(t, [(0, 240), (0.03, 330), (0.12, 400), (0.25, 360), (0.36, 290)])
    k = smoothstep(t / 0.035)
    fm = [(200 + 170 * k, 80, 1.0), (650 + 200 * k, 100, 0.6), (2300, 180, 0.15), (3200, 250, 0.05)]
    amp = (0.25 + 0.75 * smoothstep((t - 0.012) / 0.02)) * smoothstep(t / 0.004) * smoothstep((0.36 - t) / 0.12)
    v = formant_voice(n, f0, fm, rng, amp=amp, source="saw", breath=0.15, sub=0.15, jitter=0.01, drive=2.5, maxf=7000)
    lips = _bu(rng, 0.015, 0.004, ("lp", 900, 2))
    y = mix((v, 0, 1.0), (pk(lips), 0.012, 0.35), dur=dur)
    return _verb(y, 0.8, 92, 0.15) * smoothstep((dur - tvec(len(y))) / 0.06)


# ----------------------------------------------------------------------------- perks and luck
def egg_drop(rng):
    """Short falling whistle, egg-sized: higher and quicker than the falling cow."""
    return _glide_whistle(rng, 0.5, [(0, 2900), (0.05, 2950), (0.5, 1250)], vib=(9.0, 0.01), breath=0.2,
                          level_pts=[(0, 0), (0.01, 0.6), (0.4, 0.95), (0.47, 1.0), (0.5, 0)])


def _organ(rng, midi, dur):
    """Haunted-house organ note: pulse and saw through a boxy filter, with a tremulant."""
    n = ns(dur + 0.2)
    t = tvec(n)
    f = float(midi_hz(midi)) * (1 + 0.003 * np.sin(TWO_PI * 5.5 * t))
    y = pulse(f, n, 0.3, rng.random()) + 0.5 * saw(f * 1.004, n, rng.random())
    y = filt(y, ("hp", 60, 2), ("peak", 900, 3.0, 1.5), ("lp", 2800, 2))
    env = smoothstep(t / 0.015) * (0.8 + 0.2 * np.exp(-t / 0.1)) * smoothstep((dur + 0.15 - t) / 0.2)
    return y * env * (1 - 0.22 * (0.5 + 0.5 * np.sin(TWO_PI * 6.5 * t)))


def _gong(rng, dur):
    """Small gong: a strong low hum and a cloud of inharmonic partials, the high ones blooming late (the shimmer)."""
    n = ns(dur)
    t = tvec(n)
    y = np.sin(TWO_PI * 110 * t + rng.uniform(0, TWO_PI)) * np.exp(-t / 1.2) * 1.2
    for fp in np.exp(rng.uniform(np.log(160), np.log(5500), 36)):
        tau = float(np.interp(fp, [160, 5500], [1.4, 0.35])) * rng.uniform(0.7, 1.3)
        bloom = smoothstep(t / (0.02 + 0.25 * fp / 5500))
        y += (160 / fp) ** 0.5 * rng.uniform(0.5, 1.0) * np.exp(-t / tau) * bloom * np.sin(TWO_PI * fp * t + rng.uniform(0, TWO_PI))
    thump = _bu(rng, 0.05, 0.01, ("lp", 400, 2))
    y[:len(thump)] += 0.8 * pk(thump) * np.max(np.abs(y[:ns(0.05)]))
    return y * smoothstep(t / 0.002)


def cursed_card(rng):
    """Spooky-fun sting: a haunted-organ C minor 6 stab over a low pedal, a gong with late shimmer and a
    little wobbling 'woo' curling down."""
    dur = 0.8
    chord = sum(_organ(rng, m, 0.45) * g for m, g in ((36, 0.6), (48, 0.8), (55, 0.8), (60, 0.9), (63, 1.0), (69, 0.9)))
    m = ns(0.4)
    tm = tvec(m)
    fw = curve_exp(tm, [(0, 1200), (0.4, 700)]) * 2.0 ** (0.5 * np.sin(TWO_PI * 6.0 * tm) / 12.0)
    woo = _tail(np.sin(TWO_PI * np.cumsum(fw) / SR) * smoothstep(tm / 0.04) * smoothstep((0.4 - tm) / 0.15))
    y = mix((pk(chord), 0, 1.0), (pk(_gong(rng, dur)), 0, 0.6), (woo, 0.12, 0.2), dur=dur)
    return _verb(y, 1.3, 93, 0.25) * smoothstep((dur - tvec(len(y))) / 0.2)


def lucky(rng):
    """Sparkly 'ti-TING' (E6 up to B6) with a scatter of glints and a shimmer."""
    dur = 0.4

    def chime(f, d, tau):
        return _md(d, [(f, tau, 1.0), (2.756 * f, 0.3 * tau, 0.3), (5.404 * f, 0.1 * tau, 0.1), (2.0 * f, 0.5 * tau, 0.15)],
                   rng)

    glints = [(_md(0.08, [(fg, rng.uniform(0.02, 0.05), 1.0)], rng), x, rng.uniform(0.15, 0.35))
              for fg, x in zip(rng.uniform(4500, 9000, 10), np.sort(rng.uniform(0.03, 0.25, 10)))]
    n = ns(dur)
    t = tvec(n)
    shim = nz(rng, n, ("hp", 7000, 2)) * curve(t, [(0, 0), (0.05, 0.6), (dur, 0)]) * (0.5 + 0.5 * np.sin(TWO_PI * 22 * t))
    y = mix((chime(1318.5, 0.3, 0.1), 0, 0.7), (chime(1975.5, 0.33, 0.2), 0.07, 1.0), *glints, (pk(shim), 0, 0.05),
            dur=dur)
    return y * smoothstep((dur - t) / 0.06)


# ----------------------------------------------------------------------------- jetpack
def jetpack_loop(rng):  # seamless 0.8 s loop
    """Small rocket: bright hiss, a mid roar and low rumble pulsing with the thrust, and a few sparks."""
    T = 0.8
    n = ns(T)
    t = tvec(n)
    hiss = pnoise(n, rng, ("hp", 1800, 2), ("peak", 4200, 4.0, 0.9), ("lp", 12000, 1))
    roar = pnoise(n, rng, ("bp", 600, 0.7))
    rumble = pnoise(n, rng, ("lp", 140, 2))
    flutter = 1 + 0.18 * periodic(t, T, 20, rng.uniform(0, 6)) + 0.1 * periodic(t, T, 33, rng.uniform(0, 6))
    drift = 1 + 0.08 * periodic(t, T, 1, rng.uniform(0, 6))
    sparks = clicks(rng, n, rng.uniform(0, T, 60), rng.uniform(0.1, 0.6, 60), lo=2500, hi=9000, dur=0.002, wrap=True)
    return 0.55 * pk(hiss) * drift + 0.5 * pk(roar) * flutter + 0.45 * pk(rumble) * flutter + 0.18 * pk(sparks)


# name: (fn, description, trigger, loop, suggested volume_db)
SFX5 = {
    "slingshot_twang": (slingshot_twang, "Rubber-band thwung with a whip of air", "Slingshot fires a pebble", False, -6),
    "pebble_hit": (pebble_hit, "Small hard stone tock with two tiny bounces", "Pebble hits something", False, -8),
    "leaf_blower_loop": (leaf_blower_loop, "Two-stroke roar, fan whine and air rush (loop)", "Leaf blower running",
                         True, -12),
    "leaf_blower_start": (leaf_blower_start, "Pull-cord rattle, sputter, engine catches and revs",
                          "Leaf blower starts (start the loop ~0.5 s in)", False, -6),
    "corn_cannon_boom": (corn_cannon_boom, "Muffled comedic FOOMP with a little rising whistle", "Corn cannon fires",
                         False, -3),
    "popcorn_burst": (popcorn_burst, "Soft blast, then a flurry of popcorn pops", "Corn cannon shot explodes", False, -4),
    "pie_splat": (pie_splat, "Wet cream splat with a squelchy slide", "Pie hits", False, -5),
    "ghost_woo": (ghost_woo, "Silly wobbling ghost 'wooOOoo'", "Knocked-out player becomes a ghost", False, -6),
    "ghost_boo": (ghost_boo, "Cheeky cartoon 'BOO!'", "Ghost says boo", False, -4),
    "egg_drop": (egg_drop, "Short falling whistle", "Egg dropped (Egg Layer)", False, -8),
    "cursed_card": (cursed_card, "Haunted-organ C minor 6 stab with gong shimmer", "Cursed perk card picked", False, -4),
    "lucky": (lucky, "Sparkly ti-TING chime with glints", "Lucky clover makes a hit miss", False, -6),
    "jetpack_loop": (jetpack_loop, "Small rocket hiss and pulsing rumble (loop)", "Jetpack thrusting", True, -12),
}
