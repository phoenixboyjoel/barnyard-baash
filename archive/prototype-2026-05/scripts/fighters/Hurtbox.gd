class_name Hurtbox
extends Area2D

# Passive. Hitboxes find it via Area2D.area_entered; Hurtbox itself doesn't monitor anything.
# Set owner_slot + owner_fighter from the Fighter that owns it (in Fighter._ready).

var owner_slot: int = 0
var owner_fighter: Node2D = null

func _ready() -> void:
	monitorable = true
	monitoring = false
	collision_layer = 8   # Hurtbox layer
	collision_mask = 0    # Hurtbox doesn't actively scan
