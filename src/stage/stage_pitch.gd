class_name StagePitch
extends Stage
## The Barn Ball pitch: a flat field with a goal at each end.

func _init() -> void:
	id = &"pitch"
	display_name = "BARN BALL PITCH"
	subtitle = "Kick it in the goal!"
	music = "music_barnball"
	sky = [Color("7ec8f2"), Color("d8f2fb")]
	prop_weights = {}


func _layout() -> void:
	add_solid(Rect2(16, 224, 448, 60), "grass")
	add_solid(Rect2(6, 150, 10, 74), "planks")
	add_solid(Rect2(464, 150, 10, 74), "planks")
	add_platform(16, 50, 172, "wood")
	add_platform(430, 464, 172, "wood")
	add_platform(204, 276, 150, "wood")
	spawns = [Vector2(120, 224), Vector2(170, 224), Vector2(360, 224), Vector2(310, 224)]
	respawns = [Vector2(120, 120), Vector2(360, 120), Vector2(240, 100)]
	drop_xs = [240.0]


func respawn_point(rng: RandomNumberGenerator) -> Vector2:
	return respawns[rng.randi() % respawns.size()]


func _draw_stage_extra() -> void:
	if bg_tex != null:
		return
	for g: Rect2 in [Rect2(16, 172, 28, 52), Rect2(436, 172, 28, 52)]:
		draw_rect(g, Color(1, 1, 1, 0.15))
		var x := g.position.x
		while x < g.end.x:
			draw_rect(Rect2(x, g.position.y, 1, g.size.y), Color(1, 1, 1, 0.5))
			x += 4.0
		var y := g.position.y
		while y < g.end.y:
			draw_rect(Rect2(g.position.x, y, g.size.x, 1), Color(1, 1, 1, 0.5))
			y += 4.0
