class_name StageFair
extends Stage
## The county fair: trampolines, a bouncy castle, and a prize wheel that
## spins every so often and dumps a random rule on everyone for a while.

const WHEEL_EFFECTS: Array[Dictionary] = [
	{"id": &"low_grav", "name": "MOON JUMP", "desc": "Low gravity!"},
	{"id": &"fast", "name": "TURBO", "desc": "Everything speeds up!"},
	{"id": &"big", "name": "BIG BOYS", "desc": "Everybody's huge!"},
	{"id": &"tiny", "name": "SHRINK RAY", "desc": "Everybody's tiny!"},
	{"id": &"prop_rain", "name": "PRIZE RAIN", "desc": "Free junk for everyone!"},
	{"id": &"butter", "name": "BUTTER", "desc": "The floor is butter!"},
	{"id": &"reverse", "name": "TOPSY TURVY", "desc": "Controls reversed!"},
	{"id": &"balloons", "name": "BALLOON BONANZA", "desc": "Everybody gets a balloon!"},
]

var _wheel_t := 14.0
var _spin_t := -1.0
var _effect: Dictionary = {}
var _effect_t := 0.0
var _wheel_angle := 0.0
var _wheel_speed := 0.0
var _wheel_tex: Texture2D
var _tramp_tex: Texture2D
var _tramp_squash: Array[float] = [0.0, 0.0]
var _tick_acc := 0.0


func _init() -> void:
	id = &"fair"
	display_name = "THE COUNTY FAIR"
	subtitle = "Step right up and get launched!"
	music = "music_fair"
	sky = [Color("4a2a6a"), Color("f59a5a")]
	prop_weights = {&"balloon": 3, &"air_horn": 2, &"rubber_chicken": 3, &"firework": 2, &"watermelon": 2, &"pumpkin": 1, &"egg": 2, &"bowling_ball": 1, &"haybale": 1}


func _layout() -> void:
	add_solid(Rect2(60, 222, 360, 60), "dirt")
	add_platform(196, 284, 176, "wood")
	add_platform(64, 136, 150, "wood")
	add_platform(344, 416, 150, "wood")
	add_bounce(Rect2(196, 174, 88, 3), 320.0)
	add_bounce(Rect2(92, 219, 32, 4), 440.0)
	add_bounce(Rect2(356, 219, 32, 4), 440.0)
	spawns = [Vector2(150, 222), Vector2(330, 222), Vector2(240, 176), Vector2(100, 150)]
	respawns = [Vector2(240, 110), Vector2(100, 110), Vector2(380, 110)]
	drop_xs = [100.0, 170.0, 240.0, 310.0, 380.0]
	_wheel_tex = Art.tex("res://assets/art/stages/prize_wheel.png")
	_tramp_tex = Art.tex("res://assets/art/stages/trampoline.png")


func on_bounced(pos: Vector2) -> void:
	if absf(pos.x - 108.0) < 20.0:
		_tramp_squash[0] = 0.15
	elif absf(pos.x - 372.0) < 20.0:
		_tramp_squash[1] = 0.15


func _physics_process(delta: float) -> void:
	for i in 2:
		_tramp_squash[i] = maxf(0.0, _tramp_squash[i] - delta)
	_wheel_angle += _wheel_speed * delta
	super._physics_process(delta)


func _hazard_tick(delta: float) -> void:
	if not _effect.is_empty():
		_effect_t -= delta
		if _effect_t <= 0.0:
			_revert(_effect)
			_effect = {}
	_wheel_t -= delta
	if _wheel_t <= 0.0 and _spin_t < 0.0 and _effect.is_empty():
		_spin_t = 2.2
		_wheel_speed = 22.0
		Events.stage_event.emit(&"wheel_spin", {})
	if _spin_t >= 0.0:
		_spin_t -= delta
		_wheel_speed = maxf(1.0, _wheel_speed - 9.0 * delta)
		_tick_acc += _wheel_speed * delta
		if _tick_acc > 0.8:
			_tick_acc = 0.0
			Audio.sfx("prize_wheel_tick", -6.0)
		if _spin_t < 0.0:
			_wheel_speed = 0.0
			_effect = WHEEL_EFFECTS[arena.rng.randi() % WHEEL_EFFECTS.size()]
			_effect_t = 8.0
			_wheel_t = arena.rng.randf_range(20.0, 26.0)
			Audio.sfx("prize_wheel_ding")
			arena.hud.banner(str(_effect["name"]), str(_effect["desc"]), Color("ff8ad8"), 1.6)
			Events.stage_event.emit(&"wheel_result", {"name": _effect["name"]})
			_apply(_effect)
	if not _effect.is_empty() and _effect["id"] == &"reverse":
		for f in arena.fighters:
			f.confused_t = maxf(f.confused_t, 0.2)


func _apply(e: Dictionary) -> void:
	match e["id"]:
		&"low_grav":
			arena.gravity_mult *= 0.55
		&"fast":
			Juice.base_time_scale *= 1.25
		&"big":
			for f in arena.fighters:
				f.base_size *= 1.3
				f.set_size_mult(f.base_size)
		&"tiny":
			for f in arena.fighters:
				f.base_size *= 0.72
				f.set_size_mult(f.base_size)
		&"prop_rain":
			for i in 6:
				arena.spawn_prop(pick_prop_kind(arena.rng), Vector2(arena.rng.randf_range(80, 400), -10.0 - i * 12.0))
		&"butter":
			for b in blocks:
				var r: Rect2 = b["rect"]
				zones.append({"rect": Rect2(r.position.x, r.position.y - 3.0, r.size.x, 4.0), "type": &"slip", "t": 8.0, "max": 8.0, "color": Color("fff2a8")})
		&"balloons":
			for f in arena.fighters:
				if f.is_alive() and f.held_prop == null and f.held_fighter == null:
					var b2 := arena.spawn_prop(&"balloon", f.center())
					b2.pick_up(f)
					f.held_prop = b2


func _revert(e: Dictionary) -> void:
	match e["id"]:
		&"low_grav":
			arena.gravity_mult /= 0.55
		&"fast":
			Juice.base_time_scale /= 1.25
		&"big":
			for f in arena.fighters:
				f.base_size /= 1.3
				f.set_size_mult(f.base_size)
		&"tiny":
			for f in arena.fighters:
				f.base_size /= 0.72
				f.set_size_mult(f.base_size)


func _exit_tree() -> void:
	if not _effect.is_empty() and _effect["id"] == &"fast":
		Juice.base_time_scale = 1.0


func _draw_stage_extra() -> void:
	for i in 2:
		var x := 92.0 if i == 0 else 356.0
		var squashed := _tramp_squash[i] > 0.0
		if _tramp_tex != null:
			var fw := _tramp_tex.get_width() / 2.0
			draw_texture_rect_region(_tramp_tex, Rect2(x, 213.0, fw, _tramp_tex.get_height()), Rect2(fw if squashed else 0.0, 0, fw, _tramp_tex.get_height()))
		else:
			draw_rect(Rect2(x, 216.0 + (2.0 if squashed else 0.0), 32.0, 3.0), Color("3a86ee"))
			draw_rect(Rect2(x + 2.0, 219.0, 2.0, 3.0), Const.INK)
			draw_rect(Rect2(x + 28.0, 219.0, 2.0, 3.0), Const.INK)
	var c := Vector2(240, 60)
	if _wheel_tex != null:
		draw_set_transform(c, _wheel_angle, Vector2.ONE)
		draw_texture(_wheel_tex, -_wheel_tex.get_size() * 0.5)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	else:
		draw_circle(c, 20.0, Const.INK)
		for k in 8:
			var a0 := _wheel_angle + k * TAU / 8.0
			var pts := PackedVector2Array([c, c + Vector2(cos(a0), sin(a0)) * 19.0, c + Vector2(cos(a0 + TAU / 8.0), sin(a0 + TAU / 8.0)) * 19.0])
			draw_colored_polygon(pts, Const.PLAYER_COLORS[k % 4] if k % 2 == 0 else Const.CREAM)
	draw_colored_polygon(PackedVector2Array([c + Vector2(-4, -24), c + Vector2(4, -24), c + Vector2(0, -16)]), Const.GOLD)
	if not _effect.is_empty():
		TextDraw.centered(self, Art.font_small, c.x, c.y + 32.0, "%s  %d" % [_effect["name"], ceili(_effect_t)], 8, Color("ff8ad8"))


# ---------------------------------------------------------------- online mirror
## [base, wheel angle, trampoline squash, the wheel's rule and its seconds
## left]. The rule itself reaches clients through what it changes (fighter
## sizes, time scale, zones, props); this is for the wheel and its label.
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	net_put_angle(b, _wheel_angle)
	b.put_u8((1 if _tramp_squash[0] > 0.0 else 0) | (2 if _tramp_squash[1] > 0.0 else 0))
	b.put_u8(WHEEL_EFFECTS.find(_effect) + 1 if not _effect.is_empty() else 0)
	b.put_u8(clampi(ceili(_effect_t), 0, 255))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var ang := net_get_angle(ra)
	var rb := net_buf(b, 1)
	if rb != null:
		ang = lerp_angle(ang, net_get_angle(rb), k)
	_wheel_angle = ang
	var sq := ra.get_u8()
	for i in 2:
		_tramp_squash[i] = 0.15 if sq & (1 << i) else 0.0
	var e := ra.get_u8()
	_effect = WHEEL_EFFECTS[e - 1] if e >= 1 and e <= WHEEL_EFFECTS.size() else {}
	_effect_t = ra.get_u8()
