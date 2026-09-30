class_name AnimalDef
extends RefCounted
## Stats and moves for one animal. Built by Animals.get_def(). Move
## dictionaries are read-only at runtime.

var id: StringName
var display_name: String
var tagline: String
var blurb: String
var body_size := Vector2(18, 16)
var weight := 1.0
var run_speed := 110.0
var ground_accel := 900.0
var ground_friction := 1100.0
var air_accel := 620.0
var air_friction := 180.0
var jump_v := -300.0
var air_jump_v := -270.0
var air_jumps := 1
var gravity := 800.0
var fall_speed := 330.0
var fast_fall_speed := 430.0
var glide := false
var glide_speed := 55.0
var wall_cling := false
var mud_immune := false
var sure_footed := false
var moves: Dictionary = {}
var voice_attack := ""
var voice_attack_count := 1
var voice_ko := ""
var voice_select := ""
var rating: Dictionary = {}
var hold_height := 18.0
var particle_color := Color.WHITE
var thief := false
var prop_bat_mult := 1.0
var swimmer := false
var heavy_word := ""
var mouth := Vector2(14, -10)
## Immune to skunk clouds.
var stink_immune := false
## Multiplier on knockback taken from thrown junk (the sheep's wool).
var prop_kb_mult := 1.0
## Multiplier on prop throw speed.
var throw_mult := 1.0
## Seconds before a thrown prop hits you in which a grab press still catches it.
var catch_window := 0.2
## Standing still on the ground trims the knockback it takes.
var stubborn := false
## Grabbing it hurts.
var spiky := false
## Steps right over banana peels and armed rakes (the fox).
var light_footed := false
