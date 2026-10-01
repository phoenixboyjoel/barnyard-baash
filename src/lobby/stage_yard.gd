class_name StageYard
extends Stage
## The title screen as a place: the farmyard under the logo. Walk to a door
## and push UP. The barn is PLAY, the notice board is HOW TO PLAY, the shed is
## SETTINGS, the trophy stand is RECORDS and the gate is QUIT.

const FLOOR_Y := 222.0
## PixelLab sky over the backdrop: [sprite, start x, y, drift px/s]. Slow and
## at different speeds so the sky never looks pasted on.
const CLOUDS := [
	["cloud_5", 440.0, 16.0, 2.5],
	["cloud_4", 150.0, 6.0, 3.0],
	["cloud_2", 300.0, 32.0, 5.0],
	["cloud_1", 380.0, 54.0, 4.0],
	["cloud_6", 60.0, 76.0, 6.0],
	["cloud_3", 240.0, 92.0, 3.5],
]
const SUN_POS := Vector2(14, 8)
const SILO_X := 441.0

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
		{"id": &"howto", "label": "HOW TO PLAY", "rect": Rect2(108, 172, 47, 50), "sprite": "notice_board"},
		{"id": &"settings", "label": "SETTINGS", "rect": Rect2(180, 177, 56, 45), "sprite": "shed"},
		{"id": &"records", "label": "RECORDS", "rect": Rect2(260, 177, 32, 45), "sprite": "trophy"},
		{"id": &"quit", "label": "QUIT", "rect": Rect2(318, 187, 56, 35), "sprite": "gate"},
		# the silo: play online (host a barn or join one); its sign sits low on
		# the silo, near the animal, not up at the dome
		{"id": &"online", "label": "ONLINE", "rect": Rect2(SILO_X - 28.0, 74, 56, 148), "label_y": 168.0},
	]
	spawns = [Vector2(168, FLOOR_Y), Vector2(248, FLOOR_Y), Vector2(306, FLOOR_Y), Vector2(396, FLOOR_Y)]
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


func _draw_bg_extra(c: Node2D) -> void:
	Art.draw_clipped(c, Art.pl("sun"), SUN_POS, Rect2(0, 0, 480, 270))
	for cl: Array in CLOUDS:
		var tx := Art.pl(str(cl[0]))
		if tx == null:
			continue
		var span := 480.0 + tx.get_width() + 20.0
		var x := fposmod(float(cl[1]) + _anim * float(cl[3]) + tx.get_width() + 10.0, span) - tx.get_width() - 10.0
		c.draw_texture(tx, Vector2(roundf(x), float(cl[2])))
	# the silo stands in front of the sky, on the ground line
	var silo := Art.pl("silo")
	if silo != null:
		c.draw_texture(silo, Vector2(roundf(SILO_X - silo.get_width() * 0.5), FLOOR_Y - silo.get_height()))


func _draw_stage_extra() -> void:
	var fe := arena as FrontEnd
	_draw_logo()
	for d in doors:
		if d.has("sprite"):
			var tx := Art.pl(str(d["sprite"]))
			if tx != null:
				var r: Rect2 = d["rect"]
				draw_texture(tx, Vector2(r.position.x, r.end.y - tx.get_height()))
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
	var w := TextDraw.width(Art.font_small, label, 8) + 14.0
	var y := float(d.get("label_y", r.position.y)) - 16.0 - (2.0 * absf(sin(_anim * 5.0)) if here else 0.0)
	var box := Rect2(roundf(r.get_center().x - w * 0.5), roundf(y), w, 13.0)
	if not Art.draw_hslice(self, "nameplate", box):
		draw_rect(box, Color("8e5c32"))
	TextDraw.centered(self, Art.font_small, box.get_center().x, box.end.y - 3.0, label, 8, Const.GOLD if here else Const.CREAM, Const.INK)
	if here:
		var ay := box.position.y - 7.0 - absf(sin(_anim * 6.0)) * 2.0
		var cx := box.get_center().x
		draw_colored_polygon(PackedVector2Array([Vector2(cx - 4, ay + 4), Vector2(cx + 4, ay + 4), Vector2(cx, ay)]), Const.GOLD)
