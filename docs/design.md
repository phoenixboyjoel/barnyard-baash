# Barnyard Baash: design

The game as built on 2026-09-28 (v0.5.0). Numbers are copied from the code; the code wins if they ever disagree. Every number that decides feel lives in `src/fighter/animals.gd`, `src/fighter/fighter.gd` (constants at the top), `src/match/match.gd` and `src/autoload/game.gd`. The May design, reconstructed from the lost plan file, is kept at `archive/prototype-2026-05/design-2026-05.md`.

## The game

Two to four people on one couch, plus CPUs to fill the barn. Everyone is a barnyard animal. A match is a series of short rounds on rotating farm stages; each round is last-animal-standing with a couple of lives. First to win N rounds takes the match. Four buttons. The comedy comes from physics, farm junk, the farm fighting back, and MC Hayseed yelling about it.

## Pillars

1. **The barn fights back.** Every stage has a hazard that ignores sides, and throwable junk keeps falling in.
2. **Every animal is a specific kind of dumb.** Each kit reads as a personality within one match.
3. **Stupid clean.** Slapstick, never cruel. MC Hayseed never punches down.
4. **The handshake is louder than the punch.** Team slaps, catches, grabbing dizzy friends: social moments over execution.
5. **Skill over build.** Variety comes from animals, stages, props and modifiers. No upgrades, no power unlocks.

## Hard constraints (unchanged since April)

- Four buttons, the same for every animal: jump, grab/throw, light, heavy. No fifth input.
- Not a fighting game: no combos, specials, shields, parries or dodges. Hitstun stays short.
- Local couch only. Online is out of scope.
- One consistent pixel style across every asset.

## Controls

| | Gamepad | Keys 1 | Keys 2 |
|---|---|---|---|
| Move / aim | Stick, D-pad | WASD (+ arrows if Keys 2 is idle) | Arrows |
| Jump | A | Space | / , Num0 |
| Grab / throw | B, RB | F, E | , , Num1 |
| Light | X | G, J | . , Num2 |
| Heavy | Y | H, K | M, Num3 |
| Pause | Start | Esc | Esc |

Movement details: coyote time 0.09 s, jump buffer 0.12 s, variable jump height (release early to cut), apex hang, fast fall (down in the air), drop through one-way platforms (down + jump), attack buffer 0.14 s during recovery. Air jumps redirect horizontal speed instantly.

Input is polled per device (never InputMap), so four controllers never cross-fire. Button edges are latched every rendered frame and consumed once per physics tick, so a tap during hitstop is not lost.

## Combat model

- **Knockback** = `kb * (1.05 + 0.11 * rattle) * mode_multiplier / weight`, along an authored angle per hitbox (degrees above horizontal in the facing direction; negative angles spike downward). Charged heavies multiply `kb` by up to 1.55.
- **Hitstun** = `clamp(0.08 + speed * 0.00055, 0.12, 0.5)` seconds. Launches above 330 px/s tumble, leave afterimages, and bounce off floors and walls.
- **Rattle.** Each hit adds 1 (light) or 2 (heavy, prop) rattle, max 6. Rattle raises the knockback you take and decays after 2.6 s without being hit. At max rattle you go **dizzy** for 1.9 s on your next landing (mashing shortens it).
- **Grabbing animals.** Any animal can pick up a dizzy animal with grab and carry it for up to 1.6 s (the victim mashes to escape) before throwing it. A thrown animal is a projectile that hits whoever it touches.
- **Props.** Grab picks one up. Hold grab to wind up (0.55 s to full) and release to throw at 240 to 540 px/s. Stick up lobs, down spikes (or places, on the ground). Light or heavy while holding does a quick throw. Attacks bat loose props.
- **Catch.** Pressing grab within 0.2 s before a thrown prop hits you catches it.
- **Team slap.** Two different attackers hitting the same target within 0.3 s multiply that hit by 1.4 and trigger a callout.
- **Hitstop** 0.035 s (light) to 0.13 s (heaviest), implemented as `Engine.time_scale = 0.03` against the real clock. It must not be 0: physics divides by the step, and moving platforms turned fighters into NaN.
- **KO** happens outside the blast zone (64 px past the sides, 150 above, 40 below the screen). Credit goes to the last attacker within 5 s; otherwise it counts as a self-KO or a hazard KO. Respawn comes after 1.3 s, hovering and invulnerable for up to 1.5 s plus 1.6 s of blink.

## The animals

| | Cow "Bessie" | Ram "Barry" | Horse "Sir Reginald" | Chicken "Nugget" | Pig "Hamlet" | Goat "Gary" |
|---|---|---|---|---|---|---|
| Personality | Confident idiot | Headfirst decision-maker | Tortured aristocrat (monocle) | Twitchy goblin | Gravity wizard | Climbing conspiracy theorist |
| Hurtbox (px) | 22x17 | 19x15 | 18x19 | 11x13 | 22x14 | 16x16 |
| Weight | 1.35 | 1.10 | 1.26 | 0.66 | 1.30 | 1.08 |
| Run speed | 100 | 118 | 132 | 122 | 92 | 122 |
| Jump speed / air jumps | 292 / 1 | 296 / 1 | 318 / 1 | 282 / 3 + glide | 286 / 1 | 310 / 1 + wall jump |
| Light (kb) | hoof jab 185 | horn poke 190 | nose boop 205 | peck 125 | snout shove 190 | headbutt jab 222 |
| Heavy | Stomp: shockwaves roll both ways along the floor, farther when charged | Battering charge with armor; longer when charged; bonks off walls | Back kick behind itself, kb 660 | Peck flurry: 5 pecks then a 310 finisher, fills rattle fast (not chargeable) | Belly flop that launches upward, kb 450 | Lunging headbutt, kb 580 |
| Air heavy | Cannonball dive that spikes, with a shockwave on landing | Headfirst air dash (once per jump) | Mid-air back kick | Egg bomb (one on screen at a time) | Ground pound with a landing shockwave | Front-flip headbutt |
| Passive | | Armor during the charge | Fastest, longest legs | 3 air jumps; glide by holding jump | Faster in mud | Wall cling and wall jump; never slips |

Each animal has five skins (palette swaps) and a scarf in the player or team colour.

## Props

| Prop | Knockback | Behaviour |
|---|---|---|
| Haybale | 430 | Heavy, slow throw; breaks after 3 hard hits |
| Pitchfork | 480 | Flies straight (low gravity); sticks in walls and floors for 6 s and can be pulled out |
| Milk pail | 320 | Breaks into a 56 px slippery puddle for 7 s |
| Egg | 160, rattle 3 | Fast; breaks on anything; leaves a small yolk slick |
| Pumpkin | 390 | Rolls along the ground for 2.4 s after landing |
| Beehive | 210 | Releases a swarm that chases the nearest animal and stings for 4.8 s |
| Horseshoe | 340 | Boomerang: returns to the thrower, who catches it automatically |

Props drop from the top every 8.5 s (Some), 5 s (Lots) or 2.4 s (Chaos), up to 5, 7 or 10 on screen. Loose props blink and vanish after 24 s. Each stage weights the mix (the Hayloft favours haybales, the Pig Pen pumpkins).

## Stages (480x270, single screen)

| Stage | Layout | Hazard |
|---|---|---|
| The Barnyard | Wide grass floor, three wooden platforms, open sides | A tractor crosses the ground floor every 20-26 s after a honk and an arrow (kb 560). The silo sprays slippery grain onto the right platform every 15-19 s. |
| The Hayloft | Two plank ledges and a hay pile over two open pits, four rafters; dark, lit by one lantern | The lantern swings. Three hits drop it (burst kb 500, credited to whoever hit it last); it rehangs after 16 s. |
| The Pig Pen | Dirt floor with two mud pools, a trough, fence platforms | Mud slows everyone but the pig. The farmer's hose sprays one side of the ground floor for 2.6 s every 17-21 s, after a warning. |
| Windmill Hill | A stepped hill, two side ledges, four sail platforms riding a 16 s wheel | Wind gusts for 3.2 s every 13-17 s: stronger in the air, weaker on heavy animals |

## Modes and rules

- **Free-for-all**, **Teams** (Red Barn vs Blue Barn; your own attacks never hit teammates, but thrown junk and hazards do), **Barnyard Chaos** (a random modifier every round, never the same one twice in a row).
- Chaos modifiers: Moon Pasture (gravity 0.55), Butter Floors (every floor slippery), Heavy Hitters (knockback 1.4x), Egg Rain, Tiny Tussle (size 0.72, lighter), Big Boys (size 1.3, heavier), Prop Storm (junk every 1.4 s, 11 max), Stampede (hazards 2.2x as often), Mirror Match (everyone the same animal), Dizzy Days (rattle 2x), Hyper Hooves (game speed 1.25x).
- House Rules: mode; stage (random rotation without repeats, or fixed); rounds to win (1-9, default 3); lives per round (1-5, default 2); round timer (off/60/90/120, default 60); farm junk (off/some/lots/chaos); hazards on/off; CPU skill (easy/normal/hard). Saved with the settings.
- **Sudden death** when the timer runs out: knockback 1.5x, junk every 1.8 s, everyone's rattle set to half.
- **Results**: a podium ordered by round wins then KO difference, and up to three awards (Heavy Hitter, Gravity's Favorite, Quarterback, Space Program, Seeing Stars, Butter Hooves, Best Friends, Forklift, Junk Dealer).

## MC Hayseed

A barn mouse in a backwards cap, shades and a gold chain with a hay-bale pendant; the IP-clean nod to Biggie Cheese. `data/announcer.json` holds 120 lines in 34 categories:

- match and round starts, and modifiers;
- first blood, KO, star KO, self-KO, hazard KO, double and multi KO, last life;
- dizzy, grab, catch, team slap, and every hazard warning;
- sudden death, round win, draw, match win, and idle hype;
- a pick line per animal, joins and CPUs.

Lines queue by priority: big moments interrupt small ones, and small ones are dropped when he is busy. Each line types out at 38 characters a second with one vowel blip per syllable, pitched up for capital letters.

## CPUs

`src/fighter/ai_brain.gd` produces held-button input each tick from heuristics:

- **Targeting:** it prefers nearer, dizzier and more rattled animals, and humans.
- **Recovery:** it recovers whenever it is not above ground, rolling once per recovery whether to flub it (easy 28%, normal 7%, hard 0%).
- **Hazards:** it avoids tractors and hoses.
- **Grabs and props:** it grabs dizzy animals and carries them to the nearest edge, and fetches and throws props.
- **Navigation:** it climbs and drops between platforms, refuses bottomless drops, and jumps gaps.
- **Attacks:** it attacks from each animal's real light-hitbox reach.

Easy, normal and hard differ in reaction time (0.34, 0.2, 0.09 s), attack cooldown, prop use, recovery and mashing.

## Balance, as measured

These are CPU-vs-CPU numbers at normal skill: 4 random animals, first to 3, 2 lives, 60 s timer, 64 matches (196 rounds), 2026-09-28. The fair share in a 4-animal round is 25%.

| | Cow | Ram | Horse | Chicken | Pig | Goat |
|---|---|---|---|---|---|---|
| Rounds won when present | 35% | 27% | 17% | 26% | 27% | 17% |

- Batch-to-batch noise is about ±5 points.
- Average round length: Barnyard 51 s, Hayloft 58 s, Pig Pen 67 s, Windmill 54 s.
- Self-KOs are 10% of falls, down from 21% after the recovery fix.

These numbers measure how well the CPU plays each animal as much as the animal itself. The horse's back kick and the goat's walls are hard for the CPU to use. Human playtests should decide the next pass.

## Art and audio

- **Resolution and fonts.** The game renders at 480x270 and stretches with integer scaling (a 1440x810 window by default, 1920x1080 fullscreen). Filtering is nearest and transforms are pixel-snapped. The two custom pixel fonts (`barnyard_small.ttf` 5x7, `barnyard_big.ttf` chunky caps) are built as TrueType so outlines and sizes work in Godot.
- **Animals.** `tools/art/animals.py` draws each animal from outlined, shaded body parts posed per frame. Each has 39 frames: idle, run, jump, fall, hurt, tumble, dizzy, held, throw, wall, and 3 to 5 frames per attack. Cells are 48x40 with the feet at (24, 36).
- **Skins and scarf.** Skins remap each material's base, highlight and shadow colours. At runtime, `src/fighter/fighter.gdshader` swaps those colours along with the magenta scarf, and also draws the hit flash and a 1-px player-colour outline.
- **Stages and other art.** Stage backgrounds are 480x270 with Bayer-dithered skies and no outlines, so the playfield pops. Terrain uses an 8x8 tileset with outlines. Props, the tractor, MC Hayseed's two-frame portrait, the logo and the window icon come from the same generator.
- **Audio.** `tools/gen_audio.py` synthesizes everything: Karplus-Strong banjo, sawtooth fiddle, formant animal voices and noise percussion. That gives 99 WAV effects and voices, and 8 seamlessly looping OGG tracks at about -16 LUFS (title, lobby, one per stage, results, sudden death). A hard limiter on the master bus (ceiling -1 dB) keeps pile-ups from clipping.

## Architecture

- `src/main.tscn` is the only scene file. `main.gd` swaps screens (title, rules, lobby, match, results, settings, howto) behind a barn-door transition.
- Autoloads:
  - Events: the signal hub.
  - Game: settings, rules, player slots, stats, navigation and saving.
  - Controls: input devices.
  - Audio: buses, pooled SFX, loops, music crossfade and the limiter.
  - Juice: hitstop, slow motion and shake.
  - Art: sprite sheets, fonts, the theme and shader materials.
  - Announcer: MC Hayseed.
- Everything in a match is built in code: Match owns the Stage, Fighters, Props, FxLayer, HUD and PauseMenu. Hit detection is a rect-overlap test every physics tick (no Area2D), which keeps hits deterministic.
- Settings, last rules and picks are saved as versioned JSON in `user://saves/slot_00.json`. That code is copied from the library's `godot-save-versioned-json` card (stamped in `src/core/save_game.gd`). The announcer queue follows the `godot-ui-toast-queue` card's pattern.
- Physics layers: 1 World, 2 Platform (one-way), 3 Fighter, 4 Prop, 5 Hazard.
- Test harness, driven by user args after `--` (see the README):
  - `--autotest=sim` plays CPU matches and prints stats.
  - `--autotest=screen` screenshots a menu.
  - `--autotest=flow --keys=...` drives the real menus with simulated key presses.

## Decision log

| Date | Decision | Replaced |
|---|---|---|
| 2026-04-28 | Godot 4, local couch only, itch.io demo then Steam Next Fest | |
| 2026-04-28 to 05-04 | Party brawler with four buttons, no specials or dodges | Brawlhalla-style fighter |
| 2026-04-28 to 05-04 | Knockback and stocks only | Percent damage |
| 2026-04-28 to 05-04 | Team slap detection | A held-button bond mode |
| 2026-05-05 | Project frozen (see `archive/prototype-2026-05/BARNYARD_BAASH_FREEZE.md`) | |
| 2026-09-28 | Revived at Joel's instruction ("make the whole ass game") and rebuilt at the project root; prototype archived | The Wave 1 prototype in `_docs/` |
| 2026-09-28 | 480x270 true-pixel viewport with integer scaling | 1920x1080 with 256 px sprites |
| 2026-09-28 | All art, audio and fonts generated by code, for consistency | Kling-animated temp sprites (only the cow existed) |
| 2026-09-28 | Rattle meter: hits taken raise knockback; a full meter causes dizzy; dizzy animals can be grabbed and thrown | Flat knockback with no escalation, which made KOs random and rounds long |
| 2026-09-28 | Authored knockback angles per hitbox | Direction from attacker to target |
| 2026-09-28 | Rounds on rotating stages, first to N wins, stocks inside each round | A single match of stocks |
| 2026-09-28 | CPU players | Keyboard-only solo testing. CPUs were needed for solo play and to test real hits. |
| 2026-09-28 | Hitstop via time scale 0.03, not 0 | 0, which produced NaN positions on moving platforms |
| 2026-09-28 | Default round timer 60 s | 90 s |

## Not built, or next

- A human playtest on a couch with real gamepads. This is April's V0.1 gate, still unpassed.
- A listening pass on all audio, with per-sound volume trims.
- Better horse and goat CPU play (using the back kick and walls), then a human-informed balance pass.
- Store assets: a trailer (the 39 s clip in `Q:\PFS-Media\captures\barnyard-baash\2026-09-28-gameplay\` is a start), capsule art, a Steam page.
- Controller glyphs for PlayStation and Switch pads; the prompts show Xbox letters.
- Remappable keys.
- Online play, unlocks and replays remain out of scope.
