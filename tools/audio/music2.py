"""Expansion music loops (2026-09-29) plus the new instruments they need: ukulele, calliope, tuba,
theremin, marching brass, toms and crowd shouts. Reuses the Song sequencer and mixdown from
music.py unchanged, so the original eight tracks stay byte-identical."""
from __future__ import annotations

import numpy as np

from . import instruments as ins
from .dsp import (SR, TWO_PI, filt, ks_pluck, midi_hz, ns, place, pulse, saw, sat, seed_for, smooth_noise,
                  smoothstep, tvec)
from .music import Song, mixdown, parse_line
from .voices import VOWELS, formant_voice, voice_hey

UKE_EQ = (("hp", 180, 2), ("peak", 420, 3.0, 2.0), ("peak", 2500, 2.0, 1.5), ("lp", 7000, 2))
CALLIOPE_EQ = (("hp", 200, 2), ("peak", 1500, 2.0, 1.0), ("lp", 6500, 2))
TUBA_EQ = (("hp", 35, 2), ("peak", 260, 3.0, 1.5), ("lp", 1400, 2))
THEREMIN_EQ = (("hp", 150, 2), ("lp", 6000, 2))
BRASS_EQ = (("hp", 150, 2), ("peak", 1100, 5.0, 1.0), ("peak", 2600, 3.0, 1.5), ("lp", 6000, 2))


# ----------------------------------------------------------------------------- instruments
def uke_pluck(midi, rng):
    f = float(midi_hz(midi))
    y = ks_pluck(f, 1.0, rng, t60=0.9, stretch=0.4, bright=0.55, pick=0.2)
    return y * ins.ATTACK(len(y), 0.0008)


def uke_voicing(sym):
    tones = ins.chord_tones(sym, 60, 76)
    return tones[:4]


def uke_strum(song, sym, down, vel, rng):
    notes = uke_voicing(sym)
    notes = notes if down else notes[::-1]
    parts = []
    for i, m in enumerate(notes):
        y = song.cache.get(("uke", m, i % 3), lambda r, m=m: uke_pluck(m, r))
        parts.append((ns(i * 0.009 * rng.uniform(0.8, 1.2)), y * vel * rng.uniform(0.85, 1.0)))
    out = np.zeros(max(o + len(y) for o, y in parts))
    for o, y in parts:
        out[o:o + len(y)] += y
    return out


def calliope_note(midi, dur, vel, rng):
    n = ns(dur + 0.06)
    t = tvec(n)
    f = float(midi_hz(midi)) * (1 + 0.004 * np.sin(TWO_PI * 6.5 * t))
    out = np.zeros(n)
    for det, a in ((1.0, 1.0), (1.005, 0.6)):  # two slightly mistuned steam pipes
        ph = TWO_PI * np.cumsum(f * det) / SR + rng.uniform(0, TWO_PI)
        out += a * (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.45 * np.sin(3 * ph) + 0.12 * np.sin(4 * ph)
                    + 0.15 * np.sin(5 * ph))
    chiff = filt(rng.standard_normal(n), ("bp", min(2 * f[0], 9000), 2.0)) * np.exp(-t / 0.02) * 0.6
    steam = filt(rng.standard_normal(n), ("hp", 2000, 1)) * 0.04
    env = smoothstep(t / 0.012) * (1 - 0.12 * (0.5 + 0.5 * np.sin(TWO_PI * 6.5 * t))) * smoothstep((dur + 0.04 - t) / 0.04)
    return (out + chiff + steam) * env * vel


def tuba_note(midi, dur, vel):
    n = ns(dur + 0.08)
    t = tvec(n)
    f = float(midi_hz(midi)) * (1 - 0.03 * np.exp(-t / 0.025))
    y = saw(f, n) + 0.5 * np.sin(TWO_PI * np.cumsum(f) / SR)
    y = filt(y, ("lp", 520, 2), ("peak", 260, 4.0, 1.5))
    env = smoothstep(t / 0.025) * (0.7 + 0.3 * np.exp(-t / 0.2)) * smoothstep((dur + 0.05 - t) / 0.05)
    return sat(y * env * 1.5, 1.5) * vel


def brass_note(midi, dur, vel):
    n = ns(dur + 0.06)
    t = tvec(n)
    semis = midi - 1.0 * np.exp(-t / 0.02) + 0.1 * smoothstep((t - 0.18) / 0.15) * np.sin(TWO_PI * 5.5 * t)
    f = midi_hz(semis)
    y = 0.6 * pulse(f, n, 0.33) + 0.5 * saw(f, n)
    blat = 1.0 + 0.25 * np.exp(-t / 0.06)
    env = smoothstep(t / 0.018) * blat * smoothstep((dur + 0.04 - t) / 0.05)
    return y * env * vel


def theremin_track(events, total_n, rng, glide=0.11):
    """events: (start_s, dur_s, midi, vel, flags). Legato phrases with slow portamento and wide vibrato."""
    out = np.zeros(total_n)
    phrases = []
    for e in sorted(events):
        if phrases and e[0] - (phrases[-1][-1][0] + phrases[-1][-1][1]) < 0.03:
            phrases[-1].append(e)
        else:
            phrases.append([e])
    for ph in phrases:
        t0 = ph[0][0]
        t1 = ph[-1][0] + ph[-1][1] + 0.18
        n = ns(t1 - t0)
        t = tvec(n) + t0
        semis = np.full(n, float(ph[0][2]))
        amp = np.zeros(n)
        vib = np.zeros(n)
        for i, (s, d, m, v, fl) in enumerate(ph):
            seg = t >= s
            if i:
                prev = ph[i - 1][2]
                semis[seg] = prev + (m - prev) * smoothstep((t[seg] - s) / glide)
            else:
                semis[seg] = m
            amp[seg] = v
            vib[seg] = 0.45 * smoothstep((t[seg] - s - 0.05) / 0.15)
        k = np.hanning(ns(0.03))
        amp = np.convolve(amp, k / k.sum(), mode="same")
        tt = tvec(n)
        env = smoothstep(tt / 0.06) * smoothstep((n / SR - tt) / 0.15)
        lfo = np.sin(TWO_PI * 5.8 * tt + rng.uniform(0, TWO_PI))
        f = midi_hz(semis + vib * lfo + 0.04 * smooth_noise(n, 3, rng))
        phs = TWO_PI * np.cumsum(f) / SR
        y = (np.sin(phs) + 0.1 * np.sin(2 * phs) + 0.05 * np.sin(3 * phs)) * amp * env
        s0 = ns(t0)
        e0 = min(total_n, s0 + n)
        out[s0:e0] += y[:e0 - s0]
    return out


def tom(rng, vel=1.0, f=140.0):
    n = ns(0.45)
    t = tvec(n)
    fr = f * (1 + 0.6 * np.exp(-t / 0.03))
    y = np.sin(TWO_PI * np.cumsum(fr) / SR) * np.exp(-t / 0.18)
    y += 0.3 * filt(rng.standard_normal(n), ("bp", 900, 1.0)) * np.exp(-t / 0.02)
    return sat(y * 1.3, 1.4) * smoothstep(t / 0.001) * vel


def crowd_hey(rng):
    base = voice_hey(rng)
    n = len(base) + ns(0.06)
    out = np.zeros(n)
    for i in range(7):
        r = rng.uniform(0.82, 1.2)
        pos = np.arange(int(len(base) / r)) * r
        y = np.interp(pos, np.arange(len(base)), base)
        place(out, y * rng.uniform(0.5, 1.0), ns(rng.uniform(0, 0.05)))
    return out / np.max(np.abs(out))


def chant_note(midi, dur, rng, voices=6):
    """Crowd singing 'oh' on a note: detuned formant voices, men an octave down."""
    n = ns(dur + 0.08)
    t = tvec(n)
    out = np.zeros(n)
    for i in range(voices):
        m = midi - (12 if i % 2 else 0)
        f0 = midi_hz(m) * (1 + rng.uniform(-0.012, 0.012)) * (1 + 0.01 * smooth_noise(n, 4, rng))
        sc = 1.12 if i % 2 == 0 else 1.0
        fm = [(570 * sc, 80, 1.0), (840 * sc, 90, 0.6), (2410 * sc, 170, 0.12)]
        amp = smoothstep(t / 0.04) * smoothstep((dur + 0.05 - t) / 0.08)
        out += formant_voice(n, f0, fm, rng, amp=amp, breath=0.3, jitter=0.01, maxf=4500) * rng.uniform(0.6, 1.0)
    return out / max(np.max(np.abs(out)), 1e-9)


# ----------------------------------------------------------------------------- song helpers
def place_line(s: Song, bus, fn, line, bar, transpose=0, vel=0.9, length=0.92):
    for beat, dur, m, fl in parse_line(line):
        b = beat + bar * 4
        d = (s.t(b + dur) - s.t(b)) * (0.5 if "^" in fl else length)
        s.add(bus, fn(m + transpose, d, vel * s.rng.uniform(0.9, 1.05)), b, 1.0)


def theremin_line(s: Song, events_out, line, bar, transpose=0, vel=0.9):
    for beat, dur, m, fl in parse_line(line):
        b = beat + bar * 4
        t0 = s.t(b)
        events_out.append((t0, s.t(b + dur) - t0, m + transpose, vel, fl))


def oompah(s: Song, bar0, bar1, lo=33, vel=0.9):
    """Tuba 'oom' on beats 1 and 3 (root, then fifth)."""
    for bar in range(bar0, bar1):
        for bi in (0, 2):
            b = bar * 4 + bi
            root, q, bass = ins.parse_chord(s.chord_at(b))
            r = lo + ((bass - lo) % 12)
            m = r if bi == 0 or bass != root else (r + 7 if r + 7 <= lo + 14 else r - 5)
            s.add("tuba", tuba_note(m, 0.55 * s.beat_s, vel * s.rng.uniform(0.9, 1.0)), b)


def banjo_pah(s: Song, bar0, bar1, vel=0.5):
    """The 'pah': short banjo chord pinches on beats 2 and 4."""
    for bar in range(bar0, bar1):
        for bi in (1, 3):
            b = bar * 4 + bi
            tones = ins.chord_tones(s.chord_at(b), 62, 76)[:3]
            for j, m in enumerate(tones):
                y = s.cache.get(("banjo", m, 5), lambda r, m=m: ins.banjo_pluck(m, r))
                y = y * np.exp(-tvec(len(y)) / 0.12)
                s.add("banjo", y, b, vel, jitter=0.002)


# ----------------------------------------------------------------------------- songs
META2 = {  # name: BPM, key, bars, description, trigger
    "music_duckpond": (105, "F major", 16, "Lazy sunny pond: ukulele strums, whistled tune, soft brushes.",
                       "Duck pond stage battle"),
    "music_fair": (135, "C major", 32, "Carnival calliope over banjo boom-chick and oom-pah tuba; minor midway "
                   "section.", "County fair stage battle"),
    "music_tornado": (160, "E minor", 32, "Frantic storm hoedown: 16th-note fiddle runs, pounding kick and toms.",
                      "Tornado stage battle"),
    "music_cropcircle": (120, "A minor", 16, "Spooky sci-fi hoedown: theremin lead with portamento over banjo "
                         "and echoing chip arps.", "Crop circle / UFO stage battle"),
    "music_barnball": (140, "Bb major", 16, "Stadium march: brass-ish square fanfare, snare rolls, crowd chant "
                       "and HEY! shouts.", "Barnball (sports mode)"),
}


def _song(name, swing=0.5):
    bpm, key, bars, desc, trig = META2[name]
    return Song(name, bpm, bars, key, swing=swing, desc=desc, trigger=trig)


def song_duckpond():
    s = _song("music_duckpond", swing=0.6)
    s.set_chords("F | F | Bb | F | Dm | Gm | C7 | C7 | F | F7 | Bb | Bbm | F | D7 | Gm C7 | F")
    mel = ("A5 . . . C6 . A5 G5 | F5 . . . . . - - | D6 . . . C6 . Bb5 . | A5 . . . . . - - | "
           "F5 . A5 . D6 . . C6 | Bb5 . . A5 G5 . F5 . | E5 . . . G5 . . . | - - - - C5 D5 E5 G5 | "
           "A5 . . . C6 . A5 G5 | F5 . . . Eb5 . C5 . | D5 . F5 . Bb5 . . A5 | Db6 . . . Bb5 . . . | "
           "C6 . . . A5 . . . | F#5 . . A5 C6 . . A5 | G5 . Bb5 . E5 . G5 . | F5 . . . . . - -")
    s.line("whistle", "whistle", mel, 0, transpose=12, vel=0.85)
    rng = np.random.default_rng(seed_for("duckpond_uke"))
    for bar in range(16):
        for bb, down, v in ((0, True, 0.8), (1, True, 0.55), (1.5, False, 0.45), (2.5, False, 0.45), (3, True, 0.6),
                            (3.5, False, 0.4)):
            b = bar * 4 + bb
            s.add("uke", uke_strum(s, s.chord_at(b), down, v, rng), b, 1.0, jitter=0.004)
    s.banjo_roll("banjo", 8, 16, "fwd_rev", vel=0.35, lo=57, hi=77, drone=72, accent=1.1)
    s.boom_chick(0, 16, vel=0.8, walk_bars=(7, 15))
    s.drums("brush", ins.brush, "x.g.o.g.x.g.o.g.", 0, 16, vel=0.75)
    s.drums("kick", ins.kick, "x.........x.....", 0, 16, vel=0.5)
    over = {"uke": (-22.0, -0.3, 0.15, UKE_EQ), "banjo": (-26.0, 0.3, 0.15, ins.BANJO_EQ),
            "brush": (-27.0, 0.15, 0.2, None), "kick": (-23.0, 0.0, 0.0, None), "bass": (-17.5, 0.0, 0.0, ins.BASS_EQ)}
    return s, over, {}, {}


def song_fair():
    s = _song("music_fair", swing=0.52)
    A = "C | C | G7 | C | C | F | G7 | C"
    B = "F | C | G7 | C | F | C | D7 | G7"
    Cm = "Am | E7 | Am | E7 | F | C | G7 | C"
    s.set_chords(f"{A} | {B} | {A} | {Cm}")
    ma = ("E5 . D#5 E5 G5 . E5 . | C5 . . . E5 . G5 . | F5 . E5 F5 A5 . F5 . | E5 . . . G5 . C6 . | "
          "E6 . D#6 E6 C6 . G5 . | A5 . G#5 A5 F5 . C5 . | D5 . F5 . B5 . A5 G5 | C6 . . . G5 . C5 .")
    mb = ("A5 . . C6 A5 . F5 . | G5 . . E5 C5 . E5 . | F5 . . D5 B4 . D5 F5 | E5 . . . . . G5 . | "
          "A5 . . C6 F6 . E6 . | E6 . . C6 G5 . E5 . | F#5 . A5 . C6 . A5 . | G5 . F5 . D5 . B4 .")
    mc = ("A5 . . G#5 A5 . E5 . | G#5 . . . B5 . D6 . | C6 . . B5 A5 . E5 . | D5 . . C5 B4 . G#4 . | "
          "A4 . C5 . F5 . A5 . | G5 . . E5 C5 . E5 . | D5 . G5 . B5 . D6 . | C6 . . . - - - -")
    for bar, line in ((0, ma), (8, mb), (16, ma), (24, mc)):
        place_line(s, "calliope", lambda m, d, v: calliope_note(m, d, v, s.rng), line, bar)
        place_line(s, "calliope2", lambda m, d, v: calliope_note(m, d, v, s.rng), line, bar, transpose=-12, vel=0.6)
    s.line("banjo_lead", "banjo", ma, 16, vel=0.55)
    s.line("fiddle", "fiddle", mc, 24, vel=0.7, transpose=-12)
    oompah(s, 0, 32)
    banjo_pah(s, 0, 32)
    s.banjo_roll("banjo", 8, 16, "forward", vel=0.4, lo=55, hi=76, drone=67)
    s.strums(0, 32, [(1, True, True, 0.8), (3, True, True, 0.8)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.7)
    s.drums("snare", ins.snare, "....x.......x...", 8, 32, vel=0.45)
    s.drums("wash", ins.washboard, "x.x.x.x.x.x.x.x.", 0, 32, vel=0.55)
    for b in (0, 8, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.7)
    over = {"calliope": (-18.0, 0.1, 0.22, CALLIOPE_EQ), "calliope2": (-24.0, -0.2, 0.22, CALLIOPE_EQ),
            "tuba": (-16.5, 0.0, 0.03, TUBA_EQ), "banjo": (-23.0, -0.3, 0.14, ins.BANJO_EQ),
            "banjo_lead": (-23.0, -0.35, 0.14, ins.BANJO_EQ), "fiddle": (-22.0, 0.3, 0.2, ins.FIDDLE_EQ)}
    return s, over, {}, {}


def song_tornado():
    s = _song("music_tornado", swing=0.5)
    A = "Em | D | C | B7 | Em | D | C B7 | Em"
    B = "Am | Em | Am | B7 | C | G | Am | B7"
    s.set_chords(f"{A} | {A} | {B} | {B}")
    fa = ("E5 F#5 G5 A5 B5 A5 G5 F#5 E5 F#5 G5 E5 B4 . E5 . | F#5 G5 A5 B5 A5 G5 F#5 E5 D5 E5 F#5 D5 A4 . D5 . | "
          "G5 A5 G5 F#5 E5 F#5 G5 E5 C5 D5 E5 C5 G4 . C5 . | D#5 E5 F#5 A5 B5 A5 F#5 D#5 B4 C5 B4 A4 F#4 . B4 . | "
          "E5 F#5 G5 A5 B5 A5 G5 F#5 E5 F#5 G5 E5 B4 . E5 . | F#5 G5 A5 B5 A5 G5 F#5 E5 D5 E5 F#5 D5 A4 . D5 . | "
          "C6 B5 A5 G5 E5 G5 C6 E6 D#6 C6 B5 A5 F#5 A5 D#5 F#5 | E5 . . . B4 . . . E5 . . . - - - -")
    fb = ("A5~ . . . . . . . C6 . B5 . A5 . E5 . | G5 . . . . . . . B5 . A5 . G5 . E5 . | "
          "A5 . . . C6 . . . E6 . . . D6 . C6 . | B5 . . . . . . . D#6 . C6 . B5 . A5 . | "
          "E6 . . . . . . . D6 . C6 . B5 . G5 . | D6 . . . . . . . B5 . A5 . G5 . D5 . | "
          "C6 B5 A5 G5 A5 B5 C6 D6 E6 D6 C6 B5 A5 G5 F#5 E5 | D#5 E5 F#5 G5 A5 B5 C6 D#6 B5 . . . F#5 . B4 .")
    s.line("fiddle", "fiddle", fa, 0)
    s.line("fiddle", "fiddle", fa, 8)
    s.line("square", "square", fa, 8, vel=0.45, transpose=-12, duty=0.25)
    s.line("fiddle", "fiddle", fb, 16)
    s.arp("square2", 16, 24, pattern=(0, 1, 2, 1), lo=64, hi=84, vel=0.5, step=0.25)
    s.line("fiddle", "fiddle", fb, 24)
    s.line("fiddle2", "fiddle", fb, 24, vel=0.75, transpose=-12)
    s.line("square", "square", fb, 24, vel=0.4, duty=0.125)
    s.banjo_roll("banjo", 0, 32, "forward", vel=0.45, lo=52, hi=76, drone=64)
    from .music import _pedal
    for bar in range(32):
        halves = [_pedal(40 + ((ins.parse_chord(s.chord_at(bar * 4 + h))[2] - 40) % 12)) for h in (0, 2)]
        s.line("bass", "bass", " ".join(halves[0].split()[:4] + halves[1].split()[4:]), bar, vel=0.9, legato=0.7)
    s.strums(0, 32, [(b + o, True, True, 0.75) for b in range(4) for o in (0, 0.5)], vel=0.5)
    s.drums("kick", ins.kick, "x...x...x...x...", 0, 32, vel=1.0, kind="punch")
    s.drums("snare", ins.snare, "....X.......X...", 0, 32, vel=0.8)
    s.drums("wash", ins.washboard, "xxXxxxXxxxXxxxXx", 0, 32, vel=0.6)
    rng = np.random.default_rng(seed_for("tornado_toms"))
    for bar in range(3, 32, 4):
        for k, st in enumerate((10, 12, 13, 14, 15)):
            s.add("tom", tom(rng, 0.8 + 0.05 * k, 170 - 18 * k), bar * 4 + st * 0.25, 1.0, jitter=0.002)
    from .sfx2 import tornado_loop
    wind = tornado_loop(np.random.default_rng(seed_for("tornado_music_wind")))
    t = tvec(len(wind))
    wind = wind * smoothstep(t / 0.8) * smoothstep((t[-1] - t) / 1.0)
    for bar in (0, 16):
        s.add("wind", wind, bar * 4, 1.0, jitter=0)
    for b in (0, 8, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.8)
    over = {"tom": (-21.0, 0.05, 0.12, None), "wind": (-27.0, 0.0, 0.05, None), "kick": (-18.0, 0.0, 0.0, None)}
    return s, over, {}, {}


def song_cropcircle():
    s = _song("music_cropcircle", swing=0.55)
    s.set_chords("Am | Am | F | E7 | Am | Am | Dm | E7 | F | G | Em | Am | Dm | Am | E7 | E7")
    mel = ("E5 . . . . . A5 . | C6 . . . B5 . A5 . | A5 . . . . . F5 . | G#5 . . . . . B4 . | "
           "E5 . . . . . A5 . | E6 . . . D6 . C6 . | D6 . . . F5 . A5 . | G#5 . . . . . . . | "
           "F5 . . . A5 . C6 . | D6 . . . B5 . G5 . | B5 . . . . . E5 . | A5 . . . C6 . E6 . | "
           "F6 . . . E6 . D6 . | C6 . . . A5 . E5 . | G#5 . . . B5 . D6 . | E6 . . . . . - -")
    ev = []
    theremin_line(s, ev, mel, 0)
    s.buses["theremin"] += theremin_track(ev, s.N + s.tail, np.random.default_rng(seed_for("cropcircle_theremin")))
    s.banjo_roll("banjo", 0, 16, "alt", vel=0.45, lo=57, hi=76, drone=64)
    s.arp("square2", 8, 16, pattern=(0, 2, 1, 2), lo=64, hi=84, vel=0.5, step=0.5, duty=0.25)
    s.boom_chick(0, 16, pizz=True, vel=0.95)
    s.strums(0, 16, [(1, True, True, 0.6), (3, True, True, 0.6)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 16, vel=0.7)
    s.drums("wash", ins.washboard, "..x...x...x...x.", 0, 16, vel=0.55)
    s.drums("snare", ins.snare, "....x.......x...", 8, 16, vel=0.4)
    delays = {"square2": (0.75 * s.beat_s, 0.55, 0.6), "theremin": (0.5 * s.beat_s, 0.35, 0.25)}
    over = {"theremin": (-18.5, 0.15, 0.3, THEREMIN_EQ), "square2": (-25.0, -0.35, 0.3, ins.SQUARE_EQ)}
    return s, over, delays, {"reverb_t60": 1.4}


def song_barnball():
    s = _song("music_barnball", swing=0.5)
    s.set_chords("Bb | Bb | Eb | Bb | Bb | Gm | C7 | F7 | Bb | Bb | Eb | Eb | Bb | G7 | Cm F7 | Bb")
    lead = ("F4 . Bb4 . D5 . F5 . | Bb5 . . . A5 . F5 . | G5 . . Eb5 G5 . Bb5 . | F5 . . . D5 . Bb4 . | "
            "F4 . Bb4 . D5 . F5 . | G5 . . . Bb5 . D6 . | C6 . Bb5 . G5 . E5 . | F5 . . . Eb5 . C5 . | "
            "D5 . D5 . D5 . F5 . | Bb5 . . . F5 . . . | Eb5 . Eb5 . Eb5 . G5 . | C6 . . . G5 . . . | "
            "F5 . F5 . D5 . F5 . | B5 . . . G5 . D5 . | C5 . Eb5 . A4 . C5 . | Bb4 . . . - - - -")
    harm = ("D4 . F4 . Bb4 . D5 . | F5 . . . F5 . D5 . | Eb5 . . Bb4 Eb5 . G5 . | D5 . . . Bb4 . F4 . | "
            "D4 . F4 . Bb4 . D5 . | D5 . . . G5 . Bb5 . | G5 . G5 . E5 . C5 . | C5 . . . C5 . A4 . | "
            "Bb4 . Bb4 . Bb4 . D5 . | F5 . . . D5 . . . | Bb4 . Bb4 . Bb4 . Eb5 . | G5 . . . Eb5 . . . | "
            "D5 . D5 . Bb4 . D5 . | G5 . . . D5 . B4 . | G4 . C5 . F4 . A4 . | F4 . . . - - - -")
    place_line(s, "brass", brass_note, lead, 0, vel=0.9, length=0.85)
    place_line(s, "brass2", brass_note, harm, 0, vel=0.8, length=0.85)
    rng = np.random.default_rng(seed_for("barnball_chant"))
    for beat, dur, m, fl in parse_line(lead):
        if 32 <= beat < 60:  # bars 9-15: the crowd sings along
            d = s.t(beat + dur) - s.t(beat)
            s.add("crowd", chant_note(m - 12, d * 0.9, rng), beat, 1.0, jitter=0.01)
    hey = crowd_hey(np.random.default_rng(seed_for("barnball_hey")))
    for bar in (3, 7, 11, 15):
        s.add("crowd_hey", hey, bar * 4 + 3, 1.0, jitter=0)
    oompah(s, 0, 16, lo=34, vel=0.95)
    s.drums("kick", ins.kick, "x.......x.......", 0, 16, vel=0.9, kind="boom")
    s.drums("snare", ins.snare, "x.gxx.g.X.gxx.gg", 0, 16, vel=0.7)
    for bar in (3, 7, 11, 15):  # 16th-note roll building into the next phrase
        s.drums("snare", ins.snare, "........gggxxxXX", bar, bar + 1, vel=0.75, kind="roll")
    s.drums("clap", ins.clap, "....x.......x...", 8, 16, vel=0.9)
    for b in (0, 8):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.9)
    s.strums(0, 16, [(1, True, True, 0.7), (3, True, True, 0.7)])
    over = {"brass": (-18.0, 0.1, 0.22, BRASS_EQ), "brass2": (-22.0, -0.25, 0.22, BRASS_EQ),
            "tuba": (-16.5, 0.0, 0.05, TUBA_EQ), "crowd": (-24.0, 0.0, 0.35, (("hp", 120, 2),)),
            "crowd_hey": (-22.0, 0.0, 0.35, None), "snare": (-22.0, 0.05, 0.2, None)}
    return s, over, {}, {"reverb_t60": 1.8, "wet": 0.6}


SONGS2 = [song_duckpond, song_fair, song_tornado, song_cropcircle, song_barnball]


def render(fn):
    s, over, delays, opts = fn()
    mixv, stems = mixdown(s, over, delays, **opts)
    return s, mixv
