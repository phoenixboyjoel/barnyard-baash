class_name Tongue
extends Node2D
## The frog's tongue. It shoots out, then: yanks an animal toward the frog,
## fetches a prop into the frog's hands, or grapples terrain and zips the
## frog there. Drawn in world coordinates.

enum TSt { OUT, BACK, GRAPPLE }

const MAX_LEN := 82.0
const SPEED := 560.0

var owner_f: Fighter
var arena: Match
var dir := Vector2.RIGHT
var length := 0.0
var tst: int = TSt.OUT
var grappling := false
var _prop: Prop = null
var _anchor := Vector2.ZERO
var _grapple_t := 0.0
## Online mirror: only draws the host's tongue, from its two ends.
var puppet := false
## Online: the two ends as last sent (host) or shown (client).
var _net_a := Vector2.ZERO
var _net_b := Vector2.ZERO


func setup(p_owner: Fighter, p_arena: Match, p_dir: Vector2) -> void:
	owner_f = p_owner
	arena = p_arena
	dir = p_dir
	z_index = 11


func origin() -> Vector2:
	var m := owner_f.def.mouth
	return owner_f.global_position + Vector2(m.x * owner_f.facing, m.y) * owner_f.size_mult


func tip() -> Vector2:
	return origin() + dir * length


func _physics_process(delta: float) -> void:
	if puppet:
		return
	if owner_f == null or not is_instance_valid(owner_f) or owner_f.st != Fighter.St.ATTACK:
		_release()
		return
	match tst:
		TSt.OUT:
			var before := tip()
			length += SPEED * delta
			var now := tip()
			var r := Rect2(now - Vector2(4, 4), Vector2(8, 8))
			for f in arena.fighters:
				if f == owner_f or not f.hittable_by(owner_f.slot):
					continue
				if r.intersects(f.hurt_rect()):
					var toward := (origin() - f.center()).normalized()
					toward.y = minf(toward.y, -0.25)
					f.receive_hit(owner_f.slot, 300.0, toward.normalized(), 1, true, now, "tongue_slurp", 0.04)
					arena.fx.text_pop(f.center() + Vector2(0, -14), "GOTCHA!", Color("ff8ab0"))
					tst = TSt.BACK
					return
			for p in arena.props:
				if is_instance_valid(p) and (p.can_pickup() or p.pst == Prop.PSt.THROWN) and r.intersects(p.rect()):
					_prop = p
					p.pick_up(owner_f)
					p.tongue_hold = true
					Audio.sfx("tongue_slurp", -3.0)
					tst = TSt.BACK
					return
			var space := get_world_2d().direct_space_state
			var q := PhysicsRayQueryParameters2D.create(before, now, Const.LAYER_WORLD | Const.LAYER_PLATFORM)
			var hit := space.intersect_ray(q)
			if not hit.is_empty():
				_anchor = hit["position"]
				tst = TSt.GRAPPLE
				grappling = true
				Audio.sfx("tongue_slurp", -2.0, 1.3)
				arena.fx.dust(_anchor, 3)
				return
			if length >= MAX_LEN:
				tst = TSt.BACK
		TSt.BACK:
			length -= SPEED * 1.3 * delta
			if _prop != null and is_instance_valid(_prop):
				_prop.global_position = tip()
			if length <= 2.0:
				if _prop != null and is_instance_valid(_prop):
					_prop.tongue_hold = false
					if owner_f.held_prop == null:
						owner_f.held_prop = _prop
					else:
						_prop.drop(owner_f)
				_prop = null
				_release()
		TSt.GRAPPLE:
			_grapple_t += delta
			var to := _anchor - owner_f.center()
			dir = (_anchor - origin()).normalized()
			length = origin().distance_to(_anchor)
			owner_f.velocity = to.normalized() * 430.0
			if to.length() < 14.0 or _grapple_t > 0.45:
				owner_f.velocity = Vector2(owner_f.velocity.x * 0.5, minf(owner_f.velocity.y * 0.5, -170.0))
				owner_f.air_jumps_left = maxi(owner_f.air_jumps_left, 1)
				_release()
				return
	queue_redraw()


func _release() -> void:
	if _prop != null and is_instance_valid(_prop) and _prop.tongue_hold:
		_prop.tongue_hold = false
		_prop.drop(owner_f if is_instance_valid(owner_f) else null)
	_prop = null
	queue_free()


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: the mouth end and the tip, in world coordinates (8 bytes). The client
## blends both, so the root stays on its (equally blended) frog.
func net_pack() -> PackedByteArray:
	if owner_f != null and is_instance_valid(owner_f):
		_net_a = origin()
		_net_b = tip()
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, _net_a)
	NetBits.put_pos(b, _net_b)
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 11


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	_net_a = NetBits.pos_at(a, b, k)
	_net_b = NetBits.pos_at(a, b, k, 4)
	queue_redraw()


func _draw() -> void:
	var a := _net_a
	var b := _net_b
	if not puppet:
		if owner_f == null or not is_instance_valid(owner_f):
			return
		a = origin()
		b = tip()
	draw_line(a, b, Const.INK, 4.0)
	draw_line(a, b, Color("ff7aa8"), 2.0)
	draw_circle(b, 3.0, Const.INK)
	draw_circle(b, 2.2, Color("ff9abf"))
