class_name StageCoop
extends Stage
## Inside the chicken coop: tight perches stacked close together, and two
## hens in the nesting boxes who keep laying eggs into the fight.

const NESTS: Array[Vector2] = [Vector2(128, 184), Vector2(352, 184)]

var _lay_t := 5.0
var _lay_anim: Array[float] = [0.0, 0.0]
var _hen_tex: Texture2D


func _init() -> void:
	id = &"coop"
	display_name = "THE CHICKEN COOP"
	subtitle = "Mind the hens."
	music = "music_coop"
	sky = [Color("6a4630"), Color("a86e44")]
	prop_weights = {&"egg": 6, &"rubber_chicken": 3, &"haybale": 2, &"milk_pail": 1, &"pitchfork": 1, &"horseshoe": 1, &"beehive": 1}


func _layout() -> void:
	add_solid(Rect2(64, 226, 352, 60), "planks")
	add_platform(88, 168, 184, "wood")
	add_platform(312, 392, 184, "wood")
	add_platform(176, 304, 142, "beam")
	add_platform(64, 144, 104, "beam")
	add_platform(336, 416, 104, "beam")
	add_platform(200, 280, 64, "beam")
	spawns = [Vector2(110, 226), Vector2(370, 226), Vector2(200, 226), Vector2(280, 226)]
	respawns = [Vector2(240, 40), Vector2(104, 80), Vector2(376, 80)]
	drop_xs = [110.0, 200.0, 240.0, 280.0, 370.0]


func _after_layout() -> void:
	_hen_tex = Art.tex("res://assets/art/stages/coop_hen.png")


func _hazard_tick(delta: float) -> void:
	for i in 2:
		_lay_anim[i] = maxf(0.0, _lay_anim[i] - delta)
	_lay_t -= delta
	if _lay_t > 0.0:
		return
	_lay_t = arena.rng.randf_range(6.0, 9.0)
	var eggs := 0
	for p in arena.props:
		if is_instance_valid(p) and p.kind == &"egg":
			eggs += 1
	if eggs >= 4:
		return
	var i := arena.rng.randi() % 2
	_lay_anim[i] = 0.7
	var n := NESTS[i]
	var e := arena.spawn_prop(&"egg", n + Vector2(0, -14))
	e.linear_velocity = Vector2(arena.rng.randf_range(-70.0, 70.0), -170.0)
	Audio.sfx("hen_lay", -4.0)
	arena.fx.feathers(n + Vector2(0, -8), 3)
	Events.stage_event.emit(&"hen_lay", {})


func _draw_stage_extra() -> void:
	for i in 2:
		var n := NESTS[i]
		if _hen_tex == null:
			draw_rect(Rect2(n + Vector2(-8, -12), Vector2(16, 12)), Color("f6f3ec"))
			continue
		var w := _hen_tex.get_width() / 2
		var h := _hen_tex.get_height()
		var fr := 1 if _lay_anim[i] > 0.0 else 0
		var bob := -1.0 if fr == 0 and int(_t * 1.5 + i) % 2 == 0 else 0.0
		draw_texture_rect_region(_hen_tex, Rect2(n + Vector2(-w * 0.5, -h + bob), Vector2(w, h)), Rect2(w * fr, 0, w, h))


# ---------------------------------------------------------------- online mirror
## [base, which hen is laying]
func net_pack() -> Array:
	var a := super.net_pack()
	a.append(PackedByteArray([(1 if _lay_anim[0] > 0.0 else 0) | (2 if _lay_anim[1] > 0.0 else 0)]))
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var fl := ra.get_u8()
	for i in 2:
		_lay_anim[i] = 0.7 if fl & (1 << i) else 0.0
