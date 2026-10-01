# Barnyard Baash

Barnyard Baash is a local-couch party brawler for 1 to 4 players plus CPUs, in the spirit of Stick Fight and Duck Game rather than Smash.

- **The fight.** Twenty dumb barnyard animals knock each other off eight farms using four buttons: jump, grab/throw, light attack, heavy attack. There are no health bars, no combos and no shields. Every hit shoves; fly past the edge of the screen and you fall.
- **Short rounds.** Rounds are one life each, first to five wins.
- **A new farm every round.** Every round is a different farm (14 of them). Most rounds also roll a wild rule (moon gravity, butter floors, one-hit wonders, junk fight...), and some are classic.
- **Perk cards, ROUNDS style.** After each round the losers each pick one of three perk cards (Big Bones, Second Wind, Gassy, Porcupine, Hard Hat, Egg Layer, and cursed ones like Glass Cannon). Perks stack for the rest of the match.
- **Farm weapons, Duck Game style.** Slingshots, leaf blowers, corn cannons and cream pies fall from the sky with the rest of the junk.
- **Revenge ghosts.** Knocked out of a round? You float back as a ghost of your animal and drop eggs on whoever is left.
- **The animals are ridiculous:**
  - the goose honks and steals your stuff;
  - the frog licks you across the screen;
  - the sheep sings everyone to sleep;
  - the skunk gasses the room;
  - the possum plays dead until you poke her;
  - the donkey plants his hooves and bucks everything that touches him;
  - the fox slips right through you and kicks you from behind;
  - the raccoon swipes whatever you're holding, and now it's his.
- **The chaos around the fight:**
  - Farm junk flies everywhere.
  - The farms fight back.
  - Every twenty-odd seconds a **Barnyard Happening** hits. The headliner: the farmer shows up, everyone has to FREEZE, and anyone who moves gets bagged.
- **The rest:** MC Hayseed, a rapping barn mouse, yells about all of it, and everyone can wear a silly hat.

Reference points:
- Stick Fight and Duck Game: quick rounds, instant chaos, pixel look.
- Ultimate Chicken Horse: rotating stages.
- Move or Die: rules that change under you.

It is deliberately not a competitive platform fighter.

**Status (2026-09-29): v0.15.0, "Twenty".** Fox and Raccoon join (20 animals). The wardrobe has a Mario Kart style grid of heads for animals, looks and hats. Keyboard is Space to jump with J K L (W A S D) or Z X C (arrows). Most things the game used to draw with code are now PixelLab sprites (`tools/art/pixellab/SOURCES.md`), including the title yard's sky and silo. v0.14 made the front end playable, Duck Game / Ultimate Chicken Horse style: a walkable title yard and a barn lobby with stalls, a wardrobe, headbutt signs, a training dummy and a hay wagon that starts the match. The animal sprites got a research-backed cleanup (`docs/art-process.md`) and the farm backdrops are muted so animals read. v0.13 added Mud Wallow, Animal Shuffle, the lasso and rake, and escalating sudden death.
- The game was revived on 2026-09-28 from the frozen May prototype (archived in `archive/prototype-2026-05/`) and expanded several times on 2026-09-29.
- The fox and the raccoon joined on 2026-09-29, for an even 20-animal select grid.
- Everything below exists and runs.
- It has not yet been played by humans with real gamepads; see "Verified, and how".

Full design, numbers and decision log: `docs/design.md`.

## Play it

- **Editor:** open `project.godot` (this folder) in Godot 4.6.2 and press F5. The studio default is Godot 4.5; this project needs 4.6.
- **Build:** `builds/windows/BarnyardBaash.exe` is a single-file Windows build (data embedded). Rebuild it with:

  ```
  godot --headless --path . --export-release "Windows Desktop" builds/windows/BarnyardBaash.exe
  ```

  Export templates for 4.6.2 are installed on this machine. `builds/` is gitignored.
- **Git:** this folder is a git repo (binaries in Git LFS). `main` holds the v0.5.0 baseline; everything since is on `big-update`.
- **After adding or regenerating assets or a new `class_name` script,** run `godot --headless --path . --import` once, or Godot will not see them.

Flow (the front end is playable, like Duck Game and Ultimate Chicken Horse):
1. **The yard (title).** Press any button and your animal drops in. Walk to a door and push UP: the barn is PLAY, the notice board HOW TO PLAY, the shed SETTINGS, the trophy RECORDS, the gate QUIT.
2. **The barn (lobby).** Everyone who joins bursts out of their stall door.
   - Push UP at your stall's dresser mirror for the wardrobe: animal, look, hat and team. HEAVY in the wardrobe spins for a random animal. JUMP on the animal, look or hat row shows them all at once as a grid of heads (Mario Kart style): move to try one on, JUMP keeps it, BACK undoes.
   - Jump into (or hit) the hanging signs to change the MODE, the FARM and FIRST TO.
   - Push UP at the chalkboard for all the House Rules.
   - Jump into (or hit) a stall's +CPU plaque to add a CPU there; hit -CPU to send it home. Each stall has a plank step up to the loft.
   - The scarecrow in the loft is a training dummy.
   - Everyone hops in the hay wagon to start: a 3 s countdown, and HEAVY goes now.
3. The match: a series of short rounds on rotating farms.
4. Results: Rematch, Change Animals (back to the barn) or Main Menu.

Leave the yard alone for 28 seconds with nobody joined and CPUs play a demo match. START leaves the barn.

### Playing online

**By barn code (works anywhere, also in the browser build):** the silo in the yard > PLAY ONLINE > HOST WITH A CODE gives a 5-digit barn code; friends pick JOIN WITH A CODE and type it. Players connect peer to peer over WebRTC after the matchmaker (`tools/signal`, a Cloudflare Worker) introduces them; no router settings. Host from the desktop exe when you can: a browser host's tab must stay in front or the game pauses for everyone. The desktop build needs `libwebrtc_native...dll` next to the exe (the export puts it there).

**By address (desktop, same Wi-Fi or a forwarded port):**

1. **Host:** walk to the silo in the yard and push UP, then HOST BY ADDRESS and GO TO THE BARN. Your couch players play as normal; the menu shows the address friends type in.
   - Friends on the same Wi-Fi use the home-network address shown (192.168.x.x).
   - Friends elsewhere use your public address. The game asks your router to open UDP port 24680 (UPnP); if the menu says the router didn't, forward that port by hand or have everyone join the same Tailscale or ZeroTier network and use its address.
2. **Join:** the silo, JOIN BY ADDRESS, type the host's address (a keyboard, or the on-screen keypad with a pad; add `:port` if the host changed it). You land in the host's barn: press JUMP to burst out of a free stall like anyone else. Several players can join from one machine.
3. **Leave:** a friend holds START (or Esc); in a match, a friend's pause menu has LEAVE GAME. A friend who drops mid-match is replaced by a CPU.

The host runs the game; friends see it about 100 ms behind plus their ping, and their own animal reacts after one round trip.

### Controls

| Action | Gamepad | Keys 1 (left side) | Keys 2 (right side) |
|---|---|---|---|
| Move / aim | Left stick or D-pad | W A S D (arrows too when Keys 2 is not playing) | Arrows |
| Jump (and swim) | A | Space | / or Numpad 0 |
| Grab / throw (hold to wind up) | B (or RB) | L, or C with the arrows (F or E when sharing) | , or Numpad 1 |
| Light attack (or use held junk) | X | J, or Z with the arrows (G when sharing) | . or Numpad 2 |
| Heavy attack (hold on the ground to charge) | Y | K, or X with the arrows (H when sharing) | M or Numpad 3 |
| Pause | Start | Esc | Esc |

Solo on a keyboard, both hands work either way round: W A S D with J K L, or the arrows with Z X C, and Space jumps. When two players share a keyboard, Keys 1 uses F G H so hands don't collide. Button hints show the keys for the side you last moved with.

Other inputs:
- Down + jump drops through wooden platforms.
- Down in the air fast-falls.
- Up or down while throwing lobs or spikes.
- In the yard and the barn, UP uses the door or station you stand at. In a panel, up/down picks a row, left/right changes it, GRAB closes it, and JUMP opens the grid (or closes the panel on DONE).
- F11 or Alt+Enter toggles fullscreen.

## What is in the game

| | |
|---|---|
| Animals (20) | Cow, Ram, Horse, Chicken, Pig, Goat, Goose, Llama, Bunny, Frog, Turkey, Cat, Sheep, Skunk, Possum, Dog, Donkey, Hedgehog, Fox, Raccoon. Each has its own weight, movement and four moves, mostly with a dumb signature: honk, spit, burrow, tongue grapple, puff up, zoomies, lullaby (sleep), stink cloud and fart jet, play dead then SURPRISE, dig up junk, plant and buck, spiky spin ball, slip through and kick from behind, snatch your stuff. 5 skins each. |
| Barnyard Happenings (9) | Mid-round events with a warning beat:<br>- **FARMER'S COMING!**: freeze or get bagged. Knock others into moving.<br>- **Barn Shuffle**: everyone swaps places.<br>- **Dinner Time**: the bell drags everyone into one pile.<br>- **King of the Hay**: hold the golden hay for an extra life and a crown.<br>- **Chicken Curse**: everyone is a chicken.<br>- Farm-specific: Lights Out, It's Raining Cows, Flood, Chicken Stampede.<br>Set to Off / Some / Lots in House Rules. |
| Modes (8) | Free-for-all, Party Mix (a different mode every round), Teams, Barnyard Chaos (a modifier every round and more Happenings), Golden Egg (keep-away), Barn Ball (soccer, Red Barn vs Blue Barn), Hot Potato (a ticking egg you pass by hitting), Mud Wallow (king of the hill in a puddle that keeps moving; pigs wallow faster) |
| Perk cards (21) | After each round the non-winners (the losing team, everyone on a draw) each pick one of three cards at the same time on their own controller. They stack for the match: Big Bones, Shrimpy, Springy Hooves, Beefcake, Second Wind, Hard Hat, Glider, Quarterback, Gassy, Porcupine, Chill Pill, Egg Layer, Speed Demon, Unbothered, Heavy Lander, Jetpack Hooves, Junk Magnet, Last Laugh, Lucky Clover, and two cursed cards (Glass Cannon, Bulldozer). House Rule: Off / Losers pick. |
| Farm weapons (6) | Slingshot (LIGHT fires 6 pebbles, aim up to lob), Corn Cannon (2 exploding popcorn shots), Leaf Blower (hold LIGHT: a wind cone that shoves everything, 3 s of gas), Cream Pie (throw it: PIED! and confused), Lasso (LIGHT throws a loop that YOINKS an animal back past you, 3 throws), Rake (lying still it is a trap: step on the tines and the handle hits you in the face, thrower included). They are about 16% of junk drops on every farm; the dog can dig them up. |
| Revenge ghosts | A knocked-out animal floats back as a see-through ghost for the rest of the round: LIGHT drops an egg (3.2 s cooldown), HEAVY yells BOO and shoves anyone close. KOs from beyond count ("REVENGE!"). House Rule: On / Off. |
| Round modifiers (15) | Rolled per round in every mode (House Rule: Off / Some / Every round). On Some, round 1 and about a third of rounds are CLASSIC. The modifiers: Moon Pasture, Butter Floors, Heavy Hitters, One-Hit Wonders, Egg Rain, Tiny Tussle, Big Boys, Prop Storm, Junk Fight, Mirror Match, Hyper Hooves, Reverse Day, Bouncy Floors, Balloon Party, Hot Egg Hunt. |
| Farms (14 + 1) | The Barnyard (tractor), The Hayloft (droppable lantern, pits), The Pig Pen (mud, hose), Windmill Hill (sails, wind), The Duck Pond (swimming, lily pads, a catfish), The County Fair (trampolines, a prize wheel of bad ideas), Tornado Alley (a twister), Crop Circles (UFO abductions), The Chicken Coop (tight perches, hens lay eggs), The Silo (vertical catwalks over pits, pouring grain), The Orchard (tree branches, a ditch, a beehive), The Hay Wagon (a moving wagon: duck branches, jump signs), The Frozen Pond (all ice, falling icicles), The Pumpkin Patch (giant pumpkins, swooping crows), plus the Barn Ball pitch |
| Hats (19) | Cowboy, top hat, tiny hat, party hat, crown, flower crown, beanie, propeller cap, chef, viking, pirate, bucket hat, big bow, traffic cone, halo, straw hat, sombrero, pool float, rocker mane. Big hits knock them off. A look can come with a hat: Roxy's Keytar Queen look puts the rocker mane on. |
| Junk (21) | Haybale, pitchfork, milk pail, egg, pumpkin, beehive, horseshoe, rubber chicken (confuses), banana peel (trap), watermelon (seed burst), bowling ball (STRIKE), balloon (float), air horn (usable), firework, hot egg (timed bomb), golden egg, barn ball |
| Systems | Knockback plus rattle (hits taken make you fly further; a full meter makes you dizzy and grabbable), catches, team slaps, slime, confusion, sleep, stink, swimming, bounce pads, escalating sudden death, KO credit, awards, lifetime Barn Records, Animal Shuffle (house rule: a random new animal every round after the first), 34 between-round tips |
| CPUs | Three skill levels. They play every mode, use every animal's signature move, recover, grab dizzy and sleeping animals, and dodge the tractor, hose, twister, UFO, falling cows and stampedes. They freeze for the farmer (sometimes they panic) and go for the golden hay. |
| MC Hayseed | 308 lines across 105 situations, typed out with procedural babble |
| Presentation | 480x270 pixel art with integer scaling, palette-swap skins, hats, player-colour scarves and outlines, hitstop, screen shake, a slow-motion zoom on the match-winning knockout, controller rumble, KO blasts, impact words, victory dances, barn-door transitions, attract-mode demo |
| Audio | 242 sound effects and voices (twenty animal voice sets), 17 looping music tracks |
| Menus | A walkable title yard and a playable barn lobby (stalls with join doors, wardrobe mirrors, +CPU plaques, headbutt signs, a House Rules chalkboard with 13 settings, a training dummy, a hay wagon to start), pause (auto-pauses on controller disconnect), results, Barn Records, settings (volumes, fullscreen, shake, babble, outlines, rumble), 9-page How to Play |

Size on 2026-09-29:
- 77 GDScript files (about 16,500 lines).
- Python generators for all art, audio and fonts (about 23,100 lines).
- 242 WAV, 17 OGG, 138 PNG, 2 fonts.

## Verified, and how

Checked on 2026-09-28 and 2026-09-29 by running the game, not by reading code:

- **Every system in real matches.**
  - Headless 4-CPU matches (`--autotest=sim`) ran across all 14 farms, all 8 modes, the modifiers and all 18 original animals, with no script errors. The fox and raccoon (added later on 2026-09-29) were run in free-for-all, Golden Egg, Barn Ball, Hot Potato and Party Mix, with forced rakes and banana peels, and in a balance batch. `--junk=lasso,rake` forces specific drops, `--shuffle=1` and `--perks=0` set those house rules.
  - Every signature move was used by CPUs and logged in the sim report.
  - All nine Happenings were forced one at a time (`--event=`) and logged: warnings, starts, catches and crownings.
- **Balance.** Batches of 96 to 160 CPU matches through `tools/sim_batch.py`, and several tuning passes. Numbers are in `docs/design.md`.
- **Visuals.** Screenshots from windowed runs:
  - every farm and every Happening;
  - the lobby, House Rules, Barn Records and all How to Play pages;
  - results, the title, and the exported exe.

  A colour-sampling check confirmed sprites render their exact palette.
- **Menu flow from real input.** Simulated key presses drove Title, Rules, Lobby, a match, results and a rematch (v0.5 flow), and turned every How to Play page.
- **The exported Windows build** runs.

Not verified:

- **Real gamepads.** No controller was connected. Pad mapping, hot-plugging, rumble and the disconnect pause follow Godot's joypad API but are untested. Two players on one keyboard were not tested with real hands.
- **How anything sounds.** Every sound was generated and level-checked by numbers and spectrograms. Nobody has listened. Whether the honks, bleats, farts and the farmer's "HEY!" are funny is unknown.
- **Whether it is fun with people on a couch.** This includes whether FREEZE feels fair to humans (the CPUs freeze on a reaction timer). Balance comes from CPU-vs-CPU win rates, which measure how well the CPU plays each animal as much as the animal itself.
- **Loose ends.**
  - The attract-mode demo, Barn Records saving and the settings toggles were written and compile but were not exercised end to end.
  - The final-KO zoom was seen in the exported clip only, not in a human match.

## Layout

```
project.godot, export_presets.cfg, CLAUDE.md
src/
  main.gd / main.tscn     root; swaps screens; autotest harness
  autoload/               Events, Game (rules, players, settings, stats, records, demo, Party Mix),
                          Controls (devices, rumble), Audio, Juice, Art (sprites, hats, fonts), Announcer
  fighter/                Fighter (controller), FighterVisual, Animals (all twenty kits),
                          AiBrain (CPU), fighter.gdshader (palette swap, flash, outline)
  props/, combat/         Prop, Shockwave, EggBomb, BeeSwarm, Spit, Tongue, StinkCloud
  stage/                  Stage base, the eight farms plus the pitch, StageArt, hazards
  match/                  Match, ModeRules and the three party modes, Happenings (+ darkness.gdshader),
                          MatchHud, PauseMenu, FxLayer
  lobby/                  the playable front end: FrontEnd (a Match with nobody out), the yard and barn stages, lobby HUD, LobbyBrain, training dummy
  ui/                     rules (its row logic feeds the barn chalkboard), results, records, settings, how-to, HattedSprite, door transition
data/announcer.json       MC Hayseed's lines
assets/art, audio, fonts  everything generated by tools/ (see below); assets/art/pixellab is cut from PixelLab sources in tools/art/pixellab/raw
tools/                    gen_art.py (+ art/*), gen_audio.py (+ audio/*), gen_fonts.py, sim_batch.py
docs/design.md            design, numbers, decision log
archive/prototype-2026-05 the frozen May prototype (ignored by Godot)
```

## Tools

| Command (from this folder) | Does |
|---|---|
| `python tools/gen_art.py [animals animals:goose,cat props tiles stages ui hats events perks weapons lobby pixellab] [--preview DIR]` | Redraws sprites, hats, event art (the farmer), tiles, backgrounds, the barn lobby, the logo and MC Hayseed. `pixellab` re-cuts the PixelLab-made objects and UI frames (sources and prompts: `tools/art/pixellab/SOURCES.md`). How the sprites are kept clean: `docs/art-process.md` |
| `python tools/gen_audio.py [--only a,b] [--no-music]` | Resynthesizes every sound and music track (about 2.5 minutes for everything) |
| `python tools/gen_fonts.py` | Rebuilds the two pixel fonts (TTF) |
| `python tools/check_sprites.py` | Checks every animal sheet against the skin shader's rules (every colour recolourable, 22 slots). Run it after regenerating animals |
| `python tools/touchup_kit.py OUT cow chicken` | Exports key frames (1x and 8x) and each animal's exact palette for touch-ups in Aseprite or PixelLab |
| `python tools/touchup_apply.py cow idle_0 edited.png --preview DIR` | Brings a touched-up frame back: shrinks to 1x, snaps to the palette, checks the silhouette, and saves it as an override the generator uses (`tools/art/touchup/`) |
| `tools/net_pair.sh OUT SECONDS "HOST_KEYS" "CLIENT_KEYS"` | Runs a host and a client side by side and screenshots both (`NET_MODE=code` for barn codes through `npm run dev` in `tools/signal`) |
| `tools/web_push.sh ITCH_USER/GAME_SLUG` | Builds the browser version and uploads it to itch.io with butler |
| `python tools/sim_batch.py --matches 96 --jobs 8` | Runs CPU matches in parallel and prints win rate per animal and round length per farm. `--with fox` puts one animal in every match |
| `godot --headless --path . --fixed-fps 60 -- --autotest=sim --cpus=4 --seconds=120` | One simulated match with a stats report, the signature moves used and every Happening |

Autotest flags for the sim command:
- Setup: `--stage=`, `--mode=` (including `party`), `--animals=cow,goose,...`, `--skins=`, `--hats=1`, `--level=0-2`, `--modifier=`, `--seed=`.
- Happenings: `--event=farmer` forces one Happening every few seconds; `--events=0-2` sets the level.
- Rules: `--stocks=`, `--rounds=`.
- Output: `--trace=1`, `--shots=DIR` (windowed).
- Junk and rules: `--junk=lasso,rake`, `--shuffle=1`, `--perks=0`, `--bggrade=0` (backdrop grade off, for comparisons).
- Front end: `--autotest=flow --keys=0.8:space,1.6:a:0.9,3.0:w` drives the yard and barn with key presses (a third field holds the key); `--fe_at=x,y` places player 1 in the barn.

Python needs numpy and Pillow; fontTools for the fonts.

## Asset provenance

Every sprite, hat, tile, background, sound, music track and font was generated by code in `tools/`, written by Claude (Anthropic) on 2026-09-28 and 2026-09-29. There are no third-party assets. The sheep's lullaby is an original melody, written to avoid quoting Brahms. Before a store release, record these in the asset registry as AI-assisted original work.

## History and other copies

- `archive/prototype-2026-05/`: the May prototype, its freeze note (frozen 2026-05-05), and the reconstructed May design.
- `C:\Users\phoen\OneDrive\Desktop\Phoenix Feather Studios Projects\Barnyard Baash`: legacy copy of the prototype. Read-only for agents.
- `C:\PFS\_intake\pfs-projects-root\Barnyard Baash`: staging copy of the prototype left from the migration.
