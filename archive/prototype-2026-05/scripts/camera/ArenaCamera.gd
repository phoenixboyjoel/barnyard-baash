extends Camera2D

# Dynamic bounding-box camera. Tracks the centroid of registered targets,
# zooms out as they spread, clamps to stage bounds.
# Wave 1 push 3: also handles screen shake on EventBus.big_hit.

@export var padding: Vector2 = Vector2(280.0, 220.0)
@export var min_zoom: float = 0.55
@export var max_zoom: float = 1.0
@export var smooth_speed: float = 4.0
@export var stage_bounds: Rect2 = Rect2()

@export_group("Shake")
@export var shake_decay: float = 60.0              # px-per-second drop in shake amplitude
@export var shake_max_intensity: float = 18.0      # max shake amplitude in px
@export var shake_magnitude_scale: float = 1500.0  # divide hit magnitude by this to get 0..1 intensity

var _targets: Array[Node2D] = []
var _shake_amount: float = 0.0

func _ready() -> void:
	make_current()
	if not EventBus.big_hit.is_connected(_on_big_hit):
		EventBus.big_hit.connect(_on_big_hit)

func register(t: Node2D) -> void:
	if t and not _targets.has(t):
		_targets.append(t)

func unregister(t: Node2D) -> void:
	_targets.erase(t)

func _on_big_hit(magnitude: float, _position: Vector2) -> void:
	var intensity := clampf(magnitude / shake_magnitude_scale, 0.0, 1.0)
	_shake_amount = maxf(_shake_amount, intensity * shake_max_intensity)

func _process(delta: float) -> void:
	# Filter out freed targets defensively.
	var alive: Array[Node2D] = []
	for t in _targets:
		if is_instance_valid(t):
			alive.append(t)
	if not alive.is_empty():
		var rect := Rect2(alive[0].global_position, Vector2.ZERO)
		for t in alive:
			rect = rect.expand(t.global_position)
		rect = rect.grow_individual(padding.x, padding.y, padding.x, padding.y)

		var center := rect.position + rect.size * 0.5
		var screen := get_viewport_rect().size
		var z := minf(
			screen.x / maxf(1.0, rect.size.x),
			screen.y / maxf(1.0, rect.size.y))
		z = clampf(z, min_zoom, max_zoom)

		if stage_bounds.size.x > 0.0:
			center = center.clamp(stage_bounds.position, stage_bounds.end)

		global_position = global_position.lerp(center, smooth_speed * delta)
		zoom = zoom.lerp(Vector2(z, z), smooth_speed * delta)

	# Apply shake via offset (independent from follow target).
	if _shake_amount > 0.0:
		offset = Vector2(
			randf_range(-_shake_amount, _shake_amount),
			randf_range(-_shake_amount, _shake_amount)
		)
		_shake_amount = maxf(0.0, _shake_amount - shake_decay * delta)
	else:
		offset = Vector2.ZERO
