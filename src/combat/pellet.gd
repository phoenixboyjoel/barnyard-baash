class_name Pellet
extends Node2D
## Farm-weapon shots. A slingshot pebble flies nearly straight and taps;
## a corn-cannon cob arcs and bursts into popcorn.

var kind: StringName = &"pebble"
var owner_slot := -1
var arena: Match
var vel := Vector2.ZERO
var _t := 0.0
var _tex: Texture2D
## Online mirror: only draws what the host's shot looks like.
var puppet := false


func setup(owner_f: Fighter, p_arena: Match, p_kind: StringName, p_vel: Vector2, pos: Vector2) -> void:
	owner_slot = owner_f.slot
	arena = p_arena
	kind = p_kind
	vel = p_vel
	global_position = pos
	z_index = 12
	_load_tex()


func _load_tex() -> void:
	_tex = Art.tex("res://assets/art/props/%s.png" % ("pebble" if kind == &"pebble" else "corn_shot"))


func _half() -> Vector2:
	return Vector2(2.0, 2.0) if kind == &"pebble" else Vector2(4.0, 3.0)


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	vel.y += (140.0 if kind == &"pebble" else 420.0) * delta
	var nxt := global_position + vel * delta
	var space := get_world_2d().direct_space_state
	var q := PhysicsRayQueryParameters2D.create(global_position, nxt, Const.LAYER_WORLD | Const.LAYER_PLATFORM)
	var res := space.intersect_ray(q)
	if not res.is_empty() and (vel.y > 0.0 or (res["collider"] as CollisionObject2D).collision_layer & Const.LAYER_WORLD):
		global_position = res["position"]
		_impact(null)
		return
	global_position = nxt
	var r := Rect2(global_position - _half(), _half() * 2.0)
	for f in arena.fighters:
		if f.slot == owner_slot or not f.hittable_by(owner_slot):
			continue
		if r.intersects(f.hurt_rect()):
			_impact(f)
			return
	if kind == &"pebble":
		for p in arena.props:
			if is_instance_valid(p) and p.can_be_batted() and r.intersects(p.rect()):
				var owner := arena.fighter_for_slot(owner_slot)
				if owner != null:
					p.batted(owner, vel.normalized(), 220.0)
				_impact(null)
				return
	if _t > 2.2 or global_position.y > Const.VIEW.y + 40.0 or global_position.x < -40.0 or global_position.x > Const.VIEW.x + 40.0:
		queue_free()
	queue_redraw()


func _impact(f: Fighter) -> void:
	if kind == &"pebble":
		if f != null:
			var d := Vector2(signf(vel.x) if vel.x != 0.0 else 1.0, -0.3).normalized()
			f.receive_hit(owner_slot, 240.0, d, 1, false, f.center(), "pebble_hit", 0.03, &"prop")
		else:
			Audio.sfx("pebble_hit", -8.0)
		arena.fx.sparkle(global_position, Color.WHITE)
		queue_free()
		return
	# corn cob: popcorn blast
	var pos := global_position
	Audio.sfx("popcorn_burst", -4.0)
	Juice.shake(0.3)
	arena.fx.ring(pos, 34.0, Color("ffe14d"))
	arena.fx.popcorn(pos, 16)
	for o in arena.fighters:
		if not o.hittable_by(owner_slot) or o.slot == owner_slot:
			continue
		var d := o.center() - pos
		if d.length() <= 34.0 + o.body_w() * 0.5:
			d.y = minf(d.y, -8.0)
			o.receive_hit(owner_slot, 380.0, d.normalized(), 2, true, o.center(), "hit_heavy", 0.0, &"prop")
	queue_free()


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: position and kind (5 bytes), plus the cob's spin angle (6).
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, global_position)
	b.put_u8(0 if kind == &"pebble" else 1)
	if kind != &"pebble":
		b.put_u8(NetBits.angle(vel.angle()))
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 12
	_load_tex()


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	position = NetBits.pos_at(a, b, k)
	var kd: StringName = &"pebble" if a.decode_u8(4) == 0 else &"corn"
	if kd != kind:
		kind = kd
		_load_tex()
	if a.size() > 5:
		vel = Vector2.from_angle(NetBits.angle_of(a.decode_u8(5)))
	queue_redraw()


func _draw() -> void:
	if _tex == null:
		draw_rect(Rect2(-_half(), _half() * 2.0), Color("9aa3ad") if kind == &"pebble" else Color("ffd23a"))
		return
	draw_set_transform(Vector2.ZERO, vel.angle() if kind == &"corn" else 0.0, Vector2.ONE)
	draw_texture(_tex, -_tex.get_size() * 0.5)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
