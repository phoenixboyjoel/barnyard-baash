extends Node
## Session state: settings, rules, the four player slots, match stats, and
## screen navigation through Main.

const DEFAULT_SETTINGS := {
	"master": 0.8,
	"music": 0.55,
	"sfx": 0.9,
	"voice": 0.9,
	"fullscreen": false,
	"shake": 1.0,
	"camera_zoom": true,
	"announcer_voice": true,
	"outlines": true,
	"rumble": true,
	"last_join": "",
}

## Short, punchy rounds (Stick Fight pacing): one life, first to five.
const DEFAULT_RULES := {
	"mode": "ffa",
	"stage": "random",
	"rounds_to_win": 5,
	"stocks": 1,
	"props": 1,
	"cpu_level": 1,
	"time_limit": 60,
	"hazards": true,
	"events": 1,
	"modifiers": 1,
	"perks": 1,
	"ghosts": 1,
	"shuffle": 0,
}

const INT_RULES := ["rounds_to_win", "stocks", "props", "cpu_level", "time_limit", "events", "modifiers", "perks", "ghosts", "shuffle"]
## Party Mix picks one of these per round.
const PARTY_MODES := ["ffa", "chaos", "golden_egg", "hot_potato", "mud_wallow"]

var settings: Dictionary = {}
var rules: Dictionary = {}
## The mode actually being played this round (Party Mix changes it every round).
var round_mode := ""
## Perk cards each slot has picked this match (ROUNDS style); reset every match.
var perks: Array = [[], [], [], []]
var players: Array[Dictionary] = []
var stats: Array[Dictionary] = []
var round_wins: Array[int] = [0, 0, 0, 0]
var team_wins: Array[int] = [0, 0]
var round_number: int = 0
var last_winner: int = -1
var main: Node = null
var autotest: Dictionary = {}
var session_rng := RandomNumberGenerator.new()
var demo := false
var records: Dictionary = {}
var _demo_backup: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	session_rng.randomize()
	_parse_args()
	reset_players()
	settings = DEFAULT_SETTINGS.duplicate(true)
	rules = DEFAULT_RULES.duplicate(true)
	var data := SaveGame.load_slot(0)
	if not data.is_empty():
		var s: Dictionary = data.get("settings", {})
		for k in s:
			if settings.has(k):
				settings[k] = s[k]
		var r: Dictionary = data.get("rules", {})
		for k in r:
			if rules.has(k):
				rules[k] = int(r[k]) if k in INT_RULES else r[k]
		# saves from before Barnyard Happenings still hold the old untouched defaults
		# (3 rounds, 2 lives): move them to the new quick-round pacing once
		if not r.has("events") and int(rules["rounds_to_win"]) == 3 and int(rules["stocks"]) == 2:
			rules["rounds_to_win"] = 5
			rules["stocks"] = 1
		var rec: Variant = data.get("records", {})
		if typeof(rec) == TYPE_DICTIONARY:
			records = rec
		var picks: Array = data.get("picks", [])
		for i in mini(picks.size(), Const.MAX_PLAYERS):
			var p: Dictionary = picks[i]
			var a := StringName(str(p.get("animal", "cow")))
			if a in Const.ANIMALS:
				players[i]["animal"] = a
			players[i]["skin"] = int(p.get("skin", 0))
			players[i]["hat"] = str(p.get("hat", ""))
	apply_settings.call_deferred()


func _parse_args() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			var kv := arg.substr(2).split("=", true, 1)
			autotest[kv[0]] = kv[1] if kv.size() > 1 else "1"
	# the browser build takes the same test settings from the page address
	# (?autotest=flow&net=join_code:12345...), but only when served locally
	if OS.has_feature("web"):
		var host_name := str(JavaScriptBridge.eval("window.location.hostname", true))
		if host_name == "localhost" or host_name == "127.0.0.1":
			var q := str(JavaScriptBridge.eval("window.location.search", true)).trim_prefix("?")
			for pair in q.split("&", false):
				var kv2 := pair.split("=", true, 1)
				autotest[kv2[0].uri_decode()] = kv2[1].uri_decode() if kv2.size() > 1 else "1"


func reset_players() -> void:
	players.clear()
	for i in Const.MAX_PLAYERS:
		players.append({
			"joined": false,
			"cpu": false,
			"device": "",
			"animal": Const.ANIMALS[i % Const.ANIMALS.size()],
			"skin": 0,
			"hat": "",
			"team": 0 if i < 2 else 1,
			"ready": false,
		})


func apply_settings() -> void:
	Audio.apply_volumes()
	var fs: bool = settings.get("fullscreen", false)
	if not OS.has_feature("headless") and autotest.is_empty():
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fs else DisplayServer.WINDOW_MODE_WINDOWED)


func save_all() -> void:
	if not autotest.is_empty() or Net.is_client():
		return
	var picks: Array = []
	for p in players:
		picks.append({"animal": str(p["animal"]), "skin": int(p["skin"]), "hat": str(p.get("hat", ""))})
	SaveGame.save(0, {"settings": settings, "rules": rules, "picks": picks, "records": records})


func active_slots() -> Array[int]:
	var out: Array[int] = []
	for i in Const.MAX_PLAYERS:
		if players[i]["joined"]:
			out.append(i)
	return out


func is_teams() -> bool:
	var m: String = rules.get("mode", "ffa")
	return m == "teams" or m == "barn_ball"


func is_chaos() -> bool:
	return mode_id() == "chaos"


## The rules mode, except in Party Mix where it is this round's pick.
func mode_id() -> String:
	var m := str(rules.get("mode", "ffa"))
	if m == "party" and round_mode != "":
		return round_mode
	return m


func slot_color(slot: int) -> Color:
	if slot < 0 or slot >= Const.MAX_PLAYERS:
		return Color.WHITE
	if is_teams():
		return Const.TEAM_COLORS[int(players[slot]["team"]) % 2]
	return Const.PLAYER_COLORS[slot]


func slot_name(slot: int) -> String:
	if slot < 0 or slot >= Const.MAX_PLAYERS:
		return "THE FARM"
	if players[slot]["cpu"]:
		return "CPU %d" % (slot + 1)
	return "P%d" % (slot + 1)


func same_team(a: int, b: int) -> bool:
	if not is_teams() or a < 0 or b < 0:
		return false
	return int(players[a]["team"]) == int(players[b]["team"])


func new_match_stats() -> void:
	perks = [[], [], [], []]
	stats.clear()
	for i in Const.MAX_PLAYERS:
		stats.append({
			"kos": 0, "falls": 0, "self_kos": 0, "hits": 0, "heavy_hits": 0,
			"throws": 0, "catches": 0, "grabs": 0, "team_slaps": 0, "dizzied": 0,
			"launched": 0, "rounds": 0, "biggest_hit": 0.0, "prop_hits": 0,
		})
	round_wins = [0, 0, 0, 0]
	team_wins = [0, 0]
	round_number = 0
	last_winner = -1


func stat_add(slot: int, key: String, amount: float = 1.0) -> void:
	if slot < 0 or slot >= stats.size():
		return
	stats[slot][key] = stats[slot].get(key, 0) + amount


## Folds a finished match into the lifetime records. Humans only, never demos.
func record_match(winner: int, is_team: bool) -> void:
	if demo or not autotest.is_empty():
		return
	var humans := 0
	for s in active_slots():
		if not players[s]["cpu"]:
			humans += 1
	if humans == 0:
		return
	records["matches"] = int(records.get("matches", 0)) + 1
	records["rounds"] = int(records.get("rounds", 0)) + round_number
	var plays: Dictionary = records.get("animal_plays", {})
	var wins: Dictionary = records.get("animal_wins", {})
	for s in active_slots():
		var p: Dictionary = players[s]
		var st: Dictionary = stats[s]
		records["falls"] = int(records.get("falls", 0)) + int(st.get("falls", 0))
		records["self_kos"] = int(records.get("self_kos", 0)) + int(st.get("self_kos", 0))
		records["goals"] = int(records.get("goals", 0)) + int(st.get("goals", 0))
		records["biggest_hit"] = maxf(float(records.get("biggest_hit", 0.0)), float(st.get("biggest_hit", 0.0)))
		if p["cpu"]:
			continue
		var id := str(p["animal"])
		plays[id] = int(plays.get(id, 0)) + 1
		var won := (is_team and int(p["team"]) == winner) or (not is_team and s == winner)
		if won:
			wins[id] = int(wins.get(id, 0)) + 1
	records["animal_plays"] = plays
	records["animal_wins"] = wins
	save_all()


## Attract mode: four CPUs play a short random match until someone presses a button.
func start_demo() -> void:
	_demo_backup = {"players": players.duplicate(true), "rules": rules.duplicate(true)}
	demo = true
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = players[i]
		p["joined"] = true
		p["cpu"] = true
		p["device"] = ""
		p["animal"] = Const.ANIMALS[session_rng.randi() % Const.ANIMALS.size()]
		p["skin"] = session_rng.randi() % maxi(1, Art.skin_count(p["animal"]))
		var ids := Art.hat_ids()
		p["hat"] = ids[session_rng.randi() % ids.size()]
		p["team"] = 0 if i < 2 else 1
	var modes := ["ffa", "chaos", "golden_egg", "hot_potato", "mud_wallow", "barn_ball", "teams", "party", "party"]
	rules["mode"] = modes[session_rng.randi() % modes.size()]
	rules["rounds_to_win"] = 2
	rules["stocks"] = 1
	rules["shuffle"] = 0
	rules["stage"] = "random"
	rules["cpu_level"] = 2
	go(&"match")


func end_demo() -> void:
	if not demo:
		return
	demo = false
	# the demo's shuffled animals must not leak into the real lobby picks
	_picks_backup.clear()
	players = _demo_backup.get("players", players)
	rules = _demo_backup.get("rules", rules)
	go(&"title")


## Animal Shuffle swaps everyone's animal between rounds. The lobby picks are
## kept here and put back as soon as the match is over.
var _picks_backup: Array = []


func backup_picks() -> void:
	if not _picks_backup.is_empty():
		return
	for p in players:
		_picks_backup.append([p["animal"], p["skin"]])


func restore_picks() -> void:
	for i in mini(_picks_backup.size(), players.size()):
		players[i]["animal"] = _picks_backup[i][0]
		players[i]["skin"] = _picks_backup[i][1]
	_picks_backup.clear()


func go(screen: StringName, params: Dictionary = {}) -> void:
	if screen != &"match":
		restore_picks()
	if main != null:
		main.show_screen(screen, params)
