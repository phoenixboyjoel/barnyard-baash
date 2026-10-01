class_name EggBomb
extends Node2D
## The chicken's aerial heavy: an egg that drops and bursts on anything.

var owner_f: Fighter
var arena: Match
var vel := Vector2(0, 60)
var _t := 0.0
var _done := false
## Online mirror: only draws what the host's egg looks like.
var puppet := false


func setup(p_owner: Fighter, p_arena: Match) -> void:
	owner_f = p_owner
	arena = p_arena
	vel = Vector2(p_owner.velocity.x * 0.3, 80.0)
	z_index = 9


func _physics_process(delta: float) -> void:
	if _done or puppet:
		return
	_t += delta
	vel.y = minf(vel.y + 700.0 * delta, 420.0)
	var nxt := global_position + vel * delta
	var space := get_world_2d().direct_space_state
	var q := PhysicsRayQueryParameters2D.create(global_position, nxt + Vector2(0, 3), Const.LAYER_WORLD | Const.LAYER_PLATFORM)
	var res := space.intersect_ray(q)
	if not res.is_empty():
		global_position = res["position"]
		_burst()
		return
	global_position = nxt
	var r := Rect2(global_position - Vector2(4, 5), Vector2(8, 9))
	for f in arena.fighters:
		if f == owner_f or not f.hittable_by(owner_f.slot):
			continue
		if r.intersects(f.hurt_rect()):
			_burst()
			return
	if _t > 3.0 or global_position.y > Const.VIEW.y + 60.0:
		queue_free()
	queue_redraw()


func _burst() -> void:
	_done = true
	var c := global_position
	var radius := 22.0
	for f in arena.fighters:
		if not f.hittable_by(owner_f.slot) or f == owner_f:
			continue
		var fc := f.center()
		if fc.distance_to(c) <= radius + f.body_w() * 0.5:
			var d := (fc - c)
			d.y = minf(d.y, -8.0)
			f.receive_hit(owner_f.slot, 330.0, d.normalized(), 2, true, (fc + c) * 0.5, "egg_crack")
	for p in arena.props:
		if is_instance_valid(p) and p.can_be_batted() and p.global_position.distance_to(c) < radius:
			p.batted(owner_f, (p.global_position - c + Vector2(0, -6)).normalized(), 280.0)
	Audio.sfx("egg_crack")
	Audio.sfx("stomp", -10.0, 1.4)
	Juice.shake(0.25)
	arena.fx.splash(c, Color("ffd23a"), 12)
	arena.fx.ring(c, radius, Color("fff5de"))
	arena.stage.add_puddle(c, 22.0, &"slip", 4.0, Color("ffd23a"))
	queue_free()


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: just the position (4 bytes); the egg always looks the same.
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, global_position)
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 9


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	position = NetBits.pos_at(a, b, k)


func _draw() -> void:
	draw_rect(Rect2(-3, -4, 6, 7), Const.INK)
	draw_rect(Rect2(-2, -5, 4, 1), Const.INK)
	draw_rect(Rect2(-2, -3, 4, 5), Color("fff5de"))
	draw_rect(Rect2(-1, -4, 2, 1), Color("fff5de"))
	draw_rect(Rect2(-1, -3, 1, 1), Color.WHITE)
