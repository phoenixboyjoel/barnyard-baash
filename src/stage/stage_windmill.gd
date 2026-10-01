class_name StageWindmill
extends Stage
## A hilltop at sunset. Four sail platforms ride the windmill in a slow wheel
## and wind gusts shove everyone sideways.

const HUB := Vector2(240, 104)
const RADIUS := 66.0
const PERIOD := 16.0

var _sails: Array[AnimatableBody2D] = []
var _angle := 0.0
var _gust_t := 12.0
var _gust_warn := -1.0
var _gust_on := 0.0
var _gust_dir := 1


func _init() -> void:
	id = &"windmill"
	display_name = "WINDMILL HILL"
	subtitle = "Hold onto your hooves."
	music = "music_windmill"
	sky = [Color("f08a5a"), Color("ffd89a")]


func _layout() -> void:
	add_solid(Rect2(120, 214, 240, 72), "grass")
	add_solid(Rect2(96, 230, 24, 56), "grass")
	add_solid(Rect2(360, 230, 24, 56), "grass")
	add_platform(24, 80, 184, "wood")
	add_platform(400, 456, 184, "wood")
	for i in 4:
		var s := add_moving_platform(38.0, _sail_pos(i), "wood")
		_sails.append(s)
	spawns = [Vector2(150, 214), Vector2(330, 214), Vector2(210, 214), Vector2(270, 214)]
	respawns = [Vector2(240, 60), Vector2(60, 140), Vector2(420, 140)]
	drop_xs = [150.0, 240.0, 330.0, 52.0, 428.0]


func _sail_pos(i: int) -> Vector2:
	var a := _angle + i * TAU / 4.0
	return HUB + Vector2(cos(a), sin(a)) * RADIUS


func _physics_process(delta: float) -> void:
	_angle += TAU / PERIOD * delta
	for i in _sails.size():
		_sails[i].position = _sail_pos(i)
	super._physics_process(delta)


func external_force(f: Fighter) -> Vector2:
	if _gust_on <= 0.0:
		return Vector2.ZERO
	var strength := 230.0 if f.is_on_floor() else 520.0
	return Vector2(_gust_dir * strength / f.weight(), 0.0)


func _hazard_tick(delta: float) -> void:
	_gust_t -= delta
	if _gust_t <= 0.0 and _gust_warn < 0.0 and _gust_on <= 0.0:
		_gust_dir = 1 if arena.rng.randf() < 0.5 else -1
		_gust_warn = 1.2
		Events.stage_event.emit(&"wind_warning", {"dir": _gust_dir})
	if _gust_warn >= 0.0:
		_gust_warn -= delta
		if int(_gust_warn * 20.0) % 3 == 0:
			arena.fx.hay(Vector2(0.0 if _gust_dir > 0 else 480.0, arena.rng.randf_range(40, 220)), 1)
		if _gust_warn < 0.0:
			_gust_on = 3.2
			Audio.sfx("wind_gust")
	if _gust_on > 0.0:
		_gust_on -= delta
		for p in arena.props:
			if is_instance_valid(p) and p.pst == Prop.PSt.FREE:
				p.apply_central_force(Vector2(_gust_dir * 380.0 * p.mass, 0.0))
		if arena.rng.randf() < 0.5:
			var y := arena.rng.randf_range(20.0, 230.0)
			var x := 0.0 if _gust_dir > 0 else 480.0
			arena.fx.hay(Vector2(x, y), 1)
		if _gust_on <= 0.0:
			_gust_t = arena.rng.randf_range(13.0, 17.0)


func _draw_stage_extra() -> void:
	draw_rect(Rect2(HUB.x - 3, HUB.y - 3, 6, 6), Const.INK)
	draw_rect(Rect2(HUB.x - 2, HUB.y - 2, 4, 4), Color("8a5a36"))
	for i in 4:
		var p := _sail_pos(i)
		var arm_col := Color("e8dcc0")
		draw_line(HUB, p, Const.INK, 3.0)
		draw_line(HUB, p, arm_col, 1.0)
		StageArt.draw_block(self, Rect2(p.x - 19.0, p.y, 38.0, 5.0), "wood", true)
	if _gust_on > 0.0 or _gust_warn >= 0.0:
		var a := 0.9 if _gust_on > 0.0 else 0.4
		for k in 10:
			var y := fmod(k * 37.0 + _t * 11.0, 230.0) + 10.0
			var x := fmod(k * 97.0 + _t * 380.0 * _gust_dir, 480.0)
			if x < 0.0:
				x += 480.0
			draw_rect(Rect2(x, y, 10, 1), Color(1, 1, 1, 0.35 * a))


# ---------------------------------------------------------------- online mirror
## [base, sail wheel angle, gust state]. The sails are moving platforms: the
## client puts their bodies where the host has them, the drawing follows _angle.
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	net_put_angle(b, _angle)
	b.put_u8((1 if _gust_dir > 0 else 0) | (2 if _gust_on > 0.0 else 0) | (4 if _gust_warn >= 0.0 else 0))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var ang := net_get_angle(ra)
	var fl := ra.get_u8()
	var rb := net_buf(b, 1)
	if rb != null:
		ang = lerp_angle(ang, net_get_angle(rb), k)
	_angle = ang
	_gust_dir = 1 if fl & 1 else -1
	_gust_on = 1.0 if fl & 2 else 0.0
	_gust_warn = 1.0 if fl & 4 else -1.0
	for i in _sails.size():
		_sails[i].position = _sail_pos(i)
	refresh_moving_nav()
