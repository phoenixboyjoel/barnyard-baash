extends Node2D
## Title: the barnyard, a parade of animals, the logo and the main menu.

const ITEMS := ["PLAY", "HOW TO PLAY", "RECORDS", "SETTINGS", "QUIT"]

var _bg: Texture2D
var _logo: Texture2D
var _t := 0.0
var _menu_open := false
var _sel := 0
var _parade: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()
var _idle := 0.0


func _ready() -> void:
	_rng.randomize()
	_bg = Art.tex("res://assets/art/stages/barnyard_bg.png")
	_logo = Art.ui("logo")
	Audio.music("music_title")
	for i in Const.ANIMALS.size():
		var a: StringName = Const.ANIMALS[i]
		var s := HattedSprite.new()
		add_child(s)
		s.style(a, _rng.randi() % maxi(1, Art.skin_count(a)), Const.PLAYER_COLORS[i % 4], _random_hat(), &"run")
		s.z_index = 5
		_parade.append({"s": s, "x": -40.0 - i * 44.0, "speed": _rng.randf_range(52.0, 70.0), "hop": 0.0})



func _process(delta: float) -> void:
	_t += delta
	for p in _parade:
		var s: HattedSprite = p["s"]
		p["x"] = float(p["x"]) + float(p["speed"]) * delta
		if float(p["x"]) > 520.0:
			p["x"] = -40.0 - _rng.randf() * 60.0
			var a: StringName = Const.ANIMALS[_rng.randi() % Const.ANIMALS.size()]
			s.style(a, _rng.randi() % maxi(1, Art.skin_count(a)), Const.PLAYER_COLORS[_rng.randi() % 4], _random_hat(), &"run")
		var hop := absf(sin(_t * 6.0 + float(p["speed"]))) * 2.0
		s.position = Vector2(float(p["x"]), 222.0 - hop)
	_idle += delta
	if Controls.any_key_pressed() or Controls.menu_any(Controls.M.UP) or Controls.menu_any(Controls.M.DOWN):
		_idle = 0.0
	if _idle > 28.0 and Game.autotest.is_empty():
		_idle = 0.0
		Game.start_demo()
		return
	if not _menu_open:
		if Controls.any_key_pressed() and _t > 0.4:
			_menu_open = true
			Audio.sfx("ui_confirm")
	else:
		if Controls.menu_any(Controls.M.UP):
			_sel = (_sel + ITEMS.size() - 1) % ITEMS.size()
			Audio.sfx("ui_move")
		if Controls.menu_any(Controls.M.DOWN):
			_sel = (_sel + 1) % ITEMS.size()
			Audio.sfx("ui_move")
		if Controls.menu_any(Controls.M.BACK):
			_menu_open = false
			Audio.sfx("ui_back")
		elif Controls.menu_any(Controls.M.CONFIRM):
			Audio.sfx("ui_confirm")
			match _sel:
				0:
					Game.go(&"rules")
				1:
					Game.go(&"howto")
				2:
					Game.go(&"records")
				3:
					Game.go(&"settings")
				4:
					Game.save_all()
					get_tree().quit()
	queue_redraw()


func _random_hat() -> String:
	var ids := Art.hat_ids()
	if ids.size() <= 1 or _rng.randf() < 0.3:
		return ""
	return ids[1 + _rng.randi() % (ids.size() - 1)]


func _draw() -> void:
	if _bg != null:
		draw_texture(_bg, Vector2.ZERO)
	StageArt.draw_block(self, Rect2(-8, 222, 496, 60), "grass", false)
	if _logo != null:
		var pop := clampf(_t / 0.5, 0.0, 1.0)
		var bob := sin(_t * 2.2) * 2.0
		var sc := 1.0 if pop >= 1.0 else (0.2 + 0.8 * pop + sin(pop * PI) * 0.25)
		var size := _logo.get_size() * sc
		var pos := Vector2(240.0 - size.x * 0.5, 38.0 + bob + (1.0 - pop) * -30.0).round()
		draw_texture_rect(_logo, Rect2(pos, size.round()), false)
	var font := Art.font_small
	if not _menu_open:
		if int(_t * 2.0) % 2 == 0:
			var w := 150.0
			UiKit.generic_hint(self, Vector2(240.0 - w * 0.5, 160.0), "A", "SPACE", "PRESS TO START", Const.CREAM)
	else:
		var r := Rect2(170, 130, 140, 88)
		TextDraw.panel(self, r, Color(Const.INK, 0.8), Const.CREAM)
		for i in ITEMS.size():
			var y := r.position.y + 16.0 + i * 15.0
			var sel := i == _sel
			if sel:
				draw_rect(Rect2(r.position.x + 6, y - 9, r.size.x - 12, 12), Color(Const.GOLD, 0.25))
			TextDraw.centered(self, font, 240.0, y, ITEMS[i], 8, Const.GOLD if sel else Const.CREAM)
	TextDraw.draw(self, font, Vector2(4, 266), "PHOENIX FEATHER STUDIOS", 8, Color(Const.CREAM, 0.7))
	var v := "v" + str(ProjectSettings.get_setting("application/config/version", "0"))
	TextDraw.draw(self, font, Vector2(476.0 - TextDraw.width(font, v, 8), 266), v, 8, Color(Const.CREAM, 0.7))
