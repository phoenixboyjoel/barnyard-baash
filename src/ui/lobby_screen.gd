extends Node2D
## Character select for four slots. Any keyboard layout or gamepad joins by
## pressing its jump button. Up/down picks a row (animal, look, hat), left/right
## changes it. Joined players add CPUs and ready up.

const PANEL_W := 114.0
const PANEL_Y := 26.0
const PANEL_H := 212.0
const ROWS := 3

var _sprites: Array[HattedSprite] = []
var _t := 0.0
var _pick_cool := 0.0
var _rng := RandomNumberGenerator.new()
var _flash: Array[float] = [0.0, 0.0, 0.0, 0.0]
var _row: Array[int] = [0, 0, 0, 0]


func _ready() -> void:
	_rng.randomize()
	Audio.music("music_lobby")
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		p["ready"] = false
		if not p.has("hat"):
			p["hat"] = ""
		if p["joined"] and not p["cpu"] and not Controls.is_connected_device(str(p["device"])):
			p["joined"] = false
		var s := HattedSprite.new()
		s.scale = Vector2(2, 2)
		s.position = Vector2(_panel_x(i) + PANEL_W * 0.5, PANEL_Y + 96.0)
		s.z_index = 5
		add_child(s)
		_sprites.append(s)
	_refresh_kb2()


func _panel_x(i: int) -> float:
	return 4.0 + i * (PANEL_W + 4.0)


func _slot_of_device(d: String) -> int:
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		if p["joined"] and not p["cpu"] and p["device"] == d:
			return i
	return -1


func _free_slot(allow_cpu_replace: bool) -> int:
	for i in Const.MAX_PLAYERS:
		if not Game.players[i]["joined"]:
			return i
	if allow_cpu_replace:
		for i in range(Const.MAX_PLAYERS - 1, -1, -1):
			if Game.players[i]["cpu"]:
				return i
	return -1


func _refresh_kb2() -> void:
	Controls.kb2_in_use = _slot_of_device(Controls.KB2) >= 0


func _humans() -> Array[int]:
	var out: Array[int] = []
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		if p["joined"] and not p["cpu"]:
			out.append(i)
	return out


func _can_start() -> bool:
	var slots := Game.active_slots()
	var humans := _humans()
	if slots.size() < 2 or humans.is_empty():
		return false
	for h in humans:
		if not Game.players[h]["ready"]:
			return false
	if Game.is_teams():
		var t := {}
		for s in slots:
			t[int(Game.players[s]["team"])] = true
		if t.size() < 2:
			return false
	return true


func _process(delta: float) -> void:
	_t += delta
	_pick_cool = maxf(0.0, _pick_cool - delta)
	for i in 4:
		_flash[i] = maxf(0.0, _flash[i] - delta)
	for d in Controls.devices():
		var slot := _slot_of_device(d)
		if slot < 0:
			if Controls.menu(d, Controls.M.CONFIRM):
				_join(d)
			elif Controls.menu(d, Controls.M.BACK) and _humans().is_empty():
				Audio.sfx("ui_back")
				Game.go(&"rules")
				return
			continue
		_slot_input(slot, d)
	_update_sprites()
	queue_redraw()


func _join(d: String) -> void:
	var slot := _free_slot(true)
	if slot < 0:
		return
	var p: Dictionary = Game.players[slot]
	p["joined"] = true
	p["cpu"] = false
	p["device"] = d
	p["ready"] = false
	_row[slot] = 0
	if Game.is_teams():
		p["team"] = _balanced_team()
	_refresh_kb2()
	_flash[slot] = 0.3
	Audio.sfx("ui_join")
	Announcer.say_category("join", 1, {"n": slot + 1})


func _balanced_team() -> int:
	var counts := [0, 0]
	for s in Game.active_slots():
		counts[int(Game.players[s]["team"]) % 2] += 1
	return 0 if counts[0] <= counts[1] else 1


func _slot_input(slot: int, d: String) -> void:
	var p: Dictionary = Game.players[slot]
	var ready: bool = p["ready"]
	if Controls.menu(d, Controls.M.CONFIRM):
		if ready and _can_start():
			Audio.sfx("ui_start")
			Game.save_all()
			Game.go(&"match")
			return
		if not ready:
			p["ready"] = true
			Audio.sfx("ui_ready")
			var def := Animals.get_def(p["animal"])
			Audio.voice(def.voice_select, -2.0)
			_flash[slot] = 0.25
	if Controls.menu(d, Controls.M.BACK):
		if ready:
			p["ready"] = false
			Audio.sfx("ui_unready")
		else:
			p["joined"] = false
			p["device"] = ""
			_refresh_kb2()
			Audio.sfx("ui_back")
		return
	if not ready:
		if Controls.menu(d, Controls.M.UP):
			_row[slot] = (_row[slot] + ROWS - 1) % ROWS
			Audio.sfx("ui_move", -4.0)
		if Controls.menu(d, Controls.M.DOWN):
			_row[slot] = (_row[slot] + 1) % ROWS
			Audio.sfx("ui_move", -4.0)
		var step := 0
		if Controls.menu(d, Controls.M.LEFT):
			step = -1
		if Controls.menu(d, Controls.M.RIGHT):
			step = 1
		if step != 0:
			match _row[slot]:
				0:
					_cycle_animal(slot, step)
				1:
					_cycle_skin(slot, step)
				2:
					_cycle_hat(slot, step)
	if Controls.menu(d, Controls.M.ALT2):
		_add_cpu()
	if Controls.menu(d, Controls.M.ALT1):
		if Game.is_teams():
			p["team"] = (int(p["team"]) + 1) % 2
			Audio.sfx("ui_move")
		else:
			_remove_cpu()


func _cycle_animal(slot: int, d: int) -> void:
	var p: Dictionary = Game.players[slot]
	var idx := Const.ANIMALS.find(p["animal"])
	p["animal"] = Const.ANIMALS[(idx + d + Const.ANIMALS.size()) % Const.ANIMALS.size()]
	p["skin"] = 0
	Audio.sfx("ui_move")
	var def := Animals.get_def(p["animal"])
	Audio.voice(def.voice_select, -6.0)
	if _pick_cool <= 0.0:
		_pick_cool = 1.2
		Announcer.say_category("pick_%s" % p["animal"], 1)


func _cycle_skin(slot: int, d: int) -> void:
	var p: Dictionary = Game.players[slot]
	var n := Art.skin_count(p["animal"])
	p["skin"] = (int(p["skin"]) + d + n) % n
	Audio.sfx("ui_move")


func _cycle_hat(slot: int, d: int) -> void:
	var p: Dictionary = Game.players[slot]
	var ids := Art.hat_ids()
	var i := ids.find(str(p.get("hat", "")))
	p["hat"] = ids[(maxi(i, 0) + d + ids.size()) % ids.size()]
	Audio.sfx("prop_pickup", -4.0)


func _add_cpu() -> void:
	var slot := _free_slot(false)
	if slot < 0:
		Audio.sfx("ui_back")
		return
	var p: Dictionary = Game.players[slot]
	p["joined"] = true
	p["cpu"] = true
	p["device"] = ""
	p["ready"] = true
	p["animal"] = Const.ANIMALS[_rng.randi() % Const.ANIMALS.size()]
	p["skin"] = _rng.randi() % Art.skin_count(p["animal"])
	var ids := Art.hat_ids()
	p["hat"] = ids[_rng.randi() % ids.size()] if _rng.randf() < 0.6 else ""
	p["team"] = _balanced_team()
	_flash[slot] = 0.3
	Audio.sfx("ui_join")
	Announcer.say_category("cpu", 1)


func _remove_cpu() -> void:
	for i in range(Const.MAX_PLAYERS - 1, -1, -1):
		var p: Dictionary = Game.players[i]
		if p["joined"] and p["cpu"]:
			p["joined"] = false
			p["cpu"] = false
			Audio.sfx("ui_back")
			return


func _update_sprites() -> void:
	for i in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[i]
		var s := _sprites[i]
		s.visible = p["joined"]
		if not p["joined"]:
			continue
		var key := "%s|%d|%s|%s" % [p["animal"], int(p["skin"]), Game.slot_color(i).to_html(), str(p.get("hat", ""))]
		if s.get_meta("key", "") != key:
			s.set_meta("key", key)
			s.style(p["animal"], int(p["skin"]), Game.slot_color(i), str(p.get("hat", "")))
		s.play(&"dance" if p["ready"] else &"idle")
		var bounce := 0.0
		if _flash[i] > 0.0:
			bounce = -sin(_flash[i] / 0.3 * PI) * 6.0
		s.position = Vector2(_panel_x(i) + PANEL_W * 0.5, PANEL_Y + 96.0 + bounce)


func _wrap(text: String, width: float) -> Array[String]:
	var out: Array[String] = []
	var line := ""
	for word in text.split(" "):
		var trial := word if line == "" else line + " " + word
		if TextDraw.width(Art.font_small, trial, 8) > width and line != "":
			out.append(line)
			line = word
		else:
			line = trial
	if line != "":
		out.append(line)
	return out


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("3a2848"), Color("7a3a5a"))
	var font := Art.font_small
	var r := Game.rules
	var mode_name: String = {"ffa": "FREE-FOR-ALL", "teams": "TEAMS", "chaos": "BARNYARD CHAOS", "golden_egg": "GOLDEN EGG", "barn_ball": "BARN BALL", "hot_potato": "HOT POTATO", "mud_wallow": "MUD WALLOW"}.get(str(r["mode"]), "")
	var summary := "%s  -  FIRST TO %d" % [mode_name, int(r["rounds_to_win"])]
	TextDraw.centered(self, Art.font_big, 240.0, 14.0, "PICK YOUR ANIMAL", 8, Const.GOLD)
	TextDraw.centered(self, font, 240.0, 23.0, summary, 8, Color(Const.CREAM, 0.8))
	for i in Const.MAX_PLAYERS:
		_draw_panel(i)
	var y := 262.0
	if _can_start():
		var a := 0.6 + 0.4 * sin(_t * 8.0)
		var br := Rect2(140, 244, 200, 22)
		draw_rect(br.grow(1.0), Const.INK)
		draw_rect(br, Color(Color("c0392f"), a))
		UiKit.generic_hint(self, Vector2(172, 259), "A", "SPACE", "TO BAASH!", Color.WHITE)
		return
	var x := 10.0
	x += UiKit.generic_hint(self, Vector2(x, y), "Y", "H", "ADD CPU", Const.CREAM) + 12.0
	if Game.is_teams():
		x += UiKit.generic_hint(self, Vector2(x, y), "X", "G", "SWITCH TEAM", Const.CREAM) + 12.0
	else:
		x += UiKit.generic_hint(self, Vector2(x, y), "X", "G", "REMOVE CPU", Const.CREAM) + 12.0
	var need := ""
	if Game.active_slots().size() < 2:
		need = "Need 2+ animals"
	elif Game.is_teams():
		need = "Both barns need an animal"
	TextDraw.draw(self, font, Vector2(x, y), need, 8, Color(Const.CREAM, 0.7))


func _row_line(x: float, y: float, text: String, selected: bool, editable: bool, col: Color, big: bool = false) -> void:
	var font: Font = Art.font_big if big else Art.font_small
	var cx := x + PANEL_W * 0.5
	if selected and editable:
		draw_rect(Rect2(x + 3.0, y - 9.0, PANEL_W - 6.0, 11.0), Color(Const.GOLD, 0.18))
		var off := 1.0 if int(_t * 4.0) % 2 == 0 else 0.0
		TextDraw.draw(self, Art.font_small, Vector2(x + 4.0 - off, y), "<", 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(x + PANEL_W - 9.0 + off, y), ">", 8, Const.GOLD)
	TextDraw.centered(self, font, cx, y, text, 8, col)


func _draw_panel(i: int) -> void:
	var p: Dictionary = Game.players[i]
	var x := _panel_x(i)
	var rect := Rect2(x, PANEL_Y + 2.0, PANEL_W, PANEL_H)
	var col := Game.slot_color(i)
	var font := Art.font_small
	if not p["joined"]:
		TextDraw.panel(self, rect, Color(Const.INK, 0.45), Color(Const.INK, 0.8))
		var pulse := 0.5 + 0.5 * sin(_t * 4.0 + i)
		TextDraw.centered(self, Art.font_big, x + PANEL_W * 0.5, PANEL_Y + 70.0, "P%d" % (i + 1), 16, Color(col, 0.35 + 0.3 * pulse))
		TextDraw.centered(self, font, x + PANEL_W * 0.5, PANEL_Y + 100.0, "PRESS JUMP", 8, Color(Const.CREAM, 0.6 + 0.4 * pulse))
		TextDraw.centered(self, font, x + PANEL_W * 0.5, PANEL_Y + 110.0, "TO JOIN", 8, Color(Const.CREAM, 0.6 + 0.4 * pulse))
		TextDraw.centered(self, font, x + PANEL_W * 0.5, PANEL_Y + 132.0, "PAD: A", 8, Color(Const.CREAM, 0.5))
		TextDraw.centered(self, font, x + PANEL_W * 0.5, PANEL_Y + 142.0, "KEYS 1: SPACE", 8, Color(Const.CREAM, 0.5))
		TextDraw.centered(self, font, x + PANEL_W * 0.5, PANEL_Y + 152.0, "KEYS 2: /", 8, Color(Const.CREAM, 0.5))
		return
	var fill := Color("2a1f33")
	if _flash[i] > 0.0:
		fill = fill.lerp(col, _flash[i] * 2.0)
	TextDraw.panel(self, rect, Color(fill, 0.92), col)
	draw_rect(Rect2(x, PANEL_Y + 2.0, PANEL_W, 14.0), col.darkened(0.35))
	var tag := "P%d" % (i + 1)
	var dev := "CPU" if p["cpu"] else Controls.device_label(str(p["device"]))
	TextDraw.draw(self, font, Vector2(x + 4, PANEL_Y + 12.0), tag, 8, Color.WHITE)
	TextDraw.draw(self, font, Vector2(x + PANEL_W - 4.0 - TextDraw.width(font, dev, 8), PANEL_Y + 12.0), dev, 8, Color(Const.CREAM, 0.85))
	if Game.is_teams():
		var t := int(p["team"])
		var tr := Rect2(x + 24, PANEL_Y + 4.0, 52, 10)
		draw_rect(tr, Const.TEAM_COLORS[t].darkened(0.2))
		TextDraw.centered(self, font, tr.get_center().x, PANEL_Y + 12.0, Const.TEAM_NAMES[t], 8, Color.WHITE)
	var def := Animals.get_def(p["animal"])
	draw_rect(Rect2(x + 10, PANEL_Y + 95.0, PANEL_W - 20.0, 3.0), Color(0, 0, 0, 0.3))
	var editable: bool = not p["ready"] and not p["cpu"]
	var ny := PANEL_Y + 112.0
	_row_line(x, ny, def.display_name, _row[i] == 0, editable, Const.GOLD, true)
	TextDraw.centered(self, font, x + PANEL_W * 0.5, ny + 9.0, def.tagline, 8, Color(Const.CREAM, 0.7))
	_row_line(x, ny + 21.0, Art.skin_name(p["animal"], int(p["skin"])), _row[i] == 1, editable, col.lightened(0.35))
	_row_line(x, ny + 32.0, Art.hat_name(str(p.get("hat", ""))), _row[i] == 2, editable, Color("ffb0e0"))
	var lines := _wrap(def.blurb, PANEL_W - 10.0)
	for k in mini(lines.size(), 3):
		TextDraw.centered(self, font, x + PANEL_W * 0.5, ny + 45.0 + k * 9.0, lines[k], 8, Color(Const.CREAM, 0.65))
	var sy := PANEL_Y + 192.0
	var rt: Dictionary = def.rating
	UiKit.stat_bar(self, Vector2(x + 8, sy), "POW", int(rt.get("power", 3)), Color("ff6a4d"))
	UiKit.stat_bar(self, Vector2(x + 8, sy + 7), "SPD", int(rt.get("speed", 3)), Color("6ad0ff"))
	UiKit.stat_bar(self, Vector2(x + 8, sy + 14), "WGT", int(rt.get("weight", 3)), Color("c8a0ff"))
	if p["cpu"]:
		var lvl: String = ["EASY", "NORMAL", "HARD"][clampi(int(Game.rules["cpu_level"]), 0, 2)]
		TextDraw.centered(self, font, x + PANEL_W * 0.5, PANEL_Y + 30.0, "CPU - " + lvl, 8, Color(Const.CREAM, 0.8))
	elif p["ready"]:
		var stamp := Rect2(x + 14, PANEL_Y + 22.0, PANEL_W - 28.0, 14.0)
		draw_rect(stamp.grow(1.0), Const.INK)
		draw_rect(stamp, Color("3fc35a"))
		TextDraw.centered(self, Art.font_big, x + PANEL_W * 0.5, PANEL_Y + 33.0, "READY!", 8, Color.WHITE)
	else:
		UiKit.hint(self, Vector2(x + 8, PANEL_Y + 30.0), str(p["device"]), "confirm", "READY")
