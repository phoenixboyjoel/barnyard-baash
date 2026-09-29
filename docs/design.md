# Barnyard Baash: design

This describes the game as built on 2026-09-29 (v0.9.0, branch `big-update`). The numbers are copied from the code; if they ever disagree, the code wins.

Every number that decides feel lives in these places:
- `src/fighter/animals.gd`
- the constants at the top of `src/fighter/fighter.gd`
- `src/props/prop.gd`
- `src/match/match.gd` and the `mode_*.gd` files next to it
- `src/autoload/game.gd`

The May design, reconstructed from the lost plan file, is kept at `archive/prototype-2026-05/design-2026-05.md`.

## The game

It's two to four people on one couch, plus CPUs to fill the barn. Everyone is a dumb barnyard animal in a dumb hat.

A match is a series of short rounds on rotating farms, and the first to win N rounds takes the match. The mode decides what a round is:
- last animal standing;
- holding the golden egg the longest;
- scoring goals;
- not holding the hot egg when it goes off.

There are four buttons. The comedy comes from physics, farm junk, animal abilities that are mostly bad ideas, the farm fighting back, and MC Hayseed yelling about all of it.

## Pillars

1. **The barn fights back.** Every farm has a hazard that ignores sides, and throwable junk keeps falling in.
2. **Every animal is a specific kind of dumb.** Each kit reads as a personality within one round, mostly through its heavy button: the goose honks, the llama spits, the bunny burrows, the frog licks, the turkey inflates, the cat gets the zoomies.
3. **Stupid clean.** Slapstick, never cruel. MC Hayseed never punches down.
4. **The handshake is louder than the punch.** Team slaps, catches, grabbing dizzy friends, stealing: social moments over execution.
5. **Party over competition.** Modes, junk and hazards shuffle the outcome on purpose. Losing should be funny. There are no upgrades or power unlocks; cosmetics (skins, hats) change nothing.

## Hard constraints (unchanged since April)

- **Four buttons, the same for every animal:** jump, grab/throw, light, heavy. There is no fifth input.
- **Not a fighting game.**
  - There are no combos, shields, parries, dodges or motion inputs, and hitstun stays short.
  - Signature abilities live on the existing heavy button (see the decision log).
- **Local couch only.** Online is out of scope.
- **One pixel style.** Every asset uses the same consistent pixel style.

## Controls

| | Gamepad | Keys 1 | Keys 2 |
|---|---|---|---|
| Move / aim | Stick, D-pad | WASD (+ arrows if Keys 2 is idle) | Arrows |
| Jump (and swim) | A | Space | / , Num0 |
| Grab / throw | B, RB | F, E | , , Num1 |
| Light (or use held junk) | X | G, J | . , Num2 |
| Heavy | Y | H, K | M, Num3 |
| Pause | Start | Esc | Esc |

Movement details:
- Coyote time is 0.09 s, the jump buffer is 0.12 s, and the attack buffer during recovery is 0.14 s.
- Jump height is variable (release early to cut it short), with an apex hang.
- Down in the air fast-falls. Down + jump drops through one-way platforms.
- Air jumps redirect horizontal speed instantly.
- In water, jump paddles upward. Animals float to the surface, and swimmers (goose, frog) move at full speed.

Input is polled per device (never InputMap), so four controllers never cross-fire. Button edges are latched every rendered frame and consumed once per physics tick, so a tap during hitstop is not lost. Controller rumble (a setting) fires on hits taken, KOs and big launches.

## Combat model

- **Knockback.**
  - The formula is `kb * (1.05 + 0.11 * rattle) * mode_multiplier / weight^0.65`, applied along an authored angle per hitbox. The angle is degrees above horizontal in the facing direction; negative angles spike downward.
  - Charged heavies multiply `kb` by up to 1.55.
  - A puffed turkey's weight is multiplied by 1.25.
- **Hitstun** = `clamp(0.08 + speed * 0.00055, 0.12, 0.5)` seconds. Launches above 330 px/s tumble, leave afterimages, and bounce off floors and walls.
- **Rattle.**
  - Each hit adds 1 (light) or 2 (heavy, prop) rattle, to a maximum of 6.
  - Rattle raises the knockback you take, and decays after 2.6 s without being hit.
  - At max rattle you go **dizzy** for 1.9 s on your next landing. Mashing shortens it.
- **Grabbing animals.** Any animal can pick up a dizzy animal with grab and carry it for up to 1.6 s before throwing it; the victim mashes to escape. A thrown animal is a projectile that hits whoever it touches.
- **Props.**
  - Grab picks one up. Hold grab to wind up (0.55 s to full), then release to throw at 240 to 540 px/s.
  - Stick up lobs. Stick down spikes, or places the prop if you're on the ground.
  - Heavy while holding does a quick throw. Light while holding a usable prop (the air horn) uses it; otherwise it does a quick throw.
  - Attacks bat loose props, and the cat bats them 1.5x as hard.
- **Catch.** Pressing grab within 0.2 s before a thrown prop hits you catches it.
- **Steal.** The goose's grab takes the prop out of another animal's hands.
- **Team slap.** Two different attackers hitting the same target within 0.3 s multiply that hit by 1.4 and trigger a callout.
- **Statuses.**
  - **Slimed** (llama spit, 2.4 s scaled by spit size): you slide and drip.
  - **Confused** (rubber chicken, 2.6 s): left and right are swapped, and question marks spin over your head.
  - **Burrowed** (bunny): you can't be hit.
  - **Puffed** (turkey, 2.5 to 4 s, then 5.5 s cooldown): 1.7x size and 1.25x weight, and anyone who touches you bounces off (kb 285, once per 0.6 s each).
  - A KO clears every status.
- **Hats** fly off on launches above 520 px/s and tumble away. You get your hat back when you respawn.
- **Hitstop** runs from 0.035 s (light) to 0.13 s (heaviest).
  - It's implemented as `Engine.time_scale = 0.03` against the real clock.
  - It must not be 0: physics divides by the step, and moving platforms turned fighters into NaN.
- **KO.**
  - A KO happens outside the blast zone: 64 px past the sides, 150 above, or 40 below the screen.
  - Credit goes to the last attacker within 5 s. Otherwise it counts as a self-KO or a hazard KO.
  - Respawn comes after 1.3 s. You hover invulnerable for up to 1.5 s, then blink for 1.6 s.

## The animals

The first six came from the May prototype; the second six were added on 2026-09-29. Each animal has five skins (palette swaps, some patterned: spots, stripes, tuxedo, poison dart), a scarf in the player or team colour, and any hat.

| | Cow "Bessie" | Ram "Barry" | Horse "Sir Reginald" | Chicken "Nugget" | Pig "Hamlet" | Goat "Gary" |
|---|---|---|---|---|---|---|
| Personality | Confident idiot | Headfirst decision-maker | Tortured aristocrat (monocle) | Twitchy goblin | Gravity wizard | Climbing conspiracy theorist |
| Hurtbox (px) | 22x17 | 19x15 | 18x19 | 11x13 | 22x14 | 16x16 |
| Weight | 1.30 | 1.10 | 1.32 | 0.60 | 1.25 | 1.15 |
| Run speed | 100 | 118 | 132 | 122 | 92 | 122 |
| Jump speed / air jumps | 292 / 1 | 296 / 1 | 318 / 1 | 282 / 3 + glide | 286 / 1 | 310 / 1 + wall jump |
| Light (kb) | hoof jab 185 | horn poke 190 | nose boop 220 | peck 125 | snout shove 190 | headbutt jab 222 |
| Heavy | Stomp: shockwaves roll both ways along the floor (kb 300), farther when charged | Battering charge with armor; longer when charged; bonks off walls | Back kick behind itself, kb 660 | Peck flurry: 5 pecks then a 310 finisher (not chargeable) | Belly flop that launches upward, kb 430 | Lunging headbutt, kb 610 |
| Air heavy | Cannonball dive that spikes, with a shockwave on landing | Headfirst air dash (once per jump) | Mid-air back kick | Egg bomb (one on screen at a time) | Ground pound with a landing shockwave | Front-flip headbutt |
| Passive | | Armor during the charge | Fastest, longest legs | 3 air jumps; glide by holding jump | Faster in mud | Wall cling and wall jump; never slips |

| | Goose "Honkers" | Llama "Dolly" | Bunny "Pom Pom" | Frog "Ribbert" | Turkey "Gobbles" | Cat "Mr. Whiskers" |
|---|---|---|---|---|---|---|
| Personality | Agent of chaos | Judgmental | Tiny and feral | Weirdly confident | Panics, mostly | Knocks things off ledges on purpose |
| Hurtbox (px) | 14x16 | 15x20 | 11x12 | 14x11 | 16x16 | 14x12 |
| Weight | 0.88 | 1.36 | 0.78 | 0.92 | 1.00 | 0.96 |
| Run speed | 118 | 112 | 128 | 106 | 112 | 132 |
| Jump speed / air jumps | 292 / 2 | 302 / 1 | 345 / 2 | 328 / 1 | 292 / 1 | 306 / 1 + wall jump |
| Light (kb) | 175 | 210 | 170 | tongue flick 150 (26 px reach) | 180 | 175 |
| Heavy | HONK: a cone of sound, kb 360, farther when charged | Spit: a slime glob (kb 360) that slimes; charge for a bigger glob | Burrow: dig in (untouchable), move underground, pop up under someone (kb 540) | Tongue: yanks animals in, fetches props into the frog's hands, or grapples terrain and zips there | Puff: inflate to 1.7x for 2.5 to 4 s (charge), bounce everyone off, heavier | Zoomies: sprint that turns at walls and ledges and hits everything on the way (kb 420) |
| Air heavy | Goose dive, spiking | Spit downward | Stomp, spiking, with a small shockwave | Tongue (aim up or down with the stick) | Ground pound | Pounce, kb 420 |
| Passive | Steals held props; swims | Tall; spits from range | 2 air jumps, highest jump | Swims; tongue is its recovery | Puffed turkeys are hard to launch | Bats junk 1.5x as hard; wall jump |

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
| Rubber chicken | 230 | Squeaks; confuses whoever it hits for 2.6 s |
| Banana peel | 120 | Lands as a trap; the next animal to run over it slips and flips |
| Watermelon | 380 | Bursts into a spray of seeds that each hit |
| Bowling ball | 520 | Very heavy, rolls, never breaks; two animals in one roll is a STRIKE |
| Balloon | 60 | Holding it makes you float and fall slowly; pops when hit |
| Air horn | 250 | Usable: light blasts a knockback cone (3 uses), then it is thrown junk |
| Firework | 470 | Lit when thrown; rockets for 1.3 s, then bursts (kb 470) |
| Hot egg | 200 | A timed bomb with a visible fuse; explodes wherever it is |
| Golden egg | 140 | Golden Egg mode only. Never breaks. |
| Barn ball | 0 | Barn Ball mode only. Bouncy; hits bat it, and fast balls bump animals. |

- **Drop rate.** Props drop from the top every 8.5 s (Some), 5 s (Lots) or 2.4 s (Chaos).
- **Cap.** At most 5, 7 or 10 props are on screen, matching the same three settings.
- **Despawn.** Loose props blink and vanish after 24 s.
- **Mix.** Each farm weights the mix: the Hayloft favours haybales, the Pig Pen pumpkins, the County Fair balloons and fireworks, and Tornado Alley bowling balls.

## Farms (480x270, single screen)

| Farm | Layout | Hazard |
|---|---|---|
| The Barnyard | Wide grass floor, three wooden platforms, open sides | Every 20-26 s a tractor crosses the ground floor, after a honk and an arrow (kb 560). Every 15-19 s the silo sprays slippery grain onto the right platform. |
| The Hayloft | Two plank ledges and a hay pile over two open pits, four rafters; dark, lit by one lantern | The lantern swings. Three hits drop it (burst kb 500, credited to whoever hit it last), and it rehangs after 16 s. |
| The Pig Pen | Dirt floor with two mud pools, a trough, fence platforms | Mud slows everyone but the pig. Every 17-21 s, after a warning, the farmer's hose sprays one side of the ground floor for 2.6 s. |
| Windmill Hill | A stepped hill, two side ledges, four sail platforms riding a 16 s wheel | Every 13-17 s the wind gusts for 3.2 s. It is stronger in the air and weaker on heavy animals. |
| The Duck Pond | Two grassy banks around a swimmable pond, sinking lily pads | Lily pads sink under weight. Every 15-21 s a giant catfish lunges at whoever is floating (kb 640). |
| The County Fair | Midway ground, two trampolines (440 up), a bouncy castle (320 up), booth roofs | Every 20-26 s the prize wheel spins and applies one of 8 rules for a while: moon jump, turbo, big, shrink, prize rain, butter, reversed controls, balloons. |
| Tornado Alley | A farmhouse, a fence and a water tower in a storm, with rain and lightning | Every 20-26 s a twister crawls across the stage. It sucks up animals and junk, spins them skyward and flings them. |
| Crop Circles | A wheat field at night with hay bales and wooden platforms | Every 15-20 s a UFO picks a victim, tracks them and turns on its beam. If it pulls you all the way up, you're ABDUCTED (a hazard KO). The beam cancels gravity, so moving sideways out of it escapes. |
| The Pitch | A flat field with a goal at each end | Barn Ball only; no hazard |

## Modes and rules

- **Free-for-all.** Last animal standing, with a couple of lives each.
- **Teams.** Red Barn vs Blue Barn. Your own attacks never hit teammates, but thrown junk and hazards do.
- **Barnyard Chaos.** Free-for-all with a random rule every round, never the same one twice in a row. The 15 rules:
  - Moon Pasture: gravity 0.55.
  - Butter Floors: every floor is slippery.
  - Heavy Hitters: knockback 1.4x.
  - Egg Rain.
  - Tiny Tussle: size 0.72, lighter.
  - Big Boys: size 1.3, heavier.
  - Prop Storm: junk every 1.4 s, 11 max.
  - Stampede: hazards 2.2x as often.
  - Mirror Match: everyone is the same animal.
  - Dizzy Days: rattle 2x.
  - Hyper Hooves: game speed 1.25x.
  - Reverse Day: controls swapped.
  - Bouncy Floors: every floor is a trampoline.
  - Balloon Party: only balloons fall.
  - Hot Egg Hunt: only hot eggs fall.
- **Golden Egg.** Keep-away with no lives and nobody ever out. Holding the golden egg scores a point a second, getting hit drops it, and the first to 20 wins the round.
- **Barn Ball.** Soccer on the Pitch, Red Barn vs Blue Barn. Hit, kick or bump the ball into the other goal. The first to 3 goals wins the round, and time-up goes to golden goal.
- **Hot Potato.** One life each. A ticking hot egg (9 to 15 s fuse) is stuck to someone, and landing any hit passes it on. When it goes off, whoever holds it is blasted out. Last one standing wins.

**House Rules** (saved with the settings):

| Rule | Options | Default |
|---|---|---|
| Mode | the six above | |
| Farm | random rotation without repeats, or fixed | random |
| Rounds to win | 1-9 | 3 |
| Lives per round | 1-5 | 2 |
| Round timer | off / 60 / 90 / 120 | 60 |
| Farm junk | off / some / lots / chaos | |
| Hazards | on / off | |
| CPU skill | easy / normal / hard | |

**Sudden death** starts when the timer runs out. Knockback goes to 1.5x, junk drops every 1.8 s, and everyone's rattle is set to half. Golden Egg and Barn Ball use their own tie-breaks instead.

**Results** shows a podium ordered by round wins, then KO difference. It also hands out up to three awards: Heavy Hitter, Gravity's Favorite, Quarterback, Space Program, Seeing Stars, Butter Hooves, Best Friends, Forklift, Junk Dealer. The winners dance.

**Barn Records** keeps lifetime totals in the save:
- matches, rounds, falls, self-KOs and goals;
- plays and wins per animal (humans only);
- the biggest hit.

Only matches with at least one human count, and autotest runs never write it.

**Attract mode.** If the title screen is left alone for 28 s, four CPUs play a random match with a "DEMO - PRESS ANY BUTTON" banner. Any button returns to the title.

## MC Hayseed

MC Hayseed is a barn mouse in a backwards cap, shades and a gold chain with a hay-bale pendant; he is the IP-clean nod to Biggie Cheese. `data/announcer.json` holds 179 lines in 56 categories:

- **Match flow:** match and round starts, mode intros and modifiers.
- **Knockouts:** first blood, KO, star KO, self-KO, hazard KO, double and multi KO, last life.
- **Moves and junk:** dizzy, grab, catch, team slap, steal, slime, confusion, honk, spit, burrow, tongue, puff, zoomies, strike, abduction and fireworks.
- **Farm events:** every hazard warning and the prize wheel.
- **Party modes:** golden egg pickups and near-wins, goals, hot egg passes and blasts.
- **Round and match endings:** sudden death, round win, draw, match win and idle hype.
- **Lobby:** a pick line per animal, joins and CPUs.

Lines queue by priority: big moments interrupt small ones, and small ones are dropped when he is busy. Each line types out at 38 characters a second with one vowel blip per syllable, pitched up for capital letters.

## CPUs

`src/fighter/ai_brain.gd` produces held-button input each tick from heuristics:

- **Targeting.** It prefers nearer, dizzier and more rattled animals, and humans.
- **Recovery.**
  - It recovers whenever it is not above ground, and rolls once per recovery whether to flub it (easy 28%, normal 7%, hard 0%).
  - Frogs grapple back with the tongue.
- **Hazards.** It avoids tractors and hoses, runs from the twister, and runs out from under the UFO when it is the target.
- **Grabs and props.** It grabs dizzy animals and carries them to the nearest edge. It fetches and throws props, and blasts the air horn at close range.
- **Navigation.** It climbs and drops between platforms, refuses bottomless drops, and jumps gaps. Water is handled by the recovery logic, not deliberate swimming.
- **Attacks.** It attacks from each animal's real light-hitbox reach.
- **Signature moves.** Each animal has its own rule for when to use its heavy:
  - The goose honks at close groups.
  - The llama spits at range.
  - The bunny burrows toward a target and pops under it.
  - The frog licks props and animals.
  - The turkey puffs when crowded.
  - The cat zooms along floors with targets on them.
- **Modes.**
  - In Golden Egg it chases the egg or the holder, and flees while holding it.
  - In Barn Ball it lines up behind the ball toward the enemy goal.
  - In Hot Potato it passes the egg by chasing when holding and flees otherwise.

Easy, normal and hard differ in reaction time (0.34, 0.2, 0.09 s), attack cooldown, prop use, recovery and mashing.

## Balance, as measured

These are CPU-vs-CPU numbers at normal skill: 4 random animals from 12, free-for-all, first to 3, 2 lives, a 60 s timer, random farms, 96 matches per batch, 2026-09-29. The fair share in a 4-animal round is 25%.

| Round win rate when present | Cow | Ram | Horse | Chicken | Pig | Goat | Goose | Llama | Bunny | Frog | Turkey | Cat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pass 3 (seed 9300, 343 rounds) | 35% | 25% | 23% | 32% | 26% | 20% | 27% | 15% | 18% | 21% | 42% | 14% |
| Pass 4, current (seed 9400, 338 rounds) | 28% | 35% | 14% | 31% | 28% | 18% | 25% | 19% | 16% | 31% | 23% | 19% |

- **What pass 4 changed.**
  - The turkey's puff got weaker: weight 1.4x to 1.25x, cooldown 4 s to 5.5 s, contact knockback 320 to 285 once per 0.6 s, and base weight 1.05 to 1.0.
  - The cow's weight went from 1.35 to 1.3.
  - The llama got a higher air jump (266 to 290) and stronger spit (330 to 360).
  - The cat's weight went from 0.9 to 0.96, and zoomies from 380 to 420.
  - CPUs now run from the twister and the UFO beam.
- **Noise.** It is large at this sample size, about ±8 points per animal. The ram (25% to 35%) and the horse (23% to 14%) moved that much between batches with no change to either.
- **Averaging both batches:**
  - The chicken runs high (about 31%).
  - The bunny, goat and horse run low (about 17 to 19%).
  - The rest sit within noise of 25%.
- **History.** Before the weight^0.65 curve (dividing knockback by raw weight), the bunny won 5% of rounds and the cow 44%.
- **Average round length by farm (pass 4):** Windmill 36 s, Tornado 45 s, Barnyard 46 s, Fair 49 s, Hayloft 56 s, Pig Pen 56 s, Duck Pond 60 s, Crop Circles 61 s. Crop Circles rounds got 21 s longer once CPUs learned to leave the beam.
- **Self-KOs** are 12% of falls.

These numbers measure how well the CPU plays each animal as much as the animal itself. Human playtests should decide the next pass.

## Art and audio

- **Resolution and fonts.**
  - The game renders at 480x270 and stretches with integer scaling: a 1440x810 window by default, 1920x1080 fullscreen.
  - Filtering is nearest and transforms are pixel-snapped.
  - The two custom pixel fonts, `barnyard_small.ttf` (5x7) and `barnyard_big.ttf` (chunky caps), are built as TrueType so outlines and sizes work in Godot.
- **Animals.**
  - `tools/art/animals.py`, `animals_b.py` and `animals_c.py` draw each animal from outlined, shaded body parts posed per frame.
  - Each animal has about 39 to 44 frames: idle, run, jump, fall, hurt, tumble, dizzy, held, throw, wall, swim where it applies, and 3 to 5 frames per attack.
  - Cells are 48x40 with the feet at (24, 36). The sheet JSON stores each frame's head position and angle as the hat anchor.
- **Hats.** `tools/art/hats.py` draws 18 hats. At runtime a Sprite2D follows the per-frame anchor and flips with facing. A knocked-off hat tumbles away as an effect and returns on respawn.
- **Skins and scarf.**
  - Skins remap each material's base, highlight and shadow colours, and some add pattern colours (spots, stripes).
  - At runtime `src/fighter/fighter.gdshader` swaps up to 24 colours by exact match. It also draws the hit flash, the dim tint for spectators and a 1-px player-colour outline.
  - In a `canvas_item` fragment, `COLOR` already includes the texture colour. The shader therefore carries the node modulate through a varying from `vertex()`; multiplying by `COLOR` squared every colour and darkened every sprite before 2026-09-29.
- **Stages and other art.**
  - Stage backgrounds are 480x270 with Bayer-dithered skies and no outlines, so the playfield pops.
  - Terrain uses an 8x8 tileset with outlines.
  - Props, the tractor, the catfish, the twister, the UFO, MC Hayseed's two-frame portrait, the logo and the window icon come from the same generator.
- **Audio.**
  - `tools/gen_audio.py` synthesizes everything: Karplus-Strong banjo, sawtooth fiddle, formant animal voices and noise percussion.
  - That gives 160 WAV effects and voices, with twelve animal voice sets.
  - There are 13 seamlessly looping OGG tracks at about -16 LUFS: title, lobby, one per farm, Barn Ball, results and sudden death.
  - A hard limiter on the master bus (ceiling -1 dB) keeps pile-ups from clipping.

## Architecture

- **Scenes.** `src/main.tscn` is the only scene file. `main.gd` swaps screens (title, rules, lobby, match, results, records, settings, howto) behind a barn-door transition.
- **Autoloads:**
  - Events: the signal hub.
  - Game: settings, rules, player slots with animal/skin/hat, stats, records, the demo and saving.
  - Controls: input devices and rumble.
  - Audio: buses, pooled SFX, loops, music crossfade and the limiter.
  - Juice: hitstop, slow motion and shake.
  - Art: sprite sheets, hats, fonts, the theme and shader materials.
  - Announcer: MC Hayseed.
- **The match.**
  - Everything in a match is built in code. Match owns the Stage, Fighters, Props, projectiles (Spit, Tongue, EggBomb, Shockwave, BeeSwarm), FxLayer, HUD and PauseMenu.
  - Hit detection is a rect-overlap test every physics tick (no Area2D), which keeps hits deterministic.
- **Modes** are `ModeRules` subclasses (`ModeRules.create(mode)`).
  - They hook the round: forced stage, stocks, props and hazards allowed, respawn delay, round start, fight start, tick, KO, time-up, the end check, the HUD card value and progress, extra HUD drawing, and cleanup.
  - Free-for-all, Teams and Chaos use the base class.
- **Stage base class.** It provides slip and mud zones, water rects (`in_water`, `water_surface_y`), bounce pads (`bounce_at`, `add_bounce`), an `external_force` hook (wind, twister, UFO beam) and moving platforms via AnimatableBody2D.
- **Saving.**
  - Settings, the last rules, picks (with hats) and Barn Records are saved as versioned JSON in `user://saves/slot_00.json`.
  - That code is copied from the library's `godot-save-versioned-json` card (stamped in `src/core/save_game.gd`).
  - The announcer queue follows the `godot-ui-toast-queue` card's pattern.
- **Physics layers:** 1 World, 2 Platform (one-way), 3 Fighter, 4 Prop, 5 Hazard.
- **Test harness,** driven by user args after `--` (see the README):
  - `--autotest=sim` plays CPU matches and prints stats.
  - `--autotest=screen` screenshots a menu.
  - `--autotest=flow --keys=...` drives the real menus with simulated key presses.
  - `tools/sim_batch.py` runs many sims in parallel.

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
| 2026-09-29 | Git repo with LFS for png/wav/ogg/ttf; v0.5.0 on `main`, the expansion on `big-update` | No version control |
| 2026-09-29 | Joel asked for bigger and dumber, not more competitive: six more animals, three party modes, ten props, four farms, hats | |
| 2026-09-29 | Signature abilities (honk, spit, burrow, tongue, puff, zoomies) live on the heavy button, so the four-button rule holds | A separate special button |
| 2026-09-29 | Knockback divides by weight^0.65 | Dividing by weight, which made the chicken and bunny unplayable and the cow dominant |
| 2026-09-29 | Modes as ModeRules subclasses with hooks | `if mode == ...` branches in Match |
| 2026-09-29 | Hats as per-frame anchored overlays, not baked into sheets | Baking 18 hats x 12 animals x 5 skins |
| 2026-09-29 | Shader palette swaps by exact colour, 24 slots, modulate via a varying | Near-colour matching with 16 slots, and `c * COLOR`, which squared colours |

## Not built, or next

- **Playtest.** A human playtest on a couch with real gamepads. This is April's V0.1 gate, still unpassed, and it is the most important next step.
- **Audio.** A listening pass on all audio, with per-sound volume trims.
- **Balance.** A human-informed balance pass; the CPU numbers only go so far. CPU cats and frogs self-KO the most (21% and 16% of their falls), which probably means zoomies and tongue recovery need better CPU judgment rather than a nerf.
- **Store assets.** A trailer, capsule art and a Steam page. Two clips are a start:
  - `Q:\PFS-Media\captures\barnyard-baash\2026-09-28-gameplay\` (v0.5, Barnyard);
  - `2026-09-29-gameplay\clip_fair.mp4` (v0.9, County Fair, the new animals in hats, 43 s).
- **Input.** Controller glyphs for PlayStation and Switch pads (the prompts show Xbox letters), and remappable keys.
- **Out of scope:** online play, unlocks and replays.
