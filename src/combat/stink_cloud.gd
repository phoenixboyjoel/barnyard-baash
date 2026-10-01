class_name StinkCloud
extends Node2D
## A skunk's cloud. Anyone inside (except skunks and the owner's team) turns
## stinky: slower, coughing, and their rattle creeps up. It drifts, swells in
## and fades out.

var owner_slot := -1
var arena: Match
var radius := 30.0
var life := 4.0
var _t := 0.0
var _seed := 0.0
## Online mirror: only draws what the host's cloud looks like.
var puppet := false


func setup(p_owner: Fighter, p_arena: Match, p_radius: float, p_life: float) -> void:
	owner_slot = p_owner.slot if p_owner != null else -1
	arena = p_arena
	radius = p_radius
	life = p_life
	_seed = randf() * 10.0
	z_index = 12


func size_now() -> float:
	var grow := clampf(_t / 0.25, 0.0, 1.0)
	var fade := clampf((life - _t) / 0.6, 0.0, 1.0)
	return radius * (0.4 + 0.6 * grow) * (0.7 + 0.3 * fade)


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	if _t >= life:
		queue_free()
		return
	position += Vector2(sin(_t * 0.9 + _seed) * 4.0, -3.0) * delta
	var r := size_now()
	for f in arena.fighters:
		if f.def.stink_immune or f.perk_unbothered or not f.is_alive() or f.st == Fighter.St.SPAWN:
			continue
		if owner_slot >= 0 and not f.hittable_by(owner_slot):
			continue
		if f.center().distance_to(global_position) < r + f.body_w() * 0.4:
			if f.stinky_t <= 0.0:
				arena.fx.text_pop(f.center() + Vector2(0, -16), "STINKY!", Color("b8f07a"))
				Events.fighter_stinky.emit(owner_slot, f.slot)
			f.stinky_t = 1.4
			if owner_slot >= 0 and owner_slot != f.slot:
				f.last_attacker = owner_slot
				f.last_attacker_time = arena.time
	queue_redraw()


func _exit_tree() -> void:
	if arena != null and not puppet:
		arena.clouds.erase(self)
		if arena.clouds.is_empty():
			Audio.loop_stop("stink")


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: position, radius, life, age and swirl seed (9 bytes). The age is
## blended on the client, so the swell, fade and swirl run smoothly.
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, global_position)
	b.put_u8(clampi(roundi(radius * 4.0), 0, 255))
	b.put_u8(clampi(roundi(life * 20.0), 0, 255))
	b.put_u16(clampi(roundi(_t * 1000.0), 0, 65535))
	b.put_u8(clampi(roundi(_seed * 25.0), 0, 255))
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 12


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	position = NetBits.pos_at(a, b, k)
	radius = a.decode_u8(4) / 4.0
	life = a.decode_u8(5) / 20.0
	_t = a.decode_u16(6) / 1000.0
	if b.size() >= 8:
		_t = lerpf(_t, b.decode_u16(6) / 1000.0, k)
	_seed = a.decode_u8(8) / 25.0
	queue_redraw()


func _draw() -> void:
	var r := size_now()
	var fade := clampf((life - _t) / 0.6, 0.0, 1.0)
	var cols := [Color(0.55, 0.78, 0.25, 0.42 * fade), Color(0.68, 0.88, 0.35, 0.38 * fade), Color(0.45, 0.62, 0.2, 0.34 * fade)]
	for i in 7:
		var a := i * TAU / 7.0 + _t * 0.6 + _seed
		var d := r * (0.35 + 0.25 * sin(_t * 2.0 + i))
		var p := Vector2(cos(a) * d, sin(a) * d * 0.6)
		draw_circle(p.round(), maxf(3.0, r * (0.42 + 0.08 * sin(_t * 3.0 + i * 1.7))), cols[i % 3])
	# a few rising stink squiggles
	for i in 3:
		var x := (i - 1) * r * 0.5
		var y := -r * 0.3 - fmod(_t * 14.0 + i * 7.0, r * 0.9)
		var c := Color(0.72, 0.92, 0.4, 0.8 * fade)
		draw_rect(Rect2(Vector2(x + sin(_t * 8.0 + i) * 2.0, y).round(), Vector2(1, 2)), c)
		draw_rect(Rect2(Vector2(x + 1.0 + sin(_t * 8.0 + i + 1.0) * 2.0, y - 2.0).round(), Vector2(1, 2)), c)
