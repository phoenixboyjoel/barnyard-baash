class_name Lantern
extends Node2D
## A swinging barn lantern. Three hits drop it on whoever stands below.

enum LSt { HANGING, FALLING, GONE }

## the lantern's body (cap to base) around position: the hitbox, and where the
## PixelLab sprite's body sits; its hanging ring rises RING px above
const BODY := Rect2(-8, -6, 16, 20)
const RING := 9.0

var arena: Match
var anchor := Vector2(240, 0)
var rope := 60.0
var lst: int = LSt.HANGING
var hits := 0
var _angle := 0.0
var _ang_vel := 0.9
var _vel := Vector2.ZERO
var _gone_t := 0.0
var _hit_cool := 0.0
var _flash := 0.0
var last_hitter := -1
var light: PointLight2D


func setup(p_arena: Match, p_anchor: Vector2, p_rope: float) -> void:
	arena = p_arena
	anchor = p_anchor
	rope = p_rope
	z_index = 15
	position = anchor + Vector2(0, rope)


func rect() -> Rect2:
	if lst == LSt.GONE:
		return Rect2(-9999, -9999, 0, 0)
	return Rect2(position + BODY.position, BODY.size)


func take_attack(attacker: Node, dir: Vector2, kb: float) -> void:
	if lst != LSt.HANGING or _hit_cool > 0.0:
		return
	_hit_cool = 0.25
	hits += 1
	_flash = 0.12
	_ang_vel += signf(dir.x) * clampf(kb / 250.0, 0.6, 2.0)
	if attacker != null and "slot" in attacker:
		last_hitter = int(attacker.slot)
	Audio.sfx("lantern_creak")
	arena.fx.hit_spark(position, false, Const.GOLD)
	if hits >= 3:
		lst = LSt.FALLING
		_vel = Vector2(sin(_angle) * 60.0, 0.0)
		Audio.sfx("lantern_creak", 2.0, 0.8)
		arena.fx.text_pop(position + Vector2(0, -10), "LOOK OUT!", Const.GOLD, true)
		Events.stage_event.emit(&"lantern_drop", {})


func _physics_process(delta: float) -> void:
	_hit_cool = maxf(0.0, _hit_cool - delta)
	_flash = maxf(0.0, _flash - delta)
	match lst:
		LSt.HANGING:
			var acc := -9.0 * sin(_angle)
			_ang_vel += acc * delta
			_ang_vel *= 1.0 - 0.05 * delta
			_angle += _ang_vel * delta
			position = anchor + Vector2(sin(_angle), cos(_angle)) * rope
		LSt.FALLING:
			_vel.y += 700.0 * delta
			var nxt := position + _vel * delta
			var r := Rect2(nxt + BODY.position, BODY.size)
			for f in arena.fighters:
				if f.hittable_by(-1) and r.intersects(f.hurt_rect()):
					_crash()
					return
			var space := get_world_2d().direct_space_state
			var q := PhysicsRayQueryParameters2D.create(position, nxt + Vector2(0, 10), Const.LAYER_WORLD | Const.LAYER_PLATFORM)
			if not space.intersect_ray(q).is_empty() or nxt.y > Const.VIEW.y + 40.0:
				position = nxt
				_crash()
				return
			position = nxt
		LSt.GONE:
			_gone_t -= delta
			if _gone_t <= 0.0:
				lst = LSt.HANGING
				hits = 0
				_angle = 0.4
				_ang_vel = 0.0
				position = anchor + Vector2(sin(_angle), cos(_angle)) * rope
				arena.fx.poof(position)
	if light != null:
		light.position = position + Vector2(0, 4)
		light.energy = 0.0 if lst == LSt.GONE else 1.0
	queue_redraw()


func _crash() -> void:
	var c := position + Vector2(0, 4)
	for f in arena.fighters:
		if not f.hittable_by(-1):
			continue
		var d := f.center() - c
		if d.length() < 30.0:
			d.y = minf(d.y, -10.0)
			f.receive_hit(last_hitter, 500.0, d.normalized(), 2, true, f.center(), "hit_heavy", 0.0, &"hazard")
	Audio.sfx("lantern_crash")
	Juice.shake(0.5)
	arena.fx.chunks(c, Color("f2c230"), 8)
	arena.fx.sparkle(c, Color("ffcc66"))
	arena.fx.ring(c, 28.0, Color("ffcc66"))
	lst = LSt.GONE
	_gone_t = 16.0


func _draw() -> void:
	if lst == LSt.GONE:
		return
	var tex := Art.pl("lantern")
	if lst == LSt.HANGING:
		draw_line(anchor - position, Vector2(0, BODY.position.y - (RING if tex != null else 0.0) + 2.0), Color("5a4030"), 1.0)
	if tex != null:
		# PixelLab lantern; a hit flashes it bright
		draw_texture(tex, Vector2(BODY.position.x, BODY.position.y - RING), Color(1.8, 1.8, 1.8) if _flash > 0.0 else Color.WHITE)
		for i in hits:
			draw_rect(Rect2(-5 + i * 4, BODY.end.y + 1.0, 2, 1), Color("ff6a4d"))
		return
	var c := Color.WHITE if _flash > 0.0 else Color("f2c230")
	draw_rect(Rect2(-5, -4, 10, 14), Const.INK)
	draw_rect(Rect2(-4, -3, 8, 2), Color("6a5a4a"))
	draw_rect(Rect2(-3, -1, 6, 8), Color("ffe9a3") if _flash <= 0.0 else Color.WHITE)
	draw_rect(Rect2(-1, 1, 2, 4), c)
	draw_rect(Rect2(-4, 7, 8, 2), Color("6a5a4a"))
	for i in hits:
		draw_rect(Rect2(-5 + i * 4, 11, 2, 1), Color("ff6a4d"))
