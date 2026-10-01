class_name StagePigpen
extends Stage
## The pig pen. Mud slows everyone except the pig. The farmer's hose blasts a
## jet of water across the ground floor from one side.

var _hose_t := 16.0
var _hose_warn := -1.0
var _hose_on := 0.0
var _hose_dir := -1


func _init() -> void:
	id = &"pigpen"
	display_name = "THE PIG PEN"
	subtitle = "Mud is a lifestyle."
	music = "music_pigpen"
	sky = [Color("8cc9e8"), Color("f0e6c8")]
	prop_weights = {&"haybale": 2, &"pitchfork": 2, &"milk_pail": 2, &"egg": 2, &"pumpkin": 4, &"beehive": 2, &"horseshoe": 2}


func _layout() -> void:
	add_solid(Rect2(48, 224, 384, 62), "dirt")
	add_solid(Rect2(212, 206, 56, 18), "trough")
	add_platform(56, 128, 170, "fence")
	add_platform(352, 424, 170, "fence")
	add_platform(196, 284, 138, "wood")
	add_zone(Rect2(136, 221, 72, 4), &"mud", Color("5a3a22"))
	add_zone(Rect2(272, 221, 72, 4), &"mud", Color("5a3a22"))
	spawns = [Vector2(88, 224), Vector2(392, 224), Vector2(170, 224), Vector2(310, 224)]
	respawns = [Vector2(240, 80), Vector2(92, 120), Vector2(388, 120)]
	drop_xs = [92.0, 160.0, 240.0, 320.0, 388.0]


func external_force(f: Fighter) -> Vector2:
	if _hose_on <= 0.0:
		return Vector2.ZERO
	var c := f.center()
	if c.y > 176.0 and c.y < 226.0:
		return Vector2(_hose_dir * 1100.0 / f.weight(), -40.0)
	return Vector2.ZERO


func _hazard_tick(delta: float) -> void:
	_hose_t -= delta
	if _hose_t <= 0.0 and _hose_warn < 0.0 and _hose_on <= 0.0:
		_hose_dir = -1 if arena.rng.randf() < 0.5 else 1
		_hose_warn = 1.4
		Audio.sfx("hose_spray", -14.0, 0.6)
		Events.stage_event.emit(&"hose_warning", {"dir": _hose_dir})
	if _hose_warn >= 0.0:
		_hose_warn -= delta
		if _hose_warn < 0.0:
			_hose_on = 2.6
			Audio.loop_start("hose", "hose_spray", -2.0)
	if _hose_on > 0.0:
		_hose_on -= delta
		var x0 := 480.0 if _hose_dir < 0 else 0.0
		for i in 3:
			arena.fx.splash(Vector2(x0, arena.rng.randf_range(196.0, 214.0)), Color("9fd8ff"), 1)
		for p in arena.props:
			if is_instance_valid(p) and p.pst == Prop.PSt.FREE and p.global_position.y > 170.0:
				p.apply_central_force(Vector2(_hose_dir * 900.0 * p.mass, 0.0))
		if _hose_on <= 0.0:
			Audio.loop_stop("hose")
			_hose_t = arena.rng.randf_range(17.0, 21.0)


func _exit_tree() -> void:
	Audio.loop_stop("hose")


func _draw_stage_extra() -> void:
	for x0 in [136.0, 272.0]:
		draw_rect(Rect2(x0, 221, 72, 4), Color("4a2e1a"))
		draw_rect(Rect2(x0 + 2, 221, 68, 1), Color("7a5034"))
		var bub := int(_t * 2.0 + x0) % 7
		draw_rect(Rect2(x0 + 8 + bub * 8, 220, 2, 1), Color("8a6040"))
	if _hose_warn >= 0.0:
		var x := 470.0 if _hose_dir < 0 else 4.0
		if int(_hose_warn * 10.0) % 2 == 0:
			draw_rect(Rect2(x, 196 + fmod(_hose_warn * 60.0, 20.0), 2, 3), Color("9fd8ff"))
		draw_rect(Rect2(x - 2, 194, 8, 6), Color("3a8a3a"))
	if _hose_on > 0.0:
		var x_start := 480.0 if _hose_dir < 0 else 0.0
		var len := 480.0
		for row in 5:
			var y := 190.0 + row * 7.0 + sin(_t * 30.0 + row) * 1.5
			var seg := 18.0
			var k := 0.0
			while k < len:
				var xx := x_start + _hose_dir * (k + fmod(_t * 400.0, seg))
				draw_rect(Rect2(xx, y, 8, 2), Color(0.62, 0.86, 1.0, 0.8))
				k += seg


# ---------------------------------------------------------------- online mirror
## [base, hose side + jet on, hose warning]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	b.put_u8((1 if _hose_dir > 0 else 0) | (2 if _hose_on > 0.0 else 0))
	b.put_u8(net_q(_hose_warn))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var fl := ra.get_u8()
	_hose_dir = 1 if fl & 1 else -1
	_hose_on = 1.0 if fl & 2 else 0.0
	_hose_warn = net_dq(ra.get_u8())
	var rb := net_buf(b, 1)
	if rb != null:
		rb.seek(1)
		_hose_warn = net_blend(_hose_warn, net_dq(rb.get_u8()), k)
