class_name StagePumpkins
extends Stage
## A pumpkin patch at night under a harvest moon. Two giant pumpkins to stand
## on, the scarecrow's crossbar, and a flock of crows that swoops across in a
## line, either along the ground (jump) or across the high ledges (get down).

const GIANTS: Array[Rect2] = [Rect2(84, 196, 56, 32), Rect2(340, 196, 56, 32)]
const BANDS: Array[float] = [212.0, 116.0]
const CROW_SPEED := 230.0

var _crow_t := 9.0
var _warn := -1.0
var _band := 0
var _dir := -1
var _crows: Array[Dictionary] = []
var _pumpkin_tex: Texture2D
var _crow_tex: Texture2D


func _init() -> void:
	id = &"pumpkins"
	display_name = "THE PUMPKIN PATCH"
	subtitle = "Something's watching."
	music = "music_pumpkin"
	sky = [Color("1c1838"), Color("3a2a58")]
	prop_weights = {&"pumpkin": 6, &"egg": 2, &"rubber_chicken": 2, &"firework": 2, &"haybale": 1, &"balloon": 1, &"banana_peel": 1}


func _layout() -> void:
	add_solid(Rect2(64, 228, 352, 58), "dirt")
	for g in GIANTS:
		add_solid(g, "none")
	add_platform(200, 280, 150, "wood")
	add_platform(56, 152, 132, "wood")
	add_platform(328, 424, 132, "wood")
	spawns = [Vector2(112, 196), Vector2(368, 196), Vector2(200, 228), Vector2(280, 228)]
	respawns = [Vector2(240, 100), Vector2(104, 100), Vector2(376, 100)]
	drop_xs = [112.0, 200.0, 240.0, 280.0, 368.0]


func _after_layout() -> void:
	_pumpkin_tex = Art.tex("res://assets/art/stages/giant_pumpkin.png")
	_crow_tex = Art.tex("res://assets/art/stages/crow.png")


func _band_rect(x: float) -> Rect2:
	return Rect2(x - 7.0, BANDS[_band], 14.0, 12.0)


func _hazard_tick(delta: float) -> void:
	if _warn >= 0.0:
		_warn -= delta
		if _warn < 0.0:
			var x0 := 510.0 if _dir < 0 else -30.0
			for k in 5:
				_crows.append({"x": x0 - _dir * k * 22.0, "ph": k * 0.7, "hit": []})
			Audio.sfx("crow_caw_2", -2.0)
	elif _crows.is_empty():
		_crow_t -= delta
		if _crow_t <= 0.0:
			_crow_t = arena.rng.randf_range(10.0, 14.0)
			_band = arena.rng.randi() % BANDS.size()
			_dir = -1 if arena.rng.randf() < 0.5 else 1
			_warn = 1.2
			Audio.sfx("crow_caw", -4.0)
			Events.stage_event.emit(&"crows", {})
	var i := 0
	while i < _crows.size():
		var c := _crows[i]
		c["x"] = float(c["x"]) + _dir * CROW_SPEED * delta
		var r := _band_rect(float(c["x"]))
		var hit: Array = c["hit"]
		for f in arena.fighters:
			if f.is_alive() and not f in hit and f.hittable_by(-1) and r.intersects(f.hurt_rect()):
				hit.append(f)
				f.receive_hit(-1, 260.0, Vector2(_dir * 0.8, -0.6).normalized(), 1, false, f.center(), "peck", 0.03, &"hazard")
		if (_dir < 0 and float(c["x"]) < -40.0) or (_dir > 0 and float(c["x"]) > 520.0):
			_crows.remove_at(i)
			continue
		i += 1


func ai_danger(f: Fighter) -> int:
	if _warn < 0.0 and _crows.is_empty():
		return 0
	var y := f.global_position.y
	if _band == 0 and y > 220.0:
		for c in _crows:
			var ahead := (f.global_position.x - float(c["x"])) * _dir
			if ahead > 0.0 and ahead < 70.0:
				return 2
		return 0
	if _band == 1 and y > 125.0 and y < 140.0:
		return 1 if f.global_position.x > 240.0 else -1
	return 0


func _draw_stage_extra() -> void:
	for g in GIANTS:
		if _pumpkin_tex != null:
			draw_texture(_pumpkin_tex, Vector2(g.get_center().x - _pumpkin_tex.get_width() * 0.5, g.position.y - 4.0))
		else:
			draw_rect(g, Color("f08a24"))
	if _warn >= 0.0 and int(_warn * 8.0) % 2 == 0:
		var ax := 470.0 if _dir < 0 else 10.0
		var ay := BANDS[_band] + 6.0
		var pts := PackedVector2Array([Vector2(ax, ay - 6), Vector2(ax - 10 * -_dir, ay), Vector2(ax, ay + 6)]) if _dir < 0 else PackedVector2Array([Vector2(ax, ay - 6), Vector2(ax + 10, ay), Vector2(ax, ay + 6)])
		draw_colored_polygon(pts, Color("ff4d3a"))
		draw_string(Art.font_small, Vector2(ax - 24.0 if _dir < 0 else ax, ay - 9.0), "CAW!", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ff4d3a"))
	for c in _crows:
		var x := float(c["x"])
		var y := BANDS[_band] + 6.0 + sin(_t * 9.0 + float(c["ph"])) * 2.0
		if _crow_tex != null:
			var fw := _crow_tex.get_width() / 3
			var fr: int = [0, 1, 2, 1][int(_t * 14.0 + float(c["ph"]) * 3.0) % 4]
			draw_set_transform(Vector2(x, y).round(), 0.0, Vector2(-_dir, 1.0))
			draw_texture_rect_region(_crow_tex, Rect2(Vector2(-fw * 0.5, -_crow_tex.get_height() * 0.5), Vector2(fw, _crow_tex.get_height())), Rect2(fw * fr, 0, fw, _crow_tex.get_height()))
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		else:
			draw_rect(Rect2(x - 6.0, y - 4.0, 12.0, 8.0), Color("1c1223"))


# ---------------------------------------------------------------- online mirror
## [base, lane / side / warning, every crow: its place in the flock and x]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	b.put_u8(_band | (2 if _dir > 0 else 0))
	b.put_u8(net_q(_warn))
	b.put_u8(_crows.size())
	for c in _crows:
		b.put_u8(roundi(float(c["ph"]) / 0.7))
		net_put_x(b, float(c["x"]))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var fl := ra.get_u8()
	_band = mini(fl & 1, BANDS.size() - 1)
	_dir = 1 if fl & 2 else -1
	_warn = net_dq(ra.get_u8())
	var next_x := {}
	var rb := net_buf(b, 1)
	if rb != null:
		rb.get_u8()
		_warn = net_blend(_warn, net_dq(rb.get_u8()), k)
		for _n in rb.get_u8():
			var kb := rb.get_u8()
			next_x[kb] = net_get_x(rb)
	_crows.clear()
	for _n in ra.get_u8():
		var ka := ra.get_u8()
		var x := net_get_x(ra)
		if next_x.has(ka):
			x = lerpf(x, float(next_x[ka]), k)
		_crows.append({"x": x, "ph": ka * 0.7, "hit": []})
