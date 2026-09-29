class_name ModeHotPotato
extends ModeRules
## One life each. A ticking hot egg is stuck to someone; landing any hit
## passes it on. When it goes off, whoever holds it is blasted out.

var holder: Fighter = null
var fuse := 0.0
var _pass_cool := 0.0
var _wait := 2.0
var _marker: Node2D
var _tick_t := 0.0


func _init() -> void:
	id = &"hot_potato"
	display_name = "HOT POTATO"
	description = "One life. Hit someone to pass the ticking egg. Don't be holding it."


func stocks_for_round() -> int:
	return 1


func round_start() -> void:
	holder = null
	_wait = 1.2
	Events.fighter_hit.connect(_on_hit)
	_marker = Node2D.new()
	_marker.z_index = 45
	_marker.draw.connect(_draw_marker)
	m.world.add_child(_marker)


func cleanup() -> void:
	if Events.fighter_hit.is_connected(_on_hit):
		Events.fighter_hit.disconnect(_on_hit)
	Audio.loop_stop("hot_egg")
	for f in m.fighters:
		f.speed_bonus = 1.0


func _alive() -> Array[Fighter]:
	var out: Array[Fighter] = []
	for f in m.fighters:
		if not f.eliminated and f.st != Fighter.St.KO:
			out.append(f)
	return out


func _give(f: Fighter, fresh: bool) -> void:
	if holder != null and is_instance_valid(holder):
		holder.speed_bonus = 1.0
	holder = f
	f.speed_bonus = 1.18
	_pass_cool = 0.5
	if fresh:
		fuse = m.rng.randf_range(9.0, 15.0)
		Audio.sfx("fuse_hiss", -4.0)
	m.fx.text_pop(f.center() + Vector2(0, -22), "HOT!", Color("ff6a3a"), true)
	Events.mode_event.emit(&"hot_pass", {"slot": f.slot})


func tick(delta: float) -> void:
	_pass_cool = maxf(0.0, _pass_cool - delta)
	if holder == null or not is_instance_valid(holder) or holder.eliminated or holder.st == Fighter.St.KO:
		holder = null
		Audio.loop_stop("hot_egg")
		_wait -= delta
		if _wait <= 0.0:
			var alive := _alive()
			if alive.size() >= 2:
				_give(alive[m.rng.randi() % alive.size()], true)
			_wait = 1.2
		_marker.queue_redraw()
		return
	fuse -= delta
	var pitch := 1.0 + clampf((4.0 - fuse) / 4.0, 0.0, 1.0) * 0.8
	Audio.loop_start("hot_egg", "egg_tick", -6.0, pitch)
	Audio.loop_set("hot_egg", -6.0, pitch)
	_tick_t += delta
	if fuse <= 0.0:
		_explode()
	_marker.queue_redraw()


func _on_hit(target: Node, attacker_slot: int, _info: Dictionary) -> void:
	if holder == null or _pass_cool > 0.0 or attacker_slot != holder.slot:
		return
	var t := target as Fighter
	if t == null or t == holder or t.eliminated:
		return
	Audio.sfx("steal", -2.0)
	_give(t, false)


func _explode() -> void:
	var h := holder
	holder = null
	Audio.loop_stop("hot_egg")
	Audio.sfx("hot_egg_boom")
	Juice.shake(0.8)
	Juice.hitstop(0.1)
	m.fx.ko_blast(h.center(), Vector2(0, -1), Color("ff6a3a"))
	m.fx.chunks(h.center(), Color("ffd23a"), 10)
	for f in m.fighters:
		if f != h and f.hittable_by(-1) and f.center().distance_to(h.center()) < 40.0:
			var d := (f.center() - h.center()).normalized()
			d.y = minf(d.y, -0.3)
			f.receive_hit(-1, 380.0, d.normalized(), 2, true, f.center(), "hit_heavy", 0.0, &"hazard")
	Events.mode_event.emit(&"hot_boom", {"slot": h.slot})
	h.speed_bonus = 1.0
	m.force_ko(h)
	_wait = 1.5


func _draw_marker() -> void:
	if holder == null or not is_instance_valid(holder) or holder.st == Fighter.St.KO:
		return
	var p := holder.center() + Vector2(0, -holder.body_h() * 0.5 - 16.0)
	var flash := fuse < 3.0 and int(_tick_t * (10.0 if fuse < 1.5 else 5.0)) % 2 == 0
	var body := Color("ffffff") if flash else Color("ff8a3a")
	_marker.draw_circle(p, 5.0, Const.INK)
	_marker.draw_circle(p, 4.0, body)
	_marker.draw_rect(Rect2(p + Vector2(-1, -3), Vector2(1, 2)), Color(1, 1, 1, 0.8))
	_marker.draw_line(p + Vector2(0, -5), p + Vector2(2, -8), Const.INK, 1.0)
	if int(_tick_t * 20.0) % 2 == 0:
		_marker.draw_rect(Rect2(p + Vector2(2, -9), Vector2(1, 1)), Color("ffe14d"))
	TextDraw.centered(_marker, Art.font_small, p.x, p.y - 8.0, "%d" % ceili(maxf(fuse, 0.0)), 8, Color.WHITE if not flash else Color("ff3a2a"))
