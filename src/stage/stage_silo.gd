class_name StageSilo
extends Stage
## Inside a grain silo: catwalk ledges up the curved walls over two dark pits,
## a grain pile in the middle. Hatches in the roof open and pour a column of
## grain that shoves everyone under it down and leaves the ledges slippery.

const HATCHES: Array[float] = [136.0, 240.0, 344.0]
const POUR_W := 26.0
const POUR_LEN := 2.6

var _hatch_t := 9.0
var _warn := -1.0
var _pour := 0.0
var _hx := 240.0
var _hatch_tex: Texture2D


func _init() -> void:
	id = &"silo"
	display_name = "THE SILO"
	subtitle = "Don't look down."
	music = "music_hayloft"
	sky = [Color("2c2a33"), Color("4a4650")]
	prop_weights = {&"haybale": 4, &"pitchfork": 2, &"milk_pail": 2, &"egg": 2, &"horseshoe": 2, &"beehive": 1, &"bowling_ball": 1}


func _layout() -> void:
	add_solid(Rect2(168, 236, 144, 50), "hay")
	add_platform(88, 176, 200, "beam")
	add_platform(304, 392, 200, "beam")
	add_platform(184, 296, 164, "beam")
	add_platform(64, 152, 128, "beam")
	add_platform(328, 416, 128, "beam")
	add_platform(192, 288, 92, "beam")
	add_platform(96, 176, 56, "beam")
	add_platform(304, 384, 56, "beam")
	spawns = [Vector2(200, 236), Vector2(280, 236), Vector2(132, 200), Vector2(348, 200)]
	respawns = [Vector2(240, 60), Vector2(136, 36), Vector2(344, 36)]
	drop_xs = [136.0, 200.0, 240.0, 280.0, 344.0]


func _after_layout() -> void:
	_hatch_tex = Art.tex("res://assets/art/stages/silo_hatch_open.png")


func _hazard_tick(delta: float) -> void:
	if _pour > 0.0:
		# the pour sound is 1.4 s long; play it again halfway through the 2.6 s pour
		if _pour > POUR_LEN * 0.5 and _pour - delta <= POUR_LEN * 0.5:
			Audio.sfx("grain_pour", -3.0, 0.95)
		_pour -= delta
		for i in 2:
			arena.fx.hay(Vector2(_hx + arena.rng.randf_range(-10.0, 10.0), 18.0), 1)
		if _pour <= 0.0:
			_hatch_t = arena.rng.randf_range(12.0, 16.0)
		return
	if _warn >= 0.0:
		_warn -= delta
		if _warn < 0.0:
			_pour = POUR_LEN
			Audio.sfx("grain_pour", -2.0)
			Juice.shake(0.12)
			for b in blocks:
				var r: Rect2 = b["rect"]
				var x0 := maxf(r.position.x, _hx - 30.0)
				var x1 := minf(r.end.x, _hx + 30.0)
				if x1 > x0:
					zones.append({"rect": Rect2(x0, r.position.y - 3.0, x1 - x0, 4.0), "type": &"slip", "t": 7.0, "max": 7.0, "color": Color("f5d77a")})
		return
	_hatch_t -= delta
	if _hatch_t <= 0.0:
		_hx = HATCHES[arena.rng.randi() % HATCHES.size()]
		_warn = 1.2
		Audio.sfx("hatch_clank", -2.0)
		Events.stage_event.emit(&"silo_pour", {"x": _hx})


func external_force(f: Fighter) -> Vector2:
	if _pour > 0.0 and absf(f.global_position.x - _hx) < POUR_W * 0.5 + f.body_w() * 0.3:
		return Vector2(0.0, 1100.0)
	return Vector2.ZERO


func ai_danger(f: Fighter) -> int:
	if (_warn >= 0.0 or _pour > 0.0) and absf(f.global_position.x - _hx) < POUR_W + 6.0:
		return 1 if f.global_position.x >= _hx else -1
	return 0


func _draw_stage_extra() -> void:
	for hx in HATCHES:
		var open := (hx == _hx) and (_warn >= 0.0 or _pour > 0.0)
		if open and _hatch_tex != null:
			draw_texture(_hatch_tex, Vector2(hx - _hatch_tex.get_width() * 0.5, 0.0))
	if _warn >= 0.0:
		# dust trickles and a blinking light before the pour
		if int(_warn * 8.0) % 2 == 0:
			draw_rect(Rect2(_hx - 12.0, 0.0, 24.0, 3.0), Color("ffcc33"))
		for i in 3:
			var y := fmod(_t * 90.0 + i * 37.0, 240.0)
			draw_rect(Rect2(_hx - 4.0 + i * 3.0, y, 1.0, 2.0), Color(0.95, 0.85, 0.5, 0.8))
	if _pour > 0.0:
		var a := clampf(_pour / 0.4, 0.0, 1.0) * clampf((POUR_LEN - _pour) / 0.2, 0.0, 1.0)
		draw_rect(Rect2(_hx - POUR_W * 0.5, 0.0, POUR_W, 270.0), Color(0.94, 0.8, 0.38, 0.55 * a))
		for i in 7:
			var sx := _hx - POUR_W * 0.5 + 2.0 + i * 3.5
			var sy := fmod(_t * 420.0 + i * 29.0, 270.0)
			draw_rect(Rect2(sx, sy, 1.0, 6.0), Color(1.0, 0.92, 0.6, 0.9 * a))


# ---------------------------------------------------------------- online mirror
## [base, which hatch, its warning, the pour]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	b.put_u8(maxi(0, HATCHES.find(_hx)))
	b.put_u8(net_q(_warn))
	b.put_u8(net_q(_pour if _pour > 0.0 else -1.0, 50.0))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	_hx = HATCHES[mini(ra.get_u8(), HATCHES.size() - 1)]
	_warn = net_dq(ra.get_u8())
	_pour = net_dq(ra.get_u8(), 50.0)
	var rb := net_buf(b, 1)
	if rb != null:
		rb.seek(1)
		_warn = net_blend(_warn, net_dq(rb.get_u8()), k)
		_pour = net_blend(_pour, net_dq(rb.get_u8(), 50.0), k)
