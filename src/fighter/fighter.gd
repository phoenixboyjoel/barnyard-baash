class_name Fighter
extends CharacterBody2D
## One animal on the stage. Four buttons: jump, grab/throw, light, heavy.
## Knockback is impulse / weight, scaled by rattle (recent hits taken). A full
## rattle meter makes the animal dizzy on its next landing, and dizzy animals
## can be picked up and thrown. Combat runs in _physics_process only.

enum St { NORMAL, ATTACK, HITSTUN, DIZZY, HELD, THROWN, KO, SPAWN }
enum Ph { CHARGE, STARTUP, ACTIVE, RECOVERY, LANDING }

const RATTLE_MAX := 6.0
const RATTLE_KB := 0.11
const DIZZY_TIME := 1.9
const RATTLE_DECAY_DELAY := 2.6
const RATTLE_DECAY := 0.6
const COYOTE := 0.09
const JUMP_BUFFER := 0.12
const ATTACK_BUFFER := 0.14
const SPAWN_INVULN := 1.6
const SPAWN_HOVER := 1.5
const HOLD_TIME := 1.6
const ESCAPE_MASH := 1.0
const CATCH_WINDOW := 0.2
const DROP_TIME := 0.24
const THROW_MIN := 240.0
const THROW_MAX := 540.0
const GRAB_CHARGE_MAX := 0.55
const CHARGE_KB := 0.55

var slot := 0
var team := 0
var def: AnimalDef
var skin := 0
var device := ""
var brain: AiBrain = null
var arena: Match = null
var color := Color.WHITE
var st: int = St.NORMAL
var facing := 1
var inp := InputFrame.new()
var _ai_prev := InputFrame.new()
var size_mult := 1.0

var coyote := 0.0
var jump_buf := 0.0
var air_jumps_left := 0
var drop_timer := 0.0
var air_special_used := false
var was_on_floor := true
var fast_falling := false
var wall_dir := 0
var jump_cut_ok := false
var floor_is_platform := false
var surface: StringName = &"normal"
var _pre_vel := Vector2.ZERO
var _air_time := 0.0

var move: Dictionary = {}
var move_name := ""
var phase: int = Ph.STARTUP
var move_t := 0.0
var charge_t := 0.0
var charge_pct := 0.0
var active_len := 0.0
var landing_len := 0.0
var hit_groups: Dictionary = {}
var armor := false
var attack_buf := 0.0
var attack_buf_heavy := false
var _charge_full_played := false

var hitstun := 0.0
var dizzy_t := 0.0
var dizzy_pending := false
var rattle := 0.0
var rattle_idle := 0.0
var invuln := 0.0
var last_attacker := -1
var last_attacker_time := -100.0
var last_hazard_time := -100.0
var recent_hits: Array[Dictionary] = []
var launched := false
var spawn_t := 0.0

var stocks := 2
var eliminated := false

var held_prop: Prop = null
var held_fighter: Fighter = null
var holder: Fighter = null
var hold_t := 0.0
var escape_t := 0.0
var grab_charging := false
var grab_charge := 0.0
var grab_press_time := -100.0
var thrown_by := -1
var thrown_t := 0.0
var thrown_hits: Array = []
var egg_out: Node = null
var slimed_t := 0.0
var confused_t := 0.0
var puff_t := 0.0
var puff_cool := 0.0
var _puff_bounced: Dictionary = {}
var burrowed := false
var _burrow_t := 0.0
var in_water := false
var tongue: Node = null
var base_size := 1.0
var speed_bonus := 1.0

var visual: FighterVisual
var _shape: CollisionShape2D


func setup(p_slot: int, p_def: AnimalDef, p_skin: int, p_device: String, p_team: int, p_arena: Match) -> void:
	slot = p_slot
	def = p_def
	skin = p_skin
	device = p_device
	team = p_team
	arena = p_arena
	color = Game.slot_color(slot)
	collision_layer = Const.LAYER_FIGHTER
	collision_mask = Const.LAYER_WORLD | Const.LAYER_PLATFORM
	floor_snap_length = 4.0
	floor_max_angle = deg_to_rad(50.0)
	motion_mode = CharacterBody2D.MOTION_MODE_GROUNDED
	platform_on_leave = CharacterBody2D.PLATFORM_ON_LEAVE_ADD_UPWARD_VELOCITY
	_shape = CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = def.body_size * size_mult
	_shape.shape = r
	_shape.position = Vector2(0.0, -def.body_size.y * size_mult * 0.5)
	add_child(_shape)
	visual = FighterVisual.new()
	add_child(visual)
	visual.setup(self)
	air_jumps_left = def.air_jumps


func set_size_mult(m: float) -> void:
	size_mult = m
	if _shape != null:
		var r := _shape.shape as RectangleShape2D
		r.size = def.body_size * m
		_shape.position = Vector2(0.0, -def.body_size.y * m * 0.5)
	if visual != null:
		visual.scale = Vector2.ONE * m


func body_h() -> float:
	return def.body_size.y * size_mult


func body_w() -> float:
	return def.body_size.x * size_mult


func hurt_rect() -> Rect2:
	var s := def.body_size * size_mult
	return Rect2(global_position.x - s.x * 0.5, global_position.y - s.y, s.x, s.y)


func center() -> Vector2:
	return global_position + Vector2(0.0, -body_h() * 0.5)


func weight() -> float:
	var w: float = def.weight * arena.weight_mult * (0.85 + 0.15 * size_mult)
	if puff_t > 0.0:
		w *= 1.25
	return w


func is_alive() -> bool:
	return st != St.KO and not eliminated


func hittable_by(attacker_slot: int) -> bool:
	if st == St.KO or st == St.HELD or st == St.SPAWN or invuln > 0.0 or burrowed:
		return false
	if attacker_slot >= 0 and attacker_slot != slot and Game.same_team(attacker_slot, slot):
		return false
	return true


# ================================================================== tick

func _physics_process(delta: float) -> void:
	if arena == null or st == St.KO:
		return
	_read_input(delta)
	_timers(delta)
	match st:
		St.SPAWN:
			_tick_spawn(delta)
		St.NORMAL:
			_tick_normal(delta)
		St.ATTACK:
			_tick_attack(delta)
		St.HITSTUN:
			_tick_hitstun(delta)
		St.DIZZY:
			_tick_dizzy(delta)
		St.HELD:
			_tick_held(delta)
		St.THROWN:
			_tick_thrown(delta)
	if puff_t > 0.0 and (st == St.NORMAL or st == St.ATTACK):
		_puff_contacts()
	if st == St.HELD or st == St.SPAWN or st == St.KO:
		visual.tick(delta)
		return
	var ext: Vector2 = arena.stage.external_force(self)
	if ext != Vector2.ZERO:
		velocity += ext * delta
	_pre_vel = velocity
	move_and_slide()
	_post_move(delta)
	visual.tick(delta)


func _read_input(delta: float) -> void:
	if not arena.fighting:
		inp.clear()
		_ai_prev.clear()
		return
	if brain != null:
		var f := brain.think(self, delta)
		inp.set_from_held(_ai_prev, f.move, f.held)
		_ai_prev.copy_from(inp)
	elif device != "":
		inp.copy_from(Controls.frame(device))
	else:
		inp.clear()
	if confused_t > 0.0:
		inp.move.x = -inp.move.x


func _timers(delta: float) -> void:
	invuln = maxf(0.0, invuln - delta)
	attack_buf = maxf(0.0, attack_buf - delta)
	if drop_timer > 0.0:
		drop_timer -= delta
		if drop_timer <= 0.0:
			set_collision_mask_value(2, true)
	slimed_t = maxf(0.0, slimed_t - delta)
	confused_t = maxf(0.0, confused_t - delta)
	puff_cool = maxf(0.0, puff_cool - delta)
	if puff_t > 0.0:
		puff_t -= delta
		if puff_t <= 0.0:
			_end_puff()
	rattle_idle += delta
	if rattle_idle > RATTLE_DECAY_DELAY and rattle > 0.0 and st != St.DIZZY:
		rattle = maxf(0.0, rattle - RATTLE_DECAY * delta)


# ================================================================== states

func _tick_spawn(delta: float) -> void:
	spawn_t += delta
	velocity = Vector2.ZERO
	var go := spawn_t > SPAWN_HOVER
	if spawn_t > 0.25 and (inp.any_pressed() or absf(inp.move.x) > 0.3 or inp.move.y > 0.5):
		go = true
	if go:
		st = St.NORMAL
		invuln = SPAWN_INVULN
		air_jumps_left = def.air_jumps
		if inp.pressed[InputFrame.JUMP]:
			jump_buf = JUMP_BUFFER


func _tick_normal(delta: float) -> void:
	var on_floor := is_on_floor()
	_update_wall(on_floor)
	_horizontal(delta, 1.0, true)
	_gravity(delta, 1.0)
	_jump_logic(delta, on_floor)
	if not on_floor and inp.move.y > 0.65 and velocity.y > -40.0:
		fast_falling = true
	if st == St.NORMAL:
		_buttons(delta)


func _update_wall(on_floor: bool) -> void:
	wall_dir = 0
	if not def.wall_cling or on_floor or not is_on_wall():
		return
	var n := get_wall_normal()
	var toward := -int(signf(n.x))
	if toward != 0 and int(signf(inp.move.x)) == toward and velocity.y > -80.0:
		wall_dir = toward
		facing = -toward
		air_jumps_left = def.air_jumps


func _horizontal(delta: float, control: float, can_turn: bool) -> void:
	var mx := inp.move.x if absf(inp.move.x) > 0.2 else 0.0
	var on_floor := is_on_floor()
	var speed: float = def.run_speed * arena.speed_mult
	var accel := def.ground_accel if on_floor else def.air_accel
	var fric := def.ground_friction if on_floor else def.air_friction
	if on_floor:
		if slimed_t > 0.0 or (surface == &"slip" and not def.sure_footed):
			accel *= 0.2
			fric *= 0.05
		elif surface == &"mud":
			speed *= 1.1 if def.mud_immune else 0.55
	if in_water:
		speed *= 1.25 if def.swimmer else 0.65
		accel *= 0.7
	speed *= speed_bonus
	if held_fighter != null:
		speed *= 0.85
	if mx != 0.0:
		var target := mx * speed
		if signf(velocity.x) == signf(target) and absf(velocity.x) > absf(target):
			velocity.x = move_toward(velocity.x, target, fric * delta)
		else:
			velocity.x = move_toward(velocity.x, target, accel * control * delta)
		if can_turn:
			facing = 1 if mx > 0.0 else -1
	else:
		velocity.x = move_toward(velocity.x, 0.0, fric * delta)


func _gravity(delta: float, g_scale: float) -> void:
	if in_water and st != St.THROWN:
		velocity.y += def.gravity * 0.18 * delta
		velocity.y = move_toward(velocity.y, clampf(velocity.y, -150.0, 55.0), 900.0 * delta)
		if inp.held[InputFrame.JUMP] and (st == St.NORMAL or st == St.ATTACK):
			velocity.y = move_toward(velocity.y, -110.0, 600.0 * delta)
		return
	var g: float = def.gravity * arena.gravity_mult * g_scale
	if st == St.NORMAL:
		if velocity.y < 0.0 and jump_cut_ok and not inp.held[InputFrame.JUMP]:
			g *= 2.3
		if absf(velocity.y) < 35.0:
			g *= 0.65
	velocity.y += g * delta
	var max_fall: float = def.fall_speed * sqrt(arena.gravity_mult)
	if fast_falling and (st == St.NORMAL or st == St.ATTACK):
		max_fall = def.fast_fall_speed
	elif def.glide and st == St.NORMAL and inp.held[InputFrame.JUMP] and velocity.y > 0.0:
		max_fall = def.glide_speed
	if wall_dir != 0:
		max_fall = 40.0
	if st == St.HITSTUN or st == St.THROWN:
		max_fall = def.fast_fall_speed * 1.2
	if held_prop != null and held_prop.kind == &"balloon" and st == St.NORMAL:
		velocity.y -= g * 0.7 * delta
		max_fall = 55.0
		if inp.held[InputFrame.JUMP]:
			velocity.y = move_toward(velocity.y, -95.0, 500.0 * delta)
	velocity.y = minf(velocity.y, max_fall)


func _jump_logic(delta: float, on_floor: bool) -> void:
	if in_water:
		air_jumps_left = def.air_jumps
		if inp.pressed[InputFrame.JUMP]:
			velocity.y = -250.0 if def.swimmer else -205.0
			Audio.sfx("swim", -6.0)
			arena.fx.splash(global_position, Color("9fd8ff"), 3)
			jump_buf = 0.0
		return
	if on_floor:
		coyote = COYOTE
		air_jumps_left = def.air_jumps
		air_special_used = false
		fast_falling = false
	else:
		coyote = maxf(0.0, coyote - delta)
	if inp.pressed[InputFrame.JUMP]:
		jump_buf = JUMP_BUFFER
	else:
		jump_buf = maxf(0.0, jump_buf - delta)
	if jump_buf <= 0.0:
		return
	if on_floor and floor_is_platform and inp.move.y > 0.6:
		drop_through()
		jump_buf = 0.0
		return
	if coyote > 0.0:
		_do_jump(def.jump_v, false)
	elif wall_dir != 0:
		velocity.x = -wall_dir * 200.0
		facing = -wall_dir
		_do_jump(def.jump_v * 0.95, false)
		wall_dir = 0
		Audio.sfx("wall_cling", -4.0)
	elif air_jumps_left > 0:
		air_jumps_left -= 1
		if absf(inp.move.x) > 0.2:
			velocity.x = inp.move.x * def.run_speed * arena.speed_mult
		_do_jump(def.air_jump_v, true)


func _do_jump(v: float, air: bool) -> void:
	velocity.y = v
	jump_buf = 0.0
	coyote = 0.0
	jump_cut_ok = true
	fast_falling = false
	if air:
		Audio.sfx("air_jump", -3.0)
		arena.fx.puff_ring(global_position, def.particle_color if def.id == &"chicken" else Color(1, 1, 1, 0.8), def.id == &"chicken")
		visual.squash(Vector2(0.8, 1.25), 0.05, 0.14)
	else:
		Audio.sfx("jump", -4.0)
		arena.fx.dust(global_position, 3)
		visual.squash(Vector2(0.82, 1.2), 0.04, 0.12)


func drop_through() -> void:
	drop_timer = DROP_TIME
	set_collision_mask_value(2, false)
	position.y += 1.0


func _buttons(_delta: float) -> void:
	if held_prop != null or held_fighter != null:
		_holding_input(_delta)
		return
	if inp.pressed[InputFrame.GRAB]:
		grab_press_time = arena.time
		if _try_grab():
			return
	if inp.pressed[InputFrame.LIGHT]:
		_start_attack(false)
	elif inp.pressed[InputFrame.HEAVY]:
		_start_attack(true)
	elif attack_buf > 0.0:
		attack_buf = 0.0
		_start_attack(attack_buf_heavy)


# ================================================================== grab / throw

func _grab_reach() -> Rect2:
	var w := body_w()
	var h := body_h()
	var x0 := global_position.x - w * 0.5 - 8.0
	var x1 := global_position.x + w * 0.5 + 8.0
	if facing > 0:
		x1 += 8.0
	else:
		x0 -= 8.0
	return Rect2(x0, global_position.y - h - 12.0, x1 - x0, h + 16.0)


func _try_grab() -> bool:
	var reach := _grab_reach()
	if def.thief:
		for f in arena.fighters:
			if f != self and f.held_prop != null and f.hittable_by(slot) and reach.intersects(f.hurt_rect()):
				var loot: Prop = f.held_prop
				f.held_prop = null
				f.grab_charging = false
				loot.pick_up(self)
				held_prop = loot
				Audio.sfx("steal")
				arena.fx.text_pop(center() + Vector2(0, -18), "YOINK!", Const.GOLD, true)
				Events.prop_stolen.emit(slot, f.slot)
				return true
	for f in arena.fighters:
		if f != self and f.st == St.DIZZY and reach.intersects(f.hurt_rect()):
			_grab_fighter(f)
			return true
	var best: Prop = null
	var best_d := INF
	for p in arena.props:
		if is_instance_valid(p) and p.can_pickup() and reach.intersects(p.rect()):
			var d := global_position.distance_squared_to(p.global_position)
			if d < best_d:
				best_d = d
				best = p
	if best != null:
		best.pick_up(self)
		held_prop = best
		Audio.sfx("prop_pickup", -2.0)
		visual.squash(Vector2(1.1, 0.9), 0.04, 0.1)
		return true
	Audio.sfx("whiff", -10.0)
	if randf() < 0.5 and def.voice_select != "":
		Audio.voice(def.voice_select, -8.0, randf_range(1.0, 1.25))
		var word := def.heavy_word.replace("!", "?") if def.heavy_word != "" else "?"
		arena.fx.text_pop(center() + Vector2(facing * 8.0, -14.0), word, Color(Const.CREAM, 0.9))
	return false


func _grab_fighter(f: Fighter) -> void:
	held_fighter = f
	hold_t = HOLD_TIME
	f.st = St.HELD
	f.holder = self
	f.escape_t = ESCAPE_MASH
	f.velocity = Vector2.ZERO
	f.dizzy_t = 0.0
	f.dizzy_pending = false
	Audio.sfx("grab")
	Juice.shake(0.12)
	Events.fighter_grabbed.emit(slot, f.slot)
	Game.stat_add(slot, "grabs")


func _holding_input(delta: float) -> void:
	if held_fighter != null:
		hold_t -= delta
		if hold_t <= 0.0:
			_throw(0.35)
			return
	if held_prop != null and inp.pressed[InputFrame.LIGHT] and held_prop.usable():
		held_prop.use(self)
		return
	if inp.pressed[InputFrame.LIGHT] or inp.pressed[InputFrame.HEAVY]:
		_throw(0.15)
		return
	if inp.pressed[InputFrame.GRAB]:
		grab_charging = true
		grab_charge = 0.0
	if grab_charging:
		if inp.held[InputFrame.GRAB]:
			grab_charge = minf(grab_charge + delta, GRAB_CHARGE_MAX)
		else:
			_throw(grab_charge / GRAB_CHARGE_MAX)


func aim_dir() -> Vector2:
	var m := inp.move
	if m.y < -0.5:
		return Vector2(0.3 * facing, -1.0).normalized()
	if m.y > 0.5:
		if is_on_floor():
			return Vector2.ZERO
		return Vector2(0.2 * facing, 1.0).normalized()
	if absf(m.x) > 0.2:
		facing = 1 if m.x > 0.0 else -1
	return Vector2(facing, -0.2).normalized()


func _throw(charge: float) -> void:
	var dir := aim_dir()
	var spd := lerpf(THROW_MIN, THROW_MAX, clampf(charge, 0.0, 1.0))
	grab_charging = false
	grab_charge = 0.0
	if held_prop != null:
		var p := held_prop
		held_prop = null
		if is_instance_valid(p):
			if dir == Vector2.ZERO:
				p.drop(self)
			else:
				p.throw(self, dir, spd)
				Events.prop_thrown.emit(slot, p.kind)
				Game.stat_add(slot, "throws")
	elif held_fighter != null:
		var f := held_fighter
		held_fighter = null
		if is_instance_valid(f):
			if dir == Vector2.ZERO:
				dir = Vector2(facing, -0.4).normalized()
			f.get_thrown(self, dir, spd * 0.95)
			Game.stat_add(slot, "throws")
	Audio.sfx("throw")
	visual.throw_pose()
	visual.squash(Vector2(1.2, 0.85), 0.03, 0.12)


func can_catch() -> bool:
	if held_prop != null or held_fighter != null:
		return false
	if st != St.NORMAL and st != St.ATTACK:
		return false
	return arena.time - grab_press_time < CATCH_WINDOW


func catch_prop(p: Prop) -> void:
	held_prop = p
	grab_press_time = -100.0
	if st == St.ATTACK:
		_end_attack()
	Audio.sfx("catch")
	Juice.hitstop(0.05)
	arena.fx.text_pop(center() + Vector2(0, -14), "CATCH!", Const.GOLD)
	Events.prop_caught.emit(slot, p.kind)
	Game.stat_add(slot, "catches")


func get_thrown(by: Fighter, dir: Vector2, spd: float) -> void:
	holder = null
	st = St.THROWN
	thrown_by = by.slot
	thrown_t = 0.0
	thrown_hits = [by]
	velocity = dir * spd / sqrt(weight())
	last_attacker = by.slot
	last_attacker_time = arena.time
	rattle = 0.0
	dizzy_pending = false
	launched = true
	Events.fighter_thrown.emit(by.slot, slot)
	visual.set_spin(12.0 * signf(dir.x if dir.x != 0.0 else 1.0))


func release_from_hold(escaped: bool) -> void:
	if holder != null and is_instance_valid(holder):
		holder.held_fighter = null
		if escaped:
			holder.velocity.x = -holder.facing * 90.0
	holder = null
	st = St.HITSTUN if not escaped else St.NORMAL
	hitstun = 0.15
	velocity = Vector2(0.0, -200.0)
	invuln = 0.4 if escaped else 0.0
	if escaped:
		Audio.sfx("jump")
		arena.fx.text_pop(center() + Vector2(0, -12), "BREAK FREE!", Const.CREAM)


func _tick_held(_delta: float) -> void:
	if holder == null or not is_instance_valid(holder) or holder.st == St.KO or holder.held_fighter != self:
		release_from_hold(false)
		return
	global_position = holder.global_position + Vector2(0.0, -holder.body_h() - 2.0)
	velocity = Vector2.ZERO
	facing = holder.facing
	if inp.any_pressed() or (absf(inp.move.x) > 0.5 and absf(_ai_prev.move.x) < 0.5):
		escape_t -= 0.11
		visual.wiggle()
	if escape_t <= 0.0:
		release_from_hold(true)


func _tick_thrown(delta: float) -> void:
	thrown_t += delta
	_gravity(delta, 0.8)
	var r := hurt_rect().grow(2.0)
	for f in arena.fighters:
		if f == self or f in thrown_hits or not f.hittable_by(thrown_by):
			continue
		if r.intersects(f.hurt_rect()):
			var d := (velocity.normalized() + Vector2(0.0, -0.6)).normalized()
			var kb := 420.0 * clampf(velocity.length() / 380.0, 0.6, 1.3)
			f.receive_hit(thrown_by, kb, d, 2, true, (center() + f.center()) * 0.5, "bellyflop", 0.0, &"thrown")
			thrown_hits.append(f)
			velocity = Vector2(-velocity.x * 0.3, -160.0)
	for p in arena.props:
		if is_instance_valid(p) and p.can_be_batted() and not p in thrown_hits and r.intersects(p.rect()):
			p.batted(self, velocity.normalized(), velocity.length() * 0.8)
			thrown_hits.append(p)
	if (is_on_floor() and thrown_t > 0.12) or is_on_wall() or thrown_t > 1.2:
		st = St.HITSTUN
		hitstun = 0.2
		launched = false
		visual.set_spin(0.0)


func _tick_hitstun(delta: float) -> void:
	hitstun -= delta
	_gravity(delta, 1.0)
	velocity.x = move_toward(velocity.x, 0.0, (140.0 if not is_on_floor() else def.ground_friction * 0.5) * delta)
	if hitstun <= 0.0:
		launched = false
		visual.set_spin(0.0)
		if dizzy_pending and is_on_floor():
			_become_dizzy()
		else:
			st = St.NORMAL
			jump_cut_ok = false


func _tick_dizzy(delta: float) -> void:
	dizzy_t -= delta
	if inp.any_pressed():
		dizzy_t -= 0.075
	velocity.x = move_toward(velocity.x, 0.0, def.ground_friction * delta)
	_gravity(delta, 1.0)
	if dizzy_t <= 0.0:
		st = St.NORMAL
		rattle = 0.0


func _become_dizzy() -> void:
	st = St.DIZZY
	dizzy_t = DIZZY_TIME
	dizzy_pending = false
	rattle = RATTLE_MAX
	Audio.sfx("dizzy", -2.0)
	Events.fighter_dizzy.emit(slot)
	Game.stat_add(slot, "dizzied")
	arena.fx.text_pop(center() + Vector2(0, -16), "DIZZY!", Color("9fe8ff"))


# ================================================================== attacks

func _start_attack(heavy: bool) -> void:
	var air := not is_on_floor()
	var key := ("heavy" if heavy else "light") + ("_air" if air else "")
	if not def.moves.has(key):
		return
	var m: Dictionary = def.moves[key]
	if m["special"] == "air_dash" and air_special_used:
		return
	if m["special"] == "egg_bomb" and is_instance_valid(egg_out):
		key = "light_air"
		m = def.moves[key]
	if m["special"] == "puff" and (puff_t > 0.0 or puff_cool > 0.0):
		return
	if (m["special"] == "tongue" or m["special"] == "tongue_flick") and is_instance_valid(tongue):
		return
	if not air and absf(inp.move.x) > 0.2:
		facing = 1 if inp.move.x > 0.0 else -1
	move = m
	move_name = key
	st = St.ATTACK
	move_t = 0.0
	charge_t = 0.0
	charge_pct = 0.0
	hit_groups.clear()
	armor = false
	active_len = float(m["active"])
	_charge_full_played = false
	jump_cut_ok = false
	if m["charge"] and inp.held[InputFrame.HEAVY]:
		phase = Ph.CHARGE
		Audio.loop_start("charge%d" % slot, "charge", -8.0)
	else:
		phase = Ph.STARTUP
	if m["special"] == "air_dash":
		air_special_used = true
	if m["special"] == "ground_pound" or m["special"] == "dive":
		velocity = Vector2(velocity.x * 0.4, minf(velocity.y, 0.0) * 0.3)


func _tick_attack(delta: float) -> void:
	var m := move
	var special: String = m["special"]
	var on_floor := is_on_floor()
	var owns_vertical := false
	if m["air"]:
		_horizontal(delta, 0.75, false)
	elif phase != Ph.ACTIVE or not (special in ["ram_charge", "zoomies", "burrow"]):
		velocity.x = move_toward(velocity.x, 0.0, def.ground_friction * 0.8 * delta)
	match phase:
		Ph.CHARGE:
			charge_t += delta
			visual.charge_shake = true
			if charge_t >= float(m["charge_max"]) and not _charge_full_played:
				_charge_full_played = true
				Audio.sfx("charge_full", -4.0)
				arena.fx.sparkle(center(), Const.GOLD)
			if not inp.held[InputFrame.HEAVY] or charge_t >= float(m["charge_max"]) + 0.25:
				charge_pct = clampf(charge_t / float(m["charge_max"]), 0.0, 1.0)
				phase = Ph.STARTUP
				move_t = 0.0
				visual.charge_shake = false
				Audio.loop_stop("charge%d" % slot)
		Ph.STARTUP:
			move_t += delta
			if special == "ground_pound" or special == "dive":
				velocity = Vector2(velocity.x * 0.9, 0.0) if special == "ground_pound" else Vector2(velocity.x, minf(velocity.y + 400.0 * delta, 40.0))
				owns_vertical = special == "ground_pound"
			if move_t >= float(m["startup"]):
				_begin_active()
		Ph.ACTIVE:
			move_t += delta
			owns_vertical = _special_active(delta, special, on_floor)
			if st != St.ATTACK:
				return
			if not burrowed:
				_check_hitboxes()
			if st == St.ATTACK and phase == Ph.ACTIVE and move_t >= active_len:
				_end_active()
		Ph.RECOVERY:
			move_t += delta
			if move_t >= float(m["recovery"]):
				_end_attack()
		Ph.LANDING:
			move_t += delta
			velocity.x = move_toward(velocity.x, 0.0, def.ground_friction * delta)
			if move_t >= landing_len:
				_end_attack()
	if st != St.ATTACK:
		return
	if not owns_vertical:
		_gravity(delta, float(m["gravity_scale"]))
	if not on_floor and m["air"] and inp.move.y > 0.65 and velocity.y > -40.0 and special == "":
		fast_falling = true
	if phase == Ph.RECOVERY or phase == Ph.LANDING:
		if inp.pressed[InputFrame.LIGHT]:
			attack_buf = ATTACK_BUFFER
			attack_buf_heavy = false
		elif inp.pressed[InputFrame.HEAVY]:
			attack_buf = ATTACK_BUFFER
			attack_buf_heavy = true
	if m["air"] and on_floor and phase != Ph.LANDING and not (special in ["dive", "ground_pound", "egg_bomb", "goose_dive", "bunny_stomp", "pounce", "tongue"]):
		phase = Ph.LANDING
		move_t = 0.0
		landing_len = float(m["landing_lag"])
		arena.fx.dust(global_position, 2)


func _begin_active() -> void:
	var m := move
	phase = Ph.ACTIVE
	move_t = 0.0
	var special: String = m["special"]
	Audio.sfx(str(m["sfx"]), -3.0 if m["heavy"] else -6.0)
	if m["heavy"] and def.voice_attack != "" and randf() < 0.55:
		Audio.sfx_variant(def.voice_attack, def.voice_attack_count, -5.0, 0.08, "Voice")
		if def.heavy_word != "" and special != "honk" and special != "puff":
			arena.fx.text_pop(center() + Vector2(facing * 10.0, -20.0), def.heavy_word, Color.WHITE)
	var lunge: Vector2 = m["lunge"]
	if lunge != Vector2.ZERO:
		velocity.x = facing * lunge.x * (1.0 + 0.3 * charge_pct)
	armor = bool(m["armor"])
	match special:
		"stomp":
			var life := 0.2 + 0.28 * charge_pct
			var kb := 300.0 * (1.0 + CHARGE_KB * charge_pct)
			arena.spawn_shockwaves(global_position, self, kb, 78.0, life, 1.0 + charge_pct * 0.5)
			Juice.shake(0.3 + 0.2 * charge_pct)
			Audio.sfx("stomp")
			arena.fx.dust(global_position, 8)
		"dive":
			velocity = Vector2(velocity.x * 0.3, 470.0)
		"ram_charge":
			active_len = 0.26 + 0.36 * charge_pct
			velocity.x = facing * (300.0 + 70.0 * charge_pct)
		"air_dash":
			velocity = Vector2(facing * 310.0, -12.0)
		"flap":
			velocity.y = minf(velocity.y, -130.0)
			arena.fx.feathers(center(), 3)
		"egg_bomb":
			egg_out = arena.spawn_egg_bomb(global_position + Vector2(0, -2), self)
			velocity.y = minf(velocity.y, -170.0)
			arena.fx.feathers(center(), 4)
		"belly_flop":
			if is_on_floor():
				velocity.y = -150.0
			velocity.x = facing * (80.0 + 40.0 * charge_pct)
		"ground_pound":
			velocity = Vector2(0.0, 540.0)
		"flip":
			velocity.y = minf(velocity.y, -110.0)
			visual.set_spin(facing * 30.0)
		"honk":
			arena.fx.honk_waves(global_position + Vector2(facing * 16.0, -12.0), facing)
			arena.fx.text_pop(center() + Vector2(facing * 20.0, -20.0), "HONK!", Color.WHITE, true)
			Juice.shake(0.2 + 0.15 * charge_pct)
		"goose_dive":
			velocity = Vector2(facing * 250.0, 300.0)
		"spit":
			arena.spawn_spit(self, Vector2(facing * (290.0 + 150.0 * charge_pct), -40.0), 1.0 + charge_pct * 0.6)
		"spit_down":
			arena.spawn_spit(self, Vector2(facing * 70.0, 320.0), 1.0)
			velocity.y = minf(velocity.y, -120.0)
		"burrow":
			burrowed = true
			_burrow_t = 0.0
			active_len = 99.0
			arena.fx.dust(global_position, 6)
		"bunny_stomp":
			velocity = Vector2(velocity.x * 0.4, 380.0)
		"tongue":
			var dir := Vector2(facing, -0.18)
			if inp.move.y < -0.5:
				dir = Vector2(facing * 0.55, -1.0)
			elif inp.move.y > 0.5 and not is_on_floor():
				dir = Vector2(facing * 0.6, 1.0)
			tongue = arena.spawn_tongue(self, dir.normalized())
			active_len = 99.0
		"puff":
			puff_t = 2.5 + 1.5 * charge_pct
			_puff_bounced.clear()
			set_size_mult(base_size * 1.7)
			arena.fx.feathers(center(), 10)
			arena.fx.text_pop(center() + Vector2(0, -26), "GOBBLE!", Const.GOLD, true)
		"zoomies":
			active_len = 0.55 + 0.45 * charge_pct
			velocity.x = facing * 360.0
		"pounce":
			velocity = Vector2(facing * 300.0, 200.0)


func _special_active(_delta: float, special: String, on_floor: bool) -> bool:
	match special:
		"dive":
			velocity.y = 470.0
			if on_floor and move_t > 0.02:
				_land_slam(0.15, 290.0)
				return true
			return true
		"ground_pound":
			velocity = Vector2(velocity.x * 0.9, 540.0)
			if on_floor and move_t > 0.02:
				_land_slam(0.22, 340.0)
				return true
			return true
		"ram_charge":
			velocity.x = facing * (300.0 + 70.0 * charge_pct)
			if move_t > 0.03 and is_on_wall():
				_bonk()
			if int(move_t * 12.0) != int((move_t - _delta) * 12.0):
				arena.fx.dust(global_position, 1)
			return false
		"air_dash":
			velocity = Vector2(facing * 310.0, -12.0)
			return true
		"flurry":
			if is_on_floor():
				velocity.x = facing * 40.0
			return false
		"goose_dive":
			velocity = Vector2(facing * 250.0, 300.0)
			if on_floor and move_t > 0.02:
				_land_quick(float(move["landing_lag"]))
			return true
		"pounce":
			velocity.y = minf(velocity.y + 520.0 * _delta, 360.0)
			if on_floor and move_t > 0.03:
				_land_quick(float(move["landing_lag"]))
			return true
		"bunny_stomp":
			velocity.y = 380.0
			if on_floor and move_t > 0.02:
				_land_quick(float(move["landing_lag"]))
			return true
		"burrow":
			if not burrowed:
				return false
			_burrow_t += _delta
			var mx := inp.move.x if absf(inp.move.x) > 0.2 else 0.0
			if mx != 0.0:
				facing = 1 if mx > 0.0 else -1
			velocity.x = mx * 190.0
			velocity.y = 60.0
			if int(_burrow_t * 10.0) != int((_burrow_t - _delta) * 10.0):
				arena.fx.dust(global_position, 1)
			var ahead_ok := true
			if mx != 0.0:
				ahead_ok = arena.stage.has_ground(global_position + Vector2(signf(mx) * 8.0, 0.0))
			if (_burrow_t > 0.15 and not inp.held[InputFrame.HEAVY]) or _burrow_t > 1.3 or not on_floor or not ahead_ok:
				_burrow_pop()
			return true
		"tongue":
			if not is_instance_valid(tongue):
				tongue = null
				_end_active()
				return false
			if (tongue as Tongue).grappling:
				return true
			if not on_floor:
				velocity.y = minf(velocity.y + 260.0 * _delta, 110.0)
				return true
			return false
		"zoomies":
			velocity.x = facing * 360.0
			var edge := on_floor and not arena.stage.has_ground(global_position + Vector2(facing * 9.0, 0.0))
			if move_t > 0.03 and (is_on_wall() or edge):
				facing = -facing
				velocity.x = facing * 360.0
				hit_groups.clear()
				Audio.sfx("bounce", -4.0)
				arena.fx.dust(global_position + Vector2(-facing * 6.0, -4.0), 4)
				Juice.shake(0.1)
			if int(move_t * 14.0) != int((move_t - _delta) * 14.0):
				arena.fx.dust(global_position, 1)
			return false
	return false


func _land_quick(lag: float) -> void:
	phase = Ph.LANDING
	move_t = 0.0
	landing_len = lag
	velocity.x *= 0.3
	arena.fx.dust(global_position, 5)
	visual.squash(Vector2(1.25, 0.78), 0.03, 0.14)
	Audio.sfx("land_heavy", -6.0)


func _burrow_pop() -> void:
	burrowed = false
	move_t = 0.0
	active_len = 0.14
	velocity = Vector2(velocity.x * 0.3, -250.0)
	Audio.sfx("pop_up")
	arena.fx.dust(global_position, 8)
	arena.fx.text_pop(center() + Vector2(0, -16), "POP!", Const.CREAM)
	visual.squash(Vector2(0.75, 1.35), 0.03, 0.16)


func _puff_contacts() -> void:
	var r := hurt_rect().grow(2.0)
	for f in arena.fighters:
		if f == self or not f.hittable_by(slot):
			continue
		var last: float = _puff_bounced.get(f.slot, -10.0)
		if arena.time - last < 0.6:
			continue
		if r.intersects(f.hurt_rect()):
			_puff_bounced[f.slot] = arena.time
			var d := (f.center() - center()).normalized()
			d.y = minf(d.y, -0.4)
			f.receive_hit(slot, 285.0, d.normalized(), 1, false, (f.center() + center()) * 0.5, "trampoline_boing", 0.03)


func _end_puff() -> void:
	puff_t = 0.0
	puff_cool = 5.5
	set_size_mult(base_size)
	if arena != null:
		arena.fx.poof(center())
		arena.fx.feathers(center(), 6)
	Audio.sfx("balloon_pop", -6.0, 0.7)


func _land_slam(life: float, kb: float) -> void:
	arena.spawn_shockwaves(global_position, self, kb, 76.0, life, 1.2)
	Juice.shake(0.45)
	Audio.sfx("stomp")
	arena.fx.dust(global_position, 10)
	visual.squash(Vector2(1.35, 0.7), 0.03, 0.18)
	phase = Ph.LANDING
	move_t = 0.0
	landing_len = float(move["landing_lag"])
	velocity = Vector2.ZERO


func _bonk() -> void:
	_end_attack()
	st = St.HITSTUN
	hitstun = 0.4
	velocity = Vector2(-facing * 120.0, -140.0)
	Audio.sfx("headbutt")
	Juice.shake(0.3)
	arena.fx.text_pop(center() + Vector2(0, -14), "CLONK!", Const.CREAM)
	arena.fx.stars(center() + Vector2(facing * 8, -6))


func _end_active() -> void:
	phase = Ph.RECOVERY
	move_t = 0.0
	armor = false
	var special: String = move["special"]
	if special == "air_dash" or special == "ram_charge" or special == "zoomies":
		velocity.x *= 0.45
	if special == "burrow":
		burrowed = false
	if special == "flip":
		visual.set_spin(0.0)
	if special == "dive" or special == "ground_pound":
		velocity.y = 200.0


func _end_attack() -> void:
	burrowed = false
	st = St.NORMAL
	move = {}
	move_name = ""
	armor = false
	charge_pct = 0.0
	visual.charge_shake = false
	visual.set_spin(0.0)
	Audio.loop_stop("charge%d" % slot)


func hb_rect(h: Dictionary) -> Rect2:
	var pos: Vector2 = h["pos"]
	var size: Vector2 = h["size"]
	var c := global_position + Vector2(pos.x * facing, pos.y) * size_mult
	var s := size * size_mult
	return Rect2(c - s * 0.5, s)


func _kb_dir(h: Dictionary) -> Vector2:
	var a := deg_to_rad(float(h["angle"]))
	var fx := float(facing) * (-1.0 if h["back"] else 1.0)
	return Vector2(cos(a) * fx, -sin(a)).normalized()


func _check_hitboxes() -> void:
	var boxes: Array = move["hitboxes"]
	for h: Dictionary in boxes:
		if move_t < float(h["t0"]) or move_t > float(h["t1"]):
			continue
		var r := hb_rect(h)
		var group := int(h["group"])
		var done: Array = hit_groups.get(group, [])
		var dir := _kb_dir(h)
		var kb := float(h["kb"]) * (1.0 + CHARGE_KB * charge_pct)
		for f in arena.fighters:
			if f == self or f in done or not f.hittable_by(slot):
				continue
			if r.intersects(f.hurt_rect()):
				var pt := (r.get_center() + f.center()) * 0.5
				if f.receive_hit(slot, kb, dir, int(h["rattle"]), bool(move["heavy"]), pt, str(move["hit_sfx"]), float(h["hitstop"])):
					done.append(f)
					_on_hit_landed(f)
					if st != St.ATTACK:
						return
		for p in arena.props:
			if is_instance_valid(p) and not p in done and p.can_be_batted() and r.intersects(p.rect()):
				p.batted(self, dir, kb * def.prop_bat_mult)
				done.append(p)
		for hz in arena.hittables:
			if is_instance_valid(hz) and not hz in done and r.intersects(hz.rect()):
				hz.take_attack(self, dir, kb)
				done.append(hz)
		hit_groups[group] = done


func _on_hit_landed(_target: Fighter) -> void:
	if move.is_empty():
		return
	if move["special"] == "bunny_stomp":
		velocity.y = -330.0
		phase = Ph.RECOVERY
		move_t = 0.0
		arena.fx.text_pop(center() + Vector2(0, -14), "BOING!", Const.CREAM)
		return
	if move["special"] == "goose_dive" or move["special"] == "pounce":
		phase = Ph.RECOVERY
		move_t = 0.0
		velocity = Vector2(-facing * 80.0, -150.0)
		return
	if move["special"] == "ram_charge" or move["special"] == "air_dash":
		phase = Ph.RECOVERY
		move_t = 0.0
		armor = false
		velocity.x = -facing * 70.0
		velocity.y = minf(velocity.y, -60.0)
	visual.squash(Vector2(1.15, 0.9), 0.02, 0.08)


# ================================================================== getting hit

func receive_hit(attacker_slot: int, kb: float, dir: Vector2, rattle_add: int, heavy: bool, point: Vector2, hit_sfx: String = "hit_light", hitstop_override: float = 0.0, kind: StringName = &"attack") -> bool:
	if not hittable_by(attacker_slot):
		return false
	var t: float = arena.time
	var mult: float = (1.05 + RATTLE_KB * rattle) * arena.kb_mult
	var partner := -1
	if attacker_slot >= 0:
		for h in recent_hits:
			var s := int(h["slot"])
			if s >= 0 and s != attacker_slot and s != slot and t - float(h["time"]) < 0.3:
				partner = s
	recent_hits = recent_hits.filter(func(h: Dictionary) -> bool: return t - float(h["time"]) < 1.5)
	recent_hits.append({"slot": attacker_slot, "time": t})
	if partner >= 0:
		mult *= 1.4
		Events.team_slap.emit(partner, attacker_slot, slot)
		Game.stat_add(partner, "team_slaps")
		Game.stat_add(attacker_slot, "team_slaps")
		arena.fx.text_pop(center() + Vector2(0, -20), "TEAM SLAP!", Const.GOLD)
	rattle = minf(rattle + rattle_add * arena.rattle_mult, RATTLE_MAX)
	rattle_idle = 0.0
	if rattle >= RATTLE_MAX - 0.01 and st != St.DIZZY:
		dizzy_pending = true
	if attacker_slot >= 0 and attacker_slot != slot:
		last_attacker = attacker_slot
		last_attacker_time = t
	elif kind == &"hazard":
		last_hazard_time = t
	visual.flash(0.1)
	if armor and kind != &"hazard":
		Juice.hitstop(0.035)
		Juice.shake(0.12)
		Audio.sfx("hit_light", -4.0)
		arena.fx.hit_spark(point, false, Color.WHITE)
		arena.fx.text_pop(center() + Vector2(0, -14), "ARMOR", Color("c8d0ff"))
		return true
	var speed := kb * mult / pow(weight(), 0.65)
	velocity = dir * speed
	if is_on_floor() and velocity.y > -90.0 and dir.y > -0.35:
		velocity.y = minf(velocity.y, -110.0)
	var was_dizzy := st == St.DIZZY
	_cancel_all()
	st = St.HITSTUN
	hitstun = clampf(0.08 + speed * 0.00055, 0.12, 0.5)
	launched = speed > 330.0
	if was_dizzy:
		dizzy_t = 0.0
	var stop := hitstop_override
	if stop <= 0.0:
		stop = clampf(0.045 + speed * 0.00009, 0.06, 0.13) if heavy else 0.035
	Juice.hitstop(stop)
	Juice.shake(clampf(speed / 950.0, 0.25, 0.65) if heavy else 0.12)
	Controls.rumble(device, 0.35, clampf(speed / 800.0, 0.2, 1.0) if heavy else 0.0, 0.2 if heavy else 0.08)
	if attacker_slot >= 0:
		var atk := arena.fighter_for_slot(attacker_slot)
		if atk != null:
			Controls.rumble(atk.device, 0.25, 0.0, 0.06)
	arena.fx.hit_spark(point, heavy, Game.slot_color(attacker_slot) if attacker_slot >= 0 else Color.WHITE)
	Audio.sfx(hit_sfx, -2.0 if heavy else -4.0)
	if heavy:
		if hit_sfx != "hit_heavy":
			Audio.sfx("hit_heavy", -8.0)
		arena.fx.impact_word(point, speed)
	if launched:
		Audio.sfx("launch", -7.0)
		Game.stat_add(slot, "launched")
		if speed > 520.0:
			visual.knock_hat(velocity)
	visual.squash(Vector2(1.3, 0.72), 0.04, 0.14)
	visual.set_spin((16.0 if speed > 480.0 else 0.0) * signf(dir.x if dir.x != 0.0 else 1.0))
	Events.fighter_hit.emit(self, attacker_slot, {"speed": speed, "heavy": heavy, "kind": kind, "partner": partner})
	if attacker_slot >= 0:
		Game.stat_add(attacker_slot, "hits")
		if heavy:
			Game.stat_add(attacker_slot, "heavy_hits")
		if Game.stats.size() > attacker_slot and speed > float(Game.stats[attacker_slot].get("biggest_hit", 0.0)):
			Game.stats[attacker_slot]["biggest_hit"] = speed
	return true


func _cancel_all() -> void:
	if held_prop != null:
		if is_instance_valid(held_prop):
			held_prop.drop(self)
		held_prop = null
	if held_fighter != null:
		if is_instance_valid(held_fighter):
			held_fighter.release_from_hold(false)
		held_fighter = null
	grab_charging = false
	grab_charge = 0.0
	if st == St.ATTACK:
		_end_attack()
	burrowed = false
	if is_instance_valid(tongue):
		tongue.queue_free()
	tongue = null
	fast_falling = false
	wall_dir = 0


# ================================================================== KO / respawn

func ko() -> void:
	_cancel_all()
	if holder != null and is_instance_valid(holder):
		holder.held_fighter = null
	holder = null
	st = St.KO
	visible = false
	velocity = Vector2.ZERO
	launched = false
	slimed_t = 0.0
	confused_t = 0.0
	if puff_t > 0.0:
		puff_t = 0.0
		set_size_mult(base_size)
	in_water = false
	rattle = 0.0
	dizzy_pending = false
	_shape.set_deferred("disabled", true)
	Audio.loop_stop("charge%d" % slot)


func respawn(at: Vector2) -> void:
	global_position = at
	velocity = Vector2.ZERO
	st = St.SPAWN
	spawn_t = 0.0
	visible = true
	rattle = 0.0
	dizzy_pending = false
	dizzy_t = 0.0
	invuln = SPAWN_INVULN
	facing = 1 if at.x < Const.VIEW.x * 0.5 else -1
	air_jumps_left = def.air_jumps
	last_attacker = -1
	_shape.set_deferred("disabled", false)
	set_collision_mask_value(2, true)
	drop_timer = 0.0
	visual.set_spin(0.0)
	Events.fighter_respawned.emit(slot)


# ================================================================== after move

func _post_move(_delta: float) -> void:
	var on_floor := is_on_floor()
	floor_is_platform = false
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		var n := c.get_normal()
		var col := c.get_collider()
		if n.y < -0.7 and col is CollisionObject2D:
			if (col as CollisionObject2D).collision_layer & Const.LAYER_PLATFORM:
				floor_is_platform = true
		if (st == St.HITSTUN or st == St.THROWN) and launched:
			var into := _pre_vel.dot(n)
			if into < -260.0:
				velocity = _pre_vel - 2.0 * into * n
				velocity *= 0.5
				Audio.sfx("bounce", -4.0)
				arena.fx.dust(global_position - n * 4.0, 4)
				Juice.shake(0.15)
	var was_water := in_water
	in_water = arena.stage.in_water(center())
	if in_water and not was_water:
		Audio.sfx("splash", -3.0)
		arena.fx.splash(Vector2(global_position.x, arena.stage.water_surface_y()), Color("9fd8ff"), 8)
		velocity.y *= 0.3
		fast_falling = false
	if on_floor:
		surface = arena.stage.surface_at(global_position)
		_air_time = 0.0
		var bounce: float = arena.stage.bounce_at(global_position)
		if bounce > 0.0 and not burrowed:
			velocity.y = -bounce
			Audio.sfx("trampoline_boing", -3.0)
			visual.squash(Vector2(1.3, 0.7), 0.03, 0.2)
			arena.stage.on_bounced(global_position)
			air_jumps_left = def.air_jumps
			fast_falling = false
	else:
		_air_time += _delta
	if on_floor and not was_on_floor:
		var impact := _pre_vel.y
		fast_falling = false
		if impact > 280.0:
			Audio.sfx("land_heavy", -4.0)
			arena.fx.dust(global_position, 5)
			visual.squash(Vector2(1.3, 0.72), 0.03, 0.14)
		elif impact > 60.0:
			Audio.sfx("land", -8.0)
			arena.fx.dust(global_position, 2)
			visual.squash(Vector2(1.18, 0.84), 0.03, 0.1)
		if st == St.NORMAL and dizzy_pending:
			_become_dizzy()
		if surface == &"mud":
			Audio.sfx("mud_squelch", -6.0)
	was_on_floor = on_floor
