extends Node

# Mutable state of the current match. Cleared via reset() at match start.
# DO NOT store persistent data here - that lives in SaveManager.

var mode: StringName = &"ffa"  # &"ffa" | &"stocks" | &"modifier_ffa"
var stage_id: StringName = &""
var modifier_id: StringName = &""
var fighters: Array[Dictionary] = []  # [{slot, animal_id, score, stocks, damage_pct}]
var round_index: int = 0
var animal_picks: Dictionary = {}  # slot -> animal_id (StringName) - set by CharacterSelect, read by DebugMatch

func reset() -> void:
	mode = &"ffa"
	stage_id = &""
	modifier_id = &""
	fighters.clear()
	round_index = 0

func register_fighter(slot: int, animal_id: StringName, stocks: int = 3) -> void:
	fighters.append({
		"slot": slot,
		"animal_id": animal_id,
		"score": 0,
		"stocks": stocks,
		"damage_pct": 0.0,
	})

func get_fighter(slot: int) -> Dictionary:
	for f in fighters:
		if f.slot == slot:
			return f
	return {}

func add_score(slot: int, delta: int = 1) -> void:
	for f in fighters:
		if f.slot == slot:
			f.score += delta
			return

func decrement_stocks(slot: int) -> int:
	for f in fighters:
		if f.slot == slot:
			f.stocks = max(0, f.stocks - 1)
			return f.stocks
	return 0

func alive_slots() -> Array[int]:
	var out: Array[int] = []
	for f in fighters:
		if f.stocks > 0:
			out.append(f.slot)
	return out

func set_animal(slot: int, animal_id: StringName) -> void:
	animal_picks[slot] = animal_id

func get_animal(slot: int) -> StringName:
	return animal_picks.get(slot, &"")
