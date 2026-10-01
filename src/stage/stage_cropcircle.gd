class_name StageCropCircle
extends Stage
## A wheat field at night with a UFO. It picks a victim, hovers over them,
## and turns on the tractor beam. Get pulled all the way up and you're gone.

var _ufo_pos := Vector2(240, 34)
var _t_ufo := 0.0
var _beam_t := 13.0
var _track := -1.0
var _beam_on := 0.0
var _target: Fighter = null
var _tex: Texture2D


func _init() -> void:
	id = &"cropcircle"
	display_name = "CROP CIRCLES"
	subtitle = "They're watching."
	music = "music_cropcircle"
	sky = [Color("0c0c24"), Color("2a2a4a")]
	prop_weights = {&"haybale": 3, &"egg": 2, &"pumpkin": 2, &"horseshoe": 2, &"balloon": 2, &"firework": 2, &"rubber_chicken": 2, &"hot_egg": 1}


func _layout() -> void:
	add_solid(Rect2(48, 222, 384, 60), "grass")
	add_solid(Rect2(96, 200, 36, 22), "hay")
	add_solid(Rect2(348, 200, 36, 22), "hay")
	add_platform(190, 290, 160, "wood")
	add_platform(64, 128, 128, "wood")
	add_platform(352, 416, 128, "wood")
	spawns = [Vector2(80, 222), Vector2(400, 222), Vector2(200, 222), Vector2(280, 222)]
	respawns = [Vector2(240, 110), Vector2(96, 100), Vector2(384, 100)]
	drop_xs = [96.0, 170.0, 240.0, 310.0, 384.0]
	_tex = Art.tex("res://assets/art/stages/ufo.png")


func beam_rect() -> Rect2:
	return Rect2(_ufo_pos.x - 17.0, _ufo_pos.y + 8.0, 34.0, 230.0)


func _hazard_tick(delta: float) -> void:
	_t_ufo += delta
	if _track < 0.0 and _beam_on <= 0.0:
		_ufo_pos.x = 240.0 + sin(_t_ufo * 0.4) * 150.0
		_beam_t -= delta
		if _beam_t <= 0.0:
			var alive: Array[Fighter] = []
			for f in arena.fighters:
				if f.is_alive() and f.st != Fighter.St.SPAWN:
					alive.append(f)
			if not alive.is_empty():
				_target = alive[arena.rng.randi() % alive.size()]
				_track = 1.6
				Audio.loop_start("ufo", "ufo_hum", -4.0)
				Events.stage_event.emit(&"ufo_warning", {"slot": _target.slot})
	elif _track >= 0.0:
		_track -= delta
		if _target != null and is_instance_valid(_target):
			_ufo_pos.x = move_toward(_ufo_pos.x, _target.global_position.x, 140.0 * delta)
		if _track < 0.0:
			_beam_on = 3.2
			Audio.loop_start("beam", "ufo_beam", -4.0)
	elif _beam_on > 0.0:
		_beam_on -= delta
		if _target != null and is_instance_valid(_target):
			_ufo_pos.x = move_toward(_ufo_pos.x, _target.global_position.x, 34.0 * delta)
		var r := beam_rect()
		for f in arena.fighters:
			if not f.is_alive() or f.st == Fighter.St.SPAWN:
				continue
			if r.has_point(f.center()):
				f.velocity.y = move_toward(f.velocity.y, -120.0, 1600.0 * delta)
				f.velocity.x *= 0.92
				if f.center().y < _ufo_pos.y + 14.0:
					Audio.sfx("abducted")
					arena.fx.sparkle(f.center(), Color("8aff8a"))
					arena.fx.text_pop(f.center() + Vector2(0, 16), "ABDUCTED!", Color("8aff8a"), true)
					f.last_hazard_time = arena.time
					Events.stage_event.emit(&"abducted", {"slot": f.slot})
					arena.force_ko(f)
		for p in arena.props:
			if is_instance_valid(p) and p.pst == Prop.PSt.FREE and r.has_point(p.global_position):
				p.linear_velocity.y = move_toward(p.linear_velocity.y, -100.0, 1200.0 * delta)
				if p.global_position.y < _ufo_pos.y + 14.0:
					arena.fx.sparkle(p.global_position, Color("8aff8a"))
					p.queue_free()
		if _beam_on <= 0.0:
			Audio.loop_stop("beam")
			Audio.loop_stop("ufo")
			_beam_t = arena.rng.randf_range(15.0, 20.0)
			_target = null


func external_force(f: Fighter) -> Vector2:
	if _beam_on > 0.0 and beam_rect().has_point(f.center()):
		return Vector2(0.0, -f.def.gravity * arena.gravity_mult)
	return Vector2.ZERO


func _exit_tree() -> void:
	Audio.loop_stop("beam")
	Audio.loop_stop("ufo")


func _draw_fg_extra(canvas: Node2D) -> void:
	if _track >= 0.0:
		var a := 0.12 + 0.1 * sin(_t * 20.0)
		var r := beam_rect()
		canvas.draw_rect(Rect2(r.position.x + 6.0, r.position.y, r.size.x - 12.0, r.size.y), Color(0.5, 1.0, 0.5, a))
	if _beam_on > 0.0:
		var r2 := beam_rect()
		canvas.draw_colored_polygon(PackedVector2Array([
			Vector2(_ufo_pos.x - 6.0, r2.position.y), Vector2(_ufo_pos.x + 6.0, r2.position.y),
			Vector2(r2.end.x, r2.end.y), Vector2(r2.position.x, r2.end.y)]), Color(0.55, 1.0, 0.55, 0.28))
		for k in 5:
			var yy := fmod(_t * 60.0 + k * 40.0, r2.size.y)
			canvas.draw_rect(Rect2(r2.position.x + 4.0, r2.end.y - yy, r2.size.x - 8.0, 1.0), Color(0.8, 1.0, 0.8, 0.5))
	var bob := sin(_t * 2.0) * 2.0
	var p := _ufo_pos + Vector2(0, bob)
	if _tex != null:
		var fw := _tex.get_width() / 2.0
		var frame := int(_t * 4.0) % 2
		canvas.draw_texture_rect_region(_tex, Rect2(p - Vector2(fw * 0.5, _tex.get_height() * 0.5), Vector2(fw, _tex.get_height())), Rect2(frame * fw, 0, fw, _tex.get_height()))
	else:
		canvas.draw_rect(Rect2(p + Vector2(-26, -2), Vector2(52, 8)), Color("aab4c0"))
		canvas.draw_circle(p + Vector2(0, -4), 9.0, Color("8ad0ff"))


# ---------------------------------------------------------------- online mirror
## [base, UFO x, tracking / beam on]
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	net_put_x(b, _ufo_pos.x)
	b.put_u8((1 if _track >= 0.0 else 0) | (2 if _beam_on > 0.0 else 0))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	var x := net_get_x(ra)
	var fl := ra.get_u8()
	var rb := net_buf(b, 1)
	if rb != null:
		x = lerpf(x, net_get_x(rb), k)
	_ufo_pos.x = x
	_track = 1.0 if fl & 1 else -1.0
	_beam_on = 1.0 if fl & 2 else 0.0
