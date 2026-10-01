# Barnyard Baash: design

This describes the game as built on 2026-09-29 (v0.14.0, "Front Yard", branch `big-update`). The numbers are copied from the code; if they ever disagree, the code wins.

Every number that decides feel lives in these places:
- `src/fighter/animals.gd`
- the constants at the top of `src/fighter/fighter.gd`
- `src/props/prop.gd`
- `src/match/match.gd`, the `mode_*.gd` files next to it, and `src/match/happenings.gd`
- `src/autoload/game.gd`

The May design, reconstructed from the lost plan file, is kept at `archive/prototype-2026-05/design-2026-05.md`.

## The game

It's two to four people on one couch, plus CPUs to fill the barn. Everyone is a dumb barnyard animal in a dumb hat.

A match is a series of short rounds on rotating farms, and the first to win N rounds takes the match. By default it is one life each and first to five: Stick Fight pacing, not Smash. The mode decides what a round is:
- last animal standing;
- holding the golden egg the longest;
- scoring goals;
- not holding the hot egg when it goes off.

The loop is Duck Game / Stick Fight / ROUNDS, not Smash:
- Every round is a new farm (14 of them, rotated without repeats).
- Most rounds roll a round modifier (moon gravity, butter floors, one-hit wonders...). About a third are CLASSIC, and round 1 always is.
- Rounds are one life and 20 to 30 seconds, with about 7 seconds of downtime in between.
- After each round the losers pick a **perk card**, ROUNDS style. Perks stack for the rest of the match, so the pack catches up to whoever is winning.
- Knocked-out animals come back as **revenge ghosts** for the rest of the round, so nobody sits out a 1-life round.
- **Farm weapons** (slingshot, corn cannon, leaf blower, cream pie) fall with the junk, Duck Game style.

There are four buttons. The comedy comes from:
- physics and farm junk;
- animal abilities that are mostly bad ideas;
- the farm fighting back;
- **Barnyard Happenings**: every twenty-odd seconds something happens to everyone at once (FARMER'S COMING! FREEZE!);
- MC Hayseed yelling about all of it.

## Pillars

1. **The barn fights back.** Every farm has a hazard that ignores sides, and throwable junk keeps falling in.
2. **Every animal is a specific kind of dumb.** Each kit reads as a personality within one round, mostly through its heavy button: the goose honks, the llama spits, the bunny burrows, the frog licks, the turkey inflates, the cat gets the zoomies.
3. **Stupid clean.** Slapstick, never cruel. MC Hayseed never punches down.
4. **The handshake is louder than the punch.** Team slaps, catches, grabbing dizzy friends, stealing: social moments over execution.
5. **Party over competition.** Modes, junk and hazards shuffle the outcome on purpose. Losing should be funny. There are no upgrades or power unlocks; cosmetics (skins, hats) change nothing.
6. **Something is always about to happen.** A round never settles into a duel: a Happening, a hazard or falling junk interrupts it every few seconds, and every interruption gets a warning beat so it is funny, not unfair.

## Hard constraints (unchanged since April)

- **Four buttons, the same for every animal:** jump, grab/throw, light, heavy. There is no fifth input.
- **Not a fighting game.**
  - There are no combos, shields, parries, dodges or motion inputs, and hitstun stays short.
  - Signature abilities live on the existing heavy button (see the decision log).
- **Couch first, online too.** Local couch play is the core. Since 2026-09-30, online play joins it (see Online below and the decision log): the same barn, with remote friends in the stalls.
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
- **Catch.** Pressing grab within 0.2 s before a thrown prop hits you catches it (0.4 s for the dog).
- **Spiky.** Trying to pick up a dizzy or sleeping hedgehog pricks the grabber instead (kb 230).
- **Steal.** The goose's grab takes the prop out of another animal's hands. The raccoon's heavy does it with a swipe: the prop ends up in his paws and the victim only takes half the knockback.
- **Team slap.** Two different attackers hitting the same target within 0.3 s multiply that hit by 1.4 and trigger a callout.
- **Statuses.**
  - **Slimed** (llama spit, 2.4 s scaled by spit size): you slide and drip.
  - **Confused** (rubber chicken, 2.6 s): left and right are swapped, and question marks spin over your head.
  - **Burrowed** (bunny): you can't be hit.
  - **Puffed** (turkey, 2.5 to 4 s, then 5.5 s cooldown): 1.7x size and 1.25x weight, and anyone who touches you bounces off (kb 285, once per 0.6 s each).
  - **Asleep** (sheep lullaby, 1.5 to 2.4 s):
    - It works like dizzy: you can't act, mashing wakes you sooner, and anyone can pick you up and throw you.
    - The next hit wakes you with 1.3x knockback (RUDE AWAKENING).
    - You can't be put back to sleep for 3 s.
  - **Stinky** (inside a skunk cloud, lingers 1.4 s): 0.7x run speed, rattle climbs 0.9 a second, and you cough. The skunk takes KO credit.
  - **Playing dead** (possum): hits from an animal within 64 px trigger SURPRISE, which launches the attacker (kb 460). An animal that stands on her for 0.45 s triggers it too. Junk bounces off, and she sheds rattle while lying there.
  - **Planted** (donkey): armored. Every hit absorbed adds 55 to the buck, up to 3 hits.
  - **Slipping** (fox, during the slip dash): can't be hit by anything and see-through, with afterimages.
  - **Crowned** (King of the Hay): 0.85x knockback taken for the rest of the round.
  - A KO clears every status except the crown, which lasts the round.
- **Hats** fly off on launches above 520 px/s and tumble away. You get your hat back when you respawn.
- **Hitstop** runs from 0.035 s (light) to 0.13 s (heaviest).
  - It's implemented as `Engine.time_scale = 0.03` against the real clock.
  - It must not be 0: physics divides by the step, and moving platforms turned fighters into NaN.
- **KO.**
  - A KO happens outside the blast zone: 64 px past the sides, 150 above, or 40 below the screen.
  - Credit goes to the last attacker within 5 s. Otherwise it counts as a self-KO or a hazard KO.
  - Respawn comes after 1.3 s. You hover invulnerable for up to 1.5 s, then blink for 1.6 s.

## The animals

The animals were added in four batches:
- The first six came from the May prototype.
- The second six were added on 2026-09-29 (v0.9).
- The third six were added later the same day (v0.10).
- The fox and the raccoon were added at the end of that day (v0.14), for an even 20 and a clean 4x5 select grid.

Each animal has five skins (palette swaps, some patterned: spots, stripes, tuxedo, poison dart, dalmatian, zonkey), a scarf in the player or team colour, and any hat. Every animal also has a `sleep` animation for the lullaby.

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

| | Sheep "Woolbert" | Skunk "Stanley" | Possum "Ophelia" | Dog "Biscuit" | Donkey "Doug" | Hedgehog "Prickles" |
|---|---|---|---|---|---|---|
| Personality | Sleepy, secretly ruthless | Polite, lethal to stand near | Drama queen | Good boy, bad ideas | Will not move | A bowling ball with opinions |
| Hurtbox (px) | 20x17 | 19x13 | 21x14 | 18x15 | 21x19 | 14x11 |
| Weight | 1.18 | 0.95 | 0.90 | 1.08 | 1.15 | 0.74 |
| Run speed | 104 | 116 | 114 | 126 | 104 | 120 |
| Jump speed / air jumps | 296 / 1 | 300 / 1 | 300 / 1 | 306 / 1 | 300 / 1 | 318 / 1 |
| Light (kb) | 215 | 180 | 185 | 220 | 200 | 175 |
| Heavy | Lullaby: everyone within 64 px (90 charged) falls asleep for 1.5 to 2.4 s; 3.0 s cooldown | Stink bomb: a puff (kb 170) and a green cloud (30 to 46 px, 4 to 5.5 s); 3 s cooldown | Hold to play dead (up to 2.2 s); poked = SURPRISE (kb 460); 2.5 s cooldown after a surprise | Dig for 0.4 to 0.7 s (dirt kicks behind, kb 150), then a random prop comes up in the dog's mouth, ready to throw (or pops out if its mouth is full); charged digs find rarer junk (bowling ball, firework, air horn, hot egg, slingshot, corn cannon, lasso; plain digs can turn up a rake); at most 2 dug props alive | Hold to plant: armored for up to 1.3 s, then a double buck both ways (kb 400 + 55 per hit absorbed, up to 3) | Hold to roll: a spiky ball at 340 px/s for up to 1.6 s (at least 0.25 s); let go to uncurl. Bounces off walls, happily rolls off ledges, jump to hop (kb 400) |
| Air heavy | Wool cloud: a puff (kb 245), then float down slowly for 1.6 s (once per jump) | Fart jet: rockets up, leaves a small cloud, spikes anyone below (kb 280) | Dead drop: stiff as a plank, spikes (kb 380) | Fetch dive: catches any junk it touches, else spikes (kb 440) | Bucking bronco: kicks front and back (kb 420) | Spike bomb: drops, bounces off whoever it hits (kb 380) |
| Passive | Thrown junk hits 25% softer | Immune to stink | Throws junk 1.2x harder | Catch window 0.4 s | 12% less knockback while standing still | Spiky: grabbing it hurts |

| | Fox "Roxy" | Raccoon "Ringo" |
|---|---|---|
| Personality | Sly henhouse raider | Masked bandit; your stuff is his stuff |
| Hurtbox (px) | 16x14 | 18x14 |
| Weight | 0.84 | 1.00 |
| Run speed | 134 | 114 |
| Jump speed / air jumps | 312 / 1 | 300 / 1 + wall jump |
| Light (kb) | nip 170 | paw swat 185 |
| Heavy | Slip: an untouchable dash at 380 px/s for 0.2 s (0.32 s charged). It stops the moment she has passed through an animal at her height, or at a wall or ledge, then a back kick on the way out (kb 430 at 38 degrees, back toward where she came from). An animal facing away takes a SNEAK ATTACK (1.2x). 0.6 s cooldown | Snatch: a lunging swipe (kb 400). If the victim holds anything, the raccoon takes it (it lands in his paws, ready to use or throw) and the victim only gets a shove (half knockback). Loose or flying junk in reach is snatched too. An empty-handed victim just gets swiped |
| Air heavy | Air slip: the same dash and back kick in the air (0.22 s, once per jump); doubles as a sideways recovery | Air snatch: a downward swipe that steals the same way (kb 360) |
| Passive | Light-footed: steps right over banana peels and armed rakes | Climbs walls (wall cling and wall jump) |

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
| Banana peel | 120 | Lands as a trap; the next animal to run over it slips and flips (except the fox) |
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

Fourteen farms plus the Barn Ball pitch. The first eight carry a signature hazard. The six added in v0.11 are built more like Duck Game / Stick Fight maps: the layout is the point, with one light twist each.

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
| The Chicken Coop | Tight plank floor, two nesting-box ledges, four stacked perches; close quarters | Every 6-9 s a hen in a nesting box lays an egg into the fight (at most 4 eggs out) |
| The Silo | Inside a silo: a grain pile between two deadly pits, eight catwalk ledges up the walls; a vertical map | Every 12-16 s one of three roof hatches clanks open (1.2 s warning) and pours grain for 2.6 s. The column shoves anyone under it downward, and the ledges it hits go slippery for 7 s. |
| The Orchard | Two grassy banks around a deadly ditch, two apple trees whose branches are ledges, a plank hung on ropes | A beehive swings over the ditch. Two hits drop it, and it bursts into a swarm that chases everyone except whoever hit it. It grows back after 16 s. |
| The Hay Wagon | A moving wagon bed with two hay bales and three boards; the road is not ground, so fall off and you are left behind; the roadside scrolls past | Every 6.5-9.5 s (1.3 s warning, "DUCK!" or "JUMP!") a low branch sweeps across the top board, or a signpost sweeps across the bed and bales (kb 430). Stay low for branches; jump signs. |
| The Frozen Pond | A pond frozen solid, snowbanks at the ends, two icy ledges and three wooden ones; snow falling | The ice and the icy ledges are slippery for all but the goat. Every 9-13 s, 2 or 3 icicles glint at the top for a second, then drop (kb 360); one is aimed at an animal. |
| The Pumpkin Patch | Night field under a harvest moon, two giant pumpkins to stand on, the scarecrow's crossbar, two fence ledges | Every 10-14 s (1.2 s "CAW!" warning) a line of five crows swoops across, along the ground (jump) or across the high ledges (get down), with kb 260 each |
| The Pitch | A flat field with a goal at each end | Barn Ball only; no hazard |

## Modes and rules

- **Free-for-all.** Last animal standing.
- **Party Mix.** Every round picks one of Free-for-all, Barnyard Chaos, Golden Egg, Hot Potato or Mud Wallow, never the same twice in a row. The mode banner and MC Hayseed's intro play every round.
- **Teams.** Red Barn vs Blue Barn. Your own attacks never hit teammates, but thrown junk and hazards do.
- **Barnyard Chaos.** Free-for-all where every round rolls a modifier, and the Happenings come at the Lots rate.

**Round modifiers** (House Rule "ROUND MODIFIERS", default Some):
- They apply in every mode.
- On Some, round 1 is always CLASSIC and later rounds are classic 35% of the time.
- On Every round (and in Chaos) every round rolls one.
- A modifier never repeats back to back, and junk modifiers are skipped in modes without junk (Barn Ball). A mode can veto modifiers that break it (`ModeRules.allow_modifier`): Mud Wallow vetoes Bouncy Floors, because nobody can stand still in a puddle made of trampoline.
- The round intro shows the farm, then the party mode when it changes, then the modifier card (or CLASSIC ROUND) with its own sting.

The 15 modifiers:
  - Moon Pasture: gravity 0.55.
  - Butter Floors: every floor is slippery.
  - Heavy Hitters: knockback 1.4x.
  - One-Hit Wonders: knockback 2.1x.
  - Egg Rain.
  - Tiny Tussle: size 0.72, lighter.
  - Big Boys: size 1.3, heavier.
  - Prop Storm: junk every 1.4 s, 11 max.
  - Junk Fight: attacks shove at 0.35x, thrown junk hits 2x, junk every 1.2 s.
  - Mirror Match: everyone is the same animal.
  - Hyper Hooves: game speed 1.25x.
  - Reverse Day: controls swapped.
  - Bouncy Floors: every floor is a trampoline.
  - Balloon Party: only balloons fall.
  - Hot Egg Hunt: only hot eggs fall.
- **Golden Egg.** Keep-away with no lives and nobody ever out. Holding the golden egg scores a point a second, getting hit drops it, and the first to 20 wins the round.
- **Barn Ball.** Soccer on the Pitch, Red Barn vs Blue Barn. Hit, kick or bump the ball into the other goal. The first to 3 goals wins the round, and time-up goes to golden goal.
- **Hot Potato.** One life each. A ticking hot egg (9 to 15 s fuse) is stuck to someone, and landing any hit passes it on. When it goes off, whoever holds it is blasted out. Last one standing wins.
- **Mud Wallow** (v0.13). King of the hill with no lives and nobody ever out. A 60 px mud puddle sits on a flat stretch of floor; standing in it alone scores a point a second (pigs score 1.25x). Two or more rival animals in the mud stop the clock (CONTESTED!). Every 10 s the puddle slurps to a new spot at least 110 px away; its next spot shows a dashed outline and a countdown 2.2 s ahead, and hard CPUs head there early. First to 12 wins the round; at time-up the most points wins, and a tie is a draw. The Happening King of the Hay is skipped in this mode (two golden zones would be confusing).

**House Rules** (saved with the settings):

| Rule | Options | Default |
|---|---|---|
| Mode | the eight above | Free-for-all |
| Farm | random rotation without repeats, or fixed | random |
| Rounds to win | 1-9 | 5 |
| Lives per round | 1-5 | 1 |
| Round timer | off / 60 / 90 / 120 | 60 |
| Farm junk | off / some / lots / chaos | |
| Hazards | on / off | on |
| Round modifiers | off / some / every round | some |
| Perk cards | off / losers pick | losers pick |
| Revenge ghosts | on / off | on |
| Animal Shuffle | on / off: from round 2 on, everyone gets a different random animal each round (and a random skin); the lobby picks come back after the match | off |
| Party events (Barnyard Happenings) | off / some / lots | some |
| CPU skill | easy / normal / hard | |

Saves from before v0.10 that still hold the old untouched defaults (3 rounds, 2 lives) move to 5 rounds and 1 life once. Any other saved choice is kept.

## Perk cards (ROUNDS style)

`src/core/perks.gd` holds the deck. `src/ui/perk_picker.gd` runs the pick between rounds.

**Who picks.** After every round that doesn't end the match, everyone who didn't win picks at the same time: all the non-winners in free-for-all, the losing team in Teams and Barn Ball, and everybody on a draw.

**How picking works.**
- Each picker gets 3 different cards and uses their own controller (up/down/left/right, then confirm). The round winner's row reads WON THE ROUND.
- CPUs pick at random after a 0.6 to 1.6 s think. After 10 s everyone left gets their highlighted card, and play resumes 0.9 s after the last pick.

**Stacking.**
- Perks last the rest of the match and show as small icons above each player card, and on the results podium.
- Beefcake stacks. Every other card is offered once. Second Wind stacked too in the first test, but it stretched rounds from 27 s to 34 s on average, so it became one-time.
- Big Bones and Shrimpy exclude each other.

House Rule "PERK CARDS": Off / Losers pick (default).

| Card | Effect |
|---|---|
| Big Bones | size 1.2x, weight 1.25x |
| Shrimpy | size 0.82x, run 1.12x, weight 0.92x |
| Springy Hooves | jumps 1.15x, one extra air jump |
| Beefcake | your attacks launch 1.2x (stacks) |
| Second Wind | +1 life every round in modes with lives |
| Hard Hat | the first heavy or big (300+) hit each life does nothing ("CLONK!") |
| Glider | hold jump to glide (like the chicken) |
| Quarterback | throws 1.35x, catch window doubled |
| Gassy | getting hit releases a small stink cloud (1.5 s cooldown) |
| Porcupine | an animal that hits you from within 44 px gets poked back (kb 200) |
| Chill Pill | rattle builds at half speed |
| Egg Layer | lays an egg every 7 s (at most 2 of yours out) |
| Speed Demon | run 1.2x |
| Unbothered | immune to slime, stink, confusion (and Reverse Day) and the lullaby |
| Heavy Lander | landing faster than 300 px/s makes a small shockwave (kb 220) |
| Jetpack Hooves | hold jump in the air to hover (0.7 s of fuel per airtime) |
| Junk Magnet | loose junk within 130 px drifts toward you |
| Last Laugh | when knocked out, you explode where you left the screen (kb 420, 60 px) |
| Lucky Clover | 1 in 5 hits (not hazards) misses you: "LUCKY!" |
| Glass Cannon (cursed) | your attacks 1.4x, knockback you take 1.3x |
| Bulldozer (cursed) | running into animals shoves them (kb 180, once per 0.6 s each), but you slide to a stop (friction 0.45x) |

Cursed cards have a purple header, a description that starts with CURSED, and their own sting.

## Front end (v0.14)

Duck Game and Ultimate Chicken Horse make choosing and waiting part of the game: the lobby is a room you play in, joining is a physical entrance, choices happen at stations, and you ready up by standing somewhere. Research notes: the Duck Game lobby puts each player in a room with a join door and readies you by walking into a beam; UCH picks characters and cycles modes by walking to things and bonking roof buttons, and votes by standing on a platform.

`src/lobby/front_end.gd` (`FrontEnd extends Match`) runs both rooms on the real fighter physics with `ModeLobby` (nobody is ever out, falls respawn, nothing is scored, no modifiers or Happenings). Stations are rectangles on the stage; UP uses the one you stand at, and a panel locks the animal's input (`Fighter.input_lock`) while it keeps falling and can still be bonked.

- **The yard (title).** Any button joins (up to four) and drops your animal in; the logo hops. Doors: barn = PLAY, notice board = HOW TO PLAY, shed = SETTINGS, trophy = RECORDS, gate = QUIT (UP twice). The backdrop is the Barnyard's, ungraded. Idle for 28 s with nobody joined starts the CPU demo.
- **The barn (lobby).** A cross-section: four stalls on the ground floor, the hay wagon in the middle in front of big open back doors, a loft above.
  - Stalls: JUMP on a new device bangs your stall door open and you tumble out. Each stall has a nameplate with a red/green ready lamp, a dresser mirror (UP: the wardrobe panel for animal, look, hat and, in team modes, team; HEAVY spins a random animal; JUMP on the animal, look or hat row opens a 4-wide grid of heads that tries each pick on live, JUMP keeps, BACK undoes), a plank step up to the loft (76 px is more than a cow's double jump), and a +CPU plaque. Jumping into +CPU (or hitting it) adds a CPU in that stall; only a hit on -CPU sends it home, so hopping around under it can't remove one by accident.
  - Headbutt signs hang from the rafters: MODE, FARM and FIRST TO. Jump into one from below or hit it to cycle it. Golden Egg and Barn Ball drop a preview toy into the barn.
  - The chalkboard opens every House Rule in one panel (one player at a time).
  - A scarecrow training dummy wobbles, counts combos and shows the hit's power.
  - Ready = standing in the wagon. When every human is in (with at least two animals, and two teams in team modes) a 3 s countdown runs; HEAVY starts at once, hopping out cancels. The horse steps into the doorway to hitch up.
  - CPUs use `LobbyBrain`: they pootle around their stalls, never pick fights, and follow the humans into the wagon.
  - START leaves; with nobody left, START or GRAB returns to the yard.

## Online (v0.16, 2026-09-30)

Joel: "we need peer to peer connection so that people can play together or someone can open a server or something that runs on their machine so people can play together and they can squad up." He chose direct IP first with Steam later, and couch and online players mixed in one barn.

- **Model: host-authoritative.** The host runs the only simulation, exactly as in couch play. Lockstep and rollback were rejected: Godot physics (RigidBody2D props), the global RNG and wall-clock hitstop make two machines drift apart. Streaming the host's frames was rejected on bandwidth (17 to 51 KB per frame, 4 to 12 Mbit/s per friend).
- **Remote players are devices.** A client sends every local controller's state each physics tick; on the host each becomes a device `r<peer>:<device>` that `Controls` lists, reads and labels ("ONLINE 1") like a local pad. Joining a stall, the wardrobe, matches, perks and pause all work for friends with no special cases. Taps shorter than a packet are latched until a physics tick reads them; a remote controller's first press counts.
- **Clients mirror.** A client follows the host's screens with its own simulation switched off (`Net.mirroring()`):
  - reliable: the screen, each round's setup (farm, modifier, mode) and the shared `Game` state when it changes (match stats only with screen changes and rounds);
  - 60 snapshots a second, unreliable, shown 70 ms in the past and blended between; each screen's `net_pack()` / `net_apply()` (match, barn and yard, results). Fighters (about 75 bytes) and props (about 20) are packed bytes of what is rendered, not their logic state, with small ids and table indexes instead of names. A busy 2-player match measured 580 bytes per snapshot on average, 700 at most (one UDP packet), about 35 KB/s per friend;
  - every sound, effect, shake, HUD banner and announcer line passes `Net.cos()` at its API: the host records it, a mirroring client plays only replayed calls (so nothing its switched-off game would do plays twice). Hitstop reaches clients as the snapshot's time scale.
  - Stages, Happenings, modes and other world entities mirror through the same hooks (`net_pack` / `net_apply`, and `net_kind` / `net_puppet_setup` for entities spawned at runtime).
- **Barn codes (WebRTC):** for the browser build and for friends across the internet without router settings. A matchmaker (`tools/signal`, a Cloudflare Worker with one hibernating Durable Object) hands out 5-digit codes and passes offers, answers and ICE candidates; then players connect peer to peer, or through Cloudflare TURN when the secrets are set. Godot 4.6's WebRTCMultiplayerPeer turns out to make its "unreliable" channels reliable (measured: no lifetime or retransmit limit on any of them), so inputs and snapshots travel on our own negotiated data channel (unordered, no retransmits); inputs carry a sequence number and snapshots are re-sorted on arrival. Desktop needs the webrtc-native plugin (`addons/webrtc_native`); browsers have WebRTC built in. Private web playtests: an itch.io page set to Restricted with a password (`tools/web_push.sh`).
- **Transport (by address):** ENet over UDP, port 24680, range-coder compression. The host asks the router to forward the port over UPnP (two-hour lease, removed on leaving) and shows the home-network address and, if the router agrees, the public one. Otherwise friends outside the house need a port forward or a VPN like Tailscale.
- **Flow:** the yard's silo is the ONLINE door: host a barn or join by address. Friends land on the host's current screen, join a stall with JUMP like anyone, and wait on "THE HOST IS IN THE MENUS" when the host is in a screen that isn't shared. Clients hold START to leave; a friend's pause menu offers LEAVE GAME instead of restart or quit. A friend who drops mid-match is taken over by a CPU. Friends can't use the host's quit, settings, records, How to Play or online doors, and the results menu follows the host's own controllers.
- **Testing:** `tools/net_pair.sh` runs a host and a client side by side (`--net=host`, `--net=join:IP`, plus `--rounds_to_win`, `--stocks`, `--time_limit`, `--mode`, `--events`... overrides).
- **Next:** Steam lobbies and invites with Valve's relay (GodotSteam) once the game has a Steam app; client-side prediction of a friend's own animal if the round trip feels sluggish; a ping shown per player.

## Farm weapons

Weapons are held at hand height, pointing the way you face. LIGHT uses them; they are thrown like any junk when empty, or by pressing HEAVY or GRAB. Stage.pick_prop_kind swaps 16% of drops for a weapon (weights: slingshot 3, cream pie 3, leaf blower 2, corn cannon 2, lasso 2, rake 2). The dog's dig tables include them too.

| Weapon | Use | Numbers |
|---|---|---|
| Slingshot | LIGHT fires a pebble; hold up to lob, down in the air to shoot down | 6 shots, pebble kb 240 (junk hit), 520 px/s |
| Corn Cannon | LIGHT fires an arcing cob that bursts into popcorn | 2 shots, blast radius 34 px, kb 380, recoil |
| Leaf Blower | hold LIGHT: a 68x36 wind cone shoves animals (1500 px/s^2 scaled by weight) and junk; recoil | 3 s of gas, then "OUT OF GAS!" and it is thrown away |
| Cream Pie | throw it | kb 150; the victim is PIED: a cream splat on the face and 2.6 s confused (not if Unbothered) |
| Lasso (v0.13) | LIGHT throws the loop (hold up to throw it high, down in the air to throw it low); the first animal it touches is YOINKED back toward and past the thrower | 3 throws, reach 150 px at 520 px/s, yoink kb 390 (a heavy hit, so it rattles); one loop out at a time |
| Rake (v0.13) | not held as a weapon: throw it like junk (kb 360). A rake lying still arms itself tines up, and anyone who steps on the tines gets the handle in the face, the thrower included (the fox tiptoes over it) | kb 360 up and away, rattle 2; the rake flips, lands and re-arms, twice, then fades. It only triggers during the fight, not the round intro |

## Revenge ghosts

- When an animal is eliminated from a round, it becomes a RevengeGhost (`src/match/ghost.gd`). This is a see-through copy of its animal with a halo, floating in the band y 24 to 96.
- LIGHT or GRAB drops an egg (a thrown egg credited to the ghost, every 3.2 s). HEAVY yells BOO: a 56 px shove (kb 150) every 5 s.
- Ghosts can't be hit, and they vanish when the round ends. A knockout by a ghost's egg triggers MC Hayseed's REVENGE line.
- CPU ghosts drift over the living animal with the most round wins and drop eggs.
- The House Rule is "REVENGE GHOSTS: On / Off" (default On).

**Round flow.**
- The countdown runs 3-2-1-BAASH in 2.35 s.
- The round-over beat lasts 2.1 s.
- The scoreboard lasts 2.8 s, and can be skipped after 0.7 s.

**Sudden death** starts when the timer runs out. Knockback goes to 1.5x, junk drops every 1.8 s, and everyone's rattle is set to half. Since v0.13 it escalates: every 8 s knockback rises another 15% ("HARDER! +15%", up to five steps, about 3x in total), because the v0.12 batch had sudden deaths lasting over 90 s. Golden Egg, Barn Ball and Mud Wallow use their own tie-breaks instead.

**Tips.** Between rounds a one-line tip is dealt from a shuffled deck of 34 (`src/core/tips.gd`): under the scoreboard, or inside the round winner's row of the perk picker (the winner has nothing to pick, so the space is free).

**Results** shows a podium ordered by round wins, then KO difference. It also hands out up to three awards: Heavy Hitter, Gravity's Favorite, Quarterback, Space Program, Seeing Stars, Butter Hooves, Best Friends, Forklift, Junk Dealer. The winners dance.

**Barn Records** keeps lifetime totals in the save:
- matches, rounds, falls, self-KOs and goals;
- plays and wins per animal (humans only);
- the biggest hit.

Only matches with at least one human count, and autotest runs never write it.

**Attract mode.** If the title screen is left alone for 28 s, four CPUs play a random match with a "DEMO - PRESS ANY BUTTON" banner. Any button returns to the title.

**The winning moment.** When a knockout (or goal, or egg) decides the match:
- The camera zooms to 2x (1.5x when they are far apart) on the midpoint of the knockout and the winner, clamped so the view stays inside the stage.
- Time runs at 0.2x for 1.45 s, then the camera eases back.
- MC Hayseed yells "THAT'S THE GAAAAME!".

## Barnyard Happenings

`src/match/happenings.gd` runs one mid-round event at a time on a timer. Every event has a warn beat (a banner, a sound, a line from MC Hayseed) before it goes live.

| Setting | First event | Then every |
|---|---|---|
| Some (default) | 12 to 18 s | 20 to 28 s |
| Lots, or Some in Barnyard Chaos | 7 to 10 s | 11 to 16 s |

Every farm uses the global pool plus its own extras. The farmer and each farm's extras are weighted double, and an event never repeats back to back.

| Happening | Where | Warn | What happens |
|---|---|---|---|
| FARMER'S COMING! | everywhere | 1.8 s: footsteps, and the farmer rises from behind the farm | "FREEZE!" for 2.6 s. After a 0.45 s grace, anyone moving (above 45 px/s sideways, or jumping) is spotted. A giant plaid arm reaches down, bags them and hauls them off the top: a KO. He only has two hands (2 catches per freeze). Knocking someone else into motion is the trick. |
| Barn Shuffle | everywhere | 1.3 s | Every animal swaps places with another (a rotation, so nobody stays put), with a short invulnerability. |
| Dinner Time | everywhere | 1.0 s: the bell rings | For 3.2 s everyone and all loose junk is pulled toward the bell: one big pile-up. |
| King of the Hay | everywhere except the pitch | 1.2 s | A golden hay mat appears on a platform, never on a trampoline or the bouncy castle. Whoever stands on it longest in 8 s (at least 1 s) gets the crown and +1 life, or just the crown in modes without lives. |
| Chicken Curse | everywhere | 1.2 s | Everyone (not already a chicken) becomes a chicken for 8 s, keeping their scarf and hat. |
| Lights Out | Hayloft, County Fair, Tornado Alley, Crop Circles, Chicken Coop, Silo, Frozen Pond, Pumpkin Patch | 0.9 s: flicker | 7 s of darkness except a stepped pool of light around each animal, with glowing eyes. |
| It's Raining Cows | Windmill Hill, Tornado Alley, Crop Circles, Silo, Orchard, Hay Wagon, Pumpkin Patch | 1.2 s: moo and a falling whistle | For 5 s a cow drops every 0.45 to 0.75 s, half of them aimed near an animal. A shadow grows for 0.9 s first, and the landing launches anyone under it (kb 480). |
| Flood | Barnyard, Pig Pen, Duck Pond, Orchard | 1.0 s | Water rises over the main floor for 8.5 s and everyone swims. |
| Chicken Stampede | Barnyard, Pig Pen, County Fair, Chicken Coop, Frozen Pond | 1.4 s: arrows | 16 chickens charge across the ground floor. Jump, or get bumped (kb 250) by each one. |

## MC Hayseed

MC Hayseed is a barn mouse in a backwards cap, shades and a gold chain with a hay-bale pendant; he is the IP-clean nod to Biggie Cheese. `data/announcer.json` holds 308 lines in 105 categories:

- **Match flow:** match and round starts, mode intros and modifiers.
- **Knockouts:** first blood, KO, star KO, self-KO, hazard KO, double and multi KO, last life.
- **Moves and junk:** dizzy, grab, catch, team slap, steal, slime, confusion, sleep, rude awakenings, stink, the possum's surprise, digging, the donkey's buck, the fox's sneak attack, the raccoon's snatch, strikes, abductions and fireworks.
- **Barnyard Happenings:** every warning, FREEZE, each catch, all clear, and the hay crowning.
- **Farm events:** every hazard warning and the prize wheel.
- **Party modes:** golden egg pickups and near-wins, goals, hot egg passes and blasts.
- **Round and match endings:** sudden death, round win, draw, the final knockout, match win and idle hype.
- **Lobby:** a pick line per animal, joins and CPUs.

Lines queue by priority: big moments interrupt small ones, and small ones are dropped when he is busy. Each line types out at 38 characters a second with one vowel blip per syllable, pitched up for capital letters.

## CPUs

`src/fighter/ai_brain.gd` produces held-button input each tick from heuristics:

- **Targeting.** It prefers nearer, dizzier and more rattled animals, and humans.
- **Recovery.**
  - It recovers whenever it is not above ground, and rolls once per recovery whether to flub it (easy 28%, normal 7%, hard 0%).
  - Frogs grapple back with the tongue.
- **Hazards.** It avoids tractors and hoses, runs from the twister, and runs out from under the UFO when it is the target.
- **Happenings.**
  - On normal and hard it stops fighting 0.7 s before FREEZE. At every level it holds still once its reaction time passes. Per freeze it panics and keeps moving 30% (easy), 10% (normal) or 3% (hard) of the time.
  - It runs out from under cow shadows and jumps stampedes.
  - It heads for the golden hay (40%, 70% or 90% of the time) and fights on it.
- **Grabs and props.** It grabs dizzy and sleeping animals and carries them to the nearest edge. It fetches and throws props, and blasts the air horn at close range. It fires the slingshot and corn cannon from up to 220 px, throws the lasso from up to 130 px, and holds LIGHT with the leaf blower. Easy and normal CPUs walk straight onto armed rakes; hard CPUs hop over them.
- **Navigation.** It climbs and drops between platforms, refuses bottomless drops, and jumps gaps. Water is handled by the recovery logic, not deliberate swimming.
- **Attacks.** It attacks from each animal's real light-hitbox reach.
- **Signature moves.** Each animal has its own rule for when to use its heavy:
  - The goose honks at close groups.
  - The llama spits at range.
  - The bunny burrows toward a target and pops under it.
  - The frog licks props and animals.
  - The turkey puffs when crowded.
  - The cat zooms along floors with targets on them.
  - The sheep sings when someone is within reach.
  - The skunk sprays at short range.
  - The possum plays dead when someone walks up.
  - The dog digs when its mouth is empty and the target is a few steps away, then throws what it found.
  - The donkey plants when someone is attacking it.
  - The hedgehog rolls at targets on the same floor and lets go before a ledge (mostly).
  - The fox slips through targets on the same floor when there is ground beyond them, more often when she is nearer the edge than the target (so the kick sends it outward).
  - The raccoon goes after whoever holds junk and swipes it at close range.
  - The sheep floats and the skunk fart-jets as recoveries; the fox air-slips sideways once its air jump is spent.
- **Modes.**
  - In Golden Egg it chases the egg or the holder, and flees while holding it.
  - In Barn Ball it lines up behind the ball toward the enemy goal.
  - In Hot Potato it passes the egg by chasing when holding and flees otherwise.
  - In Mud Wallow it goes for each new puddle (55%, 80% or 95% of the time, rolled per puddle), shoves any rival standing in it, and holds the middle once it is in. Hard CPUs start walking to the next puddle as soon as its outline appears.

Easy, normal and hard differ in reaction time (0.34, 0.2, 0.09 s), attack cooldown, prop use, recovery and mashing.

## Balance, as measured

These are CPU-vs-CPU numbers at normal skill. The fair share in a 4-animal round is 25%, and batch noise is about ±6 points per animal.

Conditions (v0.11 to v0.13, 2026-09-29):
- 160 matches, 4 random animals from 18;
- free-for-all with default rules: 1 life, first to 5, a 60 s timer;
- round modifiers and Happenings on Some, perk cards on;
- all 14 farms at random.

| Round win rate | Cow | Ram | Horse | Chicken | Pig | Goat | Goose | Llama | Bunny | Frog | Turkey | Cat | Sheep | Skunk | Possum | Dog | Donkey | Hedgehog | Fox | Raccoon |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.11, with perk cards (seed 10200, 899 rounds) | 26% | 24% | 32% | 21% | 27% | 24% | 25% | 17% | 22% | 20% | 27% | 23% | 20% | 26% | 28% | 19% | 34% | 26% | | |
| v0.12, weapons and ghosts (seed 10300, 926 rounds) | 24% | 30% | 23% | 24% | 28% | 22% | 22% | 25% | 24% | 26% | 28% | 26% | 19% | 27% | 24% | 19% | 27% | 22% | | |
| v0.13, lasso, rake, dog/sheep buffs (seed 10300, 913 rounds) | 22% | 29% | 18% | 29% | 23% | 25% | 23% | 22% | 28% | 24% | 31% | 28% | 25% | 28% | 27% | 14% | 22% | 22% | | |
| v0.14, fox and raccoon added (64 matches, seed 1000, 395 rounds) | 32% | 34% | 21% | 27% | 27% | 23% | 29% | 19% | 26% | 30% | 25% | 24% | 19% | 34% | 24% | 13% | 31% | 18% | 26% | 21% |

- **Fox and raccoon (v0.14).** The 64-match batch is small (`tools/sim_batch.py` defaults: first to 3 per match, 300 s cap, 20 animals), so each animal appeared in only 30 to 124 rounds (fox 42, raccoon 81) and the noise is wider than ±6. Two targeted batches put each one in every match against three random animals (`--with fox` / `--with raccoon`, 40 matches, seed 10300, 300 s cap):
  - fox 21.5% of 237 appearances, 0.78 KOs per round, 12% of its falls self-KOs (the average is 9%);
  - raccoon 20.4% of 284 appearances, 0.67 KOs per round, 7% self-KOs.
  - Both sit inside the existing spread and within the noise of the 25% fair share, so neither was tuned. The raccoon came in near 21% in both batches and the fox at 26% and 21.5%; a human playtest should decide whether the snatch shove (half knockback) or the slip kick (kb 430) wants more.
  - In single sims the CPUs used the moves often: about 4 slips (4 landing a sneak kick) and 3 snatches (2 from an animal, 1 loose junk) per 120 s.

- **The dog is the outlier now.** It sat at 19% in v0.11 and v0.12, was buffed in v0.13 (light 220, fetch dive 440), and then scored 14% in the same seeded matchups, with the fewest KOs per round (69 in 152).
  - v0.14 tried two fixes, each measured with the dog against three random animals (42 matches, about 230 rounds, same seeds; noise about ±5 points):
    - the CPU digs only when the fight is far and no junk is near: 18.1% before, 19.4% after;
    - the dig's dirt kick became a real back-kick (kb 150 to 300, rattle 2): 16.4%, with KOs per round up from 0.54 to 0.61.
  - Both changes stay because they make sense, but neither moved the win rate outside the noise. The dog has no strong ground finisher and dies about as often as anyone; a human playtest should decide what it needs.
- **The donkey** swung the most in earlier batches (23% to 34%) and settled at 22 to 27% in v0.12 and v0.13.
- **The sheep buff worked:** 19% to 25%.
- **Perk cards lengthen rounds.** They make the losers tankier, so rounds average about 33 s against 27 s without them. Second Wind was made one-time after the first perk batch (34 s average) for this reason.
- **Average round length by farm (v0.13):** Barnyard 19 s, Windmill 19 s, Hayloft 22 s, Tornado 23 s, Silo 24 s, Hay Wagon 25 s, Chicken Coop 25 s, Crop Circles 26 s, Fair 27 s, Pig Pen 28 s, Orchard 28 s, Frozen Pond 31 s, Duck Pond 31 s, Pumpkin Patch 36 s. The Pumpkin Patch is the slowest farm in every batch. (v0.11: 24 s to 45 s.)
- **Escalating sudden death** (v0.13) cut the longest rounds: the longest in the batch fell from 157 s (v0.12, Pumpkin Patch) to 90 s.
- **History.**
  - In v0.10 (8 farms, no modifiers, no perks) the spread was 17% to 32%.
  - In v0.9 (12 animals, 2 lives, first to 3) it was 14% to 35%.
  - Before the weight^0.65 curve, the bunny won 5% of rounds and the cow 44%.
- **Self-KOs** are 9% of falls.

These numbers measure how well the CPU plays each animal as much as the animal itself. Human playtests should decide the next pass.

## Art and audio

- **Resolution and fonts.**
  - The game renders at 480x270 and stretches with integer scaling: a 1440x810 window by default, 1920x1080 fullscreen.
  - Filtering is nearest and transforms are pixel-snapped.
  - The two custom pixel fonts, `barnyard_small.ttf` (5x7) and `barnyard_big.ttf` (chunky caps), are built as TrueType so outlines and sizes work in Godot.
- **Animals.**
  - `tools/art/animals.py`, `animals_b.py`, `animals_c.py`, `animals_d.py` (sheep, skunk, possum), `animals_e.py` (dog, donkey, hedgehog) and `animals_f.py` (fox, raccoon) draw each animal from outlined, shaded body parts posed per frame.
  - Each animal has 46 to 51 frames: idle, run, jump, fall, hurt, tumble, dizzy, held, throw, dance, sleep, wall, and 3 to 5 frames per attack.
  - Special anims: burrow, puff, float (sheep), dead and surprise (possum), dig (dog), plant (donkey), ball (hedgehog). The fox's slip loops its two low dash frames and holds the back kick through the recovery; in engine she is drawn see-through with afterimages while untouchable. The raccoon's swipe reaches a paw out past its chin, then clutches the loot.
  - The fox and raccoon were drawn to the cleanup rules from the start, with four materials each (12 of the 22 skin slots) and one big identifying feature: the fox's tall dark-tipped ears, low white-tipped tail and dark stockings; the raccoon's bandit mask and ringed tail.
  - Cells are 48x40 with the feet at (24, 36). The sheet JSON stores each frame's head position and angle as the hat anchor.
  - Since v0.14 the animals follow the cleanup rules in `docs/art-process.md`: one closed ink outline around the silhouette (internal outlines become shadow shades), one light from above for the whole body, stray-pixel cleanup, eyes that read on every skin. `python tools/check_sprites.py` checks every sheet against the skin shader's exact-match rules.
- **Hats.** `tools/art/hats.py` draws 19 hats. A skin can name a hat (`skin_hats` in the animal's generator class, `hat` in the sheet json): picking that look puts the hat on a bare head and takes it off again when the look changes. At runtime a Sprite2D follows the per-frame anchor and flips with facing. A knocked-off hat tumbles away as an effect and returns on respawn.
- **Skins and scarf.**
  - Skins remap each material's base, highlight and shadow colours, and some add pattern colours (spots, stripes).
  - At runtime `src/fighter/fighter.gdshader` swaps up to 24 colours by exact match. It also draws the hit flash, the dim tint for spectators and a 1-px player-colour outline.
  - In a `canvas_item` fragment, `COLOR` already includes the texture colour. The shader therefore carries the node modulate through a varying from `vertex()`; multiplying by `COLOR` squared every colour and darkened every sprite before 2026-09-29.
- **Stages and other art.**
  - Stage backgrounds are 480x270 with Bayer-dithered skies and no outlines, so the playfield pops. At runtime `src/stage/bg_grade.gdshader` mutes them further (saturation 0.8, contrast 0.78, 8% haze).
  - Terrain uses an 8x8 tileset with outlines.
  - Props, the tractor, the catfish, the twister, the UFO, MC Hayseed's two-frame portrait, the logo and the window icon come from the same generator.
  - `tools/art/events.py` draws the Happenings art: the farmer (4 frames: squint, look left, look right, SPOTTED), his hand, the sack, the dinner bell, the hay crown and mat, a landing shadow and glowing eyes.
  - Falling cows and stampeding chickens reuse the animal sheets.
- **Audio.**
  - `tools/gen_audio.py` synthesizes everything: Karplus-Strong banjo, sawtooth fiddle, formant animal voices and noise percussion.
  - That gives 242 WAV effects and voices, with twenty animal voice sets.
  - `voices4.py` holds the fox and raccoon voices (a hoarse "wow-WOW" bark, a stuttering gekker and the vixen scream; a chitter into a purr, a "hrrr-EEK" and a snarling screech) and the fox's slip whoosh.
  - `voices3.py` and `sfx3.py` hold the v0.10 additions:
    - the six new voices;
    - the lullaby (an original tune);
    - snore, stink and fart;
    - the possum's surprise;
    - dig, buck and roll;
    - the farmer's steps, FREEZE sting, "HEY!" and sack;
    - the dinner bell, the cow whistle and the flood;
    - a looping stampede;
    - the final-KO boom.
  - There are 13 seamlessly looping OGG tracks at about -16 LUFS: title, lobby, one per farm, Barn Ball, results and sudden death.
  - A hard limiter on the master bus (ceiling -1 dB) keeps pile-ups from clipping.

## Architecture

- **Scenes.** `src/main.tscn` is the only scene file. `main.gd` swaps screens (title = the yard, lobby = the barn, match, results, records, settings, howto, and the old rules screen) behind a barn-door transition.
- **Autoloads:**
  - Events: the signal hub.
  - Game: settings, rules, player slots with animal/skin/hat, stats, records, the demo and saving.
  - Controls: input devices and rumble.
  - Audio: buses, pooled SFX, loops, music crossfade and the limiter.
  - Juice: hitstop, slow motion and shake.
  - Art: sprite sheets, hats, fonts, the theme and shader materials.
  - Announcer: MC Hayseed.
- **The match.**
  - Everything in a match is built in code. Match owns the Stage, Fighters, Props, projectiles (Spit, Tongue, EggBomb, Shockwave, BeeSwarm, StinkCloud), Happenings, FxLayer, HUD and PauseMenu.
  - **Happenings** is rebuilt every round. It adds a velocity push through `Match.event_force()` (the dinner bell). It can lock a fighter (`event_lock`: no physics or input, not hittable) while the farmer's hand holds it. It turns fighters into chickens with `Fighter.polymorph()` / `unpolymorph()`, which swaps the AnimalDef and rebuilds the visual. It darkens the stage with `darkness.gdshader`.
  - **Party Mix** swaps the ModeRules object at the start of each round. `Game.mode_id()` returns this round's mode, so chaos modifiers only roll on chaos rounds.
  - **Screen shake** is applied as the match camera's offset. Before 2026-09-29 it was computed but never applied.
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
  - `--autotest=sim` plays CPU matches and prints stats, the signature moves used per slot, and every Happening with its catches and crownings. `--event=ID` forces one Happening repeatedly.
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
| 2026-09-29 | Joel: "keep going, make it awesome", then "lean into Stick Fight / Duck Game... FARMERS COMING and you all have to freeze" | |
| 2026-09-29 | Six more animals, each built on one new mechanic (sleep, stink, counter, digging, armor-and-buck, pinball) | |
| 2026-09-29 | Barnyard Happenings: one global event system with per-farm pools and a warn beat | More chaos modifiers, which only change the rules at the start of a round |
| 2026-09-29 | Default rules: 1 life, first to 5; old untouched saves migrate once | 2 lives, first to 3 (Smash-like pacing) |
| 2026-09-29 | The farmer catches at most two animals per freeze | No cap, which let one freeze end a 1-life round outright (3 of 4 caught in a test) |
| 2026-09-29 | Party Mix mode | Chaos as the only rule-changing mode |
| 2026-09-29 | Final-KO slow-motion zoom, and screen shake wired to the camera | No match-point moment; shake computed but never applied |
| 2026-09-29 | Joel: "like duck game or stick fight... 10-15 different maps, and then like 10 different modifiers, and then a chance for no modifier... feels more like Rounds" | |
| 2026-09-29 | 14 farms; six new ones are layout-first maps with one light twist | Eight farms, each built around a big hazard |
| 2026-09-29 | Round modifiers on by default in every mode (35% classic, round 1 classic) | Modifiers only in Barnyard Chaos |
| 2026-09-29 | Modifier list: added One-Hit Wonders and Junk Fight; cut Stampede (hazards 2.2x) and Dizzy Days (rattle 2x) as invisible | 15 rules, two of which players could not see |
| 2026-09-29 | Faster round flow: 2.35 s countdown, 2.1 s round-over, 2.8 s scoreboard | 3.1 s, 2.6 s and 3.6 s |
| 2026-09-29 | Joel: "add the ROUNDS style perk cards for the loser/losing team" | |
| 2026-09-29 | Every non-winner picks at once, each on their own controller, 10 s clock | Only the last-place animal picks, which would leave most players with nothing to do between rounds |
| 2026-09-29 | Normal and hard CPUs compensate for flipped controls | CPUs sprinting off the edge on Reverse Day (rounds ended in about 3 s) |
| 2026-09-29 | Joel: "keep on building and keep going" | |
| 2026-09-29 | Revenge ghosts for eliminated players | Sitting out the rest of a 1-life round |
| 2026-09-29 | Usable farm weapons alongside the junk | Junk only, plus the air horn |
| 2026-09-29 | Cursed (double-edged) perk cards | All-upside perks |
| 2026-09-29 | v0.13: Mud Wallow, a king-of-the-hill mode with a moving puddle | A "King of the Hay" mode, dropped because the Happening of that name already exists |
| 2026-09-29 | Mud Wallow target 12 points, puddle moves every 10 s | 15 points every 11 s: in CPU sims only round 1s reached the target; the rest timed out |
| 2026-09-29 | Animal Shuffle house rule, off by default, round 1 keeps your pick | Shuffling round 1 too, which would make the lobby pick meaningless |
| 2026-09-29 | Lasso and rake as farm weapons (Duck Game's pull and trap roles) | |
| 2026-09-29 | Escalating sudden death | Flat 1.5x sudden death |
| 2026-09-29 | Joel: "just like Duck Game or Ultimate Chicken Horse, i want the main menu and selection before a match to be super super fun too" | |
| 2026-09-29 | Playable yard title and barn lobby built on Match (FrontEnd + ModeLobby) | A menu title and a four-panel character select |
| 2026-09-29 | Ready = everyone in the hay wagon, 3 s countdown, HEAVY to skip | A per-player READY button |
| 2026-09-29 | Wardrobe as a small panel at a mirror, not 18 animals on shelves to walk to | Walking to each animal (UCH style) would not fit 18 animals on a 480x270 screen |
| 2026-09-30 | Online play (Joel: "peer to peer connection so that people can play together or someone can open a server ... and they can squad up"). Host-authoritative: the host runs the only simulation; remote players' controllers arrive as extra input devices on the host; other machines mirror the host's screens from 30 Hz snapshots plus recorded sounds and effects. Direct IP (ENet) first, Steam lobbies and relay later (Joel). Couch and online players mix in one barn (Joel) | Local couch only (2026-04-28); deterministic lockstep or rollback (Godot physics, global RNG and time-scale hitstop make the simulation diverge between machines); streaming video frames (17 to 51 KB per frame, 4 to 12 Mbit/s per friend) |
| 2026-09-30 | Roxy's KEYTAR QUEEN look (Joel: "a Roxanne Wolf inspired costume"): grey fur, silver chest and tail tip, purple leg warmers, a red crop top, and the rocker mane hat (silver hair, green bangs). Named for her keytar, not the character, since the game is commercial | Naming or copying the character directly |
| 2026-09-29 | Wardrobe also opens a grid of heads (Joel: "like character selection in Mario Kart"), 4 across to fit each player's panel | Flipping through one at a time only |
| 2026-09-29 | Keyboard: Space jumps, J K L beside W A S D or Z X C beside the arrows (Joel); F G H stays for two players on one keyboard | Space + F G H, with E J K as extras |
| 2026-09-29 | Backdrops graded in a shader (saturation 0.8, contrast 0.78, 8% haze) | Full-strength backdrops that competed with the animals |
| 2026-09-29 | Joel: "the sprites could use a little cleanup... research a place or a process to make the sprites look overall better and clear" | |
| 2026-09-29 | Sprite cleanup as generator rules (outline rule, one light, cleanup, eyes) plus tools/check_sprites.py; process written up in docs/art-process.md | Hand edits, an AI tool or a commission, which would leave the generated pipeline |
| 2026-09-29 | No master-palette snap | Resurrect 64 snap: collapsed shading ramps and broke most skins in a test on 3 animals |
| 2026-09-29 | Dog: CPU digs only when the fight is far and no junk is near; the dig's dirt kick is a real back-kick (kb 300, rattle 2) | Digging at every chance with a 150 kb kick; the dog had no ground finisher |
| 2026-09-29 | Dog and sheep buffs (dog light 220, fetch dive 440; sheep light 215, wool cloud 245, lullaby cooldown 3.0 s) | The dog under 20% in two batches running, the sheep at 18.6% at v0.12 |
| 2026-09-29 | Fox and Raccoon added at Joel's request for an even 20-animal select grid | 18 animals |
| 2026-09-29 | Fox slip: an untouchable dash that stops once it has passed through an animal, then a back kick; the fox keeps facing forward and kicks behind | Turning round to hit the victim (reads as a plain dash attack, and flips the fox's facing mid-move); a dash that damages on contact (the ram and the cat already do that) |
| 2026-09-29 | Raccoon steals with its heavy hit; an empty-handed victim just gets swiped, and loose or flying junk in reach is snatched | Digging up junk when the victim holds nothing (the dog's move); stealing hats (cosmetic, and changes nothing) |

## Not built, or next

- **Playtest.** A human playtest on a couch with real gamepads. This is April's V0.1 gate, still unpassed, and it is the most important next step. Watch especially whether FREEZE feels fair and whether 1-life rounds are too short.
- **Audio.** A listening pass on all audio, with per-sound volume trims.
- **Balance.** A human-informed balance pass; the CPU numbers only go so far. CPU cats and frogs self-KO the most (21% and 16% of their falls), which probably means zoomies and tongue recovery need better CPU judgment rather than a nerf.
- **Store assets.** A trailer, capsule art and a Steam page. Two clips are a start:
  - `Q:\PFS-Media\captures\barnyard-baash\2026-09-28-gameplay\` (v0.5, Barnyard);
  - `2026-09-29-gameplay\clip_fair.mp4` (v0.9, County Fair, the new animals in hats, 43 s);
  - `2026-09-29-happenings\clip_freeze.mp4` (v0.10, 17 s: lullaby, buck, FREEZE, a catch, the final zoom) and `clip_happenings.mp4` (58 s, Tornado Alley with events on Lots).
- **More Happenings.** Candidates: a hailstorm, a haunted scarecrow, a mole whack-a-mole floor, the farmer's dog chasing whoever leads.
- **More perk cards.** Cursed cards exist since v0.12; more of them would be cheap.
- **More weapons.** Candidates in the Duck Game spirit: a hose (a wet stream that shoves and slimes), a fly swatter (melee, reflects shots), a net.
- **Input.** Controller glyphs for PlayStation and Switch pads (the prompts show Xbox letters), and remappable keys.
- **Out of scope:** unlocks and replays.
