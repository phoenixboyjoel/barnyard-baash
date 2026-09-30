"""Expansion 3 sound effects (2026-09-29): Pumpkin Patch crows, Frozen Pond icicles, the Silo hatch and grain,
Hay Wagon road hazards and the wagon loop, the Chicken Coop hen, and the round-intro stings (modifier reveal,
classic round). New module so every existing file stays byte-identical. The loop follows the sfx2 rules:
circular filtering, periodic modulation and events wrapped modulo the loop length."""
from __future__ import annotations

import numpy as np

from . import instruments as ins
from .dsp import SR, TWO_PI, curve, curve_exp, midi_hz, ns, place, sat, smooth_noise, smoothstep, tvec
from .sfx import _stick_slip, clicks, mix, nz, pk, poisson_times, whoosh
from .sfx2 import periodic, pnoise
from .sfx3 import _brass, _bu, _md, _sw, _tail, _verb
from .voices import _bkaw, formant_voice


# ----------------------------------------------------------------------------- Pumpkin Patch: crows
def _caw(rng, dur=0.34, f=520.0):
    """Raspy crow 'CAAW': a pinched bright 'caa' closing to 'aw', period-doubled and amplitude-roughened."""
    n = ns(dur + 0.04)
    t = tvec(n)
    f0 = f * curve(t, [(0, 0.82), (0.035, 1.06), (0.45 * dur, 1.0), (dur, 0.8), (dur + 0.04, 0.74)])
    k = smoothstep((t - 0.04) / (0.7 * dur))
    fm = [(1250 - 300 * k, 280, 1.0), (1750 - 350 * k, 320, 0.85), (2800 - 200 * k, 450, 0.4), (4000, 650, 0.15)]
    amp = smoothstep(t / 0.01) * (1.0 - 0.3 * k) * smoothstep((dur - t) / (0.35 * dur))
    y = formant_voice(n, f0, fm, rng, amp=amp, source="pulse", duty=0.25, breath=0.6, sub=0.55, rough=(88.0, 0.6),
                      jitter=0.04, shimmer=0.2, drive=4.5, nasal=[(2200, 300, 0.5)], maxf=9500)
    return _tail(y, 0.01)


def crow_caw(rng):
    dur = 0.5
    y = mix((_caw(rng, 0.34, 520.0), 0, 1.0), dur=dur)
    return _verb(y, 0.6, 71, 0.12) * smoothstep((dur - tvec(len(y))) / 0.1)


def crow_caw_2(rng):
    """'Caw-CAW': a short caw, then a longer one a little lower."""
    dur = 0.78
    y = mix((_caw(rng, 0.24, 560.0), 0, 0.85), (_caw(rng, 0.32, 505.0), 0.31, 1.0), dur=dur)
    return _verb(y, 0.6, 72, 0.12) * smoothstep((dur - tvec(len(y))) / 0.1)


# ----------------------------------------------------------------------------- Frozen Pond: icicles
def _ice_ping(rng, f, tau):
    return _md(0.12, [(f, tau, 1.0), (f * rng.uniform(1.35, 1.8), 0.4 * tau, 0.45),
                      (f * rng.uniform(2.1, 2.7), 0.2 * tau, 0.2)], rng)


def icicle_snap(rng):
    """Micro-fracture clicks, the dispersive 'pew' of cracking ice, the icicle ringing as it breaks free."""
    dur = 0.3
    n = ns(dur)
    t = tvec(n)
    crack = np.zeros(n)
    for x, a in ((0.0, 1.0), (0.0035, 0.6), (0.009, 0.8), (0.016, 0.35)):
        place(crack, _bu(rng, 0.006, 0.0012, ("hp", 2500, 2)), ns(x), a)
    m = ns(0.03)
    tm = tvec(m)
    pew = np.sin(TWO_PI * np.cumsum(curve_exp(tm, [(0, 7500), (0.03, 1800)])) / SR) * np.exp(-tm / 0.008)
    pew = _tail(pew * smoothstep(tm / 0.0005), 0.005)
    ring = _md(0.25, [(3150, 0.05, 1.0), (5230, 0.035, 0.6), (7900, 0.02, 0.35), (1720, 0.06, 0.4),
                      (10600, 0.01, 0.15)], rng)
    body = _bu(rng, 0.03, 0.006, ("bp", 1400, 1.0))
    ts = 0.03 + rng.uniform(0, 0.12, 5)
    bits = clicks(rng, n, ts, rng.uniform(0.1, 0.35, 5), lo=4000, hi=12000, dur=0.002)
    y = mix((pk(crack), 0, 1.0), (pew, 0.001, 0.45), (ring, 0.004, 0.5), (pk(body), 0, 0.35), (pk(bits), 0, 0.3),
            dur=dur)
    return y * smoothstep((dur - t) / 0.05)


def icicle_shatter(rng):
    """Bright crack and a small thunk, then a spray of glassy shards tinkling down."""
    dur = 0.5
    n = ns(dur)
    t = tvec(n)
    hit = mix((_bu(rng, 0.02, 0.004, ("hp", 1500, 2)), 0, 1.0), (_sw([(0, 420), (0.05, 180)], 0.08, 0.02), 0, 0.45),
              (_bu(rng, 0.08, 0.02, ("bp", 2500, 0.8)), 0, 0.5))
    shards = np.zeros(n)
    ts = poisson_times(rng, lambda x: 700 * np.exp(-x / 0.06) + 60 * np.exp(-x / 0.25), dur - 0.06, 760)
    for x in ts:
        p = _ice_ping(rng, rng.uniform(2800, 9500), rng.uniform(0.015, 0.07))
        place(shards, p, ns(x), rng.uniform(0.15, 1.0) * (1.0 if x < 0.08 else 0.6))
    tinks = [(_ice_ping(rng, rng.uniform(3000, 6500), 0.06), x, rng.uniform(0.35, 0.6))
             for x in (0.13, 0.19, 0.27, 0.36)]
    crunch = _bu(rng, 0.2, 0.05, ("bp", 4500, 0.7))
    y = mix((pk(hit), 0, 1.0), (pk(shards), 0.004, 0.7), *tinks, (pk(crunch), 0, 0.4), dur=dur)
    return y * smoothstep((dur - t) / 0.08)


# ----------------------------------------------------------------------------- Silo: hatch and grain
def grain_pour(rng):
    """A rushing stream of dry grain: broadband rush, dense granular crackle, a soft pile-up underneath."""
    dur = 1.4
    n = ns(dur)
    t = tvec(n)
    level = curve(t, [(0, 0), (0.004, 0.35), (0.08, 1.0), (1.05, 0.9), (dur, 0.0)])
    flow = 1.0 + 0.18 * smooth_noise(n, 10.0, rng)
    rush = nz(rng, n, ("hp", 700, 2), ("peak", 2800, 4.0, 0.8), ("lp", 7500, 2))
    hiss = nz(rng, n, ("hp", 4000, 2), ("lp", 11000, 1))
    pile = nz(rng, n, ("bp", 350, 1.0))
    ts = poisson_times(rng, lambda x: 2600 * np.interp(x, t, level), dur, 2600)
    crackle = clicks(rng, n, ts, rng.uniform(0.2, 1.0, len(ts)) ** 2, tmpl_count=24, lo=1500, hi=9000, dur=0.003)
    return (0.8 * pk(rush) + 0.25 * pk(hiss) + 0.35 * pk(pile)) * level * flow + 0.55 * pk(crackle)


def hatch_clank(rng):
    """Latch 'k-chk', a short squealing hinge, then the steel hatch clanks against its stop and rattles."""
    dur = 0.4
    t = tvec(ns(dur))

    def latch():
        return _md(0.03, [(3900, 0.006, 1.0), (6100, 0.004, 0.5), (2300, 0.008, 0.4)], rng)

    cr = _stick_slip(rng, 0.13, [(0, 70), (0.07, 190), (0.13, 150)], [(1450, 6, 1.0), (2650, 7, 0.6), (4100, 8, 0.3)])
    cr = pk(cr) * curve(tvec(len(cr)), [(0, 0), (0.015, 1), (0.11, 0.9), (0.13, 0)])
    clank = _md(0.23, [(265, 0.12, 1.0), (268.5, 0.11, 0.6), (710, 0.07, 0.7), (1330, 0.05, 0.5), (2170, 0.035, 0.4),
                       (3420, 0.02, 0.25)], rng)
    hitc = _bu(rng, 0.012, 0.002, ("hp", 2000, 1))
    thud = _sw([(0, 120), (0.05, 60)], 0.15, 0.035)
    rattle = _md(0.12, [(710, 0.03, 1.0), (1330, 0.02, 0.6), (2170, 0.015, 0.4)], rng)
    y = mix((latch(), 0, 0.5), (latch(), 0.028, 0.4), (cr, 0.04, 0.45), (clank, 0.17, 1.0), (pk(hitc), 0.17, 0.5),
            (thud, 0.17, 0.6), (rattle, 0.245, 0.3), dur=dur)
    return sat(pk(y) * 1.2, 1.3) * smoothstep((dur - t) / 0.06)


# ----------------------------------------------------------------------------- Hay Wagon
def _road_clop(rng, f):
    """A shod hoof on a packed dirt road: hollow knock, a little thump, a puff of grit."""
    k = _md(0.1, [(f, 0.018, 1.0), (f * 1.55, 0.012, 0.5), (f * 2.45, 0.007, 0.3), (f * 0.5, 0.03, 0.35)], rng)
    k[:ns(0.0015)] += pk(nz(rng, ns(0.0015), ("hp", 2500, 2))) * 0.35
    th = _sw([(0, 140), (0.05, 70)], 0.12, 0.025)
    dirt = _bu(rng, 0.05, 0.012, ("bp", 1800, 0.8))
    return mix((k, 0, 0.8), (th, 0, 0.5), (pk(dirt), 0, 0.2))


def _axle_squeak(rng, dur=0.3):
    """Dry wooden axle: a stick-slip squeal that rises and falls once per wheel turn."""
    y = _stick_slip(rng, dur, [(0, 110), (0.5 * dur, 260), (dur, 150)], [(720, 4, 1.0), (1650, 5, 0.6), (2650, 6, 0.3)])
    return pk(y) * curve(tvec(len(y)), [(0, 0), (0.06, 0.8), (0.5 * dur, 1.0), (dur, 0)])


def wagon_loop(rng):  # seamless 2.0 s loop
    """Steady trot (clip-clop pairs, four per loop), one axle squeak per wheel turn, road rumble,
    gravel, board rattle and a faint harness jingle on the 'clip'."""
    T = 2.0
    n = ns(T)
    t = tvec(n)
    hooves = np.zeros(n)
    jingle = np.zeros(n)
    feet = [_road_clop(rng, f) for f in (1020.0, 760.0, 960.0, 720.0)]
    for i, x in enumerate((0.1, 0.28, 0.6, 0.78, 1.1, 1.28, 1.6, 1.78)):  # the seam falls in a gap
        place(hooves, feet[i % 4], ns(x + rng.normal(0, 0.004)), (1.0 if i % 2 == 0 else 0.8) * rng.uniform(0.85, 1.0),
              wrap=True)
        if i % 2 == 0:
            f = rng.uniform(3800, 5200)
            place(jingle, _md(0.15, [(f, 0.05, 1.0), (f * 1.52, 0.03, 0.5)], rng), ns(x + 0.004), rng.uniform(0.5, 1.0),
                  wrap=True)
    squeaks = np.zeros(n)
    for x in (0.42, 1.42):  # one wheel turn per second
        place(squeaks, _axle_squeak(rng), ns(x), rng.uniform(0.85, 1.0), wrap=True)
    rumble = pnoise(n, rng, ("lp", 160, 2)) * (1.0 + 0.25 * periodic(t, T, 2, 0.3) + 0.1 * periodic(t, T, 8, 1.0))
    ts = poisson_times(rng, lambda x: 400 * np.ones_like(x), T, 400)
    gravel = clicks(rng, n, ts, rng.uniform(0.05, 1.0, len(ts)) ** 2, tmpl_count=16, lo=1500, hi=6000, dur=0.003,
                    wrap=True)
    rattle = np.zeros(n)
    for x in rng.uniform(0, T, 12):
        f = rng.uniform(500, 900)
        place(rattle, _md(0.06, [(f, 0.012, 1.0), (f * 2.2, 0.006, 0.4)], rng), ns(x), rng.uniform(0.3, 1.0), wrap=True)
    return (0.85 * pk(hooves) + 0.2 * pk(rumble) + 0.15 * pk(gravel) + 0.45 * pk(squeaks) + 0.2 * pk(rattle)
            + 0.08 * pk(jingle))


def branch_whoosh(rng):
    """A leafy bough sweeping past: air whoosh, dense leaf rustle, a few leaf slaps, a thin twig swish."""
    dur = 0.5
    n = ns(dur)
    t = tvec(n)
    w = whoosh(rng, dur, [(0, 700), (0.2, 2000), (dur, 900)], bw=1.0,
               level_pts=[(0, 0), (0.004, 0.3), (0.2, 1.0), (0.38, 0.5), (dur, 0)])
    lvl = curve(t, [(0, 0.2), (0.05, 0.6), (0.2, 1.0), (0.4, 0.4), (dur, 0)])
    ts = poisson_times(rng, lambda x: 1800 * np.interp(x, t, lvl), dur, 1800)
    leaves = clicks(rng, n, ts, rng.uniform(0.1, 1.0, len(ts)), tmpl_count=24, lo=1800, hi=10000, dur=0.005)
    slaps = [(pk(_bu(rng, 0.02, 0.005, ("bp", rng.uniform(1500, 3500), 1.2))), x, rng.uniform(0.2, 0.5))
             for x in np.sort(rng.uniform(0.03, 0.4, 14))]
    swish = whoosh(rng, 0.2, [(0, 3500), (0.2, 6500)], bw=0.6)
    y = mix((pk(w), 0, 0.8), (pk(leaves), 0, 0.5), *slaps, (pk(swish), 0.12, 0.25), dur=dur)
    return y * smoothstep((dur - t) / 0.06)


def sign_thunk(rng):
    """Wooden board knocked hard: a woody thunk, the post wobbling 'bwom', the sign rattling on its nails."""
    dur = 0.4
    n = ns(dur)
    t = tvec(n)
    board = _md(0.3, [(205, 0.06, 1.0), (455, 0.04, 0.7), (870, 0.025, 0.5), (1520, 0.014, 0.35), (2650, 0.008, 0.2)],
                rng)
    knock = _bu(rng, 0.02, 0.003, ("bp", 2200, 1.0))
    thud = _sw([(0, 115), (0.08, 55)], 0.25, 0.05)
    m = ns(0.35)
    tm = tvec(m)
    wobble = _tail(np.sin(TWO_PI * 142 * tm) * np.exp(-tm / 0.1) * (0.6 + 0.4 * np.sin(TWO_PI * 11 * tm))
                   * smoothstep(tm / 0.004))
    rattle = [(_md(0.06, [(610, 0.02, 1.0), (1330, 0.012, 0.5)], rng), x, g) for x, g in ((0.075, 0.35), (0.155, 0.2))]
    y = mix((board, 0, 1.0), (pk(knock), 0, 0.6), (thud, 0, 0.7), (wobble, 0.01, 0.35), *rattle, dur=dur)
    return sat(pk(y) * 1.3, 1.5) * smoothstep((dur - t) / 0.05)


# ----------------------------------------------------------------------------- Chicken Coop
def hen_lay(rng):
    """Proud 'bawk-BAWK!' (the second higher and harder), then the egg plops into the straw."""
    dur = 0.6
    b1 = _bkaw(rng, 600, 0.1, drive=2.5)
    b2 = _bkaw(rng, 700, 0.22, drive=3.5)
    m = ns(0.09)
    tm = tvec(m)
    plop = np.sin(TWO_PI * np.cumsum(curve_exp(tm, [(0, 650), (0.06, 190), (0.09, 170)])) / SR)
    plop = _tail(plop * np.exp(-tm / 0.025) * smoothstep(tm / 0.001), 0.01)
    straw = _bu(rng, 0.05, 0.012, ("bp", 2500, 0.8))
    thump = _sw([(0, 160), (0.04, 90)], 0.08, 0.02)
    y = mix((pk(b1), 0, 0.75), (pk(b2), 0.13, 1.0), (plop, 0.43, 0.55), (pk(straw), 0.43, 0.12), (thump, 0.43, 0.3),
            dur=dur)
    return y * smoothstep((dur - tvec(len(y))) / 0.05)


# ----------------------------------------------------------------------------- round intro stings
def modifier_reveal(rng):
    """'Ta-DA!' in D: a short brass-and-banjo pickup stab, then the full chord with a banjo strum, bass, kick,
    cymbal and a glockenspiel sparkle running up."""
    dur = 0.9
    da = 0.14
    parts = [(_brass(rng, m, 0.07), 0.0, g) for m, g in ((69, 0.6), (74, 0.7), (78, 0.8))]
    parts += [(_tail(ins.banjo_pluck(m, rng, 0.2), 0.05), 0.0, 0.4) for m in (74, 78)]
    parts.append((_tail(ins.snare(rng, 1.0, "light"), 0.03), 0.0, 0.35))
    parts += [(_brass(rng, m, 0.5), da, g) for m, g in ((74, 0.6), (78, 0.65), (81, 0.7), (86, 1.0))]
    parts += [(ins.banjo_pluck(m, rng, 0.7), da + 0.012 * i, 0.55) for i, m in enumerate((62, 66, 69, 74, 78))]
    parts += [(ins.bass_note(38, 0.5, 1.0, rng=rng), da, 0.9), (_tail(ins.kick(rng, 1.0, "punch"), 0.05), da, 0.8),
              (_tail(ins.cymbal(rng, 1.0, 0.7), 0.05), da, 0.3)]
    for i, m in enumerate((86, 90, 93, 98, 102)):
        f = float(midi_hz(m))
        bell = _md(0.4, [(f, 0.25, 1.0), (2.756 * f, 0.06, 0.3), (5.404 * f, 0.02, 0.1)], rng)
        parts.append((bell, da + 0.03 + 0.035 * i, 0.22))
    n = ns(0.6)
    ts = tvec(n)
    shim = nz(rng, n, ("hp", 7000, 2)) * curve(ts, [(0, 0), (0.08, 0.5), (0.6, 0)]) * (0.5 + 0.5 * np.sin(TWO_PI * 16 * ts))
    parts.append((shim, da, 0.06))
    y = mix(*parts, dur=dur)
    t = tvec(len(y))
    return sat(pk(_verb(y, 0.9, 73, 0.15)) * 1.3, 1.4) * smoothstep((dur - t) / 0.25)


def classic_round(rng):
    """Confident 'ding-DING', A5 up to D6 (V to I in the modifier sting's key): bright bells with a warm
    sub-octave body and a thin banjo doubling."""
    dur = 0.6

    def ding(m, d, tau):
        f = float(midi_hz(m))
        b = _md(d, [(f, tau, 1.0), (2.0 * f, 0.5 * tau, 0.3), (3.0 * f * 1.001, 0.25 * tau, 0.12),
                    (2.756 * f, 0.12 * tau, 0.15), (5.4 * f, 0.02, 0.06), (0.5 * f, 0.8 * tau, 0.35)], rng)
        return b * smoothstep(tvec(len(b)) / 0.0005) + 0.35 * _tail(ins.banjo_pluck(m, rng, d), 0.03)

    y = mix((ding(81, 0.3, 0.12), 0, 0.7), (ding(86, 0.45, 0.3), 0.15, 1.0), dur=dur)
    return y * smoothstep((dur - tvec(len(y))) / 0.12)


# name: (fn, description, trigger, loop, suggested volume_db)
SFX4 = {
    "crow_caw": (crow_caw, "Raspy cartoon crow CAAW", "Pumpkin Patch crow swoop warning", False, -6),
    "crow_caw_2": (crow_caw_2, "Double caw, the second longer and lower", "Crow swoop warning (variant)", False, -6),
    "icicle_snap": (icicle_snap, "Bright ice crack with a ringing tink", "Frozen Pond icicle breaks loose", False, -6),
    "icicle_shatter": (icicle_shatter, "Glassy ice shatter with tinkling shards", "Icicle hits the ice or an animal",
                       False, -4),
    "grain_pour": (grain_pour, "Rushing dry grain with granular crackle", "Silo hatch pours grain", False, -6),
    "hatch_clank": (hatch_clank, "Latch, hinge squeal and a steel clank", "Silo roof hatch opens", False, -5),
    "wagon_loop": (wagon_loop, "Creaking wagon wheels and steady clip-clop (loop)", "Hay Wagon ambience", True, -8),
    "branch_whoosh": (branch_whoosh, "Leafy whoosh", "Hay Wagon low branch sweeps past", False, -5),
    "sign_thunk": (sign_thunk, "Hard wooden thunk with a post wobble", "Hay Wagon signpost hits", False, -4),
    "hen_lay": (hen_lay, "Proud bawk-BAWK and an egg plop", "Chicken Coop hen lays an egg", False, -5),
    "modifier_reveal": (modifier_reveal, "Ta-DA brass, banjo strum and sparkle in D", "Round intro: modifier card",
                        False, -4),
    "classic_round": (classic_round, "Confident ding-DING, A5 to D6", "Round intro: CLASSIC ROUND card", False, -6),
}
