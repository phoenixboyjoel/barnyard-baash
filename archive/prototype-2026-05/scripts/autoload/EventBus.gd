extends Node

# Pure signal hub. Game systems emit; HUD/Audio/Announcer/VFX/Camera subscribe.
# Decouples gameplay code from presentation.
# Rule: events flow UP via signals; commands flow DOWN via direct method calls.

# --- Combat ---
signal fighter_hit(target: Node, source: Node, hit_data: Resource)
signal fighter_ko(slot: int, by_slot: int)
signal fighter_respawn(slot: int)
signal big_hit(magnitude: float, position: Vector2)

# --- Match flow ---
signal round_started(round_index: int)
signal round_ended(winner_slot: int)
signal match_started
signal match_ended(winner_slot: int)

# --- Props / world ---
signal prop_picked(prop: Node, by_slot: int)
signal prop_thrown(prop: Node, by_slot: int)
signal stage_event(event_id: StringName, data: Dictionary)

# --- Social ---
signal bond_formed(slot_a: int, slot_b: int)
signal bond_broken(slot_a: int, slot_b: int)
signal team_combo_triggered(combo_id: StringName, slots: Array)

# --- Announcer ---
signal announcer_event(event_id: StringName, data: Dictionary)
