extends Node

# Skeleton for Wave 0. Wave 2 registers actual projectile types (milk, eggs).
# Use acquire(type_id) / release(node) instead of instantiate/queue_free.
# Pool cap per type prevents unbounded spawn during combo chaos.

const MAX_PER_TYPE := 32

var _pools: Dictionary = {}   # StringName -> Array[Node]
var _scenes: Dictionary = {}  # StringName -> PackedScene

func register_type(type_id: StringName, scene: PackedScene) -> void:
	_scenes[type_id] = scene
	if not _pools.has(type_id):
		_pools[type_id] = []

func acquire(type_id: StringName) -> Node:
	if not _scenes.has(type_id):
		push_error("ProjectilePool: type '%s' not registered" % type_id)
		return null
	var pool: Array = _pools[type_id]
	for n in pool:
		if is_instance_valid(n) and not n.visible:
			n.visible = true
			return n
	if pool.size() >= MAX_PER_TYPE:
		# Cap reached; recycle oldest.
		var oldest = pool.pop_front()
		pool.append(oldest)
		if oldest.has_method("reset"):
			oldest.reset()
		oldest.visible = true
		return oldest
	var scene: PackedScene = _scenes[type_id]
	var n := scene.instantiate()
	pool.append(n)
	return n

func release(n: Node) -> void:
	if not is_instance_valid(n):
		return
	n.visible = false
	if n.has_method("reset"):
		n.reset()
