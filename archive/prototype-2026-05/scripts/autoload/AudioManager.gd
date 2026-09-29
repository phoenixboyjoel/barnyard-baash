extends Node

# Skeleton for Wave 0. Wave 4 wires the 4-bus structure:
# Master -> [Music, SFX, Announcer, UI] with sidechain duck on Music when Announcer plays.

func _ready() -> void:
	# Wave 0: nothing. Wave 4 will configure buses and load placeholder audio.
	pass

func play_hit(_position: Vector2 = Vector2.ZERO) -> void:
	pass  # TODO Wave 1

func play_ko(_position: Vector2 = Vector2.ZERO) -> void:
	pass  # TODO Wave 1

func play_announcer(_line_id: StringName) -> void:
	pass  # TODO Wave 4

func set_bus_volume_db(bus_name: String, db: float) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx == -1:
		return
	AudioServer.set_bus_volume_db(idx, db)
