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
| mud_puddle_flat.png | create_image_pixflux 64x16, forced mud palette | flat wide mud puddle seen from the side (not used: the code puddle reads better) | 594cbad7-629e-4897-9a95-12a03785679d |
