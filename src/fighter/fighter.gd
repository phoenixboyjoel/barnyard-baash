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
## Sheep lullaby: an asleep animal is DIZZY with this flag; the next hit wakes it harder.
var asleep := false
var sleep_immune := 0.0
var _snore_t := 0.0
## Sheep wool cloud: floaty slow fall.
var float_t := 0.0
## Skunk clouds: slower, coughing, rattle creeps up.
var stinky_t := 0.0
var _cough_t := 0.0
## Possum: lying there. Touch her and find out.
var playing_dead := false
var _sniff_t := 0.0
var surprise_t := 0.0
## Shared cooldown for the new animals' heavies.
var ability_cool := 0.0
## Donkey: hooves planted, soaking hits for the buck.
var planted := false
var _absorbed := 0
var _still_t := 0.0
## Hedgehog: rolled into a ball.
var balled := false
var _roll_speed := 0.0
var _hop_cool := 0.0
## Dog: props this dog dug up and the charge of the current dig.
var dug: Array = []
var _dig_charge := 0.0
## Fox: mid-slip, untouchable; which side of her each animal started on.
var slipping := false
var _slip_side: Dictionary = {}
## Held by a Barnyard Happening (the farmer's hand): physics and input are off.
var event_lock := false
## Lobby panels: the animal keeps falling and can be bonked, but ignores its controller.
var input_lock := false
## Stuffed in the farmer's sack: hidden until the knockout.
var bagged := false
## Won KING OF THE HAY: wears the crown and is a little harder to launch.
var crowned := false
## Chicken Curse: the real animal while polymorphed.
var _orig_def: AnimalDef = null
var _orig_skin := 0
## ROUNDS-style perk cards this animal holds for the match (see Perks).
var perks: Array = []
var perk_power := 1.0
var perk_weight := 1.0
var perk_speed := 1.0
var perk_jump := 1.0
var perk_air := 0
var perk_throw := 1.0
var perk_catch := 1.0
var perk_rattle := 1.0
var perk_glide := false
var perk_hardhat := false
var perk_gassy := false
var perk_thorns := false
var perk_eggs := false
var perk_unbothered := false
var perk_quake := false
var _hat_ready := true
var _gas_cd := 0.0
var _thorn_cd := 0.0
var _egg_t := 6.0
var _quake_cd := 0.0
var _laid: Array = []
var perk_fragile := 1.0
var perk_jetpack := false
var perk_magnet := false
var perk_last_laugh := false
var perk_lucky := false
var perk_bulldozer := false
var _jet_fuel := 0.7
var _shoved: Dictionary = {}
## Hit by a cream pie: splat on the face (and confused).
var pied_t := 0.0

const DIG_COMMON := {&"cream_pie": 2, &"egg": 3, &"horseshoe": 3, &"rubber_chicken": 3, &"banana_peel": 2, &"pumpkin": 2, &"watermelon": 2, &"pitchfork": 1, &"balloon": 1, &"beehive": 1, &"rake": 2}
const DIG_RARE := {&"bowling_ball": 3, &"firework": 3, &"air_horn": 2, &"hot_egg": 2, &"pitchfork": 1, &"beehive": 1, &"slingshot": 2, &"corn_cannon": 2, &"lasso": 2}

var visual: FighterVisual
## Online mirror: a puppet only shows what the host's fighter looks like.
var puppet := false
var net_floor := true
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
	air_jumps_left = max_air_jumps()


## Apply the match's perk cards. Called once when the fighter is spawned for a round.
func apply_perks(list: Array) -> void:
	perks = list.duplicate()
	for id: StringName in perks:
		match id:
			&"big_bones":
				base_size *= 1.2
				perk_weight *= 1.25
			&"shrimpy":
				base_size *= 0.82
				perk_speed *= 1.12
				perk_weight *= 0.92
			&"springy":
				perk_jump *= 1.15
				perk_air += 1
			&"beefcake":
				perk_power *= 1.2
			&"hard_hat":
				perk_hardhat = true
			&"glider":
				perk_glide = true
			&"quarterback":
				perk_throw *= 1.35
				perk_catch *= 2.0
			&"gassy":
				perk_gassy = true
			&"porcupine":
				perk_thorns = true
			&"chill_pill":
				perk_rattle *= 0.5
			&"egg_layer":
				perk_eggs = true
			&"speed_demon":
				perk_speed *= 1.2
			&"unbothered":
				perk_unbothered = true
			&"heavy_lander":
				perk_quake = true
			&"glass_cannon":
				perk_power *= 1.4
				perk_fragile *= 1.3
			&"jetpack":
				perk_jetpack = true
			&"magnet":
				perk_magnet = true
			&"last_laugh":
				perk_last_laugh = true
			&"lucky_clover":
				perk_lucky = true
			&"bulldozer":
				perk_bulldozer = true
	set_size_mult(base_size)
	air_jumps_left = max_air_jumps()


func max_air_jumps() -> int:
	return def.air_jumps + perk_air


## Chicken Curse and friends: become another animal until unpolymorph().
func polymorph(animal: StringName) -> void:
	if _orig_def == null:
		_orig_def = def
		_orig_skin = skin
	_cancel_all()
	if puff_t > 0.0:
		puff_t = 0.0
	def = Animals.get_def(animal)
	skin = 0
	_rebuild_body()


func unpolymorph() -> void:
	if _orig_def == null:
		return
	_cancel_all()
	if puff_t > 0.0:
		puff_t = 0.0
	def = _orig_def
	skin = _orig_skin
	_orig_def = null
	_rebuild_body()


func _rebuild_body() -> void:
	set_size_mult(base_size)
	air_jumps_left = max_air_jumps()
	var was_lost := visual.hat_lost
	visual.queue_free()
	visual = FighterVisual.new()
	add_child(visual)
	visual.setup(self)
	visual.hat_lost = was_lost


func set_size_mult(m: float) -> void:
	size_mult = m
	if _shape != null:
		var r := _shape.shape as RectangleShape2D
		r.size = def.body_size * m
		_shape.position = Vector2(0.0, -def.body_size.y * m * 0.5)
	if visual != null:
		visual.scale = Vector2.ONE * m


## is_on_floor() that also works on an online mirror's puppets.
func on_floor() -> bool:
	return net_floor if puppet else is_on_floor()


# ------------------------------------------------------------------ online mirror

## Host: how this fighter looks right now (Net snapshot). Index 0 is the
## position (blended between snapshots on the client).
func net_pack() -> PackedByteArray:
	var v := visual
	var b := StreamPeerBuffer.new()
	b.put_float(global_position.x)
	b.put_float(global_position.y)
	b.put_8(facing)
	b.put_u8(st)
	b.put_u8(phase)
	b.put_u8(clampi(stocks, 0, 255))
	var flags := 0
	var bits := [v.visible, is_on_floor(), confused_t > 0.0, pied_t > 0.0, stinky_t > 0.0, slimed_t > 0.0, burrowed,
		asleep, dizzy_pending, held_prop != null or held_fighter != null, grab_charging, eliminated, v.hat_lost,
		v.net_flash_white, v.has_sheet]
	for i in bits.size():
		if bits[i]:
			flags |= 1 << i
	b.put_u16(flags)
	b.put_half(v.scale.x)
	b.put_half(v.scale.y)
	b.put_u8(int(clampf(v.modulate.a, 0.0, 1.0) * 255.0))
	b.put_8(int(v.body.position.x))
	b.put_8(int(v.body.position.y))
	b.put_half(v.body.scale.x)
	b.put_half(v.body.scale.y)
	b.put_half(v.pivot.rotation)
	b.put_half(rattle)
	b.put_u8(int(clampf(grab_charge / GRAB_CHARGE_MAX, 0.0, 1.0) * 255.0))
	b.put_half(velocity.x)
	b.put_half(velocity.y)
	b.put_utf8_string(move_name)
	if v.has_sheet:
		b.put_utf8_string(str(v.sprite.animation))
		b.put_u8(v.sprite.frame)
		# tints go above 1.0 (slime brightens green), so no 8-bit packing
		var mod := v.sprite.modulate
		b.put_half(mod.r)
		b.put_half(mod.g)
		b.put_half(mod.b)
		b.put_u8(int(clampf(v.net_flash, 0.0, 1.0) * 255.0))
	return b.data_array


## Client: become the host's fighter as of snapshot a, blended toward b by k.
func net_apply(a: PackedByteArray, b: PackedByteArray, k: float) -> void:
	var r := StreamPeerBuffer.new()
	r.data_array = a
	var pos := Vector2(r.get_float(), r.get_float())
	if b.size() >= 8:
		var rb := StreamPeerBuffer.new()
		rb.data_array = b
		var nxt := Vector2(rb.get_float(), rb.get_float())
		# a respawn or a shuffle swap jumps, it doesn't slide
		pos = pos.lerp(nxt, k) if pos.distance_to(nxt) < 40.0 else (nxt if k > 0.5 else pos)
	global_position = pos
	facing = r.get_8()
	st = r.get_u8()
	phase = r.get_u8()
	stocks = r.get_u8()
	var flags := r.get_u16()
	var v := visual
	v.visible = flags & 1 != 0
	net_floor = flags & 2 != 0
	confused_t = 1.0 if flags & 4 else 0.0
	pied_t = 1.0 if flags & 8 else 0.0
	stinky_t = 1.0 if flags & 16 else 0.0
	slimed_t = 1.0 if flags & 32 else 0.0
	burrowed = flags & 64 != 0
	asleep = flags & 128 != 0
	dizzy_pending = flags & 256 != 0
	v.net_carrying = flags & 512 != 0
	grab_charging = flags & 1024 != 0
	eliminated = flags & 2048 != 0
	v.hat_lost = flags & 4096 != 0
	var white := flags & 8192 != 0
	var sheet := flags & 16384 != 0
	v.scale = Vector2(r.get_half(), r.get_half())
	# round rules and perks change size; things drawn at body height need it
	size_mult = absf(v.scale.y)
	v.modulate.a = r.get_u8() / 255.0
	v.body.position = Vector2(r.get_8(), r.get_8())
	v.body.scale = Vector2(r.get_half(), r.get_half())
	v.pivot.rotation = r.get_half()
	rattle = r.get_half()
	grab_charge = r.get_u8() / 255.0 * GRAB_CHARGE_MAX
	velocity = Vector2(r.get_half(), r.get_half())
	var mn := r.get_utf8_string()
	if move_name != mn:
		move_name = mn
		move = def.moves.get(move_name, {})
	# overlays (dizzy stars, zzz, stink) animate on the visual's own clock
	v._time = Time.get_ticks_msec() / 1000.0
	if sheet and v.has_sheet:
		var anim := StringName(r.get_utf8_string())
		var fr := r.get_u8()
		var mod := Color(r.get_half(), r.get_half(), r.get_half())
		v.net_show(anim, fr, mod, r.get_u8() / 255.0, white)
	v.queue_redraw()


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
	var w: float = def.weight * arena.weight_mult * (0.85 + 0.15 * size_mult) * perk_weight
	if puff_t > 0.0:
		w *= 1.25
	return w


func is_alive() -> bool:
	return st != St.KO and not eliminated


func hittable_by(attacker_slot: int) -> bool:
	if st == St.KO or st == St.HELD or st == St.SPAWN or invuln > 0.0 or burrowed or event_lock or slipping:
		return false
	if attacker_slot >= 0 and attacker_slot != slot and Game.same_team(attacker_slot, slot):
		return false
	return true


# ================================================================== tick

func _physics_process(delta: float) -> void:
	if puppet or arena == null or st == St.KO:
		return
	if event_lock:
		visual.tick(delta)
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
	if perk_bulldozer and st == St.NORMAL and is_on_floor() and absf(velocity.x) > 90.0:
		_bulldoze()
	if st == St.HELD or st == St.SPAWN or st == St.KO:
		visual.tick(delta)
		return
	var ext: Vector2 = arena.stage.external_force(self) + arena.event_force(self)
	if ext != Vector2.ZERO:
		velocity += ext * delta
	_pre_vel = velocity
	move_and_slide()
	_post_move(delta)
	visual.tick(delta)


func _read_input(delta: float) -> void:
	if not arena.fighting or input_lock:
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
	if confused_t > 0.0 and not perk_unbothered:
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
	sleep_immune = maxf(0.0, sleep_immune - delta)
	ability_cool = maxf(0.0, ability_cool - delta)
	_gas_cd = maxf(0.0, _gas_cd - delta)
	pied_t = maxf(0.0, pied_t - delta)
	if perk_magnet and st != St.KO:
		for p in arena.props:
			if is_instance_valid(p) and p.pst == Prop.PSt.FREE:
				var d := center() - p.global_position
				if d.length() < 130.0 and d.length() > 6.0:
					p.apply_central_force(d.normalized() * 260.0 * p.mass)
	_thorn_cd = maxf(0.0, _thorn_cd - delta)
	_quake_cd = maxf(0.0, _quake_cd - delta)
	if perk_unbothered:
		slimed_t = 0.0
		confused_t = 0.0
		stinky_t = 0.0
	if perk_eggs and st == St.NORMAL and arena.fighting:
		_egg_t -= delta
		if _egg_t <= 0.0:
			_egg_t = 7.0
			_lay_egg()
	surprise_t = maxf(0.0, surprise_t - delta)
	_hop_cool = maxf(0.0, _hop_cool - delta)
	if float_t > 0.0:
		float_t -= delta
	if stinky_t > 0.0:
		stinky_t -= delta
		rattle = minf(rattle + 0.9 * delta * arena.rattle_mult, RATTLE_MAX)
		rattle_idle = 0.0
		if rattle >= RATTLE_MAX - 0.01 and st != St.DIZZY:
			dizzy_pending = true
		_cough_t -= delta
		if _cough_t <= 0.0:
			_cough_t = randf_range(0.9, 1.6)
			Audio.sfx("cough", -9.0, randf_range(0.9, 1.25))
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
		air_jumps_left = max_air_jumps()
		if inp.pressed[InputFrame.JUMP]:
			jump_buf = JUMP_BUFFER


func _tick_normal(delta: float) -> void:
	var on_floor := is_on_floor()
	if def.stubborn:
		if on_floor and absf(inp.move.x) < 0.2 and absf(velocity.x) < 10.0:
			_still_t += delta
		else:
			_still_t = 0.0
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
		air_jumps_left = max_air_jumps()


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
	speed *= speed_bonus * perk_speed
	if stinky_t > 0.0:
		speed *= 0.7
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
		velocity.x = move_toward(velocity.x, 0.0, fric * (0.45 if perk_bulldozer else 1.0) * delta)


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
	elif (def.glide or perk_glide) and st == St.NORMAL and inp.held[InputFrame.JUMP] and velocity.y > 0.0:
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
	if perk_jetpack and st == St.NORMAL and not is_on_floor() and inp.held[InputFrame.JUMP] and velocity.y > -40.0 and _jet_fuel > 0.0 and not in_water:
		_jet_fuel -= delta
		velocity.y = move_toward(velocity.y, -110.0, 2400.0 * delta)
		if int(_jet_fuel * 30.0) % 2 == 0:
			arena.fx.puff_ring(global_position, Color(1.0, 0.7, 0.3, 0.8), false)
	if float_t > 0.0 and st == St.NORMAL:
		velocity.y -= g * 0.86 * delta
		max_fall = 36.0
	velocity.y = minf(velocity.y, max_fall)


func _jump_logic(delta: float, on_floor: bool) -> void:
	if in_water:
		air_jumps_left = max_air_jumps()
		if inp.pressed[InputFrame.JUMP]:
			velocity.y = -250.0 if def.swimmer else -205.0
			Audio.sfx("swim", -6.0)
			arena.fx.splash(global_position, Color("9fd8ff"), 3)
			jump_buf = 0.0
		return
	if on_floor:
		coyote = COYOTE
		_jet_fuel = 0.7
		air_jumps_left = max_air_jumps()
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
	velocity.y = v * perk_jump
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
			if f.def.spiky:
				_pricked_by(f)
				return true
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
	if f.asleep:
		f.asleep = false
		f.sleep_immune = 3.0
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
	if held_prop != null and held_prop.kind == &"leaf_blower" and inp.held[InputFrame.LIGHT] and held_prop.usable():
		held_prop.use_hold(self, delta)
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
	var spd := lerpf(THROW_MIN, THROW_MAX, clampf(charge, 0.0, 1.0)) * def.throw_mult * perk_throw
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
	return arena.time - grab_press_time < def.catch_window * perk_catch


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
	if asleep:
		_snore_t -= delta
		if _snore_t <= 0.0:
			_snore_t = 1.5
			Audio.sfx("snore", -10.0, randf_range(0.9, 1.15))
	if dizzy_t <= 0.0:
		st = St.NORMAL
		if asleep:
			_wake(false)
		else:
			rattle = 0.0


## Put to sleep by a lullaby. Sleeping animals are grabbable like dizzy ones.
func fall_asleep(dur: float, by_slot: int) -> bool:
	if st == St.KO or st == St.HELD or st == St.SPAWN or st == St.THROWN or invuln > 0.0 or burrowed or playing_dead or sleep_immune > 0.0:
		return false
	if perk_unbothered:
		arena.fx.text_pop(center() + Vector2(0, -16), "NAH.", Const.CREAM)
		return false
	_cancel_all()
	st = St.DIZZY
	asleep = true
	dizzy_t = dur
	dizzy_pending = false
	_snore_t = 0.5
	velocity.x *= 0.3
	if by_slot >= 0 and by_slot != slot:
		last_attacker = by_slot
		last_attacker_time = arena.time
	arena.fx.text_pop(center() + Vector2(0, -16), "ZZZ...", Color("b8c8ff"))
	Events.fighter_slept.emit(by_slot, slot)
	return true


func _wake(rude: bool) -> void:
	asleep = false
	sleep_immune = 3.0
	Audio.sfx("wake_up", -4.0 if rude else -8.0)
	if rude:
		arena.fx.text_pop(center() + Vector2(0, -22), "RUDE AWAKENING!", Color("ff8ab0"), true)
	else:
		arena.fx.text_pop(center() + Vector2(0, -16), "HUH?!", Const.CREAM)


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
	if (m["special"] == "air_dash" or m["special"] == "wool_cloud" or m["special"] == "fart_jet" or m["special"] == "slip_air") and air_special_used:
		return
	if m["special"] in ["lullaby", "stink_bomb", "play_dead", "dig", "stubborn", "slip"] and ability_cool > 0.0:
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
	if m["special"] == "air_dash" or m["special"] == "wool_cloud" or m["special"] == "fart_jet" or m["special"] == "slip_air":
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
	elif phase != Ph.ACTIVE or not (special in ["ram_charge", "zoomies", "burrow", "spin_ball", "slip"]):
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
	if m["air"] and on_floor and phase != Ph.LANDING and not (special in ["dive", "ground_pound", "egg_bomb", "goose_dive", "bunny_stomp", "pounce", "tongue", "dead_drop", "fetch_dive", "spike_bomb", "slip_air"]):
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
		if def.heavy_word != "" and not (special in ["honk", "puff", "lullaby", "stink_bomb", "play_dead", "dig", "stubborn"]):
			arena.fx.text_pop(center() + Vector2(facing * 10.0, -20.0), def.heavy_word, Color.WHITE)
	var lunge: Vector2 = m["lunge"]
	if lunge != Vector2.ZERO:
		velocity.x = facing * lunge.x * (1.0 + 0.3 * charge_pct)
	armor = bool(m["armor"])
	if special != "" and Game.autotest.has("autotest"):
		var sl: Dictionary = arena.special_log.get(slot, {})
		sl[special] = int(sl.get(special, 0)) + 1
		arena.special_log[slot] = sl
	match special:
		"stomp":
			var life := 0.2 + 0.28 * charge_pct
			var kb := 300.0 * (1.0 + CHARGE_KB * charge_pct)
			arena.spawn_shockwaves(global_position, self, kb, 78.0, life, 1.0 + charge_pct * 0.5)
			Juice.shake(0.3 + 0.2 * charge_pct, Vector2.DOWN)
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
			Juice.shake(0.2 + 0.15 * charge_pct, Vector2(facing, 0.0))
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
		"lullaby":
			_lullaby()
		"wool_cloud":
			float_t = 1.6
			velocity.y = minf(velocity.y, -60.0)
			arena.fx.poof(center())
		"stink_bomb":
			arena.spawn_stink(self, global_position + Vector2(facing * 20.0, -10.0), 30.0 + 16.0 * charge_pct, 4.0 + 1.5 * charge_pct)
			ability_cool = 3.0
			arena.fx.text_pop(center() + Vector2(facing * 16.0, -20.0), "PEE-YEW!", Color("b8f07a"), true)
		"fart_jet":
			velocity = Vector2(facing * 150.0, -400.0)
			arena.spawn_stink(self, global_position + Vector2(-facing * 4.0, 2.0), 18.0, 1.6)
			arena.fx.text_pop(center() + Vector2(0, 12), "PFFT!", Color("b8f07a"))
		"play_dead":
			playing_dead = true
			_sniff_t = 0.0
			active_len = 99.0
			velocity.x *= 0.3
			arena.fx.text_pop(center() + Vector2(0, -16), "X_X", Const.CREAM)
		"dead_drop":
			velocity = Vector2(velocity.x * 0.3, 480.0)
		"dig":
			active_len = 0.4 + 0.3 * charge_pct
			_dig_charge = charge_pct
		"fetch_dive":
			velocity = Vector2(facing * 260.0, 240.0)
		"stubborn":
			planted = true
			armor = true
			_absorbed = 0
			active_len = 99.0
			velocity.x = 0.0
			arena.fx.text_pop(center() + Vector2(0, -18), "NOPE.", Const.CREAM, true)
		"spin_ball":
			balled = true
			active_len = 1.6
			_roll_speed = 340.0
			velocity.x = facing * _roll_speed
		"spike_bomb":
			balled = true
			velocity = Vector2(velocity.x * 0.4, 420.0)
		"slip", "slip_air":
			slipping = true
			_slip_side.clear()
			for o in arena.fighters:
				if o != self and o.hittable_by(slot):
					var side := signf(o.global_position.x - global_position.x)
					_slip_side[o.slot] = side if side != 0.0 else float(facing)
			active_len = float(m["dash_time"]) + float(m["dash_charge"]) * charge_pct
			velocity.x = facing * float(m["dash_speed"])
			if special == "slip_air":
				velocity.y = -10.0
			arena.fx.dust(global_position, 3)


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
		"play_dead":
			velocity.x = move_toward(velocity.x, 0.0, def.ground_friction * _delta)
			rattle = maxf(0.0, rattle - 1.2 * _delta)
			var near: Fighter = null
			var r := hurt_rect().grow(5.0)
			for o in arena.fighters:
				if o != self and o.hittable_by(slot) and r.intersects(o.hurt_rect()):
					near = o
			if near != null:
				_sniff_t += _delta
				if _sniff_t > 0.45:
					_surprise(near)
					return false
			else:
				_sniff_t = 0.0
			if (move_t > 0.4 and not inp.held[InputFrame.HEAVY]) or move_t > 2.2:
				_get_up()
			return false
		"dead_drop":
			velocity.y = 480.0
			if on_floor and move_t > 0.02:
				_land_quick(float(move["landing_lag"]))
				arena.fx.text_pop(center() + Vector2(0, -14), "BONK!", Const.CREAM)
			return true
		"dig":
			if int(move_t * 20.0) != int((move_t - _delta) * 20.0):
				arena.fx.dirt(global_position + Vector2(-facing * 6.0, -2.0), -facing)
			return false
		"fetch_dive":
			velocity = Vector2(facing * 260.0, 240.0)
			if held_prop == null:
				var reach := hurt_rect().grow(6.0)
				for p in arena.props:
					if is_instance_valid(p) and (p.can_pickup() or p.pst == Prop.PSt.THROWN) and reach.intersects(p.rect()):
						p.pick_up(self)
						held_prop = p
						Audio.sfx("catch")
						arena.fx.text_pop(center() + Vector2(0, -16), "FETCH!", Const.GOLD, true)
						phase = Ph.RECOVERY
						move_t = 0.0
						velocity = Vector2(facing * 80.0, -160.0)
						return true
			if on_floor and move_t > 0.02:
				_land_quick(float(move["landing_lag"]))
			return true
		"stubborn":
			velocity.x = 0.0
			if (move_t > 0.3 and not inp.held[InputFrame.HEAVY]) or move_t > 1.3:
				_buck()
			return false
		"spin_ball":
			# rolls while HEAVY is held (at least 0.25 s); let go to uncurl
			if move_t > 0.25 and not inp.held[InputFrame.HEAVY]:
				_end_active()
				return false
			velocity.x = facing * _roll_speed
			if move_t > 0.03 and is_on_wall():
				facing = -facing
				velocity.x = facing * _roll_speed
				hit_groups.clear()
				Audio.sfx("bounce", -4.0)
				arena.fx.dust(global_position + Vector2(-facing * 6.0, -4.0), 4)
				Juice.shake(0.12)
			if on_floor and inp.pressed[InputFrame.JUMP] and _hop_cool <= 0.0:
				velocity.y = -250.0
				_hop_cool = 0.25
				Audio.sfx("jump", -6.0)
			if on_floor and int(move_t * 14.0) != int((move_t - _delta) * 14.0):
				arena.fx.dust(global_position, 1)
			return false
		"spike_bomb":
			velocity.y = 420.0
			if on_floor and move_t > 0.02:
				_land_quick(float(move["landing_lag"]))
				velocity.y = -230.0
				Audio.sfx("spike_poke", -6.0)
			return true
		"slip", "slip_air":
			var air := special == "slip_air"
			velocity.x = facing * float(move["dash_speed"])
			if air:
				velocity.y = -10.0
			if on_floor and int(move_t * 24.0) != int((move_t - _delta) * 24.0):
				arena.fx.dust(global_position, 1)
			var passed := _slip_passed()
			var edge := on_floor and not arena.stage.has_ground(global_position + Vector2(facing * 9.0, 0.0))
			if passed != null or (move_t > 0.03 and is_on_wall()) or edge or move_t >= active_len:
				_slip_kick(passed)
			return air and phase == Ph.ACTIVE
	return false


## Fox: an animal that started ahead of her and is now a few px behind her,
## at her height, has just been slipped through.
func _slip_passed() -> Fighter:
	var r := hurt_rect()
	for o in arena.fighters:
		if o == self or not o.hittable_by(slot) or not _slip_side.has(o.slot):
			continue
		if float(_slip_side[o.slot]) != float(facing):
			continue
		if (o.global_position.x - global_position.x) * facing > -6.0:
			continue
		var orr := o.hurt_rect()
		if orr.position.y > r.end.y + 4.0 or orr.end.y < r.position.y - 4.0:
			continue
		return o
	return null


## Fox: the back kick that ends a slip, hitting whatever is right behind her.
## An animal that faces away from her takes a SNEAK ATTACK.
func _slip_kick(passed: Fighter) -> void:
	var m := move
	slipping = false
	phase = Ph.RECOVERY
	move_t = 0.0
	var back := -facing
	var a := deg_to_rad(float(m["kick_angle"]))
	var dir := Vector2(cos(a) * back, -sin(a))
	var kb := float(m["kick_kb"]) * (1.0 + CHARGE_KB * charge_pct) * perk_power
	var r := Rect2(global_position + Vector2(back * 13.0 - 12.0, -17.0), Vector2(24.0, 18.0))
	velocity.x = facing * 70.0
	if m["special"] == "slip_air":
		velocity.y = -60.0
	var landed := 0
	for o in arena.fighters:
		if o == self or not o.hittable_by(slot) or not r.intersects(o.hurt_rect()):
			continue
		var sneak := o.facing == back and o.st != St.DIZZY
		var k := kb * (float(m["sneak_mult"]) if sneak else 1.0)
		if o.receive_hit(slot, k, dir, 2, true, (r.get_center() + o.center()) * 0.5, str(m["hit_sfx"])):
			landed += 1
			if sneak:
				arena.fx.text_pop(o.center() + Vector2(0, -22), "SNEAK ATTACK!", Const.GOLD, true)
			if sneak or o == passed:
				Events.fox_sneak.emit(slot, o.slot)
				arena.note_special(slot, &"sneak_kick")
	for p in arena.props:
		if is_instance_valid(p) and p.can_be_batted() and r.intersects(p.rect()):
			p.batted(self, dir, kb * def.prop_bat_mult)
	for hz in arena.hittables:
		if is_instance_valid(hz) and r.intersects(hz.rect()):
			hz.take_attack(self, dir, kb)
	if landed == 0:
		Audio.sfx("swing_light", -6.0)
	arena.fx.dust(global_position + Vector2(back * 8.0, 0.0), 4)
	visual.squash(Vector2(1.15, 0.9), 0.03, 0.12)
	ability_cool = 0.6


## Raccoon: the snatched prop ends up in his paws (or drops, if he was knocked
## out of the swipe in the meantime).
func _snatched(loot: Prop, victim: Fighter) -> void:
	if not is_instance_valid(loot):
		return
	if st != St.ATTACK or held_prop != null:
		loot.drop(self)
		return
	loot.pick_up(self)
	held_prop = loot
	Audio.sfx("steal")
	arena.fx.text_pop(center() + Vector2(0, -20), "MINE!", Const.GOLD, true)
	Events.raccoon_snatch.emit(slot, victim.slot if victim != null else -1)
	arena.note_special(slot, &"snatched" if victim != null else &"snatched_junk")


func _snatchable(p: Prop) -> bool:
	if p.kind == &"barn_ball" or p.tongue_hold:
		return false
	return p.can_pickup() or (p.pst == Prop.PSt.THROWN and p.thrower != self)


func _lullaby() -> void:
	var rad := 64.0 + 26.0 * charge_pct
	var dur := 1.5 + 0.9 * charge_pct
	arena.fx.sleep_wave(center(), rad)
	ability_cool = 3.0
	for o in arena.fighters:
		if o == self or not o.hittable_by(slot):
			continue
		if o.center().distance_to(center()) <= rad + o.body_w() * 0.5:
			o.fall_asleep(dur, slot)


func _surprise(atk: Fighter) -> void:
	playing_dead = false
	ability_cool = 2.5
	surprise_t = 0.45
	var dirx := signf(atk.center().x - center().x)
	if dirx == 0.0:
		dirx = float(facing)
	facing = int(dirx)
	if st == St.ATTACK:
		_end_attack()
	velocity = Vector2(dirx * 60.0, -180.0)
	invuln = maxf(invuln, 0.3)
	Audio.sfx("surprise", -2.0)
	arena.fx.text_pop(center() + Vector2(0, -24), "SURPRISE!", Const.GOLD, true)
	Juice.shake(0.35)
	visual.squash(Vector2(0.75, 1.35), 0.03, 0.16)
	atk.receive_hit(slot, 460.0, Vector2(dirx, -0.9).normalized(), 2, true, atk.center(), "hit_heavy", 0.1)
	Events.possum_surprise.emit(slot, atk.slot)


func _get_up() -> void:
	playing_dead = false
	ability_cool = 1.5
	_end_active()
	arena.fx.text_pop(center() + Vector2(0, -16), "I'M OKAY!", Const.CREAM)


func _dig_up() -> void:
	if arena.mode != null and not arena.mode.allow_props():
		arena.fx.text_pop(center() + Vector2(0, -16), "NOTHING!", Const.CREAM)
		return
	dug = dug.filter(func(p: Variant) -> bool: return is_instance_valid(p))
	ability_cool = 1.2
	if dug.size() >= 2:
		arena.fx.text_pop(center() + Vector2(0, -16), "...A ROCK.", Const.CREAM)
		return
	var table: Dictionary = DIG_RARE if _dig_charge >= 0.6 else DIG_COMMON
	var total := 0
	for k: StringName in table:
		total += int(table[k])
	var roll := arena.rng.randi() % total
	var kind: StringName = &"egg"
	for k: StringName in table:
		roll -= int(table[k])
		if roll < 0:
			kind = k
			break
	var p := arena.spawn_prop(kind, global_position + Vector2(facing * 10.0, -10.0))
	dug.append(p)
	if held_prop == null and held_fighter == null:
		# fetch! it comes up in the dog's mouth, ready to throw
		p.pick_up(self)
		held_prop = p
	else:
		p.linear_velocity = Vector2(facing * 50.0, -280.0)
	Audio.sfx("item_pop", -2.0)
	arena.fx.dust(global_position + Vector2(facing * 8.0, 0.0), 6)
	arena.fx.text_pop(center() + Vector2(0, -22), "WHAT'S THIS?!", Const.GOLD, true)
	Events.dug_up.emit(slot, kind)


func _buck() -> void:
	planted = false
	armor = false
	var kb := 400.0 + 55.0 * float(mini(_absorbed, 3))
	var landed := 0
	for side: float in [float(facing), -float(facing)]:
		var r := Rect2(global_position + Vector2(side * 18.0 - 13.0, -19.0), Vector2(26.0, 18.0))
		var dir := Vector2(side * 0.77, -0.64)
		for o in arena.fighters:
			if o == self or not o.hittable_by(slot) or not r.intersects(o.hurt_rect()):
				continue
			if o.receive_hit(slot, kb, dir, 2, true, (r.get_center() + o.center()) * 0.5, "buck_kick"):
				landed += 1
		for p in arena.props:
			if is_instance_valid(p) and p.can_be_batted() and r.intersects(p.rect()):
				p.batted(self, dir, kb)
	Audio.sfx("buck_kick", -2.0)
	Juice.shake(0.3 + 0.08 * _absorbed)
	arena.fx.dust(global_position, 8)
	var word := "BUCK!" if _absorbed == 0 else "BUCK x%d!" % (_absorbed + 1)
	arena.fx.text_pop(center() + Vector2(0, -22), word, Const.GOLD, true)
	if landed > 0:
		Events.donkey_buck.emit(slot, _absorbed)
	ability_cool = 0.8
	# a possum's SURPRISE can knock the donkey out of its own buck
	if st == St.ATTACK and not move.is_empty():
		_end_active()


func _bulldoze() -> void:
	var r := hurt_rect().grow(2.0)
	for f in arena.fighters:
		if f == self or not f.hittable_by(slot):
			continue
		if arena.time - float(_shoved.get(f.slot, -10.0)) < 0.6:
			continue
		if r.intersects(f.hurt_rect()) and signf(f.global_position.x - global_position.x) == signf(velocity.x):
			_shoved[f.slot] = arena.time
			f.receive_hit(slot, 180.0, Vector2(signf(velocity.x), -0.5).normalized(), 1, false, (center() + f.center()) * 0.5, "headbutt", 0.03)


func _lay_egg() -> void:
	if arena.mode != null and not arena.mode.allow_props():
		return
	_laid = _laid.filter(func(e: Variant) -> bool: return is_instance_valid(e))
	if _laid.size() >= 2:
		return
	var e := arena.spawn_prop(&"egg", global_position + Vector2(-facing * 8.0, -8.0))
	e.linear_velocity = Vector2(-facing * 40.0, -60.0)
	_laid.append(e)
	Audio.voice("chicken_cluck", -12.0, randf_range(1.0, 1.3))
	arena.fx.feathers(global_position + Vector2(0, -6), 2)


func _pricked_by(f: Fighter) -> void:
	var dir := Vector2(-signf(f.global_position.x - global_position.x), -0.8).normalized()
	if dir.x == 0.0:
		dir = Vector2(-facing, -0.8).normalized()
	if receive_hit(f.slot, 230.0, dir, 1, false, (center() + f.center()) * 0.5, "spike_poke", 0.04):
		arena.fx.text_pop(center() + Vector2(0, -18), "OUCH! SPIKY!", Color("ff8ab0"))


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
	if special == "air_dash" or special == "ram_charge" or special == "zoomies" or special == "spin_ball":
		velocity.x *= 0.45
	if special == "burrow":
		burrowed = false
	if special == "dig":
		_dig_up()
	if special == "spin_ball" or special == "spike_bomb":
		balled = false
	planted = false
	playing_dead = false
	slipping = false
	if special == "flip":
		visual.set_spin(0.0)
	if special == "dive" or special == "ground_pound":
		velocity.y = 200.0


func _end_attack() -> void:
	burrowed = false
	balled = false
	planted = false
	playing_dead = false
	slipping = false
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
	var snatch: bool = move["special"] == "snatch"
	for h: Dictionary in boxes:
		if move_t < float(h["t0"]) or move_t > float(h["t1"]):
			continue
		var r := hb_rect(h)
		var group := int(h["group"])
		var done: Array = hit_groups.get(group, [])
		var dir := _kb_dir(h)
		var kb := float(h["kb"]) * (1.0 + CHARGE_KB * charge_pct) * perk_power
		for f in arena.fighters:
			if f == self or f in done or not f.hittable_by(slot):
				continue
			if r.intersects(f.hurt_rect()):
				var pt := (r.get_center() + f.center()) * 0.5
				# raccoon: the swipe takes whatever they are holding, and only shoves them
				var loot: Prop = null
				var k := kb
				if snatch and held_prop == null and f.held_prop != null and is_instance_valid(f.held_prop):
					loot = f.held_prop
					f.held_prop = null
					f.grab_charging = false
					k *= float(move["snatch_kb"])
				if f.receive_hit(slot, k, dir, int(h["rattle"]), bool(move["heavy"]), pt, str(move["hit_sfx"]), float(h["hitstop"])):
					done.append(f)
					if loot != null:
						_snatched(loot, f)
					_on_hit_landed(f)
					if st != St.ATTACK:
						return
				elif loot != null:
					_snatched(loot, f)
		for p in arena.props:
			if snatch and held_prop == null and is_instance_valid(p) and not p in done and _snatchable(p) and r.intersects(p.rect()):
				_snatched(p, null)
				done.append(p)
				continue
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
	if move["special"] == "spike_bomb":
		velocity.y = -330.0
		phase = Ph.RECOVERY
		move_t = 0.0
		balled = false
		return
	if move["special"] == "goose_dive" or move["special"] == "pounce" or move["special"] == "dead_drop" or move["special"] == "fetch_dive":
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
	if playing_dead and kind != &"hazard":
		if kind == &"attack" and attacker_slot >= 0 and attacker_slot != slot:
			var atk := arena.fighter_for_slot(attacker_slot)
			if atk != null and atk.center().distance_to(center()) < 64.0:
				_surprise(atk)
				return true
		visual.flash(0.08)
		Audio.sfx("hit_light", -8.0)
		arena.fx.text_pop(center() + Vector2(0, -12), "...", Const.CREAM)
		return true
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
	rattle = minf(rattle + rattle_add * arena.rattle_mult * perk_rattle, RATTLE_MAX)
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
		Juice.shake(0.12, dir)
		Audio.sfx("hit_light", -4.0)
		arena.fx.hit_spark(point, false, Color.WHITE)
		if planted:
			_absorbed += 1
			arena.fx.text_pop(center() + Vector2(0, -14), "NOPE!", Const.CREAM)
		else:
			arena.fx.text_pop(center() + Vector2(0, -14), "ARMOR", Color("c8d0ff"))
		return true
	if perk_lucky and kind != &"hazard" and randf() < 0.2:
		invuln = maxf(invuln, 0.15)
		Audio.sfx("lucky", -6.0)
		arena.fx.sparkle(center(), Color("8fe07a"))
		arena.fx.text_pop(center() + Vector2(0, -18), "LUCKY!", Color("8fe07a"))
		return true
	mult *= perk_fragile
	if perk_hardhat and _hat_ready and kind != &"hazard" and (heavy or kb >= 300.0):
		_hat_ready = false
		Juice.hitstop(0.05)
		Audio.sfx("metal_clang", -2.0)
		arena.fx.hit_spark(point, true, Const.GOLD)
		arena.fx.text_pop(center() + Vector2(0, -20), "CLONK! HARD HAT!", Const.GOLD, true)
		visual.squash(Vector2(1.15, 0.85), 0.03, 0.12)
		return true
	if kind == &"prop":
		mult *= def.prop_kb_mult * arena.prop_kb_mult
	elif kind == &"attack":
		mult *= arena.attack_kb_mult
	if def.stubborn and _still_t > 0.4 and st == St.NORMAL:
		mult *= 0.88
	if crowned:
		mult *= 0.85
	var rude := asleep
	if rude:
		mult *= 1.3
	var speed := kb * mult / pow(weight(), 0.65)
	velocity = dir * speed
	if is_on_floor() and velocity.y > -90.0 and dir.y > -0.35:
		velocity.y = minf(velocity.y, -110.0)
	var was_dizzy := st == St.DIZZY
	_cancel_all()
	st = St.HITSTUN
	if rude:
		_wake(true)
		Events.rude_awakening.emit(attacker_slot, slot)
	hitstun = clampf(0.08 + speed * 0.00055, 0.12, 0.5)
	launched = speed > 330.0
	if was_dizzy:
		dizzy_t = 0.0
	var stop := hitstop_override
	if stop <= 0.0:
		stop = clampf(0.045 + speed * 0.00009, 0.06, 0.13) if heavy else 0.035
	Juice.hitstop(stop)
	Juice.shake(clampf(speed / 950.0, 0.25, 0.65) if heavy else 0.12, dir)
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
	if perk_gassy and _gas_cd <= 0.0 and kind != &"hazard":
		_gas_cd = 1.5
		arena.spawn_stink(self, global_position + Vector2(0, -4), 22.0, 2.5)
		Audio.sfx("fart", -6.0, randf_range(0.9, 1.2))
		arena.fx.text_pop(center() + Vector2(0, 10), "PFFT!", Color("b8f07a"))
	if perk_thorns and _thorn_cd <= 0.0 and kind == &"attack" and attacker_slot >= 0 and attacker_slot != slot:
		var atk := arena.fighter_for_slot(attacker_slot)
		if atk != null and atk.center().distance_to(center()) < 44.0:
			_thorn_cd = 0.4
			var away := Vector2(signf(atk.center().x - center().x), -0.7).normalized()
			if away.x == 0.0:
				away = Vector2(float(-facing), -0.7).normalized()
			atk.receive_hit(slot, 200.0, away, 1, false, atk.center(), "spike_poke", 0.03)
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
	balled = false
	planted = false
	playing_dead = false
	slipping = false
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
	stinky_t = 0.0
	float_t = 0.0
	pied_t = 0.0
	bagged = false
	event_lock = false
	asleep = false
	sleep_immune = 0.0
	surprise_t = 0.0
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
	air_jumps_left = max_air_jumps()
	last_attacker = -1
	_hat_ready = true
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
		float_t = 0.0
		var bounce: float = arena.stage.bounce_at(global_position)
		if bounce > 0.0 and not burrowed:
			velocity.y = -bounce
			Audio.sfx("trampoline_boing", -3.0)
			visual.squash(Vector2(1.3, 0.7), 0.03, 0.2)
			arena.stage.on_bounced(global_position)
			air_jumps_left = max_air_jumps()
			fast_falling = false
	else:
		_air_time += _delta
	if on_floor and not was_on_floor:
		var impact := _pre_vel.y
		fast_falling = false
		if perk_quake and impact > 300.0 and _quake_cd <= 0.0 and st == St.NORMAL:
			_quake_cd = 0.8
			arena.spawn_shockwaves(global_position, self, 220.0, 60.0, 0.18, 1.0)
			Juice.shake(0.2)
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
