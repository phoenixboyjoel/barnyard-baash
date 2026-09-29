class_name Tractor
extends Node2D
## Drives across the ground floor and launches whatever is in the way.

var arena: Match
var dir := 1
var speed := 150.0
var ground_y := 222.0
var _hit: Array = []
var _t := 0.0
var _tex: Texture2D


func setup(p_arena: Match, p_dir: int, p_ground_y: float) -> void:
	arena = p_arena
	dir = p_dir
	ground_y = p_ground_y
	position = Vector2(-50.0 if dir > 0 else 530.0, ground_y)
	z_index = 20
	_tex = Art.tex("res://assets/art/stages/tractor.png")
	Audio.loop_start("tractor", "tractor_engine", -4.0)


func rect() -> Rect2:
	return Rect2(position.x - 19.0, position.y - 24.0, 38.0, 24.0)


func _physics_process(delta: float) -> void:
	_t += delta
	position.x += dir * speed * delta
	var r := rect()
	for f in arena.fighters:
		if f in _hit or not f.hittable_by(-1):
			continue
		if r.intersects(f.hurt_rect()):
			_hit.append(f)
			var d := Vector2(dir * cos(deg_to_rad(40.0)), -sin(deg_to_rad(40.0)))
			f.receive_hit(-1, 560.0, d, 2, true, f.center(), "hit_heavy", 0.0, &"hazard")
			Audio.sfx("tractor_horn", -2.0)
			arena.fx.text_pop(f.center() + Vector2(0, -16), "RUN OVER!", Color("ff6a4d"), true)
	for p in arena.props:
		if is_instance_valid(p) and not p in _hit and p.can_be_batted() and r.intersects(p.rect()):
			_hit.append(p)
			_fling(p)
	if int(_t * 8.0) != int((_t - delta) * 8.0):
		arena.fx.dust(Vector2(position.x - dir * 16.0, ground_y), 1)
		if int(_t * 8.0) % 3 == 0:
			arena.fx.poof(Vector2(position.x - dir * 4.0, ground_y - 30.0))
	queue_redraw()
	if (dir > 0 and position.x > 540.0) or (dir < 0 and position.x < -60.0):
		Audio.loop_stop("tractor")
		queue_free()


func _fling(p: Node) -> void:
	p.pst = Prop.PSt.THROWN
	p.thrower = null
	p.thrower_slot = -1
	p.freeze = false
	p.linear_velocity = Vector2(dir * 300.0, -260.0)


func _exit_tree() -> void:
	Audio.loop_stop("tractor")


func _draw() -> void:
	var bob := 1.0 if int(_t * 12.0) % 2 == 0 else 0.0
	if _tex != null:
		draw_set_transform(Vector2(0, -bob), 0.0, Vector2(dir, 1))
		draw_texture(_tex, Vector2(-_tex.get_width() * 0.5, -_tex.get_height()))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var ink := Const.INK
	var s := float(dir)
	draw_rect(Rect2(-18, -20 - bob, 30, 12), ink)
	draw_rect(Rect2(-17, -19 - bob, 28, 10), Color("d8352b"))
	draw_rect(Rect2(-17 if s > 0 else 1, -30 - bob, 16, 11), ink)
	draw_rect(Rect2(-16 if s > 0 else 2, -29 - bob, 14, 9), Color("f2e6c8"))
	draw_rect(Rect2(8 * s - 1, -26 - bob, 2, 6), ink)
	draw_circle(Vector2(-10 * s, -8), 8.0, ink)
	draw_circle(Vector2(-10 * s, -8), 5.0, Color("3a3a44"))
	draw_circle(Vector2(12 * s, -5), 5.0, ink)
	draw_circle(Vector2(12 * s, -5), 3.0, Color("3a3a44"))
