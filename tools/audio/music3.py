"""Expansion 3 music loops (2026-09-29): Chicken Coop, Hay Wagon, Frozen Pond and Pumpkin Patch, plus the
instruments they need: celesta, glockenspiel, pizzicato, xylophone, sleigh bells, coconut clops, rhythm
bones, harmonica, pitched clucks and owl hoots. Reuses the Song sequencer and mixdown from music.py and the
tuba and theremin from music2.py unchanged, so every existing track stays byte-identical."""
from __future__ import annotations

import numpy as np

from . import instruments as ins
from .dsp import (SR, TWO_PI, curve, filt, ks_pluck, midi_hz, modal, ns, place, saw, seed_for, smooth_noise,
                  smoothstep, tvec)
from .music import Song, mixdown, parse_line
from .music2 import TUBA_EQ, THEREMIN_EQ, banjo_pah, theremin_line, theremin_track, tuba_note
from .voices import VOWELS, _bkaw, _cluck, formant_voice

CELESTA_EQ = (("hp", 250, 2), ("peak", 2800, 2.0, 1.0), ("lp", 10000, 2))
GLOCK_EQ = (("hp", 700, 2), ("lp", 12000, 2))
PIZZ_EQ = (("hp", 140, 2), ("peak", 450, 3.0, 1.5), ("peak", 2600, 2.5, 1.5), ("lp", 7000, 2))
XYLO_EQ = (("hp", 200, 2), ("peak", 1600, 2.0, 1.0), ("lp", 10000, 2))
SLEIGH_EQ = (("hp", 1800, 2), ("lp", 13000, 2))
CLOP_EQ = (("hp", 250, 2), ("lp", 8000, 2))
BONES_EQ = (("hp", 500, 2), ("lp", 9000, 2))
HARP_EQ = (("hp", 220, 2), ("peak", 1300, 2.5, 1.2), ("lp", 7500, 2))
CLUCK_EQ = (("hp", 300, 2), ("lp", 8000, 2))
OWL_EQ = (("hp", 200, 2), ("lp", 3200, 2))
PAD_EQ = (("hp", 150, 2), ("lp", 2500, 2))


def _pk(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


# ----------------------------------------------------------------------------- struck and plucked
def celesta(midi, rng):
    """Felt hammer on a steel bar over a resonator box: nearly pure, a soft octave, a brief metallic tinge."""
    f = float(midi_hz(midi))
    tau = float(np.interp(midi, [60, 100], [1.1, 0.35]))
    n = ns(min(3.0 * tau, 2.4))
    y = modal(n, [(f, tau, 1.0), (f * 1.0009, 0.8 * tau, 0.25), (2.0 * f * 1.001, 0.3 * tau, 0.18),
                  (4.0 * f * 1.003, 0.12 * tau, 0.06), (2.76 * f, 0.03, 0.1)], rng)
    felt = filt(rng.standard_normal(ns(0.006)), ("bp", min(3.0 * f, 8000.0), 1.0)) * np.linspace(1, 0, ns(0.006)) ** 2
    y[:len(felt)] += 0.12 * felt
    return y * ins.ATTACK(n, 0.0015)


def glock(midi, rng):
    """Hard mallet on a free steel bar (partials 1 : 2.76 : 5.40 : 8.93)."""
    f = float(midi_hz(midi))
    tau = float(np.interp(midi, [72, 108], [1.5, 0.45]))
    n = ns(min(3.0 * tau, 2.4))
    y = modal(n, [(f, tau, 1.0), (2.756 * f, 0.25 * tau, 0.3), (5.404 * f, 0.08 * tau, 0.12), (8.933 * f, 0.02, 0.05)],
              rng)
    tick = filt(rng.standard_normal(ns(0.0015)), ("hp", 4000, 2))
    y[:len(tick)] += 0.1 * tick
    return y * ins.ATTACK(n, 0.0004)


def pizz(midi, rng):
    """Plucked violin/viola: a dark, fast-dying string plus a little finger thump."""
    f = float(midi_hz(midi))
    t60 = float(np.interp(midi, [43, 88], [0.75, 0.3]))
    y = ks_pluck(f, 1.1 * t60, rng, t60=t60, stretch=0.35, bright=0.3, pick=0.22)
    th = filt(rng.standard_normal(ns(0.008)), ("lp", 700, 2)) * np.linspace(1, 0, ns(0.008))
    y[:len(th)] += 0.15 * th
    return y * ins.ATTACK(len(y), 0.0015)


def xylo(midi, rng):
    """Rosewood bar (second mode tuned to the twelfth) with a tube resonator holding the fundamental."""
    f = float(midi_hz(midi))
    tau = float(np.interp(midi, [55, 96], [0.32, 0.14]))
    n = ns(4.0 * tau + 0.06)
    y = modal(n, [(f, tau, 1.0), (f * 1.0012, 1.7 * tau, 0.3), (3.0 * f * 1.002, 0.3 * tau, 0.38),
                  (6.1 * f, 0.1 * tau, 0.12), (9.8 * f, 0.008, 0.05)], rng)
    mallet = filt(rng.standard_normal(ns(0.003)), ("bp", 2800, 1.0)) * np.linspace(1, 0, ns(0.003)) ** 2
    y[:len(mallet)] += 0.35 * mallet
    return y * ins.ATTACK(n, 0.0003)


def _damped_banjo(midi, rng):
    """Chicken pickin': a banjo note choked off by the palm right after the pick."""
    y = ins.banjo_pluck(midi, rng, 0.35)
    return y * np.exp(-tvec(len(y)) / 0.07)


# ----------------------------------------------------------------------------- percussion (drums() callables)
def sleigh_bells(rng, big=False):
    """One shake of a strap of jingle bells: a dozen small inharmonic bells, each rattled by its pellet."""
    dur = 0.45 if big else 0.24
    n = ns(dur)
    t = tvec(n)
    out = np.zeros(n)
    spread = 0.045 if big else 0.016
    for i in range(16 if big else 10):
        f = rng.uniform(2500, 6200)
        m = ns(0.16)
        b = modal(m, [(f, rng.uniform(0.03, 0.08), 1.0), (f * rng.uniform(1.45, 1.62), 0.025, 0.5),
                      (f * rng.uniform(2.2, 2.55), 0.012, 0.25)], rng) * smoothstep(tvec(m) / 0.0003)
        for k in range(int(rng.integers(1, 4))):
            x = 0.0 if (i == 0 and k == 0) else abs(rng.normal(0.0, spread))
            place(out, b, ns(x), rng.uniform(0.3, 1.0))
    shake = filt(rng.standard_normal(n), ("hp", 6000, 2)) * np.exp(-t / (0.05 if big else 0.015))
    y = _pk(out) + 0.35 * _pk(shake)
    return y * smoothstep((dur - t) / 0.04)


def clop(rng, hi=True):
    """Coconut-shell hoof: a hollow woody tock."""
    f = rng.uniform(1050, 1150) if hi else rng.uniform(720, 800)
    n = ns(0.09)
    y = modal(n, [(f, 0.016, 1.0), (f * 1.63, 0.01, 0.45), (f * 2.7, 0.006, 0.25), (f * 0.52, 0.02, 0.3)], rng)
    tick = filt(rng.standard_normal(ns(0.0015)), ("hp", 2500, 2))
    y[:len(tick)] += 0.3 * _pk(tick)
    return y * ins.ATTACK(n, 0.0003)


def bones(rng):
    """Rhythm bones: two dry clacks a flam apart."""
    out = np.zeros(ns(0.08))
    for x, f, g in ((0.0, rng.uniform(2100, 2300), 1.0), (0.017, rng.uniform(1750, 1900), 0.65)):
        m = ns(0.05)
        c = modal(m, [(f, 0.009, 1.0), (f * 2.3, 0.005, 0.5), (f * 3.9, 0.003, 0.3)], rng)
        c[:ns(0.001)] += 0.4 * _pk(filt(rng.standard_normal(ns(0.001)), ("hp", 3000, 2)))
        place(out, c * ins.ATTACK(m, 0.0002), ns(x), g)
    return out


# ----------------------------------------------------------------------------- voices
def cluck_hit(f, rng, big=False):
    """Pitched hen clucks for the coop band: 'buk' or the big 'BAWK'."""
    y = _bkaw(rng, f, 0.2, drive=3.0) if big else _cluck(rng, f, 0.045)
    return _pk(y)


def owl_hoot(rng, f1=392.0, f2=311.0):
    """Soft cartoon owl, 'hoo, hoooo': a hollow odd-harmonic 'oo' with breath, the second note lower."""
    out = np.zeros(ns(0.95))
    for x, f, d, g in ((0.0, f1, 0.16, 0.75), (0.27, f2, 0.52, 1.0)):
        n = ns(d + 0.05)
        t = tvec(n)
        f0 = f * curve(t, [(0, 0.95), (0.05, 1.0), (0.7 * d, 1.0), (d + 0.05, 0.93)])
        amp = smoothstep(t / 0.04) * smoothstep((d - t) / (0.45 * d))
        y = formant_voice(n, f0, VOWELS["u"], rng, amp=amp, source="tri", breath=0.3, jitter=0.006, shimmer=0.02,
                          maxf=3500)
        place(out, y, ns(x), g)
    return out


HARP_FM_FIXED = ((2900, 500, 0.45), (4300, 700, 0.15))


def harp_track(events, total_n, rng):
    """Harmonica: a reed buzz through cupped-hand formants, one continuous voice per legato phrase.
    events: (start_s, dur_s, midi, vel, flags). '~' bends up into the note with a hand 'wah', '*' is a deeper,
    slower train-whistle bend, '^' is staccato. Long notes get throat vibrato."""
    out = np.zeros(total_n)
    for ph in ins._phrases(events):
        t0 = ph[0][0]
        rel = 0.05
        n = ns(ph[-1][0] + ph[-1][1] - t0 + rel + 0.02)
        t = tvec(n) + t0
        semis = np.full(n, float(ph[0][2]))
        amp = np.zeros(n)
        art = np.ones(n)
        wah = np.ones(n)
        vibd = np.zeros(n)
        for i, (s0, d, m, v, fl) in enumerate(ph):
            last = i == len(ph) - 1
            e = s0 + d if last else ph[i + 1][0]
            seg = (t >= s0) & (t < e + (rel if last else 0.0))
            tt = t[seg] - s0
            semis[seg] = m
            if "*" in fl or "~" in fl:
                deep = "*" in fl
                semis[seg] -= (3.0 if deep else 1.5) * (1.0 - smoothstep(tt / (0.18 if deep else 0.1)))
                wah[seg] = 0.2 + 0.8 * smoothstep(tt / (0.25 if deep else 0.15))
            amp[seg] = v
            if i:
                art *= 1.0 - 0.7 * np.exp(-((t - s0) / 0.011) ** 2)
            if d > 0.3:
                vibd[seg] = smoothstep((tt - 0.18) / 0.2)
            if "^" in fl:
                amp[seg & (t > s0 + 0.5 * d)] = 0.0
        k = np.hanning(ns(0.01))
        amp = np.convolve(amp, k / k.sum(), mode="same")
        tt = tvec(n)
        env = smoothstep(tt / 0.012) * smoothstep((n / SR - tt) / rel)
        lfo = np.sin(TWO_PI * 5.2 * tt + rng.uniform(0, TWO_PI))
        f0 = midi_hz(semis + 0.1 * vibd * lfo + 0.025 * smooth_noise(n, 5.0, rng))
        trem = 1.0 - 0.28 * vibd * (0.5 + 0.5 * lfo)
        fm = [(450 + 500 * wah, 260, 1.0), (1500 + 350 * wah, 380, 0.8), *HARP_FM_FIXED]
        y = formant_voice(n, f0, fm, rng, amp=amp * art * env * trem, source="saw", breath=0.18, jitter=0.002,
                          shimmer=0.02, maxf=9000)
        place(out, y, ns(t0))
    return out


def harp_chug(sym, draw, rng):
    """One breathy harmonica chord 'huff' for the train rhythm (draw = the brighter in-breath)."""
    tones = ins.chord_tones(sym, 64, 79)
    tones = tones[1:4] if draw else tones[:3]
    n = ns(0.17)
    t = tvec(n)
    env = smoothstep(t / 0.012) * np.exp(-t / 0.055) * smoothstep((0.17 - t) / 0.04)
    sc = 1.15 if draw else 1.0
    fm = [(800 * sc, 300, 1.0), (1750 * sc, 400, 0.55), *HARP_FM_FIXED]
    y = sum(formant_voice(n, float(midi_hz(m)), fm, rng, amp=env, source="saw", breath=0.7, jitter=0.004,
                          shimmer=0.03, maxf=8000) for m in tones)
    return y


def pad_chord(sym, dur, rng, lo=55, hi=74):
    """Soft string pad: detuned saws, low-passed, slow bow in and out."""
    tones = ins.chord_tones(sym, lo, hi)[:4]
    n = ns(dur + 0.5)
    t = tvec(n)
    y = sum(saw(float(midi_hz(m)) * d, n, rng.random()) for m in tones for d in (0.996, 1.004))
    y = filt(y, ("lp", 1800, 2))
    return y * smoothstep(t / 0.25) * smoothstep((dur + 0.45 - t) / 0.45)


# ----------------------------------------------------------------------------- song helpers
def _song(name, swing=0.5, grid=16):
    bpm, key, bars, desc, trig = META3[name]
    return Song(name, bpm, bars, key, swing=swing, swing_grid=grid, desc=desc, trigger=trig)


def hits(s: Song, bus, key, make, line, bar, transpose=0, vel=0.9, variants=3, jitter=0.003):
    """Melody notation played on a one-shot pitched instrument (held notes just ring)."""
    for beat, dur, m, fl in parse_line(line):
        mm = m + transpose
        y = s.cache.get((key, mm, int(s.rng.integers(variants))), lambda r, mm=mm: make(mm, r))
        v = vel * (1.15 if "!" in fl else 1.0) * s.rng.uniform(0.9, 1.05)
        s.add(bus, y, beat + bar * 4, v, jitter=jitter)


def event_line(s: Song, ev, line, bar, transpose=0, vel=0.9):
    for beat, dur, m, fl in parse_line(line):
        b = beat + bar * 4
        t0 = s.t(b)
        ev.append((t0, s.t(b + dur) - t0, m + transpose, vel * (1.12 if "!" in fl else 1.0) * s.rng.uniform(0.92, 1.03),
                   fl))


def arp_hits(s: Song, bus, key, make, bar0, bar1, pattern=(0, 1, 2, 1), lo=67, hi=86, step=0.5, vel=0.5):
    k = 0
    b = bar0 * 4
    while b < bar1 * 4 - 1e-6:
        tones = ins.chord_tones(s.chord_at(b), lo, hi)[:3]
        m = tones[pattern[k % len(pattern)] % len(tones)]
        y = s.cache.get((key, m, k % 2), lambda r, m=m: make(m, r))
        s.add(bus, y, b, vel * s.rng.uniform(0.85, 1.0), jitter=0.002)
        b += step
        k += 1


def clucks(s: Song, bar, seq):
    """seq: (beat_in_bar, f0_hz, big)."""
    for bb, f, big in seq:
        y = s.cache.get(("cluck", f, big, int(s.rng.integers(2))), lambda r, f=f, big=big: cluck_hit(f, r, big))
        s.add("cluck", y, bar * 4 + bb, 1.0 if big else 0.8, jitter=0.002)


def bouncy_bass(s: Song, bar0, bar1, lo=36, vel=0.9):
    """Oom-pah with a spring in it: short root and fifth on 1 and 3, a lighter octave blip on 2 and 4."""
    for bar in range(bar0, bar1):
        for bi in range(4):
            b = bar * 4 + bi
            root, q, bass = ins.parse_chord(s.chord_at(b))
            r = lo + ((bass - lo) % 12)
            if bi == 0:
                m, d, g = r, 0.45, 1.0
            elif bi == 2:
                m, d, g = (r + 7 if r + 7 <= lo + 14 else r - 5), 0.45, 0.95
            else:
                m, d, g = r + 12, 0.25, 0.6
            s.add("bass", ins.bass_note(m, d * s.beat_s, vel * g * s.rng.uniform(0.92, 1.0), rng=s.rng), b)


def pizz_chords(s: Song, bar0, bar1, beats=(1, 3), lo=60, hi=72, vel=0.6):
    for bar in range(bar0, bar1):
        for bb in beats:
            b = bar * 4 + bb
            for j, m in enumerate(ins.chord_tones(s.chord_at(b), lo, hi)[:3]):
                y = s.cache.get(("pizz", m, j % 2), lambda r, m=m: pizz(m, r))
                s.add("pizz", y, b, vel * s.rng.uniform(0.85, 1.0), jitter=0.004)


def tuba_walk(s: Song, bar0, bar1, lo=31, vel=0.9, length=0.62):
    """Walking tuba: root, third, fifth, then a chromatic step into the next bar's root."""
    for bar in range(bar0, bar1):
        root, q, bass = ins.parse_chord(s.chord_at(bar * 4))
        r = lo + ((bass - lo) % 12)
        nb = ins.parse_chord(s.chord_at(((bar + 1) % s.bars) * 4))[2]  # the last bar walks back into bar 1
        nr = lo + ((nb - lo) % 12)
        approach = nr - 1 if bar % 2 == 0 else nr + 1
        for bi, m in enumerate((r, r + q[1], r + q[2], approach)):
            g = 1.0 if bi in (0, 2) else 0.85
            s.add("tuba", tuba_note(m, length * s.beat_s, vel * g * s.rng.uniform(0.92, 1.0)), bar * 4 + bi)


def bars_of_line(line):
    return [b.strip() for b in line.split("|")]


# ----------------------------------------------------------------------------- songs
META3 = {  # name: BPM, key, bars, description, trigger
    "music_coop": (150, "A major", 32, "Chicken-pickin' hoedown: banjo calls, the fiddle squawks back and real clucks "
                   "answer; stop-time turnaround.", "Chicken Coop stage battle"),
    "music_wagon": (135, "E major", 32, "Galloping train-beat shuffle: harmonica lead with train-whistle bends, "
                    "coconut clip-clops, brush chug.", "Hay Wagon stage battle"),
    "music_winter": (144, "Eb major", 32, "Cheeky winter tune: celesta and glockenspiel, sleigh bells, pizzicato, "
                     "bouncy oom-pah bass.", "Frozen Pond stage battle"),
    "music_pumpkin": (126, "C minor", 32, "Spooky-cute skeleton shuffle: xylophone, walking tuba, theremin, rhythm "
                      "bones, owl hoots.", "Pumpkin Patch stage battle"),
}


def song_coop():
    s = _song("music_coop", swing=0.53)
    A = "A | A | D | A | A | F#m | Bm E7 | A"
    B = "D | D | A | A | B7 | B7 | E7 | E7"
    B2 = "D | D | A | F#m | Bm | E7 | A | E7"
    s.set_chords(f"{A} | {A} | {B} | {B2}")
    # the call ("buk-buk-buk BAAWK, ba-da-da") and the fiddle's squawked answer
    call1 = "E5 E5 E5 . A5 . . . G#5 A5 B5 . A5 . E5 ."
    call2 = "F#5 F#5 F#5 . D6 . . . C#6 D6 E6 . D6 . A5 ."
    ans1 = "C#6^ C#6^ C#6^ . E6~ . . . A5 . . . - - - -"
    ans2 = "C#6^ C#6^ C#6^ . A6~ . . . E6 . C#6 . - - - -"
    pick1 = "C#6 C#6 C#6 . E6 . . . A5 . . . - - - -"
    pick2 = "C#6 C#6 C#6 . A5 . . . E5 . C#5 . - - - -"
    tut = ("E5 A5 C#6 D6 E6 D6 C#6 B5 | C#6 . A5 . F#5 A5 C#6 E6 | D6 . B5 . E6 . D6 B5 | A5 . E5 . A5 . - -")
    tut_h = ("C#5 E5 A5 B5 C#6 B5 A5 G#5 | A5 . F#5 . C#5 F#5 A5 C#6 | B5 . F#5 . B5 . B5 G#5 | E5 . C#5 . E5 . - -")
    buk = [(3.0, 560.0, False), (3.25, 600.0, False), (3.5, 640.0, True)]
    # A1: banjo calls, fiddle answers, the hens get the last word
    s.line("banjo_lead", "banjo", call1, 0)
    s.line("fiddle", "fiddle", ans1, 1)
    s.line("banjo_lead", "banjo", call2, 2)
    s.line("fiddle", "fiddle", ans2, 3)
    s.line("fiddle", "fiddle", tut, 4)
    s.line("banjo_lead", "banjo", tut, 4, vel=0.55, transpose=-12)
    # A2: roles swap; the banjo answers with choked chicken-pickin' notes
    s.line("fiddle", "fiddle", call1, 8)
    hits(s, "banjo_chick", "banjo_d", _damped_banjo, pick1, 9)
    s.line("fiddle", "fiddle", call2, 10)
    hits(s, "banjo_chick", "banjo_d", _damped_banjo, pick2, 11)
    s.line("fiddle", "fiddle", tut, 12)
    s.line("fiddle2", "fiddle", tut_h, 12, vel=0.75)
    s.line("banjo_lead", "banjo", tut, 12, vel=0.5, transpose=-12)
    for bar in (1, 3, 7, 9, 11, 15):
        clucks(s, bar, buk)
    # B: strutting dotted-rhythm fiddle over banjo rolls
    bmel = ("F#5 . . A5 . . D6 . | E6 . . D6 . . A5 . | C#6 . . A5 . . E5 . | F#5 . . E5 . . C#5 . | "
            "D#5 . . F#5 . . B5 . | A5 . . F#5 . . D#5 . | E5 . . G#5 . . B5 . | D6 . . B5 . G#5 E5 .")
    s.line("fiddle", "fiddle", bmel, 16)
    # B2: 16th-note hoedown runs, banjo doubling the last three bars
    run = ("D6 C#6 D6 E6 F#6 E6 D6 A5 F#5 A5 D6 A5 F#5 E5 D5 . | "
           "E5 F#5 A5 B5 D6 B5 A5 F#5 E5 F#5 A5 D6 . . A5 . | "
           "C#5 E5 A5 C#6 E6 C#6 A5 E5 C#6 . B5 . A5 . E5 . | "
           "F#5 A5 C#6 A5 F#6 . E6 . C#6 . A5 . F#5 . E5 . | "
           "D5 F#5 B5 D6 F#6 D6 B5 F#5 D6 . C#6 . B5 . A5 . | "
           "G#5 B5 E6 B5 D6 . B5 . G#5 . E5 . D5 . B4 . | "
           "A4 C#5 E5 A5 C#6 E6 A6 . E6 . C#6 . A5 . . .")
    s.line("fiddle", "fiddle", run, 24)
    s.line("banjo_lead", "banjo", " | ".join(bars_of_line(run)[4:]), 28, vel=0.5, transpose=-12)
    # bar 32: stop-time. One stab, the hens fill the hole, a banjo pickup into the top
    s.line("fiddle", "fiddle", "B5^ - - -", 31)
    s.line("fiddle2", "fiddle", "G#5^ - - -", 31, vel=0.75)
    s.line("banjo_lead", "banjo", "- - - - - - - - - - - - B4 C#5 D5 D#5", 31, vel=0.8)
    clucks(s, 31, [(1.0, 560.0, False), (1.25, 600.0, False), (1.5, 580.0, False), (2.0, 660.0, True)])
    # rhythm section
    s.banjo_roll("banjo", 4, 8, "forward", vel=0.45, lo=57, hi=76, drone=69)
    s.banjo_roll("banjo", 12, 16, "forward", vel=0.45, lo=57, hi=76, drone=69)
    s.banjo_roll("banjo", 16, 24, "fwd_rev", vel=0.5, lo=57, hi=78, drone=69)
    s.banjo_roll("banjo", 24, 31, "forward", vel=0.5, lo=57, hi=78, drone=69)
    s.boom_chick(0, 31, walk_bars=(7, 15, 23))
    s.add("bass", ins.bass_note(40, 0.6 * s.beat_s, 0.95, rng=s.rng), 31 * 4)
    s.strums(0, 31, [(1, True, True, 0.9), (3, True, True, 0.9)])
    s.strums(31, 32, [(0, True, False, 0.8)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 31, vel=0.85, kind="punch")
    s.drums("kick", ins.kick, "x...............", 31, 32, vel=0.85, kind="punch")
    s.drums("wash", ins.washboard, "x.x.X.x.x.x.X.xo", 0, 31, vel=0.8)
    s.drums("wash", ins.washboard, "X...............", 31, 32, vel=0.8)
    s.drums("snare", ins.snare, "....x.......x...", 8, 31, vel=0.55)
    s.drums("snare", ins.snare, "............gxxX", 31, 32, vel=0.7, kind="roll")
    s.drums("clap", ins.clap, "....x.......x...", 24, 31, vel=0.75)
    for b in (0, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.75)
    over = {"banjo_lead": (-19.5, -0.25, 0.14, ins.BANJO_EQ), "banjo_chick": (-20.0, -0.32, 0.12, ins.BANJO_EQ),
            "cluck": (-21.5, 0.3, 0.15, CLUCK_EQ), "banjo": (-23.0, -0.3, 0.14, ins.BANJO_EQ),
            "fiddle2": (-22.0, -0.1, 0.2, ins.FIDDLE_EQ)}
    return s, over, {}, {}


def song_wagon():
    s = _song("music_wagon", swing=0.56)
    A = "E | E | A | E | E | E | B7 | B7"
    A2 = "E | E | A | A | E | C#m | F#7 B7 | E"
    B = "A | A | E | E | F#7 | F#7 | B7 | B7"
    B2 = "A | A | E | C#m | F#7 | B7 | E | B7"
    s.set_chords(f"{A} | {A2} | {B} | {B2}")
    gal_e = "E5 E5 G#5 . E5 E5 B5 . E5 E5 C#6 . B5 . G#5 ."  # the gallop hook
    gal_a = "A5 A5 C#6 . A5 A5 E6 . A5 A5 F#6 . E6 . C#6 ."
    ha = (f"{gal_e} | B5~ . . . . . . . G#5 . F#5 . E5 . . . | {gal_a} | B5~ . . . . . . . G#5 . . . E5 . . . | "
          "G#5 . B5 . E6 . . . D6 . B5 . G#5 . E5 . | F#5 . G#5 . E5 . . . . . . . B4 . C#5 . | "
          "D#5 . F#5 . A5 . . . B5 . A5 . F#5 . D#5 . | F#5~ . . . . . . . - - - - B4 . D#5 .")
    ha2 = (f"{gal_e} | B5~ . . . . . . . G#5 . F#5 . E5 . . . | {gal_a} | E6~ . . . . . C#6 . B5 . A5 . F#5 . . . | "
           "G#5 . B5 . E6 . . . D6 . B5 . G#5 . . . | C#6 . . . B5 . G#5 . E5 . . . C#5 . E5 . | "
           "F#5 . A#5 . C#6 . E6 . D#6 . B5 . A5 . F#5 . | E5 . . . . . . . - - - - - - - -")
    hb2 = (f"{gal_a} | E6~ . . . . . C#6 . B5 . A5 . F#5 . . . | {gal_e} | G#5~ . . . . . E5 . C#5 . E5 . G#5 . . . | "
           "F#5 F#5 A#5 . F#5 F#5 C#6 . F#5 F#5 E6 . C#6 . A#5 . | B5~ . . . . . A5 . F#5 . D#5 . B4 . . . | "
           "E5 . G#5 . B5 . E6 . . . D6 . B5 . G#5 . | - - - - - - - - - - - - B4 . D#5 .")
    lead = []
    event_line(s, lead, ha, 0)
    event_line(s, lead, ha2, 8)
    event_line(s, lead, hb2, 24)
    rng = np.random.default_rng(seed_for("wagon_harp"))
    harp = harp_track(lead, s.N + s.tail, rng)
    # train whistle: two bent harmonica voices, a short 'whoo' then a long 'WHOOO'
    for b0, hold, voices in ((15 * 4 + 2.0, 1.5, ("G#5", "B5")), (31 * 4, 2.0, ("F#5", "A5"))):
        for nm in voices:
            m = ins.note_midi(nm)
            ev = [(s.t(b0), s.t(b0 + 0.35) - s.t(b0), m, 0.8, "*"),
                  (s.t(b0 + 0.5), s.t(b0 + 0.5 + hold) - s.t(b0 + 0.5), m, 0.9, "*")]
            harp += 0.7 * harp_track(ev, s.N + s.tail, rng)
    s.buses["harp"] += harp
    # B: fiddle lead while the harmonica chugs the train rhythm
    bmel = ("E6 . . . C#6 . A5 . | B5 . C#6 . A5 . . . | G#5 . . . B5 . E6 . | D#6 . E6 . B5 . . . | "
            "A#5 . . . C#6 . F#6 . | E6 . C#6 . A#5 . F#5 . | A5 . . . B5 . D#6 . | F#6 . E6 . D#6 . B5 .")
    s.line("fiddle", "fiddle", bmel, 16)
    for bar in range(16, 24):
        for k in range(8):
            b = bar * 4 + 0.5 * k
            sym = s.chord_at(b)
            y = s.cache.get(("chug", sym, k % 2), lambda r, sym=sym, dr=k % 2: harp_chug(sym, dr, r))
            s.add("chug", y, b, (1.0 if k in (2, 6) else 0.75 if k % 2 == 0 else 0.6) * s.rng.uniform(0.9, 1.0),
                  jitter=0.003)
    # B2: harmonica lead with the fiddle an octave under it
    s.line("fiddle2", "fiddle", hb2, 24, vel=0.7, transpose=-12)
    # rhythm section: boom-chick, brush train chug, clip-clop, offbeat chops
    s.banjo_roll("banjo", 8, 16, "forward", vel=0.4, lo=56, hi=76, drone=71)
    s.banjo_roll("banjo", 16, 32, "fwd_rev", vel=0.42, lo=56, hi=76, drone=71)
    s.boom_chick(0, 32, walk_bars=(7, 23))
    s.strums(0, 32, [(1, True, True, 0.9), (3, True, True, 0.9)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.85)
    s.drums("brush", ins.brush, "xgxgXgxgxgxgXgxg", 0, 32, vel=0.85)
    s.drums("clop", clop, "x...x...x...x...", 0, 32, vel=0.9, hi=True)
    s.drums("clop", clop, "..x...x...x...x.", 0, 32, vel=0.75, hi=False)
    s.drums("snare", ins.snare, "....x.......x...", 24, 32, vel=0.5)
    for b in (0, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.7)
    over = {"harp": (-18.5, 0.1, 0.2, HARP_EQ), "chug": (-24.5, -0.2, 0.15, HARP_EQ),
            "fiddle": (-19.0, 0.25, 0.2, ins.FIDDLE_EQ), "fiddle2": (-22.5, -0.2, 0.2, ins.FIDDLE_EQ),
            "clop": (-23.0, -0.15, 0.08, CLOP_EQ), "brush": (-25.0, 0.15, 0.12, None),
            "banjo": (-24.0, -0.3, 0.14, ins.BANJO_EQ), "kick": (-20.0, 0.0, 0.0, None)}
    return s, over, {}, {}


def song_winter():
    s = _song("music_winter", swing=0.5)
    A = "Eb | Eb | Ab | Eb | Eb | C7 | F7 | Bb7"
    A2 = "Eb | Eb | Ab | Abm | Eb | C7 | F7 Bb7 | Eb"
    B = "Cm | Cm | G7 | G7 | Ab | Eb | F7 | Bb7"
    B2 = "Ab | Abm | Eb | C7 | F7 | Bb7 | Eb | Bb7"
    s.set_chords(f"{A} | {A2} | {B} | {B2}")
    up = "Bb4 Eb5 G5 Bb5 . A5 Bb5 . | Eb6 . Bb5 . G5 . - - | C5 Eb5 Ab5 C6 . B5 C6 ."
    ca = (f"{up} | Eb6 . C6 . G5 . - - | G5 F#5 G5 . Bb5 A5 Bb5 . | C6 . Bb5 . G5 . E5 . | "
          "F5 . A5 . C6 . Eb6 . | D6 . Bb5 . F5 . D5 .")
    ca2 = (f"{up} | Eb6 . Cb6 . Ab5 . - - | G5 . Bb5 . Eb6 . G6 . | E6 . . . C6 . G5 . | "
           "F6 . Eb6 . D6 . Ab5 . | G5 . Eb5 . Eb6 . - -")
    cb2 = ("C5 Eb5 Ab5 C6 . B5 C6 . | Eb6 . Cb6 . Ab5 . - - | Bb4 Eb5 G5 Bb5 . A5 Bb5 . | E6 . . . C6 . Bb5 . | "
           "A5 . C6 . F6 . . . | Ab5 . Bb5 . D6 . F6 . | G6 . Eb6 . Bb5 . G5 . | F5 . D5 . C5 . Ab4 .")
    hits(s, "celesta", "cel", celesta, ca, 0)
    hits(s, "celesta", "cel", celesta, ca2, 8)
    hits(s, "glock", "glk", glock, ca2, 8, transpose=12, vel=0.5)
    hits(s, "celesta", "cel", celesta, cb2, 24)
    hits(s, "glock", "glk", glock, cb2, 24, transpose=12, vel=0.5)
    # pizzicato: offbeat chords, little answers in A2, the sneaky minor tune in B
    pizz_chords(s, 0, 16)
    pizz_chords(s, 24, 32, vel=0.5)
    ans = {9: "- - - - - - G4 Bb4", 11: "- - - - - - Ab4 Cb5", 15: "- - - - - - Bb4 D5"}
    for bar, line in ans.items():
        hits(s, "pizz_lead", "pz", pizz, line, bar, vel=0.8)
    pb = ("G4 . C5 . Eb5 D5 C5 . | G5 . F5 . Eb5 . D5 . | B4 . D5 . F5 Eb5 D5 . | G5 . . . - - - - | "
          "Ab5 . C6 . Eb6 . C6 . | Bb5 . G5 . Eb5 . G5 . | A5 . C6 . F5 . Eb5 . | D5 . F5 . Ab5 . Bb5 .")
    hits(s, "pizz_lead", "pz", pizz, pb, 16)
    hits(s, "glock", "glk", glock, "- - - - G6 D6 B5 G5", 19, vel=0.55)
    arp_hits(s, "cel_arp", "cel", celesta, 16, 24, pattern=(0, 1, 2, 1), lo=72, hi=88, step=0.5, vel=0.5)
    # glockenspiel sparkles into B and back to the top
    hits(s, "glock", "glk", glock, "- - - - - - - - - - - - Eb6 G6 Bb6 Eb7", 15, vel=0.45)
    hits(s, "glock", "glk", glock, "- - - - - - - - Bb5 D6 F6 Ab6 Bb6 D7 F7 Ab7", 31, vel=0.4)
    # a soft cold pad in B, a descending fiddle line under B2
    rng = np.random.default_rng(seed_for("winter_pad"))
    for bar in range(16, 24):
        s.add("pad", pad_chord(s.chord_at(bar * 4), 4 * s.beat_s, rng), bar * 4, 1.0, jitter=0)
    s.line("fiddle", "fiddle", "C5 . . . | Cb5 . . . | Bb4 . . . | Bb4 . . . | A4 . . . | Ab4 . . . | G4 . . . | "
           "F4 . Ab4 .", 24, vel=0.7)
    bouncy_bass(s, 0, 32)
    s.drums("sleigh", sleigh_bells, "X.x.X.x.X.x.X.x.", 0, 16, vel=0.8)
    s.drums("sleigh", sleigh_bells, "X...x...X...x...", 16, 24, vel=0.75)
    s.drums("sleigh", sleigh_bells, "X.xxX.x.X.xxX.x.", 24, 32, vel=0.8)
    for b in (16, 24):
        s.drums("sleigh", sleigh_bells, "X" + "." * 63, b, b + 1, vel=0.6, big=True)
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.7)
    s.drums("brush", ins.brush, "....x.......x...", 0, 8, vel=0.8)
    s.drums("snare", ins.snare, "....x.......x...", 8, 32, vel=0.45)
    for b in (0, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.6)
    over = {"celesta": (-19.0, -0.1, 0.3, CELESTA_EQ), "glock": (-24.5, 0.25, 0.3, GLOCK_EQ),
            "pizz": (-23.5, 0.3, 0.2, PIZZ_EQ), "pizz_lead": (-19.5, 0.15, 0.22, PIZZ_EQ),
            "cel_arp": (-24.0, -0.25, 0.3, CELESTA_EQ), "sleigh": (-26.0, 0.3, 0.2, SLEIGH_EQ),
            "pad": (-27.0, 0.0, 0.4, PAD_EQ), "fiddle": (-21.5, 0.2, 0.25, ins.FIDDLE_EQ),
            "bass": (-17.5, 0.0, 0.0, ins.BASS_EQ), "kick": (-21.0, 0.0, 0.0, None), "snare": (-25.0, 0.05, 0.2, None)}
    return s, over, {}, {"reverb_t60": 1.5, "wet": 0.6}


def song_pumpkin():
    s = _song("music_pumpkin", swing=0.62, grid=8)
    A = "Cm | Cm | Fm | Cm | Ab7 | G7 | Cm | G7"
    A2 = "Cm | Cm | Fm | Cm | Ab7 | G7 | Cm | Cm"
    B = "Ab | Ab | Eb | Eb | Fm | Fm | G7 | G7"
    s.set_chords(f"{A} | {A2} | {B} | {A}")
    xa = ("C5 . C5 . G4 Ab4 G4 . | C5 . Eb5 . D5 . C5 . | F5 . F5 . C5 Db5 C5 . | Eb5 . D5 . C5 . - - | "
          "Ab4 . C5 . Eb5 . Gb5 . | F5 . D5 . B4 . G4 . | C5 Eb5 G5 C6 . B5 C6 .")
    hits(s, "xylo", "xy", xylo, f"{xa} | B5 . G5 . D5 . B4 .", 0)
    hits(s, "xylo", "xy", xylo, f"{xa} | C5 . G4 . C4 . - -", 8)
    hits(s, "xylo", "xy", xylo, f"{xa} | B5 . G5 . D5 . B4 .", 24)
    arp_hits(s, "xylo_arp", "xy", xylo, 16, 24, pattern=(0, 1, 2, 1), lo=67, hi=84, step=0.5, vel=0.5)
    ev = []
    theremin_line(s, ev, "G5 . . . . . . . | Eb5 . . . . . - - | F5 . . . Ab5 . . . | G5 . . . . . - - | "
                         "Gb5 . . . Eb5 . . . | F5 . . . D5 . . . | Eb5 . . . . . . . | - - - - - - - -", 8, vel=0.8)
    theremin_line(s, ev, "Eb5 . Ab5 . C6 . . . | Bb5 . Ab5 . F5 . Ab5 . | G5 . . . . . Eb5 . | F5 . G5 . Bb5 . . . | "
                         "Ab5 . . . C6 . F6 . | Eb6 . . . C6 . Ab5 . | B5 . . . D6 . F6 . | Eb6 . D6 . B5 . G5 .", 16)
    theremin_line(s, ev, "C6 . . . G5 . . . | C6 . Eb6 . D6 . C6 . | F6 . . . C6 . . . | Eb6 . D6 . C6 . - - | "
                         "Ab5 . C6 . Eb6 . Gb6 . | F6 . D6 . B5 . G5 . | C6 . . . G6 . . . | B5 . . . G5 . . .", 24,
                  vel=0.75)
    s.buses["theremin"] += theremin_track(ev, s.N + s.tail, np.random.default_rng(seed_for("pumpkin_theremin")))
    owl = [owl_hoot(np.random.default_rng(seed_for(f"pumpkin_owl{k}"))) for k in range(2)]
    for k, (bar, bb) in enumerate(((3, 2.5), (11, 2.5), (19, 2.0), (27, 2.5))):
        s.add("owl", owl[k % 2], bar * 4 + bb, 1.0, jitter=0)
    tuba_walk(s, 0, 32)
    banjo_pah(s, 8, 16, vel=0.45)
    banjo_pah(s, 24, 32, vel=0.45)
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.6)
    s.drums("bones", bones, "....x.......x...", 0, 32, vel=0.85)
    s.drums("brush", ins.brush, "x.g.x.g.x.g.x.g.", 0, 32, vel=0.75)
    s.drums("snare", ins.snare, "....x.......x...", 24, 32, vel=0.4)
    for b in (0, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.55)
    over = {"xylo": (-19.5, -0.15, 0.2, XYLO_EQ), "xylo_arp": (-24.5, 0.3, 0.22, XYLO_EQ),
            "theremin": (-19.5, 0.2, 0.3, THEREMIN_EQ), "tuba": (-17.0, 0.0, 0.05, TUBA_EQ),
            "bones": (-24.0, 0.25, 0.15, BONES_EQ), "owl": (-24.0, -0.3, 0.5, OWL_EQ),
            "brush": (-29.0, 0.15, 0.2, None), "kick": (-21.0, 0.0, 0.0, None), "snare": (-26.0, 0.05, 0.2, None),
            "banjo": (-26.0, -0.3, 0.14, ins.BANJO_EQ), "cymbal": (-29.0, -0.2, 0.2, None)}
    return s, over, {}, {"reverb_t60": 1.6, "wet": 0.6}


SONGS3 = [song_coop, song_wagon, song_winter, song_pumpkin]


def render(fn):
    s, over, delays, opts = fn()
    mixv, stems = mixdown(s, over, delays, **opts)
    return s, mixv
