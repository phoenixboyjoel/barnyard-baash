extends Node
## Hitstop, slow motion and screen shake. Hitstop freezes Engine.time_scale and
## is released against the real clock, so it runs with PROCESS_MODE_ALWAYS.

var _stop_until_ms: int = 0
var _slow_until_ms: int = 0
var _slow_scale: float = 1.0
var base_time_scale: float = 1.0
var trauma: float = 0.0
## Physics divides by the step; a true zero time scale turns moving platforms into NaN.
const STOP_SCALE := 0.03
var _noise_t: float = 0.0
var shake_offset: Vector2 = Vector2.ZERO
const MAX_SHAKE := 7.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func hitstop(seconds: float) -> void:
	if Net.is_client() and Net.mirror:
		return
	if seconds <= 0.0:
		return
	var until := Time.get_ticks_msec() + int(seconds * 1000.0)
	_stop_until_ms = maxi(_stop_until_ms, until)
	Engine.time_scale = STOP_SCALE


func slowmo(scale: float, real_seconds: float) -> void:
	if Net.is_client() and Net.mirror:
		return
	_slow_scale = scale
	_slow_until_ms = Time.get_ticks_msec() + int(real_seconds * 1000.0)


func shake(amount: float) -> void:
	if not Net.cos("J", &"shake", [amount]):
		return
	trauma = clampf(trauma + amount * Game.settings.get("shake", 1.0), 0.0, 1.0)


func reset() -> void:
	_stop_until_ms = 0
	_slow_until_ms = 0
	trauma = 0.0
	shake_offset = Vector2.ZERO
	base_time_scale = 1.0
	Engine.time_scale = 1.0


func is_stopped() -> bool:
	return Time.get_ticks_msec() < _stop_until_ms


func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	var real_dt := 1.0 / maxf(Engine.get_frames_per_second(), 30.0)
	if get_tree().paused:
		return
	if now < _stop_until_ms:
		Engine.time_scale = STOP_SCALE
	elif now < _slow_until_ms:
		Engine.time_scale = _slow_scale * base_time_scale
	else:
		Engine.time_scale = base_time_scale
	if trauma > 0.0:
		_noise_t += real_dt * 60.0
		var t2 := trauma * trauma
		shake_offset = Vector2(
			sin(_noise_t * 1.7) + sin(_noise_t * 3.1) * 0.5,
			cos(_noise_t * 2.3) + sin(_noise_t * 4.7) * 0.5
		) * MAX_SHAKE * t2 * 0.66
		trauma = maxf(0.0, trauma - real_dt * 1.6)
	else:
		shake_offset = Vector2.ZERO
