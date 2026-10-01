class_name ModeRules
extends RefCounted
## How a round is won. The base class is Brawl: lives per round, last animal
## (or team) standing. Party modes override the hooks they need.

var m: Match
var id: StringName = &"brawl"
var display_name := "BRAWL"
var description := "Knock everyone off. Last animal standing wins the round."
## Online client: true once this mode shows the host's state (holders and
## scores come from the snapshot, not this machine's switched-off simulation).
var net_mirror := false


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
## Party modes send [PackedByteArray] whose first byte is NET_TAG, so a
## snapshot from the previous round's mode (Party Mix changes it every round,
## and the new round's setup can land after a snapshot) is never misread.
func net_pack() -> Array:
	return []


func net_apply(_a: Array) -> void:
	pass


## Host: a snapshot buffer that starts with this mode's tag.
func _net_buf(tag: int) -> StreamPeerBuffer:
	var b := StreamPeerBuffer.new()
	b.put_u8(tag)
	return b


## Client: the snapshot's buffer, read past the tag, or null when it is some
## other mode's (or empty).
func _net_reader(a: Array, tag: int) -> StreamPeerBuffer:
	if a.is_empty() or not a[0] is PackedByteArray:
		return null
	var r := StreamPeerBuffer.new()
	r.data_array = a[0]
	if r.get_size() < 1 or r.get_u8() != tag:
		return null
	net_mirror = true
	return r


## Points as hundredths, so int(points) and the HUD bars match the host's.
static func _put_points(b: StreamPeerBuffer, pts: Array[float]) -> void:
	for s in Const.MAX_PLAYERS:
		b.put_u16(clampi(int(pts[s] * 100.0), 0, 65535))


static func _get_points(r: StreamPeerBuffer, pts: Array[float]) -> void:
	for s in Const.MAX_PLAYERS:
		pts[s] = r.get_u16() / 100.0


func cleanup() -> void:
	pass
