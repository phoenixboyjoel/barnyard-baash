class_name Hitbox
extends Area2D

# Spawned by Fighter when an attack fires. Lives for `active_seconds`,
# detects Hurtbox overlaps, fires EventBus.fighter_hit on connect.
# Each Hitbox dedups its own hits so a single swing can't double-hit one target.

@export var hit_data: HitData
var owner_slot: int = 0
var source_fighter: Node2D = null
var _hit_set: Dictionary = {}  # hurtbox InstanceID -> already_hit (per-Hitbox-lifetime dedup)

func _ready() -> void:
	monitorable = false
	monitoring = true
	collision_layer = 16  # Hitbox layer
	collision_mask = 8    # Hurtbox layer (only detect hurtboxes)
	if not area_entered.is_connected(_on_area_entered):
		area_entered.connect(_on_area_entered)

func _on_area_entered(area: Area2D) -> void:
	if not (area is Hurtbox):
		return
	var hb := area as Hurtbox
	if hb.owner_slot == owner_slot:
		return  # don't hit self
	var id := hb.get_instance_id()
	if _hit_set.has(id):
		return
	_hit_set[id] = true
	var target: Node2D = hb.owner_fighter
	if target == null or hit_data == null:
		return
	EventBus.fighter_hit.emit(target, source_fighter, hit_data)
