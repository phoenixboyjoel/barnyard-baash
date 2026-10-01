class_name Stage
extends Node2D
## Base stage: solid blocks, one-way planks, slippery/mud zones, blast zone,
## spawn points and AI navigation data. Subclasses lay out geometry in
## _layout() and run hazards in _hazard_tick().

const PLATFORM_THICK := 5.0
## Pushes the painted backdrop behind the gameplay layer so animals read.
const BG_GRADE := preload("res://src/stage/bg_grade.gdshader")

var arena: Match
var id: StringName = &"stage"
var display_name := "STAGE"
var subtitle := ""
var music := "music_barnyard"
var blast := Rect2(-64, -150, 608, 460)
var spawns: Array[Vector2] = []
var respawns: Array[Vector2] = []
var drop_xs: Array[float] = []
var prop_weights: Dictionary = {
	&"haybale": 4, &"pitchfork": 2, &"milk_pail": 2, &"egg": 3, &"pumpkin": 2, &"beehive": 1, &"horseshoe": 2,
}
var nav: Array[Dictionary] = []
var zones: Array[Dictionary] = []
var hazards_on := true
## False keeps the backdrop at full strength (the title yard).
var grade_backdrop := true
var hazard_rate := 1.0
var sky: Array[Color] = [Color("7ec8f2"), Color("cdeefa")]
var blocks: Array[Dictionary] = []
var waters: Array[Rect2] = []
var bounces: Array[Dictionary] = []
var bg_tex: Texture2D
var fg_tex: Texture2D
var _space_rid: RID
var _t := 0.0
var _bg: Node2D
var _fg: Node2D


func build(p_arena: Match) -> void:
	arena = p_arena
	_bg = Node2D.new()
	_bg.z_index = -50
	_bg.draw.connect(_draw_background)
	add_child(_bg)
	if grade_backdrop and str(Game.autotest.get("bggrade", "1")) != "0":
		var mat := ShaderMaterial.new()
		mat.shader = BG_GRADE
		mat.set_shader_parameter("haze", sky[1] if sky.size() > 1 else Color(0.62, 0.72, 0.8))
		_bg.material = mat
	_fg = Node2D.new()
	_fg.z_index = 30
	_fg.draw.connect(_draw_foreground)
	add_child(_fg)
	bg_tex = Art.tex("res://assets/art/stages/%s_bg.png" % id)
	fg_tex = Art.tex("res://assets/art/stages/%s_fg.png" % id)
	_layout()
	_after_layout()


func _layout() -> void:
	pass


func _after_layout() -> void:
	pass


func add_solid(r: Rect2, style: String = "grass") -> StaticBody2D:
	var b := StaticBody2D.new()
	b.collision_layer = Const.LAYER_WORLD
	b.collision_mask = 0
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = r.size
	cs.shape = shape
	cs.position = r.get_center()
	b.add_child(cs)
	add_child(b)
	blocks.append({"rect": r, "style": style, "one_way": false})
	nav.append({"rect": r, "one_way": false, "node": null})
	return b


func add_platform(x0: float, x1: float, y: float, style: String = "wood") -> StaticBody2D:
	var r := Rect2(x0, y, x1 - x0, PLATFORM_THICK)
	var b := StaticBody2D.new()
	b.collision_layer = Const.LAYER_PLATFORM
	b.collision_mask = 0
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = Vector2(r.size.x, 4.0)
	cs.shape = shape
	cs.position = Vector2(r.get_center().x, y + 2.0)
	cs.one_way_collision = true
	cs.one_way_collision_margin = 3.0
	b.add_child(cs)
	add_child(b)
	blocks.append({"rect": r, "style": style, "one_way": true})
	nav.append({"rect": r, "one_way": true, "node": null})
	return b


## A one-way platform that moves. Returns the body; move it with set_target().
func add_moving_platform(width: float, start: Vector2, style: String = "wood") -> AnimatableBody2D:
	var b := AnimatableBody2D.new()
	b.collision_layer = Const.LAYER_PLATFORM
	b.collision_mask = 0
	b.sync_to_physics = true
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = Vector2(width, 4.0)
	cs.shape = shape
	cs.position = Vector2(0.0, 2.0)
	cs.one_way_collision = true
	cs.one_way_collision_margin = 4.0
	b.add_child(cs)
	b.position = start
	add_child(b)
	nav.append({"rect": Rect2(start.x - width * 0.5, start.y, width, PLATFORM_THICK), "one_way": true, "node": b, "width": width})
	return b


func refresh_moving_nav() -> void:
	for n in nav:
		var node: Node2D = n["node"]
		if node != null:
			var w: float = n["width"]
			n["rect"] = Rect2(node.global_position.x - w * 0.5, node.global_position.y, w, PLATFORM_THICK)


func surface_at(pos: Vector2) -> StringName:
	var p := pos + Vector2(0, 1)
	var result: StringName = &"normal"
	for z in zones:
		var r: Rect2 = z["rect"]
		if r.grow(1.0).has_point(p):
			result = z["type"]
			if result == &"slip":
				return result
	return result


func has_ground(pos: Vector2) -> bool:
	var space := get_world_2d().direct_space_state
	var q := PhysicsRayQueryParameters2D.create(pos + Vector2(0, -3), pos + Vector2(0, 6), Const.LAYER_WORLD | Const.LAYER_PLATFORM)
	return not space.intersect_ray(q).is_empty()


func ground_below(pos: Vector2, max_dist: float = 300.0) -> float:
	var space := get_world_2d().direct_space_state
	var q := PhysicsRayQueryParameters2D.create(pos, pos + Vector2(0, max_dist), Const.LAYER_WORLD | Const.LAYER_PLATFORM)
	var res := space.intersect_ray(q)
	if res.is_empty():
		return INF
	return (res["position"] as Vector2).y


func add_puddle(pos: Vector2, width: float, type: StringName, duration: float, color: Color) -> void:
	var gy := ground_below(pos + Vector2(0, -4), 260.0)
	if gy == INF:
		return
	var x0 := pos.x - width * 0.5
	var x1 := pos.x + width * 0.5
	var trimmed := false
	for b in blocks:
		var r: Rect2 = b["rect"]
		if absf(r.position.y - gy) < 2.0 and pos.x >= r.position.x - 2.0 and pos.x <= r.end.x + 2.0:
			x0 = maxf(x0, r.position.x)
			x1 = minf(x1, r.end.x)
			trimmed = true
			break
	if not trimmed:
		x0 = pos.x - width * 0.3
		x1 = pos.x + width * 0.3
	zones.append({"rect": Rect2(x0, gy - 3.0, x1 - x0, 4.0), "type": type, "t": duration, "max": duration, "color": color})


func add_zone(r: Rect2, type: StringName, color: Color) -> void:
	zones.append({"rect": r, "type": type, "t": INF, "max": INF, "color": color})


func external_force(_f: Fighter) -> Vector2:
	return Vector2.ZERO


## What this stage threatens a CPU with right now: 0 safe, -1/1 run that way, 2 jump.
func ai_danger(_f: Fighter) -> int:
	return 0


func in_water(pos: Vector2) -> bool:
	for w in waters:
		if w.has_point(pos):
			return true
	return false


func water_surface_y() -> float:
	return waters[0].position.y if not waters.is_empty() else 999.0


## Upward launch speed for a fighter standing at pos, or 0.
func bounce_at(pos: Vector2) -> float:
	var p := pos + Vector2(0, 1)
	for b in bounces:
		var r: Rect2 = b["rect"]
		if r.grow(1.0).has_point(p):
			return float(b["power"])
	return 0.0


func on_bounced(_pos: Vector2) -> void:
	pass


func add_bounce(r: Rect2, power: float) -> void:
	bounces.append({"rect": r, "power": power})


func random_drop_x(rng: RandomNumberGenerator) -> float:
	if drop_xs.is_empty():
		return rng.randf_range(100.0, 380.0)
	return drop_xs[rng.randi() % drop_xs.size()] + rng.randf_range(-12.0, 12.0)


## Farm weapons fall on every farm, Duck Game style.
const WEAPON_CHANCE := 0.16
const WEAPON_WEIGHTS := {&"slingshot": 3, &"cream_pie": 3, &"leaf_blower": 2, &"corn_cannon": 2, &"lasso": 2, &"rake": 2}


func pick_prop_kind(rng: RandomNumberGenerator) -> StringName:
	if Game.autotest.has("junk"):
		var forced := str(Game.autotest["junk"]).split(",", false)
		return StringName(forced[rng.randi() % forced.size()])
	if rng.randf() < WEAPON_CHANCE:
		var wt := 0
		for k in WEAPON_WEIGHTS:
			wt += int(WEAPON_WEIGHTS[k])
		var wr := rng.randi_range(1, wt)
		for k in WEAPON_WEIGHTS:
			wr -= int(WEAPON_WEIGHTS[k])
			if wr <= 0:
				return k
	var total := 0
	for k in prop_weights:
		total += int(prop_weights[k])
	var roll := rng.randi_range(1, maxi(1, total))
	for k in prop_weights:
		roll -= int(prop_weights[k])
		if roll <= 0:
			return k
	return &"haybale"


func respawn_point(rng: RandomNumberGenerator) -> Vector2:
	if respawns.is_empty():
		return Vector2(240, 60)
	return respawns[rng.randi() % respawns.size()]


func _physics_process(delta: float) -> void:
	_t += delta
	var i := 0
	while i < zones.size():
		var z: Dictionary = zones[i]
		if z["t"] != INF:
			z["t"] = float(z["t"]) - delta
			if float(z["t"]) <= 0.0:
				zones.remove_at(i)
				continue
		i += 1
	refresh_moving_nav()
	if hazards_on and arena != null and arena.fighting and not Net.mirroring():
		_hazard_tick(delta * hazard_rate)
	queue_redraw()
	_fg.queue_redraw()
	_bg.queue_redraw()


func _hazard_tick(_delta: float) -> void:
	pass


# ---------------------------------------------------------------- online mirror
## Host: this farm's moving parts for Net's snapshots (subclasses add theirs
## after the base list). Client: net_apply shows them; _hazard_tick never
## runs on a mirror.
func net_pack() -> Array:
	var zs: Array = []
	for z in zones:
		zs.append([z["rect"], z["type"], z["color"], z["t"]])
	return [snappedf(_t, 0.01), zs]


func net_apply(a: Array, _b: Array, _k: float) -> void:
	_t = float(a[0])
	zones.clear()
	for z in a[1]:
		zones.append({"rect": z[0], "type": z[1], "color": z[2], "t": z[3]})


# ---------------------------------------------------------------- drawing

func _draw_background() -> void:
	if bg_tex != null:
		# a stretched copy behind fills the margin that screen shake and the final zoom can reveal
		_bg.draw_texture_rect_region(bg_tex, Rect2(-14, -14, 508, 298), Rect2(0, 0, 480, 270))
		_bg.draw_texture(bg_tex, Vector2.ZERO)
		_draw_bg_extra(_bg)
		return
	var steps := 18
	for s in steps:
		var c := sky[0].lerp(sky[1], float(s) / float(steps - 1))
		_bg.draw_rect(Rect2(0, s * 270.0 / steps, 480, 270.0 / steps + 1.0), c)
	_draw_bg_extra(_bg)


func _draw_bg_extra(_canvas: Node2D) -> void:
	pass


func _draw_foreground() -> void:
	if fg_tex != null:
		_fg.draw_texture(fg_tex, Vector2.ZERO)
	_draw_fg_extra(_fg)


func _draw_fg_extra(_canvas: Node2D) -> void:
	pass


func _draw() -> void:
	for b in blocks:
		StageArt.draw_block(self, b["rect"], b["style"], b["one_way"])
	for z in zones:
		var r: Rect2 = z["rect"]
		var c: Color = z["color"]
		var a := 1.0
		if z["t"] != INF and float(z["t"]) < 1.0:
			a = float(z["t"])
		if z["type"] == &"mud":
			continue
		draw_rect(Rect2(r.position.x, r.position.y + 1.0, r.size.x, 2.0), Color(c, 0.9 * a))
		draw_rect(Rect2(r.position.x + 2.0, r.position.y, r.size.x - 4.0, 1.0), Color(c.lightened(0.3), 0.8 * a))
		if int(_t * 3.0 + r.position.x) % 5 == 0:
			draw_rect(Rect2(r.position.x + fmod(_t * 13.0, maxf(1.0, r.size.x - 2.0)), r.position.y, 1.0, 1.0), Color(1, 1, 1, 0.9 * a))
	_draw_stage_extra()


func _draw_stage_extra() -> void:
	pass
