extends Node

# Hitstop autoload: brief Engine.time_scale freeze on big-hit confirmation.
# Triggered from Fighter._on_fighter_hit when hit_data.attack_kind == &"heavy".
#
# Implementation note: with time_scale = 0, _physics_process and timers don't tick,
# but _process still fires (with delta=0). We use real time via Time.get_ticks_msec()
# for the unfreeze check.
#
# process_mode = ALWAYS so the unfreeze logic still runs even when paused/frozen.

var _release_at_msec: int = -1

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

func trigger(seconds: float) -> void:
	if seconds <= 0.0:
		return
	_release_at_msec = Time.get_ticks_msec() + int(seconds * 1000.0)
	Engine.time_scale = 0.0

func _process(_delta: float) -> void:
	if _release_at_msec >= 0 and Time.get_ticks_msec() >= _release_at_msec:
		Engine.time_scale = 1.0
		_release_at_msec = -1
