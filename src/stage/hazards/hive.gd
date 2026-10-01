class_name Hive
extends Node2D
## The orchard's beehive, hanging on a rope. Two hits knock it down; it bursts
## where it lands and the bees chase everyone except whoever hit it. It grows
## back after a while.

enum HSt { HANGING, FALLING, GONE }

var arena: Match
var anchor := Vector2(240, 0)
var rope := 70.0
var hst: int = HSt.HANGING
var hits := 0
var last_hitter := -1
var _angle := 0.0
var _ang_vel := 0.6
var _vel := Vector2.ZERO
var _gone_t := 0.0
var _hit_cool := 0.0
var _flash := 0.0
var _tex: Texture2D


func setup(p_arena: Match, p_anchor: Vector2, p_rope: float) -> void:
	arena = p_arena
	anchor = p_anchor
	rope = p_rope
	z_index = 15
	position = anchor + Vector2(0, rope)
	_tex = Art.prop_tex(&"beehive")


func rect() -> Rect2:
	if hst != HSt.HANGING:
		return Rect2(-9999, -9999, 0, 0)
	return Rect2(position.x - 7.0, position.y - 2.0, 14.0, 16.0)


func take_attack(attacker: Node, dir: Vector2, kb: float) -> void:
	if hst != HSt.HANGING or _hit_cool > 0.0:
		return
	_hit_cool = 0.25
	hits += 1
	_flash = 0.12
	_ang_vel += signf(dir.x) * clampf(kb / 260.0, 0.6, 2.0)
	if attacker != null and "slot" in attacker:
		last_hitter = int(attacker.slot)
	Audio.sfx("bees", -8.0, 1.3)
	arena.fx.hit_spark(position + Vector2(0, 6), false, Const.GOLD)
	if hits >= 2:
		hst = HSt.FALLING
		_vel = Vector2(sin(_angle) * 70.0 + dir.x * 60.0, -40.0)
		arena.fx.text_pop(position + Vector2(0, -8), "UH OH...", Const.GOLD, true)
		Events.stage_event.emit(&"hive_drop", {"slot": last_hitter})


func _physics_process(delta: float) -> void:
	if Net.mirroring():
		# an online client shows the host's hive (net_apply)
		queue_redraw()
		return
	_hit_cool = maxf(0.0, _hit_cool - delta)
	_flash = maxf(0.0, _flash - delta)
	match hst:
		HSt.HANGING:
			_ang_vel += -9.0 * sin(_angle) * delta
			_ang_vel *= 1.0 - 0.05 * delta
			_angle += _ang_vel * delta
			position = anchor + Vector2(sin(_angle), cos(_angle)) * rope
		HSt.FALLING:
			_vel.y += 700.0 * delta
			var nxt := position + _vel * delta
			var space := get_world_2d().direct_space_state
			var q := PhysicsRayQueryParameters2D.create(position, nxt + Vector2(0, 10), Const.LAYER_WORLD | Const.LAYER_PLATFORM)
			var hit_fighter := false
			var r := Rect2(nxt.x - 7.0, nxt.y - 2.0, 14.0, 16.0)
			for f in arena.fighters:
				if f.hittable_by(last_hitter) and r.intersects(f.hurt_rect()):
					hit_fighter = true
			position = nxt
			if hit_fighter or not space.intersect_ray(q).is_empty() or nxt.y > Const.VIEW.y + 40.0:
				_burst()
		HSt.GONE:
			_gone_t -= delta
			if _gone_t <= 0.0:
				hst = HSt.HANGING
				hits = 0
				_angle = 0.0
				_ang_vel = 0.5
				position = anchor + Vector2(0, rope)
				arena.fx.poof(position)
	queue_redraw()


func _burst() -> void:
	hst = HSt.GONE
	_gone_t = 16.0
	if position.y < Const.VIEW.y + 20.0:
		arena.spawn_bees(position + Vector2(0, -4), last_hitter)
		Audio.sfx("hive_break", -2.0)
		arena.fx.chunks(position, Color("d99a2b"), 8)
		arena.fx.text_pop(position + Vector2(0, -12), "BZZZZ!", Const.GOLD, true)


# ---------------------------------------------------------------- online mirror
## Sent inside StageOrchard's pack: state and hit flash, the position, and the
## tilt the drawing reads (the swing angle hanging, the sideways speed falling).

func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.put_u8(hst | (4 if _flash > 0.0 else 0))
	Stage.net_put_x(b, position.x)
	Stage.net_put_x(b, position.y)
	b.put_half(_angle if hst == HSt.HANGING else _vel.x)
	return b.data_array


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	var r := StreamPeerBuffer.new()
	r.data_array = a
	var fl := r.get_u8()
	hst = fl & 3
	_flash = 1.0 if fl & 4 else 0.0
	var pos := Vector2(Stage.net_get_x(r), Stage.net_get_x(r))
	var tilt := r.get_half()
	if b.size() >= 7 and b.decode_u8(0) & 3 == hst:
		var rb := StreamPeerBuffer.new()
		rb.data_array = b
		rb.seek(1)
		pos = pos.lerp(Vector2(Stage.net_get_x(rb), Stage.net_get_x(rb)), k)
		tilt = lerpf(tilt, rb.get_half(), k)
	position = pos
	if hst == HSt.HANGING:
		_angle = tilt
	else:
		_vel.x = tilt


func _draw() -> void:
	if hst == HSt.HANGING:
		draw_line(anchor - position, Vector2(0, -2), Color("6e4628"), 1.0)
	if hst == HSt.GONE:
		return
	if _tex != null:
		var mod := Color(1.6, 1.6, 1.6) if _flash > 0.0 else Color.WHITE
		draw_set_transform(Vector2(0, 6), _angle * 0.5 if hst == HSt.HANGING else _vel.x * 0.004, Vector2.ONE)
		draw_texture(_tex, -_tex.get_size() * 0.5, mod)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	else:
		draw_circle(Vector2(0, 6), 7.0, Color("d99a2b"))
