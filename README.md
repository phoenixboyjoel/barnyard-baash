# Barnyard Baash

Local-couch party brawler for 1 to 4 players plus CPUs. Twelve dumb barnyard animals knock each other off eight farms using four buttons: jump, grab/throw, light attack, heavy attack. No health bars, no combos, no shields. Every hit shoves; fly past the edge of the screen and you fall. The goose honks people off ledges and steals their stuff, the llama spits slime, the frog's tongue grabs anything, the turkey puffs up to nearly twice its size, the bunny burrows under you, the cat gets the zoomies. Farm junk flies everywhere (rubber chickens, bowling balls, fireworks, a hot egg about to explode), the farms fight back (a tractor, a catfish, a tornado, a UFO), and MC Hayseed, a rapping barn mouse, yells about all of it. Everyone can wear a silly hat.

Reference points: Duck Game (feel, pixel look), Stick Fight and Ultimate Chicken Horse (short chaotic rounds on rotating stages), Move or Die (random rules). It is deliberately not a competitive platform fighter.

**Status (2026-09-29): v0.9.0, the big update.** Revived on 2026-09-28 from the frozen May prototype (archived in `archive/prototype-2026-05/`), then doubled in every direction on 2026-09-29. Everything below exists and runs. It has not yet been played by humans with real gamepads; see "Verified, and how".

Full design, numbers and decision log: `docs/design.md`.

## Play it

- **Editor:** open `project.godot` (this folder) in Godot 4.6.2 and press F5. The studio default is Godot 4.5; this project needs 4.6.
- **Build:** `builds/windows/BarnyardBaash.exe` is a single-file Windows build (data embedded). Rebuild it with:

  ```
  godot --headless --path . --export-release "Windows Desktop" builds/windows/BarnyardBaash.exe
  ```

  Export templates for 4.6.2 are installed on this machine. `builds/` is gitignored.
- **Git:** this folder is a git repo (binaries in Git LFS). `main` holds the v0.5.0 baseline; the v0.9.0 work is on `big-update`.

Flow: Title, House Rules, Pick Your Animal, match (a series of short rounds on rotating farms), Results (Rematch / Change Animals / Main Menu). Add CPUs in the lobby with Y (or H on the keyboard) to play solo. Leave the title screen alone for 28 seconds and CPUs play a demo match.

### Controls

| Action | Gamepad | Keys 1 (left side) | Keys 2 (right side) |
|---|---|---|---|
| Move / aim | Left stick or D-pad | W A S D (arrows too when Keys 2 is not playing) | Arrows |
| Jump (and swim) | A | Space | / or Numpad 0 |
| Grab / throw (hold to wind up) | B (or RB) | F (or E) | , or Numpad 1 |
| Light attack (or use held junk) | X | G (or J) | . or Numpad 2 |
| Heavy attack (hold on the ground to charge) | Y | H (or K) | M or Numpad 3 |
| Pause | Start | Esc | Esc |

Down + jump drops through wooden platforms. Down in the air fast-falls. Up or down while throwing lobs or spikes. In the lobby, up/down picks a row (animal, look, hat) and left/right changes it. F11 or Alt+Enter toggles fullscreen.

## What is in the game

| | |
|---|---|
| Animals (12) | Cow, Ram, Horse, Chicken, Pig, Goat, Goose, Llama, Bunny, Frog, Turkey, Cat. Each has its own weight, movement and four moves, most with a dumb signature (honk, spit, burrow, tongue grapple, puff up, zoomies). 5 skins each. |
| Hats (18) | Cowboy, top hat, tiny hat, party hat, crown, flower crown, beanie, propeller cap, chef, viking, pirate, bucket hat, big bow, traffic cone, halo, straw hat, sombrero, pool float. Big hits knock them off. |
| Modes (6) | Free-for-all, Teams, Barnyard Chaos (15 random rules), Golden Egg (keep-away), Barn Ball (soccer, Red Barn vs Blue Barn), Hot Potato (one life, a ticking egg you pass by hitting) |
| Farms (8 + 1) | The Barnyard (tractor), The Hayloft (droppable lantern, pits), The Pig Pen (mud, hose), Windmill Hill (sails, wind), The Duck Pond (swimming, sinking lily pads, a catfish), The County Fair (trampolines, bouncy castle, a prize wheel of bad ideas), Tornado Alley (a twister that flings everyone), Crop Circles (UFO abductions), plus the Barn Ball pitch |
| Junk (17) | Haybale, pitchfork, milk pail, egg, pumpkin, beehive, horseshoe, rubber chicken (confuses), banana peel (trap), watermelon (seed burst), bowling ball (STRIKE), balloon (float), air horn (usable), firework, hot egg (timed bomb), golden egg, barn ball |
| Systems | Knockback plus rattle (hits taken make you fly further; a full meter makes you dizzy and grabbable), catches, team slaps, slime, confusion, swimming, bounce pads, sudden death, KO credit, awards, lifetime Barn Records |
| CPUs | Three skill levels. They play every mode, use every animal's signature move, recover, grab dizzy animals, and dodge the tractor, hose, twister and UFO. |
| MC Hayseed | 179 lines across 56 situations, typed out with procedural babble |
| Presentation | 480x270 pixel art with integer scaling, palette-swap skins, hats, player-colour scarves and outlines, hitstop, screen shake, controller rumble, KO blasts, impact words, victory dances, barn-door transitions, attract-mode demo |
| Audio | 160 sound effects and voices (twelve animal voice sets), 13 looping music tracks |
| Menus | Title, House Rules (8 settings, remembered), 4-slot lobby with join-in from any device, pause (auto-pauses on controller disconnect), results, Barn Records, settings (volumes, fullscreen, shake, babble, outlines, rumble), 7-page How to Play |

Size on 2026-09-29: 54 GDScript files (about 10,500 lines), Python generators for all art, audio and fonts (about 12,500 lines), 160 WAV, 13 OGG, 67 PNG, 2 fonts.

## Verified, and how

Checked on 2026-09-28 and 2026-09-29 by running the game, not by reading code:

- **Every system in real matches.** Headless 4-CPU matches (`--autotest=sim`) across all 8 farms, all 6 modes, the modifiers and all 12 animals. They land hits and every signature move, score goals, pass the hot egg, get abducted, and finish rounds and matches. No script errors.
- **Balance.** Batches of 64 to 96 CPU matches through `tools/sim_batch.py`, and several tuning passes. Numbers are in `docs/design.md`.
- **Visuals.** Screenshots from windowed runs of every farm, the lobby with hats and pattern skins, results, records, title, and the exported exe. A colour-sampling check confirmed sprites render their exact palette after the shader fix.
- **Menu flow from real input.** Simulated key presses drove Title, Rules, Lobby, a match, results and a rematch (v0.5 flow; the lobby rows were added since and checked by screenshot).
- **The exported Windows build** runs.

Not verified:

- **Real gamepads.** No controller was connected. Pad mapping, hot-plugging, rumble and the disconnect pause follow Godot's joypad API but are untested. Two players on one keyboard were not tested with real hands.
- **How anything sounds.** Every sound was generated and level-checked by numbers. Nobody has listened. Whether the honks are funny is unknown.
- **Whether it is fun with people on a couch.** Balance comes from CPU-vs-CPU win rates, which measure how well the CPU plays each animal as much as the animal itself.
- The attract-mode demo, Barn Records saving and the settings toggles were written and compile but were not exercised end to end.

## Layout

```
project.godot, export_presets.cfg, CLAUDE.md
src/
  main.gd / main.tscn     root; swaps screens; autotest harness
  autoload/               Events, Game (rules, players, settings, stats, records, demo),
                          Controls (devices, rumble), Audio, Juice, Art (sprites, hats, fonts), Announcer
  fighter/                Fighter (controller), FighterVisual, Animals (all twelve kits),
                          AiBrain (CPU), fighter.gdshader (palette swap, flash, outline)
  props/, combat/         Prop, Shockwave, EggBomb, BeeSwarm, Spit, Tongue
  stage/                  Stage base, the eight farms plus the pitch, StageArt, hazards
  match/                  Match, ModeRules and the three party modes, MatchHud, PauseMenu, FxLayer
  ui/                     title, rules, lobby, results, records, settings, how-to, HattedSprite, door transition
data/announcer.json       MC Hayseed's lines
assets/art, audio, fonts  everything generated by tools/ (see below)
tools/                    gen_art.py (+ art/*), gen_audio.py (+ audio/*), gen_fonts.py, sim_batch.py
docs/design.md            design, numbers, decision log
archive/prototype-2026-05 the frozen May prototype (ignored by Godot)
```

## Tools

| Command (from this folder) | Does |
|---|---|
| `python tools/gen_art.py [animals animals:goose,cat props tiles stages ui hats] [--preview DIR]` | Redraws sprites, hats, tiles, backgrounds, the logo and MC Hayseed |
| `python tools/gen_audio.py` | Resynthesizes every sound and music track (about 2.5 minutes) |
| `python tools/gen_fonts.py` | Rebuilds the two pixel fonts (TTF) |
| `python tools/sim_batch.py --matches 64 --jobs 8` | Runs CPU matches in parallel and prints win rate per animal and round length per farm |
| `godot --headless --path . --fixed-fps 60 -- --autotest=sim --cpus=4 --seconds=120` | One simulated match with a stats report. Flags: `--stage=`, `--mode=`, `--animals=cow,goose,...`, `--skins=`, `--hats=1`, `--level=0-2`, `--modifier=`, `--seed=`, `--trace=1`, `--shots=DIR` (windowed) |

Python needs numpy and Pillow; fontTools for the fonts.

## Asset provenance

Every sprite, hat, tile, background, sound, music track and font was generated by code in `tools/`, written by Claude (Anthropic) on 2026-09-28 and 2026-09-29. There are no third-party assets. Before a store release, record these in the asset registry as AI-assisted original work.

## History and other copies

- `archive/prototype-2026-05/`: the May prototype, its freeze note (frozen 2026-05-05), and the reconstructed May design.
- `C:\Users\phoen\OneDrive\Desktop\Phoenix Feather Studios Projects\Barnyard Baash`: legacy copy of the prototype. Read-only for agents.
- `C:\PFS\_intake\pfs-projects-root\Barnyard Baash`: staging copy of the prototype left from the migration.
