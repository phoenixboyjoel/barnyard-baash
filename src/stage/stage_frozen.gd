class_name StageFrozen
extends Stage
## A frozen farm pond in the snow. The ice (and the icy ledges) are slippery
## for everyone but the goat; snowbanks at the ends give some grip. Icicles
## glint at the top of the screen, then drop.

## Where each snowflake started; flakes are a pure function of the stage clock
## (_flake_at), so an online client draws the same snow as the host.
var _flakes: Array[Vector2] = []
var _ice_t := 8.0
var _icicles: Array[Dictionary] = []
var _icicle_tex: Texture2D
## Numbers each icicle so an online client can follow it between snapshots.
var _icicle_n := 0


func _init() -> void:
	id = &"frozen"
	display_name = "THE FROZEN POND"
	subtitle = "Slippery when frozen."
	music = "music_winter"
	sky = [Color("9fb4cc"), Color("dfe8f2")]
	prop_weights = {&"bowling_ball": 2, &"egg": 2, &"pumpkin": 2, &"haybale": 2, &"horseshoe": 2, &"watermelon": 1, &"banana_peel": 1}


func _layout() -> void:
	add_solid(Rect2(48, 226, 384, 60), "ice")
	add_solid(Rect2(48, 206, 64, 20), "snow")
	add_solid(Rect2(368, 206, 64, 20), "snow")
	add_platform(144, 224, 168, "icebeam")
	add_platform(256, 336, 168, "icebeam")
	add_platform(200, 280, 116, "wood")
	add_platform(72, 136, 132, "wood")
	add_platform(344, 408, 132, "wood")
	var sheen := Color("e8fbff")
	add_zone(Rect2(112, 223, 256, 4), &"slip", sheen)
	add_zone(Rect2(144, 165, 80, 4), &"slip", sheen)
	add_zone(Rect2(256, 165, 80, 4), &"slip", sheen)
	spawns = [Vector2(80, 206), Vector2(400, 206), Vector2(200, 226), Vector2(280, 226)]
	respawns = [Vector2(240, 90), Vector2(104, 100), Vector2(376, 100)]
	drop_xs = [100.0, 180.0, 240.0, 300.0, 380.0]


func _after_layout() -> void:
	_icicle_tex = Art.tex("res://assets/art/stages/icicle.png")
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 70:
		_flakes.append(Vector2(rng.randf_range(0, 480), rng.randf_range(0, 270)))


## Flake i drifts on a sine and falls at its own speed; each time it passes
## y 272 it comes back in at the top (y -4), 137 px further along.
func _flake_at(i: int) -> Vector2:
	var p0 := _flakes[i]
	var s := p0.y + 4.0 + (22.0 + (i % 5) * 4.0) * _t
	var n := floori(s / 276.0)
	var drift := (cos(float(i)) - cos(_t * 1.3 + i)) * 10.0 / 1.3
	return Vector2(fposmod(p0.x + 137.0 * n + drift, 480.0), s - 4.0 - n * 276.0)


func _hazard_tick(delta: float) -> void:
	_ice_t -= delta
	if _ice_t <= 0.0:
		_ice_t = arena.rng.randf_range(9.0, 13.0)
		var n := 2 + arena.rng.randi() % 2
		var alive := arena.fighters.filter(func(f: Fighter) -> bool: return f.is_alive() and f.st != Fighter.St.SPAWN)
		for k in n:
			var x := arena.rng.randf_range(60.0, 420.0)
			if k == 0 and not alive.is_empty():
				x = clampf((alive[arena.rng.randi() % alive.size()] as Fighter).global_position.x, 60.0, 420.0)
			_icicle_n = (_icicle_n + 1) % 256
			_icicles.append({"x": x, "y": 0.0, "vy": 0.0, "warn": 1.0 + k * 0.25, "gy": ground_below(Vector2(x, 20.0), 300.0), "id": _icicle_n})
		Audio.sfx("icicle_snap", -4.0)
		Events.stage_event.emit(&"icicles", {})
	var i := 0
	while i < _icicles.size():
		var c := _icicles[i]
		if float(c["warn"]) > 0.0:
			c["warn"] = float(c["warn"]) - delta
			i += 1
			continue
		c["vy"] = float(c["vy"]) + 900.0 * delta
		c["y"] = float(c["y"]) + float(c["vy"]) * delta
		var tip := Vector2(float(c["x"]), float(c["y"]) + 18.0)
		var r := Rect2(tip.x - 4.0, tip.y - 18.0, 8.0, 18.0)
		var done := false
		for f in arena.fighters:
			if f.is_alive() and f.hittable_by(-1) and r.intersects(f.hurt_rect()):
				var d := Vector2(signf(f.global_position.x - tip.x) if f.global_position.x != tip.x else 1.0, -0.5).normalized()
				f.receive_hit(-1, 360.0, d, 2, true, f.center(), "icicle_shatter", 0.05, &"hazard")
				done = true
				break
		var gy := float(c["gy"])
		if done or (gy != INF and tip.y >= gy) or tip.y > 300.0:
			if tip.y <= 290.0:
				Audio.sfx("icicle_shatter", -4.0)
				arena.fx.chunks(tip, Color("c6ecfa"), 6)
			_icicles.remove_at(i)
			continue
		i += 1


func ai_danger(f: Fighter) -> int:
	for c in _icicles:
		var dx := f.global_position.x - float(c["x"])
		if absf(dx) < 16.0:
			return 1 if dx >= 0.0 else -1
	return 0


func _draw_stage_extra() -> void:
	for c in _icicles:
		var x := float(c["x"])
		var y := float(c["y"])
		if float(c["warn"]) > 0.0 and int(float(c["warn"]) * 10.0) % 2 == 0:
			draw_rect(Rect2(x - 1.0, 1.0, 3.0, 3.0), Color.WHITE)
		if _icicle_tex != null:
			draw_texture(_icicle_tex, Vector2(x - _icicle_tex.get_width() * 0.5, y))
		else:
			draw_colored_polygon(PackedVector2Array([Vector2(x - 4, y), Vector2(x + 4, y), Vector2(x, y + 18)]), Color("c6ecfa"))


func _draw_fg_extra(canvas: Node2D) -> void:
	for i in _flakes.size():
		var p := _flake_at(i).round()
		canvas.draw_rect(Rect2(p, Vector2(1, 1) if i % 3 else Vector2(2, 2)), Color(1, 1, 1, 0.85))


# ---------------------------------------------------------------- online mirror
## [base, every icicle: id, x, y, glint countdown]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	b.put_u8(mini(_icicles.size(), 255))
	for c in _icicles.slice(0, 255):
		b.put_u8(int(c["id"]))
		net_put_x(b, float(c["x"]))
		net_put_x(b, float(c["y"]))
		b.put_u8(net_q(float(c["warn"]) if float(c["warn"]) > 0.0 else -1.0))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var next_y := {}
	var rb := net_buf(b, 1)
	if rb != null:
		for _n in rb.get_u8():
			var idb := rb.get_u8()
			rb.get_16()
			next_y[idb] = net_get_x(rb)
			rb.get_u8()
	_icicles.clear()
	for _n in ra.get_u8():
		var id_a := ra.get_u8()
		var x := net_get_x(ra)
		var y := net_get_x(ra)
		var w := net_dq(ra.get_u8())
		if next_y.has(id_a):
			y = lerpf(y, float(next_y[id_a]), k)
		_icicles.append({"x": x, "y": y, "vy": 0.0, "warn": w, "gy": INF, "id": id_a})
