class_name StageYard
extends Stage
## The title screen as a place: the farmyard under the logo. Walk to a door
## and push UP. The barn is PLAY, the notice board is HOW TO PLAY, the shed is
## SETTINGS, the trophy stand is RECORDS and the gate is QUIT.

const FLOOR_Y := 222.0

var doors: Array[Dictionary] = []
var _logo: Texture2D
var _anim := 0.0
var _bounce := 0.0


func _init() -> void:
	id = &"yard"
	display_name = "THE FARMYARD"
	music = "music_title"
	grade_backdrop = false
	prop_weights = {&"rubber_chicken": 3, &"balloon": 2, &"haybale": 2, &"egg": 2, &"pumpkin": 1}
	sky = [Color("7ec8f2"), Color("cdeefa")]


func _layout() -> void:
	add_solid(Rect2(-40, FLOOR_Y, 560, 60), "grass")
	add_solid(Rect2(-40, -200, 44, 480), "none")
	add_solid(Rect2(476, -200, 44, 480), "none")
	doors = [
		{"id": &"play", "label": "PLAY", "rect": Rect2(46, 184, 41, 38)},
		{"id": &"howto", "label": "HOW TO PLAY", "rect": Rect2(140, 188, 34, 34)},
		{"id": &"settings", "label": "SETTINGS", "rect": Rect2(218, 182, 40, 40)},
		{"id": &"records", "label": "RECORDS", "rect": Rect2(302, 190, 30, 32)},
		{"id": &"quit", "label": "QUIT", "rect": Rect2(372, 194, 36, 28)},
	]
	spawns = [Vector2(160, FLOOR_Y), Vector2(210, FLOOR_Y), Vector2(260, FLOOR_Y), Vector2(310, FLOOR_Y)]
	respawns = [Vector2(240, 60)]
	blast = Rect2(-200, -400, 880, 800)


func _after_layout() -> void:
	bg_tex = Art.tex("res://assets/art/stages/barnyard_bg.png")
	_logo = Art.ui("logo")


func _hazard_tick(delta: float) -> void:
	_anim += delta
	_bounce = maxf(0.0, _bounce - delta)


## The logo hops when someone joins.
func bounce_logo() -> void:
	_bounce = 0.45


func door_at(pos: Vector2) -> Dictionary:
	for d in doors:
		if (d["rect"] as Rect2).grow_individual(4, 0, 4, 2).has_point(pos):
			return d
	return {}


func _draw_stage_extra() -> void:
	var fe := arena as FrontEnd
	_draw_logo()
	_draw_board(doors[1]["rect"])
	_draw_shed(doors[2]["rect"])
	_draw_trophy(doors[3]["rect"])
	_draw_gate(doors[4]["rect"])
	for d in doors:
		_draw_label(d, fe)


func _draw_logo() -> void:
	if _logo == null:
		return
	var t := _anim
	var pop := clampf(t / 0.5, 0.0, 1.0)
	var bob := sin(t * 2.2) * 2.0 - sin(_bounce / 0.45 * PI) * 8.0
	var sc := 1.0 if pop >= 1.0 else (0.2 + 0.8 * pop + sin(pop * PI) * 0.25)
	var size := _logo.get_size() * sc
	var pos := Vector2(240.0 - size.x * 0.5, 22.0 + bob + (1.0 - pop) * -30.0).round()
	draw_texture_rect(_logo, Rect2(pos, size.round()), false)


func _draw_label(d: Dictionary, fe: FrontEnd) -> void:
	var r: Rect2 = d["rect"]
	var here := false
	if fe != null:
		for f in fe.fighters:
			if f.brain == null and (r.grow_individual(4, 0, 4, 2)).has_point(f.global_position):
				here = true
	var label: String = d["label"]
	var w := TextDraw.width(Art.font_small, label, 8) + 8.0
	var y := r.position.y - 12.0 - (2.0 * absf(sin(_anim * 5.0)) if here else 0.0)
	var box := Rect2(r.get_center().x - w * 0.5, y - 8.0, w, 11.0)
	draw_rect(box.grow(1.0), Const.INK)
	draw_rect(box, Color("c8874a") if here else Color("8e5c32"))
	TextDraw.centered(self, Art.font_small, box.get_center().x, box.end.y - 2.0, label, 8, Const.CREAM if not here else Color.WHITE)
	if here:
		var ay := box.position.y - 6.0 - absf(sin(_anim * 6.0)) * 2.0
		var cx := box.get_center().x
		draw_colored_polygon(PackedVector2Array([Vector2(cx - 4, ay + 4), Vector2(cx + 4, ay + 4), Vector2(cx, ay)]), Const.GOLD)


func _draw_board(r: Rect2) -> void:
	draw_rect(Rect2(r.position.x + 4.0, r.position.y + 14.0, 3, r.size.y - 14.0), Color("6e4020"))
	draw_rect(Rect2(r.end.x - 7.0, r.position.y + 14.0, 3, r.size.y - 14.0), Color("6e4020"))
	var b := Rect2(r.position.x, r.position.y, r.size.x, 20)
	draw_rect(b.grow(1.0), Const.INK)
	draw_rect(b, Color("a0663a"))
	draw_rect(Rect2(b.position.x + 3.0, b.position.y + 3.0, 10, 8), Color("fff4d6"))
	draw_rect(Rect2(b.position.x + 16.0, b.position.y + 5.0, 14, 11), Color("f4dc9a"))
	draw_rect(Rect2(b.position.x + 5.0, b.position.y + 5.0, 6, 1), Color("8e8e8e"))
	draw_rect(Rect2(b.position.x + 5.0, b.position.y + 7.0, 5, 1), Color("8e8e8e"))
	draw_rect(Rect2(b.position.x + 18.0, b.position.y + 8.0, 9, 1), Color("a0663a"))
	draw_rect(Rect2(b.position.x + 18.0, b.position.y + 11.0, 7, 1), Color("a0663a"))


func _draw_shed(r: Rect2) -> void:
	var body := Rect2(r.position.x, r.position.y + 12.0, r.size.x, r.size.y - 12.0)
	draw_rect(body.grow(1.0), Const.INK)
	draw_rect(body, Color("7a8a9a"))
	for x in range(int(body.position.x) + 5, int(body.end.x), 6):
		draw_rect(Rect2(x, body.position.y, 1, body.size.y), Color("5e6c7a"))
	var roof := PackedVector2Array([Vector2(r.position.x - 4, r.position.y + 13), Vector2(r.get_center().x, r.position.y), Vector2(r.end.x + 4, r.position.y + 13)])
	draw_colored_polygon(roof, Color("a8452f"))
	draw_polyline(roof, Const.INK, 1.0)
	var door := Rect2(r.get_center().x - 7.0, r.end.y - 18.0, 14, 18)
	draw_rect(door.grow(1.0), Const.INK)
	draw_rect(door, Color("4e3018"))
	draw_rect(Rect2(door.end.x - 4.0, door.position.y + 9.0, 2, 2), Const.GOLD)


func _draw_trophy(r: Rect2) -> void:
	var base := Rect2(r.position.x + 2.0, r.end.y - 12.0, r.size.x - 4.0, 12)
	draw_rect(base.grow(1.0), Const.INK)
	draw_rect(base, Color("e3b448"))
	draw_rect(Rect2(base.position.x, base.position.y, base.size.x, 2), Color("f0cf5a"))
	var cx := r.get_center().x
	var cup := Rect2(cx - 7.0, r.position.y + 2.0, 14, 11)
	var glint := 0.6 + 0.4 * sin(_anim * 3.0)
	draw_rect(cup.grow(1.0), Const.INK)
	draw_rect(cup, Const.GOLD)
	draw_rect(Rect2(cup.position.x + 2.0, cup.position.y + 2.0, 2, 6), Color(1, 1, 1, glint))
	draw_rect(Rect2(cx - 2.0, cup.end.y, 4, 4), Const.GOLD)
	draw_rect(Rect2(cx - 5.0, cup.end.y + 4.0, 10, 2), Const.GOLD)
	draw_rect(Rect2(cup.position.x - 3.0, cup.position.y + 2.0, 3, 5), Const.INK)
	draw_rect(Rect2(cup.end.x, cup.position.y + 2.0, 3, 5), Const.INK)


func _draw_gate(r: Rect2) -> void:
	draw_rect(Rect2(r.position.x, r.position.y - 4.0, 4, r.size.y + 4.0), Color("6e4020"))
	draw_rect(Rect2(r.end.x - 4.0, r.position.y - 4.0, 4, r.size.y + 4.0), Color("6e4020"))
	var swing := 0.0
	for i in 3:
		var y := r.position.y + 4.0 + i * 8.0
		draw_rect(Rect2(r.position.x + 4.0, y + swing, r.size.x - 8.0, 3), Color("e8d8b0"))
	draw_line(Vector2(r.position.x + 5.0, r.end.y - 3.0), Vector2(r.end.x - 5.0, r.position.y + 5.0), Color("e8d8b0"), 2.0)
