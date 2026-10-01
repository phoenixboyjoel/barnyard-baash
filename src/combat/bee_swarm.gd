class_name BeeSwarm
extends Node2D
## Angry bees from a broken hive. Chases the nearest animal and stings.

var arena: Match
var owner_slot := -1
var life := 4.8
var _t := 0.0
var _sting_t := 0.0
var _target: Fighter = null
var _retarget := 0.0
var _vel := Vector2.ZERO
var _loop_key := ""
## Online mirror: only draws what the host's swarm looks like.
var puppet := false


func setup(p_arena: Match, p_owner_slot: int) -> void:
	arena = p_arena
	owner_slot = p_owner_slot
	z_index = 12
	_loop_key = "bees%d" % get_instance_id()
	Audio.loop_start(_loop_key, "bees", -6.0)


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	_retarget -= delta
	_sting_t -= delta
	if _retarget <= 0.0 or _target == null or not is_instance_valid(_target) or not _target.is_alive():
		_retarget = 0.8
		_target = _pick_target()
	if _target != null:
		var to := _target.center() - global_position
		_vel = _vel.move_toward(to.normalized() * 78.0, 260.0 * delta)
		if to.length() < 10.0 and _sting_t <= 0.0 and _target.hittable_by(owner_slot if _t > 1.0 else -1):
			_sting_t = 0.45
			var d := Vector2(randf_range(-1.0, 1.0), -1.0).normalized()
			_target.receive_hit(owner_slot, 95.0, d, 1, false, _target.center(), "peck", 0.015, &"hazard")
			arena.fx.text_pop(_target.center() + Vector2(0, -12), "OW!", Color("ffe14d"))
	else:
		_vel = _vel.move_toward(Vector2.ZERO, 200.0 * delta)
	global_position += _vel * delta
	queue_redraw()
	if _t >= life:
		queue_free()


func _pick_target() -> Fighter:
	var best: Fighter = null
	var best_d := INF
	for f in arena.fighters:
		if not f.is_alive() or f.st == Fighter.St.SPAWN:
			continue
		if f.slot == owner_slot and _t < 1.2:
			continue
		var d := f.center().distance_squared_to(global_position)
		if d < best_d:
			best_d = d
			best = f
	return best


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: just the position (4 bytes); the bees buzz on the client's clock.
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, global_position)
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 12


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	position = NetBits.pos_at(a, b, k)
	_t = Time.get_ticks_msec() / 1000.0
	queue_redraw()


func _draw() -> void:
	for i in 7:
		var a := _t * (9.0 + i) + i * 1.7
		var p := Vector2(cos(a) * (3.0 + i % 3 * 2.0), sin(a * 1.3) * (2.0 + i % 2 * 2.0))
		p = p.round()
		draw_rect(Rect2(p, Vector2(2, 1)), Color("ffd21e"))
		draw_rect(Rect2(p + Vector2(1, 0), Vector2(1, 1)), Const.INK)
		if int(_t * 30.0 + i) % 2 == 0:
			draw_rect(Rect2(p + Vector2(0, -1), Vector2(1, 1)), Color(1, 1, 1, 0.8))


func _exit_tree() -> void:
	if not puppet:
		Audio.loop_stop(_loop_key)
