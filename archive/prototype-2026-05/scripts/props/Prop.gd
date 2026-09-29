class_name Prop
extends RigidBody2D

# Wave 1 push 2 base prop. Pickup-throw lifecycle via state machine.
#   WORLD_FREE - physics-active, can be picked up by overlapping fighter
#   HELD       - physics frozen; position tracked to holder via _physics_process
#   THROWN     - physics-active; body_entered fires damage on Fighter contact
#   DEAD       - took too many hits; queue_free'd
#
# Collision layers (set in scene):
#   collision_layer = 4 (Prop)
#   collision_mask  = 3 (World + Fighter) - so thrown props bounce off fighters
#                     while held props are positioned manually (no physics push).

enum State { WORLD_FREE, HELD, THROWN, DEAD }

@export var prop_id: StringName = &"prop"
@export var max_health: int = 3
@export var throw_speed: float = 700.0          # min throw velocity (uncharged)
@export var throw_speed_max: float = 1500.0     # max throw velocity (fully charged)
@export var weight_when_thrown: float = 600.0   # passed into HitData on hit
@export var hold_offset: Vector2 = Vector2(40.0, -50.0)  # relative to holder, mirrors with facing
@export var settle_velocity_threshold: float = 60.0      # below this, THROWN -> WORLD_FREE

# After throw, suppress damage for this long so the prop doesn't immediately
# damage the thrower (whose body it was overlapping during HELD state).
const SELF_DAMAGE_GRACE := 0.15

var state: State = State.WORLD_FREE
var holder: Node2D = null
var _health: int
var _just_thrown_timer: float = 0.0

func _ready() -> void:
	_health = max_health
	contact_monitor = true
	max_contacts_reported = 4
	if not body_entered.is_connected(_on_body_entered):
		body_entered.connect(_on_body_entered)

func _physics_process(delta: float) -> void:
	_just_thrown_timer = maxf(0.0, _just_thrown_timer - delta)
	match state:
		State.HELD:
			if holder == null or not is_instance_valid(holder):
				_drop_to_world()
				return
			var off := hold_offset
			if "facing" in holder:
				off.x = absf(off.x) * float(sign(int(holder.facing)))
			global_position = holder.global_position + off
			linear_velocity = Vector2.ZERO
			angular_velocity = 0.0
		State.THROWN:
			if linear_velocity.length() < settle_velocity_threshold:
				state = State.WORLD_FREE
		_:
			pass

# --- Public API (called by Fighter) ---

func picked_up_by(f: Node2D) -> void:
	if state == State.DEAD:
		return
	holder = f
	state = State.HELD
	freeze = true
	linear_velocity = Vector2.ZERO
	angular_velocity = 0.0
	EventBus.prop_picked.emit(self, _slot_of(f))

func thrown_by(f: Node2D, charge_pct: float) -> void:
	if holder != f:
		return
	state = State.THROWN
	freeze = false
	var dir := Vector2.ZERO
	if "facing" in f:
		dir = Vector2(float(f.facing), -0.25).normalized()
	else:
		dir = Vector2(1.0, -0.25).normalized()
	var speed := lerpf(throw_speed, throw_speed_max, clampf(charge_pct, 0.0, 1.0))
	linear_velocity = dir * speed
	angular_velocity = randf_range(-8.0, 8.0)
	_just_thrown_timer = SELF_DAMAGE_GRACE
	EventBus.prop_thrown.emit(self, _slot_of(f))
	holder = null

func drop_to_world() -> void:
	_drop_to_world()

# --- Internal ---

func _drop_to_world() -> void:
	state = State.WORLD_FREE
	freeze = false
	holder = null

func _on_body_entered(body: Node) -> void:
	if state != State.THROWN:
		return
	if _just_thrown_timer > 0.0:
		return
	if body is Fighter:
		var target := body as Fighter
		var hd := HitData.new()
		hd.kb_weight = weight_when_thrown
		hd.hitstun_frames = GameConfig.HITSTUN_FRAMES_HEAVY
		hd.attack_kind = &"heavy"
		hd.hit_id = StringName("%s_thrown_%d" % [str(prop_id), Time.get_ticks_msec()])
		EventBus.fighter_hit.emit(target, self, hd)
		_take_damage()

func _take_damage() -> void:
	_health -= 1
	if _health <= 0:
		state = State.DEAD
		queue_free()

func _slot_of(f: Node2D) -> int:
	if f != null and "slot" in f:
		return int(f.slot)
	return -1
