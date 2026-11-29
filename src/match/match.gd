class_name Match
extends Node2D
## One match: a series of short rounds on rotating stages. Each round is
## last-animal-standing with a few stocks. First to N round wins takes it.

enum Phase { INTRO, FIGHT, ROUND_OVER, SCOREBOARD, PERKS, DONE }

const STAGES := {
	&"barnyard": preload("res://src/stage/stage_barnyard.gd"),
	&"hayloft": preload("res://src/stage/stage_hayloft.gd"),
	&"pigpen": preload("res://src/stage/stage_pigpen.gd"),
	&"windmill": preload("res://src/stage/stage_windmill.gd"),
	&"duckpond": preload("res://src/stage/stage_duckpond.gd"),
	&"fair": preload("res://src/stage/stage_fair.gd"),
	&"tornado": preload("res://src/stage/stage_tornado.gd"),
	&"cropcircle": preload("res://src/stage/stage_cropcircle.gd"),
	&"coop": preload("res://src/stage/stage_coop.gd"),
	&"silo": preload("res://src/stage/stage_silo.gd"),
	&"orchard": preload("res://src/stage/stage_orchard.gd"),
	&"wagon": preload("res://src/stage/stage_wagon.gd"),
	&"frozen": preload("res://src/stage/stage_frozen.gd"),
	&"pumpkins": preload("res://src/stage/stage_pumpkins.gd"),
	&"pitch": preload("res://src/stage/stage_pitch.gd"),
}
const STAGE_ORDER: Array[StringName] = [&"barnyard", &"hayloft", &"pigpen", &"windmill", &"duckpond", &"fair", &"tornado", &"cropcircle",
	&"coop", &"silo", &"orchard", &"wagon", &"frozen", &"pumpkins"]
const RESPAWN_DELAY := 1.3
const KO_CREDIT := 5.0
const INTRO_LEN := 3.4
const PROP_INTERVALS := [0.0, 8.5, 5.0, 2.4]
## Group-framing camera: max zoom, room around the fighters, ease rate.
const CAM_MAX_ZOOM := 1.3
const CAM_MARGIN := Vector2(70.0, 50.0)
const CAM_HUD_STRIP := 22.0
const CAM_EASE := 2.5
const PROP_MAXES := [0, 5, 7, 10]
## With round modifiers on Some, this share of rounds is a plain CLASSIC ROUND.
const CLASSIC_CHANCE := 0.35

const MODIFIERS: Array[Dictionary] = [
	{"id": &"low_grav", "name": "MOON PASTURE", "desc": "Low gravity. Big air. Bigger falls.", "gravity": 0.55},
	{"id": &"butter", "name": "BUTTER FLOORS", "desc": "Every floor is slippery.", "slip": true},
	{"id": &"heavy_hitters", "name": "HEAVY HITTERS", "desc": "Knockback is way up.", "kb": 1.4},
	{"id": &"one_hit", "name": "ONE-HIT WONDERS", "desc": "Every hit is a home run.", "kb": 2.1},
	{"id": &"egg_rain", "name": "EGG RAIN", "desc": "The sky is falling. It is eggs.", "egg_rain": true},
	{"id": &"tiny", "name": "TINY TUSSLE", "desc": "Everyone is small and light.", "size": 0.72, "weight": 0.8},
	{"id": &"big", "name": "BIG BOYS", "desc": "Everyone is huge and hard to move.", "size": 1.3, "weight": 1.2},
	{"id": &"prop_storm", "name": "PROP STORM", "desc": "Farm junk everywhere.", "prop_interval": 1.4, "prop_max": 11},
	{"id": &"mirror", "name": "MIRROR MATCH", "desc": "Everyone is the same animal.", "mirror": true},
	{"id": &"junk_fight", "name": "JUNK FIGHT", "desc": "Hits barely shove. Thrown junk hits twice as hard.", "attack_kb": 0.35, "prop_kb": 2.0, "prop_interval": 1.2, "prop_max": 12},
	{"id": &"hyper", "name": "HYPER HOOVES", "desc": "Everything moves faster.", "time_scale": 1.25},
	{"id": &"reverse", "name": "REVERSE DAY", "desc": "Left is right. Right is left. Good luck.", "reverse": true},
	{"id": &"bouncy", "name": "BOUNCY FLOORS", "desc": "Every floor is a trampoline.", "bouncy": true},
	{"id": &"balloons", "name": "BALLOON PARTY", "desc": "Only balloons fall from the sky. Float!", "prop_only": &"balloon", "prop_interval": 2.0, "prop_max": 8},
	{"id": &"hot_eggs", "name": "HOT EGG HUNT", "desc": "Every egg is about to explode.", "prop_only": &"hot_egg", "prop_interval": 3.0, "prop_max": 5},
]

var time := 0.0
var fighting := false
var phase: int = Phase.INTRO
var rng := RandomNumberGenerator.new()
var stage: Stage
var fighters: Array[Fighter] = []
var props: Array[Prop] = []
var hittables: Array = []
var clouds: Array = []
var fx: FxLayer
var hud: MatchHud
var camera: Camera2D
var world: Node2D
var kb_mult := 1.0
var gravity_mult := 1.0
var speed_mult := 1.0
var rattle_mult := 1.0
var weight_mult := 1.0
var attack_kb_mult := 1.0
var prop_kb_mult := 1.0
var prop_interval := 8.5
var prop_max := 5
var round_time := 0.0
var sudden := false
var modifier: Dictionary = {}
var mode: ModeRules
## True when Animal Shuffle handed out new animals this round.
var shuffled := false
var happenings: Happenings
var _time_up_done := false
var round_winner := -1
var round_winner_team := -1
var is_draw := false
var first_blood := false
var ko_order: Array[int] = []

var _prop_t := 3.0
var _egg_t := 0.0
var _stage_history: Array[StringName] = []
var _last_modifier: StringName = &""
var _respawns: Array[Dictionary] = []
var _phase_t := 0.0
var _countdown_step := -1
var _pending_end := false
var _sim_report_t := 0.0
var _shot_t := 0.0
var _shot_n := 0
var _round_log: Array[String] = []
var _last_ko_pos := Vector2(-1, -1)
var _last_ko_time := -100.0
var _cam_tw: Tween
## Group framing (see _group_camera). FrontEnd turns it off: the barn is one fixed room.
var group_camera := true
var _picker: PerkPicker
## Online: this round's setup as the host chose it (sent to clients).
var net_round: Dictionary = {}
## Online client: host prop id -> local puppet.
var _net_props: Dictionary = {}
var _pause: PauseMenu
## Autotest only: signature moves used per slot, and Barnyard Happenings seen.
var special_log: Dictionary = {}
var event_log: Array[String] = []


func _ready() -> void:
	if Game.autotest.has("seed"):
		rng.seed = int(Game.autotest["seed"])
	else:
		rng.randomize()
	world = Node2D.new()
	add_child(world)
	fx = FxLayer.new()
	add_child(fx)
	camera = Camera2D.new()
	camera.position = Const.VIEW * 0.5
	camera.anchor_mode = Camera2D.ANCHOR_MODE_DRAG_CENTER
	add_child(camera)
	camera.make_current()
	hud = MatchHud.new()
	add_child(hud)
	hud.setup(self)
	_pause = PauseMenu.new()
	add_child(_pause)
	_pause.setup(self)
	if Net.mirroring():
		# an online client draws the host's match: no rolls, no rules of its own
		mode = ModeRules.create(str(Game.rules.get("mode", "ffa")))
		mode.setup(self)
		Announcer.set_match(self)
		mirror_round()
		return
	Game.new_match_stats()
	Game.round_mode = ""
	mode = ModeRules.create(str(Game.rules.get("mode", "ffa")))
	mode.setup(self)
	Announcer.set_match(self)
	start_round()


func _exit_tree() -> void:
	if mode != null and not Net.mirroring():
		mode.cleanup()
	Announcer.set_match(null)
	Audio.stop_all_loops()
	Juice.reset()


# ================================================================== rounds

func start_round() -> void:
	Game.round_number += 1
	if _picker != null and is_instance_valid(_picker):
		_picker.queue_free()
	_picker = null
	if mode != null and Game.round_number > 1:
		mode.cleanup()
	if str(Game.rules.get("mode", "ffa")) == "party":
		var pool: Array = Game.PARTY_MODES.filter(func(x: String) -> bool: return x != Game.round_mode)
		Game.round_mode = str(pool[rng.randi() % pool.size()])
		mode = ModeRules.create(Game.round_mode)
		mode.setup(self)
	if _cam_tw != null and _cam_tw.is_valid():
		_cam_tw.kill()
	camera.zoom = Vector2.ONE
	camera.position = Const.VIEW * 0.5
	_time_up_done = false
	for c in world.get_children():
		c.queue_free()
	fighters.clear()
	props.clear()
	hittables.clear()
	clouds.clear()
	Audio.loop_stop("stink")
	fx.clear_all()
	_respawns.clear()
	ko_order.clear()
	round_winner = -1
	round_winner_team = -1
	is_draw = false
	sudden = false
	round_time = 0.0
	first_blood = false
	_pending_end = false
	Juice.reset()
	shuffled = false
	_apply_modifier(_pick_modifier())
	var sid := _pick_stage()
	stage = (STAGES[sid] as GDScript).new() as Stage
	stage.hazards_on = mode.allow_hazards()
	world.add_child(stage)
	stage.build(self)
	if modifier.get("hazard_rate", 0.0) > 0.0:
		stage.hazard_rate = float(modifier["hazard_rate"])
	if modifier.get("slip", false):
		for b in stage.blocks:
			var r: Rect2 = b["rect"]
			stage.add_zone(Rect2(r.position.x, r.position.y - 3.0, r.size.x, 4.0), &"slip", Color("fff2a8"))
	if modifier.get("bouncy", false):
		for b in stage.blocks:
			var r2: Rect2 = b["rect"]
			stage.add_bounce(Rect2(r2.position.x, r2.position.y - 2.0, r2.size.x, 3.0), 250.0)
	if int(Game.rules.get("shuffle", 0)) > 0 and Game.round_number > 1:
		_shuffle_animals()
	_spawn_fighters()
	net_round = {"stage": str(sid), "mod": str(modifier.get("id", "")), "shuffled": shuffled,
		"mode": Game.mode_id(), "hazards": stage.hazards_on}
	Net.host_round(net_round)
	var pi := int(Game.rules.get("props", 1))
	prop_interval = float(modifier.get("prop_interval", PROP_INTERVALS[clampi(pi, 0, 3)]))
	prop_max = int(modifier.get("prop_max", PROP_MAXES[clampi(pi, 0, 3)]))
	if not mode.allow_props():
		prop_max = 0
	happenings = Happenings.new()
	world.add_child(happenings)
	happenings.setup(self)
	_prop_t = 2.5 if prop_max > 0 else INF
	for i in 2 if prop_max > 0 else 0:
		spawn_prop(stage.pick_prop_kind(rng), Vector2(stage.random_drop_x(rng), 150.0))
	mode.round_start()
	phase = Phase.INTRO
	_phase_t = 0.0
	_countdown_step = -1
	fighting = false
	Audio.music(stage.music)
	hud.on_round_start()
	Events.round_started.emit(Game.round_number)


func _pick_stage() -> StringName:
	if mode != null and mode.forced_stage() != &"":
		return mode.forced_stage()
	var choice := str(Game.rules.get("stage", "random"))
	if choice != "random" and STAGES.has(StringName(choice)):
		return StringName(choice)
	if Game.autotest.has("stage"):
		return StringName(Game.autotest["stage"])
	var pool: Array[StringName] = []
	for s in STAGE_ORDER:
		if not s in _stage_history:
			pool.append(s)
	if pool.is_empty():
		_stage_history.clear()
		pool = STAGE_ORDER.duplicate()
		if not _stage_history.is_empty():
			pool.erase(_stage_history.back())
	var pick := pool[rng.randi() % pool.size()]
	_stage_history.append(pick)
	return pick


## Round modifiers (Duck Game / Stick Fight style): Off, Some (a share of
## rounds stay classic, and round 1 always does), or Every round (Chaos).
func modifier_level() -> int:
	if Game.is_chaos():
		return 2
	return int(Game.rules.get("modifiers", 1))


func _pick_modifier() -> Dictionary:
	if Game.autotest.has("modifier"):
		for m in MODIFIERS:
			if str(m["id"]) == str(Game.autotest["modifier"]):
				return m
	var level := modifier_level()
	if level <= 0:
		return {}
	if level == 1 and (Game.round_number == 1 or rng.randf() < CLASSIC_CHANCE):
		return {}
	var props_ok := mode == null or mode.allow_props()
	var pool: Array[Dictionary] = []
	for m in MODIFIERS:
		if m["id"] == _last_modifier:
			continue
		if not props_ok and (m.has("prop_only") or m.has("prop_interval") or m.has("egg_rain")):
			continue
		if mode != null and not mode.allow_modifier(m):
			continue
		pool.append(m)
	if pool.is_empty():
		return {}
	var pick: Dictionary = pool[rng.randi() % pool.size()]
	_last_modifier = pick["id"]
	return pick


func _apply_modifier(m: Dictionary) -> void:
	modifier = m
	kb_mult = float(m.get("kb", 1.0))
	gravity_mult = float(m.get("gravity", 1.0))
	rattle_mult = float(m.get("rattle", 1.0))
	weight_mult = float(m.get("weight", 1.0))
	attack_kb_mult = float(m.get("attack_kb", 1.0))
	prop_kb_mult = float(m.get("prop_kb", 1.0))
	speed_mult = 1.0
	Juice.base_time_scale = float(m.get("time_scale", 1.0))


## House rule: from round 2 on, everybody gets a different random animal.
func _shuffle_animals() -> void:
	Game.backup_picks()
	var pool: Array = Const.ANIMALS.duplicate()
	for i in range(pool.size() - 1, 0, -1):
		var j := rng.randi() % (i + 1)
		var tmp = pool[i]
		pool[i] = pool[j]
		pool[j] = tmp
	for s in Game.active_slots():
		var p: Dictionary = Game.players[s]
		var pick: StringName = pool[0]
		for a in pool:
			if a != p["animal"]:
				pick = a
				break
		pool.erase(pick)
		p["animal"] = pick
		p["skin"] = rng.randi() % maxi(1, Art.skin_count(pick))
	shuffled = true


func _spawn_fighters() -> void:
	var slots := Game.active_slots()
	var mirror_animal: StringName = Const.ANIMALS[rng.randi() % Const.ANIMALS.size()]
	var level := int(Game.rules.get("cpu_level", 1))
	for i in slots.size():
		var s := slots[i]
		var p: Dictionary = Game.players[s]
		var animal: StringName = p["animal"]
		if modifier.get("mirror", false):
			animal = mirror_animal
		var f := Fighter.new()
		f.name = "Fighter%d" % s
		world.add_child(f)
		f.setup(s, Animals.get_def(animal), int(p["skin"]), str(p["device"]), int(p["team"]), self)
		if p["cpu"]:
			f.brain = AiBrain.new(level, rng.randi())
		if modifier.has("size"):
			f.base_size = float(modifier["size"])
			f.set_size_mult(f.base_size)
		f.stocks = mode.stocks_for_round()
		var owned: Array = Game.perks[s]
		f.apply_perks(owned)
		if mode.uses_stocks():
			f.stocks += owned.count(&"second_wind")
		var sp: Vector2 = stage.spawns[i % stage.spawns.size()]
		f.global_position = sp
		f.facing = 1 if sp.x < Const.VIEW.x * 0.5 else -1
		fighters.append(f)


# ================================================================== tick

func _physics_process(delta: float) -> void:
	time += delta
	if Net.mirroring():
		return
	_phase_t += delta
	if Game.demo and time > 0.5 and Controls.any_key_pressed():
		Game.end_demo()
		return
	match phase:
		Phase.INTRO:
			_tick_intro()
		Phase.FIGHT:
			_tick_fight(delta)
		Phase.ROUND_OVER:
			if _phase_t > 2.1:
				_after_round()
		Phase.SCOREBOARD:
			if _phase_t > 2.8 or (_phase_t > 0.7 and Controls.menu_any(Controls.M.CONFIRM)):
				start_round()
	_autotest_tick(delta)


func _process(delta: float) -> void:
	_group_camera(delta)
	# offset the camera against the kick so the picture itself jolts along the hit
	camera.offset = -Juice.shake_offset.round() / camera.zoom.x
	Juice.crowd = 0.6 if _alive_count() >= 3 else 1.0


func _alive_count() -> int:
	var n := 0
	for f in fighters:
		if f.is_alive():
			n += 1
	return n


## The part of the stage the camera shows right now, in world coordinates.
func view_rect() -> Rect2:
	var size := Const.VIEW / camera.zoom.x
	return Rect2(camera.position - size * 0.5, size)


## Where a world point lands on the screen (CanvasLayer HUD space).
func world_to_screen(p: Vector2) -> Vector2:
	return (p - camera.position) * camera.zoom.x + Const.VIEW * 0.5


## Duck Game style framing: during a fight the camera eases in on the living
## fighters (up to CAM_MAX_ZOOM) so small animals read bigger, and never shows
## past the stage edges. The match-winning zoom (_final_cam) takes over when it runs.
func _group_camera(delta: float) -> void:
	if not group_camera or Net.mirroring() or (_cam_tw != null and _cam_tw.is_valid()):
		return
	var target_z := 1.0
	var target_c := Const.VIEW * 0.5
	if phase == Phase.FIGHT and bool(Game.settings.get("camera_zoom", true)):
		var box := Rect2()
		var n := 0
		for f in fighters:
			if not f.is_alive() or not f.visible:
				continue
			var p := f.center()
			# fighters flying out of the arena don't drag the camera along
			if p.x < 0.0 or p.x > Const.VIEW.x or p.y < -40.0 or p.y > Const.VIEW.y:
				continue
			box = Rect2(p, Vector2.ZERO) if n == 0 else box.expand(p)
			n += 1
		if n > 0:
			# room around the group, plus the HUD strip along the bottom of the screen
			box = box.grow_individual(CAM_MARGIN.x, CAM_MARGIN.y + 20.0, CAM_MARGIN.x, CAM_MARGIN.y + CAM_HUD_STRIP)
			target_z = clampf(minf(Const.VIEW.x / box.size.x, Const.VIEW.y / box.size.y), 1.0, CAM_MAX_ZOOM)
			target_c = box.get_center()
	var k := 1.0 - exp(-CAM_EASE * delta)
	var z := lerpf(camera.zoom.x, target_z, k)
	if absf(z - 1.0) < 0.002:
		z = 1.0
	var half := Const.VIEW * 0.5 / z
	var c := camera.position.lerp(target_c, k)
	c = Vector2(clampf(c.x, half.x, Const.VIEW.x - half.x), clampf(c.y, half.y, Const.VIEW.y - half.y))
	camera.zoom = Vector2(z, z)
	camera.position = c


func _tick_intro() -> void:
	var steps := [1.0, 1.45, 1.9, 2.35]
	var step := -1
	for i in steps.size():
		if _phase_t >= steps[i]:
			step = i
	if step != _countdown_step:
		_countdown_step = step
		if step >= 0 and step < 3:
			hud.countdown(3 - step)
			Audio.sfx("countdown_beep")
		elif step == 3:
			hud.countdown(0)
			Audio.sfx("countdown_go")
			phase = Phase.FIGHT
			_phase_t = 0.0
			fighting = true
			mode.fight_start()


func _tick_fight(delta: float) -> void:
	round_time += delta
	mode.tick(delta)
	if phase != Phase.FIGHT:
		return
	if modifier.get("reverse", false):
		for f in fighters:
			f.confused_t = maxf(f.confused_t, 0.2)
	for f in fighters:
		if f.st == Fighter.St.KO or f.eliminated:
			continue
		if not f.global_position.is_finite() or not f.velocity.is_finite():
			push_warning("fighter %d went non-finite; treating as a fall" % f.slot)
			f.velocity = Vector2.ZERO
			f.global_position = Vector2(240, 400)
			_ko(f)
		elif not stage.blast.has_point(f.global_position):
			_ko(f)
	var i := 0
	while i < _respawns.size():
		var r: Dictionary = _respawns[i]
		r["t"] = float(r["t"]) - delta
		if float(r["t"]) <= 0.0:
			var f: Fighter = r["f"]
			if is_instance_valid(f):
				f.respawn(stage.respawn_point(rng))
				fx.poof(f.global_position + Vector2(0, -8))
				Audio.sfx("respawn", -4.0)
				if f.stocks == 1:
					Events.last_stock.emit(f.slot)
			_respawns.remove_at(i)
			continue
		i += 1
	_prop_t -= delta
	if _prop_t <= 0.0:
		_prop_t = prop_interval * rng.randf_range(0.8, 1.2)
		var live := 0
		for p in props:
			if is_instance_valid(p):
				live += 1
		if live < prop_max:
			var kind: StringName = modifier.get("prop_only", stage.pick_prop_kind(rng))
			spawn_prop(kind, Vector2(stage.random_drop_x(rng), -14.0))
	if modifier.get("egg_rain", false):
		_egg_t -= delta
		if _egg_t <= 0.0:
			_egg_t = rng.randf_range(0.5, 1.1)
			var e := spawn_prop(&"egg", Vector2(rng.randf_range(60, 420), -10))
			e.pst = Prop.PSt.THROWN
			e.thrower_slot = -1
			e.linear_velocity = Vector2(rng.randf_range(-30, 30), 120)
	var limit := int(Game.rules.get("time_limit", 90))
	if limit > 0 and not _time_up_done and round_time >= limit:
		_time_up_done = true
		mode.on_time_up()
	if sudden:
		_tick_sudden(delta)
	if _pending_end:
		_check_round_end()


## Sudden death escalates so a cautious standoff can't drag on: every few
## seconds everything hits harder again.
const SUDDEN_STEP := 8.0
const SUDDEN_STEPS := 5
const SUDDEN_GROWTH := 1.15
var _sudden_t := 0.0
var _sudden_steps := 0


func _tick_sudden(delta: float) -> void:
	if _sudden_steps >= SUDDEN_STEPS:
		return
	_sudden_t += delta
	if _sudden_t < SUDDEN_STEP:
		return
	_sudden_t = 0.0
	_sudden_steps += 1
	kb_mult *= SUDDEN_GROWTH
	var pct := int(roundf((pow(SUDDEN_GROWTH, _sudden_steps) - 1.0) * 100.0))
	fx.text_pop(Vector2(240, 70), "HARDER! +%d%%" % pct, Color("ff5a3a"), true)
	Audio.sfx("sudden_death", -8.0)
	Juice.shake(0.25)


func start_sudden_death() -> void:
	sudden = true
	_sudden_t = 0.0
	_sudden_steps = 0
	kb_mult *= 1.5
	prop_interval = 1.8
	prop_max = maxi(prop_max, 8)
	for f in fighters:
		if f.is_alive():
			f.rattle = Fighter.RATTLE_MAX * 0.5
	hud.banner("SUDDEN DEATH!", "Everything hits harder.", Color("ff5a3a"))
	Audio.sfx("sudden_death")
	Audio.music("music_sudden_death")
	Events.sudden_death.emit()


# ================================================================== KO

func _ko(f: Fighter) -> void:
	var killer := -1
	if f.last_attacker >= 0 and time - f.last_attacker_time < KO_CREDIT:
		killer = f.last_attacker
	var view := Rect2(Vector2.ZERO, Const.VIEW)
	var p := f.global_position
	# the edge sparkle goes on the edge of what the (possibly zoomed) camera shows
	var seen := view_rect().grow(-4.0)
	var edge := Vector2(clampf(p.x, seen.position.x, seen.end.x), clampf(p.y, seen.position.y, seen.end.y))
	var center := Const.VIEW * 0.5
	var star := p.y < view.position.y - 20.0 and p.x > 20.0 and p.x < Const.VIEW.x - 20.0
	if star:
		fx.sparkle(edge, Const.GOLD)
		fx.text_pop(edge + Vector2(0, 14), "TWINKLE!", Const.GOLD)
		Audio.sfx("ko_star")
		Juice.shake(0.3, Vector2.UP)
	else:
		fx.ko_blast(edge, (edge - center).normalized(), f.color)
		Audio.sfx("ko_blast")
		Juice.shake(0.75, (edge - center).normalized())
		Juice.hitstop(0.09)
	Audio.voice(f.def.voice_ko, -2.0)
	if Game.autotest.has("trace"):
		print("KOTRACE %s slot%d pos=(%d,%d) vel=(%d,%d) st=%d killer=%d air=%d since_hit=%.1f airtime=%.1f stage=%s" % [f.def.id, f.slot, int(p.x), int(p.y), int(f.velocity.x), int(f.velocity.y), f.st, killer, f.air_jumps_left, time - f.last_attacker_time, f._air_time, stage.id])
	Game.stat_add(f.slot, "falls")
	if killer >= 0:
		Game.stat_add(killer, "kos")
	else:
		Game.stat_add(f.slot, "self_kos")
	var hazard := killer < 0 and time - f.last_hazard_time < KO_CREDIT
	_last_ko_pos = edge
	_last_ko_time = time
	var info := {"self": killer < 0, "hazard": hazard, "star": star, "position": edge, "stocks_left": f.stocks, "first_blood": not first_blood}
	first_blood = true
	var out := mode.on_ko(f, killer)
	info["stocks_left"] = f.stocks if mode.uses_stocks() else -1
	f.ko()
	Controls.rumble(f.device, 0.6, 1.0, 0.35)
	Events.fighter_ko.emit(f.slot, killer, info)
	if f.perk_last_laugh:
		_last_laugh(f, edge)
	if killer >= 0:
		var kf := fighter_for_slot(killer)
		if kf != null and kf.eliminated:
			Events.revenge.emit(killer, f.slot)
	if not out:
		_respawns.append({"f": f, "t": mode.respawn_delay()})
	else:
		f.eliminated = true
		ko_order.append(f.slot)
		hud.eliminated(f.slot)
		if int(Game.rules.get("ghosts", 1)) > 0 and phase == Phase.FIGHT:
			note_special(f.slot, &"ghost")
			var g := RevengeGhost.new()
			world.add_child(g)
			g.setup(self, f)
	_pending_end = true


## Autotest only: count a use in the per-slot specials log.
func note_special(slot: int, what: StringName) -> void:
	if not Game.autotest.has("autotest"):
		return
	var sl: Dictionary = special_log.get(slot, {})
	sl[what] = int(sl.get(what, 0)) + 1
	special_log[slot] = sl


## LAST LAUGH perk: blow up at the spot you left the screen.
func _last_laugh(f: Fighter, at: Vector2) -> void:
	var pos := Vector2(clampf(at.x, 24.0, Const.VIEW.x - 24.0), clampf(at.y, 24.0, Const.VIEW.y - 24.0))
	Audio.sfx("hot_egg_boom", -2.0)
	fx.ko_blast(pos, Vector2(0, -1), Color("ffb03a"))
	fx.ring(pos, 48.0, Color("ffe14d"))
	fx.text_pop(pos + Vector2(0, -20), "LAST LAUGH!", Const.GOLD, true)
	for o in fighters:
		if o != f and o.is_alive() and o.hittable_by(f.slot) and o.center().distance_to(pos) < 60.0:
			o.receive_hit(f.slot, 420.0, (o.center() - pos).normalized() + Vector2(0, -0.3), 2, true, o.center(), "hit_heavy", 0.0, &"prop")


## Knock a fighter out from game logic (a bomb, an abduction), not a fall.
func force_ko(f: Fighter) -> void:
	if f.st == Fighter.St.KO or f.eliminated:
		return
	_ko(f)


func _alive() -> Array[Fighter]:
	var out: Array[Fighter] = []
	for f in fighters:
		if not f.eliminated:
			out.append(f)
	return out


func _check_round_end() -> void:
	_pending_end = false
	if phase != Phase.FIGHT:
		return
	var res := mode.check_end()
	if res.is_empty():
		return
	force_round_end(res)


func force_round_end(res: Dictionary) -> void:
	if phase != Phase.FIGHT:
		return
	is_draw = bool(res.get("draw", false))
	if not is_draw:
		round_winner = int(res.get("winner", -1))
		round_winner_team = int(res.get("team", -1))
	var alive: Array[Fighter] = []
	for f in fighters:
		if not f.eliminated:
			alive.append(f)
	phase = Phase.ROUND_OVER
	_phase_t = 0.0
	var wa := "draw"
	if not is_draw:
		# the player's own animal: a Chicken Curse must not credit wins to the chicken
		wa = str(Game.players[round_winner]["animal"])
	_round_log.append("ROUND %d stage=%s t=%.1f winner=%s mod=%s" % [Game.round_number, stage.id, round_time, wa, str(modifier.get("id", "none"))])
	Juice.slowmo(0.3, 0.9)
	var need := int(Game.rules.get("rounds_to_win", 3))
	var deciding := false
	if not is_draw:
		if Game.is_teams() and round_winner_team >= 0:
			deciding = Game.team_wins[round_winner_team] + 1 >= need
		elif round_winner >= 0:
			deciding = Game.round_wins[round_winner] + 1 >= need
	if not is_draw:
		if Game.is_teams() and round_winner_team >= 0:
			Game.team_wins[round_winner_team] += 1
			for f in fighters:
				if f.team == round_winner_team:
					Game.round_wins[f.slot] += 1
					Game.stat_add(f.slot, "rounds")
		else:
			Game.round_wins[round_winner] += 1
			Game.stat_add(round_winner, "rounds")
	hud.round_over()
	Audio.sfx("applause", -4.0)
	Audio.sfx("jingle_round_win", -2.0)
	Audio.music_duck(-12.0, 2.0)
	Events.round_ended.emit(round_winner_team if Game.is_teams() else round_winner, Game.is_teams())
	for f in alive:
		fx.confetti(f.center(), 30)
	if deciding:
		# frame the knockout and the winner together; zoom out a little when they are far apart
		var wf := fighter_for_slot(round_winner)
		var win_pos := wf.center() if wf != null and wf.visible else Const.VIEW * 0.5
		var focus := win_pos
		var z := 2.0
		if time - _last_ko_time <= 0.6 and _last_ko_pos.x >= 0.0:
			focus = (_last_ko_pos + win_pos) * 0.5
			if _last_ko_pos.distance_to(win_pos) > 180.0:
				z = 1.5
		_final_cam(focus, z)


## The match-winning moment: slow motion and a hard zoom on the knockout.
func _final_cam(focus: Vector2, z: float = 2.0) -> void:
	var half := Const.VIEW * 0.5 / z
	var c := Vector2(clampf(focus.x, half.x, Const.VIEW.x - half.x), clampf(focus.y, half.y, Const.VIEW.y - half.y))
	if _cam_tw != null and _cam_tw.is_valid():
		_cam_tw.kill()
	_cam_tw = create_tween()
	_cam_tw.set_ignore_time_scale(true)
	_cam_tw.tween_property(camera, "zoom", Vector2(z, z), 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_cam_tw.parallel().tween_property(camera, "position", c, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_cam_tw.tween_interval(1.3)
	_cam_tw.tween_property(camera, "zoom", Vector2.ONE, 0.4).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	_cam_tw.parallel().tween_property(camera, "position", Const.VIEW * 0.5, 0.4).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	Juice.slowmo(0.2, 1.45)
	Juice.shake(0.6)
	Audio.sfx("final_ko", 0.0)
	Events.final_ko.emit(round_winner)


func match_winner() -> int:
	var need := int(Game.rules.get("rounds_to_win", 3))
	if Game.is_teams():
		for t in 2:
			if Game.team_wins[t] >= need:
				return t
		return -1
	for s in Const.MAX_PLAYERS:
		if Game.round_wins[s] >= need:
			return s
	return -1


func _after_round() -> void:
	var w := match_winner()
	if w >= 0:
		phase = Phase.DONE
		fighting = false
		Game.last_winner = w
		Events.match_ended.emit(w, Game.is_teams())
		Game.record_match(w, Game.is_teams())
		if str(Game.autotest.get("autotest", "")) == "sim":
			_autotest_report()
			get_tree().quit()
			return
		if Game.demo:
			Game.end_demo()
			return
		Game.go(&"results")
		return
	fighting = false
	hud.tip = Tips.next(rng)
	var pickers := _perk_pickers()
	if int(Game.rules.get("perks", 1)) > 0 and not pickers.is_empty():
		phase = Phase.PERKS
		_phase_t = 0.0
		_picker = PerkPicker.new()
		add_child(_picker)
		_picker.setup(self, pickers)
		_picker.finished.connect(start_round)
		Events.perk_phase.emit()
		return
	phase = Phase.SCOREBOARD
	_phase_t = 0.0
	hud.scoreboard()


## Everyone who did not win the round: the losing team, or everybody on a draw.
func _perk_pickers() -> Array[int]:
	var out: Array[int] = []
	for s in Game.active_slots():
		if is_draw:
			out.append(s)
		elif Game.is_teams():
			if int(Game.players[s]["team"]) != round_winner_team:
				out.append(s)
		elif s != round_winner:
			out.append(s)
	return out


# ================================================================== spawners

func spawn_prop(kind: StringName, pos: Vector2) -> Prop:
	var p := Prop.new()
	p.setup(kind, self)
	p.position = pos
	world.add_child(p)
	props.append(p)
	p.tree_exiting.connect(func() -> void: props.erase(p))
	return p


func spawn_shockwaves(pos: Vector2, owner_f: Fighter, kb: float, angle: float, life: float, height: float) -> void:
	for d in [-1, 1]:
		var s := Shockwave.new()
		world.add_child(s)
		s.global_position = pos + Vector2(d * (owner_f.body_w() * 0.5 + 3.0), 0.0)
		s.setup(owner_f, self, d, kb, angle, life, height)


func spawn_egg_bomb(pos: Vector2, owner_f: Fighter) -> Node:
	var e := EggBomb.new()
	world.add_child(e)
	e.global_position = pos
	e.setup(owner_f, self)
	return e


func spawn_spit(owner_f: Fighter, vel: Vector2, size: float) -> void:
	var s := Spit.new()
	world.add_child(s)
	s.setup(owner_f, self, vel, size)


func spawn_tongue(owner_f: Fighter, dir: Vector2) -> Node:
	var tg := Tongue.new()
	world.add_child(tg)
	tg.setup(owner_f, self, dir)
	return tg


## Extra push on a fighter from the current Barnyard Happening (the dinner bell).
func event_force(f: Fighter) -> Vector2:
	if happenings == null or not is_instance_valid(happenings):
		return Vector2.ZERO
	return happenings.force_on(f)


func spawn_stink(owner_f: Fighter, pos: Vector2, radius: float, life: float) -> void:
	var mine := clouds.filter(func(c: Variant) -> bool: return is_instance_valid(c) and (c as StinkCloud).owner_slot == owner_f.slot)
	if mine.size() >= 3:
		(mine[0] as StinkCloud).queue_free()
	var c := StinkCloud.new()
	c.setup(owner_f, self, radius, life)
	c.position = pos
	world.add_child(c)
	if clouds.is_empty():
		Audio.loop_start("stink", "stink_loop", -16.0)
	clouds.append(c)
	fx.poof(pos)


func spawn_bees(pos: Vector2, owner_slot: int) -> void:
	var b := BeeSwarm.new()
	world.add_child(b)
	b.global_position = pos
	b.setup(self, owner_slot)


func has_tractor() -> bool:
	for c in stage.get_children():
		if c is Tractor:
			return true
	return false


# ================================================================== online mirror

## Client: build the round the host just started (Net.pending_round).
func mirror_round() -> void:
	var s: Dictionary = Net.pending_round
	if s.is_empty() or world == null:
		return
	Net.pending_round = {}
	net_round = s
	if _picker != null and is_instance_valid(_picker):
		_picker.queue_free()
	_picker = null
	if mode == null or str(mode.id) != str(s["mode"]):
		mode = ModeRules.create(str(s["mode"]))
		mode.setup(self)
	for c in world.get_children():
		c.queue_free()
	fighters.clear()
	props.clear()
	hittables.clear()
	_net_props.clear()
	_net_extras.clear()
	fx.clear_all()
	camera.zoom = Vector2.ONE
	camera.position = Const.VIEW * 0.5
	modifier = {}
	for md in MODIFIERS:
		if str(md["id"]) == str(s["mod"]):
			modifier = md
	shuffled = bool(s["shuffled"])
	var sid := StringName(str(s["stage"]))
	stage = (STAGES.get(sid, STAGES[&"barnyard"]) as GDScript).new() as Stage
	stage.hazards_on = bool(s["hazards"])
	world.add_child(stage)
	stage.build(self)
	if modifier.get("slip", false):
		for b in stage.blocks:
			var r: Rect2 = b["rect"]
			stage.add_zone(Rect2(r.position.x, r.position.y - 3.0, r.size.x, 4.0), &"slip", Color("fff2a8"))
	if modifier.get("bouncy", false):
		for b in stage.blocks:
			var r2: Rect2 = b["rect"]
			stage.add_bounce(Rect2(r2.position.x, r2.position.y - 2.0, r2.size.x, 3.0), 250.0)
	happenings = Happenings.new()
	world.add_child(happenings)
	happenings.net_setup(self)
	phase = Phase.INTRO
	fighting = false
	Net.as_replay("A", &"music", func() -> void: Audio.music(stage.music))


## Host: every fighter in one blob: slot, animal, skin, team, hat (table
## indexes), then its own packed look.
func net_pack_fighters() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	var hats := Art.hat_ids()
	for f in fighters:
		if not is_instance_valid(f):
			continue
		var body := f.net_pack()
		b.put_u8(f.slot)
		b.put_u8(maxi(0, Const.ANIMALS.find(f.def.id)))
		b.put_u8(f.skin)
		b.put_u8(f.team)
		b.put_u8(maxi(0, hats.find(str(Game.players[f.slot].get("hat", "")))))
		b.put_u16(body.size())
		b.put_data(body)
	return b.data_array


func _unpack_fighters(data: PackedByteArray) -> Array:
	var out: Array = []
	var r := StreamPeerBuffer.new()
	r.data_array = data
	var hats := Art.hat_ids()
	while r.get_position() < data.size():
		var slot := r.get_u8()
		var ai := r.get_u8()
		var skin := r.get_u8()
		var team := r.get_u8()
		var hi := r.get_u8()
		var n := r.get_u16()
		var body: PackedByteArray = r.get_data(n)[1]
		out.append([slot, str(Const.ANIMALS[clampi(ai, 0, Const.ANIMALS.size() - 1)]), skin, team, body, hats[clampi(hi, 0, hats.size() - 1)]])
	return out


## Host: every prop in one blob: a small net id, its kind (table index), then
## its own packed look. Ids stay fixed for the prop's life.
var _next_net_id := 1


func net_pack_props() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	var kinds := Prop.KINDS.keys()
	for c in world.get_children():
		if not c is Prop or c.is_queued_for_deletion():
			continue
		if not c.has_meta("net_id"):
			c.set_meta("net_id", _next_net_id)
			_next_net_id = _next_net_id % 65000 + 1
		var body := (c as Prop).net_pack()
		b.put_u16(int(c.get_meta("net_id")))
		b.put_u8(maxi(0, kinds.find((c as Prop).kind)))
		b.put_u8(body.size())
		b.put_data(body)
	return b.data_array


func _unpack_props(data: PackedByteArray) -> Array:
	var out: Array = []
	var r := StreamPeerBuffer.new()
	r.data_array = data
	var kinds := Prop.KINDS.keys()
	while r.get_position() < data.size():
		var id := r.get_u16()
		var ki := r.get_u8()
		var n := r.get_u8()
		var body: PackedByteArray = r.get_data(n)[1]
		out.append([id, str(kinds[clampi(ki, 0, kinds.size() - 1)]), body])
	return out


## Host: what this match looks like right now, for Net's snapshots.
func net_pack() -> Dictionary:
	var fs := net_pack_fighters()
	var ps := net_pack_props()
	var d := {
		"m": [phase, snappedf(_phase_t, 0.01), fighting, snappedf(round_time, 0.01), sudden, camera.zoom, camera.position,
			round_winner, round_winner_team, is_draw, hud.tip],
		"f": fs,
		"p": ps,
		"x": net_pack_extras(),
		"st": stage.net_pack() if stage != null else [],
		"hp": happenings.net_pack() if happenings != null and is_instance_valid(happenings) else [],
		"mo": mode.net_pack() if mode != null else [],
		"pa": _pause.net_pack(),
	}
	if _picker != null and is_instance_valid(_picker):
		d["pk"] = _picker.net_pack()
	return d


## Client: show snapshot a, blending positions toward b by k.
func net_apply(a: Dictionary, b: Dictionary, k: float) -> void:
	if stage == null:
		return
	var m: Array = a["m"]
	phase = int(m[0])
	_phase_t = float(m[1])
	fighting = m[2]
	round_time = float(m[3])
	sudden = m[4]
	camera.zoom = m[5]
	camera.position = m[6]
	round_winner = int(m[7])
	round_winner_team = int(m[8])
	is_draw = m[9]
	hud.tip = str(m[10])
	_net_fighters(_unpack_fighters(a["f"]), _unpack_fighters(b.get("f", PackedByteArray())), k)
	_net_props_apply(_unpack_props(a["p"]), _unpack_props(b.get("p", PackedByteArray())), k)
	_net_extras_apply(a.get("x", []), b.get("x", []), k)
	if not (a.get("st", []) as Array).is_empty():
		stage.net_apply(a["st"], b.get("st", a["st"]), k)
	if happenings != null and is_instance_valid(happenings) and not (a.get("hp", []) as Array).is_empty():
		happenings.net_apply(a["hp"], b.get("hp", a["hp"]), k)
	if mode != null and not (a.get("mo", []) as Array).is_empty():
		mode.net_apply(a["mo"])
	_pause.net_apply(a["pa"])
	if a.has("pk"):
		if _picker == null or not is_instance_valid(_picker):
			_picker = PerkPicker.new()
			add_child(_picker)
			_picker.net_setup(self)
		_picker.net_apply(a["pk"])
	elif _picker != null and is_instance_valid(_picker) and _picker.puppet:
		_picker.queue_free()
		_picker = null


func _net_fighters(fa: Array, fb: Array, k: float) -> void:
	var nxt := {}
	for e in fb:
		nxt[int(e[0])] = e[4]
	var seen := {}
	for e in fa:
		var slot := int(e[0])
		seen[slot] = true
		var f := fighter_for_slot(slot)
		# a new animal, look, team or hat: rebuild the puppet (the hat is read at setup)
		var look := "%s|%s|%s|%s" % [e[1], e[2], e[3], e[5] if e.size() > 5 else ""]
		if f != null and str(f.get_meta("net_look", "")) != look:
			fighters.erase(f)
			f.queue_free()
			f = null
		if f == null:
			f = Fighter.new()
			f.name = "Fighter%d" % slot
			world.add_child(f)
			f.setup(slot, Animals.get_def(StringName(str(e[1]))), int(e[2]), "", int(e[3]), self)
			f.puppet = true
			f.collision_layer = 0
			f.collision_mask = 0
			f.set_meta("net_look", look)
			fighters.append(f)
		f.net_apply(e[4], nxt.get(slot, e[4]), k)
	for f in fighters.duplicate():
		if not seen.has(f.slot):
			fighters.erase(f)
			f.queue_free()


## Host: every other world entity that can show itself on a mirror: it has
## net_kind() (its script and spawn args), net_pack() and, on the client,
## net_puppet_setup(match, args) and net_apply(a, b, k).
## Sent as [kinds, bytes]: each distinct net_kind() once, then per entity a
## u16 net id, a u8 index into kinds, a u8 payload size and the payload.
func net_pack_extras() -> Array:
	var kinds: Array = []
	var b := StreamPeerBuffer.new()
	for c in world.get_children():
		if c is Prop or c is Fighter or c is Stage or c is Happenings or c.is_queued_for_deletion():
			continue
		if not (c.has_method("net_kind") and c.has_method("net_pack")):
			continue
		if not c.has_meta("net_id"):
			_net_next_id = (_net_next_id + 1) & 0xFFFF
			c.set_meta("net_id", _net_next_id)
		var kind: Array = c.call("net_kind")
		var ki := kinds.find(kind)
		if ki < 0:
			ki = kinds.size()
			kinds.append(kind)
		var pay: PackedByteArray = c.call("net_pack")
		b.put_u16(int(c.get_meta("net_id")))
		b.put_u8(ki)
		b.put_u8(pay.size())
		b.put_data(pay)
	if kinds.is_empty():
		return []
	return [kinds, b.data_array]


var _net_extras: Dictionary = {}
var _net_next_id := 0


## net id -> [kind, payload] from one snapshot's extras.
func _net_extras_read(x: Array) -> Dictionary:
	var out := {}
	if x.size() < 2:
		return out
	var kinds: Array = x[0]
	var data: PackedByteArray = x[1]
	var i := 0
	while i + 4 <= data.size():
		var n := data[i + 3]
		out[data.decode_u16(i)] = [kinds[data[i + 2]], data.slice(i + 4, i + 4 + n)]
		i += 4 + n
	return out


func _net_extras_apply(xa: Array, xb: Array, k: float) -> void:
	var cur := _net_extras_read(xa)
	var nxt := _net_extras_read(xb)
	for id: int in cur:
		var e: Array = cur[id]
		# a puppet freed by someone else (a rebuilt round) must not be typed as a Node
		var held: Variant = _net_extras.get(id)
		var n: Node = held if is_instance_valid(held) else null
		if n == null:
			var kind: Array = e[0]
			var scr: Variant = load(str(kind[0]))
			if not scr is GDScript:
				continue
			n = (scr as GDScript).new()
			if not n.has_method("net_puppet_setup"):
				n.free()
				continue
			n.call("net_puppet_setup", self, kind.slice(1))
			world.add_child(n)
			_net_extras[id] = n
		n.call("net_apply", e[1], (nxt[id] as Array)[1] if nxt.has(id) else e[1], k)
	for id in _net_extras.keys():
		if not cur.has(id):
			var n2: Node = _net_extras[id]
			if is_instance_valid(n2):
				n2.queue_free()
			_net_extras.erase(id)


func _net_props_apply(pa: Array, pb: Array, k: float) -> void:
	var nxt := {}
	for e in pb:
		nxt[int(e[0])] = e[2]
	var seen := {}
	for e in pa:
		var id := int(e[0])
		seen[id] = true
		var p: Prop = _net_props.get(id, null)
		if p == null or not is_instance_valid(p):
			p = Prop.new()
			p.setup(StringName(str(e[1])), self)
			p.net_puppet()
			world.add_child(p)
			_net_props[id] = p
		p.net_apply(e[2], nxt.get(id, e[2]), k)
	for id in _net_props.keys():
		if not seen.has(id):
			var p: Prop = _net_props[id]
			if is_instance_valid(p):
				p.queue_free()
			_net_props.erase(id)


func fighter_for_slot(s: int) -> Fighter:
	for f in fighters:
		if f.slot == s:
			return f
	return null


# ================================================================== autotest

func _autotest_tick(delta: float) -> void:
	if Game.autotest.is_empty():
		return
	_sim_report_t += delta
	if Game.autotest.has("trace") and _sim_report_t >= 3.0:
		_sim_report_t = 0.0
		var parts: Array[String] = []
		for f in fighters:
			parts.append("%s(%d,%d st%d r%.1f s%d)" % [f.def.id, int(f.global_position.x), int(f.global_position.y), f.st, f.rattle, f.stocks])
		print("TRACE t=%.0f %s" % [time, " ".join(parts)])
	if str(Game.autotest.get("autotest", "")) == "sim" and Game.autotest.has("seconds") and time > float(Game.autotest["seconds"]):
		_autotest_report()
		get_tree().quit()
	if str(Game.autotest.get("autotest", "")) == "sim" and Game.autotest.has("shots"):
		_shot_t += delta
		var every := float(Game.autotest.get("shot_every", "2.0"))
		if _shot_t >= every:
			_shot_t = 0.0
			_shot_n += 1
			var img := get_viewport().get_texture().get_image()
			var dir := str(Game.autotest["shots"])
			DirAccess.make_dir_recursive_absolute(dir)
			img.save_png("%s/shot_%03d.png" % [dir, _shot_n])


func _autotest_report() -> void:
	var lines: Array[String] = []
	lines.append("AUTOTEST time=%.1f rounds_played=%d stage=%s" % [time, Game.round_number, stage.id])
	for s in Game.active_slots():
		var p: Dictionary = Game.players[s]
		var st: Dictionary = Game.stats[s]
		lines.append("  slot%d %s wins=%d kos=%d falls=%d self=%d hits=%d heavy=%d throws=%d grabs=%d catches=%d dizzied=%d slaps=%d prop_hits=%d big=%.0f" % [
			s, p["animal"], Game.round_wins[s], int(st["kos"]), int(st["falls"]), int(st["self_kos"]), int(st["hits"]), int(st["heavy_hits"]),
			int(st["throws"]), int(st["grabs"]), int(st["catches"]), int(st["dizzied"]), int(st["team_slaps"]), int(st["prop_hits"]), float(st["biggest_hit"])])
	lines.append_array(_round_log)
	for s: int in special_log:
		lines.append("  specials slot%d %s" % [s, str(special_log[s])])
	for s in Game.active_slots():
		if not (Game.perks[s] as Array).is_empty():
			lines.append("  perks slot%d %s" % [s, str(Game.perks[s])])
	lines.append_array(event_log)
	for l in lines:
		print(l)
