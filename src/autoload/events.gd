extends Node
## Global signal hub. Emitters never hold references to listeners.

signal fighter_hit(target: Node, attacker_slot: int, info: Dictionary)
signal fighter_ko(victim_slot: int, killer_slot: int, info: Dictionary)
signal fighter_dizzy(slot: int)
signal fighter_grabbed(grabber_slot: int, victim_slot: int)
signal fighter_thrown(thrower_slot: int, victim_slot: int)
signal fighter_respawned(slot: int)
signal prop_caught(slot: int, kind: StringName)
signal prop_thrown(slot: int, kind: StringName)
signal team_slap(slot_a: int, slot_b: int, victim_slot: int)
signal betrayal(traitor_slot: int, victim_slot: int)
signal round_started(round_number: int)
signal round_ended(winner: int, is_team: bool)
signal match_ended(winner: int, is_team: bool)
signal sudden_death
signal last_stock(slot: int)
signal stage_event(event_name: StringName, data: Dictionary)
signal modifier_announced(modifier_id: StringName)
signal prop_stolen(thief_slot: int, victim_slot: int)
signal fighter_slimed(attacker_slot: int, victim_slot: int)
signal fighter_confused(attacker_slot: int, victim_slot: int)
signal mode_event(event_name: StringName, data: Dictionary)
