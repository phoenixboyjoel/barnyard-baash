class_name StageHayloft
extends Stage
## Inside the barn at night: rafters over open pits, lit by one lantern that
## comes crashing down after three hits.

var lantern: Lantern


func _init() -> void:
	id = &"hayloft"
	display_name = "THE HAYLOFT"
	subtitle = "Watch your head."
	music = "music_hayloft"
	sky = [Color("2a1d33"), Color("4a3040")]
	prop_weights = {&"haybale": 6, &"pitchfork": 2, &"milk_pail": 1, &"egg": 2, &"pumpkin": 1, &"beehive": 1, &"horseshoe": 2}


func _layout() -> void:
	add_solid(Rect2(24, 226, 88, 60), "planks")
	add_solid(Rect2(368, 226, 88, 60), "planks")
	add_solid(Rect2(192, 238, 96, 48), "hay")
	add_platform(144, 336, 180, "beam")
	add_platform(48, 168, 132, "beam")
	add_platform(312, 432, 132, "beam")
	add_platform(192, 288, 86, "beam")
	spawns = [Vector2(68, 226), Vector2(412, 226), Vector2(200, 180), Vector2(280, 180)]
	respawns = [Vector2(240, 50), Vector2(108, 90), Vector2(372, 90)]
	drop_xs = [68.0, 240.0, 412.0, 200.0, 280.0]


func _after_layout() -> void:
	var cm := CanvasModulate.new()
	cm.color = Color(0.64, 0.6, 0.8)
	add_child(cm)
	lantern = Lantern.new()
	add_child(lantern)
	lantern.setup(arena, Vector2(240, 0), 58.0)
	var light := PointLight2D.new()
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.width = 256
	g.height = 256
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 0.85, 0.55, 1))
	grad.set_color(1, Color(1, 0.85, 0.55, 0))
	g.gradient = grad
	light.texture = g
	light.texture_scale = 1.9
	light.energy = 0.9
	light.color = Color(1.0, 0.86, 0.6)
	add_child(light)
	lantern.light = light
	arena.hittables.append(lantern)


func _draw_bg_extra(canvas: Node2D) -> void:
	if bg_tex != null:
		return
	for i in 7:
		var x := 20.0 + i * 72.0
		canvas.draw_rect(Rect2(x, 0, 10, 270), Color("3a2838"))
		canvas.draw_rect(Rect2(x + 2, 0, 2, 270), Color("47323f"))
	canvas.draw_rect(Rect2(0, 20, 480, 6), Color("3a2838"))
	var moon := Vector2(400, 40)
	canvas.draw_rect(Rect2(372, 18, 56, 44), Color("1a1426"))
	canvas.draw_circle(moon, 9.0, Color("f5f0d0"))


# ---------------------------------------------------------------- online mirror
## [base, lantern]
func net_pack() -> Array:
	var a := super.net_pack()
	a.append(lantern.net_pack() if lantern != null else PackedByteArray())
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null or lantern == null or ra.get_size() < 5:
		return
	var rb := net_buf(b, 1)
	lantern.net_apply(ra.data_array, rb.data_array if rb != null else PackedByteArray(), k)
