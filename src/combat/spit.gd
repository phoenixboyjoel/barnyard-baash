class_name Spit
extends Node2D
## The llama's loogie. Hits make the target slimed (slippery) for a while;
## hitting the floor leaves a small slime puddle.

var owner_f: Fighter
var arena: Match
var vel := Vector2.ZERO
var size := 1.0
var _t := 0.0
## Online mirror: only draws what the host's spit looks like.
var puppet := false


func setup(p_owner: Fighter, p_arena: Match, p_vel: Vector2, p_size: float) -> void:
	owner_f = p_owner
	arena = p_arena
	vel = p_vel
	size = p_size
	z_index = 12
	global_position = p_owner.global_position + Vector2(p_owner.def.mouth.x * p_owner.facing, p_owner.def.mouth.y) * p_owner.size_mult


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	vel.y += 260.0 * delta
	var nxt := global_position + vel * delta
	var space := get_world_2d().direct_space_state
	var q := PhysicsRayQueryParameters2D.create(global_position, nxt, Const.LAYER_WORLD | Const.LAYER_PLATFORM)
	var res := space.intersect_ray(q)
	if not res.is_empty() and (vel.y > 0.0 or (res["collider"] as CollisionObject2D).collision_layer & Const.LAYER_WORLD):
		global_position = res["position"]
		_splat(null)
		return
	global_position = nxt
	var half := 4.0 * size
	var r := Rect2(global_position - Vector2(half, half), Vector2(half, half) * 2.0)
	for f in arena.fighters:
		if f == owner_f or not f.hittable_by(owner_f.slot):
			continue
		if r.intersects(f.hurt_rect()):
			_splat(f)
			return
	for p in arena.props:
		if is_instance_valid(p) and p.can_be_batted() and r.intersects(p.rect()):
			p.batted(owner_f, vel.normalized(), 260.0 * size)
	if _t > 1.6 or global_position.y > Const.VIEW.y + 40.0:
		queue_free()
	queue_redraw()


func _splat(f: Fighter) -> void:
	if f != null:
		var d := Vector2(signf(vel.x) if vel.x != 0.0 else float(owner_f.facing), -0.35).normalized()
		f.receive_hit(owner_f.slot, 360.0 * size, d, 2, true, f.center(), "slime", 0.04)
		f.slimed_t = maxf(f.slimed_t, 2.4 * size)
		arena.fx.text_pop(f.center() + Vector2(0, -16), "SLIMED!", Color("9ff06a"))
		Events.fighter_slimed.emit(owner_f.slot, f.slot)
	else:
		arena.stage.add_puddle(global_position, 18.0 * size, &"slip", 4.0, Color("b8f07a"))
	Audio.sfx("slime", -2.0)
	arena.fx.splash(global_position, Color("b8f07a"), 8)
	queue_free()


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: position, size and flight angle (6 bytes).
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, global_position)
	b.put_u8(clampi(roundi(size * 100.0), 0, 255))
	b.put_u8(NetBits.angle(vel.angle()))
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 12


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	position = NetBits.pos_at(a, b, k)
	size = a.decode_u8(4) / 100.0
	vel = Vector2.from_angle(NetBits.angle_of(a.decode_u8(5)))
	queue_redraw()


func _draw() -> void:
	var s := size
	draw_circle(Vector2.ZERO, 3.5 * s, Const.INK)
	draw_circle(Vector2.ZERO, 2.6 * s, Color("c8f58a"))
	draw_rect(Rect2(Vector2(-1, -2) * s, Vector2(1, 1)), Color.WHITE)
	var back := -vel.normalized() * 5.0 * s
	draw_circle(back, 1.5 * s, Color("b8f07a"))
	draw_circle(back * 1.8, 1.0 * s, Color("a8e070"))
