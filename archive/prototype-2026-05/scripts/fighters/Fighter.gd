class_name Fighter
extends CharacterBody2D

# Wave 1 controller. Movement + 4-button combat + pickup/throw, parameterized
# by AnimalDef Resource. Each animal gets its own .tres in resources/animals/
# and DebugMatch (or Wave 2's CharacterSelect) assigns it on spawn.
#
# CONTROL SCHEME (locked, 4 buttons; same across every animal):
#   A = jump
#   B = pickup / throw  (tap to pickup; hold to charge throw; release to throw)
#   X = light
#   Y = heavy
# No specials. No shields. No dodge. If hits feel too punishing the fix is
# shorter HITSTUN_*, never a new defensive button. (See plan, Architecture.)
#
# RULE: all combat code in _physics_process. Never _process. (R7 mitigation.)
# RULE: when feel is wrong, tune values in GameConfig.gd or animal .tres.
#       Press F8 in-game to hot-reload data/combat.json.

enum State { IDLE, MOVING, AIR, HITSTUN, KO }

const HITBOX_SCENE: PackedScene = preload("res://scenes/fighter/Hitbox.tscn")
const HIT_PUFF_SCENE: PackedScene = preload("res://scenes/fx/HitPuff.tscn")
const KO_PUFF_SCENE: PackedScene = preload("res://scenes/fx/KOPuff.tscn")

@export var slot: int = 0
@export var animal_def: AnimalDef = null
@export var weight: float = 1.0  # fallback when animal_def is null

# --- Movement state ---
var _coyote: float = 0.0
var _jump_buf: float = 0.0
var _air_jumps_left: int = 1
var facing: int = 1

# --- Combat state ---
var state: State = State.IDLE
var _hitstun_timer: float = 0.0
var _attacking: bool = false
var _flash_timer: float = 0.0

# --- Pickup state ---
var _held_prop: Node2D = null
var _charging: bool = false
var _charge_timer: float = 0.0

@onready var body: ColorRect = $Body
@onready var head: ColorRect = $Head
@onready var sprite: AnimatedSprite2D = $Sprite
@onready var hurtbox: Hurtbox = $Hurtbox
@onready var pickup_sensor: Area2D = $PickupSensor

var _was_on_floor: bool = true
var _sprite_base_scale: Vector2 = Vector2.ONE  # captured from .tscn so squash multiplies against it

func _ready() -> void:
	_apply_animal_def()
	if hurtbox:
		hurtbox.owner_slot = slot
		hurtbox.owner_fighter = self
	if not EventBus.fighter_hit.is_connected(_on_fighter_hit):
		EventBus.fighter_hit.connect(_on_fighter_hit)

func _apply_animal_def() -> void:
	if animal_def == null:
		return
	weight = animal_def.weight
	# Sprite swap-in (Wave 6.5): if this animal has SpriteFrames, hide the placeholder
	# rectangles and show the AnimatedSprite2D playing "idle" by default.
	if animal_def.sprite_frames != null and is_instance_valid(sprite):
		sprite.sprite_frames = animal_def.sprite_frames
		_sprite_base_scale = sprite.scale
		if sprite.sprite_frames.has_animation(&"idle"):
			sprite.play(&"idle")
		sprite.visible = true
		if is_instance_valid(body):
			body.visible = false
		if is_instance_valid(head):
			head.visible = false
	# Other animal_def fields are read at use-time via _stat() helpers below.

# --- Stat accessors (animal_def overrides GameConfig defaults) ---

func _run_speed() -> float:
	return animal_def.run_speed if animal_def else GameConfig.RUN_SPEED

func _jump_impulse() -> float:
	return animal_def.jump_impulse if animal_def else GameConfig.JUMP_IMPULSE

func _air_jump_impulse() -> float:
	return animal_def.air_jump_impulse if animal_def else GameConfig.AIR_JUMP_IMPULSE

func _max_air_jumps() -> int:
	return animal_def.air_jumps if animal_def else GameConfig.AIR_JUMPS

func _fast_fall_speed() -> float:
	return animal_def.fast_fall_speed if animal_def else GameConfig.FAST_FALL_SPEED

func _physics_process(delta: float) -> void:
	_update_flash(delta)

	if state == State.KO:
		# Frozen offstage waiting for respawn. No physics.
		return

	# --- Hitstun: physics still applies (knockback carries momentum + gravity), no input ---
	if state == State.HITSTUN:
		_hitstun_timer -= delta
		velocity.y += GameConfig.GRAVITY * delta
		move_and_slide()
		if _hitstun_timer <= 0.0:
			state = State.AIR if not is_on_floor() else State.IDLE
		_handle_pickup_throw(delta)
		return

	# --- Active state: read inputs ---
	var stick := InputRouter.get_stick(slot)

	# Horizontal (no input during attack -> friction-decay)
	if not _attacking:
		var target_x := stick.x * _run_speed()
		var accel := GameConfig.GROUND_ACCEL if is_on_floor() \
			else GameConfig.GROUND_ACCEL * GameConfig.AIR_ACCEL_RATIO
		velocity.x = move_toward(velocity.x, target_x, accel * delta)
		if absf(stick.x) > 0.2:
			facing = 1 if stick.x > 0.0 else -1
	else:
		velocity.x = move_toward(velocity.x, 0.0, GameConfig.GROUND_ACCEL * 0.5 * delta)

	# Gravity + apex hang
	velocity.y += GameConfig.GRAVITY * delta
	if absf(velocity.y) < GameConfig.APEX_HANG_THRESHOLD:
		velocity.y -= GameConfig.GRAVITY * GameConfig.APEX_HANG_SCALE * delta

	# Coyote + jump buffer
	if is_on_floor():
		_coyote = GameConfig.COYOTE_TIME
	else:
		_coyote = maxf(0.0, _coyote - delta)
	_jump_buf = maxf(0.0, _jump_buf - delta)

	if InputRouter.just_pressed(slot, GameConfig.BTN_JUMP):
		_jump_buf = GameConfig.JUMP_BUFFER

	if _jump_buf > 0.0 and not _attacking:
		if _coyote > 0.0:
			velocity.y = _jump_impulse()
			_jump_buf = 0.0
			_coyote = 0.0
			_air_jumps_left = _max_air_jumps()
			_squash(Vector2(0.85, 1.20), 0.05, 0.12)
		elif _air_jumps_left > 0:
			velocity.y = _air_jump_impulse()
			_air_jumps_left -= 1
			_jump_buf = 0.0
			_squash(Vector2(0.80, 1.25), 0.05, 0.14)

	# Fast-fall
	if not is_on_floor() and stick.y > GameConfig.FAST_FALL_THRESHOLD:
		velocity.y = maxf(velocity.y, _fast_fall_speed() * stick.y)

	# Attack inputs (X / Y). Mutually exclusive; can't input during _attacking.
	if not _attacking:
		if InputRouter.just_pressed(slot, GameConfig.BTN_LIGHT):
			_do_attack(&"light")
		elif InputRouter.just_pressed(slot, GameConfig.BTN_HEAVY):
			_do_attack(&"heavy")

	# Pickup / throw (B). Independent from attacks.
	_handle_pickup_throw(delta)

	# Reset air jumps on landing + land squash
	var on_floor_now := is_on_floor()
	if not _was_on_floor and on_floor_now:
		_squash(Vector2(1.20, 0.78), 0.04, 0.12)
	_was_on_floor = on_floor_now
	if on_floor_now:
		_air_jumps_left = _max_air_jumps()

	# Cosmetic state machine (for animations later)
	if not _attacking:
		if not is_on_floor():
			state = State.AIR
		elif absf(velocity.x) > 10.0:
			state = State.MOVING
		else:
			state = State.IDLE

	move_and_slide()

# --- Attacks ---

func _do_attack(kind: StringName) -> void:
	if _attacking or state == State.HITSTUN or state == State.KO:
		return
	_attacking = true
	var hd := HitData.new()
	hd.attack_kind = kind
	hd.hit_id = StringName("%d_%s_%d" % [slot, str(kind), Time.get_ticks_msec()])

	var active_time: float
	var recovery_time: float
	var hitbox_size: Vector2
	var hitbox_offset_x: float

	if kind == &"heavy":
		hd.kb_weight = animal_def.heavy_kb_weight if animal_def else GameConfig.KB_HEAVY_DEFAULT
		hd.hitstun_frames = animal_def.heavy_hitstun_frames if animal_def else GameConfig.HITSTUN_FRAMES_HEAVY
		active_time = animal_def.heavy_active_seconds if animal_def else 0.13
		recovery_time = animal_def.heavy_recovery_seconds if animal_def else 0.30
		hitbox_size = animal_def.heavy_hitbox_size if animal_def else Vector2(96, 70)
		hitbox_offset_x = animal_def.heavy_hitbox_offset_x if animal_def else 60.0
	else:
		hd.kb_weight = animal_def.light_kb_weight if animal_def else GameConfig.KB_LIGHT_DEFAULT
		hd.hitstun_frames = animal_def.light_hitstun_frames if animal_def else GameConfig.HITSTUN_FRAMES_LIGHT
		active_time = animal_def.light_active_seconds if animal_def else 0.10
		recovery_time = animal_def.light_recovery_seconds if animal_def else 0.10
		hitbox_size = animal_def.light_hitbox_size if animal_def else Vector2(60, 50)
		hitbox_offset_x = animal_def.light_hitbox_offset_x if animal_def else 50.0

	var hb: Hitbox = HITBOX_SCENE.instantiate() as Hitbox
	hb.hit_data = hd
	hb.owner_slot = slot
	hb.source_fighter = self
	hb.position = Vector2(hitbox_offset_x * facing, 0.0)

	# Resize the hitbox shape per-animal (duplicate so we don't mutate the shared resource).
	var hb_shape := hb.get_node("CollisionShape2D") as CollisionShape2D
	if hb_shape and hb_shape.shape is RectangleShape2D:
		var rect := hb_shape.shape.duplicate() as RectangleShape2D
		rect.size = hitbox_size
		hb_shape.shape = rect

	add_child(hb)

	await get_tree().create_timer(active_time).timeout
	if is_instance_valid(hb):
		hb.queue_free()
	if not is_instance_valid(self):
		return
	await get_tree().create_timer(recovery_time).timeout
	if is_instance_valid(self):
		_attacking = false

# --- Pickup / throw (B button) ---

func _handle_pickup_throw(delta: float) -> void:
	# Drop held prop on hit/KO
	if state == State.HITSTUN or state == State.KO:
		if _held_prop != null:
			_drop_held_prop()
		_charging = false
		_charge_timer = 0.0
		return

	var b_pressed := InputRouter.is_pressed(slot, GameConfig.BTN_PICKUP)
	var b_just_pressed := InputRouter.just_pressed(slot, GameConfig.BTN_PICKUP)

	if b_just_pressed:
		if _held_prop == null:
			_try_pickup_overlapping()
		else:
			_charging = true
			_charge_timer = 0.0

	if _charging and b_pressed:
		_charge_timer = minf(_charge_timer + delta, GameConfig.PROP_CHARGE_TIME)

	if _charging and not b_pressed:
		var charge_pct := _charge_timer / GameConfig.PROP_CHARGE_TIME
		_throw_held_prop(clampf(charge_pct, 0.0, 1.0))
		_charging = false
		_charge_timer = 0.0

func _try_pickup_overlapping() -> void:
	if pickup_sensor == null:
		return
	var bodies := pickup_sensor.get_overlapping_bodies()
	var closest: Node2D = null
	var closest_dist := 1.0e9
	for b in bodies:
		if not (b is Prop):
			continue
		var p := b as Prop
		if p.state != Prop.State.WORLD_FREE:
			continue
		var d := global_position.distance_to(p.global_position)
		if d < closest_dist:
			closest_dist = d
			closest = p
	if closest != null:
		var p := closest as Prop
		p.picked_up_by(self)
		_held_prop = p

func _throw_held_prop(charge_pct: float) -> void:
	if _held_prop == null:
		return
	var p := _held_prop as Prop
	p.thrown_by(self, charge_pct)
	_held_prop = null

func _drop_held_prop() -> void:
	if _held_prop == null:
		return
	var p := _held_prop as Prop
	p.drop_to_world()
	_held_prop = null

# --- Receive hits ---

func _on_fighter_hit(target: Node, source: Node, hit_data: HitData) -> void:
	if target != self:
		return
	if state == State.KO:
		return
	var impulse := Knockback.compute(hit_data, self, source)
	velocity = impulse
	state = State.HITSTUN
	_hitstun_timer = minf(float(hit_data.hitstun_frames) / 60.0, GameConfig.HITSTUN_MAX_SECONDS)
	_flash_timer = 0.07
	if _held_prop != null:
		_drop_held_prop()
	# Hitstop on heavy connect (4 frames @ 60Hz freezes Engine.time_scale).
	if hit_data.attack_kind == &"heavy":
		HitStop.trigger(GameConfig.HITSTOP_HEAVY_SECONDS)
	# Camera shake hooks here too.
	EventBus.big_hit.emit(impulse.length(), global_position)
	# Visual juice: squash + particle puff
	_squash(Vector2(1.30, 0.72), 0.06, 0.14)
	_spawn_puff(HIT_PUFF_SCENE)

# --- Hit flash ---

func _update_flash(delta: float) -> void:
	var c := Color.WHITE
	if _flash_timer > 0.0:
		_flash_timer -= delta
		c = Color(2.5, 2.5, 2.5, 1.0)
	if is_instance_valid(body):
		body.modulate = c
	if is_instance_valid(sprite) and sprite.visible:
		sprite.modulate = c

# --- KO / respawn (called by DebugMatch on killplane enter) ---

func die() -> void:
	if _held_prop != null:
		_drop_held_prop()
	_spawn_puff(KO_PUFF_SCENE)
	state = State.KO
	visible = false
	velocity = Vector2.ZERO
	_attacking = false
	_hitstun_timer = 0.0
	_charging = false
	_charge_timer = 0.0
	set_deferred("global_position", Vector2(-9999.0, -9999.0))

func respawn(at: Vector2) -> void:
	global_position = at
	velocity = Vector2.ZERO
	state = State.IDLE
	visible = true
	_attacking = false
	_hitstun_timer = 0.0
	_air_jumps_left = _max_air_jumps()
	_was_on_floor = false  # land squash will fire when feet touch ground

# --- Visual juice helpers ---

func _squash(target_scale: Vector2, in_dur: float, out_dur: float) -> void:
	if is_instance_valid(body):
		var tw := create_tween()
		tw.tween_property(body, "scale", target_scale, in_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(body, "scale", Vector2.ONE, out_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	if is_instance_valid(head):
		var tw2 := create_tween()
		tw2.tween_property(head, "scale", target_scale, in_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw2.tween_property(head, "scale", Vector2.ONE, out_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	# Apply same squash to sprite, scaled relative to its base (since .tscn sets non-1 base scale).
	if is_instance_valid(sprite) and sprite.visible:
		var tw3 := create_tween()
		tw3.tween_property(sprite, "scale", _sprite_base_scale * target_scale, in_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw3.tween_property(sprite, "scale", _sprite_base_scale, out_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)

func _spawn_puff(packed: PackedScene) -> void:
	if packed == null:
		return
	var puff := packed.instantiate() as GPUParticles2D
	if puff == null:
		return
	puff.global_position = global_position
	puff.emitting = true
	if puff.finished.is_connected(puff.queue_free):
		pass
	else:
		puff.finished.connect(puff.queue_free)
	var p := get_parent()
	if p == null:
		p = get_tree().current_scene
	if p != null:
		p.add_child(puff)
