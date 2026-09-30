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
signal fighter_slept(by_slot: int, victim_slot: int)
signal rude_awakening(attacker_slot: int, victim_slot: int)
signal fighter_stinky(by_slot: int, victim_slot: int)
signal possum_surprise(possum_slot: int, victim_slot: int)
signal dug_up(dog_slot: int, kind: StringName)
signal donkey_buck(donkey_slot: int, absorbed: int)
## The fox's slip kick landed on an animal she slipped through or that faced away.
signal fox_sneak(fox_slot: int, victim_slot: int)
## The raccoon's swipe took something (victim_slot is -1 for loose junk).
signal raccoon_snatch(raccoon_slot: int, victim_slot: int)
## Barnyard Happenings: phase is &"warn", &"start" or &"end"; data varies per event.
signal happening(id: StringName, phase: StringName, data: Dictionary)
signal final_ko(slot: int)
signal perk_picked(slot: int, perk: StringName)
signal perk_phase
signal ghost_rise(slot: int)
signal revenge(ghost_slot: int, victim_slot: int)
signal fighter_pied(thrower_slot: int, victim_slot: int)
signal lassoed(victim_slot: int, by_slot: int)
signal raked(victim_slot: int)
