# Quality test: Barnyard Baash against Duck Game, ROUNDS and Stick Fight (2026-11-28)

Joel asked for a quality test against the three games the design points at. The evidence for the reference numbers is in `reference-games-research.md`, with a source and a confidence tag on each fact. Most of it comes from community decompiles of the games' code, not from developer statements. Our numbers come from the game's own files, the code, and a windowed 4-CPU match on the Pumpkin Patch (`gameplay-pumpkins.png`).

## Scorecard

| # | Check (from the research) | Reference | Barnyard Baash | Result |
|---|---|---|---|---|
| 1 | Fighter height >= 10% of view height | Duck Game: duck 22 px in a 320x180 view, about 12%, and up to 15% when the camera frames a group | idle height 17 to 37 px on a 270 px view: median 10.6% (28.5 px), possum 6.3%, hedgehog 7.0%, frog 8.1% | **partial**: half the herd is under 10% |
| 2 | Camera keeps every fighter in view, framed tightly | Duck Game zooms and pans to fit all ducks with a 60-90 unit margin | static full-stage view at 1x; it only zooms in on the final KO | **pass on visibility, misses the size gain** |
| 3 | Player colours >= 25 Delta E 2000 apart, and >= 15 from the background | Duck Game: 3-tone persona swaps | closest pair green/yellow 34.1; blue against the Barnyard sky 17.1 | **pass**, blue on sky is the weakest |
| 4 | 3 tones per recolourable material | Duck Game | every material is a base/hi/sh ramp (`docs/art-process.md`) | **pass** |
| 5 | Run cycle >= 6 frames at 6-12 fps | Duck Game: 6 frames, 6-12 fps by speed | 6 frames at 12-14 fps for every animal | **pass**; plays a little faster than Duck Game |
| 6 | Separate rising and falling poses | Duck Game | `jump` 2 frames, `fall` 2 frames | **pass** |
| 7 | Idle >= 1 frame plus a bob | Duck Game: 1 frame plus a 1 px held-item bob | 6-frame idle at 4-6 fps | **pass** |
| 8 | Hit flash 0.08-0.12 s, flat colour | Stick Fight: 0.1 s red | 0.08 s or 0.1 s (`visual.flash`) | **pass**; re-trigger cooldown not checked |
| 9 | Hit-stop 0-2 frames light, 3-6 heavy | Duck Game has none; ROUNDS and Stick Fight have the routine but never call it | light 0.035 s (2 frames); heavy 0.06-0.13 s (4-8 frames, scales with launch speed); Hot Potato 0.1 s | **mostly pass**; the strongest heavy hits run 2 frames over |
| 10 | Shake follows the hit direction and settles within 0.3 s | ROUNDS and Stick Fight: spring-damped, pushed along the hit | noise-based (sum of sines), not directional; a 0.65 heavy shake falls under 0.5 px in about 0.2 s | **half**: settles fast but has no direction |
| 11 | Peak shake <= 2.5% of view height, less with 3-4 players, a slider | ROUNDS halves it above 2 players; Stick Fight has a slider | peak about 7 px = 2.6%; same at any player count; `shake` setting exists | **near miss** on peak; **fail** on player-count scaling; **pass** on the slider |
| 12 | Muzzle or impact flash 2-4 frames | Duck Game: 3 frames | `fx.hit_spark` exists, frame length not measured | **not measured** |
| 13 | KO burst >= 8 particles in the victim's colour, along the kill | Duck Game: 8 feathers in the victim's colour | 30 particles in the KO colour within +/-0.9 rad of the kill direction, a streak and a ring | **pass**, stronger than the reference |
| 14 | Round end 1.5-3.5 s with slow-mo and a winner banner | Stick Fight: crown and time easing to zero; ROUNDS: winner-colour screen | final KO: camera zoom, 0.2x slow-mo for 1.45 s, then a banner in the winner's colour | **pass** |
| 15 | Full-screen flashes can be turned off, no more than 3 a second | Duck Game has an option | the Tornado Alley lightning flash has no off switch that I found | **not checked fully** |

**Tally:** 9 pass, 3 partial or near miss, 1 fail (shake ignores player count), 2 not measured.

## Art direction: where we differ most

1. **Colour count.** Duck Game ducks use 8 to 9 colours a frame (from `docs/art-process.md`'s measurement of a rip). Ours:
   - Current art: animals median 16 per idle frame; props median 6; hats median 5.
   - PixelLab bank: median 29 per junk item, 30 per hat, 38 per weapon, 52 per backdrop.
   - So the bank is far more detailed than the art beside it. `colour-reduction-test.png` shows the banked junk and hats cut to 12 colours with no visible change, and at 8 colours with small losses (the pumpkin stem turns brown). Most of the extra colours are near-duplicates, which is also the workbench's biggest score penalty.
   - **Recommendation:** quantize every pick to at most 12 colours at import, and check the result against the in-game palette.
2. **Fighter size.** The fighters are about Duck Game's size only for the bigger animals. The small ones (possum, hedgehog, frog) are 60 to 80% of a duck's share of the screen, and our camera never frames tighter during play.
3. **Busy play-height backdrops.** On the Pumpkin Patch the pumpkins, jack-o-lanterns and the scarecrow column sit at the same height and value as the fighters, so animals compete with the scenery. Duck Game keeps the area behind the action plain. The backdrop grade shader helps, but this farm is still busy. The PixelLab backdrop candidates add detail rather than remove it, so run them through the same grade and judge them in game, not on contact sheets.
4. **Outline.** Ours is a 1 px pure ink outline. The bank uses a 1 px very dark brown or navy. At play size they sit together, but mixing both on screen is a style call for Joel.

## Done (2026-11-28, Joel: "do the camera zoom, directional shake and colour cleanup")

- **Group-framing camera** (`Match._group_camera`): during a fight the camera eases in on the living fighters inside the arena, up to 1.3x. It keeps 70 px of room at the sides and 50 px plus the HUD strip at the top and bottom, and never shows past the stage edges. It eases back to 1x between rounds, and the final-KO zoom takes over when it runs. The barn lobby keeps a fixed camera. Off-screen player bubbles and the KO edge sparkle now follow the zoomed view. **SETTINGS > CAMERA ZOOM** turns it off.
  - Checked in a windowed 4-CPU match (`camera-zoom.png`): grouped fighters are framed at about 1.3x, so a median animal goes from 10.6% to about 13.8% of the screen.
  - Cost: at 1.3x the pixels scale unevenly, as in Duck Game; snapping to 1.5x steps is the alternative if it shimmers.
- **Directional shake** (`Juice.shake(amount, dir)`): a damped spring pushes the picture along the hit, knockout, stomp, honk or recoil, then settles in about 0.25 s. The old wobble stays at a third of the strength, or full strength when there's no direction. Peak shake is capped at 6.5 px (2.4% of the view), and shake drops to 60% while 3 or 4 fighters are alive, as ROUNDS does. The SCREEN SHAKE slider still scales all of it.
- **Colour cleanup** (`tools/bank_clean.py`): merges near-duplicate colours in OKLab, always into an existing colour, never an average. Sprites and animation strips go to at most 12 colours (one shared palette per strip), backdrops to 32. The raw bank stays untouched; the cleaned copies are in `tools/art/pixellab/clean/` and are what integration should import. Medians: junk 29 to 12, hats 30 to 12, weapons 39 to 12, backdrops 53 to 32. `colour-cleanup-sample.png` shows before and after; small accents such as the pumpkin stem keep their colour.

Scorecard after this: check 2 (camera framing) **pass**; check 10 (directional, settles in under 0.3 s) **pass**; check 11 **pass** on peak and on player count. Check 1 (fighter size) improves during play but the possum is still small at 1x.

## What to do, in order of payoff

1. ~~**Group-framing camera:**~~ done, see above. zoom to fit the living fighters, about 1.0x to 1.3x, during play. It is the cheapest way to make every animal read bigger, and it is how Duck Game gets 12-15%. The cost: pixels scale unevenly at fractional zoom (Duck Game accepts this), or snap to 1x/1.5x/2x.
2. ~~**Directional shake that drops with player count:**~~ done. push the offset along the hit direction and halve it with 3-4 fighters alive, as ROUNDS does.
3. **Cap heavy hit-stop at 0.10 s (6 frames).**
4. ~~**Quantize the bank to <= 12 colours at import**~~ done (`tools/bank_clean.py`) (no visible loss in the test).
5. **Bigger small animals:** raise the possum, hedgehog and frog to at least 24 px tall in the generator, following the "enlarge the identifying feature" note in `docs/art-process.md`. That's generator work, not PixelLab edits on animals.
6. **Calm the Pumpkin Patch's play height** (fewer bright pumpkins near the fighters' feet).
7. **An option to turn off full-screen flashes.**

Items 1, 2, 3 and 7 change game feel, so they are Joel's call. None of them was made here.

## Not verified

- Every number in the reference column comes from decompiled code or derived arithmetic, not from playing the games. No sprite rips were found for ROUNDS or Stick Fight, so their colour counts, outline style and on-screen fighter size are unknown.
- Our side is one windowed CPU match on one farm plus the code; no human played it for this test. Hit-stop's share of total match time (check 9's second half) and the impact-flash frame count (12) were not measured.
- The colour test covered 9 items, not the whole bank.
