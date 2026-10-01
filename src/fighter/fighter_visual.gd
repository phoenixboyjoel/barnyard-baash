class_name FighterVisual
extends Node2D
## Draws a fighter: sprite sheet when one exists, a blocky placeholder when not.
## Owns squash/stretch, spin, hit flash, charge shake, dizzy stars and the tag.

var f: Fighter
var body: Node2D
var pivot: Node2D
var sprite: AnimatedSprite2D
var mat: ShaderMaterial
var has_sheet := false
var charge_shake := false
var _flash_t := 0.0
var _spin_speed := 0.0
var _squash_tw: Tween
var _anim := &""
var _throw_t := 0.0
var _wiggle_t := 0.0
var _time := 0.0
var _ghost_t := 0.0
var _placeholder_color := Color.WHITE
var hat_sprite: Sprite2D
var _hat_data: Array = []
var _anim_meta: Dictionary = {}
var hat_lost := false
## Online: the flash this frame (the host sends it to its mirrors), and on a
## mirror, whether the fighter is carrying something (the tag sits higher).
var net_flash := 0.0
var net_flash_white := false
var net_carrying := false


func setup(p_f: Fighter) -> void:
	f = p_f
	body = Node2D.new()
	add_child(body)
	pivot = Node2D.new()
	pivot.position = Vector2(0.0, -f.def.body_size.y * 0.5)
	body.add_child(pivot)
	has_sheet = Art.has_sheet(f.def.id)
	if has_sheet:
		sprite = AnimatedSprite2D.new()
		sprite.sprite_frames = Art.fighter_frames(f.def.id)
		sprite.centered = false
		sprite.offset = -Art.sheet_origin(f.def.id)
		sprite.position = Vector2(0.0, f.def.body_size.y * 0.5)
		mat = Art.make_fighter_material(f.def.id, f.skin, f.color, f.color.darkened(0.45))
		sprite.material = mat
		pivot.add_child(sprite)
		_play(&"idle")
		_hat_data = Art.sheet(f.def.id).get("hat", [])
		_anim_meta = Art.sheet(f.def.id).get("anims", {})
		var hat_id: String = str(Game.players[f.slot].get("hat", "")) if f.slot >= 0 and f.slot < Game.players.size() else ""
		var ht := Art.hat_tex(hat_id)
		if ht != null and not _hat_data.is_empty():
			hat_sprite = Sprite2D.new()
			hat_sprite.texture = ht
			hat_sprite.centered = false
			hat_sprite.offset = -Art.hat_anchor(hat_id)
			pivot.add_child(hat_sprite)
	else:
		_placeholder_color = f.def.particle_color
	z_index = 10


func flash(t: float) -> void:
	_flash_t = maxf(_flash_t, t)


func set_spin(speed: float) -> void:
	_spin_speed = speed
	if speed == 0.0:
		pivot.rotation = 0.0


func wiggle() -> void:
	_wiggle_t = 0.12


func throw_pose() -> void:
	_throw_t = 0.18


func squash(target: Vector2, t_in: float, t_out: float) -> void:
	if _squash_tw != null and _squash_tw.is_valid():
		_squash_tw.kill()
	_squash_tw = create_tween()
	_squash_tw.tween_property(body, "scale", target, t_in).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_squash_tw.tween_property(body, "scale", Vector2.ONE, t_out).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)


func _play(anim: StringName, restart: bool = false) -> void:
	if not has_sheet:
		_anim = anim
		return
	var sf := sprite.sprite_frames
	var a := anim
	if not sf.has_animation(a):
		a = &"idle"
		if not sf.has_animation(a):
			return
	if _anim != a or restart:
		_anim = a
		sprite.play(a)


func _set_frame(anim: StringName, idx: int) -> void:
	if not has_sheet:
		_anim = anim
		return
	var sf := sprite.sprite_frames
	if not sf.has_animation(anim):
		_play(&"idle")
		return
	if _anim != anim or sprite.is_playing():
		_anim = anim
		sprite.animation = anim
		sprite.stop()
	sprite.frame = clampi(idx, 0, sf.get_frame_count(anim) - 1)


func _move_frame(anim: StringName) -> void:
	var meta: Dictionary = {}
	var anims: Dictionary = Art.sheet(f.def.id).get("anims", {})
	meta = anims.get(str(anim), {})
	var frames: Array = meta.get("frames", [0])
	var n := frames.size()
	var wind := int(meta.get("wind", 1))
	var act := int(meta.get("act", maxi(1, n - wind - 1)))
	var idx := 0
	match f.phase:
		Fighter.Ph.CHARGE:
			idx = wind - 1 if wind > 0 else 0
		Fighter.Ph.STARTUP:
			var p := clampf(f.move_t / maxf(0.001, float(f.move["startup"])), 0.0, 0.999)
			idx = int(p * wind)
		Fighter.Ph.ACTIVE:
			var p2 := clampf(f.move_t / maxf(0.001, f.active_len), 0.0, 0.999)
			if f.move["special"] == "flurry" or f.move["special"] == "ram_charge" or f.slipping:
				p2 = fmod(f.move_t * 8.0, 1.0)
			idx = wind + int(p2 * act)
		Fighter.Ph.RECOVERY:
			# the dog's "look what I found" and the donkey's double buck play after the special
			if f.move["special"] == "dig" or f.move["special"] == "stubborn":
				var p3 := clampf(f.move_t / maxf(0.001, float(f.move["recovery"])), 0.0, 0.999)
				idx = wind + int(p3 * 1.25 * act) if p3 < 0.8 else mini(wind + act, n - 1)
			else:
				idx = mini(wind + act, n - 1)
		_:
			idx = mini(wind + act, n - 1)
	_set_frame(anim, idx)


func tick(delta: float) -> void:
	_time += delta
	_flash_t = maxf(0.0, _flash_t - delta)
	_throw_t = maxf(0.0, _throw_t - delta)
	_wiggle_t = maxf(0.0, _wiggle_t - delta)
	scale.x = float(f.facing) * f.size_mult
	scale.y = f.size_mult
	visible = f.st != Fighter.St.KO and not f.bagged
	var st := f.st
	var sp := _special_anim()
	if sp != &"":
		_play(sp)
		st = -1
	match st:
		Fighter.St.SPAWN:
			_play(&"idle")
		Fighter.St.NORMAL:
			if f.puff_t > 0.0 and has_sheet and sprite.sprite_frames.has_animation(&"puff"):
				_play(&"puff")
			elif f.wall_dir != 0:
				_play(&"wall")
			elif _throw_t > 0.0:
				_play(&"throw")
			elif f.is_on_floor():
				if absf(f.velocity.x) > 12.0:
					_play(&"run")
					if has_sheet:
						sprite.speed_scale = clampf(absf(f.velocity.x) / f.def.run_speed, 0.5, 1.4)
				else:
					_play(&"idle")
					if has_sheet:
						sprite.speed_scale = 1.0
			else:
				_play(&"jump" if f.velocity.y < 0.0 else &"fall")
		Fighter.St.ATTACK:
			if f.move.is_empty():
				_play(&"idle")
			elif f.burrowed and has_sheet and sprite.sprite_frames.has_animation(&"burrow"):
				_play(&"burrow")
			else:
				_move_frame(StringName(f.move["anim"]))
		Fighter.St.HITSTUN:
			_play(&"tumble" if f.launched else &"hurt")
		Fighter.St.THROWN:
			_play(&"tumble")
		Fighter.St.DIZZY:
			_play(&"dizzy")
		Fighter.St.HELD:
			_play(&"held")
	if _spin_speed != 0.0:
		pivot.rotation += _spin_speed * delta * signf(scale.x)
	else:
		pivot.rotation = 0.0
	var jitter := Vector2.ZERO
	if charge_shake:
		jitter.x = 1.0 if int(_time * 30.0) % 2 == 0 else -1.0
	if _wiggle_t > 0.0:
		jitter.x += 1.0 if int(_time * 40.0) % 2 == 0 else -1.0
	body.position = jitter
	_update_hat()
	if has_sheet:
		if f.slimed_t > 0.0:
			sprite.modulate = Color(0.72, 1.15, 0.62)
		elif f.stinky_t > 0.0:
			sprite.modulate = Color(0.86, 1.04, 0.68)
		elif f.asleep:
			sprite.modulate = Color(0.85, 0.88, 1.08)
		elif f.confused_t > 0.0:
			sprite.modulate = Color(1.05, 0.95, 1.2)
		else:
			sprite.modulate = Color.WHITE
	var fl := 0.0
	if _flash_t > 0.0:
		fl = 0.85
	elif charge_shake:
		fl = 0.35 * (0.5 + 0.5 * sin(_time * 30.0)) + (0.3 if f.charge_t >= float(f.move.get("charge_max", 99.0)) else 0.0)
	net_flash = fl
	net_flash_white = _flash_t > 0.0
	if mat != null:
		mat.set_shader_parameter("flash", fl)
		mat.set_shader_parameter("flash_color", Color.WHITE if _flash_t > 0.0 else Const.GOLD)
		mat.set_shader_parameter("outline_color", Color(f.color, 0.85) if Game.settings.get("outlines", true) else Color(0, 0, 0, 0))
	if f.invuln > 0.0 and f.st != Fighter.St.SPAWN:
		modulate.a = 0.45 if int(_time * 20.0) % 2 == 0 else 1.0
	elif f.st == Fighter.St.SPAWN:
		modulate.a = 0.6 if int(_time * 12.0) % 2 == 0 else 1.0
	elif f.slipping:
		# the fox's slip: see-through while nothing can touch her
		modulate.a = 0.55
	else:
		modulate.a = 1.0
	if (f.launched and (f.st == Fighter.St.HITSTUN or f.st == Fighter.St.THROWN)) or f.slipping:
		_ghost_t -= delta
		if _ghost_t <= 0.0:
			_ghost_t = 0.035
			_spawn_ghost()
	queue_redraw()


## Status and signature-move animations that override the state animation.
func _special_anim() -> StringName:
	if not has_sheet:
		return &""
	var cand := &""
	if f.st == Fighter.St.DIZZY and f.asleep:
		cand = &"sleep"
	elif f.surprise_t > 0.0 and f.st != Fighter.St.HITSTUN:
		cand = &"surprise"
	elif f.playing_dead:
		cand = &"dead"
	elif f.planted:
		cand = &"plant"
	elif f.balled:
		cand = &"ball"
	elif f.st == Fighter.St.ATTACK and not f.move.is_empty() and str(f.move["special"]) == "dig" and f.phase == Fighter.Ph.ACTIVE:
		cand = &"dig"
	elif f.st == Fighter.St.NORMAL and f.float_t > 0.0 and not f.is_on_floor():
		cand = &"float"
	if cand != &"" and sprite.sprite_frames.has_animation(cand):
		return cand
	return &""


## Online mirror: show the host's frame exactly (no local animation).
func net_show(anim: StringName, frame: int, sprite_mod: Color, flash_amt: float, white: bool) -> void:
	if sprite.animation != anim or sprite.is_playing():
		sprite.stop()
		sprite.animation = anim
	sprite.frame = frame
	_anim = anim
	sprite.modulate = sprite_mod
	if mat != null:
		mat.set_shader_parameter("flash", flash_amt)
		mat.set_shader_parameter("flash_color", Color.WHITE if white else Const.GOLD)
		mat.set_shader_parameter("outline_color", Color(f.color, 0.85) if Game.settings.get("outlines", true) else Color(0, 0, 0, 0))
	_update_hat()


## Online mirror: an afterimage the host's fighter left (see _spawn_ghost).
func net_ghost(anim: StringName, frame: int, pos: Vector2, offset: Vector2, rot: float, flip: bool, color: Color) -> void:
	if not Net.cos("V%d" % f.slot, &"net_ghost", [anim, frame, pos, offset, rot, flip, color]):
		return
	var tex := sprite.sprite_frames.get_frame_texture(anim, frame) if has_sheet else null
	if tex != null and f.arena != null:
		f.arena.fx.ghost(tex, pos, offset, rot, flip, color)


## Big hits knock the hat off; it tumbles away and comes back on respawn.
func knock_hat(vel: Vector2) -> void:
	if not Net.cos("V%d" % f.slot, &"knock_hat", [vel]):
		return
	if hat_sprite == null or hat_lost or not hat_sprite.visible:
		return
	hat_lost = true
	hat_sprite.visible = false
	f.arena.fx.flying_tex(hat_sprite.texture, hat_sprite.global_position, vel * 0.6 + Vector2(0, -160), randf_range(-14.0, 14.0), hat_sprite.offset)


func _update_hat() -> void:
	if hat_sprite == null:
		return
	if hat_lost:
		if f.st == Fighter.St.SPAWN:
			hat_lost = false
		else:
			hat_sprite.visible = false
			return
	var anim := str(sprite.animation)
	var meta: Dictionary = _anim_meta.get(anim, {})
	var frames: Array = meta.get("frames", [])
	if frames.is_empty() or sprite.frame >= frames.size():
		hat_sprite.visible = false
		return
	var gi := int(frames[sprite.frame])
	if gi >= _hat_data.size() or (f.burrowed and anim == "burrow"):
		hat_sprite.visible = false
		return
	var h: Array = _hat_data[gi]
	hat_sprite.visible = true
	hat_sprite.position = sprite.position + Vector2(float(h[0]), float(h[1])) - Art.sheet_origin(f.def.id)
	hat_sprite.rotation = deg_to_rad(float(h[2]))
	hat_sprite.flip_v = false


func _spawn_ghost() -> void:
	if not has_sheet or f.arena == null:
		return
	var tex := sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
	if tex == null:
		return
	if Net.is_host():
		Net.cos("V%d" % f.slot, &"net_ghost", [sprite.animation, sprite.frame, sprite.global_position, sprite.offset, pivot.global_rotation, scale.x < 0.0, f.color])
	f.arena.fx.ghost(tex, sprite.global_position, sprite.offset, pivot.global_rotation, scale.x < 0.0, f.color)


func _draw() -> void:
	if not has_sheet:
		_draw_placeholder()
	_draw_overlays()


func _draw_placeholder() -> void:
	var s := f.def.body_size
	var sq := body.scale
	var off := body.position
	var w := s.x * sq.x
	var h := s.y * sq.y
	var r := Rect2(off.x - w * 0.5, off.y - h, w, h)
	var c := _placeholder_color
	if _flash_t > 0.0:
		c = Color.WHITE
	draw_rect(r.grow(1.0), Const.INK)
	draw_rect(r, c)
	var head := Rect2(off.x + w * 0.25, off.y - h - 4.0, w * 0.4, h * 0.55)
	draw_rect(head.grow(1.0), Const.INK)
	draw_rect(head, c.darkened(0.08))
	draw_rect(Rect2(head.position.x + head.size.x - 3.0, head.position.y + 2.0, 2.0, 2.0), Const.INK)
	draw_rect(Rect2(off.x - w * 0.5, off.y - h * 0.55, w, 2.0), f.color)
	var leg := 2.0 if int(_time * 10.0) % 2 == 0 or absf(f.velocity.x) < 10.0 else 1.0
	draw_rect(Rect2(off.x - w * 0.4, off.y - leg, 3.0, leg), Const.INK)
	draw_rect(Rect2(off.x + w * 0.2, off.y - leg, 3.0, leg), Const.INK)


func _draw_overlays() -> void:
	var h := f.def.body_size.y
	if f.st == Fighter.St.ATTACK and not f.move.is_empty() and str(f.move["special"]) == "tongue_flick" and f.phase == Fighter.Ph.ACTIVE:
		var boxes: Array = f.move["hitboxes"]
		if not boxes.is_empty():
			var hb: Dictionary = boxes[0]
			var pos: Vector2 = hb["pos"]
			var size: Vector2 = hb["size"]
			var a := f.def.mouth
			var b := Vector2(pos.x + size.x * 0.5, pos.y)
			draw_line(a, b, Const.INK, 3.0)
			draw_line(a, b, Color("ff7aa8"), 1.0)
			draw_circle(b, 2.0, Color("ff9abf"))
	if f.confused_t > 0.0 and f.st != Fighter.St.KO:
		for i in 2:
			var qa := _time * 4.0 + i * PI
			var qp := Vector2(cos(qa) * 7.0, -h - 8.0 + sin(qa) * 2.0)
			draw_string(Art.font_small, qp + Vector2(-2, 3), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ffd23a"))
	if f.pied_t > 0.0 and f.st != Fighter.St.KO:
		var splat := Art.prop_tex(&"pie_splat")
		var hp := Vector2(f.def.mouth.x - 2.0, f.def.mouth.y - 2.0)
		if splat != null:
			draw_texture(splat, hp - splat.get_size() * 0.5)
		else:
			draw_rect(Rect2(hp - Vector2(6, 4), Vector2(12, 8)), Color("fff5de"))
	if f.stinky_t > 0.0 and f.st != Fighter.St.KO:
		for i in 3:
			var sy := -h - 2.0 - fmod(_time * 16.0 + i * 5.0, 12.0)
			var sxp := (i - 1) * 5.0 + sin(_time * 9.0 + i * 2.0) * 1.5
			draw_rect(Rect2(Vector2(sxp, sy).round(), Vector2(1, 2)), Color(0.72, 0.92, 0.4, 0.85))
	if f.slimed_t > 0.0 and f.st != Fighter.St.KO:
		var dy := fmod(_time * 20.0, 6.0)
		draw_rect(Rect2(-3.0, -h * 0.4 + dy, 1.0, 2.0), Color("b8f07a"))
		draw_rect(Rect2(4.0, -h * 0.6 + fmod(dy + 3.0, 6.0), 1.0, 2.0), Color("b8f07a"))
	if f.burrowed:
		return
	var sx := signf(scale.x) if scale.x != 0.0 else 1.0
	var top := -h - 6.0
	if f.asleep and f.st == Fighter.St.DIZZY:
		for i in 3:
			var k := fmod(_time * 0.9 + i / 3.0, 1.0)
			var zp := Vector2((4.0 + k * 8.0) * sx, top + 4.0 - k * 14.0)
			draw_string(Art.font_small, zp.round(), "z" if i != 1 else "Z", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.85, 0.9, 1.0, 1.0 - k))
	elif f.st == Fighter.St.DIZZY or (f.dizzy_pending and f.st != Fighter.St.KO):
		for i in 3:
			var a := _time * 6.0 + i * TAU / 3.0
			var p := Vector2(cos(a) * 8.0, top + sin(a) * 2.5)
			var col := Const.GOLD if i != 1 else Color("9fe8ff")
			draw_rect(Rect2(p.x * sx - 1.0, p.y - 1.0, 3.0, 1.0), col)
			draw_rect(Rect2(p.x * sx, p.y - 2.0, 1.0, 3.0), col)
	elif f.rattle >= 3.5 and f.st != Fighter.St.KO:
		var drop := fmod(_time * 1.6, 1.0)
		var dp := Vector2(-6.0 * sx, top + 4.0 + drop * 6.0)
		draw_rect(Rect2(dp.x, dp.y, 1.0, 2.0), Color("8fd7ff"))
		if f.rattle >= 5.0:
			var dp2 := Vector2(7.0 * sx, top + 2.0 + fmod(drop + 0.5, 1.0) * 6.0)
			draw_rect(Rect2(dp2.x, dp2.y, 1.0, 2.0), Color("8fd7ff"))
	if f.st != Fighter.St.KO and f.st != Fighter.St.HELD:
		var tag_y := -h - 12.0 - f.def.hold_height * 0.0
		if f.held_prop != null or f.held_fighter != null or net_carrying:
			tag_y -= 14.0
		var tri := PackedVector2Array([Vector2(-2.0, tag_y), Vector2(2.0, tag_y), Vector2(0.0, tag_y + 2.0)])
		draw_colored_polygon(tri, f.color)
	if f.grab_charging:
		var pct := f.grab_charge / Fighter.GRAB_CHARGE_MAX
		var bw := 14.0
		var by := -h - 20.0
		if f.held_prop != null or f.held_fighter != null or net_carrying:
			by -= 12.0
		draw_rect(Rect2(-bw * 0.5 - 1.0, by - 1.0, bw + 2.0, 4.0), Const.INK)
		draw_rect(Rect2(-bw * 0.5, by, bw * pct, 2.0), Const.GOLD if pct >= 1.0 else f.color)
