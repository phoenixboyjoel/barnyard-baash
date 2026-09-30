# PixelLab sources

Raw outputs from PixelLab (pixellab.ai), made through its MCP server in Claude Code on
2026-09-29 under Joel's Tier 2 ("Pixel Artisan") subscription. PixelLab's pricing page
states that Tier 2 allows commercial use and forbids training models on the output. The
terms are at https://pixellab.ai/termsofservice (not re-read for this log).

`tools/art/pixellab.py` crops these into `assets/art/pixellab/`. To change a sprite:
regenerate it in PixelLab, replace the raw file here, add a row below, rerun
`python tools/gen_art.py pixellab`.

Style references were the game's own generated art, padded onto transparent squares:
- **64 px set:** haybale, milk pail, pitchfork, the Hay Wagon's road sign, trampoline, tractor, giant pumpkin, leaf blower.
- **32 px set:** haybale, milk pail, pitchfork, leaf blower.

| Raw file | Tool | Prompt (item) | Job / object id |
|---|---|---|---|
| stall_door_closed.png | create_1_direction_object, sidescroller, 64 px style refs, 16-item pack | closed red wooden barn stall door, two leaves, white X bracing, front view | 05e6646b-e05f-4f89-ae40-43bba57a9d13 [0] |
| stall_door_open.png | same pack | open barn stall doorway, dark empty inside, wooden frame | same [1] |
| chalkboard.png | same pack | green school chalkboard in a wooden frame standing on two short legs | same [2] |
| notice_board.png | same pack | wooden notice board on two posts with three paper notes pinned on it | same [3] |
| shed.png | same pack | small grey corrugated tin tool shed with a red roof and a small door | same [4] |
| trophy.png | same pack | shiny gold trophy cup standing on a small square hay bale | same [5] |
| gate.png | same pack | white wooden farm gate between two brown posts, closed | same [6] |
| hanging_sign.png | same pack | blank wooden hanging sign board, two ropes going up (ropes cropped off) | same [7] |
| side_door.png | same pack | small wooden side door standing ajar, sky and grass visible | same [11] |
| nameplate.png | same pack | blank wooden nameplate board, long thin plank with two nails | same [12] |
| plaque.png, arrow_sign.png, lantern.png, toolbox.png | same pack | (unused so far) | same [8], [13], [14], [15] |
| scarecrow_small.png | create_1_direction_object, sidescroller, 32 px style refs, 64-item pack | tiny straw scarecrow training dummy on a thin wooden post, burlap sack head, blue shirt | 1b042604-f61a-4725-a63b-49c49b9b3d4b [0] |
| plaque_wood.png, plaque_blue.png, plaque_red.png | same pack | small horizontal blank wooden plaque (plain / painted blue / painted red) with two nails | same [1], [2], [3] |
| panel_frame.png | create_ui_asset 192x192, style ref: tractor | rustic barn-wood UI window frame, thin border of brown planks, nail in each corner, dark navy inside | 2fa6dcbe-8bf4-4701-8378-75469e619989 |
| panel_thin.png | create_ui_asset 192x192, style ref: tractor | minimal UI window frame, a very thin border only 5 px wide of one brown wooden plank strip, 1px dark outline, tiny nail in each corner, plain flat dark navy inside | f7494f14-c2c3-4e05-a0ed-652d0c76729d |
| wood_frame.png, ribbon.png, speech_sign.png, podium_mid.png, podium_tall.png, podium_short.png | create_1_direction_object, sidescroller, 48 px, style refs: our PixelLab nameplate, plaque, sign plank, stall door; 16-item "ui bits" pack | thin dark wood frame; red ribbon banner with forked ends; blank wooden speech sign with rounded corners; small / tall / short red barn podium block with white trim | f38a6c06-69d0-4b6a-8949-5eab3509eff1 [0], [3], [4], [5], [6], [7] |
| star.png, heart.png, button_round.png, haybale_icon.png, horseshoe.png, chalk_tag.png | same pack | small golden star badge, small red heart, small wooden round button, hay bale icon, horseshoe icon, blank green chalkboard tag (unused so far; [1], [2], [8], [15] came out blank and were not kept) | same [9] to [14] |
| barn_leaf.png | create_image_pro 240x270, style ref: stall_door_closed frame | one tall red barn door leaf seen straight on, vertical red planks, cream trim, big cream X brace, iron nails, flat simple pixel art, 1px dark outline, low detail | ea6ff8ab-6a3c-4bb8-8951-1952bfeef8e2 |
| wagon_bed.png | create_1_direction_object, sidescroller, 80 px, style refs: our PixelLab nameplate and red plaque; 16-item "wagon bed" pack | long low wooden hay wagon bed seen exactly from the side, no wheels, warm brown planks, two dark iron bands, open top | 741e8af3-d4c4-45e7-81a5-7e588b7c7564 [0] |
| lantern_small.png, crown.png | create_1_direction_object, sidescroller, 32 px, style refs: our PixelLab red and wood plaques; 64-item pack | tiny hanging barn lantern, dark metal cap with a ring, glowing yellow glass; tiny golden crown with three points and a small red gem | 87b52302-8575-4dd8-8f86-8f3f8e270c6d [0], [4] |
| sun.png | create_image_pro 48x48 (16 candidates), style ref: shed frame URL, style_copy detail+shading | a cheerful cartoon sun: round warm yellow disc with a lighter centre, short chunky triangular rays, flat simple pixel art, soft orange outline, no face | a6acbdc1-b773-40d8-accc-51b869b86e5f [0] |
| cloud_1.png to cloud_6.png | create_image_pro 80x40 (16 candidates), same style ref and style_copy | one fluffy white cartoon cloud, puffy bumps on top, flat bottom, pale blue shading underneath, soft light-blue outline (no black outline); vary shape, size and puffs | 64430777-ce09-496c-925b-4aa585ba8faf [0], [3], [5], [8], [13], [6] |
| silo.png | create_1_direction_object, sidescroller, 128 px, style ref: our red plaque; 4-candidate pack (two earlier create_image_pro tries, 588c6461 and 0a669386, filled the canvas edge to edge or drew labelled sheets, and were not kept) | one whole tall farm grain silo from the side: rounded grey dome, light grey-blue corrugated bands, small dark hatch, thin ladder, 1px dark outline, low detail. It came out squat, so the import repeats one corrugated band (VREPEAT) | 65fd4a82-e142-44bd-9dce-b950c10b4bdf [0] |
| mud_puddle_flat.png | create_image_pixflux 64x16, forced mud palette | flat wide mud puddle seen from the side (not used: the code puddle reads better) | 594cbad7-629e-4897-9a95-12a03785679d |
