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


func setup(p_kind: StringName, p_arena: Match) -> void:
	kind = p_kind
	arena = p_arena
	cfg = KINDS.get(kind, KINDS[&"haybale"])
	hits_left = int(cfg["hits"])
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


func rect() -> Rect2:
	var s: Vector2 = cfg["size"]
	var m := maxf(s.x, s.y) if kind == &"pitchfork" and pst != PSt.HELD else 0.0
	if m > 0.0:
		s = Vector2(m * 0.8, m * 0.8)
	return Rect2(global_position - s * 0.5, s)


func can_pickup() -> bool:
	return pst == PSt.FREE or pst == PSt.STUCK or (pst == PSt.THROWN and _flight > 0.25 and linear_velocity.length() < 140.0)


func can_be_batted() -> bool:
	return pst == PSt.FREE


func pick_up(f: Fighter) -> void:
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
	_age += delta
	_grace = maxf(0.0, _grace - delta)
	match pst:
		PSt.HELD:
			if holder == null or not is_instance_valid(holder) or holder.held_prop != self:
				drop(null)
				return
			global_position = holder.global_position + Vector2(0.0, -holder.body_h() - float(cfg["size"].y) * 0.5 - 1.0)
			rotation = 0.0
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
	if kind == &"pumpkin" and _roll_t > 0.0:
		_roll_t -= delta
		var vx := linear_velocity.x
		if absf(vx) < 150.0:
			linear_velocity.x = _spin_dir * 150.0
		if _roll_t <= 0.0:
			_break()
			return
	var speed := linear_velocity.length()
	if speed < 70.0 and _flight > 0.15 and kind != &"horseshoe":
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
		&"egg", &"milk_pail", &"beehive":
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
		_:
			arena.fx.chunks(pos, cfg["color"], 5)
	queue_free()


func _vanish() -> void:
	pst = PSt.DEAD
	arena.fx.poof(global_position)
	queue_free()


func _exit_tree() -> void:
	Audio.loop_stop("shoe%d" % get_instance_id())
