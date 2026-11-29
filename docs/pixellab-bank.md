# PixelLab bank (2026-11-28)

Joel's PixelLab generations expire with the 2026-11-30 reset. This banks new art for Barnyard Baash, on the branch `pixellab-bank` off `big-update`. **Nothing here replaces a current sprite yet.** Every file is a raw source in `tools/art/pixellab/raw/bank/<set>/` with a row in `tools/art/pixellab/SOURCES.md`; the game does not load any of it.

Rules followed, from `docs/art-process.md`:
- No PixelLab AI edit tool touched the 20 animal sprites. Everything is new art drawn from text, with our own sprites as style references.
- Style references were passed by URL (uploads) wherever the tool takes a URL. `create_1_direction_object` only accepts inline base64 (PixelLab's help confirmed it), so those packs got small padded PNGs of our own sprites, 160 to 1,400 bytes each.
- No gameplay, balance or hitbox change. The only code added is `tools/bank_sheet.py` (download, blank/outline check, copy into the bank), which the game never runs.

## Spend

| | Generations |
|---|---|
| Balance at start (2026-11-28, about 17:10 Pacific) | 4,979 left of 5,000 |
| Spent by this job | **1,474** (cap was 2,000): 1,420 on stills, 54 on animations |
| Balance at the end | 1,266 left |

The account dropped further than that during the run. About 2,240 went to another job stream on the same account at the same time (objects named "yard-props" and many image jobs), not this one. It also held most of the 10 job slots for the first hour. My figure is the sum of the receipts below:

| What | Calls | Each | Total |
|---|---|---|---|
| 16- and 64-item packs (hats, junk, perks, weapons, effects, Hayseed, Happenings, hazards, 2 set dressing) | 10 | 10 | 100 |
| Backdrops, 480x270, one image per call | 48 | 25 | 1,200 |
| Centrepiece candidate sets (tractor, giant pumpkin, prize wheel, UFO, catfish, farmer peek, wagon horse, coop hen, crow) | 9 | 10 | 90 |
| Tornado frames, 72x180 | 3 | 10 | 30 |
| Animations (animate_image), 53 jobs, 2 failures dropped | 53 | 1-2 | 54 |
| **Total** | **123** | | **1,474** |

## Inventory: what the game still draws with code, or doesn't have, by how often a player sees it

Sources: every generator in `tools/art/*.py`, the "Kept as code, for now" list in `docs/art-process.md`, and a read-only sweep of every `draw_*` call in `src/` (15 of the 49 scripts that draw only run when a sprite file is missing, and none are missing, so they are left out).

| Rank | Gap | How often it's seen | Banked? |
|---|---|---|---|
| 1 | **Farm backdrops** (15 farms + barn lobby), generator-painted | the whole of every round, one farm per round | yes, 3 candidates each (48) |
| 2 | **Farm foreground layer**: `stage.gd` loads `<farm>_fg.png` for every farm at z 30, above the fighters, and none of the 15 files exist | would be the whole round | parts only: grass tufts, reeds, flowers, bunting, cobweb, bulb strings and the like in `set_dressing/` to compose edge overlays from. A full 480x270 transparent overlay is a layout job, not a generation |
| 3 | **Platform tiles** (8 px, `tiles.png`) | the whole of every round | **no.** PixelLab's sidescroller tilesets start at 16 px tiles; scaling down ruins pixel art |
| 4 | **Hats** (19, generator) | all match on every hatted animal | 32 new hats; the 19 existing ones were not redrawn |
| 5 | **Falling junk** (17 kinds, generator) | every 2.4 to 8.5 s, all round | redraws of all 16 junk kinds plus 32 new junk ideas |
| 6 | **MC Hayseed portrait** | every time he talks, many times a round | 8 expressions x 3 |
| 7 | **Dizzy stars, ghost halo, KO/hit effects, spit, stink cloud, bees, egg bomb, dust wave, lasso loop, tongue tip** (code) | every round, every special | `effects/`, 35 sprites |
| 8 | **Perk card art** (21 perks, 24 px generator icons) | between every round, and on the HUD all match | 2 per perk (43) |
| 9 | **Weapons and their shots** (6 weapons, generator) | 16% of drops | redraws of all 6 plus shots, and 26 new ideas incl. the design doc's hose, fly swatter and net |
| 10 | **Barnyard Happening props**: farmer peek/hand/sack (generator), the farmer's sleeve, flood water (code) | a Happening about every 20 s | `happenings/` 18, incl. 3 farmer peeks |
| 11 | **Farm centrepieces** a farm's players look at all round: tractor, giant pumpkin, prize wheel, UFO, catfish, tornado, wagon horse, coop hen, crow | all round, on 1 farm in 14 | 3 to 4 candidates each (29) |
| 12 | **Code-drawn farm parts**: windmill hub and sails, UFO beam, grain pour, hose nozzle and jet, pig trough mud, prize-wheel pointer, wagon posts, tree trunk, pond ripples, ice glint | all round on that farm | `hazards/`, 16 |
| 13 | **Shared warning arrow** (5 code copies), ready lamp, PRESS JUMP card | per farm / lobby | `effects/warn_arrow`, `effects/exclaim_sign`, `hazards/ready_lamp_green`, `hazards/warn_lamp_red`, `hazards/blank_card` |
| - | Kept as code on purpose, not banked: in-match player cards, 5 to 7 px HUD hearts and stars, button glyphs, particles, text, the KO streak and growing rings (they stretch and point any way) | | |

## Contact sheets

All in `docs/pixellab-bank/`. Sheets are at 1x to 6x with each file's name under it.

- `backdrops_compare.png`: **start here.** For each farm: the current backdrop, then candidates a, b, c.
- `backdrops.png` (all 48 at 1x), `centrepieces.png`, `hats.png`, `junk.png`, `weapons.png`, `perks.png`, `hayseed.png`, `effects.png`, `happenings.png`, `hazards.png`, `set_dressing.png`.
- `workbench.tsv`: the free workbench `score` and `lint` for every banked file.

## Picks

What I'd try first, by eye on contact sheets only. All of these are suggestions for Joel, not decisions.

- **Backdrops.** Most candidates are close redraws of the current farm with cleaner shapes and a little more scenery; the layouts held because each call got its own backdrop as a layout reference.
  - Biggest gains: **Barnyard** (b: more farm in the distance), **Pig Pen** (c: adds the pig shed the farm is named for), **Silo** (b or c: a clear light shaft and grain heap), **Hayloft** (any: lighter and more readable).
  - Barely different: Fair, Pumpkins, Tornado, Wagon, Barn. Keep the current ones unless Joel prefers a candidate.
  - Watch: **Windmill c** redrew the tower narrower; the code draws the sails at a fixed hub, so check alignment first. Pig Pen a puts a fenced mud pen in the lower play area, which may fight the code-drawn troughs.
- **Hats:** witch, wizard, santa, knight helmet, jack-o-lantern, bird nest, fishbowl, cupcake, corn cob. They are 13 to 16 px, slightly bigger than the current 11 to 15 px hats; each needs an anchor in `hats.json`.
- **Junk:** the redraws read better than the generator's at a glance (beehive, rubber chicken, air horn). They come out about 20 px against the current 14 px, while the hitboxes in `prop.gd` stay as they are, so check them in game. New junk worth a gameplay idea: anvil, rubber duck, frying pan, toilet plunger, garden gnome.
- **Perks:** one of each pair is close to the current icon (big bones a, hard hat a, glider b, lucky clover b). The b versions of jetpack and heavy lander add motion.
- **Hayseed:** shocked_b and cry_laughing_a add reactions the announcer can't show today; mouth_open_a pairs with neutral_a as a talk loop.
- **Effects:** dizzy_ring, stink_cloud, bee_swarm, spit_blob and dust_wave replace code shapes one for one. warn_arrow can serve all five warning arrows.
- **Centrepieces:** tractor a, prize wheel b, UFO b (it already glows underneath for the beam), giant pumpkin a, catfish a. The four wagon horses are near-identical walk poses and might cut together as frames, but that's untested. The crow wings-up and wings-down pair makes a 2-frame flap.
- **Not kept:** Happenings `cow_shadow` (an outline-only ellipse). The automatic blank/outline check (`tools/bank_sheet.py`) flagged nothing else; I dropped near-duplicate second tries by eye.

## Workbench

`docs/pixellab-bank/workbench.tsv` has a row for every banked file.
- **Lint:** 0 errors on all 361 files; 44 files carry one `orphan_pixel` warning; nearly all report tiny 1-2 px clusters as info.
- **Scores:** mean by set: backdrops 77.6, centrepieces 78.8, Hayseed 78.4, effects 72.7, hazards 72.7, perks 71.9, Happenings 71.7, hats 70.3, junk 69.4, weapons 68.2, set dressing 67.7 (range 61.9 to 99.9). For scale, our own generated cow scored 86.9 in September, so the small packs score noticeably lower than our art. Most of the deduction is "near_duplicates" (close colour pairs) and "singletons", the same penalty our own cow took (86.9) for its deliberate skin keys.
- The values were copied from the tool output by helper agents; a transcription slip in a row is possible. Two rows (junk/haybale 68.5, centrepieces/tractor_a 84.8) match runs I made myself; the rest are unchecked.


## Animations (added 2026-11-28, second pass)

Joel: "make sure that things have their relevant animations". Every banked subject that moves in the game, or would look dead standing still, got a loop or a one-shot from `animate_image`. It costs 1 generation for a 64x64 4-frame clip.
- 51 strips are in `tools/art/pixellab/raw/bank/animations/`. Each is frame 0 (the banked still), then the generated frames, left to right.
- Contact sheet: `docs/pixellab-bank/animations.png`. Playable GIFs at 4x: `docs/pixellab-bank/animations/`.
- **Loops**, with the last frame pinned to the first so they cycle:
  - farm pieces: the three tornadoes spinning, UFO hover, tractor drive, coop hen, crow flap, farmer peek looking side to side;
  - Happenings: bell ring, flood wave, dark eyes blink, curse cloud, siren, rain cloud, light bulb, sack wriggle;
  - stage parts: UFO beam, grain pour, hose jet, mud bubbles, pond ripples, warning lamp;
  - effects and props: bees, stink cloud, music notes, Zzz, heat lines, lasso spin, warning arrow, balloon bob, golden egg gleam, hot egg flames, firework fizz, spit wobble;
  - other: Hayseed rapping, and set dressing (grass, sunflowers, tire swing, bulb string, oil lantern, jack-o-lanterns, bunting).
- **One-shots:** wagon horse walk (8 frames), catfish leap, farmer's hand closing into a grab, magic poof, dust wave, water splash, smoke puff, hit spark, lightning flash.
- **Failed and dropped:** the dizzy-star orbit, twice. At 32 px the stars melt into the ring, even with the loop pinned. The game already orbits stars in code, so orbit the single banked `effects/dizzy_star` there instead.
- **Weak, kept for Joel to judge:**
  - the UFO beam barely moves;
  - the smoke puff and dust wave reshape rather than fade, so fade them with transparency in code;
  - the coop hen loop slides sideways, because the source hen touches its 32 px canvas edge;
  - the firework fizz recolours the whole rocket.
- Frame counts are 4 (loops) to 8 (walk). The game's own sheets use 2 to 4 frames for these hazards, so integration means picking frames or adding playback. Nothing was wired in.

## Gate: stop here

Before any banked sprite replaces a current one, Joel picks. Then integration is the usual pipeline, one set per commit:
1. Run `python tools/bank_clean.py` (already done once; rerun after adding to the bank), and add the pick from `tools/art/pixellab/clean/` to `tools/art/pixellab.py` (crop box).
2. Run `python tools/gen_art.py pixellab`.
3. Point the GDScript at `Art.pl(...)`.
4. Check it in game on a bright farm and a dark one.

## Not verified

- No banked sprite was looked at in the game, at play size or under the backdrop grade shader. Every judgement above is from contact sheets.
- Sizes: most redraws are larger than the sprites they would replace (junk about 20 px against 14, UFO about 80 px wide against 64, hats 1 to 3 px bigger). Integration may need hitbox or anchor work, which this job was not allowed to do.
- Animated subjects (tornado, UFO, catfish, wagon horse, coop hen, crow, farmer peek) got single key frames, not matching animation sheets.
- PixelLab's terms were not re-read for this run (same Tier 2 note as the 2026-09-29 log).
