class_name StageBarnyard
extends Stage
## Daytime farmyard. A tractor crosses the ground floor; the silo sprays
## slippery grain onto the right-hand platform.

var _tractor_t := 18.0
var _tractor_warn := -1.0
var _tractor_dir := 1
var _silo_t := 14.0
var _silo_warn := -1.0
var _pour_t := 0.0


func _init() -> void:
	id = &"barnyard"
	display_name = "THE BARNYARD"
	subtitle = "Mind the tractor."
	music = "music_barnyard"
	sky = [Color("73c2f0"), Color("d4f1fb")]


func _layout() -> void:
	add_solid(Rect2(56, 222, 368, 64), "grass")
	add_platform(96, 176, 168, "wood")
	add_platform(304, 384, 168, "wood")
	add_platform(200, 280, 118, "wood")
	spawns = [Vector2(120, 222), Vector2(360, 222), Vector2(200, 222), Vector2(280, 222)]
	respawns = [Vector2(240, 72), Vector2(136, 118), Vector2(344, 118)]
	drop_xs = [120.0, 200.0, 240.0, 280.0, 360.0]


func _hazard_tick(delta: float) -> void:
	_tractor_t -= delta
	if _tractor_t <= 0.0 and _tractor_warn < 0.0:
		_tractor_dir = 1 if arena.rng.randf() < 0.5 else -1
		_tractor_warn = 1.6
		Audio.sfx("tractor_horn")
		Events.stage_event.emit(&"tractor_warning", {"dir": _tractor_dir})
	if _tractor_warn >= 0.0:
		_tractor_warn -= delta
		if _tractor_warn < 0.0:
			var t := Tractor.new()
			add_child(t)
			t.setup(arena, _tractor_dir, 222.0)
			_tractor_t = arena.rng.randf_range(20.0, 26.0)
	_silo_t -= delta
	if _silo_t <= 0.0 and _silo_warn < 0.0:
		_silo_warn = 0.9
		Juice.shake(0.1)
		Audio.sfx("windmill_creak", -6.0, 1.3)
	if _silo_warn >= 0.0:
		_silo_warn -= delta
		if _silo_warn < 0.0:
			_pour_t = 1.2
			_silo_t = arena.rng.randf_range(15.0, 19.0)
			Audio.sfx("silo_burst")
			Events.stage_event.emit(&"silo_burst", {})
			add_zone_timed(Rect2(304, 165, 80, 4), 7.0)
			add_zone_timed(Rect2(388, 219, 36, 4), 7.0)
	if _pour_t > 0.0:
		_pour_t -= delta
		for i in 3:
			arena.fx.hay(Vector2(arena.rng.randf_range(330, 400), 60), 1)


func add_zone_timed(r: Rect2, dur: float) -> void:
	zones.append({"rect": r, "type": &"slip", "t": dur, "max": dur, "color": Color("f5d77a")})


func _draw_stage_extra() -> void:
	if _tractor_warn >= 0.0 and int(_tractor_warn * 8.0) % 2 == 0:
		var x := 8.0 if _tractor_dir > 0 else 472.0
		var pts := PackedVector2Array()
		if _tractor_dir > 0:
			pts = [Vector2(x, 196), Vector2(x + 10, 204), Vector2(x, 212)]
		else:
			pts = [Vector2(x, 196), Vector2(x - 10, 204), Vector2(x, 212)]
		draw_colored_polygon(pts, Color("ff4d3a"))
		draw_string(Art.font_small, Vector2(x - 4 if _tractor_dir > 0 else x - 30, 192), "HONK!", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ff4d3a"))
	if _silo_warn >= 0.0:
		draw_rect(Rect2(420 + (1 if int(_silo_warn * 30.0) % 2 == 0 else -1), 40, 2, 2), Const.GOLD)
