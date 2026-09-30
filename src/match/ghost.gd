class_name RevengeGhost
extends Node2D
## A knocked-out animal comes back as a see-through ghost and floats along the
## top of the screen for the rest of the round. Revenge: LIGHT (or GRAB) drops
## an egg, HEAVY yells BOO and shoves whoever is close. Ghosts can't be hit.

const SPEED := 150.0
const EGG_COOL := 3.2
const BOO_COOL := 5.0
const BOO_RADIUS := 56.0
const TOP := 24.0
const BOTTOM := 96.0

var m: Match
var slot := -1
var device := ""
var cpu := false
var level := 1
var color := Color.WHITE
var facing := 1
var _egg_t := 1.5
var _boo_t := 2.5
var _t := 0.0
var _think := 0.0
var _goal_x := 240.0
var _sprite: AnimatedSprite2D
var _rng := RandomNumberGenerator.new()


func setup(p_m: Match, f: Fighter) -> void:
	m = p_m
	slot = f.slot
	device = f.device
	cpu = f.brain != null
	level = int(Game.rules.get("cpu_level", 1))
	color = f.color
	_rng.seed = slot * 977 + int(m.time * 100.0)
	var animal := StringName(str(Game.players[slot]["animal"]))
	var skin := int(Game.players[slot]["skin"])
	position = Vector2(clampf(f.global_position.x, 30.0, 450.0), 40.0)
	_goal_x = position.x
	z_index = 34
	if Art.has_sheet(animal):
		_sprite = AnimatedSprite2D.new()
		_sprite.sprite_frames = Art.fighter_frames(animal)
		_sprite.centered = false
		_sprite.offset = -Art.sheet_origin(animal)
		_sprite.material = Art.make_fighter_material(animal, skin, color, color.darkened(0.45))
		_sprite.modulate = Color(0.85, 0.95, 1.1, 0.55)
		_sprite.position = Vector2(0, 8)
		add_child(_sprite)
		_sprite.play(&"fall" if _sprite.sprite_frames.has_animation(&"fall") else &"idle")
	Audio.sfx("ghost_woo", -6.0)
	m.fx.poof(position)
	Events.ghost_rise.emit(slot)


func _physics_process(delta: float) -> void:
	_t += delta
	if m == null or m.phase != Match.Phase.FIGHT:
		queue_redraw()
		return
	_egg_t -= delta
	_boo_t -= delta
	var mv := Vector2.ZERO
	var drop := false
	var boo := false
	if cpu:
		var r := _cpu_input(delta)
		mv = r[0]
		drop = r[1]
		boo = r[2]
	elif device != "":
		var inp := Controls.frame(device)
		mv = inp.move
		drop = inp.pressed[InputFrame.LIGHT] or inp.pressed[InputFrame.GRAB]
		boo = inp.pressed[InputFrame.HEAVY]
	if absf(mv.x) > 0.2:
		facing = 1 if mv.x > 0.0 else -1
	position += mv * SPEED * delta
	position.x = clampf(position.x, 16.0, Const.VIEW.x - 16.0)
	position.y = clampf(position.y, TOP, BOTTOM)
	if drop and _egg_t <= 0.0:
		_egg_t = EGG_COOL
		var e := m.spawn_prop(&"egg", position + Vector2(0, 12))
		e.pst = Prop.PSt.THROWN
		e.thrower_slot = slot
		e.linear_velocity = Vector2(0.0, 170.0)
		m.note_special(slot, &"ghost_egg")
		Audio.sfx("egg_drop", -8.0)
	if boo and _boo_t <= 0.0:
		_boo_t = BOO_COOL
		Audio.sfx("ghost_boo", -4.0)
		m.fx.ring(position, BOO_RADIUS, Color(0.8, 0.9, 1.0))
		m.fx.text_pop(position + Vector2(0, -10), "BOO!", Color("dfe6ff"), true)
		for f in m.fighters:
			if f.is_alive() and f.hittable_by(slot) and f.center().distance_to(position) < BOO_RADIUS:
				var d := (f.center() - position).normalized() + Vector2(0, -0.3)
				f.receive_hit(slot, 150.0, d.normalized(), 1, false, f.center(), "hit_light", 0.02)
	if _sprite != null:
		_sprite.flip_h = facing < 0
		_sprite.position = Vector2(0, 8 + sin(_t * 3.0) * 2.0)
	queue_redraw()


## CPU ghosts drift over the most dangerous animal still standing and drop eggs.
func _cpu_input(delta: float) -> Array:
	_think -= delta
	if _think <= 0.0:
		_think = _rng.randf_range(0.8, 1.6)
		var best: Fighter = null
		var best_w := -1
		for f in m.fighters:
			if f.is_alive() and f.st != Fighter.St.SPAWN and f.hittable_by(slot):
				var w := Game.round_wins[f.slot] * 10 + _rng.randi() % 10
				if w > best_w:
					best_w = w
					best = f
		if best != null:
			_goal_x = best.global_position.x + best.velocity.x * 0.3
	var dx := _goal_x - position.x
	var mv := Vector2(clampf(dx / 30.0, -1.0, 1.0), sin(_t * 0.7) * 0.3)
	var drop := absf(dx) < 12.0 and _rng.randf() < 0.05 * (level + 1)
	var boo := false
	for f in m.fighters:
		if f.is_alive() and f.hittable_by(slot) and f.center().distance_to(position) < BOO_RADIUS * 0.8:
			boo = _rng.randf() < 0.02
	return [mv, drop, boo]


func _draw() -> void:
	# halo, and a sheet-less fallback
	var bob := sin(_t * 3.0) * 2.0
	draw_arc(Vector2(0, -14 + bob), 7.0, 0.0, TAU, 16, Color(1.0, 0.9, 0.4, 0.9), 1.0)
	if _sprite == null:
		draw_circle(Vector2(0, bob), 8.0, Color(color, 0.5))
	var tri := PackedVector2Array([Vector2(-2, -22 + bob), Vector2(2, -22 + bob), Vector2(0, -20 + bob)])
	draw_colored_polygon(tri, color)
	if _egg_t > 0.0 and m != null and m.phase == Match.Phase.FIGHT:
		var pct := 1.0 - clampf(_egg_t / EGG_COOL, 0.0, 1.0)
		draw_rect(Rect2(-7, 14 + bob, 14, 2), Color(Const.INK, 0.6))
		draw_rect(Rect2(-7, 14 + bob, 14 * pct, 2), Color(color, 0.8))
