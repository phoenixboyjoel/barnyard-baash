class_name ModeRules
extends RefCounted
## How a round is won. The base class is Brawl: lives per round, last animal
## (or team) standing. Party modes override the hooks they need.

var m: Match
var id: StringName = &"brawl"
var display_name := "BRAWL"
var description := "Knock everyone off. Last animal standing wins the round."


static func create(mode: String) -> ModeRules:
	match mode:
		"golden_egg":
			return ModeGoldenEgg.new()
		"barn_ball":
			return ModeBarnBall.new()
		"hot_potato":
			return ModeHotPotato.new()
		"mud_wallow":
			return ModeMudWallow.new()
	return ModeRules.new()


func setup(p_m: Match) -> void:
	m = p_m


func forced_stage() -> StringName:
	return &""


func uses_stocks() -> bool:
	return true


func stocks_for_round() -> int:
	return int(Game.rules.get("stocks", 2))


func allow_props() -> bool:
	return true


## Lets a mode veto round modifiers that break it.
func allow_modifier(_mod: Dictionary) -> bool:
	return true


func allow_hazards() -> bool:
	return bool(Game.rules.get("hazards", true))


func respawn_delay() -> float:
	return 1.3


func round_start() -> void:
	pass


func fight_start() -> void:
	pass


func tick(_delta: float) -> void:
	pass


## Returns true when the fighter is out for the rest of the round.
func on_ko(f: Fighter, _killer: int) -> bool:
	f.stocks -= 1
	return f.stocks <= 0


func on_time_up() -> void:
	m.start_sudden_death()


## Empty while the round goes on; otherwise {"winner": slot, "team": team, "draw": bool}.
func check_end() -> Dictionary:
	var alive: Array[Fighter] = []
	for f in m.fighters:
		if not f.eliminated:
			alive.append(f)
	if Game.is_teams():
		var teams := {}
		for f in alive:
			teams[f.team] = true
		if teams.size() > 1:
			return {}
	elif alive.size() > 1:
		return {}
	if alive.is_empty():
		return {"draw": true}
	return {"winner": alive[0].slot, "team": alive[0].team, "draw": false}


## Text shown on a player's HUD card instead of hearts when uses_stocks() is false.
func card_value(_slot: int) -> String:
	return ""


## 0..1 progress bar on a player's HUD card, or -1 for none.
func card_progress(_slot: int) -> float:
	return -1.0


func draw_hud(_c: Control) -> void:
	pass


## Online: whatever this mode's HUD and drawing need on a mirror.
func net_pack() -> Array:
	return []


func net_apply(_a: Array) -> void:
	pass


func cleanup() -> void:
	pass
