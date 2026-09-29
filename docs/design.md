# Barnyard Baash: design

This describes the game as built on 2026-09-29 (v0.10.0, "Barnyard Happenings", branch `big-update`). The numbers are copied from the code; if they ever disagree, the code wins.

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
- **Catch.** Pressing grab within 0.2 s before a thrown prop hits you catches it (0.4 s for the dog).
- **Spiky.** Trying to pick up a dizzy or sleeping hedgehog pricks the grabber instead (kb 230).
- **Steal.** The goose's grab takes the prop out of another animal's hands.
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
  - **Planted** (donkey): armored. Every hit absorbed adds 55 to the buck, up to 4 hits.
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

The animals were added in three batches:
- The first six came from the May prototype.
- The second six were added on 2026-09-29 (v0.9).
- The third six were added later the same day (v0.10).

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

| | Sheep "Woolbert" | Skunk "Stanley" | Possum "Opal" | Dog "Biscuit" | Donkey "Doug" | Hedgehog "Prickles" |
|---|---|---|---|---|---|---|
| Personality | Sleepy, secretly ruthless | Polite, lethal to stand near | Drama queen | Good boy, bad ideas | Will not move | A bowling ball with opinions |
| Hurtbox (px) | 20x17 | 19x13 | 21x14 | 18x15 | 21x19 | 14x11 |
| Weight | 1.18 | 0.95 | 0.90 | 1.08 | 1.20 | 0.74 |
| Run speed | 104 | 116 | 114 | 126 | 104 | 120 |
| Jump speed / air jumps | 296 / 1 | 300 / 1 | 300 / 1 | 306 / 1 | 300 / 1 | 318 / 1 |
| Light (kb) | 205 | 180 | 185 | 210 | 200 | 175 |
| Heavy | Lullaby: everyone within 64 px (90 charged) falls asleep for 1.5 to 2.4 s; 3.5 s cooldown | Stink bomb: a puff (kb 170) and a green cloud (30 to 46 px, 4 to 5.5 s); 3 s cooldown | Hold to play dead (up to 2.2 s); poked = SURPRISE (kb 460); 2.5 s cooldown after a surprise | Dig for 0.4 to 0.7 s (dirt kicks behind, kb 150), then a random prop comes up in the dog's mouth, ready to throw (or pops out if its mouth is full); charged digs find rarer junk (bowling ball, firework, air horn, hot egg); at most 2 dug props alive | Hold to plant: armored for up to 1.3 s, then a double buck both ways (kb 400 + 55 per hit absorbed, up to 4) | Hold to roll: a spiky ball at 340 px/s for up to 1.6 s (at least 0.25 s); let go to uncurl. Bounces off walls, happily rolls off ledges, jump to hop (kb 400) |
| Air heavy | Wool cloud: float down slowly for 1.6 s (once per jump) | Fart jet: rockets up, leaves a small cloud, spikes anyone below (kb 280) | Dead drop: stiff as a plank, spikes (kb 380) | Fetch dive: catches any junk it touches, else spikes (kb 410) | Bucking bronco: kicks front and back (kb 420) | Spike bomb: drops, bounces off whoever it hits (kb 380) |
| Passive | Thrown junk hits 25% softer | Immune to stink | Throws junk 1.2x harder | Catch window 0.4 s | 12% less knockback while standing still | Spiky: grabbing it hurts |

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

- **Free-for-all.** Last animal standing.
- **Party Mix.** Every round picks one of Free-for-all, Barnyard Chaos, Golden Egg or Hot Potato, never the same twice in a row. The mode banner and MC Hayseed's intro play every round.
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
| Mode | the seven above | Free-for-all |
| Farm | random rotation without repeats, or fixed | random |
| Rounds to win | 1-9 | 5 |
| Lives per round | 1-5 | 1 |
| Round timer | off / 60 / 90 / 120 | 60 |
| Farm junk | off / some / lots / chaos | |
| Hazards | on / off | on |
| Party events (Barnyard Happenings) | off / some / lots | some |
| CPU skill | easy / normal / hard | |

Saves from before v0.10 that still hold the old untouched defaults (3 rounds, 2 lives) move to 5 rounds and 1 life once. Any other saved choice is kept.

**Sudden death** starts when the timer runs out. Knockback goes to 1.5x, junk drops every 1.8 s, and everyone's rattle is set to half. Golden Egg and Barn Ball use their own tie-breaks instead.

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
| Lights Out | Hayloft, County Fair, Tornado Alley, Crop Circles | 0.9 s: flicker | 7 s of darkness except a stepped pool of light around each animal, with glowing eyes. |
| It's Raining Cows | Windmill Hill, Tornado Alley, Crop Circles | 1.2 s: moo and a falling whistle | For 5 s a cow drops every 0.45 to 0.75 s, half of them aimed near an animal. A shadow grows for 0.9 s first, and the landing launches anyone under it (kb 480). |
| Flood | Barnyard, Pig Pen, Duck Pond | 1.0 s | Water rises over the main floor for 8.5 s and everyone swims. |
| Chicken Stampede | Barnyard, Pig Pen, County Fair | 1.4 s: arrows | 16 chickens charge across the ground floor. Jump, or get bumped (kb 250) by each one. |

## MC Hayseed

MC Hayseed is a barn mouse in a backwards cap, shades and a gold chain with a hay-bale pendant; he is the IP-clean nod to Biggie Cheese. `data/announcer.json` holds 249 lines in 83 categories:

- **Match flow:** match and round starts, mode intros and modifiers.
- **Knockouts:** first blood, KO, star KO, self-KO, hazard KO, double and multi KO, last life.
- **Moves and junk:** dizzy, grab, catch, team slap, steal, slime, confusion, sleep, rude awakenings, stink, the possum's surprise, digging, the donkey's buck, strikes, abductions and fireworks.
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
- **Grabs and props.** It grabs dizzy and sleeping animals and carries them to the nearest edge. It fetches and throws props, and blasts the air horn at close range.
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
  - The sheep floats and the skunk fart-jets as recoveries.
- **Modes.**
  - In Golden Egg it chases the egg or the holder, and flees while holding it.
  - In Barn Ball it lines up behind the ball toward the enemy goal.
  - In Hot Potato it passes the egg by chasing when holding and flees otherwise.

Easy, normal and hard differ in reaction time (0.34, 0.2, 0.09 s), attack cooldown, prop use, recovery and mashing.

## Balance, as measured

These are CPU-vs-CPU numbers at normal skill, taken on 2026-09-29. Each batch was:
- 160 matches, 4 random animals from 18;
- free-for-all, default rules (1 life, first to 5, a 60 s timer, party events on Some);
- random farms.

The fair share in a 4-animal round is 25%, and each animal appears in about 160 to 245 rounds per batch.

| Round win rate | Cow | Ram | Horse | Chicken | Pig | Goat | Goose | Llama | Bunny | Frog | Turkey | Cat | Sheep | Skunk | Possum | Dog | Donkey | Hedgehog |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.10 first batch (seed 9500) | 22% | 26% | 21% | (63%, a counting bug) | 25% | 20% | 20% | 22% | 23% | 21% | 25% | 23% | 20% | 26% | 31% | 12% | 44% | 15% |
| Pass 5 (seed 9600) | 23% | 29% | 21% | 23% | 31% | 20% | 29% | 20% | 30% | 21% | 28% | 28% | 15% | 24% | 33% | 18% | 33% | 23% |
| Pass 6, current (seed 9700, 914 rounds) | 31% | 28% | 23% | 28% | 28% | 22% | 26% | 20% | 21% | 22% | 31% | 26% | 22% | 24% | 27% | 19% | 32% | 17% |

- **The counting bug.** Rounds that ended during a Chicken Curse credited the win to "chicken" (the cursed body) instead of the player's animal. The round log now uses the player's pick.
- **Pass 5.**
  - Donkey: buck from 470 + 70/hit to 420 + 55/hit, plant up to 1.3 s, weight 1.3 to 1.24, standing-still resistance 20% to 12%.
  - Dog: a dug prop comes up in its mouth, dig 0.1 s faster, light 200 to 210, fetch dive 380 to 410, weight 1.0 to 1.05, and the CPU digs more.
  - Hedgehog: the roll is hold-to-roll (let go to stop) and the CPU lets go before ledges. Its self-KOs fell from 32% of its falls to 25% and then 19% in the next two batches.
  - Possum: counter 540 to 500.
- **Pass 6.**
  - Sheep: lullaby radius 56 to 64, sleep 1.3 to 1.5 s base, cooldown 4 to 3.5 s, light 195 to 205, weight 1.12 to 1.18.
  - Possum: counter 500 to 460, sniff trigger 0.3 to 0.45 s.
  - Donkey: buck base 420 to 400, weight 1.24 to 1.2.
  - Dog: weight 1.05 to 1.08.
  - Also fixed a script error when a possum's SURPRISE interrupts a donkey mid-buck.
- **Noise.** It is about ±6 points per animal at this sample size; the cow moved 23% to 31% with no change. Across the last two batches:
  - The donkey (33%, 32%) is consistently high.
  - The dog (18%, 19%) is consistently low.
  - These are the first candidates for the next pass, ideally informed by humans.
- **History.**
  - Before the weight^0.65 curve (dividing knockback by raw weight), the bunny won 5% of rounds and the cow 44%.
  - In v0.9 (12 animals, 2 lives, first to 3) the spread was 14% to 35%.
- **Average round length by farm (pass 6, 1 life):** Windmill 18 s, Barnyard 20 s, Tornado 20 s, Hayloft 23 s, Fair 26 s, Crop Circles 29 s, Pig Pen 32 s, Duck Pond 33 s. v0.9 rounds with 2 lives averaged 36 to 61 s: this is the Stick Fight pacing Joel asked for.
- **Self-KOs** are 14% of falls. The cat, frog and hedgehog self-KO the most.

These numbers measure how well the CPU plays each animal as much as the animal itself. Human playtests should decide the next pass.

## Art and audio

- **Resolution and fonts.**
  - The game renders at 480x270 and stretches with integer scaling: a 1440x810 window by default, 1920x1080 fullscreen.
  - Filtering is nearest and transforms are pixel-snapped.
  - The two custom pixel fonts, `barnyard_small.ttf` (5x7) and `barnyard_big.ttf` (chunky caps), are built as TrueType so outlines and sizes work in Godot.
- **Animals.**
  - `tools/art/animals.py`, `animals_b.py`, `animals_c.py`, `animals_d.py` (sheep, skunk, possum) and `animals_e.py` (dog, donkey, hedgehog) draw each animal from outlined, shaded body parts posed per frame.
  - Each animal has 47 to 51 frames: idle, run, jump, fall, hurt, tumble, dizzy, held, throw, dance, sleep, wall, and 3 to 5 frames per attack.
  - Special anims: burrow, puff, float (sheep), dead and surprise (possum), dig (dog), plant (donkey), ball (hedgehog).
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
  - `tools/art/events.py` draws the Happenings art: the farmer (4 frames: squint, look left, look right, SPOTTED), his hand, the sack, the dinner bell, the hay crown and mat, a landing shadow and glowing eyes.
  - Falling cows and stampeding chickens reuse the animal sheets.
- **Audio.**
  - `tools/gen_audio.py` synthesizes everything: Karplus-Strong banjo, sawtooth fiddle, formant animal voices and noise percussion.
  - That gives 210 WAV effects and voices, with eighteen animal voice sets.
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

## Not built, or next

- **Playtest.** A human playtest on a couch with real gamepads. This is April's V0.1 gate, still unpassed, and it is the most important next step. Watch especially whether FREEZE feels fair and whether 1-life rounds are too short.
- **Audio.** A listening pass on all audio, with per-sound volume trims.
- **Balance.** A human-informed balance pass; the CPU numbers only go so far. CPU cats and frogs self-KO the most (21% and 16% of their falls), which probably means zoomies and tongue recovery need better CPU judgment rather than a nerf.
- **Store assets.** A trailer, capsule art and a Steam page. Two clips are a start:
  - `Q:\PFS-Media\captures\barnyard-baash\2026-09-28-gameplay\` (v0.5, Barnyard);
  - `2026-09-29-gameplay\clip_fair.mp4` (v0.9, County Fair, the new animals in hats, 43 s);
  - `2026-09-29-happenings\clip_freeze.mp4` (v0.10, 17 s: lullaby, buck, FREEZE, a catch, the final zoom) and `clip_happenings.mp4` (58 s, Tornado Alley with events on Lots).
- **More Happenings.** Candidates: a hailstorm, a haunted scarecrow, a mole whack-a-mole floor, the farmer's dog chasing whoever leads.
- **Input.** Controller glyphs for PlayStation and Switch pads (the prompts show Xbox letters), and remappable keys.
- **Out of scope:** online play, unlocks and replays.
