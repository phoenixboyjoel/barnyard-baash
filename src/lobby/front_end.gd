class_name FrontEnd
extends Match
## The playable front end, Duck Game / Ultimate Chicken Horse style. Two rooms
## share the real fighter physics:
## - the YARD (title): press any button and your animal drops in; walk to a
##   door and push UP to play, read the how-to board, check records, tinker in
##   the shed or leave through the gate.
## - the BARN (lobby): four stalls with join doors, mirrors (the wardrobe),
##   +CPU plaques, headbutt signs for mode / farm / rounds, a House Rules
##   chalkboard, and the hay wagon: everybody in the wagon starts the match.
## Nobody is ever out here and nothing is scored.

const COUNTDOWN := 3.0
const BUMP_COOL := 0.35
const WARDROBE_ROWS := ["animal", "look", "hat", "team", "done"]
## the pick-from-a-grid view (JUMP on the animal, look or hat row): 4 across
const GRID_COLS := 4

var room: StringName = &"barn"
## slot -> {"kind": &"wardrobe" | &"rules", "row": int}
var panels: Dictionary = {}
var rules_owner := -1
var _countdown := -1.0
var _last_beep := -1
var _unlock_next: Array[int] = []
var _bump_cool: Dictionary = {}
var _door_t: Array[float] = [0.0, 0.0, 0.0, 0.0]
var _idle := 0.0
var _quit_armed := -1.0
var _pick_voice_cool := 0.0
var _parade: Array[Dictionary] = []
var _sign_hits: Array = []
var _dummy: TrainingDummy


func configure(params: Dictionary) -> void:
	room = StringName(str(params.get("room", room)))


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
	hud = LobbyHud.new()
	add_child(hud)
	hud.setup(self)
	Game.new_match_stats()
	Game.round_mode = ""
	mode = ModeLobby.new()
	mode.setup(self)
	if room == &"barn":
		Announcer.set_match(self)
	if Net.mirroring():
		# an online client draws the host's yard or barn
		_mirror_room()
		return
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		p["ready"] = false
		if not p.has("hat"):
			p["hat"] = ""
		# a pad that went away while we were elsewhere gives its stall back
		if p["joined"] and not p["cpu"] and not Controls.is_connected_device(str(p["device"])):
			p["joined"] = false
		# the yard is humans only; CPUs wait in the barn
	start_round()
	_refresh_kb2()


func start_round() -> void:
	Game.round_number = 0
	for c in world.get_children():
		c.queue_free()
	fighters.clear()
	props.clear()
	hittables.clear()
	clouds.clear()
	fx.clear_all()
	_respawns.clear()
	_apply_modifier({})
	if room == &"yard":
		stage = StageYard.new()
	else:
		stage = StageBarn.new()
	stage.hazards_on = true
	world.add_child(stage)
	stage.build(self)
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		if p["joined"] and (room == &"barn" or not p["cpu"]):
			_spawn(i, false)
	if room == &"barn":
		prop_interval = 7.0
		prop_max = 3
		for s in (stage as StageBarn).signs:
			var h := SignHit.new()
			h.fe = self
			h.sid = s["id"]
			h.r = s["rect"]
			hittables.append(h)
			_sign_hits.append(h)
		for s in (stage as StageBarn).stalls:
			var h2 := SignHit.new()
			h2.fe = self
			h2.sid = &"cpu"
			h2.slot = int(s["slot"])
			h2.r = s["plaque"]
			hittables.append(h2)
			_sign_hits.append(h2)
		spawn_prop(&"rubber_chicken", Vector2(60, 120))
		spawn_prop(&"haybale", Vector2(420, 120))
		var dummy := TrainingDummy.new()
		world.add_child(dummy)
		dummy.setup(self, Vector2(312, StageBarn.LOFT_Y))
		hittables.append(dummy)
		_dummy = dummy
		_mode_toy()
	else:
		prop_interval = 9.0
		prop_max = 2
		_make_parade()
		# toys to fool around with before picking a door
		spawn_prop(&"rubber_chicken", Vector2(196, 200))
		spawn_prop(&"haybale", Vector2(344, 200))
	_prop_t = 4.0 if prop_max > 0 else INF
	phase = Phase.FIGHT
	_phase_t = 0.0
	fighting = true
	Audio.music(stage.music)


# ------------------------------------------------------------------ people

func _slot_of_device(d: String) -> int:
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		if p["joined"] and not p["cpu"] and p["device"] == d:
			return i
	return -1


func _free_slot(allow_cpu_replace: bool) -> int:
	for i in Const.MAX_PLAYERS:
		if not Game.players[i]["joined"]:
			return i
	if allow_cpu_replace:
		for i in range(Const.MAX_PLAYERS - 1, -1, -1):
			if Game.players[i]["cpu"]:
				return i
	return -1


func humans() -> Array[int]:
	var out: Array[int] = []
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		if p["joined"] and not p["cpu"]:
			out.append(i)
	return out


func _refresh_kb2() -> void:
	Controls.kb2_in_use = _slot_of_device(Controls.KB2) >= 0


func fighter_of(slot: int) -> Fighter:
	for f in fighters:
		if f.slot == slot and is_instance_valid(f):
			return f
	return null


func _spawn(slot: int, drop: bool) -> Fighter:
	var p: Dictionary = Game.players[slot]
	var f := Fighter.new()
	f.name = "Fighter%d" % slot
	world.add_child(f)
	f.setup(slot, Animals.get_def(p["animal"]), int(p["skin"]), str(p["device"]), int(p["team"]), self)
	if p["cpu"]:
		f.brain = LobbyBrain.new(int(Game.rules.get("cpu_level", 1)), rng.randi())
	f.stocks = 99
	f.apply_perks([])
	var at := _home(slot)
	# autotest: --fe_at=x,y puts the first human there (to test stations)
	if Game.autotest.has("fe_at") and not p["cpu"] and room == &"barn":
		var xy := str(Game.autotest["fe_at"]).split(",")
		at = Vector2(float(xy[0]), float(xy[1]))
	if drop:
		at += Vector2(0, -30)
		f.velocity = Vector2(0, -140)
		fx.poof(at + Vector2(0, -8))
		fx.hay(at + Vector2(0, -6), 8)
	f.global_position = at
	f.facing = 1 if at.x < Const.VIEW.x * 0.5 else -1
	fighters.append(f)
	return f


func _home(slot: int) -> Vector2:
	if room == &"barn":
		return (stage as StageBarn).home_of(slot)
	# the open ground between the yard's doors
	return (stage as StageYard).spawns[slot]


func _despawn(slot: int) -> void:
	var f := fighter_of(slot)
	if f != null:
		fx.poof(f.center())
		fighters.erase(f)
		f.queue_free()
	panels.erase(slot)
	if rules_owner == slot:
		rules_owner = -1


func _join(d: String) -> void:
	var slot := _free_slot(true)
	if slot < 0:
		return
	var p: Dictionary = Game.players[slot]
	if p["joined"] and p["cpu"]:
		_despawn(slot)
	p["joined"] = true
	p["cpu"] = false
	p["device"] = d
	p["ready"] = false
	if Game.is_teams():
		p["team"] = _balanced_team(slot)
	_refresh_kb2()
	_door_t[slot] = 0.6
	Audio.sfx("hatch_clank", -4.0)
	var f := _spawn(slot, true)
	Audio.sfx("ui_join")
	Audio.voice(f.def.voice_select, -2.0)
	hud.banner("P%d JOINED!" % (slot + 1), "%s the %s" % [f.def.display_name, f.def.tagline.replace("THE ", "").to_lower()], Game.slot_color(slot), 1.2)
	if room == &"barn":
		Announcer.say_category("join", 1, {"n": slot + 1})
	else:
		(stage as StageYard).bounce_logo()


func _leave(slot: int) -> void:
	var p: Dictionary = Game.players[slot]
	_despawn(slot)
	p["joined"] = false
	p["device"] = ""
	p["ready"] = false
	_refresh_kb2()
	Audio.sfx("ui_back")


func _balanced_team(except_slot: int) -> int:
	var counts := [0, 0]
	for s in Game.active_slots():
		if s != except_slot:
			counts[int(Game.players[s]["team"]) % 2] += 1
	return 0 if counts[0] <= counts[1] else 1


# ------------------------------------------------------------------ tick

func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if not is_inside_tree() or stage == null or Net.mirroring():
		return
	for s in _unlock_next:
		var uf := fighter_of(s)
		if uf != null and not panels.has(s):
			uf.input_lock = false
	_unlock_next.clear()
	_pick_voice_cool = maxf(0.0, _pick_voice_cool - delta)
	for i in 4:
		_door_t[i] = maxf(0.0, _door_t[i] - delta)
	for k in _bump_cool.keys():
		_bump_cool[k] = float(_bump_cool[k]) - delta
	for d in Controls.devices():
		var slot := _slot_of_device(d)
		if slot < 0:
			_unjoined_input(d)
			continue
		if panels.has(slot):
			_panel_input(slot, d)
		else:
			_free_input(slot, d)
		if not is_inside_tree():
			return
	if room == &"barn":
		_tick_barn(delta)
	else:
		_tick_yard(delta)


func _unjoined_input(d: String) -> void:
	if room == &"yard":
		if Controls.menu(d, Controls.M.CONFIRM) or Controls.menu(d, Controls.M.ALT1) or Controls.menu(d, Controls.M.ALT2):
			_idle = 0.0
			_join(d)
		return
	if Controls.menu(d, Controls.M.CONFIRM):
		_join(d)
	elif (Controls.menu(d, Controls.M.BACK) or Controls.menu(d, Controls.M.START)) and humans().is_empty():
		Audio.sfx("ui_back")
		Game.go(&"title")


func _free_input(slot: int, d: String) -> void:
	var f := fighter_of(slot)
	if f == null:
		return
	if Controls.menu(d, Controls.M.START):
		_leave(slot)
		if room == &"barn" and humans().is_empty():
			Game.go(&"title")
		return
	if not Controls.menu(d, Controls.M.UP) or not f.is_on_floor():
		return
	var st := station_at(f)
	# online, the host's machine is the host's: friends can't quit it or open
	# its menus
	if Net.is_remote(d) and st in [&"quit", &"settings", &"records", &"howto", &"online"]:
		hud.banner("HOST ONLY", "That door is for the host's controllers.", Const.CREAM, 1.2)
		return
	match st:
		&"wardrobe":
			panels[slot] = {"kind": &"wardrobe", "row": 0}
			f.input_lock = true
			Audio.sfx("ui_confirm", -4.0)
		&"rules":
			if rules_owner < 0:
				rules_owner = slot
				panels[slot] = {"kind": &"rules", "row": 0}
				f.input_lock = true
				Audio.sfx("ui_confirm", -4.0)
		&"yard":
			Audio.sfx("ui_confirm")
			Game.save_all()
			Game.go(&"title")
		&"play":
			Audio.sfx("ui_start")
			Game.go(&"lobby")
		&"howto":
			Audio.sfx("ui_confirm")
			Game.go(&"howto")
		&"records":
			Audio.sfx("ui_confirm")
			Game.go(&"records")
		&"settings":
			Audio.sfx("ui_confirm")
			Game.go(&"settings")
		&"online":
			Audio.sfx("ui_confirm")
			Game.go(&"online")
		&"quit":
			if _quit_armed > 0.0:
				Game.save_all()
				get_tree().quit()
			else:
				_quit_armed = 2.0
				Audio.sfx("ui_back")
				hud.banner("LEAVING THE FARM?", "Push UP again to quit.", Const.CREAM, 1.8)


## Which station the animal is standing at, or &"" for none.
func station_at(f: Fighter) -> StringName:
	var pos := f.global_position
	if room == &"yard":
		for dr in (stage as StageYard).doors:
			if (dr["rect"] as Rect2).grow_individual(4, 0, 4, 2).has_point(pos):
				return dr["id"]
		return &""
	var sb := stage as StageBarn
	for s in sb.stalls:
		if (s["mirror"] as Rect2).grow_individual(6, 0, 6, 2).has_point(pos):
			return &"wardrobe"
	if sb.chalkboard.grow_individual(4, 0, 4, 6).has_point(pos):
		return &"rules"
	if sb.exit_door.grow_individual(4, 0, 4, 6).has_point(pos):
		return &"yard"
	return &""


# ------------------------------------------------------------------ panels

func wardrobe_rows() -> Array:
	var rows: Array = WARDROBE_ROWS.duplicate()
	if not Game.is_teams():
		rows.erase("team")
	return rows


func rules_rows() -> Array:
	var rows: Array = RulesScreen.ROWS.duplicate()
	rows.erase("go")
	return rows


func _panel_input(slot: int, d: String) -> void:
	var pn: Dictionary = panels[slot]
	if pn.has("grid"):
		_grid_input(slot, d)
		return
	var rows: Array = wardrobe_rows() if pn["kind"] == &"wardrobe" else rules_rows()
	var row := clampi(int(pn["row"]), 0, rows.size() - 1)
	if pn["kind"] == &"wardrobe" and Controls.menu(d, Controls.M.ALT2):
		pn["spin"] = 0.7
		pn["spin_t"] = 0.0
		Audio.sfx("prize_wheel_tick", -4.0)
		return
	if float(pn.get("spin", 0.0)) > 0.0:
		return
	var close := Controls.menu(d, Controls.M.BACK) or Controls.menu(d, Controls.M.START)
	if Controls.menu(d, Controls.M.CONFIRM):
		if pn["kind"] == &"wardrobe" and rows[row] in ["animal", "look", "hat"]:
			_open_grid(slot, rows[row])
			return
		if pn["kind"] == &"wardrobe" and rows[row] != "done":
			_wardrobe_change(slot, rows[row], 1)
		else:
			close = true
	if close:
		_close_panel(slot)
		return
	if Controls.menu(d, Controls.M.UP):
		row = (row + rows.size() - 1) % rows.size()
		Audio.sfx("ui_move", -6.0)
	if Controls.menu(d, Controls.M.DOWN):
		row = (row + 1) % rows.size()
		Audio.sfx("ui_move", -6.0)
	pn["row"] = row
	var step := 0
	if Controls.menu(d, Controls.M.LEFT):
		step = -1
	if Controls.menu(d, Controls.M.RIGHT):
		step = 1
	if step == 0:
		return
	if pn["kind"] == &"wardrobe":
		_wardrobe_change(slot, rows[row], step)
	else:
		var key: String = rows[row]
		var was_mode := str(Game.rules["mode"])
		RulesScreen._change(key, step)
		if key == "mode" and str(Game.rules["mode"]) != was_mode:
			_after_mode_change()


## What a grid shows: animal ids, skin numbers or hat ids.
func grid_items(slot: int, what: String) -> Array:
	var p: Dictionary = Game.players[slot]
	match what:
		"animal":
			return Array(Const.ANIMALS)
		"look":
			return range(Art.skin_count(p["animal"]))
		"hat":
			return Array(Art.hat_ids())
	return []


func _grid_value(slot: int, what: String) -> Variant:
	var p: Dictionary = Game.players[slot]
	match what:
		"animal":
			return p["animal"]
		"look":
			return int(p["skin"])
		_:
			return str(p.get("hat", ""))


func _open_grid(slot: int, what: String) -> void:
	var pn: Dictionary = panels[slot]
	var p: Dictionary = Game.players[slot]
	pn["grid"] = what
	pn["cur"] = maxi(0, grid_items(slot, what).find(_grid_value(slot, what)))
	# BACK puts everything back the way it was
	pn["orig"] = {"animal": p["animal"], "skin": int(p["skin"]), "hat": str(p.get("hat", ""))}
	Audio.sfx("ui_confirm", -6.0)


## Moving the cursor tries the pick on right away (you see your animal change
## in the stall); JUMP keeps it, BACK undoes it, HEAVY lands on a random one.
func _grid_input(slot: int, d: String) -> void:
	var pn: Dictionary = panels[slot]
	var what := str(pn["grid"])
	var items := grid_items(slot, what)
	var n := items.size()
	if n == 0:
		pn.erase("grid")
		return
	var p: Dictionary = Game.players[slot]
	if Controls.menu(d, Controls.M.BACK) or Controls.menu(d, Controls.M.START):
		var o: Dictionary = pn["orig"]
		p["animal"] = o["animal"]
		p["skin"] = o["skin"]
		p["hat"] = o["hat"]
		pn.erase("grid")
		_restyle(slot, false)
		Audio.sfx("ui_back", -6.0)
		return
	if Controls.menu(d, Controls.M.CONFIRM):
		pn.erase("grid")
		var f := fighter_of(slot)
		if what == "animal" and f != null:
			Audio.voice(f.def.voice_select, -4.0)
			if _pick_voice_cool <= 0.0 and room == &"barn":
				_pick_voice_cool = 1.2
				Announcer.say_category("pick_%s" % p["animal"], 1)
		else:
			Audio.sfx("prop_pickup" if what == "hat" else "ui_confirm", -4.0)
		return
	var cur := clampi(int(pn["cur"]), 0, n - 1)
	var was := cur
	if Controls.menu(d, Controls.M.ALT2) and n > 1:
		while cur == was:
			cur = rng.randi() % n
	if Controls.menu(d, Controls.M.LEFT):
		cur = (cur + n - 1) % n
	if Controls.menu(d, Controls.M.RIGHT):
		cur = (cur + 1) % n
	var rows := ceili(float(n) / GRID_COLS)
	if Controls.menu(d, Controls.M.UP) or Controls.menu(d, Controls.M.DOWN):
		var dir := -1 if Controls.menu(d, Controls.M.UP) else 1
		var r := (int(cur / GRID_COLS) + dir + rows) % rows
		cur = mini(r * GRID_COLS + cur % GRID_COLS, n - 1)
	if cur == was:
		return
	pn["cur"] = cur
	match what:
		"animal":
			p["animal"] = items[cur]
			p["skin"] = 0
		"look":
			_set_look(p, int(items[cur]))
		"hat":
			p["hat"] = str(items[cur])
	_restyle(slot, false)
	Audio.sfx("ui_move", -8.0)


## A look can come with a hat (a costume): it goes on if the head is bare,
## and comes off again when the look changes while it's still worn.
func _set_look(p: Dictionary, skin: int) -> void:
	var was := Art.skin_hat(p["animal"], int(p["skin"]))
	if was != "" and str(p.get("hat", "")) == was:
		p["hat"] = ""
	p["skin"] = skin
	var hat := Art.skin_hat(p["animal"], skin)
	if hat != "" and str(p.get("hat", "")) == "":
		p["hat"] = hat


func _close_panel(slot: int) -> void:
	var pn: Dictionary = panels.get(slot, {})
	if pn.get("kind", &"") == &"rules":
		rules_owner = -1
		Game.save_all()
	panels.erase(slot)
	_unlock_next.append(slot)
	Audio.sfx("ui_back", -6.0)


func _wardrobe_change(slot: int, what: String, step: int) -> void:
	var p: Dictionary = Game.players[slot]
	match what:
		"animal":
			var idx := Const.ANIMALS.find(p["animal"])
			p["animal"] = Const.ANIMALS[(idx + step + Const.ANIMALS.size()) % Const.ANIMALS.size()]
			p["skin"] = 0
		"look":
			var n := Art.skin_count(p["animal"])
			_set_look(p, (int(p["skin"]) + step + n) % n)
		"hat":
			var ids := Art.hat_ids()
			var i := ids.find(str(p.get("hat", "")))
			p["hat"] = ids[(maxi(i, 0) + step + ids.size()) % ids.size()]
		"team":
			p["team"] = (int(p["team"]) + 1) % 2
		_:
			return
	_restyle(slot)
	var f := fighter_of(slot)
	if what == "animal" and f != null:
		Audio.voice(f.def.voice_select, -4.0)
		if _pick_voice_cool <= 0.0 and room == &"barn":
			_pick_voice_cool = 1.2
			Announcer.say_category("pick_%s" % p["animal"], 1)
	else:
		Audio.sfx("prop_pickup" if what == "hat" else "ui_move", -4.0)


## Wardrobe random picks: flick through animals, slowing down, then land.
func _tick_spins(delta: float) -> void:
	for slot in panels.keys():
		var pn: Dictionary = panels[slot]
		if float(pn.get("spin", 0.0)) <= 0.0:
			continue
		pn["spin"] = float(pn["spin"]) - delta
		pn["spin_t"] = float(pn["spin_t"]) - delta
		var p: Dictionary = Game.players[slot]
		if float(pn["spin_t"]) <= 0.0 or float(pn["spin"]) <= 0.0:
			pn["spin_t"] = lerpf(0.16, 0.05, clampf(float(pn["spin"]) / 0.7, 0.0, 1.0))
			var a: StringName = p["animal"]
			while a == p["animal"]:
				a = Const.ANIMALS[rng.randi() % Const.ANIMALS.size()]
			p["animal"] = a
			p["skin"] = rng.randi() % maxi(1, Art.skin_count(a))
			var landed := float(pn["spin"]) <= 0.0
			_restyle(slot, landed)
			if landed:
				pn["spin"] = 0.0
				var f := fighter_of(slot)
				if f != null:
					Audio.voice(f.def.voice_select, -2.0)
					Audio.sfx("prize_wheel_ding", -4.0)
			else:
				Audio.sfx("prize_wheel_tick", -10.0)


## Rebuild a fighter after its animal, look, hat or team changed.
func _restyle(slot: int, poof: bool = true) -> void:
	var f := fighter_of(slot)
	if f == null:
		return
	var p: Dictionary = Game.players[slot]
	f.def = Animals.get_def(p["animal"])
	f.skin = int(p["skin"])
	f.team = int(p["team"])
	f.color = Game.slot_color(slot)
	f.visual.hat_lost = false
	f._rebuild_body()
	if poof:
		fx.poof(f.center())


# ------------------------------------------------------------------ online mirror

## Client: the host's room with nothing of our own in it; fighters, toys and
## the dummy's swing all come from the host's snapshots.
func _mirror_room() -> void:
	for c in world.get_children():
		c.queue_free()
	stage = StageYard.new() if room == &"yard" else StageBarn.new()
	stage.hazards_on = true
	world.add_child(stage)
	stage.build(self)
	if room == &"barn":
		_dummy = TrainingDummy.new()
		world.add_child(_dummy)
		_dummy.setup(self, Vector2(312, StageBarn.LOFT_Y))
	else:
		_make_parade()
	prop_max = 0
	_prop_t = INF
	phase = Phase.FIGHT
	fighting = true
	Net.as_replay("A", &"music", func() -> void: Audio.music(stage.music))


func net_pack() -> Dictionary:
	var fs: Array = []
	for f in fighters:
		if is_instance_valid(f):
			fs.append([f.slot, str(f.def.id), f.skin, f.team, f.net_pack(), str(Game.players[f.slot].get("hat", ""))])
	var ps: Array = []
	for c in world.get_children():
		if c is Prop and not c.is_queued_for_deletion():
			ps.append([c.get_instance_id(), str((c as Prop).kind), (c as Prop).net_pack()])
	var swings: Array = []
	if stage is StageBarn:
		for s in (stage as StageBarn).signs:
			swings.append(snappedf(float(s["swing"]), 0.01))
	return {
		"l": [panels, rules_owner, snappedf(_countdown, 0.01), _door_t, swings],
		"f": fs,
		"p": ps,
		"dm": _dummy.net_pack() if _dummy != null and is_instance_valid(_dummy) else [],
	}


func net_apply(a: Dictionary, b: Dictionary, k: float) -> void:
	if stage == null:
		return
	var l: Array = a["l"]
	panels = l[0]
	rules_owner = int(l[1])
	_countdown = float(l[2])
	_door_t.assign(l[3])
	if stage is StageBarn:
		var sw: Array = l[4]
		var signs: Array = (stage as StageBarn).signs
		for i in mini(sw.size(), signs.size()):
			signs[i]["swing"] = float(sw[i])
	_net_fighters(a["f"], b.get("f", []), k)
	_net_props_apply(a["p"], b.get("p", []), k)
	if _dummy != null and not (a["dm"] as Array).is_empty():
		_dummy.net_apply(a["dm"])


## A toy that previews the mode: Golden Egg drops a golden egg into the barn,
## Barn Ball a ball. Swapping modes takes the old toy away.
var _toy: Prop = null


func _mode_toy() -> void:
	if _toy != null and is_instance_valid(_toy):
		fx.poof(_toy.global_position)
		_toy.queue_free()
	_toy = null
	var kind: StringName = {"golden_egg": &"golden_egg", "barn_ball": &"barn_ball"}.get(str(Game.rules.get("mode", "")), &"")
	if kind == &"":
		return
	_toy = spawn_prop(kind, Vector2(240, 60))
	fx.sparkle(Vector2(240, 60), Const.GOLD)


func _after_mode_change() -> void:
	_mode_toy()
	if Game.is_teams():
		var t := {}
		for s in Game.active_slots():
			t[int(Game.players[s]["team"])] = true
		if t.size() < 2:
			var k := 0
			for s in Game.active_slots():
				Game.players[s]["team"] = k % 2
				k += 1
	for s in Game.active_slots():
		_restyle(s)


# ------------------------------------------------------------------ barn

## Headbutt signs and +CPU plaques: jump into them from below, or hit them.
## `hit` is true for attacks: only a real hit sends a CPU home, so hopping
## around under a -CPU plaque can't remove one by accident.
func bonk(sid: StringName, slot: int, by: Fighter, hit: bool = false) -> void:
	var key := "%s%d" % [sid, slot]
	if float(_bump_cool.get(key, 0.0)) > 0.0:
		return
	_bump_cool[key] = BUMP_COOL
	var sb := stage as StageBarn
	match sid:
		&"mode":
			RulesScreen._change("mode", 1)
			_after_mode_change()
			Announcer.say_category("mode_" + Game.mode_id(), 2)
		&"rounds":
			Game.rules["rounds_to_win"] = int(Game.rules["rounds_to_win"]) % 9 + 1
		&"farm":
			RulesScreen._change("stage", 1)
		&"cpu":
			var p: Dictionary = Game.players[slot]
			if p["joined"] and not hit:
				return
			_bump_cool[key] = 1.0
			_toggle_cpu(slot)
			return
	sb.bump_sign(sid)
	Audio.sfx("sign_thunk", -3.0)
	if by != null:
		fx.text_pop(by.center() + Vector2(0, -24), "BONK!", Const.CREAM)
	Game.save_all()


func _toggle_cpu(slot: int) -> void:
	var p: Dictionary = Game.players[slot]
	if p["joined"] and not p["cpu"]:
		return
	if p["joined"]:
		_despawn(slot)
		p["joined"] = false
		p["cpu"] = false
		Audio.sfx("ui_back")
		return
	p["joined"] = true
	p["cpu"] = true
	p["device"] = ""
	p["ready"] = true
	p["animal"] = Const.ANIMALS[rng.randi() % Const.ANIMALS.size()]
	p["skin"] = rng.randi() % Art.skin_count(p["animal"])
	var ids := Art.hat_ids()
	p["hat"] = ids[rng.randi() % ids.size()] if rng.randf() < 0.6 else ""
	p["team"] = _balanced_team(slot)
	_door_t[slot] = 0.6
	_spawn(slot, true)
	Audio.sfx("ui_join")
	Announcer.say_category("cpu", 1)


func door_open(slot: int) -> bool:
	return Game.players[slot]["joined"] or _door_t[slot] > 0.0


## 0 = shut, 1 = wide open; doors bang open over 0.25 s when someone joins.
func door_amount(slot: int) -> float:
	if not door_open(slot):
		return 0.0
	return clampf((0.6 - _door_t[slot]) / 0.25, 0.0, 1.0) if _door_t[slot] > 0.0 else 1.0


func in_wagon(f: Fighter) -> bool:
	return f != null and f.on_floor() and (stage as StageBarn).wagon_zone.has_point(f.global_position)


func is_ready(slot: int) -> bool:
	var p: Dictionary = Game.players[slot]
	if not p["joined"]:
		return false
	if p["cpu"]:
		return true
	return in_wagon(fighter_of(slot))


func countdown_left() -> float:
	return _countdown


## Why the match can't start yet, or "" when it can.
func start_blocker() -> String:
	var hs := humans()
	if hs.is_empty():
		return "PRESS JUMP TO JOIN"
	if Game.active_slots().size() < 2:
		return "NEED 2 ANIMALS: JUMP INTO +CPU"
	if Game.is_teams():
		var t := {}
		for s in Game.active_slots():
			t[int(Game.players[s]["team"])] = true
		if t.size() < 2:
			return "TEAMS NEED 2 SIDES"
	for h in hs:
		if not is_ready(h):
			return "EVERYBODY IN THE WAGON!"
	return ""


func board_line() -> String:
	return "GO GO GO!" if start_blocker() == "" else "UP: EDIT"


## Show "JUMP INTO IT" under a sign while someone human stands below it.
func headbutt_hint(sid: StringName) -> bool:
	for s in (stage as StageBarn).signs:
		if s["id"] != sid:
			continue
		var r: Rect2 = s["rect"]
		for f in fighters:
			if not Game.players[f.slot]["cpu"] and f.on_floor() and absf(f.global_position.x - r.get_center().x) < r.size.x * 0.5 and f.global_position.y - r.end.y < 60.0 and f.global_position.y > r.end.y:
				return true
	return false


func _tick_barn(delta: float) -> void:
	var sb := stage as StageBarn
	if (_toy == null or not is_instance_valid(_toy)) and str(Game.rules.get("mode", "")) in ["golden_egg", "barn_ball"]:
		_mode_toy()
	_tick_spins(delta)
	# headbutts: a human's head moving up through a sign or plaque
	for f in fighters:
		if f.brain != null or f.velocity.y >= -20.0:
			continue
		var head := Rect2(f.global_position.x - 5.0, f.global_position.y - f.body_h() - 3.0, 10.0, 6.0)
		for s in sb.signs:
			if head.intersects(s["rect"]):
				bonk(s["id"], 0, f)
		for st in sb.stalls:
			var p: Dictionary = Game.players[int(st["slot"])]
			if not (p["joined"] and not p["cpu"]) and head.intersects(st["plaque"]):
				bonk(&"cpu", int(st["slot"]), f)
	# CPUs follow the humans into the wagon
	var anyone_in := false
	for h in humans():
		if in_wagon(fighter_of(h)):
			anyone_in = true
	for f in fighters:
		if f.brain is LobbyBrain:
			var lb := f.brain as LobbyBrain
			lb.goal = Vector2(240.0 + (f.slot - 1.5) * 14.0, StageBarn.WAGON_BED_Y) if anyone_in else sb.home_of(f.slot)
	# the countdown
	var ok := start_blocker() == ""
	if ok and _countdown < 0.0:
		_countdown = COUNTDOWN
		_last_beep = -1
		Audio.sfx("horse_neigh", -4.0)
		hud.banner("EVERYBODY'S IN!", "Push HEAVY to go now.", Const.GOLD, 1.4)
	elif not ok and _countdown >= 0.0:
		_countdown = -1.0
		Audio.sfx("ui_unready")
	if _countdown >= 0.0:
		for d in Controls.devices():
			var s := _slot_of_device(d)
			if s >= 0 and Controls.menu(d, Controls.M.ALT2):
				_countdown = 0.0
		_countdown -= delta
		var whole := ceili(_countdown)
		if whole != _last_beep and whole > 0:
			_last_beep = whole
			Audio.sfx("countdown_beep")
			hud.countdown(whole)
		if _countdown <= 0.0:
			_countdown = -1.0
			hud.countdown(0)
			Audio.sfx("countdown_go")
			for h in humans():
				Game.players[h]["ready"] = true
			Game.save_all()
			Game.go(&"match")


# ------------------------------------------------------------------ yard

func _tick_yard(delta: float) -> void:
	_quit_armed = maxf(-1.0, _quit_armed - delta)
	if humans().is_empty():
		_idle += delta
		if _idle > 28.0 and Game.autotest.is_empty():
			_idle = 0.0
			Game.start_demo()
			return
	else:
		_idle = 0.0
	for pa in _parade:
		var s: HattedSprite = pa["s"]
		pa["x"] = float(pa["x"]) + float(pa["speed"]) * delta
		if float(pa["x"]) > 540.0:
			pa["x"] = -40.0 - rng.randf() * 80.0
			var a: StringName = Const.ANIMALS[rng.randi() % Const.ANIMALS.size()]
			s.style(a, rng.randi() % maxi(1, Art.skin_count(a)), Const.PLAYER_COLORS[rng.randi() % 4], _random_hat(), &"run")
		# they run along the yard's ground behind the doors (feet on the floor,
		# a small hop per stride), never at a height that reads as floating
		var hop := absf(sin(time * 6.0 + float(pa["speed"]))) * 2.0
		s.position = Vector2(float(pa["x"]), StageYard.FLOOR_Y - hop)


func _make_parade() -> void:
	_parade.clear()
	for i in 6:
		var a: StringName = Const.ANIMALS[rng.randi() % Const.ANIMALS.size()]
		var s := HattedSprite.new()
		world.add_child(s)
		s.style(a, rng.randi() % maxi(1, Art.skin_count(a)), Const.PLAYER_COLORS[i % 4], _random_hat(), &"run")
		s.z_index = -20
		_parade.append({"s": s, "x": -40.0 - i * 90.0, "speed": rng.randf_range(34.0, 48.0)})


func _random_hat() -> String:
	var ids := Art.hat_ids()
	if ids.size() <= 1 or rng.randf() < 0.3:
		return ""
	return ids[1 + rng.randi() % (ids.size() - 1)]


## Headbutt signs and CPU plaques take hits like the hayloft lantern does.
class SignHit:
	extends RefCounted
	var fe: FrontEnd
	var sid: StringName
	var slot := 0
	var r := Rect2()

	func rect() -> Rect2:
		return r

	func take_attack(by: Fighter, _dir: Vector2, _kb: float) -> void:
		if by != null and by.brain == null:
			fe.bonk(sid, slot, by, true)
