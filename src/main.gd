extends Node
## Root. Owns exactly one screen at a time and the barn-door transition.

const SCREENS := {
	&"title": preload("res://src/lobby/yard_screen.gd"),
	&"lobby": preload("res://src/lobby/barn_screen.gd"),
	&"rules": preload("res://src/ui/rules_screen.gd"),
	&"match": preload("res://src/match/match.gd"),
	&"results": preload("res://src/ui/results_screen.gd"),
	&"settings": preload("res://src/ui/settings_screen.gd"),
	&"howto": preload("res://src/ui/howto_screen.gd"),
	&"records": preload("res://src/ui/records_screen.gd"),
	&"online": preload("res://src/ui/online_screen.gd"),
	&"net_wait": preload("res://src/ui/net_wait_screen.gd"),
}

var current: Node = null
var current_name: StringName = &""
var current_params: Dictionary = {}
## The screen being switched to (equals current once the doors open); online
## welcomes use it so a friend who connects mid-transition lands right.
var target_name: StringName = &""
var target_params: Dictionary = {}
## Online client: a screen change that arrived mid-transition, done after it.
var _queued: Array = []
var _door: DoorTransition
var _busy := false


func _ready() -> void:
	Game.main = self
	_door = DoorTransition.new()
	add_child(_door)
	if not Game.autotest.is_empty():
		_setup_autotest()
		return
	show_screen(&"title", {}, true)


func _setup_autotest() -> void:
	var at := Game.autotest
	var mode := str(at.get("autotest", "sim"))
	if at.has("net"):
		_setup_net(str(at["net"]))
		return
	if mode == "flow":
		# --animals=cow,... starts from fresh players with those picks (reproducible flows)
		if at.has("animals"):
			Game.reset_players()
			var picks: Array = str(at["animals"]).split(",", false)
			for i in mini(picks.size(), Const.MAX_PLAYERS):
				Game.players[i]["animal"] = StringName(picks[i])
		show_screen(&"title", {}, true)
		return
	var n := int(at.get("cpus", "4"))
	var animals: Array = str(at.get("animals", "")).split(",", false)
	Game.reset_players()
	for i in n:
		var p := Game.players[i]
		p["joined"] = true
		p["cpu"] = true
		p["device"] = ""
		if i < animals.size():
			p["animal"] = StringName(animals[i])
		else:
			p["animal"] = Const.ANIMALS[Game.session_rng.randi() % Const.ANIMALS.size()]
		p["skin"] = i % 3
		var skins: Array = str(at.get("skins", "")).split(",", false)
		if i < skins.size():
			p["skin"] = int(skins[i])
		p["team"] = 0 if i % 2 == 0 else 1
		if at.has("hats"):
			var ids := Art.hat_ids()
			p["hat"] = ids[1 + (i * 5 + int(at.get("seed", "0"))) % (ids.size() - 1)] if ids.size() > 1 else ""
	if at.has("human"):
		Game.players[0]["cpu"] = false
		Game.players[0]["device"] = Controls.KB1
	Game.rules["rounds_to_win"] = int(at.get("rounds", str(Game.DEFAULT_RULES["rounds_to_win"])))
	Game.rules["stocks"] = int(at.get("stocks", str(Game.DEFAULT_RULES["stocks"])))
	Game.rules["mode"] = str(at.get("mode", "ffa"))
	Game.rules["cpu_level"] = int(at.get("level", "1"))
	Game.rules["time_limit"] = int(at.get("time_limit", "60"))
	if at.has("stage"):
		Game.rules["stage"] = str(at["stage"])
	if at.has("shuffle"):
		Game.rules["shuffle"] = int(at["shuffle"])
	if at.has("perks"):
		Game.rules["perks"] = int(at["perks"])
	if mode == "screen":
		Game.new_match_stats()
		for i in n:
			Game.round_wins[i] = [3, 1, 2, 0][i]
			Game.stats[i]["kos"] = [5, 2, 3, 1][i]
			Game.stats[i]["falls"] = [2, 6, 4, 5][i]
			Game.stats[i]["self_kos"] = [0, 3, 1, 1][i]
			Game.stats[i]["throws"] = [2, 4, 7, 1][i]
			Game.stats[i]["dizzied"] = [1, 3, 0, 2][i]
		Game.last_winner = 0
		if at.has("human"):
			Game.players[0]["ready"] = at.has("ready")
		show_screen(StringName(str(at.get("screen", "title"))), {}, true)
		if at.has("door"):
			# freeze the transition doors part-way shut for a screenshot
			_door._set_amount(float(at["door"]))
	else:
		show_screen(&"match", {}, true)


## Online tests on one machine: --net=host opens a barn, --net=join:IP joins
## one (optionally --port=N). Run one of each.
func _setup_net(how: String) -> void:
	var port := int(Game.autotest.get("port", str(Net.PORT)))
	for key in ["rounds_to_win", "stocks", "time_limit", "events", "modifiers", "perks", "props"]:
		if Game.autotest.has(key):
			Game.rules[key] = int(Game.autotest[key])
	if Game.autotest.has("mode"):
		Game.rules["mode"] = str(Game.autotest["mode"])
	if how == "host":
		# --animals=cow,fox picks per slot; --cpu_slots=2,3 adds CPUs there
		if Game.autotest.has("animals"):
			var picks: Array = str(Game.autotest["animals"]).split(",", false)
			for i in mini(picks.size(), Const.MAX_PLAYERS):
				Game.players[i]["animal"] = StringName(picks[i])
		if Game.autotest.has("cpu_slots"):
			for c in str(Game.autotest["cpu_slots"]).split(",", false):
				var cp: Dictionary = Game.players[int(c)]
				cp["joined"] = true
				cp["cpu"] = true
				cp["device"] = ""
		Net.host(port)
		show_screen(&"lobby", {}, true)
	elif how.begins_with("join:"):
		Net.join(how.substr(5), port)
		show_screen(&"title", {}, true)
	elif how == "host_code":
		Net.host_code()
		show_screen(&"lobby", {}, true)
	elif how.begins_with("join_code:"):
		Net.join_code(how.substr(10))
		show_screen(&"title", {}, true)


func show_screen(screen: StringName, params: Dictionary = {}, instant: bool = false) -> void:
	if _busy:
		if Net.mirroring():
			_queued = [screen, params]
		return
	target_name = screen
	target_params = params
	Net.host_screen(screen, params)
	if instant or str(Game.autotest.get("autotest", "")) in ["sim", "screen"]:
		_swap(screen, params)
		return
	_busy = true
	await _door.close()
	_swap(screen, params)
	await _door.open()
	_busy = false
	if not _queued.is_empty():
		var q := _queued
		_queued = []
		show_screen(q[0], q[1])


func _swap(screen: StringName, params: Dictionary) -> void:
	get_tree().paused = false
	Juice.reset()
	Audio.stop_all_loops()
	if current != null:
		current.queue_free()
		remove_child(current)
	var script: GDScript = SCREENS.get(screen, SCREENS[&"title"])
	current = script.new()
	current_name = screen
	current_params = params
	if current.has_method("configure"):
		current.configure(params)
	add_child(current)
	move_child(_door, -1)


var _shot_t := 0.0
var _shot_n := 0
var _run_t := 0.0


var _key_script: Array = []


## --keys=0.8:space,1.2:enter,... presses (and 0.08 s later releases) physical keys.
## A third field holds the key that long: 1.0:a:0.9 walks left for 0.9 s.
func _run_key_script(t: float) -> void:
	if _key_script.is_empty() and Game.autotest.has("keys"):
		for step in str(Game.autotest["keys"]).split(","):
			var kv := step.split(":")
			if kv.size() >= 2:
				_key_script.append({"t": float(kv[0]), "key": kv[1], "done": 0, "hold": float(kv[2]) if kv.size() > 2 else 0.08})
	for s in _key_script:
		if s["done"] == 0 and t >= float(s["t"]):
			s["done"] = 1
			_send_key(str(s["key"]), true)
		elif s["done"] == 1 and t >= float(s["t"]) + float(s["hold"]):
			s["done"] = 2
			_send_key(str(s["key"]), false)


func _send_key(key_name: String, pressed: bool) -> void:
	var codes := {"space": KEY_SPACE, "enter": KEY_ENTER, "esc": KEY_ESCAPE, "up": KEY_UP, "down": KEY_DOWN,
		"left": KEY_LEFT, "right": KEY_RIGHT, "f": KEY_F, "g": KEY_G, "h": KEY_H, "slash": KEY_SLASH, "a": KEY_A, "d": KEY_D, "s": KEY_S, "w": KEY_W,
		"j": KEY_J, "k": KEY_K, "l": KEY_L, "z": KEY_Z, "x": KEY_X, "c": KEY_C}
	var ev := InputEventKey.new()
	ev.physical_keycode = codes.get(key_name, KEY_SPACE)
	ev.keycode = ev.physical_keycode
	ev.pressed = pressed
	Input.parse_input_event(ev)


func _process(delta: float) -> void:
	var mode: String = Game.autotest.get("autotest", "")
	if mode == "flow":
		_run_t += delta
		_run_key_script(_run_t)
		if Game.autotest.has("shots"):
			_shot_t += delta
			if _shot_t >= float(Game.autotest.get("shot_every", "1.0")):
				_shot_t = 0.0
				_shot_n += 1
				var d := str(Game.autotest["shots"])
				DirAccess.make_dir_recursive_absolute(d)
				get_viewport().get_texture().get_image().save_png("%s/flow_%03d_%s.png" % [d, _shot_n, current_name])
		if _run_t > float(Game.autotest.get("seconds", "30")):
			print("FLOW END screen=%s" % current_name)
			get_tree().quit()
		return
	if mode != "screen":
		return
	_run_t += delta
	if Game.autotest.has("keys"):
		_run_key_script(_run_t)
	if Game.autotest.has("shots"):
		_shot_t += delta
		if _shot_t >= float(Game.autotest.get("shot_every", "1.0")):
			_shot_t = 0.0
			_shot_n += 1
			var dir := str(Game.autotest["shots"])
			DirAccess.make_dir_recursive_absolute(dir)
			get_viewport().get_texture().get_image().save_png("%s/%s_%02d.png" % [dir, current_name, _shot_n])
	if Game.autotest.has("goto") and _run_t > float(Game.autotest.get("goto_at", "1.0")) and current_name != StringName(Game.autotest["goto"]):
		_swap(StringName(Game.autotest["goto"]), {})
	if _run_t > float(Game.autotest.get("seconds", "3")):
		get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_F11 or (event.physical_keycode == KEY_ENTER and event.alt_pressed):
			Game.settings["fullscreen"] = not bool(Game.settings.get("fullscreen", false))
			Game.apply_settings()
			Game.save_all()
