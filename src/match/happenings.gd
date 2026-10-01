class_name Happenings
extends Node2D
## Barnyard Happenings: mid-round party events that MC Hayseed yells about.
## One at a time, on a timer set by the House Rules ("PARTY EVENTS"). Each
## event gets a warn beat (banner + sound) so everyone has a second to react,
## then a live phase, then the farm goes back to normal. Every farm has the
## global events plus a couple of its own.

const GLOBAL: Array[StringName] = [&"farmer", &"shuffle", &"dinner_bell", &"hay_king", &"chicken_curse"]
const STAGE_EXTRA := {
	&"barnyard": [&"stampede", &"flood"],
	&"hayloft": [&"lights_out"],
	&"pigpen": [&"flood", &"stampede"],
	&"windmill": [&"cow_rain"],
	&"duckpond": [&"flood"],
	&"fair": [&"stampede", &"lights_out"],
	&"tornado": [&"cow_rain", &"lights_out"],
	&"cropcircle": [&"cow_rain", &"lights_out"],
	&"coop": [&"stampede", &"lights_out"],
	&"silo": [&"lights_out", &"cow_rain"],
	&"orchard": [&"cow_rain", &"flood"],
	&"wagon": [&"cow_rain"],
	&"frozen": [&"stampede", &"lights_out"],
	&"pumpkins": [&"lights_out", &"cow_rain"],
}
const INFO := {
	&"farmer": ["FARMER'S COMING!", "When he looks... FREEZE!"],
	&"shuffle": ["BARN SHUFFLE!", "Everybody swap places!"],
	&"dinner_bell": ["DINNER TIME!", "Everybody to the trough!"],
	&"hay_king": ["KING OF THE HAY!", "Hold the golden hay for an extra life!"],
	&"chicken_curse": ["CHICKEN CURSE!", "Bawk. Bawk. BAWK."],
	&"lights_out": ["LIGHTS OUT!", "Who's hitting who?!"],
	&"cow_rain": ["IT'S RAINING COWS!", "Watch the shadows!"],
	&"flood": ["FLOOD!", "Swim for your lives!"],
	&"stampede": ["CHICKEN STAMPEDE!", "Jump or get trampled!"],
}
const WARN := {&"farmer": 1.8, &"shuffle": 1.3, &"dinner_bell": 1.0, &"hay_king": 1.2, &"chicken_curse": 1.2,
	&"lights_out": 0.9, &"cow_rain": 1.2, &"flood": 1.0, &"stampede": 1.4}
const FREEZE_LEN := 2.6
const FREEZE_GRACE := 0.45
## The farmer only has two hands.
const MAX_CAUGHT := 2
const HAY_LEN := 8.0
const CURSE_LEN := 8.0
const DARK_LEN := 7.0
const DINNER_LEN := 3.2
const FLOOD_LEN := 8.5
const EVENT_COLOR := Color("ffb13d")

var m: Match
var level := 1
var id: StringName = &""
var phase: StringName = &""
var t := 0.0
var _next := 15.0
var _last: StringName = &""
var _forced: StringName = &""
var _back: Node2D
var _tex: Dictionary = {}

var _peek := 0.0
var _peek_x := 400.0
var _peek_ground := 230.0
var _caught_n := 0
var _peek_out := false
var _spotted_t := 0.0
var _caught: Array[Dictionary] = []
var _bell_pos := Vector2(240, 34)
var _bell_ring := 0.0
var _zone := Rect2()
var _hay: Dictionary = {}
var _cursed: Array[Fighter] = []
var _dark: ColorRect
var _cows: Array[Dictionary] = []
var _cow_t := 0.0
var _flood_rect_i := -1
var _flood_y := 300.0
var _flood_top := 200.0
var _chicks: Array[Dictionary] = []
var _floor_y := 230.0
var _dir := 1


func setup(p_m: Match) -> void:
	m = p_m
	z_index = 36
	level = int(Game.rules.get("events", 1))
	if Game.is_chaos() and level > 0:
		level = mini(level + 1, 2)
	if Game.autotest.has("events"):
		level = int(Game.autotest["events"])
	if Game.autotest.has("event"):
		_forced = StringName(str(Game.autotest["event"]))
		level = maxi(level, 1)
	# a puppet never schedules anything (and must not roll the match's dice)
	_next = _first_delay() if not puppet else INF
	_back = Node2D.new()
	_back.z_as_relative = false
	_back.z_index = -40
	_back.draw.connect(_draw_back)
	add_child(_back)
	for n in ["farmer_peek", "farmer_hand", "farmer_sack", "dinner_bell", "hay_crown", "hay_zone", "shadow", "eyes_dark"]:
		_tex[n] = Art.tex("res://assets/art/events/%s.png" % n)


func _first_delay() -> float:
	if _forced != &"":
		return 3.0
	return m.rng.randf_range(7.0, 10.0) if level >= 2 else m.rng.randf_range(12.0, 18.0)


func _repeat_delay() -> float:
	if _forced != &"":
		return 6.0
	return m.rng.randf_range(11.0, 16.0) if level >= 2 else m.rng.randf_range(20.0, 28.0)


# ================================================================== queries

func freeze_live() -> bool:
	return id == &"farmer" and phase == &"live" and t < FREEZE_LEN


## The last beat before FREEZE: sensible animals stop fighting now.
func freeze_soon() -> bool:
	return id == &"farmer" and phase == &"warn" and t > float(WARN[&"farmer"]) - 0.7


func freeze_t() -> float:
	return t if freeze_live() else -1.0


func hay_zone() -> Rect2:
	return _zone if id == &"hay_king" and phase == &"live" else Rect2()


## Horizontal pull toward the dinner bell, added to each fighter's velocity.
func force_on(f: Fighter) -> Vector2:
	if id != &"dinner_bell" or phase != &"live" or f.st == Fighter.St.HELD:
		return Vector2.ZERO
	var dx := _bell_pos.x - f.global_position.x
	if absf(dx) < 10.0:
		return Vector2.ZERO
	var target := signf(dx) * minf(absf(dx) * 2.5, 190.0)
	return Vector2((target - f.velocity.x) * 14.0, 0.0)


## Where a falling cow or a chicken stampede threatens this animal: -1/1 to flee that way, 2 to jump, 0 safe.
func danger_for(f: Fighter) -> int:
	if phase != &"live":
		return 0
	if id == &"cow_rain":
		for c in _cows:
			if float(c["gy"]) == INF:
				continue
			var dx := f.global_position.x - float(c["x"])
			if absf(dx) < 30.0 and absf(f.global_position.y - float(c["gy"])) < 30.0:
				return 1 if dx >= 0.0 else -1
	if id == &"stampede" and f.is_on_floor() and absf(f.global_position.y - _floor_y) < 6.0:
		for c in _chicks:
			var ahead := (f.global_position.x - float(c["x"])) * _dir
			if ahead > 0.0 and ahead < 60.0:
				return 2
	return 0


# ================================================================== tick

func _physics_process(delta: float) -> void:
	if puppet:
		# the host sends nothing while the farm is quiet, so no snapshot for a
		# moment means everything went back to normal
		if not _net_quiet and Time.get_ticks_msec() - _net_applied_ms > NET_QUIET_MS:
			net_apply([], [], 0.0)
		queue_redraw()
		_back.queue_redraw()
		return
	_spotted_t = maxf(0.0, _spotted_t - delta)
	_bell_ring = maxf(0.0, _bell_ring - delta)
	if _peek_out:
		_peek = maxf(0.0, _peek - delta * 1.6)
		if _peek <= 0.0:
			_peek_out = false
	if m.phase != Match.Phase.FIGHT:
		if id != &"":
			_abort()
		queue_redraw()
		_back.queue_redraw()
		return
	if id == &"":
		if level <= 0:
			return
		_next -= delta
		if _next <= 0.0:
			_start(_pick())
		queue_redraw()
		_back.queue_redraw()
		return
	t += delta
	if phase == &"warn":
		_tick_warn(delta)
		if t >= float(WARN.get(id, 1.0)):
			_go_live()
	elif phase == &"live":
		_tick_live(delta)
	queue_redraw()
	_back.queue_redraw()


func _pick() -> StringName:
	if _forced != &"":
		return _forced
	var pool: Array[StringName] = []
	for e in GLOBAL:
		pool.append(e)
		if e == &"farmer":
			pool.append(e)
	for e: StringName in STAGE_EXTRA.get(m.stage.id, []):
		pool.append(e)
		pool.append(e)
	if m.stage.id == &"pitch" or m.mode.id == &"mud_wallow":
		pool.erase(&"hay_king")
	var choices := pool.filter(func(e: StringName) -> bool: return e != _last)
	if choices.is_empty():
		choices = pool
	return choices[m.rng.randi() % choices.size()]


func _log(what: String) -> void:
	if Game.autotest.has("autotest"):
		m.event_log.append("EVENT t=%.1f round=%d %s %s" % [m.round_time, Game.round_number, str(id), what])


func _start(ev: StringName) -> void:
	id = ev
	phase = &"warn"
	t = 0.0
	_last = ev
	var info: Array = INFO[ev]
	var sub := str(info[1])
	if ev == &"hay_king" and not m.mode.uses_stocks():
		sub = "Hold the golden hay to be crowned!"
	m.hud.banner(str(info[0]), sub, EVENT_COLOR, float(WARN.get(ev, 1.0)) + 0.4)
	Events.happening.emit(ev, &"warn", {})
	_log("warn")
	match ev:
		&"farmer":
			Audio.sfx("farmer_steps", 0.0)
			_peek_x = 400.0 if m.rng.randf() < 0.5 else 80.0
			var gy := m.stage.ground_below(Vector2(_peek_x, 196.0), 120.0)
			_peek_ground = gy if gy != INF else 250.0
			_peek_out = false
			_caught.clear()
			_caught_n = 0
		&"shuffle":
			Audio.sfx("shuffle", -6.0, 0.8)
		&"dinner_bell":
			_bell_pos = Vector2(m.rng.randf_range(170.0, 310.0), 34.0)
			Audio.sfx("dinner_bell", -2.0)
			_bell_ring = 1.0
		&"hay_king":
			_pick_zone()
			_hay.clear()
		&"chicken_curse":
			Audio.sfx("chicken_curse", -4.0)
		&"lights_out":
			Audio.sfx("lights_out", -6.0, 1.2)
		&"cow_rain":
			Audio.sfx("cow_whistle", -6.0)
			Audio.voice("cow_moo", -6.0)
		&"flood":
			Audio.sfx("flood_rush", -4.0)
		&"stampede":
			_dir = 1 if m.rng.randf() < 0.5 else -1
			_find_floor()
			Audio.loop_start("stampede", "stampede_loop", -8.0)


func _tick_warn(_delta: float) -> void:
	match id:
		&"farmer":
			_peek = minf(1.0, t / 1.2)
		&"lights_out":
			if _dark == null and int(t * 12.0) % 3 == 0:
				Juice.shake(0.02)


func _go_live() -> void:
	phase = &"live"
	t = 0.0
	Events.happening.emit(id, &"start", {})
	_log("start")
	match id:
		&"farmer":
			m.hud.banner("FREEZE!", "Don't. Move. A muscle.", Color("ff5a3a"), FREEZE_LEN)
			Audio.sfx("freeze_sting", 0.0)
			Audio.music_duck(-18.0, FREEZE_LEN + 0.5)
		&"shuffle":
			_do_shuffle()
			_finish()
		&"dinner_bell":
			_bell_ring = DINNER_LEN
		&"chicken_curse":
			_cursed.clear()
			for f in m.fighters:
				if f.is_alive() and f.st != Fighter.St.SPAWN and f.def.id != &"chicken":
					f.polymorph(&"chicken")
					_cursed.append(f)
					m.fx.poof(f.center())
			Audio.voice("chicken_bawk", -2.0)
			Juice.shake(0.3)
		&"lights_out":
			_make_dark()
		&"cow_rain":
			_cow_t = 0.0
		&"flood":
			_flood_top = _flood_level()
			_flood_y = 300.0
			_flood_rect_i = m.stage.waters.size()
			m.stage.waters.append(Rect2(-120.0, _flood_y, 720.0, 600.0))
		&"stampede":
			_chicks.clear()
			for i in 16:
				var x0 := -24.0 - i * 20.0 - m.rng.randf_range(0.0, 10.0) if _dir > 0 else 504.0 + i * 20.0 + m.rng.randf_range(0.0, 10.0)
				var speed := m.rng.randf_range(230.0, 300.0)
				# the run-cycle offset comes in 16 steps so an online mirror gets it exactly
				var ph := mini(int(m.rng.randf_range(0.0, 6.0) / CHICK_PH_STEP), 15) * CHICK_PH_STEP
				_chicks.append({"id": i, "x": x0, "speed": speed, "hit": [], "ph": ph})


func _tick_live(delta: float) -> void:
	match id:
		&"farmer":
			if t >= FREEZE_GRACE and t < FREEZE_LEN:
				for f in m.fighters:
					if _caught_n < MAX_CAUGHT and _is_moving(f):
						_catch(f)
			_tick_caught(delta)
			if t >= FREEZE_LEN and _caught.is_empty():
				m.hud.banner("ALL CLEAR!", "Phew.", Color("8fe07a"), 1.0)
				Audio.sfx("all_clear", -2.0)
				_peek_out = true
				_finish()
		&"dinner_bell":
			if int(t * 2.0) != int((t - delta) * 2.0):
				Audio.sfx("dinner_bell", -10.0, randf_range(0.95, 1.05))
			for p in m.props:
				if is_instance_valid(p) and p.pst == Prop.PSt.FREE:
					p.apply_central_force(Vector2(signf(_bell_pos.x - p.global_position.x) * 260.0 * p.mass, 0.0))
			if t >= DINNER_LEN:
				_finish()
		&"hay_king":
			_tick_hay(delta)
			if t >= HAY_LEN:
				_crown()
				_finish()
		&"chicken_curse":
			if t >= CURSE_LEN:
				_uncurse()
				_finish()
		&"lights_out":
			_update_dark()
			if t >= DARK_LEN:
				_clear_dark()
				Audio.sfx("lights_on", -6.0)
				_finish()
		&"cow_rain":
			_tick_cows(delta)
			if t >= 5.2 and _cows.is_empty():
				_finish()
		&"flood":
			_tick_flood()
			if t >= FLOOD_LEN:
				_clear_flood()
				_finish()
		&"stampede":
			_tick_stampede(delta)
			if _chicks.is_empty() or t > 7.0:
				Audio.loop_stop("stampede")
				_finish()


func _finish() -> void:
	Events.happening.emit(id, &"end", {})
	id = &""
	phase = &""
	t = 0.0
	_next = _repeat_delay()


## Round ended mid-event: put everything back so nothing leaks into the scoreboard.
func _abort() -> void:
	for c in _caught:
		var f: Fighter = c["f"]
		if is_instance_valid(f):
			f.event_lock = false
			f.bagged = false
	_caught.clear()
	_uncurse()
	_clear_dark()
	_clear_flood()
	_cows.clear()
	_chicks.clear()
	Audio.loop_stop("stampede")
	_peek_out = _peek > 0.0
	id = &""
	phase = &""


func _exit_tree() -> void:
	Audio.loop_stop("stampede")


# ================================================================== farmer

func _is_moving(f: Fighter) -> bool:
	if not f.is_alive() or f.event_lock or f.st == Fighter.St.KO or f.st == Fighter.St.HELD or f.st == Fighter.St.SPAWN:
		return false
	var v := f.velocity
	return absf(v.x) > 45.0 or v.y < -70.0


func _catch(f: Fighter) -> void:
	var v0 := f.velocity
	f.event_lock = true
	f.velocity = Vector2.ZERO
	_caught.append({"f": f, "t": 0.0, "pos": f.global_position, "sfx": false})
	_caught_n += 1
	_spotted_t = 0.9
	Audio.sfx("farmer_hey", -2.0)
	m.fx.text_pop(f.center() + Vector2(0, -20), "CAUGHT!", Color("ff5a3a"), true)
	Juice.shake(0.2)
	Events.happening.emit(&"farmer", &"caught", {"slot": f.slot})
	_log("caught %s vel=(%d,%d) st=%d" % [f.def.id, int(v0.x), int(v0.y), f.st])


func _tick_caught(delta: float) -> void:
	var i := 0
	while i < _caught.size():
		var c := _caught[i]
		var f: Fighter = c["f"]
		if not is_instance_valid(f):
			_caught.remove_at(i)
			continue
		c["t"] = float(c["t"]) + delta
		var ct := float(c["t"])
		var p0: Vector2 = c["pos"]
		if ct >= 0.3 and not bool(c["sfx"]):
			c["sfx"] = true
			Audio.sfx("sack_grab", -2.0)
			m.fx.poof(f.center())
			f.bagged = true
		if ct >= 0.45:
			var k := clampf((ct - 0.45) / 0.55, 0.0, 1.0)
			f.global_position = Vector2(p0.x, lerpf(p0.y, -110.0, k * k))
			f.velocity = Vector2.ZERO
		if ct >= 1.0:
			f.event_lock = false
			f.last_hazard_time = m.time
			m.force_ko(f)
			_caught.remove_at(i)
			continue
		i += 1


func _hand_y(c: Dictionary) -> float:
	var f: Fighter = c["f"]
	var ct := float(c["t"])
	var top := f.global_position.y - f.body_h() - 2.0
	if ct < 0.3:
		var k := ct / 0.3
		return lerpf(-60.0, top, 1.0 - (1.0 - k) * (1.0 - k))
	return top


# ================================================================== shuffle

func _do_shuffle() -> void:
	var fs: Array[Fighter] = []
	for f in m.fighters:
		if f.is_alive() and f.st != Fighter.St.SPAWN and f.st != Fighter.St.HELD and not f.event_lock:
			fs.append(f)
	if fs.size() < 2:
		return
	var spots: Array[Vector2] = []
	for f in fs:
		spots.append(f.global_position)
	# rotate by a random non-zero offset so nobody stays put
	var off := 1 + m.rng.randi() % (fs.size() - 1)
	for i in fs.size():
		var f := fs[i]
		m.fx.poof(f.center())
		f.global_position = spots[(i + off) % fs.size()]
		f.velocity = Vector2.ZERO
		f.invuln = maxf(f.invuln, 0.3)
		m.fx.poof(f.center())
		m.fx.sparkle(f.center(), Const.GOLD)
	Audio.sfx("shuffle", -2.0)
	Juice.shake(0.25)


# ================================================================== hay king

func _pick_zone() -> void:
	var cands: Array[Rect2] = []
	var widest := Rect2()
	for n in m.stage.nav:
		var r: Rect2 = n["rect"]
		if r.size.x > widest.size.x:
			widest = r
		if r.size.x >= 60.0 and r.position.y > 60.0 and r.position.y < 240.0:
			cands.append(r)
	if cands.is_empty():
		cands.append(widest)
	var w := 56.0
	# never on a trampoline or the bouncy castle: nobody could stand on it
	for attempt in 16:
		var base := cands[m.rng.randi() % cands.size()]
		var cx := m.rng.randf_range(base.position.x + w * 0.5, maxf(base.position.x + w * 0.5, base.end.x - w * 0.5))
		_zone = Rect2(cx - w * 0.5, base.position.y - 3.0, w, 4.0)
		var clear := true
		for bn in m.stage.bounces:
			if (bn["rect"] as Rect2).grow(4.0).intersects(_zone):
				clear = false
				break
		if clear:
			return


func _tick_hay(delta: float) -> void:
	var r := _zone.grow_individual(2.0, 10.0, 2.0, 3.0)
	for f in m.fighters:
		if f.is_alive() and f.st != Fighter.St.SPAWN and f.is_on_floor() and r.has_point(f.global_position):
			_hay[f.slot] = float(_hay.get(f.slot, 0.0)) + delta
			if int(t * 6.0) != int((t - delta) * 6.0):
				m.fx.sparkle(f.global_position + Vector2(0, -4), Const.GOLD)


func _crown() -> void:
	var best := -1
	var best_t := 1.0
	for s: int in _hay:
		if float(_hay[s]) > best_t:
			best_t = float(_hay[s])
			best = s
	if best < 0:
		m.hud.banner("NOBODY'S KING", "The hay goes uneaten.", Color(Const.CREAM, 0.9), 1.2)
		_log("no king %s zone=%s" % [str(_hay), str(_zone)])
		return
	var f := m.fighter_for_slot(best)
	if f == null or not f.is_alive():
		return
	f.crowned = true
	if m.mode.uses_stocks():
		f.stocks += 1
		m.fx.text_pop(f.center() + Vector2(0, -24), "+1 LIFE!", Const.GOLD, true)
	else:
		m.fx.text_pop(f.center() + Vector2(0, -24), "HAY KING!", Const.GOLD, true)
	m.fx.confetti(f.center(), 24)
	Audio.sfx("hay_king", -2.0)
	m.hud.banner("%s IS KING OF THE HAY!" % Game.slot_name(best), f.def.display_name, Game.slot_color(best), 1.4)
	Events.happening.emit(&"hay_king", &"crowned", {"slot": best})
	_log("crowned %s %.1fs" % [f.def.id, best_t])


# ================================================================== chicken curse

func _uncurse() -> void:
	for f in _cursed:
		if is_instance_valid(f):
			f.unpolymorph()
			if f.visible:
				m.fx.poof(f.center())
	if not _cursed.is_empty():
		Audio.sfx("chicken_curse", -8.0, 1.3)
	_cursed.clear()


# ================================================================== lights out

func _make_dark() -> void:
	if _dark != null:
		return
	_dark = ColorRect.new()
	_dark.position = Vector2(-20, -20)
	_dark.size = Vector2(520, 310)
	_dark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://src/match/darkness.gdshader")
	_dark.material = mat
	add_child(_dark)
	_update_dark()


func _update_dark() -> void:
	if _dark == null:
		return
	var pts := PackedVector2Array()
	for f in m.fighters:
		if f.visible and f.st != Fighter.St.KO and pts.size() < 8:
			pts.append(f.center())
	while pts.size() < 8:
		pts.append(Vector2(-999, -999))
	var mat := _dark.material as ShaderMaterial
	mat.set_shader_parameter("lights", pts)
	mat.set_shader_parameter("count", 8)
	var flick := 1.0
	if t < 0.4:
		flick = 0.4 if int(t * 20.0) % 2 == 0 else 1.0
	mat.set_shader_parameter("dark", 0.93 * flick)
	mat.set_shader_parameter("radius", 34.0 + sin(t * 7.0) * 1.5)


func _clear_dark() -> void:
	if _dark != null:
		_dark.queue_free()
		_dark = null


# ================================================================== cow rain

func _tick_cows(delta: float) -> void:
	_cow_t -= delta
	if t < 5.0 and _cow_t <= 0.0:
		_cow_t = m.rng.randf_range(0.45, 0.75)
		var x := m.rng.randf_range(30.0, 450.0)
		var alive := m.fighters.filter(func(f: Fighter) -> bool: return f.is_alive() and f.st != Fighter.St.SPAWN)
		if not alive.is_empty() and m.rng.randf() < 0.5:
			x = clampf((alive[m.rng.randi() % alive.size()] as Fighter).global_position.x + m.rng.randf_range(-20.0, 20.0), 30.0, 450.0)
		var gy := m.stage.ground_below(Vector2(x, -20.0), 420.0)
		_cow_n += 1
		_cows.append({"id": _cow_n & 255, "x": x, "gy": gy, "y": -60.0, "vy": 160.0, "delay": 0.9, "rot": m.rng.randf_range(0.0, TAU), "spin": m.rng.randf_range(-6.0, 6.0), "landed": -1.0})
	var i := 0
	while i < _cows.size():
		var c := _cows[i]
		if float(c["landed"]) >= 0.0:
			c["landed"] = float(c["landed"]) + delta
			if float(c["landed"]) > 0.55:
				m.fx.poof(Vector2(float(c["x"]), float(c["gy"]) - 10.0))
				_cows.remove_at(i)
				continue
			i += 1
			continue
		c["delay"] = float(c["delay"]) - delta
		if float(c["delay"]) <= 0.0:
			c["vy"] = float(c["vy"]) + 900.0 * delta
			c["y"] = float(c["y"]) + float(c["vy"]) * delta
			c["rot"] = float(c["rot"]) + float(c["spin"]) * delta
			var gy := float(c["gy"])
			if gy != INF and float(c["y"]) >= gy:
				c["y"] = gy
				c["landed"] = 0.0
				_cow_impact(float(c["x"]), gy)
			elif float(c["y"]) > 330.0:
				_cows.remove_at(i)
				continue
		i += 1


func _cow_impact(x: float, gy: float) -> void:
	var r := Rect2(x - 22.0, gy - 30.0, 44.0, 32.0)
	for f in m.fighters:
		if f.is_alive() and r.intersects(f.hurt_rect()):
			var d := Vector2(signf(f.global_position.x - x) if f.global_position.x != x else 1.0, -1.1).normalized()
			f.receive_hit(-1, 480.0, d, 2, true, f.center(), "cow_impact", 0.06, &"hazard")
	for p in m.props:
		if is_instance_valid(p) and p.pst == Prop.PSt.FREE and r.intersects(p.rect()):
			p.linear_velocity = Vector2(p.linear_velocity.x + m.rng.randf_range(-80.0, 80.0), -320.0)
	Audio.sfx("cow_impact", -2.0)
	Audio.voice("cow_moo", -8.0, randf_range(0.9, 1.2))
	m.fx.dust(Vector2(x, gy), 10)
	m.fx.text_pop(Vector2(x, gy - 30.0), "MOO!", Color.WHITE)
	Juice.shake(0.3)


# ================================================================== flood

## Deep enough to float anyone standing on the main floor (where the animals spawn).
func _flood_level() -> float:
	var floor_y := 0.0
	for s in m.stage.spawns:
		floor_y = maxf(floor_y, s.y)
	if floor_y <= 0.0:
		floor_y = 230.0
	return clampf(floor_y - 14.0, 150.0, 250.0)


func _tick_flood() -> void:
	var target := 300.0
	if t < 1.4:
		target = lerpf(300.0, _flood_top, t / 1.4)
	elif t < FLOOD_LEN - 1.4:
		target = _flood_top + sin(t * 2.0) * 2.0
	else:
		target = lerpf(_flood_top, 300.0, (t - (FLOOD_LEN - 1.4)) / 1.4)
	_flood_y = target
	if _flood_rect_i >= 0 and _flood_rect_i < m.stage.waters.size():
		m.stage.waters[_flood_rect_i] = Rect2(-120.0, _flood_y, 720.0, 600.0)


func _clear_flood() -> void:
	if _flood_rect_i >= 0 and _flood_rect_i < m.stage.waters.size():
		m.stage.waters.remove_at(_flood_rect_i)
	_flood_rect_i = -1
	_flood_y = 300.0


# ================================================================== stampede

func _find_floor() -> void:
	var best := Rect2()
	for n in m.stage.nav:
		var r: Rect2 = n["rect"]
		if r.position.y > 150.0 and r.size.x > best.size.x:
			best = r
	_floor_y = best.position.y if best.size.x > 0.0 else 230.0


func _tick_stampede(delta: float) -> void:
	var i := 0
	while i < _chicks.size():
		var c := _chicks[i]
		c["x"] = float(c["x"]) + _dir * float(c["speed"]) * delta
		var x := float(c["x"])
		var r := Rect2(x - 7.0, _floor_y - 12.0, 14.0, 12.0)
		var hit: Array = c["hit"]
		for f in m.fighters:
			if f.is_alive() and not f in hit and r.intersects(f.hurt_rect()):
				hit.append(f)
				f.receive_hit(-1, 250.0, Vector2(_dir * 0.8, -0.6).normalized(), 1, false, f.center(), "peck", 0.03, &"hazard")
		if (_dir > 0 and x > 520.0) or (_dir < 0 and x < -40.0):
			_chicks.remove_at(i)
			continue
		i += 1


# ================================================================== drawing

func _frame(tex_name: String, idx: int, count: int) -> Dictionary:
	var tx: Texture2D = _tex.get(tex_name)
	if tx == null:
		return {}
	var w := tx.get_width() / count
	return {"tex": tx, "src": Rect2(w * idx, 0, w, tx.get_height())}


func _draw_back() -> void:
	if _peek <= 0.0:
		return
	var fr := 0
	if _spotted_t > 0.0:
		fr = 3
	elif id == &"farmer" and phase == &"live":
		fr = 1 + int(t * 2.0) % 2
	var e := 1.0 - (1.0 - _peek) * (1.0 - _peek)
	var d := _frame("farmer_peek", fr, 4)
	if d.is_empty():
		var top := 270.0 - 96.0 * e
		_back.draw_rect(Rect2(_peek_x - 40.0, top, 80.0, 96.0), Color("c98f63"))
		_back.draw_rect(Rect2(_peek_x - 52.0, top - 8.0, 104.0, 14.0), Color("e0c060"))
		_back.draw_rect(Rect2(_peek_x - 16.0, top + 30.0, 8.0, 8.0), Const.INK)
		_back.draw_rect(Rect2(_peek_x + 8.0, top + 30.0, 8.0, 8.0), Const.INK)
		return
	var src: Rect2 = d["src"]
	# rises from behind the farm until his hat, eyes and shoulders clear the ground line
	var hidden_y := _peek_ground + 8.0
	var shown_y := _peek_ground - 74.0
	var pos := Vector2(_peek_x - src.size.x * 0.5, lerpf(hidden_y, shown_y, e))
	_back.draw_texture_rect_region(d["tex"], Rect2(pos.round(), src.size), src)


# ---------------------------------------------------------------- online mirror
## Host: what the current Happening looks like (Net snapshots). Client:
## net_setup makes a puppet that only draws; net_apply shows the host's.
## One small byte buffer, or [] while the farm is quiet (no event, no crown,
## nothing fading out; the puppet then clears itself after NET_QUIET_MS):
##   u8  event | phase << 4
##   u8  crowned slots (bits 0-3) | farmer peeking 16 | flood 32 | dark 64 | spotted 128
##   half t (when an event runs), then the blocks the flags and the event ask for.
## Positions are 1/16 px fixed point (net_put_px, shared with the modes).
const NET_IDS: Array[StringName] = [&"", &"farmer", &"shuffle", &"dinner_bell", &"hay_king", &"chicken_curse",
	&"lights_out", &"cow_rain", &"flood", &"stampede"]
const NET_PHASES: Array[StringName] = [&"", &"warn", &"live"]
## Chicks further off-screen than this are not drawn, so not sent.
const NET_CHICK_X := Vector2(-60.0, 540.0)
## A stampede chick's run-cycle offset (0..6 frames) in 16 steps.
const CHICK_PH_STEP := 0.375

## Client: how long without a Happenings snapshot means the farm went quiet.
const NET_QUIET_MS := 120

var puppet := false
## Client: the host's crowned slots (fighter puppets do not carry `crowned`).
var _crown_mask := 0
var _net_applied_ms := 0
var _net_quiet := true
## Host: ids so a client can blend each cow and chick between two snapshots.
var _cow_n := 0


func net_setup(p_m: Match) -> void:
	puppet = true
	setup(p_m)


static func net_put_px(b: StreamPeerBuffer, v: float) -> void:
	b.put_16(clampi(roundi(v * 16.0), -32768, 32767))


static func net_get_px(r: StreamPeerBuffer) -> float:
	return r.get_16() / 16.0


func net_pack() -> Array:
	var b := StreamPeerBuffer.new()
	var ev := maxi(0, NET_IDS.find(id))
	b.put_u8(ev | maxi(0, NET_PHASES.find(phase)) << 4)
	var flags := 0
	for f in m.fighters:
		if f.crowned and f.slot < 4:
			flags |= 1 << f.slot
	if _peek > 0.0:
		flags |= 16
	if _flood_y < 299.0:
		flags |= 32
	if _dark != null:
		flags |= 64
	if _spotted_t > 0.0:
		flags |= 128
	if ev == 0 and flags == 0:
		# a quiet farm: nothing at all (the puppet clears itself, see _physics_process)
		return []
	b.put_u8(flags)
	if ev != 0:
		b.put_half(t)
	if _peek > 0.0:
		b.put_u8(clampi(int(_peek * 255.0), 1, 255))
		net_put_px(b, _peek_x)
		net_put_px(b, _peek_ground)
	if _flood_y < 299.0:
		net_put_px(b, _flood_y)
	match id:
		&"farmer":
			b.put_u8(_caught.size())
			for c in _caught:
				var fv: Variant = c["f"]
				b.put_u8((fv as Fighter).slot if is_instance_valid(fv) else 255)
				b.put_u8(clampi(int(float(c["t"]) * 200.0), 0, 255))
		&"dinner_bell":
			net_put_px(b, _bell_pos.x)
			net_put_px(b, _bell_pos.y)
			b.put_u8(1 if _bell_ring > 0.0 else 0)
		&"hay_king":
			net_put_px(b, _zone.position.x)
			net_put_px(b, _zone.position.y)
			b.put_u8(clampi(int(_zone.size.x), 0, 255))
			b.put_u8(clampi(int(_zone.size.y), 0, 255))
			var mask := 0
			for s in Const.MAX_PLAYERS:
				if _hay.has(s):
					mask |= 1 << s
			b.put_u8(mask)
			for s in Const.MAX_PLAYERS:
				if _hay.has(s):
					b.put_u16(clampi(roundi(float(_hay[s]) / HAY_LEN * 65535.0), 0, 65535))
		&"cow_rain":
			# per cow: id (5 bits) | waiting 32 | landed 64 | falls forever 128,
			# x, y, ground (unless it falls forever), spin in 1/256 turns: 7-9 bytes
			b.put_u8(_cows.size())
			for c in _cows:
				var gy := float(c["gy"])
				var cf := (1 if float(c["delay"]) > 0.0 else 0) | (2 if float(c["landed"]) >= 0.0 else 0) | (4 if gy == INF else 0)
				b.put_u8((int(c.get("id", 0)) & 31) | cf << 5)
				net_put_px(b, float(c["x"]))
				net_put_px(b, float(c["y"]))
				if gy != INF:
					net_put_px(b, gy)
				b.put_u8(int(wrapf(float(c["rot"]), 0.0, TAU) / TAU * 256.0) & 255)
		&"stampede":
			# a bit per chick on screen, then x (1/4 px from -64) | run phase << 12: 2 bytes a chick
			b.put_8(_dir)
			net_put_px(b, _floor_y)
			var mask := 0
			for c in _chicks:
				var x := float(c["x"])
				if x > NET_CHICK_X.x and x < NET_CHICK_X.y:
					mask |= 1 << (int(c.get("id", 0)) & 15)
			b.put_u16(mask)
			for i in 16:
				if mask & (1 << i) == 0:
					continue
				for c in _chicks:
					if int(c.get("id", 0)) == i:
						var xq := clampi(roundi((float(c["x"]) + 64.0) * 4.0), 0, 4095)
						var pq := clampi(roundi(float(c["ph"]) / CHICK_PH_STEP), 0, 15)
						b.put_u16(xq | pq << 12)
						break
	return [b.data_array]


## Client: read one snapshot's buffer into plain values.
func _net_read(a: Array) -> Dictionary:
	var s := {"id": &"", "phase": &"", "t": 0.0, "crown": 0, "dark": false, "spotted": false,
		"peek": 0.0, "flood": 300.0}
	if a.is_empty() or not a[0] is PackedByteArray:
		return s
	var r := StreamPeerBuffer.new()
	r.data_array = a[0]
	if r.get_size() < 2:
		return s
	var head := r.get_u8()
	var ev := head & 15
	s["id"] = NET_IDS[ev] if ev < NET_IDS.size() else &""
	s["phase"] = NET_PHASES[mini(head >> 4, NET_PHASES.size() - 1)]
	var flags := r.get_u8()
	s["crown"] = flags & 15
	s["dark"] = flags & 64 != 0
	s["spotted"] = flags & 128 != 0
	if ev != 0:
		s["t"] = r.get_half()
	if flags & 16:
		s["peek"] = r.get_u8() / 255.0
		s["peek_x"] = net_get_px(r)
		s["peek_ground"] = net_get_px(r)
	if flags & 32:
		s["flood"] = net_get_px(r)
	match StringName(s["id"]):
		&"farmer":
			var cs := {}
			for i in r.get_u8():
				var slot := r.get_u8()
				cs[slot] = r.get_u8() / 200.0
			s["caught"] = cs
		&"dinner_bell":
			var bx := net_get_px(r)
			var by := net_get_px(r)
			s["bell"] = Vector2(bx, by)
			s["ring"] = r.get_u8() != 0
		&"hay_king":
			var zx := net_get_px(r)
			var zy := net_get_px(r)
			var zw := r.get_u8()
			var zh := r.get_u8()
			s["zone"] = Rect2(zx, zy, zw, zh)
			var mask := r.get_u8()
			var hay := {}
			for slot in Const.MAX_PLAYERS:
				if mask & (1 << slot):
					hay[slot] = r.get_u16() / 65535.0 * HAY_LEN
			s["hay"] = hay
		&"cow_rain":
			var cows := {}
			var order: Array[int] = []
			for i in r.get_u8():
				var head2 := r.get_u8()
				var cid := head2 & 31
				var cf := head2 >> 5
				var x := net_get_px(r)
				var y := net_get_px(r)
				var gy := INF if cf & 4 else net_get_px(r)
				var rot := r.get_u8() / 256.0 * TAU
				cows[cid] = {"x": x, "y": y, "gy": gy, "rot": rot,
					"delay": 1.0 if cf & 1 else 0.0, "landed": 0.0 if cf & 2 else -1.0}
				order.append(cid)
			s["cows"] = cows
			s["cow_order"] = order
		&"stampede":
			s["dir"] = r.get_8()
			s["floor"] = net_get_px(r)
			var chicks := {}
			var corder: Array[int] = []
			var mask := r.get_u16()
			for i in 16:
				if mask & (1 << i) == 0:
					continue
				var v := r.get_u16()
				chicks[i] = {"x": (v & 4095) / 4.0 - 64.0, "ph": (v >> 12) * CHICK_PH_STEP}
				corder.append(i)
			s["chicks"] = chicks
			s["chick_order"] = corder
	return s


## Client: show snapshot a, blending anything that moves toward b by k.
func net_apply(a: Array, b: Array, k: float) -> void:
	_net_applied_ms = Time.get_ticks_msec()
	_net_quiet = a.is_empty()
	var sa := _net_read(a)
	var sb := _net_read(b)
	id = sa["id"]
	phase = sa["phase"]
	var same: bool = sb["id"] == id and sb["phase"] == phase
	t = lerpf(float(sa["t"]), float(sb["t"]), k) if same else float(sa["t"])
	_crown_mask = int(sa["crown"])
	_spotted_t = 1.0 if sa["spotted"] else 0.0
	# the farmer behind the farm: rising, peeking, sinking back
	var pa := float(sa["peek"])
	var pb := float(sb["peek"])
	_peek = lerpf(pa, pb, k) if pa > 0.0 or pb > 0.0 else 0.0
	var pk: Dictionary = sa if sa.has("peek_x") else sb
	if pk.has("peek_x"):
		_peek_x = float(pk["peek_x"])
		_peek_ground = float(pk["peek_ground"])
	_flood_y = lerpf(float(sa["flood"]), float(sb["flood"]), k)
	if _flood_y >= 299.0 and float(sa["flood"]) >= 299.0:
		_flood_y = 300.0
	_caught.clear()
	_cows.clear()
	_chicks.clear()
	_hay.clear()
	match id:
		&"farmer":
			var ca: Dictionary = sa.get("caught", {})
			var cb: Dictionary = sb.get("caught", {}) if same else {}
			for slot: int in ca:
				var f := m.fighter_for_slot(slot)
				if f != null:
					var ct := float(ca[slot])
					if cb.has(slot):
						ct = lerpf(ct, float(cb[slot]), k)
					_caught.append({"f": f, "t": ct, "pos": f.global_position, "sfx": true})
		&"dinner_bell":
			_bell_pos = sa["bell"]
			_bell_ring = 1.0 if sa["ring"] else 0.0
		&"hay_king":
			_zone = sa["zone"]
			var ha: Dictionary = sa["hay"]
			var hb: Dictionary = sb.get("hay", {}) if same else {}
			for slot: int in ha:
				_hay[slot] = lerpf(float(ha[slot]), float(hb[slot]), k) if hb.has(slot) else float(ha[slot])
		&"cow_rain":
			var cwa: Dictionary = sa["cows"]
			var cwb: Dictionary = sb.get("cows", {}) if same else {}
			for cid: int in sa["cow_order"]:
				var c: Dictionary = (cwa[cid] as Dictionary).duplicate()
				if cwb.has(cid):
					var nb: Dictionary = cwb[cid]
					if float(c["delay"]) <= 0.0 and float(nb["delay"]) <= 0.0:
						c["y"] = lerpf(float(c["y"]), float(nb["y"]), k)
						if float(c["landed"]) < 0.0 and float(nb["landed"]) < 0.0:
							c["rot"] = lerp_angle(float(c["rot"]), float(nb["rot"]), k)
				_cows.append(c)
		&"stampede":
			_dir = int(sa["dir"])
			_floor_y = float(sa["floor"])
			var cha: Dictionary = sa["chicks"]
			var chb: Dictionary = sb.get("chicks", {}) if same else {}
			for cid: int in sa["chick_order"]:
				var c: Dictionary = (cha[cid] as Dictionary).duplicate()
				if chb.has(cid):
					c["x"] = lerpf(float(c["x"]), float((chb[cid] as Dictionary)["x"]), k)
				_chicks.append(c)
	# LIGHTS OUT: the same shader overlay, its pools of light on the puppets
	if bool(sa["dark"]):
		if _dark == null:
			_make_dark()
		_update_dark()
	elif _dark != null:
		_clear_dark()
	queue_redraw()
	_back.queue_redraw()


func _draw() -> void:
	match id:
		&"farmer":
			for c in _caught:
				_draw_hand(c)
		&"dinner_bell":
			var fr := 1 if _bell_ring > 0.0 and int(Time.get_ticks_msec() / 90) % 2 == 0 else 0
			draw_line(Vector2(_bell_pos.x, -4.0), _bell_pos + Vector2(0, -12), Const.INK, 1.0)
			var d := _frame("dinner_bell", fr, 2)
			if d.is_empty():
				draw_rect(Rect2(_bell_pos - Vector2(8, 10), Vector2(16, 20)), Const.GOLD)
			else:
				var src: Rect2 = d["src"]
				draw_texture_rect_region(d["tex"], Rect2((_bell_pos - src.size * 0.5).round(), src.size), src)
			if phase == &"live":
				for i in 3:
					var a := t * 4.0 + i * TAU / 3.0
					draw_rect(Rect2(_bell_pos + Vector2(cos(a) * 16.0, sin(a) * 5.0 + 6.0), Vector2(2, 1)), Const.GOLD)
		&"hay_king":
			_draw_hay()
		&"cow_rain":
			_draw_cows()
		&"stampede":
			_draw_chicks()
	if _flood_y < 299.0:
		var top := _flood_y
		draw_rect(Rect2(-20, top, 520, 300.0 - top + 20.0), Color(0.35, 0.62, 0.9, 0.38))
		for x in range(0, 480, 6):
			var wy := top + sin(x * 0.2 + Time.get_ticks_msec() * 0.004) * 1.5
			draw_rect(Rect2(x, roundf(wy), 4, 1), Color(0.85, 0.95, 1.0, 0.75))
	if id == &"lights_out" and _dark != null:
		for f in m.fighters:
			if f.visible and f.st != Fighter.St.KO:
				var hp := f.center() + Vector2(f.facing * 3.0, -f.body_h() * 0.25)
				var d2 := _frame("eyes_dark", 0, 1)
				if d2.is_empty():
					draw_rect(Rect2(hp.round() + Vector2(-3, 0), Vector2(2, 1)), Color("fff27a"))
					draw_rect(Rect2(hp.round() + Vector2(1, 0), Vector2(2, 1)), Color("fff27a"))
				else:
					var s: Rect2 = d2["src"]
					draw_texture_rect_region(d2["tex"], Rect2((hp - s.size * 0.5).round(), s.size), s)
	for f in m.fighters:
		var crowned := f.crowned if not puppet else (_crown_mask >> f.slot) & 1 == 1
		if crowned and f.visible and f.st != Fighter.St.KO:
			var cp := f.global_position + Vector2(0, -f.body_h() - 10.0 + sin(Time.get_ticks_msec() * 0.006) * 1.0)
			var d3 := _frame("hay_crown", 0, 1)
			if d3.is_empty():
				draw_rect(Rect2(cp.round() - Vector2(6, 3), Vector2(12, 5)), Const.GOLD)
			else:
				var s3: Rect2 = d3["src"]
				draw_texture_rect_region(d3["tex"], Rect2((cp - s3.size * 0.5).round(), s3.size), s3)


func _draw_hand(c: Dictionary) -> void:
	var f: Fighter = c["f"]
	if not is_instance_valid(f):
		return
	var ct := float(c["t"])
	var y := _hand_y(c)
	if ct >= 0.45:
		y = f.global_position.y - f.body_h() - 2.0
	var closed := ct >= 0.3
	var d := _frame("farmer_hand", 1 if closed else 0, 2)
	if d.is_empty():
		draw_rect(Rect2(Vector2(f.global_position.x - 10.0, y - 40.0), Vector2(20, 40)), Color("c98f63"))
		return
	var src: Rect2 = d["src"]
	var pos := Vector2(f.global_position.x - src.size.x * 0.5, y - src.size.y + (14.0 if closed else 6.0))
	# the plaid sleeve reaching down from off-screen, as wide as the cuff
	var arm := Rect2(f.global_position.x - 12.0, -20.0, 24.0, pos.y + 22.0)
	draw_rect(arm.grow_individual(1.0, 0.0, 1.0, 0.0), Const.INK)
	draw_rect(arm, Color("d8352b"))
	for k in range(int(arm.position.y), int(arm.end.y), 6):
		draw_rect(Rect2(arm.position.x, k, arm.size.x, 1.0), Color("a82620"))
	draw_rect(Rect2(arm.get_center().x - 1.0, arm.position.y, 2.0, arm.size.y), Color("a82620"))
	if closed:
		var sd := _frame("farmer_sack", 0, 1)
		var sp := Vector2(f.global_position.x, f.global_position.y - f.body_h() * 0.5)
		if sd.is_empty():
			draw_rect(Rect2(sp - Vector2(10, 10), Vector2(20, 20)), Color("b08a5a"))
		else:
			var ss: Rect2 = sd["src"]
			draw_texture_rect_region(sd["tex"], Rect2((sp - ss.size * 0.5).round(), ss.size), ss)
	draw_texture_rect_region(d["tex"], Rect2(pos.round(), src.size), src)


func _draw_hay() -> void:
	if phase != &"live" and phase != &"warn":
		return
	var pulse := 0.5 + 0.5 * sin(t * 6.0)
	var col_r := Rect2(_zone.position.x + 4.0, _zone.position.y - 60.0, _zone.size.x - 8.0, 60.0)
	draw_rect(col_r, Color(1.0, 0.85, 0.3, 0.08 + 0.08 * pulse))
	var d := _frame("hay_zone", 0, 1)
	if d.is_empty():
		draw_rect(_zone, Const.GOLD)
	else:
		var src: Rect2 = d["src"]
		draw_texture_rect_region(d["tex"], Rect2(Vector2(_zone.get_center().x - src.size.x * 0.5, _zone.position.y - src.size.y + 5.0).round(), src.size), src)
	if phase == &"live":
		var y := _zone.position.y - 70.0
		var k := 0
		for s in Const.MAX_PLAYERS:
			if not _hay.has(s):
				continue
			var w := clampf(float(_hay[s]) / HAY_LEN, 0.0, 1.0) * 40.0
			var bx := _zone.get_center().x - 20.0
			draw_rect(Rect2(bx - 1.0, y + k * 5.0 - 1.0, 42.0, 4.0), Const.INK)
			draw_rect(Rect2(bx, y + k * 5.0, w, 2.0), Game.slot_color(s))
			k += 1
		var left := HAY_LEN - t
		TextDraw.centered(self, Art.font_small, _zone.get_center().x, y - 4.0, "%d" % ceili(left), 8, Const.GOLD)


func _draw_cows() -> void:
	var sf := Art.fighter_frames(&"cow") if Art.has_sheet(&"cow") else null
	for c in _cows:
		var gy := float(c["gy"])
		var x := float(c["x"])
		if gy != INF and float(c["landed"]) < 0.0:
			var k := clampf(1.0 - (gy - float(c["y"])) / 320.0, 0.2, 1.0)
			var d := _frame("shadow", 0, 1)
			if d.is_empty():
				draw_rect(Rect2(x - 12.0 * k, gy - 2.0, 24.0 * k, 3.0), Color(0, 0, 0, 0.45))
			else:
				var src: Rect2 = d["src"]
				var sz := src.size * Vector2(k, 1.0)
				draw_texture_rect_region(d["tex"], Rect2(Vector2(x - sz.x * 0.5, gy - sz.y + 1.0).round(), sz), src)
		if float(c["delay"]) > 0.0:
			continue
		var y := float(c["y"])
		if sf != null:
			var anim := &"dizzy" if float(c["landed"]) >= 0.0 else &"tumble"
			var tex := sf.get_frame_texture(anim, int(Time.get_ticks_msec() / 120) % sf.get_frame_count(anim))
			var origin := Art.sheet_origin(&"cow")
			var rot := 0.0 if float(c["landed"]) >= 0.0 else float(c["rot"])
			draw_set_transform(Vector2(x, y - 8.0).round(), rot, Vector2.ONE)
			draw_texture(tex, -origin + Vector2(0, 8.0))
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		else:
			draw_rect(Rect2(x - 12.0, y - 16.0, 24.0, 16.0), Color.WHITE)


func _draw_chicks() -> void:
	var sf := Art.fighter_frames(&"chicken") if Art.has_sheet(&"chicken") else null
	var origin := Art.sheet_origin(&"chicken") if sf != null else Vector2.ZERO
	for c in _chicks:
		var x := float(c["x"])
		if x < -30.0 or x > 510.0:
			continue
		if sf != null:
			var n := sf.get_frame_count(&"run")
			var tex := sf.get_frame_texture(&"run", int(t * 14.0 + float(c["ph"])) % n)
			draw_set_transform(Vector2(x, _floor_y).round(), 0.0, Vector2(_dir, 1.0))
			draw_texture(tex, -origin)
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		else:
			draw_rect(Rect2(x - 5.0, _floor_y - 10.0, 10.0, 10.0), Color.WHITE)
	if phase == &"warn" or t < 1.0:
		var ax := 12.0 if _dir > 0 else 468.0
		var blink := int(Time.get_ticks_msec() / 150) % 2 == 0
		if blink:
			TextDraw.centered(self, Art.font_big, ax, _floor_y - 20.0, ">>" if _dir > 0 else "<<", 8, Color("ff5a3a"))
