extends Node

# All tunable combat/movement values live here.
# These are VARS (not const) so F9 hot-reload from data/combat.json works at runtime.
# Press F9 in-game to reload; print to Output panel shows what was applied.
# (F8 is reserved by Godot's editor for "Stop debugging" - don't rebind it.)
#
# Per-animal overrides come from AnimalDef Resource (resources/animals/*.tres).
# These values are the global defaults / fallbacks when an animal doesn't override.

const COMBAT_JSON_PATH := "res://data/combat.json"

# --- Movement ---
var GRAVITY: float = 1800.0
var APEX_HANG_SCALE: float = 0.45
var APEX_HANG_THRESHOLD: float = 80.0

var RUN_SPEED: float = 360.0
var WALK_SPEED: float = 180.0
var DASH_SPEED: float = 540.0
var DASH_DURATION: float = 0.12

var GROUND_ACCEL: float = 2400.0
var AIR_ACCEL_RATIO: float = 0.55

var JUMP_IMPULSE: float = -720.0
var AIR_JUMP_IMPULSE: float = -640.0
var AIR_JUMPS: int = 1

var FAST_FALL_SPEED: float = 1400.0
var FAST_FALL_THRESHOLD: float = 0.5

var COYOTE_TIME: float = 0.10
var JUMP_BUFFER: float = 0.12

# --- Combat ---
var KB_LIGHT_DEFAULT: float = 200.0
var KB_HEAVY_DEFAULT: float = 1100.0
var KB_RINGOUT_THRESHOLD: float = 1500.0
var HITSTUN_FRAMES_LIGHT: int = 6
var HITSTUN_FRAMES_HEAVY: int = 8
var HITSTUN_MAX_SECONDS: float = 0.12
var HITSTOP_HEAVY_SECONDS: float = 0.067   # 4 frames @ 60Hz on heavy connect

var MAX_KNOCKBACK_MULT: float = 4.0
var MAX_RUN_SPEED_MULT: float = 2.0
var MAX_PROJ_SPEED_MULT: float = 2.5

# --- Match ---
var STOCKS_DEFAULT: int = 2
var ROUNDS_TO_WIN: int = 3
var ROUND_SOFT_CAP_SECONDS: float = 60.0

# --- Stick deadzone ---
var STICK_DEADZONE: float = 0.22

# --- Props ---
var PROP_CHARGE_TIME: float = 0.6

# --- Button mapping (locked, do not hot-reload) ---
const BTN_JUMP := JOY_BUTTON_A
const BTN_PICKUP := JOY_BUTTON_B
const BTN_LIGHT := JOY_BUTTON_X
const BTN_HEAVY := JOY_BUTTON_Y

# --- F8 hot-reload ---

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_F9:
		reload_combat_json()

func reload_combat_json() -> void:
	var f := FileAccess.open(COMBAT_JSON_PATH, FileAccess.READ)
	if f == null:
		push_warning("[F9] data/combat.json not found")
		return
	var raw := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(raw)
	if not (parsed is Dictionary):
		push_warning("[F9] combat.json is not a valid JSON object")
		return
	var prop_names: Array = []
	for p in get_property_list():
		prop_names.append(p["name"])
	var count: int = 0
	for key in parsed.keys():
		if key in prop_names:
			set(key, parsed[key])
			count += 1
	print("[F9] Reloaded %d values from combat.json" % count)
