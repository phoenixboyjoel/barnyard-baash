extends Node2D
## Volume, display and comfort settings. Saved on exit.

const ROWS := ["master", "music", "sfx", "voice", "fullscreen", "shake", "camera_zoom", "announcer_voice", "outlines", "rumble", "back"]
const LABELS := {
	"master": "MASTER VOLUME", "music": "MUSIC", "sfx": "SOUND EFFECTS", "voice": "VOICES",
	"fullscreen": "FULLSCREEN", "shake": "SCREEN SHAKE", "camera_zoom": "CAMERA ZOOM", "announcer_voice": "MC HAYSEED BABBLE",
	"outlines": "PLAYER OUTLINES", "rumble": "CONTROLLER RUMBLE", "back": "BACK",
}

var _sel := 0


func _ready() -> void:
	if not Game.settings.has("outlines"):
		Game.settings["outlines"] = true
	Audio.music("music_lobby")


func _value(key: String) -> String:
	var s := Game.settings
	match key:
		"master", "music", "sfx", "voice":
			return "%d%%" % int(round(float(s[key]) * 100.0))
		"fullscreen", "camera_zoom", "announcer_voice", "outlines", "rumble":
			return "ON" if s.get(key, true) else "OFF"
		"shake":
			var v := float(s["shake"])
			return "OFF" if v <= 0.01 else ("LOW" if v < 0.75 else "FULL")
	return ""


func _change(key: String, d: int) -> void:
	var s := Game.settings
	match key:
		"master", "music", "sfx", "voice":
			s[key] = clampf(snappedf(float(s[key]) + d * 0.1, 0.1), 0.0, 1.0)
			Audio.apply_volumes()
			Audio.sfx("ui_move", 0.0, 1.0, 0.0, "Voice" if key == "voice" else "SFX")
			return
		"fullscreen":
			s[key] = not bool(s[key])
			Game.apply_settings()
		"camera_zoom", "announcer_voice", "outlines", "rumble":
			s[key] = not bool(s.get(key, true))
		"shake":
			var v := float(s["shake"])
			var opts := [0.0, 0.5, 1.0]
			var i := 0
			for k in opts.size():
				if absf(opts[k] - v) < 0.1:
					i = k
			s["shake"] = opts[(i + d + 3) % 3]
			Juice.shake(0.4)
	Audio.sfx("ui_move")


func _process(_delta: float) -> void:
	if Controls.menu_any(Controls.M.UP):
		_sel = (_sel + ROWS.size() - 1) % ROWS.size()
		Audio.sfx("ui_move")
	if Controls.menu_any(Controls.M.DOWN):
		_sel = (_sel + 1) % ROWS.size()
		Audio.sfx("ui_move")
	var key: String = ROWS[_sel]
	if key != "back":
		if Controls.menu_any(Controls.M.LEFT):
			_change(key, -1)
		if Controls.menu_any(Controls.M.RIGHT):
			_change(key, 1)
	if Controls.menu_any(Controls.M.CONFIRM):
		if key == "back":
			_leave()
			return
		_change(key, 1)
	if Controls.menu_any(Controls.M.BACK):
		_leave()
		return
	position = Juice.shake_offset
	queue_redraw()


func _leave() -> void:
	Audio.sfx("ui_back")
	Game.save_all()
	Game.go(&"title")


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("1f2a3a"), Color("3a5a6a"))
	TextDraw.centered(self, Art.font_big, 240.0, 30.0, "SETTINGS", 16, Const.GOLD)
	var r := Rect2(96, 44, 288, 174)
	TextDraw.panel(self, r, Color(Const.INK, 0.75), Const.CREAM)
	for i in ROWS.size():
		var key: String = ROWS[i]
		var y := 60.0 + i * 15.0
		if key == "back":
			var sel := i == _sel
			TextDraw.centered(self, Art.font_small, 240.0, y + 2.0, "> BACK <" if sel else "BACK", 8, Const.GOLD if sel else Const.CREAM)
			continue
		UiKit.option_row(self, y, LABELS[key], _value(key), i == _sel, 112.0, 368.0)
		if key in ["master", "music", "sfx", "voice"]:
			var v := float(Game.settings[key])
			draw_rect(Rect2(250, y - 5, 70, 3), Color(1, 1, 1, 0.15))
			draw_rect(Rect2(250, y - 5, 70 * v, 3), Const.GOLD if i == _sel else Color(Const.CREAM, 0.6))
	TextDraw.centered(self, Art.font_small, 240.0, 234.0, "F11 or ALT+ENTER toggles fullscreen anywhere.", 8, Color(Const.CREAM, 0.7))
	var x := 150.0
	x += UiKit.generic_hint(self, Vector2(x, 252.0), "A", "ENTER", "CHANGE", Const.CREAM) + 16.0
	UiKit.generic_hint(self, Vector2(x, 252.0), "B", "ESC", "BACK", Const.CREAM)
