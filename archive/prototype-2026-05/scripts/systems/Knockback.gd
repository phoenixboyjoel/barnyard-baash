class_name Knockback
extends RefCounted

# Static helper. No instances, no DI, no angle math.
# direction = source -> target; magnitude = hit.kb_weight / target.weight.

static func compute(hit: HitData, target: Node2D, source: Node2D) -> Vector2:
	if hit == null or target == null:
		return Vector2.ZERO
	var dir := Vector2.ZERO
	if source != null:
		dir = (target.global_position - source.global_position).normalized()
	if dir.length() < 0.1:
		# Same position (or no source) - default to upward arc, away from source's facing.
		var src_facing := 1
		if source != null and "facing" in source:
			src_facing = int(source.facing)
		dir = Vector2(src_facing, -0.4).normalized()
	var weight := 1.0
	if "weight" in target:
		weight = float(target.weight)
	var mag := hit.kb_weight / maxf(0.1, weight)
	return dir * mag
