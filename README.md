# Barnyard Baash

Local-couch party brawler for 1 to 4 players plus CPUs. Six barnyard animals knock each other off four farm stages using four buttons: jump, grab/throw, light attack, heavy attack. No health bars, no combos, no specials, no shields. Every hit shoves; fly past the edge of the screen and you fall. Farm junk (haybales, pitchforks, beehives) gets thrown, the farm itself fights back (a tractor, a hose, a falling lantern, wind), and MC Hayseed, a rapping barn mouse, yells about all of it.

Reference points: Duck Game (feel, pixel look), Stick Fight and Ultimate Chicken Horse (short chaotic rounds on rotating stages), Move or Die (random rule per round). Electoral Carnage is the polish bar.

**Status (2026-09-28): revived and rebuilt as a complete, playable game, v0.5.0.** The May prototype was frozen on 2026-05-05 and is archived in `archive/prototype-2026-05/` along with its freeze note. Everything described below exists and runs. It has not yet been played by humans with real gamepads; see "Verified, and how".

Full design, numbers and decision log: `docs/design.md`.

## Play it

- **Editor:** open `project.godot` (this folder) in Godot 4.6.2 and press F5. The studio default is Godot 4.5; this project needs 4.6.
- **Build:** `builds/windows/BarnyardBaash.exe` is a single-file Windows build (about 108 MB, data embedded). Rebuild it with:

  ```
  godot --headless --path . --export-release "Windows Desktop" builds/windows/BarnyardBaash.exe
  ```

  Export templates for 4.6.2 are installed on this machine. `builds/` is gitignored.

Flow: Title, House Rules, Pick Your Animal, match (a series of short rounds on rotating stages), Results (Rematch / Change Animals / Main Menu). Add CPUs in the lobby with Y (or H on the keyboard) to play solo.

### Controls

| Action | Gamepad | Keys 1 (left side) | Keys 2 (right side) |
|---|---|---|---|
| Move / aim | Left stick or D-pad | W A S D (arrows too when Keys 2 is not playing) | Arrows |
| Jump | A | Space | / or Numpad 0 |
| Grab / throw (hold to wind up) | B (or RB) | F (or E) | , or Numpad 1 |
| Light attack | X | G (or J) | . or Numpad 2 |
| Heavy attack (hold on the ground to charge) | Y | H (or K) | M or Numpad 3 |
| Pause | Start | Esc | Esc |

Down + jump drops through wooden platforms. Down in the air fast-falls. Up or down while throwing lobs or spikes. F11 or Alt+Enter toggles fullscreen.

## What is in the game

| | |
|---|---|
| Modes | Free-for-all, Teams (Red Barn vs Blue Barn, no friendly fire from attacks), Barnyard Chaos (a random rule each round: 11 of them) |
| Animals | Cow, Ram, Horse, Chicken, Pig, Goat. Each has its own movement numbers, weight, and light, air light, heavy (chargeable) and air heavy moves. 5 skins each. |
| Stages | The Barnyard (tractor, silo grain), The Hayloft (open pits, droppable lantern, moody lighting), The Pig Pen (mud, farmer's hose), Windmill Hill (rotating sail platforms, wind gusts) |
| Props | Haybale, pitchfork, milk pail, egg, pumpkin, beehive, horseshoe. Grab, throw, catch, or hit them with attacks to bat them. |
| Systems | Knockback plus a rattle meter (hits taken make you fly further; a full meter makes you dizzy and grabbable), team slaps, catches, sudden death, KO credit, stats and end-of-match awards |
| CPUs | Three difficulty levels. They recover, climb, use props, grab dizzy animals and dodge hazards. |
| MC Hayseed | 120 lines across 34 situations, typed out with procedural babble |
| Presentation | 480x270 pixel art with integer scaling, palette-swap skins, player-colour scarves and outlines, hitstop, screen shake, KO blasts, impact words, barn-door transitions |
| Audio | 99 sound effects and voices (six animal voice sets), 8 looping music tracks |
| Menus | Title, House Rules (8 settings, remembered), 4-slot lobby with join-in from any device, pause, results, settings (volumes, fullscreen, shake, babble, outlines), 4-page How to Play |

Size on 2026-09-28: 41 GDScript files (about 6,600 lines), 17 Python generator files (about 6,700 lines), 99 WAV, 8 OGG, 22 PNG, 2 fonts.

## Verified, and how

Checked on 2026-09-28 by running the game, not by reading code:

- **Every system in real matches.** Headless 4-CPU matches (`--autotest=sim`) across every stage, mode, modifier and animal. They land hits, launch, KO with credit, respawn, grab and throw dizzy animals, catch props, team-slap, and trigger sudden death, round ends and match ends. No script errors.
- **Balance.** Batches of 40 to 48 CPU matches through `tools/sim_batch.py`, plus two tuning passes. Numbers are in `docs/design.md`.
- **Visuals.** Screenshots from windowed runs of every stage, every menu, the results screen and the exported exe.
- **Menu flow from real input.** Simulated key presses drove Title, Rules, Lobby (join on Keys 1, add three CPUs, ready), the match, and back.
- **A gameplay clip with sound.** 39 s at `Q:\PFS-Media\captures\barnyard-baash\2026-09-28-gameplay\clip_barnyard.mp4`, recorded with Godot's movie maker.
- **The exported Windows build** runs a full match headless and renders correctly windowed.

Not verified:

- **Real gamepads.** No controller was connected. Pad mapping (A/B/X/Y, stick, D-pad, Start) and hot-plugging follow Godot's joypad API but are untested. Two players on one keyboard were not tested with real hands either.
- **How anything sounds.** The audio was generated and level-checked by numbers, and a limiter was added after the clip clipped. Nobody has listened to it. Whether the moos are funny is unknown.
- **Whether it is fun with people on a couch.** Balance comes from CPU-vs-CPU win rates, which measure CPU skill per animal as much as animal strength.
- Fullscreen toggling, settings persistence across restarts, and controller-disconnect pause were written but not exercised.

## Layout

```
project.godot, export_presets.cfg
src/
  main.gd / main.tscn     root; swaps screens; autotest harness
  autoload/               Events, Game (rules, players, settings, stats), Controls (devices),
                          Audio, Juice (hitstop, shake), Art (sprites, fonts), Announcer
  fighter/                Fighter (controller), FighterVisual, Animals (all six kits),
                          AiBrain (CPU), fighter.gdshader (palette swap, flash, outline)
  props/, combat/         Prop, Shockwave, EggBomb, BeeSwarm
  stage/                  Stage base, the four stages, StageArt, hazards (Tractor, Lantern)
  match/                  Match (rounds, KOs, spawns), MatchHud, PauseMenu, FxLayer
  ui/                     title, rules, lobby, results, settings, how-to, door transition
data/announcer.json       MC Hayseed's lines
assets/art, audio, fonts  everything generated by tools/ (see below)
tools/                    gen_art.py, gen_audio.py, gen_fonts.py, sim_batch.py
docs/design.md            design, numbers, decision log, roadmap
archive/prototype-2026-05 the frozen May prototype (ignored by Godot)
```

## Tools

| Command (from this folder) | Does |
|---|---|
| `python tools/gen_art.py [animals props tiles stages ui] [--preview DIR]` | Redraws every sprite, tile, background, the logo and MC Hayseed |
| `python tools/gen_audio.py` | Resynthesizes every sound and music track (about 110 s) |
| `python tools/gen_fonts.py` | Rebuilds the two pixel fonts (TTF) |
| `python tools/sim_batch.py --matches 40 --jobs 8` | Runs CPU matches in parallel and prints win rate per animal and round length per stage |
| `godot --headless --path . --fixed-fps 60 -- --autotest=sim --cpus=4 --seconds=120` | One simulated match with a stats report. Other flags: `--stage=`, `--mode=`, `--animals=cow,ram,...`, `--level=0-2`, `--modifier=`, `--seed=`, `--trace=1`, `--shots=DIR` (windowed) |

Python needs numpy and Pillow; fontTools for the fonts.

## Asset provenance

Every sprite, tile, background, sound, music track and font was generated by code in `tools/`, written by Claude (Anthropic) during the 2026-09-28 session. There are no third-party assets. The Kling-animated cow from May is not used; it stays in the archive and the legacy OneDrive copy. Before a store release, record these in the asset registry as AI-assisted original work.

## History and other copies

- `archive/prototype-2026-05/`: the May prototype and `BARNYARD_BAASH_FREEZE.md` (frozen 2026-05-05). Kept for reference; it no longer runs from here and nothing loads it.
- `C:\Users\phoen\OneDrive\Desktop\Phoenix Feather Studios Projects\Barnyard Baash`: legacy copy of the prototype. Read-only for agents.
- `C:\PFS\_intake\pfs-projects-root\Barnyard Baash`: staging copy of the prototype left from the migration.
