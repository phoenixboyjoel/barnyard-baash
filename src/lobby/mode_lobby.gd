class_name ModeLobby
extends ModeRules
## The barn between matches: everybody plays, nobody is ever out, falls just
## pop you back in, and the round never ends.


func _init() -> void:
	id = &"lobby"
	display_name = "THE BARN"
	description = "Pick your animal. Bonk your friends. Hop in the wagon."


func uses_stocks() -> bool:
	return false


func stocks_for_round() -> int:
	return 99


## The barn has no hazards; this lets its signs and lamps animate.
func allow_hazards() -> bool:
	return true


func allow_modifier(_mod: Dictionary) -> bool:
	return false


func respawn_delay() -> float:
	return 0.5


func on_ko(_f: Fighter, _killer: int) -> bool:
	return false


func on_time_up() -> void:
	pass


func check_end() -> Dictionary:
	return {}
