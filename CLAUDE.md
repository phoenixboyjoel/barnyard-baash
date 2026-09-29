# Barnyard Baash (project rules)

Godot 4.6 couch party brawler. Start with `README.md`; numbers and decisions are in `docs/design.md`.

- Search `C:\PFS\library` before writing new code (studio rule). Copied cards carry a `pfs:` stamp.
- Art, audio and fonts are generated. Edit `tools/art/*.py`, `tools/audio/*`, `tools/gen_fonts.py` and rerun the generator. Never hand-edit PNG/WAV/OGG outputs.
- Test without a human: `godot --headless --path . --fixed-fps 60 -- --autotest=sim ...`, `--autotest=screen`, `--autotest=flow --keys=...` (see README), and `python tools/sim_batch.py` for balance. Autotest never writes the player's save.
- Never set `Engine.time_scale` to 0: moving platforms turn fighters into NaN. Hitstop uses `Juice.STOP_SCALE`.
- Hit detection is rect overlap per physics tick, not Area2D. New attacks are data in `src/fighter/animals.gd`; special behaviour is a `special` string handled in `fighter.gd`.
- Static typing everywhere. `:=` on a Variant fails to compile; type loop variables over untyped arrays.
- `archive/` is ignored by Godot (`.gdignore`) and holds the May prototype. Do not build on it.
