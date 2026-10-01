class_name StageDuckPond
extends Stage
## A pond between two grassy banks. Water is swimmable (jump to paddle up),
## lily pads sink under weight, and a giant catfish lunges at whoever floats.

const WATER := Rect2(150, 222, 180, 40)

var _pads: Array[Dictionary] = []
var _fish_t := 15.0
var _fish_warn := -1.0
var _fish_x := 240.0
var _fish_leap := -1.0
var _fish_hit: Array = []
var _fish_tex: Texture2D
var _pad_tex: Texture2D


func _init() -> void:
	id = &"duckpond"
	display_name = "THE DUCK POND"
	subtitle = "Something big lives in there."
	music = "music_duckpond"
	sky = [Color("7cc8f0"), Color("e8f6ea")]
	prop_weights = {&"rubber_chicken": 4, &"balloon": 2, &"egg": 2, &"watermelon": 2, &"haybale": 1, &"banana_peel": 2, &"bowling_ball": 1, &"horseshoe": 2, &"pitchfork": 1}


func _layout() -> void:
	add_solid(Rect2(40, 214, 110, 70), "grass")
	add_solid(Rect2(330, 214, 110, 70), "grass")
	add_solid(Rect2(150, 262, 180, 20), "dirt")
	add_platform(104, 196, 190, "wood")
	add_platform(340, 420, 150, "wood")
	for x in [205.0, 240.0, 275.0]:
		var body := add_moving_platform(22.0, Vector2(x, 219.0), "lily")
		_pads.append({"body": body, "x": x, "sink": 0.0})
	waters.append(WATER)
	spawns = [Vector2(80, 214), Vector2(400, 214), Vector2(150, 190), Vector2(380, 150)]
	respawns = [Vector2(240, 70), Vector2(95, 120), Vector2(385, 110)]
	drop_xs = [90.0, 150.0, 240.0, 330.0, 390.0]
	_fish_tex = Art.tex("res://assets/art/stages/catfish.png")
	_pad_tex = Art.tex("res://assets/art/stages/lily_pad.png")


func _physics_process(delta: float) -> void:
	# an online client gets each pad's sink from the host (net_apply)
	if arena != null and not Net.mirroring():
		for pad in _pads:
			var body: AnimatableBody2D = pad["body"]
			var loaded := false
			for f in arena.fighters:
				if f.is_on_floor() and absf(f.global_position.x - body.position.x) < 13.0 and absf(f.global_position.y - body.position.y) < 4.0:
					loaded = true
			var sink: float = pad["sink"]
			sink = move_toward(sink, 9.0 if loaded else 0.0, (14.0 if loaded else 6.0) * delta)
			pad["sink"] = sink
	_place_pads()
	super._physics_process(delta)


func _place_pads() -> void:
	for pad in _pads:
		var body: AnimatableBody2D = pad["body"]
		body.position = Vector2(float(pad["x"]) + sin(_t * 1.3 + float(pad["x"])) * 1.5, 219.0 + float(pad["sink"]))


func _hazard_tick(delta: float) -> void:
	_fish_t -= delta
	if _fish_t <= 0.0 and _fish_warn < 0.0 and _fish_leap < 0.0:
		_fish_warn = 1.4
		_fish_x = arena.rng.randf_range(WATER.position.x + 20.0, WATER.end.x - 20.0)
		for f in arena.fighters:
			if f.in_water and f.is_alive():
				_fish_x = clampf(f.global_position.x, WATER.position.x + 20.0, WATER.end.x - 20.0)
				break
		Audio.loop_start("bubbles", "bubbles", -6.0)
		Events.stage_event.emit(&"catfish_warning", {})
	if _fish_warn >= 0.0:
		_fish_warn -= delta
		if arena.rng.randf() < 0.4:
			arena.fx.splash(Vector2(_fish_x + arena.rng.randf_range(-10, 10), WATER.position.y), Color("cfefff"), 1)
		if _fish_warn < 0.0:
			Audio.loop_stop("bubbles")
			_fish_leap = 0.0
			_fish_hit.clear()
			Audio.sfx("catfish_leap")
			arena.fx.splash(Vector2(_fish_x, WATER.position.y), Color("cfefff"), 16)
	if _fish_leap >= 0.0:
		_fish_leap += delta
		var r := Rect2(_fish_x - 22.0, WATER.position.y - 40.0, 44.0, 70.0)
		if _fish_leap < 0.45:
			for f in arena.fighters:
				if f in _fish_hit or not f.hittable_by(-1):
					continue
				if r.intersects(f.hurt_rect()):
					_fish_hit.append(f)
					f.receive_hit(-1, 640.0, Vector2(arena.rng.randf_range(-0.25, 0.25), -1.0).normalized(), 2, true, f.center(), "catfish_gulp", 0.0, &"hazard")
					arena.fx.text_pop(f.center() + Vector2(0, -16), "GULP!", Color("9fe8ff"), true)
		if _fish_leap > 1.0:
			_fish_leap = -1.0
			_fish_t = arena.rng.randf_range(15.0, 21.0)
			arena.fx.splash(Vector2(_fish_x, WATER.position.y), Color("cfefff"), 12)
			Audio.sfx("splash")


func _exit_tree() -> void:
	Audio.loop_stop("bubbles")


func _draw_stage_extra() -> void:
	for pad in _pads:
		var body: AnimatableBody2D = pad["body"]
		var p := body.position
		if _pad_tex != null:
			draw_texture(_pad_tex, Vector2(p.x - 12.0, p.y - 1.0))
		else:
			draw_rect(Rect2(p.x - 11.0, p.y - 1.0, 22.0, 4.0), Const.INK)
			draw_rect(Rect2(p.x - 10.0, p.y, 20.0, 2.0), Color("5fb043"))


func _draw_fg_extra(canvas: Node2D) -> void:
	if _fish_leap >= 0.0:
		var h := sin(clampf(_fish_leap / 1.0, 0.0, 1.0) * PI) * 64.0
		var fp := Vector2(_fish_x, WATER.position.y + 20.0 - h)
		if _fish_tex != null:
			var fw := _fish_tex.get_width() / 2.0
			var frame := 0 if _fish_leap < 0.5 else 1
			canvas.draw_texture_rect_region(_fish_tex, Rect2(fp - Vector2(fw * 0.5, _fish_tex.get_height() * 0.5), Vector2(fw, _fish_tex.get_height())), Rect2(frame * fw, 0, fw, _fish_tex.get_height()))
		else:
			canvas.draw_circle(fp, 16.0, Const.INK)
			canvas.draw_circle(fp, 15.0, Color("6a7a5a"))
			canvas.draw_rect(Rect2(fp + Vector2(-8, -4), Vector2(16, 8)), Color("2a1a1a"))
	var w := WATER
	canvas.draw_rect(Rect2(w.position.x, w.position.y, w.size.x, w.size.y), Color(0.3, 0.62, 0.85, 0.42))
	var x := w.position.x
	while x < w.end.x:
		var yy := w.position.y + sin(_t * 3.0 + x * 0.15) * 1.0
		canvas.draw_rect(Rect2(x, yy, 5.0, 1.0), Color(0.85, 0.95, 1.0, 0.8))
		x += 7.0


# ---------------------------------------------------------------- online mirror
## [base, three pad sinks, catfish leap time and x]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	for pad in _pads:
		b.put_u8(clampi(roundi(float(pad["sink"]) * 20.0), 0, 255))
	b.put_u8(net_q(_fish_leap, 200.0))
	net_put_x(b, _fish_x)
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var rb := net_buf(b, 1)
	for pad in _pads:
		var s := ra.get_u8() / 20.0
		if rb != null:
			s = lerpf(s, rb.get_u8() / 20.0, k)
		pad["sink"] = s
	_fish_leap = net_dq(ra.get_u8(), 200.0)
	_fish_x = net_get_x(ra)
	if rb != null:
		_fish_leap = net_blend(_fish_leap, net_dq(rb.get_u8(), 200.0), k)
	_place_pads()
	refresh_moving_nav()
