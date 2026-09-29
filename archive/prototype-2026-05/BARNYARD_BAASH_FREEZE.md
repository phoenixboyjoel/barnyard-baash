# Barnyard Baash - Freeze Note

Frozen: 2026-05-05

## Decision

Barnyard Baash is formally parked. Keep the folder, keep the scaffold, and stop counting it as an active Phoenix Feather Studios build unless it is deliberately revived.

## Current State

Corrected 2026-09-28 against the files. The original bullets came from an earlier snapshot and understated the build.

- **Stack:** Godot 4.6 / GDScript (`project.godot` declares 4.6; last run on 4.6.2). The original note said 4.3.
- **Stage:** feature-complete Wave 1 prototype, never playtested with two players
- **Main scene:** `scenes/Main.tscn`
- **Current loop:** title, character select (6 animals), debug match, results, rematch. Played end to end with one keyboard player on 2026-05-04.
- **Combat state:** four-button combat (jump, pick up, light, heavy), physics knockback, ringout, 2 stocks, hitstop, screen shake, pick-up-and-throw props. Code-complete. Hits against a second fighter were never tested, because no second controller was connected.
- **Art:** placeholder rectangles, except the cow, which has an 8-frame pixel-art idle made with an image model, Kling and ffmpeg on 2026-05-05.
- **Size:** 25 GDScript files, about 1,600 lines, 18 scenes, 11 autoloads.
- **Version stamp:** `data/version.txt` (`v0.1.0-dev`)
- **Design:** `../docs/design.md`. The original plan file no longer exists.
- **Missing from this copy:** the eight cow frames under `art/temp/cow/idle/`. See `../README.md`.

The project has useful couch-coop architecture patterns, especially:

- explicit controller-slot routing in `scripts/autoload/InputRouter.gd`
- tuneable combat values in `scripts/autoload/GameConfig.gd`
- fighter combat centralized in physics flow
- announcer/event-bus personality hooks

Those are worth preserving. They are not enough to justify active development right now.

## Why It Is Frozen

Barnyard Baash is a local-couch physics platform fighter. That genre has a high execution bar: it needs great feel, readable chaos, controller support, multiplayer edge-case handling, animation, stages, and enough laughter-per-minute to survive comparison to the obvious party-game references.

Current PFS/JIZM attention is better spent on:

1. Pongo ship-readiness
2. Fur-ever Yours Phase 0/prototype
3. Ecosystem Index/JIZM deploy
4. Roblox/JIZM monetization and polish decisions

## Revival Conditions

Revive only if one of these becomes true:

- Pongo has shipped or has a public Steam/itch launch surface and Joel has real slack.
- Someone else on the team wants to lead Barnyard Baash.
- There is a specific 48-hour prototype goal that can prove the laugh/feel hook fast.

## Revival Sprint

If revived, do not start with systems expansion. Start with one clip:

1. Upgrade Godot 4.3 to the current studio Godot version.
2. Build one hay-stage arena.
3. Support two animals with readable colors.
4. Add one attack, knockback, hitstop, and screen shake.
5. Capture a 30-second local-couch clip.

If the clip does not make the team laugh, freeze again or kill it.

Status against this sprint, checked 2026-09-28. No work was done to get here; this is what the 2026-05-04 and 2026-05-05 build already covers.

1. Godot upgrade: done, on 4.6.
2. Hay-stage arena: partial. A flat three-platform debug stage with hay motes, six props and a timed silo grain burst. Not a themed arena.
3. Two animals with readable colors: partial. Six animals are defined. Only the cow has real art; the rest are rectangles tinted by player slot.
4. One attack, knockback, hitstop, screen shake: code-complete, not verified against a second fighter.
5. 30-second couch clip: not done. It needs two controllers.

## Do Not Do

- Do not add new features while it remains on Godot 4.3.
- Do not add online multiplayer unless the whole project is rebooted around it.
- Do not count this as active in studio summaries.
- Do not let this become a phantom obligation.
