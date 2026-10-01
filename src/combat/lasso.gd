class_name LassoLoop
extends Node2D
## The lasso's rope. The loop flies out from the holder's hand; the first
## animal it catches gets YOINKED back past the thrower. Misses reel back in.
## Drawn in world coordinates.

enum LSt { OUT, BACK }

const MAX_LEN := 150.0
const SPEED := 520.0
const YOINK_KB := 390.0

var owner_f: Fighter
var arena: Match
var prop: Prop
var dir := Vector2.RIGHT
var length := 0.0
var lst: int = LSt.OUT
var _t := 0.0
## Online mirror: only draws the host's rope, from its two ends.
var puppet := false
## Online: the two ends as last sent (host) or shown (client).
var _net_a := Vector2.ZERO
var _net_b := Vector2.ZERO


func setup(p_owner: Fighter, p_arena: Match, p_prop: Prop, p_dir: Vector2) -> void:
	owner_f = p_owner
	arena = p_arena
	prop = p_prop
	dir = p_dir
	z_index = 11
	if Game.autotest.has("autotest"):
		arena.event_log.append("WEAPON t=%.2f shot=%d lasso slot%d" % [arena.time, arena._shot_n, owner_f.slot])


func origin() -> Vector2:
	return owner_f.global_position + Vector2(owner_f.facing * 12.0, -owner_f.body_h() * 0.55)


func tip() -> Vector2:
	return origin() + dir * length


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	if owner_f == null or not is_instance_valid(owner_f) or not owner_f.is_alive() \
			or prop == null or not is_instance_valid(prop) or owner_f.held_prop != prop:
		queue_free()
		return
	match lst:
		LSt.OUT:
			length += SPEED * delta
			var r := Rect2(tip() - Vector2(6, 6), Vector2(12, 12))
			for f in arena.fighters:
				if f == owner_f or not f.hittable_by(owner_f.slot):
					continue
				if r.intersects(f.hurt_rect()):
					_yoink(f)
					lst = LSt.BACK
					return
			if length >= MAX_LEN:
				lst = LSt.BACK
		LSt.BACK:
			length -= SPEED * 1.4 * delta
			if length <= 2.0:
				queue_free()
				return
	queue_redraw()


## Pull the caught animal back toward (and past) the thrower.
func _yoink(f: Fighter) -> void:
	var toward := owner_f.center() - f.center()
	var d := Vector2(signf(toward.x) if toward.x != 0.0 else -float(owner_f.facing), -0.45).normalized()
	f.receive_hit(owner_f.slot, YOINK_KB, d, 1, true, tip(), "sack_grab", 0.05, &"prop")
	arena.fx.text_pop(f.center() + Vector2(0, -16), "YOINK!", Color("f4dc9a"), true)
	Audio.sfx("whistle", -8.0)
	Events.lassoed.emit(f.slot, owner_f.slot)
	arena.note_special(owner_f.slot, &"lasso_yoink")


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: the hand end and the loop, in world coordinates, and which way the
## loop faces (9 bytes). The rope's sag and spin run on the client's clock.
func net_pack() -> PackedByteArray:
	if owner_f != null and is_instance_valid(owner_f):
		_net_a = origin()
		_net_b = tip()
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, _net_a)
	NetBits.put_pos(b, _net_b)
	b.put_u8(1 if dir.x < 0.0 else 0)
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	z_index = 11


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	_net_a = NetBits.pos_at(a, b, k)
	_net_b = NetBits.pos_at(a, b, k, 4)
	dir = Vector2.LEFT if a.decode_u8(8) == 1 else Vector2.RIGHT
	_t = Time.get_ticks_msec() / 1000.0
	queue_redraw()


func _draw() -> void:
	var a := _net_a
	var b := _net_b
	if not puppet:
		if owner_f == null or not is_instance_valid(owner_f):
			return
		a = origin()
		b = tip()
	# a little sag in the rope while it flies
	var mid := (a + b) * 0.5 + Vector2(0, 4.0 + sin(_t * 18.0) * 1.5)
	var pts := PackedVector2Array([a, mid, b])
	draw_polyline(pts, Const.INK, 3.0)
	draw_polyline(pts, Color("d9b36a"), 1.0)
	# the loop, spinning while it flies out
	var rx := 6.0
	var ry := 3.5 + absf(sin(_t * 20.0)) * 2.0
	var ring := PackedVector2Array()
	for i in 13:
		var ang := TAU * i / 12.0
		ring.append(b + Vector2(cos(ang) * rx * signf(dir.x if dir.x != 0.0 else 1.0), sin(ang) * ry))
	draw_polyline(ring, Const.INK, 3.0)
	draw_polyline(ring, Color("f4dc9a"), 1.0)
