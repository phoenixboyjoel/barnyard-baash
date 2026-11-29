# Visual and animation benchmark: Duck Game, ROUNDS, Stick Fight

Research date: 2026-11-28. Goal: give Barnyard Baash (Godot, 480x270, ~16-24 px animals in 48x40 cells,
1 px outline, flat 3-tone shading) checks it can be measured against.

## How to read the confidence tags

- **[code]**: read directly from game source. This is the strongest evidence available, with caveats:
  - Duck Game comes from the community decompilation **Duck Game Rebuilt** (https://github.com/Firch/DuckGameRebuilt).
    Rebuilt adds its own features (for example `DGRSettings.ActualParticleMultiplier`, extra persona colours), so a
    value could differ from the shipped 2015/2020 game. I mark the places where Rebuilt code is visible.
  - ROUNDS comes from a third-party decompile at https://github.com/demerle/deeroot-cards (`decompiled/Assembly-CSharp-split/`).
    The game version is unknown.
  - Stick Fight comes from a third-party decompile at https://github.com/z7572/StickFightTheGame-diff (`Assembly-CSharp/`).
    The version is unknown, and the repo may carry mod edits.
  - Scripts only hold logic. Prefab and inspector values (curves, Unity sprite sizes, colours set in assets) are
    **not** in the code, so some numbers stay unknown.
- **[derived]**: my arithmetic on [code] values. The working is shown.
- **[dev]**: a statement from the developer. The only one found is Landfall describing its physics animation, via Game Developer.
- **[3rd]**: a press review, a player review, or a mod page.
- **[not verified]**: I looked and did not find it.

Licensing note: the decompiled sources were read for research only. Nothing was copied into the project. No images or
binaries were downloaded. The source text was sparse-cloned or fetched into this scratchpad (`dgsrc/`, `rsrc/`, `ssrc/`).

---

## 1. Duck Game (Landon Podbielski / Adult Swim Games, Ouya 2014, PC 2015)

Background [3rd]: a solo developer made it, starting from a James Pond 3-style platformer idea. It launched on Ouya in
May 2014 and on PC through Adult Swim in June 2015. Players die in one hit and the last duck standing wins.
Metacritic shows 82 from 6 reviews. https://en.wikipedia.org/wiki/Duck_Game

### 1.1 Rendering
- **Base view is 320 world units wide, 16:9, so 320x180** [code]: `Camera._size = new Vec2(320f, 320f / aspect)` in
  `MonoTime/Render/Camera.cs:114`, and the `Layer.cs` viewports use `new Viewport(0,0,320,180)`. 320x180 is also one
  of the window-resolution presets in `Resolution.cs:233`.
- **One world unit is one art pixel. The camera zooms continuously, so the on-screen pixel scale is NOT an integer**
  [code + derived]. `FollowCam.cs` frames every duck with a border of 60-90 units:
  `_lerpBorder = Clamp(min(width,740)/740*90, minSize(60), 90)`. It lerps view size every tick, and the view height is
  `max(spanY, spanX/aspect)` plus the borders. With ducks bunched together the view is about 142 units tall; with ducks
  spread out it grows up to the level bounds. Sprites are drawn with `SamplerState.PointClamp` (8 uses in
  Layer/Level), so pixels stay hard-edged but turn uneven while the camera zooms. Duck Game accepts that trade.
- **Pixel art, but weapons and ragdolls rotate freely**, which produces rotated pixels ("mixels") [code: guns use
  `angle`, and the ragdoll is a physics `Ragdoll` + `RagdollPart`].
- **No screen shake.** No camera-shake system exists in the codebase [code]: grepping for shake offsets on the camera
  finds only title-screen and editor camera moves. Feedback goes through **controller rumble** instead
  (`RumbleManager.AddRumbleEvent`, 71 call sites) and a **full-screen additive flash** (`Graphics.flashAdd = 1.3f` plus
  `Layer.Game.darken = 1.3f` on a grenade explosion, gated by an `Options.Data.flashing` accessibility toggle).

### 1.2 Character art
- **Duck sprite cell is 32x32** (`new SpriteMap("duck_m", 32, 32)`, `DuckPersona.cs`). The **standing hitbox is
  8x22** and the crouch hitbox is 8x11 (`Duck.cs:843-851`) [code].
- **Size on screen** [derived]: 22 units tall in a 180-unit view is about **12% of screen height**. It reaches about
  15% when the camera is fully zoomed in (142-unit view) and drops below 10% on large levels.
- **Players are told apart by body colour, from a 3-tone recolour**: `Graphics.RecolorM(tex, color1, color2, color3)`
  maps a mask texture to the light, mid and dark tones of each persona. The personas are white (255), grey (125),
  yellow (247,224,90) and orange (205,107,29); 8-player mode adds green, pink, blue and purple with explicit
  dark/light tones (`Persona.cs:11-20`) [code]. The 20+ further colours in that array look like Rebuilt additions
  [not verified against retail].
- **The second identifier is hats**: `TeamsCore.cs` defines 79 `new Team(...)` hat entries. Hats are 32x32 sprites
  drawn over the head [code]. The arms are a separate 16x16 recoloured sprite.
- Total colour count and outline style: [not verified]. I found no sprite rip; The Spriters Resource search turned up
  nothing for Duck Game. One blog review calls the look "Sega Genesis style graphics and sound" [3rd]
  (https://blogs.tuni.fi/playlab/game-reviews/duck-game-review/).

### 1.3 Animation (hand-drawn frames + physics ragdoll) [code, `DuckPersona.cs:184-192`, `Duck.cs`]
| State | Frames | Rate |
|---|---|---|
| idle | **1** (frame 0, static) | n/a |
| run | **6** (frames 1-6) | `speed = 0.1 + 0.1*abs(hSpeed)/maxrun` per 60 Hz tick, which is **6-12 fps**, scaling with speed (`Duck.cs:4056`) |
| jump | 3 in the sheet, but **frame is chosen by state**: frame 0 while rising, frame 2 while falling (`Duck.cs:2079-2083`) | n/a |
| slide / crouch / groundSlide | 1 each | n/a |
| dead | 1 (eyes closed), then the duck becomes a **physics ragdoll** (`Ragdoll.cs`, `RagdollPart.cs`) | n/a |
| quack | separate 32x32 `quackduck` sprite swap | n/a |

- The held gun bobs with the run frame: `holdOffY` shifts 1 px on run frames 1-5 (`Duck.cs:4267-4288`). That gives
  secondary motion without extra frames.
- Squash/stretch: [not found in code].

### 1.4 Juice [code]
- **Hit-stop: none.** There is no freeze-frame or time-scale code.
- **Slow motion: none.**
- **Death**: `SFX "death"` + `"pierce"`, **8 feathers recoloured to the victim's palette** (12x4 sprite, 4-frame
  flutter; `Duck.cs` ~1655, which in Rebuilt is multiplied by a particle setting), and a ragdoll. The game has no
  blood or gibs.
- **Muzzle flash**: an 11x10 `smallFlare` sprite starts at alpha 1.5 and loses 0.5 per tick, so it is **visible for 3
  frames (~50 ms)** (`Gun.cs:156, 257-260, 579`). The gun **kicks** back with `kick=1` decaying 0.2 per tick, about 5
  frames (`Gun.cs:375-508`). An overheated barrel loops a smoke sprite (puff 3 frames, loop 6, finish 4).
- **Grenade**: a 4-frame fuse delay, then **20 shrapnel bullets** in a ring, a screen flash 1.3, darkening of the
  game layer, and an explode SFX (`GrenadeExplosion.cs`).
- **Round end**: after the last kill the round keeps running for **about 3.3 s** (`_roundEndWait` goes from 1 to 0 at
  0.005 per tick), then fades out at 0.04 per tick (~0.4 s). Between rounds a **Highlights** replay system feeds the
  "TV show" intermission (`GameMode.cs:593-602`, `Highlights.cs`). Round start uses a 3-"ding" countdown.

### 1.5 Readability
- One-hit kills and small sprites mean the background has to stay out of the way. Backgrounds are separate classes
  (`Backgrounds/CityBackground.cs` etc.) on their own parallax layers [code]. Contrast values: [not verified].
- Strong camera framing keeps every duck on screen at all times (FollowCam) [code].

### 1.6 What reviewers single out
- The feel comes from speed and reflexes, not spectacle: Destructoid (Steven Hansen) wrote "It's not the assortment
  of weapons that is fun, it's the quick reflexes" [3rd, via Wikipedia].
- DualShockers praised the depth of combat and controls. Criticisms were inconsistent level design, a weak
  single-player mode and a learning curve [3rd, via Wikipedia].
- I found no review that praises the art for itself. The praise is all about feel and controls.

---

## 2. ROUNDS (Landfall, April 2021)

Background [3rd]: a 1v1 rogue-lite shooter where the loser of each point picks an upgrade card. Steam shows 96%
positive from about 27k reviews; Metacritic 8.1. It is built in Unity (the BepInEx/Thunderstore mod ecosystem
confirms this). https://store.steampowered.com/app/1557740/ROUNDS/ ,
https://thunderstore.io/c/rounds/p/BepInEx/BepInExPack_ROUNDS/

### 2.1 Rendering
- **Vector/flat shapes, not pixel art.** It uses a Unity orthographic camera. The **player body is drawn by a
  particle system** (`PlayerSkinParticle.cs`: the body colour lives on `ParticleSystem` particles). That is where the
  wobbly, lumpy blob outline comes from [code; the visual reading is my inference].
- **Camera is static per map and zooms to fit it**: `orthographicSize` lerps toward `Map.size` (default 20) at 5x per
  second (`CameraZoomHandler.cs`) [code]. It does not follow the players.
- **Global time runs at 0.85 speed**: `TimeHandler.baseTimeScale = 0.85f`. Separate curves slow time down at game
  over and speed it up at round start [code].
- Internal resolution: none, since the game is vector [n/a]. Player size as a fraction of screen height:
  [not verified], because it is set in the prefab.

### 2.2 Character art
- **Teams are told apart by colour only**: `PlayerSkin` holds `color`, `backgroundColor`, `winText` and
  `particleEffect` per team (`PlayerSkin.cs`, `PlayerSkinBank.cs`). The base game pits **orange vs blue**
  (`PointVisualizer.orangeBall`/`blueBall`) [code]. A **face customizer** adds identity [3rd, Steam page].
- Outline and colour count: [not verified] (flat colours, no rip).

### 2.3 Animation
- Procedural and physics-driven, with no frame-by-frame character animation found. The body is a particle blob.
  Frame counts do not apply [code + inference].
- **Damage blink**: the body particles are set to `Color.white*0.95`, at most once every 0.1 s
  (`PlayerSkinHandler.TakeDamageBlink`, `PlayerSkinParticle.BlinkColor`) [code].

### 2.4 Juice [code]
- **Directional, spring-damped screen shake** (`Screenshaker.cs`: spring 100, damper 100, shakeforce 10). Every source
  pushes the camera **along the direction of the event**:
  - gun fire: `transform.up * shake` (`Gun.cs`)
  - projectile hit: `forward * damage * shake` (`ProjectileHit.cs`)
  - landing: `Vector2.down * ...` (`CharacterData.cs`)
  - death: `deathDirection.normalized * 3` (`HealthHandler.cs:329`)
  - block: random unit vector * 1
  - card pick: the card's travel direction * 2
- **Shake is halved when there are more than 2 players** (`LowerScreenshakePerPlayer.cs`).
- UI has its own separate shake (`AddUIGameFeelOverTime(10, 0.1-0.2 s)`), used on point and round banners.
- **Hit-stop exists but is never called**: `TimeHandler.HitStop()` would freeze for 0.3 s, but a GitHub code search
  of the decompile finds only the definition, with no caller [code; the search index could be incomplete].
- **Death**: the player object is disabled and a `DeathEffect` particle burst plays **in the victim's colour, aimed
  along the kill velocity** (minimum speed 30) (`DeathEffect.PlayDeath`). No gibs.
- **Point/round presentation**: about 0.35-0.45 s after the kill, big **orange and blue balls** appear with UI shake.
  On a round win the winner's ball **scales to 900 px and fills the screen as a colour wipe**, followed by a slow-down
  curve, the new map and a speed-up curve. A point transition takes about 1 s + 0.5 s + 0.3 s
  (`GM_ArmsRace.cs:187-246`, `PointVisualizer.cs`). One mod page describes the base KO as "the screen abruptly fades
  to black" and adds its own cinematic slow-mo/zoom KO [3rd]
  (https://thunderstore.io/c/rounds/p/naccel_inc/RoundsCinematicKO/).

### 2.5 Readability
- With only two colours (orange vs blue) the screen stays readable even when it is "filled with utter madness"
  [3rd, GFinity].
- Map backgrounds are described as colourful and geometric [3rd]. Measured contrast: [not verified].
- Criticisms: **photosensitivity/epilepsy warnings**, FPS drops with heavy card stacks, hit-registration complaints
  [3rd, Steam review aggregation https://vaporlens.app/app/1557740/rounds.md].

### 2.6 What players single out
- "simple but stylish visuals", "minimalist graphics", fast and chaotic, smooth [3rd, vaporlens].
- I found no professional review that analyses the art [not verified].

---

## 3. Stick Fight: The Game (Landfall, September 2017)

Background [3rd]: a physics-based fighting game for 4 players. The stick figures come in **red, yellow, green and
blue**. Falling off the map counts as a death. Reviewers compare it to early-2000s stick-figure Flash animation.
https://en.wikipedia.org/wiki/Stick_Fight:_The_Game , https://store.steampowered.com/app/674940/

### 3.1 Rendering
- **Unity, 3D rigidbodies constrained to a side view with an orthographic camera** [code: `Rigidbody` (3D)
  throughout, and `Camera.orthographicSize` in `DynamicCam.cs`]. Flat and vector-like, not pixel art.
- **Camera**: the code contains a `DynamicCam` that zooms orthoSize between 5 and 10 based on how far apart the hips
  are, with 10 outside fights [code]. A separate community mod is also named "DynamicCam"
  (https://github.com/z7572/DynamicCam), which suggests the retail camera is effectively static and frames the whole
  map [not verified].
- **Screen shake is a physics rigidbody on the camera rig that rocks and springs back** with a torque toward facing
  right (`ScreenshakeHandler.cs`). Shake input is scaled by a user **Options slider** (`OptionsHolder.shake * 0.01`) and
  damped when the rig is already moving fast [code].
- The camera background colour lerps between per-map colours (`CameraColor.cs`) [code].

### 3.2 Character art
- Stick figures with player colour as the main identifier. When a player is damaged, the body turns **pure red** for
  0.1 s (`SetColorWhenDamaged.cs`: `sinceDamage < 0.1` swaps in a red material) [code]. The win text is drawn in the
  winner's colour [code `GameManager.cs:543`].
- Size on screen: [not verified] (prefab value).

### 3.3 Animation
- **Fully procedural "active ragdoll"** [dev, indirect]: Landfall says its TABS animation system is "similar to" how
  it handled animation in Stick Fight. Torque is applied to the legs from animation curves to make a walk cycle, with
  step, standing and balance handlers. https://gamedeveloper.com/design/how-landfall-games-finds-the-fun-in-physics-engines
- Reviewers: "Procedurally generated animations ... allow their movements to cover a wide range of positions", and
  arms and weapons swing with recoil instead of following fixed frames [3rd, Save or Quit https://saveorquit.com/?p=25949].
  Nintendo World Report: "well animated with floaty jump physics" [3rd].
- Frame counts do not apply.

### 3.4 Juice [code]
- **Directional shake on every action**:
  - punch: `aimDir.forward * force * 0.01-0.02` (`PunchForce.cs:157, 207`)
  - punch sound: `15 * forward * 0.02` (`PunchForce.cs:287`)
  - firing: `aimPosition.forward * 0.3` (`Fighting.cs:280, 580`)
  - lasers: the beam direction
  - thrown weapon impact: the impact velocity
  - black hole: a continuous random shake
- **Hit-stop defined but unused**: `PunchForce.HitStop()` sets `Time.timeScale = 0`, but nothing in `PunchForce.cs`
  starts it, and a code search finds no other caller [code].
- Punch, damage, parry and ground-collision particle systems sit on every character (`PunchForce.cs`).
- **Round end**: the winner's colour text with a random victory line, a random win sound, and a **crown** on the
  winner. Then **time eases to 0** (`managerTime` lerps toward 0 at 3x per second, roughly 1.5 s to reach 0.01). The
  old map flies off (constant force) and the next map swooshes in after about 1.1 s. The **countdown freezes time for
  1 s** (`GameManager.cs:543-552, 652-680, 750, 1008-1012`). Rigidbodies switch to interpolation whenever time scale
  is not 1, so slow motion stays smooth (`TimeHandler.cs`).

### 3.5 Readability
- 4 saturated player colours on simple maps. "very simple, yet clear visuals" [3rd, GamePressure];
  "The graphics are very simple" but "never ugly to look at" [3rd, Save or Quit]. Measured contrast: [not verified].
- No health bar is shown; damage reads through the red flash and the knockback [3rd + code].

### 3.6 What reviewers single out
- Fluid physics animation: "everything is smoother and more fluid than a pixel-art game" (Save or Quit) [3rd].
  Goofy, simple but smart, deaths within the first 5 seconds [3rd, via Wikipedia].
- Criticisms: no tutorial, a single mode, no button rebinding [3rd].

---

## 4. Cross-game patterns

1. **None of the three uses per-hit hit-stop.** Duck Game has no freeze code at all. Both Landfall games wrote a
   `HitStop` coroutine (0.3 s in ROUNDS) and then left it uncalled. In fast party games, freeze frames hurt more
   than they help when many hits overlap. That is a reason to keep Barnyard's hit-stop short and reserve it for
   heavy hits and KOs. (This is an inference from absent call sites.)
2. **Shake is directional and physically damped in both Landfall games** (a spring or rigidbody, pushed along the
   shot, punch or kill vector). It is scaled down for more players (ROUNDS) or by a user slider (Stick Fight).
   Duck Game uses no shake at all and relies on rumble plus an opt-out flash.
3. **Deaths are told in the victim's colour**: Duck Game uses 8 palette-matched feathers, ROUNDS a particle burst in
   the skin colour aimed along the kill vector. Stick Fight puts the winner's colour on the win text and the crown.
4. **Player identity comes first from colour**, through 3-tone palette swaps (Duck Game) or 2-4 saturated team
   colours. Hats (Duck Game) and faces (ROUNDS) are a secondary layer.
5. **Damage flash is about 0.1 s** in a single flat colour (Stick Fight red for 0.1 s, ROUNDS near-white with a
   0.1 s re-trigger guard).
6. **Round-end beats run 1.5-3.5 s of real time**: Duck Game plays on for about 3.3 s and then fades, Stick Fight
   eases time to 0 over about 1.5 s, and ROUNDS shows a colour-ball wipe sequence of about 2-3 s.
7. **Animation economy**: Duck Game ships with a **1-frame idle, a 6-frame speed-scaled run and state-picked jump
   frames**, and gets its liveliness from physics (ragdoll, gun kick, held-item bob, feathers). The Landfall games
   skip frames entirely in favour of procedural motion.
8. **Camera**: Duck Game always frames every duck with a 60-90 unit margin. ROUNDS and (very likely) Stick Fight show
   the whole arena with a static camera.

## 5. Barnyard Baash comparison numbers (from the brief, not measured by me)
- An animal 16-24 px tall on a 270 px canvas is **5.9-8.9% of screen height**. A Duck Game duck is 22 units tall in a
  180-unit base view, which is **12.2%**, and up to about 15% when the camera is zoomed in. At the same art scale,
  Barnyard's fighters read **about 30-50% smaller on screen** than ducks, unless the camera zooms.
- In `src/autoload/juice.gd` I saw that hit-stop uses `STOP_SCALE 0.03` and shake uses trauma with `MAX_SHAKE 7 px`
  (2.6% of 270). I did not audit how either is used.

## 6. What we should match: measurable checks

| # | Check | Pass threshold | Evidence |
|---|---|---|---|
| 1 | Fighter body height as a share of the visible view height in a typical 4-player moment | **>= 10%** (aim 12%; Duck Game is 12-15%) | Duck Game 8x22 hitbox, 320x180 base view, 60-90 unit camera border [code+derived] |
| 2 | Camera keeps every living fighter inside the view with margin | margin **>= 1.5x fighter height** on every side, 100% of sim frames | Duck Game FollowCam border 60-90 units vs a 22-unit duck [code] |
| 3 | Each player identifiable by colour alone (silhouette fill, hat hidden) | 4 player tints pairwise ΔE2000 **>= 25**, and each **>= 15** from the dominant background colour | Duck Game palette personas, Stick Fight 4 colours, ROUNDS orange/blue [code/3rd] |
| 4 | Palette-swap discipline | every recolourable fighter uses **exactly 3 tones** (light, mid, dark) remapped per player | Duck Game `RecolorM(tex,c1,c2,c3)`; matches your 3-tone shading [code] |
| 5 | Run cycle | **>= 6 frames**, playback **6-12 fps scaling with speed** | Duck Game run frames 1-6, `0.1+0.1*v/max` per tick [code] |
| 6 | Airborne frames | separate **rising and falling** poses chosen by the sign of vertical velocity | Duck Game frame 0 when vSpeed<0, frame 2 otherwise [code] |
| 7 | Idle | **>= 1 frame**, plus secondary motion (held item or prop bob of 1 px synced to the animation). A 2-4 frame breathe loop beats the reference | Duck Game static idle + `holdOffY` bob [code] |
| 8 | Hit flash | whole fighter shows a flat flash colour for **0.08-0.12 s (5-7 frames at 60)**, with a re-trigger cooldown of 0.1 s or more | Stick Fight red 0.1 s, ROUNDS white with a 0.1 s guard [code] |
| 9 | Hit-stop budget | light hits **0-2 frames**, heavy hits/KOs **3-6 frames**; no more than **10% of match time** spent in hit-stop in a 4-bot `sim` run | All three games skip per-hit freeze; Landfall wrote and removed a 0.3 s one [code; inference] |
| 10 | Screen shake direction | shake impulse **points along the hit, shot or kill vector** (not purely random); return to rest within **<= 0.3 s** | ROUNDS `Screenshaker` spring/damper, Stick Fight rigidbody rig [code] |
| 11 | Shake scaling | peak shake **<= 2.5% of view height** per event; reduced (ROUNDS halves it) once 3-4 fighters are alive; user slider 0-100% | ROUNDS `LowerScreenshakePerPlayer`, Stick Fight `OptionsHolder.shake` [code] |
| 12 | Muzzle or impact flash | visible for **2-4 frames** (~33-67 ms), plus a weapon kick or recoil offset lasting **about 5 frames** | Duck Game flare 3 frames, kick 1 decaying by 0.2 per tick [code] |
| 13 | KO burst in the victim's colour | **>= 8 particles** tinted to the victim, initial direction biased along the kill vector | Duck Game 8 feathers, ROUNDS DeathEffect along velocity [code] |
| 14 | Round-end beat | last-kill-to-next-round in **1.5-3.5 s of real time**, including one slow-mo or ease-to-stop and a **winner-coloured** banner | Stick Fight ease-to-0 over ~1.5 s + coloured win text; Duck Game ~3.3 s; ROUNDS ball wipe [code] |
| 15 | Flash safety | every full-screen flash behind an opt-out setting; no more than **3 full-screen flashes per second** (WCAG 2.3.1) | Duck Game `Options.Data.flashing`; ROUNDS epilepsy complaints [code/3rd] |

## 7. What I could not find or verify
- **No sprite rips**: The Spriters Resource search returned nothing for any of the three games, so colour counts and
  outline styles are unverified for all of them. I did not open image rips, per the brief.
- **ROUNDS and Stick Fight on-screen character size, colours and outline**: these live in Unity prefabs and assets,
  not scripts. Unknown.
- **Duck Game retail vs Rebuilt differences**: persona colours past the first 8 and the particle multiplier are
  Rebuilt. I did not check the other values against a retail binary.
- **Background contrast numbers**: none measured for any game. Checks 3 and 11 give thresholds you can measure in
  your own build instead.
- **Stick Fight retail camera**: whether `DynamicCam` is active in retail is unconfirmed.
- **Developer statements on art direction**: none found for any of the three games (no GDC talk or art devlog
  surfaced). The only dev-sourced item is Landfall's physics-animation description.
- **"No hit-stop" in the Landfall games** rests on GitHub code search across third-party decompiles. A caller missing
  from the index is possible but unlikely; for Stick Fight I read `PunchForce.cs` in full.
- **Press quotes are second-hand in places**: the Destructoid and DualShockers quotes come via Wikipedia, and the
  CGMagazine review failed to load (redirect loop).
