class_name StageTornado
extends Stage
## A farm in a storm. Every so often a tornado crawls across the stage,
## sucks up animals and junk, spins them skyward and flings them.

var _twister_t := 16.0
var _warn := -1.0
var _active := false
var _tx := -60.0
var _dir := 1
var _caught: Dictionary = {}
var _tex: Texture2D
var _debris_t := 0.0
## Where each raindrop started; drops are a pure function of the stage clock
## (_rain_at), so an online client draws the same rain as the host.
var _rain: Array[Vector2] = []
var _flash := 0.0


func _init() -> void:
	id = &"tornado"
	display_name = "TORNADO ALLEY"
	subtitle = "Here it comes!"
	music = "music_tornado"
	sky = [Color("3a4a3a"), Color("8a9a7a")]
	prop_weights = {&"haybale": 3, &"pitchfork": 2, &"egg": 2, &"pumpkin": 2, &"bowling_ball": 1, &"banana_peel": 2, &"watermelon": 1, &"firework": 1}


func _layout() -> void:
	add_solid(Rect2(40, 224, 400, 60), "grass")
	add_platform(176, 304, 150, "wood")
	add_platform(56, 120, 178, "fence")
	add_platform(360, 424, 178, "fence")
	spawns = [Vector2(90, 224), Vector2(390, 224), Vector2(200, 224), Vector2(280, 224)]
	respawns = [Vector2(240, 100), Vector2(88, 130), Vector2(392, 130)]
	drop_xs = [90.0, 170.0, 240.0, 310.0, 390.0]
	_tex = Art.tex("res://assets/art/stages/tornado.png")
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 60:
		_rain.append(Vector2(rng.randf_range(0, 480), rng.randf_range(0, 270)))


func external_force(f: Fighter) -> Vector2:
	if not _active:
		return Vector2.ZERO
	var dx := _tx - f.global_position.x
	if absf(dx) < 46.0 and f.global_position.y > 20.0:
		var pull := Vector2(dx * 9.0, -1500.0) / maxf(f.weight(), 0.5)
		return pull
	if absf(dx) < 110.0:
		return Vector2(signf(dx) * 260.0 / f.weight(), 0.0)
	return Vector2.ZERO


func _physics_process(delta: float) -> void:
	_flash = maxf(0.0, _flash - delta)
	super._physics_process(delta)


## Drop i falls at (-60, 380) px/s from its start and comes back in at the top
## (y -5) at a fresh x each time it passes y 270.
func _rain_at(i: int) -> Vector2:
	var r0 := _rain[i]
	var s := r0.y + 5.0 + 380.0 * _t
	var n := floori(s / 275.0)
	var since := (s - n * 275.0) / 380.0
	if n == 0:
		return Vector2(r0.x - 60.0 * _t, r0.y + 380.0 * _t)
	var x := fposmod(sin(i * 12.9898 + n * 78.233) * 43758.5453, 1.0) * 540.0
	return Vector2(x - 60.0 * since, -5.0 + 380.0 * since)


func _hazard_tick(delta: float) -> void:
	_twister_t -= delta
	if _twister_t <= 0.0 and _warn < 0.0 and not _active:
		_dir = 1 if arena.rng.randf() < 0.5 else -1
		_warn = 2.0
		_flash = 0.25
		Audio.sfx("thunder")
		Events.stage_event.emit(&"tornado_warning", {"dir": _dir})
	if _warn >= 0.0:
		_warn -= delta
		if _warn < 0.0:
			_active = true
			_tx = -50.0 if _dir > 0 else 530.0
			_caught.clear()
			Audio.loop_start("tornado", "tornado_loop", -2.0)
	if not _active:
		return
	_tx += _dir * 62.0 * delta
	for f in arena.fighters:
		if not f.is_alive() or f.st == Fighter.St.SPAWN:
			continue
		var dx := absf(_tx - f.global_position.x)
		if dx < 30.0 and f.global_position.y < 60.0 and not _caught.has(f.slot):
			_caught[f.slot] = true
			var side := -1.0 if arena.rng.randf() < 0.5 else 1.0
			f.receive_hit(-1, 520.0, Vector2(side, -0.5).normalized(), 2, true, f.center(), "launch", 0.0, &"hazard")
			arena.fx.text_pop(f.center() + Vector2(0, 14), "WHEEE!", Color.WHITE, true)
		elif dx < 30.0:
			f.visual.set_spin(18.0)
	for p in arena.props:
		if is_instance_valid(p) and p.pst == Prop.PSt.FREE and absf(_tx - p.global_position.x) < 40.0:
			p.apply_central_force(Vector2((_tx - p.global_position.x) * 12.0 * p.mass, -1400.0 * p.mass))
	_debris_t -= delta
	if _debris_t <= 0.0:
		_debris_t = 1.2
		var kind: StringName = [&"haybale", &"egg", &"pumpkin", &"banana_peel"][arena.rng.randi() % 4]
		var pr := arena.spawn_prop(kind, Vector2(_tx, 30.0))
		pr.linear_velocity = Vector2(arena.rng.randf_range(-260, 260), -60)
	if (_dir > 0 and _tx > 540.0) or (_dir < 0 and _tx < -60.0):
		_active = false
		Audio.loop_stop("tornado")
		_twister_t = arena.rng.randf_range(20.0, 26.0)
		for f in arena.fighters:
			f.visual.set_spin(0.0)


func _exit_tree() -> void:
	Audio.loop_stop("tornado")


func _draw_bg_extra(canvas: Node2D) -> void:
	if _flash > 0.0:
		canvas.draw_rect(Rect2(0, 0, 480, 270), Color(1, 1, 1, _flash * 2.0))


func _draw_fg_extra(canvas: Node2D) -> void:
	var a := 0.35 + (0.25 if _active or _warn >= 0.0 else 0.0)
	for i in _rain.size():
		var r := _rain_at(i)
		canvas.draw_line(r, r + Vector2(-2, 6), Color(0.75, 0.85, 1.0, a), 1.0)
	if _active:
		if _tex != null:
			var fw := _tex.get_width() / 4.0
			var frame := int(_t * 10.0) % 4
			canvas.draw_texture_rect_region(_tex, Rect2(_tx - fw * 0.5, 224.0 - _tex.get_height(), fw, _tex.get_height()), Rect2(frame * fw, 0, fw, _tex.get_height()), Color(1, 1, 1, 0.9))
		else:
			for k in 12:
				var y := 224.0 - k * 16.0
				var w := 10.0 + k * 5.0
				var wob := sin(_t * 8.0 + k) * 6.0
				canvas.draw_rect(Rect2(_tx - w * 0.5 + wob, y - 14.0, w, 14.0), Color(0.45, 0.42, 0.38, 0.75))
	if _warn >= 0.0:
		var x := 8.0 if _dir > 0 else 440.0
		if int(_warn * 6.0) % 2 == 0:
			TextDraw.draw(canvas, Art.font_big, Vector2(x, 120.0), "TWISTER!", 8, Color("ff6a4d"))


# ---------------------------------------------------------------- online mirror
## [base, twister on/side, its x, the TWISTER! warning, the lightning flash]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	b.put_u8((1 if _dir > 0 else 0) | (2 if _active else 0))
	net_put_x(b, _tx)
	b.put_u8(net_q(_warn))
	b.put_u8(clampi(roundi(_flash * 1000.0), 0, 255))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var fl := ra.get_u8()
	_dir = 1 if fl & 1 else -1
	_active = fl & 2 != 0
	var tx := net_get_x(ra)
	_warn = net_dq(ra.get_u8())
	_flash = ra.get_u8() / 1000.0
	var rb := net_buf(b, 1)
	if rb != null:
		var fb := rb.get_u8()
		var txb := net_get_x(rb)
		if _active and fb & 2 != 0:
			tx = lerpf(tx, txb, k)
		_warn = net_blend(_warn, net_dq(rb.get_u8()), k)
	_tx = tx
