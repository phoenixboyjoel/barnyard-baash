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
	"announcer_voice": true,
	"outlines": true,
	"rumble": true,
}

const DEFAULT_RULES := {
	"mode": "ffa",
	"stage": "random",
	"rounds_to_win": 3,
	"stocks": 2,
	"props": 1,
	"cpu_level": 1,
	"time_limit": 60,
	"hazards": true,
}

const INT_RULES := ["rounds_to_win", "stocks", "props", "cpu_level", "time_limit"]

var settings: Dictionary = {}
var rules: Dictionary = {}
var players: Array[Dictionary] = []
var stats: Array[Dictionary] = []
var round_wins: Array[int] = [0, 0, 0, 0]
var team_wins: Array[int] = [0, 0]
var round_number: int = 0
var last_winner: int = -1
var main: Node = null
var autotest: Dictionary = {}
var session_rng := RandomNumberGenerator.new()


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
	if not autotest.is_empty():
		return
	var picks: Array = []
	for p in players:
		picks.append({"animal": str(p["animal"]), "skin": int(p["skin"]), "hat": str(p.get("hat", ""))})
	SaveGame.save(0, {"settings": settings, "rules": rules, "picks": picks})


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
	return rules.get("mode", "ffa") == "chaos"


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


func go(screen: StringName, params: Dictionary = {}) -> void:
	if main != null:
		main.show_screen(screen, params)
