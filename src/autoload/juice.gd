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
## Peak shake in pixels: 2.5% of the 270 px view (ROUNDS / Stick Fight scale).
const MAX_SHAKE := 6.5
## Directional kick: a damped spring pushed along the hit, like ROUNDS and
## Stick Fight. KICK is px/s per unit of shake; it settles in about 0.25 s.
const KICK := 260.0
const KICK_STIFF := 420.0
const KICK_DAMP := 26.0
## Set by the match each frame: shake is softer with 3 or 4 fighters alive,
## when the screen is already busy (ROUNDS halves it above two players).
var crowd := 1.0
var _kick := Vector2.ZERO
var _kick_vel := Vector2.ZERO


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


## amount 0..1. With a direction (the hit, throw or knockout direction) most of
## it becomes a push along that line; without one it is the old wobble.
func shake(amount: float, dir: Vector2 = Vector2.ZERO) -> void:
	if not Net.cos("J", &"shake", [amount, dir]):
		return
	var a := amount * float(Game.settings.get("shake", 1.0)) * crowd
	if dir.length_squared() > 0.0001:
		_kick_vel += dir.normalized() * a * KICK
		a *= 0.35
	trauma = clampf(trauma + a, 0.0, 1.0)


func reset() -> void:
	_stop_until_ms = 0
	_slow_until_ms = 0
	trauma = 0.0
	shake_offset = Vector2.ZERO
	_kick = Vector2.ZERO
	_kick_vel = Vector2.ZERO
	crowd = 1.0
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
	var wobble := Vector2.ZERO
	if trauma > 0.0:
		_noise_t += real_dt * 60.0
		var t2 := trauma * trauma
		wobble = Vector2(
			sin(_noise_t * 1.7) + sin(_noise_t * 3.1) * 0.5,
			cos(_noise_t * 2.3) + sin(_noise_t * 4.7) * 0.5
		) * MAX_SHAKE * t2 * 0.66
		trauma = maxf(0.0, trauma - real_dt * 1.6)
	if _kick_vel.length_squared() > 0.01 or _kick.length_squared() > 0.01:
		# semi-implicit spring toward rest, on the real clock so hitstop can't freeze it
		_kick_vel += (-_kick * KICK_STIFF - _kick_vel * KICK_DAMP) * real_dt
		_kick += _kick_vel * real_dt
	else:
		_kick = Vector2.ZERO
		_kick_vel = Vector2.ZERO
	shake_offset = (wobble + _kick).limit_length(MAX_SHAKE)
