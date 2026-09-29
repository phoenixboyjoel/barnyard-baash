"""Tiny sequencer plus the eight Barnyard Baash music loops.

Melody notation: bars separated by '|'. A bar holds 4, 6, 8, 12 or 16 tokens that split it
evenly. Token = note ('F#5'), '.' (hold previous note), '-' (rest). Flags after a note:
'~' scoop up into the note, '^' staccato, '*' measured tremolo (re-bow every step).

Loops: everything renders into a buffer one loop long plus a tail; the tail (ringing notes,
reverb, echoes) is folded back onto the start so the loop point is seamless.
"""
from __future__ import annotations

from collections import defaultdict
from math import floor

import numpy as np

from . import instruments as ins
from .dsp import (SR, fftconv, filt, lufs, midi_hz, minphase_ir, ns, pan_gains, place, rng_for, room_ir,
                  seed_for, softclip, undb, active_rms, echo_ir, sat, read_at, tvec, smoothstep)

TARGET_LUFS = -16.0
CEILING_DB = -1.6  # pre-encode ceiling; Vorbis overshoot is checked after encoding


# ----------------------------------------------------------------------------- parsing
def parse_line(s: str, beats_per_bar: int = 4):
    events = []
    cur = None
    for bi, bar in enumerate(s.split("|")):
        toks = bar.split()
        if len(toks) not in (1, 2, 3, 4, 6, 8, 12, 16):
            raise ValueError(f"bar {bi + 1} has {len(toks)} tokens: {bar!r}")
        step = beats_per_bar / len(toks)
        for ti, tok in enumerate(toks):
            beat = bi * beats_per_bar + ti * step
            if tok == ".":
                if cur is not None:
                    cur[1] += step
            elif tok == "-":
                cur = None
            else:
                flags = "".join(c for c in tok if c in "~^*!")
                cur = [beat, step, ins.note_midi(tok.rstrip("~^*!")), flags]
                events.append(cur)
    return events


def parse_chords(s: str):
    """Returns list of (start_beat, dur_beats, symbol)."""
    out = []
    for bi, bar in enumerate(s.split("|")):
        toks = bar.split()
        step = 4 / len(toks)
        for ti, tok in enumerate(toks):
            out.append((bi * 4 + ti * step, step, tok))
    return out


def bars_of(s: str) -> int:
    return len(s.split("|"))


# ----------------------------------------------------------------------------- song object
class Song:
    def __init__(self, name, bpm, bars, key, swing=0.5, swing_grid=16, desc="", trigger=""):
        total = bars * 4 * 60 * SR / bpm
        if abs(total - round(total)) > 1e-6:
            raise ValueError(f"{name}: {bars} bars at {bpm} BPM is not a whole number of samples")
        self.name, self.bpm, self.bars, self.key = name, bpm, bars, key
        self.desc, self.trigger = desc, trigger
        self.N = int(round(total))
        self.beat_s = 60.0 / bpm
        self.tail = ns(6.0)
        self.buses = defaultdict(lambda: np.zeros(self.N + self.tail))
        self.bowed = defaultdict(list)
        self.rng = rng_for(name)
        self.cache = ins.PluckCache(seed_for(name))
        self.swing, self.swing_grid = swing, swing_grid
        self.mix = {}
        self.chords = []

    @classmethod
    def of(cls, name, swing=0.5, swing_grid=16):
        bpm, key, bars, desc, trig = META[name]
        return cls(name, bpm, bars, key, swing=swing, swing_grid=swing_grid, desc=desc, trigger=trig)

    # time --------------------------------------------------------------
    def t(self, beat: float) -> float:
        g = 4.0 / self.swing_grid
        pos = beat / (2 * g)
        whole = floor(pos + 1e-9)
        fr = pos - whole
        s = self.swing
        f2 = fr / 0.5 * s if fr < 0.5 else s + (fr - 0.5) / 0.5 * (1 - s)
        return (whole + f2) * 2 * g * self.beat_s

    def add(self, bus, sig, beat, gain=1.0, jitter=0.003):
        tt = self.t(beat) + (self.rng.normal(0, jitter) if jitter else 0.0)
        st = ns(tt)
        if st < 0:  # an early hit on the first downbeat belongs at the end of the loop
            st += self.N
        place(self.buses[bus], sig, st, gain)

    def set_chords(self, s: str):
        self.chords = parse_chords(s)
        if bars_of(s) != self.bars:
            raise ValueError(f"{self.name}: chord chart has {bars_of(s)} bars, song has {self.bars}")

    def chord_at(self, beat):
        for b0, d, sym in self.chords:
            if b0 <= beat + 1e-6 < b0 + d:
                return sym
        return self.chords[-1][2]

    # parts -------------------------------------------------------------
    def line(self, bus, inst, s, bar=0, vel=0.9, transpose=0, **kw):
        ev = parse_line(s)
        off = bar * 4
        for beat, dur, m, fl in ev:
            b = beat + off
            v = vel * (1.12 if "!" in fl else 1.0) * self.rng.uniform(0.9, 1.05)
            m = m + transpose
            if inst in ("fiddle", "whistle"):
                t0 = self.t(b)
                self.bowed[bus].append((t0, self.t(b + dur) - t0, m, v, fl))
            elif inst == "banjo":
                y = self.cache.get(("banjo", m, int(self.rng.integers(3))), lambda r, m=m: ins.banjo_pluck(m, r))
                self.add(bus, y, b, v)
                if kw.get("fill") and dur >= 1.0:  # banjo players fill held notes with drone/chord plinks
                    self._banjo_fill(bus, b, dur, kw.get("drone", 67))
            elif inst == "square":
                d = (self.t(b + dur) - self.t(b)) * (0.5 if "^" in fl else 0.92)
                self.add(bus, ins.square_note(m, d, v, duty=kw.get("duty", 0.25)), b, 1.0)
            elif inst == "bass":
                d = (self.t(b + dur) - self.t(b)) * kw.get("legato", 0.85)
                self.add(bus, ins.bass_note(m, d, v, deep=kw.get("deep", False), rng=self.rng), b, 1.0)
            else:
                raise ValueError(inst)

    def _banjo_fill(self, bus, b, dur, drone):
        k = b + 0.5
        tones = ins.chord_tones(self.chord_at(b), 62, 74)
        i = 0
        while k < b + dur - 0.01:
            m = drone if i % 2 == 0 else tones[(i // 2) % len(tones)]
            y = self.cache.get(("banjo", m, 9), lambda r, m=m: ins.banjo_pluck(m, r))
            self.add(bus, y, k, 0.4)
            k += 0.5
            i += 1

    def banjo_roll(self, bus, bar0, bar1, pattern="forward", vel=0.6, lo=55, hi=76, drone=67, accent=1.25):
        pats = {"forward": [0, 1, 2, 3, 1, 2, 3, 2], "fwd_rev": [0, 1, 2, 3, 2, 1, 0, 3],
                "alt": [0, 2, 3, 1, 0, 2, 3, 1], "square": [0, 1, 2, 1, 0, 1, 2, 1]}
        pat = pats[pattern]
        for bar in range(bar0, bar1):
            for st in range(16):
                b = bar * 4 + st * 0.25
                sym = self.chord_at(b)
                tones = ins.chord_tones(sym, lo, hi)
                root = ins.parse_chord(sym)[0]
                low = [m for m in tones if m % 12 == root][:1] or tones[:1]
                mid = [m for m in tones if m > low[0] + 2][:2]
                while len(mid) < 2:
                    mid.append(mid[-1] + 12 if mid else low[0] + 12)
                voice = [low[0], mid[0], mid[1], drone]
                m = voice[pat[st % 8]]
                v = vel * (accent if st % 4 == 0 else 1.0) * self.rng.uniform(0.85, 1.05)
                y = self.cache.get(("banjo", m, st % 3), lambda r, m=m: ins.banjo_pluck(m, r))
                self.add(bus, y, b, v, jitter=0.004)

    def boom_chick(self, bar0, bar1, bus="bass", vel=0.9, walk_bars=(), lo=36, legato=0.7, pizz=False):
        for bar in range(bar0, bar1):
            for beat_i in (0, 2):
                b = bar * 4 + beat_i
                root, q, bass = ins.parse_chord(self.chord_at(b))
                r = lo + ((bass - lo) % 12)
                if beat_i == 2 and bass == root:
                    fifth = r + 7 if r + 7 <= lo + 14 else r - 5
                    m = fifth
                else:
                    m = r
                if beat_i == 2 and bar in walk_bars:
                    self._walk(bus, b, vel)
                    continue
                d = (0.35 if pizz else legato) * self.beat_s
                self.add(bus, ins.bass_note(m, d, vel * self.rng.uniform(0.92, 1.0), rng=self.rng), b)

    def _walk(self, bus, b, vel, lo=36):
        nxt = ins.parse_chord(self.chord_at(b + 2.01))
        target = lo + ((nxt[2] - lo) % 12)
        scale = self.scale_notes()
        below = [m for m in scale if target - 6 <= m < target][-3:]
        while len(below) < 3:
            below.insert(0, below[0] - 2 if below else target - 5)
        for i, m in enumerate(below[:3]):
            bb = b - 1 + i
            self.add(bus, ins.bass_note(m, 0.55 * self.beat_s, vel * 0.9, rng=self.rng), bb)

    def scale_notes(self):
        tonic, mode = self.key.split()
        pc = ins.note_midi(tonic + "0") % 12
        steps = (0, 2, 4, 5, 7, 9, 11) if mode == "major" else (0, 2, 3, 5, 7, 8, 10)
        pcs = {(pc + s) % 12 for s in steps}
        return [m for m in range(24, 60) if m % 12 in pcs]

    def walking_bass(self, bar0, bar1, bus="bass", vel=0.85, lo=36):
        scale = self.scale_notes()
        for bar in range(bar0, bar1):
            for beat_i in range(4):
                b = bar * 4 + beat_i
                sym = self.chord_at(b)
                root, q, bass = ins.parse_chord(sym)
                r = lo + ((bass - lo) % 12)
                nxt = ins.parse_chord(self.chord_at(b + 1))
                nr = lo + ((nxt[2] - lo) % 12)
                if beat_i == 0:
                    m = r
                elif beat_i == 1:
                    m = r + q[1]
                elif beat_i == 2:
                    m = r + 7 if r + 7 < lo + 17 else r - 5
                else:  # chromatic or diatonic approach to the next bar's root
                    nb = lo + ((ins.parse_chord(self.chord_at(b + 1.01))[2] - lo) % 12)
                    m = nb - 1 if (bar % 2 == 0) else nb + 2 if nb + 2 in scale else nb + 1
                self.add(bus, ins.bass_note(m, 0.8 * self.beat_s, vel * self.rng.uniform(0.9, 1.0),
                                            rng=self.rng), b)

    def strums(self, bar0, bar1, hits, bus="guitar", vel=0.7):
        """hits: list of (beat_in_bar, down, mute, vel_scale)."""
        for bar in range(bar0, bar1):
            for bb, down, mute, vs in hits:
                b = bar * 4 + bb
                notes = ins.guitar_voicing(self.chord_at(b))
                y = ins.strum(notes, self.cache, self.rng, down=down, mute=mute, vel=vel * vs,
                              var=int(self.rng.integers(3)))
                self.add(bus, y, b, 1.0, jitter=0.004)

    def drums(self, bus, fn, pattern: str, bar0, bar1, vel=0.9, vary=3, **kw):
        """pattern: 16 chars per bar ('x' hit, 'X' accent, 'g' ghost, 'o' open/alt, '.' rest)."""
        if len(pattern) not in (8, 16, 32, 64):
            raise ValueError(pattern)
        per_bar = 16
        steps = len(pattern)
        kits = {}
        for bar in range(bar0, bar1):
            for st in range(per_bar):
                idx = ((bar - bar0) * per_bar + st) % steps
                c = pattern[idx]
                if c == ".":
                    continue
                v = {"x": 0.75, "X": 1.0, "g": 0.35, "o": 0.8}[c] * vel
                key = (c, int(self.rng.integers(vary)))
                if key not in kits:
                    alt = {}
                    if c == "o":
                        alt = {ins.hat: {"open_": True}, ins.washboard: {"scrape": True},
                               ins.brush: {"swish": True}}.get(fn, {})
                    kits[key] = fn(np.random.default_rng(seed_for(self.name + bus + repr(key))), **alt, **kw)
                self.add(bus, kits[key], bar * 4 + st * 0.25, v * self.rng.uniform(0.9, 1.05), jitter=0.002)

    def arp(self, bus, bar0, bar1, pattern=(0, 1, 2, 1), lo=67, hi=86, vel=0.5, step=0.25, duty=0.125):
        k = 0
        b = bar0 * 4
        while b < bar1 * 4 - 1e-6:
            tones = ins.chord_tones(self.chord_at(b), lo, hi)[:3]
            m = tones[pattern[k % len(pattern)] % len(tones)]
            d = self.t(b + step) - self.t(b)
            self.add(bus, ins.square_note(m, d * 0.8, vel, duty=duty, vib=False, blip=False), b, 1.0, jitter=0)
            b += step
            k += 1


# ----------------------------------------------------------------------------- mixing
MIX = {  # bus: (active-RMS level dB, pan, reverb send, EQ)
    "bass": (-17.0, 0.0, 0.0, ins.BASS_EQ),
    "kick": (-19.0, 0.0, 0.0, None),
    "snare": (-24.0, 0.05, 0.18, None),
    "wash": (-28.0, 0.25, 0.10, None),
    "clap": (-25.0, -0.1, 0.22, None),
    "hat": (-29.0, 0.2, 0.05, None),
    "brush": (-28.0, 0.15, 0.2, None),
    "cymbal": (-27.0, -0.2, 0.2, None),
    "banjo": (-22.0, -0.3, 0.14, ins.BANJO_EQ),
    "banjo_lead": (-19.0, -0.22, 0.14, ins.BANJO_EQ),
    "guitar": (-25.0, 0.38, 0.12, ins.GUITAR_EQ),
    "fiddle": (-18.5, 0.24, 0.2, ins.FIDDLE_EQ),
    "fiddle2": (-21.0, -0.1, 0.2, ins.FIDDLE_EQ),
    "square": (-23.0, -0.15, 0.15, ins.SQUARE_EQ),
    "square2": (-27.0, 0.35, 0.18, ins.SQUARE_EQ),
    "whistle": (-19.5, 0.1, 0.25, ins.WHISTLE_EQ),
    "chop": (-20.0, -0.12, 0.08, None),
    "fx": (-24.0, 0.0, 0.15, None),
    "vinyl": (-40.0, 0.0, 0.0, None),
}


def mixdown(song: Song, overrides=None, delays=None, reverb_t60=1.0, wet=0.55):
    N = song.N
    cfg = dict(MIX)
    cfg.update(overrides or {})
    delays = delays or {}
    # render bowed parts
    for bus, ev in song.bowed.items():
        kind = "whistle" if bus.startswith("whistle") else "fiddle"
        step = song.beat_s / 4
        song.buses[bus] += ins.fiddle_track(ev, N + song.tail, np.random.default_rng(seed_for(song.name + bus)),
                                            step_s=step, kind=kind)[:N + song.tail]
    dry = np.zeros((N, 2))
    send = np.zeros(N)
    stems = {}
    for bus, x in song.buses.items():
        y = x[:N].copy()
        rest = x[N:]
        for i in range(0, len(rest), N):  # fold the tail onto the loop start
            seg = rest[i:i + N]
            y[:len(seg)] += seg
        lvl, pan, snd, eq = cfg[bus]
        if eq:
            y = fftconv(y, minphase_ir(tuple(eq)), circular=True)
        if bus in delays:
            d_s, fb, mixv = delays[bus]
            taps = [0.0] + [d_s * k for k in range(1, 6)]
            gains = [1.0] + [mixv * fb ** (k - 1) for k in range(1, 6)]
            h = echo_ir(taps, gains)
            h[0] = 0.0
            h = filt(h, ("lp", 3500, 1), full=True)
            h[0] += 1.0
            y = fftconv(y, h, circular=True)
        r = active_rms(y)
        if r <= 0:
            continue
        y *= undb(lvl) / r
        stems[bus] = y
        gl, gr = pan_gains(pan)
        dry[:, 0] += y * gl * np.sqrt(2)
        dry[:, 1] += y * gr * np.sqrt(2)
        send += y * snd
    ir = room_ir(reverb_t60, seed=seed_for(song.name + "room"))
    ir_hp = np.stack([filt(ir[:, c], ("hp", 250, 2), ("lp", 7000, 1)) for c in range(2)], 1)
    wetsig = np.stack([fftconv(send, ir_hp[:, c], circular=True) for c in range(2)], 1) * wet
    mixv = dry + wetsig
    # master: gentle glue EQ, then loudness + soft ceiling
    for c in range(2):
        mixv[:, c] = fftconv(mixv[:, c], minphase_ir((("hp", 30, 2), ("hs", 9000, 1.0))), circular=True)
    mixv -= mixv.mean(axis=0)
    for _ in range(4):
        g = TARGET_LUFS - lufs(mixv)
        mixv = softclip(mixv * undb(g), undb(CEILING_DB))
    return mixv, stems


# ----------------------------------------------------------------------------- songs
META = {  # name: BPM, key, bars, description, trigger
    "music_title": (128, "G major", 32,
        "Main theme. Banjo states the 4-bar hook, fiddle answers; B section on Em-C-G-D.",
        "Title screen and main menu"),
    "music_lobby": (100, "C major", 16,
        "Laid-back front-porch groove: whistled tune, banjo rolls, walking bass, brushes.",
        "Character select / lobby"),
    "music_barnyard": (150, "D major", 32,
        "Battle hoedown, AABB fiddle tune over driving boom-chick.",
        "Barnyard stage battle"),
    "music_hayloft": (140, "D minor", 32,
        "Spooky-fun night barn: minor fiddle tune, pizzicato bass, echoing chip arpeggios.",
        "Hayloft stage battle"),
    "music_pigpen": (90, "D minor", 16,
        "Hip-hop hoedown: swung boom-bap, deep bass, chopped banjo sample, fiddle hook.",
        "Pigpen stage battle"),
    "music_windmill": (160, "A major", 32,
        "Heroic galloping battle theme, big fiddle melody, bVI-bVII-I climax.",
        "Windmill stage battle"),
    "music_results": (112, "G major", 16,
        "Victory groove; quotes the title hook, claps on 2 and 4.",
        "Results / podium screen"),
    "music_sudden_death": (168, "E minor", 8,
        "Tense sudden-death loop: tremolo fiddle, 16th chip arps, four-on-the-floor, snare build.",
        "Sudden death overtime"),
}


def song_title():
    s = Song.of("music_title", swing=0.54)
    A = "G | C | D | G | G | C | D7 | G"
    s.set_chords(f"{A} | {A} | Em | C | G | D | Em | C | D | D7 | {A}")
    hook = "D5 D5 G5 . . E5 D5 B4 | E5 E5 A5 . . G5 E5 C5 | D5 E5 F#5 D5 A4 B4 C5 A4 | B4 . D5 . G4 . . ."
    answer = "B5 . . A5 G5 . E5 . | G5 . . E5 C5 . E5 . | F#5 . E5 . D5 C5 B4 A4 | G4 . B4 D5 G5 . . ."
    harm = "G5 . . F#5 E5 . C5 . | E5 . . C5 A4 . C5 . | D5 . C5 . B4 A4 G4 F#4 | D4 . G4 B4 D5 . . ."
    bmel = ("E5~ . . . G5 . B5 . | A5 . G5 . E5 . C5 . | D5 . . B4 D5 . G5 . | F#5~ . . . E5 . D5 . | "
            "E5~ . . . G5 . B5 . | C6 . B5 . A5 . G5 . | A5~ . . . F#5 . D5 . | C6 . A5 . F#5 . E5 .")
    # A1
    s.line("banjo_lead", "banjo", hook, 0, fill=True)
    s.banjo_roll("banjo", 4, 8, "forward", vel=0.5)
    s.line("fiddle", "fiddle", answer, 4)
    # A2
    s.line("banjo_lead", "banjo", hook, 8, fill=True)
    s.line("square", "square", hook, 8, vel=0.7)
    s.banjo_roll("banjo", 12, 16, "forward", vel=0.5)
    s.line("fiddle", "fiddle", answer, 12)
    s.line("square", "square", harm, 12, vel=0.6)
    # B
    s.banjo_roll("banjo", 16, 24, "fwd_rev", vel=0.62)
    s.line("fiddle", "fiddle", bmel, 16)
    s.arp("square2", 16, 24, pattern=(0, 1, 2, 1), vel=0.5)
    # A3 (everyone)
    s.line("banjo_lead", "banjo", hook, 24, fill=True)
    s.line("fiddle2", "fiddle", hook, 24, vel=0.8)
    s.banjo_roll("banjo", 28, 32, "forward", vel=0.5)
    s.line("fiddle", "fiddle", answer, 28)
    s.line("square", "square", harm, 28, vel=0.6)
    # rhythm section
    s.boom_chick(0, 32, walk_bars=(7, 15, 23, 31))
    s.strums(0, 32, [(1, True, True, 0.9), (3, True, True, 0.9)])
    s.strums(24, 32, [(0, True, False, 0.55)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.8)
    s.drums("wash", ins.washboard, "....x.......x...", 0, 8, vel=0.8)
    s.drums("wash", ins.washboard, "x.x.X.x.x.x.X.xo", 8, 32, vel=0.8)
    s.drums("clap", ins.clap, "....x.......x...", 24, 32, vel=0.8)
    s.drums("cymbal", ins.cymbal, "x" + "." * 63, 16, 17, vel=0.7)
    s.drums("cymbal", ins.cymbal, "x" + "." * 63, 24, 25, vel=0.7)
    return s, {}, {}


def song_lobby():
    s = Song.of("music_lobby", swing=0.58)
    s.set_chords("C | C | F | C | Am | D7 | G | G7 | C | C7 | F | Fm | C | A7 | D7 G7 | C")
    mel = ("E5 . . . G5 . E5 D5 | C5 . . . . . - - | F5 . . . A5 . G5 F5 | E5 . . . . . - - | "
           "A4 . C5 . E5 . . D5 | F#5 . . E5 D5 . C5 . | B4 . . . D5 . . . | - - - - G4 A4 B4 D5 | "
           "E5 . . . G5 . E5 D5 | C5 . . . Bb4 . G4 . | A4 . C5 . F5 . . E5 | Ab4 . . . C5 . . . | "
           "G4 . . . E5 . . . | C#5 . . E5 G5 . . E5 | D5 . C5 . B4 . D5 . | C5 . . . . . - -")
    s.line("whistle", "whistle", mel, 0, transpose=12, vel=0.85)
    s.banjo_roll("banjo", 0, 16, "fwd_rev", vel=0.45, lo=55, hi=74, drone=67, accent=1.15)
    s.walking_bass(0, 16)
    s.strums(0, 16, [(0, True, False, 0.6), (1.5, False, False, 0.35), (2, True, False, 0.45),
                     (3.5, False, False, 0.35)])
    s.drums("brush", ins.brush, "x.g.o.g.x.g.o.g.", 0, 16, vel=0.8)
    s.drums("kick", ins.kick, "x.........x.....", 0, 16, vel=0.55)
    over = {"brush": (-27.0, 0.15, 0.2, None), "kick": (-22.0, 0.0, 0.0, None),
            "bass": (-16.0, 0.0, 0.0, ins.BASS_EQ), "guitar": (-24.0, 0.4, 0.15, ins.GUITAR_EQ)}
    return s, over, {}


def song_barnyard():
    s = Song.of("music_barnyard", swing=0.52)
    Ac = "D | D | G | D | D | D | A7 | D"
    Bc = "G | G | D | D | G | G | A7 | D"
    s.set_chords(f"{Ac} | {Ac} | {Bc} | {Bc}")
    A = ("A4 D5 F#5 A5 B5 A5 F#5 D5 | E5 F#5 E5 D5 B4 D5 A4 . | G5 . B5 . A5 G5 E5 D5 | F#5 E5 D5 E5 F#5 . A5 . | "
         "A4 D5 F#5 A5 B5 A5 F#5 D5 | E5 F#5 E5 D5 B4 D5 A4 . | C#5 E5 A5 G5 F#5 E5 D5 C#5 | D5 . A4 . D5 . - -")
    B = ("D5 G5 B5 G5 D6 . B5 G5 | A5 B5 A5 G5 E5 . D5 . | F#5 A5 D6 A5 F#5 . D5 . | E5 F#5 E5 D5 B4 . A4 . | "
         "D5 G5 B5 G5 D6 . B5 G5 | A5 B5 A5 G5 E5 D5 B4 G4 | A4 C#5 E5 A5 G5 E5 C#5 E5 | D5 . F#5 . D5 . - -")
    Bh = ("B4 D5 G5 D5 B5 . G5 D5 | F#5 G5 F#5 D5 C5 . B4 . | D5 F#5 A5 F#5 D5 . A4 . | C#5 D5 C#5 A4 G4 . F#4 . | "
          "B4 D5 G5 D5 B5 . G5 D5 | F#5 G5 F#5 D5 C5 B4 G4 D4 | E4 A4 C#5 E5 E5 C#5 A4 C#5 | A4 . D5 . A4 . - -")
    s.line("fiddle", "fiddle", A, 0)
    s.line("fiddle", "fiddle", A, 8)
    s.line("square", "square", A, 8, vel=0.55, duty=0.125)
    s.line("fiddle", "fiddle", B, 16)
    s.line("banjo_lead", "banjo", B, 16, vel=0.75)
    s.line("fiddle", "fiddle", B, 24)
    s.line("square", "square", Bh, 24, vel=0.6)
    s.banjo_roll("banjo", 0, 16, "forward", vel=0.55, lo=57, hi=78, drone=69)
    s.banjo_roll("banjo", 24, 32, "forward", vel=0.55, lo=57, hi=78, drone=69)
    s.boom_chick(0, 32, walk_bars=(15, 31))
    s.strums(0, 32, [(1, True, True, 1.0), (3, True, True, 1.0)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.9, kind="punch")
    s.drums("wash", ins.washboard, "x.x.X.x.x.x.X.xo", 0, 32, vel=0.85)
    s.drums("snare", ins.snare, "....x.......x...", 8, 32, vel=0.6)
    s.drums("clap", ins.clap, "....x.......x...", 24, 32, vel=0.8)
    s.drums("cymbal", ins.cymbal, "x" + "." * 63, 16, 17, vel=0.8)
    return s, {"banjo_lead": (-21.0, -0.3, 0.14, ins.BANJO_EQ)}, {}


def song_hayloft():
    s = Song.of("music_hayloft", swing=0.55)
    Ac = "Dm | Dm | A7 | A7 | Dm | Gm | A7 | Dm"
    Bc = "Dm | Dm/C# | Dm/C | G/B | Bb | A7 | Dm | A7"
    s.set_chords(f"{Ac} | {Bc} | {Ac} | {Bc}")
    A = ("A4 D5 F5 A5 G#5 A5 F5 D5 | E5 F5 E5 D5 C#5 D5 A4 . | C#5 E5 G5 A5 Bb5 A5 G5 E5 | G5 F5 E5 D5 C#5 . A4 . | "
         "A4 D5 F5 A5 G#5 A5 F5 D5 | G5 Bb5 D6 Bb5 G5 . D5 . | E5 F5 G5 A5 Bb5 A5 G5 C#5 | D5 . . . - - D4^ -")
    B = ("A5~ . . . F5 . . . | A5 . . . E5 . . . | A5 . . . F5 . D5 . | G5 . . . D5 . B4 . | "
         "F5 . . D5 Bb4 . D5 . | E5 . . C#5 A4 . C#5 E5 | F5 . E5 . D5 . A4 . | C#5 . E5 . A5~ . . .")
    s.line("fiddle", "fiddle", A, 0)
    s.line("fiddle", "fiddle", B, 8)
    s.line("fiddle", "fiddle", A, 16)
    s.line("banjo_lead", "banjo", A, 16, vel=0.6, transpose=-12)
    s.line("fiddle", "fiddle", B, 24)
    s.line("square", "square", B, 24, vel=0.45, transpose=-12, duty=0.5)
    s.arp("square2", 8, 16, pattern=(0, 2, 1, 2), lo=62, hi=81, vel=0.55, step=0.5, duty=0.25)
    s.arp("square2", 24, 32, pattern=(0, 2, 1, 2), lo=62, hi=81, vel=0.55, step=0.5, duty=0.25)
    s.banjo_roll("banjo", 0, 8, "alt", vel=0.42, lo=57, hi=74, drone=69)
    s.banjo_roll("banjo", 24, 32, "alt", vel=0.42, lo=57, hi=74, drone=69)
    s.boom_chick(0, 32, pizz=True, vel=1.0)
    s.strums(0, 32, [(1, True, True, 0.7), (3, True, True, 0.7)])
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.75)
    s.drums("wash", ins.washboard, "..x...x...x...x.", 0, 8, vel=0.6)
    s.drums("wash", ins.washboard, "x.x.X.x.x.x.X.x.", 8, 32, vel=0.7)
    s.drums("snare", ins.snare, "....x.......x...", 16, 32, vel=0.5)
    delays = {"square2": (0.75 * s.beat_s, 0.55, 0.6)}
    return s, {"square2": (-24.0, 0.35, 0.3, ins.SQUARE_EQ)}, delays


def song_pigpen():
    from .sfx import record_scratch
    from .voices import voice_hey
    s = Song.of("music_pigpen", swing=0.6)
    s.set_chords("Dm | Dm | Gm | Bb A | " * 3 + "Dm | Dm | Gm | Bb A")
    # 1. the "sample": a two-bar banjo riff rendered straight, lo-fi'd, then chopped into 8th slices
    riff = ("D4 F4 A4 D5 A4 F4 D5 A4 C5 A4 F4 A4 D5 A4 F4 E4 | "
            "D4 F4 A4 D5 E5 D5 A4 F4 G4 A4 F4 E4 D4 . A3 .")
    samp_len = ns(2 * 4 * s.beat_s + 1.5)
    samp = np.zeros(samp_len)
    rr = np.random.default_rng(seed_for("pigpen_sample"))
    for beat, dur, m, fl in parse_line(riff):
        y = ins.banjo_pluck(m, rr)
        place(samp, y * rr.uniform(0.8, 1.0), ns(s.t(beat)))
    samp = fftconv(samp, minphase_ir(tuple(ins.BANJO_EQ)))
    samp = filt(samp, ("lp", 6500, 2), ("peak", 180, 3.0, 1.0))
    samp = np.round(sat(samp / np.max(np.abs(samp)), 1.4) * 512) / 512  # 10-bit grit
    slice_n = ns(0.5 * s.beat_s)
    slices = []
    for k in range(16):
        a = ns(s.t(k * 0.5))
        sl = samp[a:a + slice_n + ns(0.03)].copy()
        sl[-ns(0.03):] *= np.linspace(1, 0, ns(0.03))
        sl[:ns(0.002)] *= np.linspace(0, 1, ns(0.002))
        slices.append(sl)
    seqs = [[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 14, 15], [0, 1, 2, 3, 4, 5, 6, 7],
            [8, 9, 10, 11, 0, 0, 14, 15], [0, 1, 0, 1, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 12, 13]]
    shifts = {2: 5}  # bar index within 4-bar phrase -> semitones (Gm bar)
    order = [0, 1, 0, 3, 0, 1, 0, 3, 4, 5, 4, 3, 4, 1, 0, 3]
    for bar in range(16):
        seq = seqs[order[bar]]
        sh = shifts.get(bar % 4, 0)
        for i, k in enumerate(seq):
            sl = slices[k]
            if sh:
                r = 2 ** (sh / 12)
                sl = read_at(sl, np.arange(int(len(sl) / r)) * r)
            s.add("chop", sl, bar * 4 + i * 0.5, 1.0, jitter=0)
    # 2. deep bass
    bl_dm = "D2 . . . . . - D2 . . F2 . . . C2 ."
    bl_gm = "G2 . . . . . - G2 . . Bb2 . . . A2 ."
    bl_ba = "Bb1 . . . . . . . A1 . . . . . A2 ."
    for ph in range(4):
        s.line("bass", "bass", f"{bl_dm} | {bl_dm} | {bl_gm} | {bl_ba}", ph * 4, vel=0.95, deep=True, legato=0.95)
    # 3. drums
    s.drums("kick", ins.kick, "x......x..x.....", 0, 16, vel=1.0, kind="boom")
    s.drums("snare", ins.snare, "....X.......X..g", 0, 16, vel=0.95, kind="boombap")
    s.drums("hat", ins.hat, "x.x.x.x.x.x.x.o.", 0, 16, vel=0.7)
    s.drums("clap", ins.clap, "....x.......x...", 8, 16, vel=0.6)
    # 4. fiddle hook and chip lead
    fid = "- - - - A4~ . C5 D5 | F5 . . D5 . . C5 A4 | Bb4~ . . . G4 . . . | A4 . . . - - - -"
    sq = "D5 - D5 F5 - D5 C5 A4 | D5 . . . - - - - | D5 - D5 F5 - G5 F5 D5 | C5 . . . C#5 . . ."
    s.line("fiddle", "fiddle", fid, 4)
    s.line("square", "square", sq, 8, vel=0.7, duty=0.5)
    s.line("fiddle", "fiddle", fid, 12)
    s.line("square", "square", sq, 12, vel=0.55, duty=0.25)
    # 5. MC Hayseed flavour: record scratch and a "HEY!"
    s.add("fx", record_scratch(np.random.default_rng(seed_for("pigpen_scratch"))), 11 * 4 + 2.5, 0.8, jitter=0)
    hey = voice_hey(np.random.default_rng(seed_for("pigpen_hey")))
    s.add("fx", hey, 7 * 4 + 3, 1.0, jitter=0)
    s.add("fx", hey, 15 * 4 + 3, 1.0, jitter=0)
    s.buses["vinyl"][:s.N] += ins.vinyl_crackle(s.N, np.random.default_rng(seed_for("pigpen_vinyl")))
    over = {"kick": (-16.5, 0.0, 0.0, None), "snare": (-21.0, 0.0, 0.12, None),
            "bass": (-15.5, 0.0, 0.0, (("hp", 30, 2), ("lp", 400, 2))),
            "fiddle": (-20.0, 0.3, 0.22, ins.FIDDLE_EQ), "fx": (-22.0, 0.0, 0.12, None)}
    return s, over, {}


def song_windmill():
    s = Song.of("music_windmill", swing=0.5)
    s.set_chords("A | E | F#m | D | A | E | D | E | A | E | F#m | D | A | E | D E | A | "
                 "F | G | A | F#m | D | E | F | E | A | E | F#m | D | F | G | A | E")
    A1 = ("E5 . . . A5 . . . | B5 . . A5 G#5 . E5 . | C#6 . . B5 A5 . F#5 . | A5 . . . F#5 . D5 . | "
          "E5 . . . A5 . . . | B5 . . C#6 B5 . G#5 . | A5 . F#5 . D6 . . . | B5 A5 G#5 F#5 E5 . . .")
    A2 = ("E5 . . . A5 . . . | B5 . . A5 G#5 . E5 . | C#6 . . B5 A5 . F#5 . | A5 . . . F#5 . D5 . | "
          "E5 . . . A5 . . . | B5 . . C#6 B5 . G#5 . | A5 . F#5 . G#5 . B5 . | A5 . . . . . - -")
    B = ("C6~ . . . A5 . F5 . | D6~ . . . B5 . G5 . | C#6 . . . . . E5 . | A5 . . . F#5 . C#5 . | "
         "D5 . F#5 . A5 . D6 . | B5 . . . G#5 . E5 . | C6 . . . A5 . C6 . | B5 . . . . . G#5 .")
    C = ("E5 . . . A5 . . . | B5 . . A5 G#5 . E5 . | C#6 . . B5 A5 . F#5 . | A5 . . . F#5 . D5 . | "
         "C6~ . . . A5 . C6 . | D6~ . . . B5 . D6 . | E6 . . . . . . . | D6 . C#6 . B5 . G#5 .")
    s.line("fiddle", "fiddle", A1, 0)
    s.line("fiddle", "fiddle", A2, 8)
    s.line("square", "square", A2, 8, vel=0.5, transpose=-12, duty=0.5)
    s.line("fiddle", "fiddle", B, 16)
    s.line("fiddle", "fiddle", C, 24)
    s.line("square", "square", C, 24, vel=0.6, duty=0.25)
    s.line("fiddle2", "fiddle", C, 24, vel=0.7, transpose=-12)
    s.banjo_roll("banjo", 0, 32, "forward", vel=0.5, lo=57, hi=78, drone=64)
    s.boom_chick(0, 32, walk_bars=(7, 23))
    gallop = [(b + o, True, o != 0, 1.0 if o == 0 else 0.7) for b in range(4) for o in (0, 0.5, 0.75)]
    s.strums(0, 32, gallop, vel=0.6)
    s.drums("kick", ins.kick, "x.......x.......", 0, 32, vel=0.9, kind="punch")
    s.drums("snare", ins.snare, "....x.......x...", 0, 32, vel=0.7)
    s.drums("wash", ins.washboard, "x.xxX.xxx.xxX.xx", 0, 32, vel=0.7)
    s.drums("clap", ins.clap, "....x.......x...", 24, 32, vel=0.8)
    for b in (0, 16, 24):
        s.drums("cymbal", ins.cymbal, "x" + "." * 63, b, b + 1, vel=0.8)
    return s, {"guitar": (-23.0, 0.38, 0.12, ins.GUITAR_EQ)}, {}


def song_results():
    s = Song.of("music_results", swing=0.56)
    s.set_chords("G | C | G | D | G | C | D | G | C | G | Em | D | C | G | D | G")
    mel = ("D5 D5 G5 . . E5 D5 B4 | C5 E5 G5 . E5 . C5 . | D5 . B4 . G4 . B4 D5 | F#5 . . . A5 . . . | "
           "D5 D5 G5 . . A5 B5 . | C6 . B5 . A5 . G5 . | A5 . F#5 . D5 . E5 F#5 | G5 . . . . . - -")
    mel2 = ("E5 . G5 . C6 . . . | B5 . . G5 D5 . . . | E5 . G5 . B5 . A5 G5 | F#5 . . . D5 . . . | "
            "E5 . . . G5 . E5 C5 | D5 . B4 . G4 . B4 D5 | A4 . D5 . F#5 . A5 . | G5 . . . - - - -")
    s.line("square", "square", mel, 0, vel=0.8, duty=0.25)
    s.line("banjo_lead", "banjo", mel, 0, vel=0.55)
    s.line("fiddle", "fiddle", mel2, 8)
    s.arp("square2", 8, 16, pattern=(0, 1, 2, 1), vel=0.45, step=0.5)
    s.banjo_roll("banjo", 8, 16, "forward", vel=0.5)
    s.boom_chick(0, 16, walk_bars=(7, 15))
    s.strums(0, 16, [(1, True, True, 0.9), (2.5, False, False, 0.5), (3, True, True, 0.9)])
    s.drums("kick", ins.kick, "x.....x.x.......", 0, 16, vel=0.85)
    s.drums("clap", ins.clap, "....x.......x...", 0, 16, vel=0.9)
    s.drums("wash", ins.washboard, "x.x.x.x.x.x.x.xo", 0, 16, vel=0.7)
    s.drums("cymbal", ins.cymbal, "x" + "." * 63, 8, 9, vel=0.7)
    return s, {"clap": (-23.0, -0.1, 0.25, None)}, {}


def song_sudden_death():
    s = Song.of("music_sudden_death", swing=0.5)
    s.set_chords("Em | Em | C | B7 | Em | Em | C B7 | B7")
    fid = ("E5* . . . G5* . . . | F#5* . . . E5* . D#5* . | E5* . . . G5* . . . | F#5* . . . D#5* . B4* . | "
           "B5* . . . A5* . G5* . | F#5* . . . G5* . A5* . | B5* . . . C6* . . . | B5* . A5* . F#5* . D#5* .")
    s.line("fiddle", "fiddle", fid, 0)
    s.arp("square2", 0, 8, pattern=(2, 1, 0, 1), lo=59, hi=79, vel=0.55, step=0.25, duty=0.25)
    for bar in range(8):
        halves = []
        for h in (0, 2):
            r = 40 + ((ins.parse_chord(s.chord_at(bar * 4 + h))[2] - 40) % 12)
            halves.append(_pedal(r))
        s.line("bass", "bass", " ".join(halves[0].split()[:4] + halves[1].split()[4:]), bar, vel=0.9, legato=0.7)
    s.strums(0, 8, [(b + o, True, True, 0.8) for b in range(4) for o in (0, 0.5)], vel=0.55)
    s.drums("kick", ins.kick, "x...x...x...x...", 0, 8, vel=0.95, kind="punch")
    s.drums("snare", ins.snare, "....x.......x...", 0, 7, vel=0.7)
    s.drums("snare", ins.snare, "gggxgggXxxxXXXXX", 7, 8, vel=0.8, kind="roll")
    s.drums("hat", ins.hat, "xxXxxxXxxxXxxxXx", 0, 8, vel=0.6)
    s.drums("cymbal", ins.cymbal, "x" + "." * 63, 0, 1, vel=0.8)
    return s, {"fiddle": (-18.0, 0.2, 0.18, ins.FIDDLE_EQ)}, {}


_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _nm(m: int) -> str:
    return f"{_NAMES[m % 12]}{m // 12 - 1}"


def _pedal(root: int) -> str:
    """Driving 8th-note bass pedal for one bar: root root octave root (x2)."""
    return " ".join([_nm(root), _nm(root), _nm(root + 12), _nm(root)] * 2)


SONGS = [song_title, song_lobby, song_barnyard, song_hayloft, song_pigpen, song_windmill, song_results,
         song_sudden_death]


def render(fn):
    s, over, delays = fn()
    mixv, stems = mixdown(s, over, delays)
    return s, mixv
