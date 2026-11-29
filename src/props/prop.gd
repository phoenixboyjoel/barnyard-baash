class_name Prop
extends RigidBody2D
## Throwable farm junk. FREE props can be grabbed or batted by attacks,
## HELD props ride on the holder's head, THROWN props hit whoever they touch.
## Each kind's personality lives in the KINDS table plus a few match arms.

enum PSt { FREE, HELD, THROWN, STUCK, DEAD }

const KINDS := {
	&"haybale": {"size": Vector2(14, 11), "mass": 3.0, "bounce": 0.2, "kb": 430.0, "angle": 28.0, "rattle": 2, "throw_mult": 0.8, "hits": 3, "hit_sfx": "hay_hit", "break_sfx": "hay_break", "color": Color("e3b448"), "circle": false},
	&"pitchfork": {"size": Vector2(20, 5), "mass": 1.2, "bounce": 0.05, "kb": 480.0, "angle": 20.0, "rattle": 2, "throw_mult": 1.25, "hits": 3, "hit_sfx": "metal_clang", "break_sfx": "metal_clang", "color": Color("9aa3ad"), "circle": false},
	&"milk_pail": {"size": Vector2(11, 11), "mass": 2.0, "bounce": 0.15, "kb": 320.0, "angle": 34.0, "rattle": 2, "throw_mult": 0.95, "hits": 1, "hit_sfx": "metal_clang", "break_sfx": "milk_splash", "color": Color("c9d6e3"), "circle": false},
	&"egg": {"size": Vector2(6, 7), "mass": 0.4, "bounce": 0.0, "kb": 160.0, "angle": 45.0, "rattle": 3, "throw_mult": 1.2, "hits": 1, "hit_sfx": "egg_crack", "break_sfx": "egg_crack", "color": Color("fff5de"), "circle": true},
	&"pumpkin": {"size": Vector2(13, 12), "mass": 2.6, "bounce": 0.3, "kb": 390.0, "angle": 40.0, "rattle": 2, "throw_mult": 0.85, "hits": 2, "hit_sfx": "pumpkin_smash", "break_sfx": "pumpkin_smash", "color": Color("f08a24"), "circle": true},
	&"beehive": {"size": Vector2(11, 13), "mass": 1.0, "bounce": 0.1, "kb": 210.0, "angle": 40.0, "rattle": 1, "throw_mult": 1.0, "hits": 1, "hit_sfx": "hive_break", "break_sfx": "hive_break", "color": Color("d99a2b"), "circle": false},
	&"horseshoe": {"size": Vector2(10, 9), "mass": 0.8, "bounce": 0.3, "kb": 340.0, "angle": 30.0, "rattle": 2, "throw_mult": 1.1, "hits": 4, "hit_sfx": "horseshoe_ring", "break_sfx": "horseshoe_ring", "color": Color("b8bec7"), "circle": false},
	&"rubber_chicken": {"size": Vector2(16, 8), "mass": 0.5, "bounce": 0.5, "kb": 230.0, "angle": 40.0, "rattle": 1, "throw_mult": 1.1, "hits": 3, "hit_sfx": "squeak", "break_sfx": "squeak", "color": Color("ffd23a"), "circle": false},
	&"banana_peel": {"size": Vector2(12, 6), "mass": 0.3, "bounce": 0.0, "kb": 120.0, "angle": 50.0, "rattle": 1, "throw_mult": 0.9, "hits": 1, "hit_sfx": "banana_slip", "break_sfx": "banana_slip", "color": Color("f2d24a"), "circle": false},
	&"watermelon": {"size": Vector2(15, 11), "mass": 2.2, "bounce": 0.15, "kb": 380.0, "angle": 34.0, "rattle": 2, "throw_mult": 0.9, "hits": 1, "hit_sfx": "watermelon_splat", "break_sfx": "watermelon_splat", "color": Color("4ea84a"), "circle": false},
	&"bowling_ball": {"size": Vector2(12, 12), "mass": 5.0, "bounce": 0.1, "kb": 520.0, "angle": 26.0, "rattle": 2, "throw_mult": 0.72, "hits": 999, "hit_sfx": "bowling_strike", "break_sfx": "bowling_strike", "color": Color("2a3a7a"), "circle": true},
	&"balloon": {"size": Vector2(10, 14), "mass": 0.2, "bounce": 0.4, "kb": 60.0, "angle": 40.0, "rattle": 0, "throw_mult": 0.6, "hits": 1, "hit_sfx": "balloon_pop", "break_sfx": "balloon_pop", "color": Color("e8413c"), "circle": true},
	&"slingshot": {"size": Vector2(14, 12), "mass": 0.6, "bounce": 0.2, "kb": 200.0, "angle": 30.0, "rattle": 1, "throw_mult": 1.0, "hits": 2, "hit_sfx": "hit_light", "break_sfx": "pebble_hit", "color": Color("b07a44"), "circle": false, "uses": 6},
	&"leaf_blower": {"size": Vector2(20, 12), "mass": 1.6, "bounce": 0.15, "kb": 300.0, "angle": 30.0, "rattle": 1, "throw_mult": 0.9, "hits": 2, "hit_sfx": "metal_clang", "break_sfx": "metal_clang", "color": Color("f08a24"), "circle": false, "uses": 1},
	&"corn_cannon": {"size": Vector2(20, 11), "mass": 2.0, "bounce": 0.15, "kb": 320.0, "angle": 30.0, "rattle": 2, "throw_mult": 0.85, "hits": 2, "hit_sfx": "hit_heavy", "break_sfx": "hay_break", "color": Color("ffd23a"), "circle": false, "uses": 2},
	&"cream_pie": {"size": Vector2(12, 8), "mass": 0.5, "bounce": 0.0, "kb": 150.0, "angle": 40.0, "rattle": 1, "throw_mult": 1.15, "hits": 1, "hit_sfx": "pie_splat", "break_sfx": "pie_splat", "color": Color("fff5de"), "circle": false},
	&"lasso": {"size": Vector2(14, 12), "mass": 0.5, "bounce": 0.2, "kb": 180.0, "angle": 30.0, "rattle": 1, "throw_mult": 1.0, "hits": 2, "hit_sfx": "hit_light", "break_sfx": "hit_light", "color": Color("d9b36a"), "circle": false, "uses": 3},
	&"rake": {"size": Vector2(20, 5), "mass": 1.3, "bounce": 0.05, "kb": 360.0, "angle": 28.0, "rattle": 2, "throw_mult": 1.0, "hits": 2, "hit_sfx": "sign_thunk", "break_sfx": "sign_thunk", "color": Color("b07a44"), "circle": false},
	&"air_horn": {"size": Vector2(12, 11), "mass": 0.8, "bounce": 0.2, "kb": 250.0, "angle": 30.0, "rattle": 1, "throw_mult": 1.0, "hits": 2, "hit_sfx": "metal_clang", "break_sfx": "airhorn", "color": Color("e8413c"), "circle": false, "uses": 3},
	&"firework": {"size": Vector2(14, 6), "mass": 0.6, "bounce": 0.1, "kb": 470.0, "angle": 40.0, "rattle": 2, "throw_mult": 0.9, "hits": 1, "hit_sfx": "firework_boom", "break_sfx": "firework_boom", "color": Color("e8413c"), "circle": false},
	&"hot_egg": {"size": Vector2(8, 10), "mass": 0.5, "bounce": 0.2, "kb": 200.0, "angle": 40.0, "rattle": 1, "throw_mult": 1.1, "hits": 999, "hit_sfx": "egg_crack", "break_sfx": "hot_egg_boom", "color": Color("ff8a3a"), "circle": true},
	&"golden_egg": {"size": Vector2(8, 10), "mass": 0.5, "bounce": 0.25, "kb": 140.0, "angle": 40.0, "rattle": 1, "throw_mult": 1.1, "hits": 999, "hit_sfx": "golden_chime", "break_sfx": "golden_chime", "color": Color("ffcc33"), "circle": true},
	&"barn_ball": {"size": Vector2(18, 18), "mass": 0.7, "bounce": 0.72, "kb": 0.0, "angle": 30.0, "rattle": 0, "throw_mult": 1.0, "hits": 999, "hit_sfx": "ball_kick", "break_sfx": "ball_kick", "color": Color("e8e2d4"), "circle": true},
}

const FREE_LIFETIME := 24.0
const GRACE := 0.12

var kind: StringName = &"haybale"
var cfg: Dictionary
var arena: Match
var pst: int = PSt.FREE
var holder: Fighter = null
var thrower: Fighter = null
var thrower_slot := -1
var hits_left := 1
var _hit_list: Array = []
var _grace := 0.0
var _age := 0.0
var _free_age := 0.0
var _flight := 0.0
var _roll_t := 0.0
var _stuck_t := 0.0
var _shape: CollisionShape2D
var sprite: Sprite2D
var _last_speed := 0.0
var _spin_dir := 1.0
var uses_left := 0
var fuse := -1.0
var _lit := false
var _lit_t := 0.0
var _strike_hits := 0
var _kick_cool: Dictionary = {}
## Set while a frog's tongue is reeling this prop in; the tongue positions it.
var tongue_hold := false
## Farm weapons are held at hand height, pointing the way the holder faces.
const WEAPONS: Array[StringName] = [&"slingshot", &"leaf_blower", &"corn_cannon", &"air_horn", &"lasso"]
## Rakes lying still are armed: step on one and the handle smacks you.
const RAKE_SMACKS := 2
var _armed := false
var _rake_smacks := RAKE_SMACKS
var _loop: LassoLoop = null
var fuel := 3.0
var _blow_t := -1.0
## Online mirror: shows the host's prop, no physics or rules of its own.
var puppet := false


func setup(p_kind: StringName, p_arena: Match) -> void:
	kind = p_kind
	arena = p_arena
	cfg = KINDS.get(kind, KINDS[&"haybale"])
	hits_left = int(cfg["hits"])
	uses_left = int(cfg.get("uses", 0))
	if kind == &"hot_egg":
		fuse = randf_range(7.0, 11.0)
	if kind == &"balloon":
		gravity_scale = -0.12
		linear_damp = 1.5
	collision_layer = Const.LAYER_PROP
	collision_mask = Const.LAYER_WORLD | Const.LAYER_PLATFORM
	mass = float(cfg["mass"])
	continuous_cd = RigidBody2D.CCD_MODE_CAST_SHAPE
	contact_monitor = true
	max_contacts_reported = 4
	can_sleep = true
	freeze_mode = RigidBody2D.FREEZE_MODE_KINEMATIC
	var pm := PhysicsMaterial.new()
	pm.bounce = float(cfg["bounce"])
	pm.friction = 0.8
	physics_material_override = pm
	_shape = CollisionShape2D.new()
	var s: Vector2 = cfg["size"]
	if cfg["circle"]:
		var c := CircleShape2D.new()
		c.radius = minf(s.x, s.y) * 0.5
		_shape.shape = c
	else:
		var r := RectangleShape2D.new()
		r.size = s
		_shape.shape = r
	add_child(_shape)
	sprite = Sprite2D.new()
	var t := Art.prop_tex(kind)
	if t != null:
		sprite.texture = t
	add_child(sprite)
	body_entered.connect(_on_body_entered)
	z_index = 5


func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.put_float(global_position.x)
	b.put_float(global_position.y)
	b.put_half(rotation)
	var mod := sprite.modulate.clamp()
	b.put_32(mod.to_rgba32())
	b.put_u8((1 if sprite.flip_h else 0) | (2 if visible else 0))
	return b.data_array


func net_puppet() -> void:
	puppet = true
	freeze = true
	collision_layer = 0
	collision_mask = 0
	contact_monitor = false


func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	var r := StreamPeerBuffer.new()
	r.data_array = a
	var pos := Vector2(r.get_float(), r.get_float())
	var rot := r.get_half()
	if b.size() >= 10:
		var rb := StreamPeerBuffer.new()
		rb.data_array = b
		pos = pos.lerp(Vector2(rb.get_float(), rb.get_float()), k)
		rot = lerp_angle(rot, rb.get_half(), k)
	global_position = pos
	rotation = rot
	sprite.modulate = Color.hex(r.get_u32())
	var fl := r.get_u8()
	sprite.flip_h = fl & 1 != 0
	visible = fl & 2 != 0


func rect() -> Rect2:
	var s: Vector2 = cfg["size"]
	var m := maxf(s.x, s.y) if kind == &"pitchfork" and pst != PSt.HELD else 0.0
	if m > 0.0:
		s = Vector2(m * 0.8, m * 0.8)
	return Rect2(global_position - s * 0.5, s)


func usable() -> bool:
	if kind == &"leaf_blower":
		return fuel > 0.0
	if kind == &"lasso":
		return uses_left > 0 and (_loop == null or not is_instance_valid(_loop))
	return uses_left > 0


## The leaf blower runs while LIGHT is held: a cone of wind that shoves
## animals and junk away, with a bit of recoil.
func use_hold(f: Fighter, delta: float) -> void:
	if kind != &"leaf_blower" or fuel <= 0.0:
		return
	if _blow_t < 0.0:
		arena.note_special(f.slot, kind)
		Audio.sfx("leaf_blower_start", -4.0)
		Audio.loop_start("blower%d" % get_instance_id(), "leaf_blower_loop", -11.0)
	_blow_t = 0.0
	fuel -= delta
	var dir := float(f.facing)
	var box := Rect2(f.global_position + Vector2(8.0 if dir > 0.0 else -76.0, -34.0), Vector2(68, 36))
	for o in arena.fighters:
		if o != f and o.hittable_by(f.slot) and box.intersects(o.hurt_rect()):
			o.velocity.x += dir * 1500.0 * delta / maxf(0.6, o.weight())
			o.velocity.y = minf(o.velocity.y, o.velocity.y - 200.0 * delta)
			o.last_attacker = f.slot
			o.last_attacker_time = arena.time
	for q in arena.props:
		if is_instance_valid(q) and q != self and q.pst == PSt.FREE and box.intersects(q.rect()):
			q.apply_central_force(Vector2(dir * 900.0 * q.mass, -200.0 * q.mass))
	f.velocity.x -= dir * 160.0 * delta
	if int(fuel * 20.0) != int((fuel + delta) * 20.0):
		arena.fx.honk_waves(f.global_position + Vector2(dir * 20.0, -12.0), int(dir))
	if fuel <= 0.0:
		Audio.loop_stop("blower%d" % get_instance_id())
		arena.fx.text_pop(f.center() + Vector2(0, -18), "OUT OF GAS!", Const.CREAM)
		f.held_prop = null
		throw(f, Vector2(-dir, -0.6).normalized(), 180.0)


## Used from the holder's hands with the light button.
func use(f: Fighter) -> void:
	if (kind == &"slingshot" or kind == &"corn_cannon") and uses_left > 0:
		arena.note_special(f.slot, kind)
		uses_left -= 1
		var dir := float(f.facing)
		var aim := f.inp.move.y
		var muzzle := f.global_position + Vector2(dir * 14.0, -f.body_h() * 0.55)
		var p := Pellet.new()
		arena.world.add_child(p)
		if kind == &"slingshot":
			var v := Vector2(dir * 520.0, -40.0)
			if aim < -0.5:
				v = Vector2(dir * 300.0, -440.0)
			elif aim > 0.5 and not f.is_on_floor():
				v = Vector2(dir * 200.0, 440.0)
			p.setup(f, arena, &"pebble", v, muzzle)
			Audio.sfx("slingshot_twang", -6.0)
			f.velocity.x -= dir * 30.0
		else:
			var v2 := Vector2(dir * 360.0, -150.0 if aim >= -0.5 else -340.0)
			p.setup(f, arena, &"corn", v2, muzzle)
			Audio.sfx("corn_cannon_boom", -3.0)
			Juice.shake(0.2, Vector2(-dir, 0.0))
			arena.fx.dust(muzzle, 5)
			f.velocity.x -= dir * 150.0
		if uses_left <= 0:
			f.held_prop = null
			throw(f, Vector2(-dir, -0.6).normalized(), 200.0)
		return
	if kind == &"lasso" and usable():
		uses_left -= 1
		arena.note_special(f.slot, kind)
		var d := Vector2(float(f.facing), 0.0)
		if f.inp.move.y < -0.5:
			d = Vector2(float(f.facing), -1.0).normalized()
		elif f.inp.move.y > 0.5 and not f.is_on_floor():
			d = Vector2(float(f.facing), 1.0).normalized()
		_loop = LassoLoop.new()
		arena.world.add_child(_loop)
		_loop.setup(f, arena, self, d)
		Audio.sfx("whiff", -3.0)
		return
	if kind == &"air_horn" and uses_left > 0:
		uses_left -= 1
		var dir := float(f.facing)
		var box := Rect2(f.global_position + Vector2(dir * 6.0 if dir > 0.0 else -50.0, -30.0), Vector2(44, 30))
		for o in arena.fighters:
			if o != f and o.hittable_by(f.slot) and box.intersects(o.hurt_rect()):
				o.receive_hit(f.slot, 360.0, Vector2(dir, -0.25).normalized(), 1, true, o.center(), "hit_light", 0.04)
		for q in arena.props:
			if is_instance_valid(q) and q != self and q.can_be_batted() and box.intersects(q.rect()):
				q.batted(f, Vector2(dir, -0.3).normalized(), 360.0)
		Audio.sfx("airhorn")
		arena.fx.honk_waves(f.global_position + Vector2(dir * 14.0, -14.0), int(dir))
		arena.fx.text_pop(f.center() + Vector2(dir * 18.0, -20.0), "HOOONK!", Color.WHITE, true)
		Juice.shake(0.3, Vector2(dir, 0.0))
		f.velocity.x -= dir * 60.0
		if uses_left <= 0:
			f.held_prop = null
			throw(f, Vector2(-dir, -0.6).normalized(), 200.0)


func can_pickup() -> bool:
	if kind == &"barn_ball":
		return false
	return pst == PSt.FREE or pst == PSt.STUCK or (pst == PSt.THROWN and _flight > 0.25 and linear_velocity.length() < 140.0)


func can_be_batted() -> bool:
	return pst == PSt.FREE or (kind == &"barn_ball" and pst != PSt.DEAD)


func pick_up(f: Fighter) -> void:
	_armed = false
	holder = f
	pst = PSt.HELD
	set_deferred("freeze", true)
	linear_velocity = Vector2.ZERO
	angular_velocity = 0.0
	_free_age = 0.0
	rotation = 0.0
	sprite.modulate.a = 1.0


func drop(f: Fighter) -> void:
	holder = null
	pst = PSt.FREE
	set_deferred("freeze", false)
	linear_velocity = Vector2(f.facing * 40.0, -40.0) if f != null else Vector2.ZERO


func throw(f: Fighter, dir: Vector2, spd: float) -> void:
	holder = null
	thrower = f
	thrower_slot = f.slot
	pst = PSt.THROWN
	_strike_hits = 0
	if kind == &"firework":
		_lit = true
		_lit_t = 0.0
		Audio.loop_start("fuse%d" % get_instance_id(), "fuse_hiss", -8.0)
	_hit_list.clear()
	_grace = GRACE
	_flight = 0.0
	_roll_t = 0.0
	set_deferred("freeze", false)
	global_position = f.global_position + Vector2(f.facing * 6.0, -f.body_h() - 6.0)
	linear_velocity = dir * spd * float(cfg["throw_mult"])
	_spin_dir = signf(dir.x) if dir.x != 0.0 else 1.0
	angular_velocity = 0.0 if kind == &"pitchfork" else _spin_dir * randf_range(8.0, 14.0)
	gravity_scale = 0.45 if kind == &"pitchfork" else (0.0 if kind == &"horseshoe" else 1.0)
	if kind == &"horseshoe":
		Audio.loop_start("shoe%d" % get_instance_id(), "horseshoe_whirr", -8.0)


func batted(f: Fighter, dir: Vector2, kb: float) -> void:
	if kind == &"barn_ball":
		var d := (dir + Vector2(0, -0.35)).normalized()
		linear_velocity = d * clampf(kb * 0.95, 260.0, 620.0)
		angular_velocity = signf(d.x) * 10.0
		Audio.sfx("ball_kick", -2.0)
		if f != null:
			arena.fx.hit_spark(global_position, false, f.color)
		return
	if kind == &"firework":
		_lit = true
	_armed = false
	thrower = f
	thrower_slot = f.slot
	pst = PSt.THROWN
	_hit_list.clear()
	_hit_list.append(f)
	_grace = 0.0
	_flight = 0.0
	freeze = false
	var d := (dir + Vector2(0, -0.25)).normalized()
	linear_velocity = d * clampf(kb * 0.95, 260.0, 560.0) * float(cfg["throw_mult"])
	angular_velocity = signf(d.x) * 12.0
	gravity_scale = 0.45 if kind == &"pitchfork" else 1.0
	Audio.sfx(str(cfg["hit_sfx"]), -4.0)
	arena.fx.hit_spark(global_position, false, Color.WHITE)


func _physics_process(delta: float) -> void:
	if puppet:
		return
	_age += delta
	_grace = maxf(0.0, _grace - delta)
	if fuse > 0.0:
		fuse -= delta
		sprite.modulate = Color(1, 0.55, 0.45) if fuse < 2.5 and int(fuse * (12.0 if fuse < 1.0 else 5.0)) % 2 == 0 else Color.WHITE
		if fuse <= 0.0:
			_explode(38.0, 560.0)
			return
	if _lit and kind == &"firework":
		_tick_firework(delta)
		if pst == PSt.DEAD:
			return
	match kind:
		&"banana_peel":
			if pst == PSt.FREE and _age > 0.5 and linear_velocity.length() < 20.0:
				_banana_trap()
		&"rake":
			if pst == PSt.FREE:
				_tick_rake()
		&"barn_ball":
			_ball_contacts(delta)
			pst = PSt.FREE
		&"balloon":
			if pst == PSt.FREE and global_position.y < -40.0:
				queue_free()
				return
	match pst:
		PSt.HELD:
			if tongue_hold:
				return
			if holder == null or not is_instance_valid(holder) or holder.held_prop != self:
				drop(null)
				return
			if kind in WEAPONS:
				global_position = holder.global_position + Vector2(holder.facing * 11.0, -holder.body_h() * 0.55)
				sprite.flip_h = holder.facing < 0
			else:
				global_position = holder.global_position + Vector2(0.0, -holder.body_h() - float(cfg["size"].y) * 0.5 - 1.0)
			rotation = 0.0
			if kind == &"lasso" and uses_left <= 0 and (_loop == null or not is_instance_valid(_loop)):
				var h := holder
				h.held_prop = null
				throw(h, Vector2(-h.facing, -0.6).normalized(), 200.0)
				return
			if _blow_t >= 0.0:
				_blow_t += delta
				if _blow_t > 0.1:
					_blow_t = -1.0
					Audio.loop_stop("blower%d" % get_instance_id())
		PSt.FREE:
			_free_age += delta
			if _free_age > FREE_LIFETIME:
				sprite.modulate.a = 0.4 if int(_free_age * 10.0) % 2 == 0 else 1.0
				if _free_age > FREE_LIFETIME + 2.0:
					_vanish()
					return
		PSt.THROWN:
			_flight += delta
			_tick_thrown(delta)
		PSt.STUCK:
			_stuck_t -= delta
			if _stuck_t <= 0.0:
				pst = PSt.FREE
				freeze = false
	if kind == &"pitchfork" and pst == PSt.THROWN and linear_velocity.length() > 60.0:
		rotation = linear_velocity.angle()
	_last_speed = linear_velocity.length()
	if global_position.y > Const.VIEW.y + 120.0 or absf(global_position.x - Const.VIEW.x * 0.5) > Const.VIEW.x:
		queue_free()


func _tick_thrown(delta: float) -> void:
	if kind == &"horseshoe":
		_tick_horseshoe(delta)
	if kind == &"bowling_ball" and _roll_t > 0.0:
		_roll_t -= delta
		if absf(linear_velocity.x) < 170.0:
			linear_velocity.x = _spin_dir * 170.0
		if _roll_t <= 0.0:
			Audio.loop_stop("roll%d" % get_instance_id())
			pst = PSt.FREE
			_free_age = 0.0
			return
	if kind == &"pumpkin" and _roll_t > 0.0:
		_roll_t -= delta
		var vx := linear_velocity.x
		if absf(vx) < 150.0:
			linear_velocity.x = _spin_dir * 150.0
		if _roll_t <= 0.0:
			_break()
			return
	var speed := linear_velocity.length()
	if speed < 70.0 and _flight > 0.15 and kind != &"horseshoe" and _roll_t <= 0.0:
		pst = PSt.FREE
		_free_age = 0.0
		gravity_scale = 1.0
		return
	var r := rect()
	for f in arena.fighters:
		if f in _hit_list:
			continue
		if f == thrower and _grace > 0.0:
			continue
		if not f.hittable_by(thrower_slot) and not (f == thrower and kind == &"horseshoe"):
			continue
		if not r.intersects(f.hurt_rect()):
			continue
		if kind == &"horseshoe" and f == thrower:
			if _flight > 0.3 and f.held_prop == null and f.held_fighter == null and (f.st == Fighter.St.NORMAL or f.st == Fighter.St.ATTACK):
				Audio.loop_stop("shoe%d" % get_instance_id())
				f.held_prop = self
				pick_up(f)
				Audio.sfx("catch", -4.0)
			return
		if f.can_catch():
			Audio.loop_stop("shoe%d" % get_instance_id())
			pick_up(f)
			f.catch_prop(self)
			return
		_hit_list.append(f)
		var dir := linear_velocity.normalized()
		dir = (Vector2(signf(dir.x) if dir.x != 0.0 else 1.0, 0.0).rotated(-deg_to_rad(float(cfg["angle"])) * signf(dir.x if dir.x != 0.0 else 1.0)) + dir * 0.4).normalized()
		var kb := float(cfg["kb"]) * clampf(speed / 380.0, 0.55, 1.3)
		var pt := (global_position + f.center()) * 0.5
		if f.receive_hit(thrower_slot, kb, dir, int(cfg["rattle"]), true, pt, str(cfg["hit_sfx"]), 0.0, &"prop"):
			Game.stat_add(thrower_slot, "prop_hits")
			if kind == &"rubber_chicken":
				f.confused_t = 2.6
				arena.fx.text_pop(f.center() + Vector2(0, -18), "HUH?!", Color("ffd23a"), true)
				Events.fighter_confused.emit(thrower_slot, f.slot)
		_on_hit_fighter(f)
		if pst != PSt.THROWN:
			return


func _tick_horseshoe(_delta: float) -> void:
	if thrower == null or not is_instance_valid(thrower) or thrower.st == Fighter.St.KO or _flight > 2.2:
		gravity_scale = 1.0
		Audio.loop_stop("shoe%d" % get_instance_id())
		if _flight > 2.2:
			pst = PSt.FREE
			_free_age = 0.0
		return
	if _flight > 0.32:
		var to := thrower.center() - global_position
		var desired := to.normalized() * 330.0
		linear_velocity = linear_velocity.move_toward(desired, 1100.0 * _delta)
	angular_velocity = 22.0 * _spin_dir


func _on_hit_fighter(_f: Fighter) -> void:
	hits_left -= 1
	match kind:
		&"firework":
			_explode(30.0, 470.0)
			return
		&"watermelon", &"balloon":
			_break()
			return
		&"bowling_ball":
			_strike_hits += 1
			if _strike_hits == 2:
				arena.fx.text_pop(global_position + Vector2(0, -20), "STRIKE!", Const.GOLD, true)
				Audio.sfx("bowling_strike", 2.0)
				Juice.shake(0.35)
			linear_velocity *= 0.85
			return
		&"golden_egg", &"hot_egg":
			linear_velocity = Vector2(-linear_velocity.x * 0.3, -120.0)
			return
		&"rubber_chicken":
			linear_velocity = Vector2(-linear_velocity.x * 0.4, -160.0)
			if hits_left <= 0:
				_break()
			return
		&"egg", &"milk_pail", &"beehive":
			_break()
			return
		&"cream_pie":
			_f.pied_t = 2.6
			if not _f.perk_unbothered:
				_f.confused_t = maxf(_f.confused_t, 2.6)
			arena.fx.text_pop(_f.center() + Vector2(0, -18), "PIED!", Color.WHITE, true)
			arena.fx.chunks(_f.center(), Color("fff5de"), 8)
			Events.fighter_pied.emit(thrower_slot, _f.slot)
			_break()
			return
		&"pumpkin":
			_break()
			return
		&"pitchfork":
			linear_velocity *= 0.6
		&"horseshoe":
			linear_velocity *= 0.8
			return
		_:
			linear_velocity = Vector2(-linear_velocity.x * 0.3, -130.0)
	if hits_left <= 0:
		_break()


func _on_body_entered(body: Node) -> void:
	if pst != PSt.THROWN:
		return
	var spd := _last_speed
	if body is Fighter:
		return
	match kind:
		&"egg":
			_break()
		&"watermelon":
			if spd > 160.0:
				_break()
		&"balloon":
			if spd > 200.0:
				_break()
		&"firework":
			if _lit and _lit_t > 0.2:
				_explode(30.0, 470.0)
		&"bowling_ball":
			if _roll_t <= 0.0 and linear_velocity.y >= -20.0:
				_roll_t = 3.2
				_spin_dir = signf(linear_velocity.x) if linear_velocity.x != 0.0 else _spin_dir
				Audio.sfx("land_heavy", -2.0)
				Audio.loop_start("roll%d" % get_instance_id(), "bowling_roll", -6.0)
		&"rubber_chicken":
			Audio.sfx("squeak", -6.0, 1.2)
		&"milk_pail", &"beehive":
			if spd > 140.0:
				_break()
		&"pitchfork":
			if spd > 220.0:
				_stick()
		&"pumpkin":
			if _roll_t <= 0.0:
				_roll_t = 2.4
				_spin_dir = signf(linear_velocity.x) if linear_velocity.x != 0.0 else _spin_dir
				Audio.sfx("bounce", -6.0)
		&"haybale":
			if spd > 300.0:
				hits_left -= 1
				Audio.sfx("hay_hit", -6.0)
				arena.fx.hay(global_position, 4)
				if hits_left <= 0:
					_break()
		&"horseshoe":
			Audio.sfx("horseshoe_ring", -8.0)


func _stick() -> void:
	pst = PSt.STUCK
	_stuck_t = 6.0
	set_deferred("freeze", true)
	linear_velocity = Vector2.ZERO
	angular_velocity = 0.0
	Audio.sfx("fork_stick")
	arena.fx.dust(global_position, 3)


func _break() -> void:
	if pst == PSt.DEAD:
		return
	pst = PSt.DEAD
	Audio.loop_stop("shoe%d" % get_instance_id())
	Audio.sfx(str(cfg["break_sfx"]))
	var pos := global_position
	match kind:
		&"haybale":
			arena.fx.hay(pos, 14)
		&"milk_pail":
			arena.fx.splash(pos, Color("f4f7ff"), 14)
			arena.stage.add_puddle(pos, 56.0, &"slip", 7.0, Color("f4f7ff"))
		&"egg":
			arena.fx.splash(pos, Color("ffd23a"), 8)
			arena.stage.add_puddle(pos, 20.0, &"slip", 4.0, Color("ffd23a"))
		&"pumpkin":
			arena.fx.splash(pos, Color("f08a24"), 12)
			arena.fx.chunks(pos, Color("f08a24"), 6)
		&"beehive":
			arena.fx.chunks(pos, Color("d99a2b"), 5)
			arena.spawn_bees(pos, thrower_slot)
		&"watermelon":
			arena.fx.splash(pos, Color("ff5a6a"), 14)
			arena.fx.chunks(pos, Color("4ea84a"), 6)
			for f in arena.fighters:
				if f.hittable_by(thrower_slot) and f.center().distance_to(pos) < 34.0:
					var d := (f.center() - pos).normalized()
					d.y = minf(d.y, -0.3)
					f.receive_hit(thrower_slot, 150.0, d.normalized(), 1, false, f.center(), "peck", 0.02, &"prop")
		&"balloon":
			arena.fx.chunks(pos, Color("e8413c"), 4)
			arena.fx.text_pop(pos + Vector2(0, -8), "POP!", Color.WHITE)
		_:
			arena.fx.chunks(pos, cfg["color"], 5)
	queue_free()


func _explode(radius: float, kb: float) -> void:
	if pst == PSt.DEAD:
		return
	pst = PSt.DEAD
	var pos := global_position
	if holder != null and is_instance_valid(holder):
		pos = holder.center()
		holder.held_prop = null
	Audio.loop_stop("fuse%d" % get_instance_id())
	Audio.sfx("hot_egg_boom" if kind == &"hot_egg" else "firework_boom")
	Juice.shake(0.55)
	Juice.hitstop(0.06)
	arena.fx.ko_blast(pos, Vector2(0, -1), Color("ffb03a"))
	arena.fx.confetti(pos, 24)
	arena.fx.ring(pos, radius, Color("ffe14d"))
	for f in arena.fighters:
		if not f.hittable_by(thrower_slot if thrower_slot >= 0 else -1):
			continue
		var d := f.center() - pos
		if d.length() <= radius + f.body_w() * 0.5:
			d.y = minf(d.y, -8.0)
			f.receive_hit(thrower_slot, kb, d.normalized(), 2, true, f.center(), "hit_heavy", 0.0, &"prop")
	for q in arena.props:
		if is_instance_valid(q) and q != self and q.can_be_batted() and q.global_position.distance_to(pos) < radius:
			if thrower != null and is_instance_valid(thrower):
				q.batted(thrower, (q.global_position - pos + Vector2(0, -6)).normalized(), kb * 0.7)
	queue_free()


func _tick_firework(delta: float) -> void:
	_lit_t += delta
	if _lit_t < 0.2:
		return
	gravity_scale = 0.0
	var dir := linear_velocity.normalized() if linear_velocity.length() > 10.0 else Vector2(_spin_dir, -0.4).normalized()
	dir = dir.rotated(sin(_lit_t * 18.0) * 0.08)
	linear_velocity = dir * minf(linear_velocity.length() + 900.0 * delta, 430.0)
	rotation = linear_velocity.angle()
	if int(_lit_t * 30.0) % 2 == 0:
		arena.fx.sparkle(global_position - dir * 8.0, Color("ffcc33"))
	if _lit_t > 1.3:
		_explode(30.0, 470.0)


## A rake lying still arms itself, always tines up (of course it does).
## Anyone who steps on the tines gets the handle in the face, the thrower
## included. It flips up, lands, and re-arms, twice.
func is_armed() -> bool:
	return _armed


func _tick_rake() -> void:
	if not _armed:
		if _age > 0.5 and _free_age > 0.3 and linear_velocity.length() < 20.0 and absf(angular_velocity) < 2.0:
			_armed = true
			set_deferred("freeze", true)
			rotation = 0.0
		return
	if arena.phase != Match.Phase.FIGHT:
		return
	var tines := Rect2(global_position.x, global_position.y - 7.0, 11.0, 10.0)
	for f in arena.fighters:
		# the fox tiptoes right over it
		if not f.is_on_floor() or not f.hittable_by(-1) or f.st == Fighter.St.SPAWN or f.def.light_footed:
			continue
		var feet := Rect2(f.global_position.x - f.body_w() * 0.4, f.global_position.y - 3.0, f.body_w() * 0.8, 4.0)
		if not feet.intersects(tines):
			continue
		var away := signf(f.global_position.x - global_position.x)
		if away == 0.0:
			away = -float(f.facing)
		f.receive_hit(thrower_slot, 360.0, Vector2(away, -1.1).normalized(), 2, true, f.center() + Vector2(0, -6), "sign_thunk", 0.06, &"hazard")
		arena.fx.text_pop(f.center() + Vector2(0, -18), "THWACK!", Color("f4dc9a"), true)
		arena.fx.chunks(global_position, Color("b07a44"), 3)
		Juice.shake(0.2)
		Events.raked.emit(f.slot)
		arena.note_special(f.slot, &"stepped_on_rake")
		if Game.autotest.has("autotest"):
			arena.event_log.append("WEAPON t=%.2f shot=%d rake slot%d" % [arena.time, arena._shot_n, f.slot])
		_armed = false
		_rake_smacks -= 1
		freeze = false
		linear_velocity = Vector2(-away * 40.0, -200.0)
		angular_velocity = 24.0 * -away
		_free_age = 0.0 if _rake_smacks > 0 else FREE_LIFETIME
		return


func _banana_trap() -> void:
	var r := Rect2(global_position.x - 6.0, global_position.y - 4.0, 12.0, 8.0)
	for f in arena.fighters:
		if not f.is_on_floor() or not f.hittable_by(-1) or absf(f.velocity.x) < 25.0 or f.def.light_footed:
			continue
		var feet := Rect2(f.global_position.x - f.body_w() * 0.4, f.global_position.y - 3.0, f.body_w() * 0.8, 4.0)
		if feet.intersects(r):
			var d := Vector2(signf(f.velocity.x), -1.4).normalized()
			f.receive_hit(thrower_slot, 280.0, d, 1, false, f.global_position, "banana_slip", 0.03, &"hazard")
			f.visual.set_spin(20.0 * signf(f.velocity.x))
			arena.fx.text_pop(f.center() + Vector2(0, -16), "WHOOPS!", Color("f2d24a"), true)
			Audio.sfx("banana_slip")
			pst = PSt.DEAD
			queue_free()
			return


func _ball_contacts(delta: float) -> void:
	for k in _kick_cool.keys():
		_kick_cool[k] = float(_kick_cool[k]) - delta
	var r := rect().grow(1.0)
	for f in arena.fighters:
		if f.st == Fighter.St.KO or float(_kick_cool.get(f.slot, 0.0)) > 0.0:
			continue
		if r.intersects(f.hurt_rect()):
			_kick_cool[f.slot] = 0.18
			var d := (global_position - f.center()).normalized()
			var push := d * 150.0 + Vector2(f.velocity.x * 0.9, minf(f.velocity.y * 0.5, 0.0) - 60.0)
			linear_velocity = linear_velocity * 0.4 + push
			Audio.sfx("ball_kick", -8.0)


func _vanish() -> void:
	pst = PSt.DEAD
	arena.fx.poof(global_position)
	queue_free()


func _exit_tree() -> void:
	Audio.loop_stop("blower%d" % get_instance_id())
	Audio.loop_stop("shoe%d" % get_instance_id())
	Audio.loop_stop("fuse%d" % get_instance_id())
	Audio.loop_stop("roll%d" % get_instance_id())
