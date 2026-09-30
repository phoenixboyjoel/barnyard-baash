class_name AiBrain
extends RefCounted
## CPU player. Produces held-button input each physics tick. Heuristic, not
## optimal: it recovers, chases, climbs, uses props, grabs dizzy animals and
## dodges hazards, with reaction time and sloppiness set by level.

const REACT := [0.34, 0.2, 0.09]
const ATTACK_COOL := [0.55, 0.32, 0.18]
const PROP_CHANCE := [0.25, 0.55, 0.8]
const RECOVER_SKILL := [0.72, 0.93, 1.0]
const MASH_RATE := [0.25, 0.5, 0.8]
## Chance per FREEZE that the CPU panics and keeps moving.
const FREEZE_SLIP := [0.3, 0.1, 0.03]
const HAY_WANT := [0.4, 0.7, 0.9]
const MUD_WANT := [0.55, 0.8, 0.95]

var level := 1
var rng := RandomNumberGenerator.new()
var out := InputFrame.new()
var target: Fighter = null
var _retarget := 0.0
var _think := 0.0
var _attack_cool := 0.0
var _held_prev: Array[bool] = [false, false, false, false]
var _want_tap: Array[bool] = [false, false, false, false]
var _want_hold: Array[bool] = [false, false, false, false]
var _move := Vector2.ZERO
var _jump_hold := 0.0
var _charge_hold := 0.0
var _grab_hold := 0.0
var _throw_wait := 0.0
var _goal_prop: Prop = null
var _wander := 0.0
var _flubbed_recovery := false
var _in_recovery := false
var _stuck_t := 0.0
var _last_x := 0.0
var _hold_heavy_until := 0.0
var _in_freeze := false
var _freeze_slip := false
var _hay_seen := false
var _hay_want := false
var _mud_zone := Rect2()
var _mud_want := false


func _init(p_level: int, seed_value: int) -> void:
	level = clampi(p_level, 0, 2)
	rng.seed = seed_value


func think(f: Fighter, delta: float) -> InputFrame:
	for i in 4:
		_want_tap[i] = false
		_want_hold[i] = false
	_attack_cool = maxf(0.0, _attack_cool - delta)
	_think -= delta
	_retarget -= delta
	if _frozen(f):
		_move = Vector2.ZERO
		return _finalize()
	match f.st:
		Fighter.St.HELD, Fighter.St.DIZZY:
			_mash(f)
		Fighter.St.HITSTUN, Fighter.St.THROWN:
			_move = Vector2.ZERO
		Fighter.St.SPAWN:
			_move = Vector2.ZERO
			if f.spawn_t > 0.35 + rng.randf() * 0.4:
				_move.x = 1.0 if f.global_position.x < 240.0 else -1.0
		_:
			_play(f, delta)
	# REVERSE DAY and rubber chickens flip left and right; normal and hard CPUs cope
	if f.confused_t > 0.0 and not f.perk_unbothered and level > 0:
		_move.x = -_move.x
	return _finalize()


## FARMER'S COMING: stop dead once the farmer looks, unless this CPU panics.
func _frozen(f: Fighter) -> bool:
	var hp: Happenings = f.arena.happenings if f.arena != null else null
	if hp == null or not is_instance_valid(hp):
		_in_freeze = false
		return false
	if hp.freeze_soon() and level > 0 and f.st != Fighter.St.HELD:
		return true
	if not hp.freeze_live():
		_in_freeze = false
		return false
	if not _in_freeze:
		_in_freeze = true
		_freeze_slip = rng.randf() < FREEZE_SLIP[level]
	if _freeze_slip:
		return false
	return hp.freeze_t() > REACT[level] * 0.6 and f.st != Fighter.St.HELD


## Barnyard Happenings the CPU reacts to: falling cows, stampedes, the hay crown.
## Returns true when it set the input.
func _event_play(f: Fighter, delta: float) -> bool:
	var hp: Happenings = f.arena.happenings
	if hp == null or not is_instance_valid(hp):
		return false
	var ed := hp.danger_for(f)
	if ed == 2:
		if f.is_on_floor() and rng.randf() < 0.25 + 0.3 * level:
			_tap(InputFrame.JUMP)
	elif ed != 0 and (level > 0 or rng.randf() < 0.5):
		_move.x = ed
		return true
	var hz := hp.hay_zone()
	if hz.size.x <= 0.0:
		_hay_seen = false
		return false
	if not _hay_seen:
		_hay_seen = true
		_hay_want = rng.randf() < HAY_WANT[level]
	if not _hay_want:
		return false
	var on_zone := f.is_on_floor() and hz.grow_individual(0.0, 10.0, 0.0, 3.0).has_point(f.global_position)
	if on_zone:
		if target != null and target.global_position.distance_to(f.global_position) < 40.0:
			_engage(f, delta)
		else:
			_move.x = signf(hz.get_center().x - f.global_position.x) * 0.3 if absf(hz.get_center().x - f.global_position.x) > 10.0 else 0.0
		return true
	_seek(f, Vector2(hz.get_center().x, hz.position.y), 8.0)
	return true


func _finalize() -> InputFrame:
	out.move = _move
	for i in 4:
		var h := false
		if _want_tap[i]:
			h = not _held_prev[i]
		elif _want_hold[i]:
			h = true
		out.held[i] = h
		_held_prev[i] = h
	return out


func _tap(b: int) -> void:
	_want_tap[b] = true


func _hold(b: int) -> void:
	_want_hold[b] = true


func _mash(_f: Fighter) -> void:
	_move = Vector2(rng.randf_range(-1, 1), 0)
	if rng.randf() < MASH_RATE[level]:
		_tap(rng.randi() % 4)


# ------------------------------------------------------------------ nav

func _rect_under(arena: Match, pos: Vector2, max_drop: float = 400.0) -> Dictionary:
	var best: Dictionary = {}
	var best_y := INF
	for n in arena.stage.nav:
		var r: Rect2 = n["rect"]
		if pos.x >= r.position.x - 2.0 and pos.x <= r.end.x + 2.0 and r.position.y >= pos.y - 3.0 and r.position.y - pos.y < max_drop:
			if r.position.y < best_y:
				best_y = r.position.y
				best = n
	return best


func _nearest_rect(arena: Match, pos: Vector2) -> Dictionary:
	var best: Dictionary = {}
	var best_d := INF
	for n in arena.stage.nav:
		var r: Rect2 = n["rect"]
		var cx := clampf(pos.x, r.position.x + 6.0, r.end.x - 6.0)
		var d := absf(cx - pos.x) + maxf(0.0, pos.y - r.position.y) * 0.6 + (0.0 if not n["one_way"] else 20.0)
		if d < best_d:
			best_d = d
			best = n
	return best


func _is_offstage(f: Fighter) -> bool:
	var under := _rect_under(f.arena, f.global_position, 330.0)
	return under.is_empty()


# ------------------------------------------------------------------ play

func _play(f: Fighter, delta: float) -> void:
	var arena := f.arena
	var pos := f.global_position
	_move = Vector2.ZERO
	if absf(pos.x - _last_x) < 0.2 and f.is_on_floor():
		_stuck_t += delta
	else:
		_stuck_t = 0.0
	_last_x = pos.x
	if _is_offstage(f) or pos.y > 250.0:
		_recover(f)
		return
	_in_recovery = false
	if _retarget <= 0.0 or target == null or not is_instance_valid(target) or not target.is_alive():
		_retarget = rng.randf_range(1.0, 2.2)
		target = _pick_target(f)
	var danger := _danger(f)
	if danger != 0:
		_move.x = danger
		if f.is_on_floor():
			_tap(InputFrame.JUMP)
		_hold(InputFrame.JUMP)
		return
	if _event_play(f, delta):
		return
	if _mode_play(f, delta):
		return
	if f.held_fighter != null:
		_carry_fighter(f, delta)
		return
	if f.held_prop != null:
		_carry_prop(f, delta)
		return
	if target == null:
		_wander_about(f, delta)
		return
	if target.st == Fighter.St.DIZZY and f.hittable_by(-1):
		if _go_grab(f, target):
			return
	if _goal_prop == null or not is_instance_valid(_goal_prop) or not _goal_prop.can_pickup():
		_goal_prop = null
		if _think <= 0.0:
			_think = REACT[level] * 3.0
			if rng.randf() < PROP_CHANCE[level] * 0.35:
				_goal_prop = _near_prop(f, 110.0)
	if _goal_prop != null:
		_seek(f, _goal_prop.global_position, 6.0)
		if f.global_position.distance_to(_goal_prop.global_position) < 18.0:
			_tap(InputFrame.GRAB)
			_goal_prop = null
		return
	_engage(f, delta)


## Party-mode goals come before brawling. Returns true when it set the input.
func _mode_play(f: Fighter, delta: float) -> bool:
	var mode := f.arena.mode
	if mode is ModeBarnBall:
		return _play_ball(f, mode as ModeBarnBall)
	if mode is ModeGoldenEgg:
		return _play_egg(f, mode as ModeGoldenEgg, delta)
	if mode is ModeMudWallow:
		return _play_mud(f, mode as ModeMudWallow, delta)
	if mode is ModeHotPotato:
		var hp := mode as ModeHotPotato
		if hp.holder == f:
			target = _nearest_enemy(f)
			return false
		if hp.holder != null and is_instance_valid(hp.holder) and hp.holder.center().distance_to(f.center()) < 70.0 and rng.randf() < 0.85:
			var away := signf(f.global_position.x - hp.holder.global_position.x)
			if away == 0.0:
				away = 1.0
			if not _ground_ahead(f, int(away)):
				away = -away
			_move.x = away
			if f.is_on_floor() and rng.randf() < 0.05:
				_tap(InputFrame.JUMP)
			return true
	return false


func _nearest_enemy(f: Fighter) -> Fighter:
	var best: Fighter = null
	var best_d := INF
	for o in f.arena.fighters:
		if o == f or not o.is_alive() or Game.same_team(f.slot, o.slot):
			continue
		var d := o.global_position.distance_squared_to(f.global_position)
		if d < best_d:
			best_d = d
			best = o
	return best


func _play_ball(f: Fighter, mode: ModeBarnBall) -> bool:
	var ball := mode.ball
	if ball == null or not is_instance_valid(ball):
		return false
	var attack_dir := 1.0 if f.team == 0 else -1.0
	var bp := ball.global_position
	var behind := Vector2(bp.x - attack_dir * 14.0, bp.y)
	var dx := behind.x - f.global_position.x
	var close := f.center().distance_to(bp) < 22.0
	if close and signf(bp.x - f.global_position.x) == attack_dir and _attack_cool <= 0.0:
		_move.x = attack_dir
		_tap(InputFrame.HEAVY if rng.randf() < 0.35 else InputFrame.LIGHT)
		_attack_cool = ATTACK_COOL[level]
		return true
	if absf(dx) > 4.0:
		_move.x = signf(dx)
	if bp.y < f.global_position.y - 26.0 and f.is_on_floor() and absf(bp.x - f.global_position.x) < 40.0:
		_tap(InputFrame.JUMP)
		_jump_hold = 0.25
	if _jump_hold > 0.0 and not f.is_on_floor():
		_hold(InputFrame.JUMP)
		_jump_hold -= 1.0 / 60.0
	if f.is_on_floor() and _move.x != 0.0 and not _ground_ahead(f, int(_move.x)) and bp.y >= f.global_position.y - 10.0:
		_move.x = 0.0
	return true


func _play_mud(f: Fighter, mode: ModeMudWallow, delta: float) -> bool:
	var z := mode.zone
	if z.size.x <= 0.0:
		return false
	if _mud_zone != z:
		_mud_zone = z
		_mud_want = rng.randf() < MUD_WANT[level]
	if not _mud_want:
		return false
	var in_mud := f.is_on_floor() and z.grow_individual(0.0, 10.0, 0.0, 3.0).has_point(f.global_position)
	var rival: Fighter = null
	for o in mode.scorers:
		if o != f and not Game.same_team(f.slot, o.slot):
			rival = o
			break
	if rival != null and rival.global_position.distance_to(f.global_position) < 70.0:
		target = rival
		_engage(f, delta)
		return true
	if in_mud:
		if target != null and target.global_position.distance_to(f.global_position) < 36.0:
			_engage(f, delta)
		else:
			var dx := z.get_center().x - f.global_position.x
			_move.x = signf(dx) * 0.3 if absf(dx) > 12.0 else 0.0
		return true
	# hard CPUs head for the next puddle as soon as it shows
	var goal := z
	if level == 2 and mode.next_zone.size.x > 0.0:
		goal = mode.next_zone
	_seek(f, Vector2(goal.get_center().x, goal.position.y), 10.0)
	return true


func _play_egg(f: Fighter, mode: ModeGoldenEgg, _delta: float) -> bool:
	var egg := mode.egg
	if egg == null or not is_instance_valid(egg):
		return false
	var h := mode.holder()
	if h == f:
		var threat := _nearest_enemy(f)
		if threat != null and threat.center().distance_to(f.center()) < 90.0:
			var away := signf(f.global_position.x - threat.global_position.x)
			if away == 0.0:
				away = 1.0
			if not _ground_ahead(f, int(away)):
				away = -away
				if f.is_on_floor():
					_tap(InputFrame.JUMP)
					_jump_hold = 0.3
			_move.x = away
			if _jump_hold > 0.0:
				_hold(InputFrame.JUMP)
				_jump_hold -= 1.0 / 60.0
		else:
			_move.x = signf(240.0 - f.global_position.x) * 0.4
		return true
	if h != null:
		if not Game.same_team(f.slot, h.slot):
			target = h
		return false
	if egg.can_pickup():
		_seek(f, egg.global_position, 4.0)
		if f.global_position.distance_to(egg.global_position) < 20.0:
			_tap(InputFrame.GRAB)
		return true
	return false


func _pick_target(f: Fighter) -> Fighter:
	var best: Fighter = null
	var best_score := -INF
	for o in f.arena.fighters:
		if o == f or not o.is_alive() or Game.same_team(f.slot, o.slot):
			continue
		var d := o.global_position.distance_to(f.global_position)
		var score := -d
		if o.st == Fighter.St.DIZZY:
			score += 160.0
		score += o.rattle * 12.0
		if f.def.id == &"raccoon" and o.held_prop != null:
			score += 70.0  # the bandit goes where the loot is
		if o.brain == null:
			score += 30.0
		score += rng.randf_range(-40.0, 40.0)
		if score > best_score:
			best_score = score
			best = o
	return best


func _danger(f: Fighter) -> int:
	var st: Node = f.arena.stage
	if level == 0 and rng.randf() < 0.5:
		return 0
	var sd: int = (st as Stage).ai_danger(f)
	if sd == 2:
		if f.is_on_floor():
			_tap(InputFrame.JUMP)
	elif sd != 0:
		return sd
	if st is StageBarnyard:
		var sb := st as StageBarnyard
		if (sb._tractor_warn >= 0.0 or f.arena.has_tractor()) and f.global_position.y > 200.0 and f.is_on_floor():
			var plat_x := 136.0 if f.global_position.x < 240.0 else 344.0
			return 1 if plat_x > f.global_position.x else -1
	if st is StagePigpen:
		var sp := st as StagePigpen
		if (sp._hose_warn >= 0.0 or sp._hose_on > 0.0) and f.global_position.y > 190.0:
			return -sp._hose_dir
	if st is StageTornado:
		var tw := st as StageTornado
		if tw._active and absf(tw._tx - f.global_position.x) < 100.0:
			var away := 1 if f.global_position.x > tw._tx else -1
			if not f.is_on_floor() or _ground_ahead(f, away):
				return away
	if st is StageCropCircle:
		var cc := st as StageCropCircle
		if cc._target == f and (cc._track >= 0.0 or cc._beam_on > 0.0) and absf(cc._ufo_pos.x - f.global_position.x) < 44.0:
			var run := 1 if f.global_position.x >= cc._ufo_pos.x else -1
			if f.is_on_floor() and not _ground_ahead(f, run):
				run = -run
			return run
	# hard CPUs hop over armed rakes; everyone else finds them with their face
	if level == 2 and f.is_on_floor() and absf(f.velocity.x) > 20.0:
		for p in f.arena.props:
			if is_instance_valid(p) and p.kind == &"rake" and p.is_armed():
				var dx := p.global_position.x - f.global_position.x
				if signf(dx) == signf(f.velocity.x) and absf(dx) < 28.0 and absf(p.global_position.y - f.global_position.y) < 10.0:
					_tap(InputFrame.JUMP)
					break
	return 0


func _near_prop(f: Fighter, radius: float) -> Prop:
	var best: Prop = null
	var best_d := radius
	for p in f.arena.props:
		if not is_instance_valid(p) or not p.can_pickup():
			continue
		var d := f.global_position.distance_to(p.global_position)
		if d < best_d and absf(p.global_position.y - f.global_position.y) < 60.0:
			best_d = d
			best = p
	return best


func _seek(f: Fighter, goal: Vector2, tolerance: float) -> void:
	var pos := f.global_position
	var dx := goal.x - pos.x
	if absf(dx) > tolerance:
		_move.x = signf(dx)
	var dy := goal.y - pos.y
	if dy < -28.0 and f.is_on_floor():
		var above := _rect_under(f.arena, Vector2(goal.x, goal.y - 2.0), 40.0)
		if not above.is_empty():
			var r: Rect2 = above["rect"]
			if pos.x > r.position.x - 30.0 and pos.x < r.end.x + 30.0:
				_tap(InputFrame.JUMP)
				_jump_hold = 0.3
		elif absf(dx) < 60.0:
			_tap(InputFrame.JUMP)
			_jump_hold = 0.3
	if not f.is_on_floor():
		if _jump_hold > 0.0:
			_hold(InputFrame.JUMP)
			_jump_hold -= 1.0 / 60.0
		var safe_below := not _rect_under(f.arena, pos, 120.0).is_empty()
		if dy < -30.0 and f.velocity.y > -20.0 and f.air_jumps_left > 0 and safe_below and rng.randf() < 0.2:
			_tap(InputFrame.JUMP)
			_jump_hold = 0.2
	if dy > 30.0 and f.is_on_floor() and f.floor_is_platform:
		_move.y = 1.0
		_tap(InputFrame.JUMP)
	if f.is_on_floor() and _move.x != 0.0 and not _ground_ahead(f, int(_move.x)):
		var dirx := int(_move.x)
		var drop_ok := not _rect_under(f.arena, pos + Vector2(dirx * (f.body_w() * 0.5 + 10.0), -2.0), 150.0).is_empty()
		var below_goal := goal.y > pos.y + 10.0
		if below_goal and drop_ok:
			pass
		elif not _rect_under(f.arena, pos + Vector2(dirx * 64.0, -40.0), 90.0).is_empty():
			_tap(InputFrame.JUMP)
			_jump_hold = 0.3
		else:
			_move.x = 0.0
	if _stuck_t > 0.5 and f.is_on_floor():
		_tap(InputFrame.JUMP)
		_stuck_t = 0.0


func _ground_ahead(f: Fighter, dir: int) -> bool:
	var probe := f.global_position + Vector2(dir * (f.body_w() * 0.5 + 8.0), -2.0)
	return not _rect_under(f.arena, probe, 60.0).is_empty()


func _engage(f: Fighter, delta: float) -> void:
	var pos := f.global_position
	var tp := target.global_position
	var dx := tp.x - pos.x
	var dy := tp.y - pos.y
	var dir := 1 if dx > 0.0 else -1
	var lhb: Dictionary = (f.def.moves["light"]["hitboxes"] as Array)[0]
	var front := (float((lhb["pos"] as Vector2).x) + float((lhb["size"] as Vector2).x) * 0.5) * f.size_mult
	var reach := front + target.body_w() * 0.5 - 3.0
	var aligned := absf(dy) < 18.0
	if _special_play(f, dx, dy, dir, aligned, delta):
		return
	if absf(dx) > reach or not aligned:
		_seek(f, tp, reach * 0.6)
		if not f.is_on_floor() and absf(dx) < 26.0 and dy > 20.0 and _attack_cool <= 0.0:
			if f.def.id == &"cow" or f.def.id == &"pig" or f.def.id == &"chicken":
				if not _is_offstage_point(f, pos + Vector2(0, 40)) and rng.randf() < 0.5:
					_tap(InputFrame.HEAVY)
					_attack_cool = ATTACK_COOL[level]
		if not f.is_on_floor() and absf(dx) < reach + 6.0 and absf(dy) < 26.0 and _attack_cool <= 0.0 and rng.randf() < 0.4:
			_move.x = dir
			_tap(InputFrame.LIGHT)
			_attack_cool = ATTACK_COOL[level]
		if f.def.id == &"ram" and f.is_on_floor() and aligned and absf(dx) < 110.0 and absf(dx) > 30.0 and _attack_cool <= 0.0 and rng.randf() < 0.05 * (level + 1):
			_move.x = dir
			_tap(InputFrame.HEAVY)
			_attack_cool = ATTACK_COOL[level] * 2.0
		if _charge_hold > 0.0:
			_charge_hold = 0.0
		return
	if _think > 0.0 and f.st != Fighter.St.ATTACK:
		_move.x = dir * 0.3
		return
	_think = REACT[level]
	if _attack_cool > 0.0:
		if rng.randf() < 0.3:
			_move.x = -dir
		return
	var heavy_bias := 0.25 if f.def.id == &"horse" else 0.0
	var heavy := rng.randf() < (0.25 + heavy_bias + target.rattle * 0.08 + (0.2 if level == 2 else 0.0))
	if f.def.id == &"horse" and heavy:
		_move.x = -dir
		_tap(InputFrame.HEAVY)
	elif f.def.id == &"chicken" and rng.randf() < 0.35:
		_move.x = dir
		_tap(InputFrame.HEAVY)
	else:
		_move.x = dir
		_tap(InputFrame.HEAVY if heavy else InputFrame.LIGHT)
		if heavy and level >= 1 and rng.randf() < 0.3:
			_charge_hold = rng.randf_range(0.15, 0.6)
	_attack_cool = ATTACK_COOL[level] * (1.6 if heavy else 1.0) * rng.randf_range(0.8, 1.3)
	if _charge_hold > 0.0:
		_hold(InputFrame.HEAVY)
		_charge_hold -= delta


## Animal-specific tricks: ranged spit and tongue, burrow ambush, honk, puff,
## zoomies, lullaby, stink, playing dead, digging, planting, rolling.
func _special_play(f: Fighter, dx: float, dy: float, dir: int, aligned: bool, _delta: float) -> bool:
	if f.burrowed:
		_move.x = dir
		if absf(dx) > 8.0:
			_hold(InputFrame.HEAVY)
		return true
	if f.playing_dead or f.planted:
		_move = Vector2.ZERO
		if f.move_t < _hold_heavy_until:
			_hold(InputFrame.HEAVY)
		return true
	if f.balled and f.st == Fighter.St.ATTACK:
		# keep rolling while the floor ahead holds and the target is not behind us
		var clear := true
		for d: float in [18.0, 36.0, 56.0]:
			if _rect_under(f.arena, f.global_position + Vector2(f.facing * (f.body_w() * 0.5 + d), -2.0), 60.0).is_empty():
				clear = false
		var past := target != null and (target.global_position.x - f.global_position.x) * f.facing < -30.0
		if (clear or rng.randf() < 0.1 - 0.04 * level) and not past:
			_hold(InputFrame.HEAVY)
		return true
	if _attack_cool > 0.0 or not f.is_on_floor():
		return false
	var adx := absf(dx)
	match f.def.id:
		&"llama":
			if aligned and adx > 36.0 and adx < 170.0 and rng.randf() < 0.06 * (level + 1):
				_move.x = dir
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
		&"frog":
			if absf(dy) < 30.0 and adx > 30.0 and adx < 80.0 and rng.randf() < 0.05 * (level + 1):
				_move.x = dir
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
		&"goose":
			if aligned and adx < 44.0 and adx > 10.0 and rng.randf() < 0.08 * (level + 1):
				_move.x = dir
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
			if target != null and target.held_prop != null and adx < 26.0 and absf(dy) < 20.0:
				_move.x = dir
				_tap(InputFrame.GRAB)
				return true
		&"turkey":
			if adx < 34.0 and absf(dy) < 24.0 and f.puff_cool <= 0.0 and f.puff_t <= 0.0 and rng.randf() < 0.05 * (level + 1):
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
			if f.puff_t > 0.0:
				_move.x = dir
				return true
		&"cat":
			if aligned and adx > 24.0 and adx < 110.0 and rng.randf() < 0.04 * (level + 1):
				_move.x = dir
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.5
				return true
		&"sheep":
			if f.ability_cool <= 0.0 and adx < 60.0 and absf(dy) < 30.0 and rng.randf() < 0.06 * (level + 1):
				_tap(InputFrame.HEAVY)
				if level >= 1 and rng.randf() < 0.4:
					_charge_hold = rng.randf_range(0.2, 0.5)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
		&"skunk":
			if f.ability_cool <= 0.0 and aligned and adx < 70.0 and adx > 12.0 and rng.randf() < 0.05 * (level + 1):
				_move.x = dir
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
		&"possum":
			if f.ability_cool <= 0.0 and adx < 46.0 and absf(dy) < 24.0 and target != null and target.st == Fighter.St.NORMAL and rng.randf() < 0.035 * (level + 1):
				_hold(InputFrame.HEAVY)
				_hold_heavy_until = rng.randf_range(0.8, 1.8)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
		&"dog":
			var live := 0
			for p in f.arena.props:
				if is_instance_valid(p):
					live += 1
			# dig only when the fight is far away and there's no junk nearby to grab;
			# digging whenever it could kept the dog out of every fight (14% of rounds won)
			if f.ability_cool <= 0.0 and f.held_prop == null and live < 6 and adx > 90.0 and _near_prop(f, 110.0) == null and rng.randf() < 0.012 * (level + 1):
				_tap(InputFrame.HEAVY)
				if rng.randf() < 0.4:
					_charge_hold = rng.randf_range(0.3, 0.8)
				_attack_cool = ATTACK_COOL[level] * 2.5
				return true
		&"donkey":
			var threat := target != null and (target.st == Fighter.St.ATTACK or target.launched)
			if f.ability_cool <= 0.0 and adx < 36.0 and absf(dy) < 22.0 and (threat or rng.randf() < 0.02) and rng.randf() < 0.1 * (level + 1):
				_hold(InputFrame.HEAVY)
				_hold_heavy_until = rng.randf_range(0.35, 0.9)
				_attack_cool = ATTACK_COOL[level] * 2.0
				return true
		&"hedgehog":
			if aligned and adx > 30.0 and adx < 130.0 and _ground_ahead(f, dir) and rng.randf() < 0.04 * (level + 1):
				_move.x = dir
				_hold(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.5
				return true
		&"fox":
			# slip through a target on the same floor and kick it from behind. Likelier when the
			# fox is nearer the edge than the target, so the kick sends it the fox's way: outward
			if f.ability_cool <= 0.0 and aligned and adx > 12.0 and adx < 64.0 and target != null and _ground_ahead(f, dir):
				var beyond := not _rect_under(f.arena, target.global_position + Vector2(dir * 20.0, -2.0), 60.0).is_empty()
				var outward := absf(f.global_position.x - 240.0) > absf(target.global_position.x - 240.0)
				if beyond and rng.randf() < (0.1 if outward else 0.035) * (level + 1):
					_move.x = dir
					_tap(InputFrame.HEAVY)
					_attack_cool = ATTACK_COOL[level] * 2.0
					return true
		&"raccoon":
			# swipe whatever the target is holding: it becomes the raccoon's
			if target != null and target.held_prop != null and f.held_prop == null and adx < 36.0 and absf(dy) < 22.0 and rng.randf() < 0.3 * (level + 1):
				_move.x = dir
				_tap(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 1.5
				return true
		&"bunny":
			if f.burrowed:
				_move.x = dir
				if adx < 8.0:
					return true
				_hold(InputFrame.HEAVY)
				return true
			if aligned and adx > 40.0 and adx < 130.0 and rng.randf() < 0.04 * (level + 1):
				_move.x = dir
				_hold(InputFrame.HEAVY)
				_attack_cool = ATTACK_COOL[level] * 2.5
				return true
	return false


func _is_offstage_point(f: Fighter, p: Vector2) -> bool:
	return _rect_under(f.arena, p, 330.0).is_empty()


func _go_grab(f: Fighter, victim: Fighter) -> bool:
	if level == 0 and rng.randf() < 0.6:
		return false
	var d := victim.global_position - f.global_position
	if absf(d.x) > 140.0 or absf(d.y) > 50.0:
		return false
	_seek(f, victim.global_position, 4.0)
	if absf(d.x) < f.body_w() * 0.5 + victim.body_w() * 0.5 + 8.0 and absf(d.y) < 20.0:
		_move.x = signf(d.x)
		_tap(InputFrame.GRAB)
	return true


func _carry_fighter(f: Fighter, delta: float) -> void:
	var pos := f.global_position
	var edge_dir := -1 if pos.x < 240.0 else 1
	_move.x = edge_dir
	_throw_wait += delta
	if _throw_wait > 0.25 + rng.randf() * 0.4:
		_throw_wait = 0.0
		_move.x = edge_dir
		_tap(InputFrame.LIGHT)


func _carry_prop(f: Fighter, delta: float) -> void:
	if target == null or not is_instance_valid(target) or not target.is_alive():
		target = _pick_target(f)
		if target == null:
			_tap(InputFrame.LIGHT)
			return
	var d := target.center() - f.center()
	var dir := 1 if d.x > 0.0 else -1
	if _grab_hold > 0.0:
		_grab_hold -= delta
		_hold(InputFrame.GRAB)
		_move.x = dir
		if d.y < -45.0:
			_move.y = -1.0
		return
	if absf(d.x) > 170.0:
		_seek(f, target.global_position, 60.0)
		return
	if f.held_prop != null and f.held_prop.usable():
		var k: StringName = f.held_prop.kind
		var ranged := k == &"slingshot" or k == &"corn_cannon"
		var reach := 220.0 if ranged else (130.0 if k == &"lasso" else 72.0)
		_move.x = dir
		if absf(d.x) < reach and absf(d.y) < 26.0 and f.facing == dir:
			if k == &"leaf_blower":
				_hold(InputFrame.LIGHT)
			elif rng.randf() < 0.25 + 0.2 * level:
				_tap(InputFrame.LIGHT)
		else:
			_seek(f, target.global_position, reach * 0.6)
		return
	if absf(d.y) < 34.0 or d.y < -45.0:
		_move.x = dir
		_hold(InputFrame.GRAB)
		_grab_hold = rng.randf_range(0.08, 0.45) if level > 0 else 0.05
		return
	_seek(f, target.global_position, 40.0)


func _wander_about(f: Fighter, delta: float) -> void:
	_wander -= delta
	if _wander <= 0.0:
		_wander = rng.randf_range(0.6, 1.6)
	_move.x = sin(f.arena.time * 1.3 + f.slot) * 0.8
	if not _ground_ahead(f, int(signf(_move.x))):
		_move.x = -_move.x


func _recover(f: Fighter) -> void:
	var pos := f.global_position
	var n := _nearest_rect(f.arena, pos)
	if n.is_empty():
		return
	var r: Rect2 = n["rect"]
	var gx := clampf(pos.x, r.position.x + 10.0, r.end.x - 10.0)
	_move.x = signf(gx - pos.x) if absf(gx - pos.x) > 2.0 else 0.0
	if not _in_recovery:
		_in_recovery = true
		_flubbed_recovery = rng.randf() > RECOVER_SKILL[level]
	if _flubbed_recovery and rng.randf() < 0.7:
		_move.x = rng.randf_range(-1.0, 1.0)
		return
	var below_top := pos.y > r.position.y - 6.0
	var far := absf(gx - pos.x) > 60.0
	if f.def.id == &"frog" and f.st == Fighter.St.NORMAL and f.air_jumps_left == 0 and not is_instance_valid(f.tongue):
		_move = Vector2(signf(gx - pos.x), -1.0)
		_tap(InputFrame.HEAVY)
		return
	if (f.def.id == &"sheep" or f.def.id == &"skunk") and f.st == Fighter.St.NORMAL and f.air_jumps_left == 0 and not f.air_special_used and f.velocity.y > 0.0 and below_top:
		_move.x = signf(gx - pos.x)
		_tap(InputFrame.HEAVY)
		return
	if f.def.id == &"ram" and not f.air_special_used and far and absf(pos.y - r.position.y) < 50.0 and f.st == Fighter.St.NORMAL:
		_move.x = signf(gx - pos.x)
		_tap(InputFrame.HEAVY)
		return
	# the fox slips sideways back to the farm once its air jump is spent
	if f.def.id == &"fox" and not f.air_special_used and f.air_jumps_left == 0 and far and absf(pos.y - r.position.y) < 50.0 and f.st == Fighter.St.NORMAL:
		_move.x = signf(gx - pos.x)
		_tap(InputFrame.HEAVY)
		return
	if f.velocity.y > -30.0 and (below_top or far) and f.air_jumps_left > 0 and f.st == Fighter.St.NORMAL:
		_tap(InputFrame.JUMP)
	if f.def.glide or f.perk_glide or f.velocity.y < 0.0:
		_hold(InputFrame.JUMP)
