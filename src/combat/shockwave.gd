class_name Shockwave
extends Node2D
## A dust wave that rolls along the ground from a stomp. It dies at ledges.

var owner_f: Fighter
var arena: Match
var dir := 1
var speed := 210.0
var life := 0.25
var kb := 320.0
var angle := 78.0
var height := 1.0
var _t := 0.0
var _hit: Array = []
## Online mirror: only draws what the host's wave looks like.
var puppet := false


func setup(p_owner: Fighter, p_arena: Match, p_dir: int, p_kb: float, p_angle: float, p_life: float, p_height: float) -> void:
	owner_f = p_owner
	arena = p_arena
	dir = p_dir
	kb = p_kb
	angle = p_angle
	life = p_life
	height = p_height
	_hit.append(owner_f)
	z_index = 8


func rect() -> Rect2:
	var w := 12.0
	var h := 10.0 * height
	return Rect2(global_position.x - w * 0.5, global_position.y - h, w, h)


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	var nx := global_position.x + dir * speed * delta
	if not arena.stage.has_ground(Vector2(nx, global_position.y)):
		queue_free()
		return
	global_position.x = nx
	var r := rect()
	for f in arena.fighters:
		if f in _hit or not f.hittable_by(owner_f.slot):
			continue
		if r.intersects(f.hurt_rect()):
			var a := deg_to_rad(angle)
			var d := Vector2(cos(a) * dir, -sin(a)).normalized()
			f.receive_hit(owner_f.slot, kb, d, 2, true, r.get_center(), "shockwave")
			_hit.append(f)
	for p in arena.props:
		if is_instance_valid(p) and not p in _hit and p.can_be_batted() and r.intersects(p.rect()):
			p.batted(owner_f, Vector2(dir * 0.3, -1.0).normalized(), kb * 0.7)
			_hit.append(p)
	if int(_t * 40.0) != int((_t - delta) * 40.0):
		arena.fx.dust(global_position, 1)
	queue_redraw()
	if _t >= life:
		queue_free()


# ------------------------------------------------------------------ online mirror

func net_kind() -> Array:
	return [NetBits.kind(self)]


## Host: position, fade, and direction times height (6 bytes).
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	NetBits.put_pos(b, global_position)
	b.put_u8(NetBits.unit(1.0 - _t / life))
	b.put_8(dir * clampi(roundi(height * 50.0), 1, 127))
	return b.data_array


func net_puppet_setup(m: Match, _args: Array) -> void:
	puppet = true
	arena = m
	life = 1.0
	z_index = 8


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	position = NetBits.pos_at(a, b, k)
	_t = 1.0 - NetBits.unit_at(a, b, k, 4)
	var hd := a.decode_s8(5)
	dir = 1 if hd >= 0 else -1
	height = absi(hd) / 50.0
	queue_redraw()


func _draw() -> void:
	var fade := 1.0 - _t / life
	var h := 8.0 * height
	var c := Color(1.0, 0.95, 0.8, 0.85 * fade)
	for i in 4:
		var x := -dir * i * 3.0
		var hh := h * (1.0 - i * 0.22)
		draw_rect(Rect2(x - 1.0, -hh, 2.0, hh), c)
	draw_rect(Rect2(-6.0, -2.0, 12.0, 2.0), Color(0.75, 0.6, 0.4, 0.9 * fade))
