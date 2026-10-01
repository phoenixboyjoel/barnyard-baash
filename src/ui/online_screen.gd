extends Node2D
## PLAY ONLINE (the silo in the yard). Host a barn, or join a friend's.
## - By BARN CODE (WebRTC through the matchmaker): works across the internet
##   with no router settings, in the browser build and on desktop.
## - By ADDRESS (ENet, desktop only): same house / Wi-Fi, or a forwarded port.
## Codes and addresses are typed on the keyboard or picked on a keypad.

const HOSTING := ["GO TO THE BARN", "CLOSE THE BARN", "BACK"]
const KEYS := ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", ".", "DEL", "JOIN"]
const CODE_KEYS := ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "DEL", "JOIN"]
const KEY_COLS := 7
const CODE_LEN := 5

var _sel := 0
var _typing := false
## what the keypad is for: "code" or "address"
var _entry := "code"
var _code := ""
var _key := 0
var _addr := ""
var _t := 0.0


func _ready() -> void:
	Audio.music("music_lobby")
	_addr = str(Game.settings.get("last_join", ""))


func _items() -> Array:
	if Net.is_host():
		return HOSTING
	var out: Array = []
	if Net.can_use_codes():
		out.append_array(["HOST WITH A CODE", "JOIN WITH A CODE"])
	if Net.can_use_address():
		out.append_array(["HOST BY ADDRESS", "JOIN BY ADDRESS"])
	out.append("BACK")
	return out


func _keys() -> Array:
	return CODE_KEYS if _entry == "code" else KEYS


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()
	if _typing:
		_keypad_input()
		return
	var items := _items()
	if Controls.menu_any(Controls.M.UP):
		_sel = (_sel + items.size() - 1) % items.size()
		Audio.sfx("ui_move")
	if Controls.menu_any(Controls.M.DOWN):
		_sel = (_sel + 1) % items.size()
		Audio.sfx("ui_move")
	if Controls.menu_any(Controls.M.BACK) or Controls.menu_any(Controls.M.START):
		Audio.sfx("ui_back")
		Game.go(&"title")
		return
	if not Controls.menu_any(Controls.M.CONFIRM):
		return
	Audio.sfx("ui_confirm")
	match str(items[_sel]):
		"HOST WITH A CODE":
			Net.host_code()
			_sel = 0
		"HOST BY ADDRESS":
			if Net.host() == OK:
				_sel = 0
		"GO TO THE BARN":
			Game.go(&"lobby")
		"CLOSE THE BARN":
			Net.leave()
			_sel = 0
		"JOIN WITH A CODE":
			_entry = "code"
			_typing = true
			_key = 0
		"JOIN BY ADDRESS":
			_entry = "address"
			_typing = true
			_key = KEYS.size() - 1
		"BACK":
			Game.go(&"title")


func _keypad_input() -> void:
	if Controls.menu_any(Controls.M.BACK) or Controls.menu_any(Controls.M.START):
		_typing = false
		Audio.sfx("ui_back")
		return
	var keys := _keys()
	if Controls.menu_any(Controls.M.LEFT):
		_key = (_key + keys.size() - 1) % keys.size()
		Audio.sfx("ui_move", -6.0)
	if Controls.menu_any(Controls.M.RIGHT):
		_key = (_key + 1) % keys.size()
		Audio.sfx("ui_move", -6.0)
	if Controls.menu_any(Controls.M.UP):
		_key = (_key + keys.size() - KEY_COLS) % keys.size()
	if Controls.menu_any(Controls.M.DOWN):
		_key = (_key + KEY_COLS) % keys.size()
	if Controls.menu_any(Controls.M.CONFIRM):
		_press(str(keys[_key]))


func _press(k: String) -> void:
	if _entry == "code":
		match k:
			"DEL":
				_code = _code.left(maxi(0, _code.length() - 1))
			"JOIN":
				_join()
			_:
				if _code.length() < CODE_LEN:
					_code += k
					if _code.length() == CODE_LEN:
						_key = CODE_KEYS.size() - 1
		Audio.sfx("ui_move", -4.0)
		return
	match k:
		"DEL":
			_addr = _addr.left(maxi(0, _addr.length() - 1))
		"JOIN":
			_join()
		_:
			if _addr.length() < 21:
				_addr += k
	Audio.sfx("ui_move", -4.0)


## Typing on a keyboard works too: digits, dots and a colon for a port.
func _unhandled_input(event: InputEvent) -> void:
	if not _typing or not event is InputEventKey or not event.pressed or event.echo:
		return
	var e := event as InputEventKey
	if e.keycode == KEY_BACKSPACE:
		_press("DEL")
	elif e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER:
		_join()
	else:
		var ch := char(e.unicode) if e.unicode > 0 else ""
		if _entry == "code":
			if ch != "" and "0123456789".contains(ch) and _code.length() < CODE_LEN:
				_code += ch
		elif ch != "" and "0123456789.:".contains(ch) and _addr.length() < 21:
			_addr += ch


func _join() -> void:
	if _entry == "code":
		if _code.length() == CODE_LEN:
			_typing = false
			Net.join_code(_code)
		return
	var host := _addr.strip_edges()
	if host == "":
		return
	var port := Net.PORT
	if host.contains(":"):
		port = int(host.get_slice(":", 1))
		host = host.get_slice(":", 0)
	Game.settings["last_join"] = _addr
	Game.save_all()
	_typing = false
	Net.join(host, port)


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("3a5a8a"), Color("8fb4d8"))
	TextDraw.centered(self, Art.font_big, 240.0, 30.0, "PLAY ONLINE", 16, Const.GOLD)
	var font := Art.font_small
	var r := Rect2(70, 48, 340, 178)
	TextDraw.panel(self, r, Color(Const.INK, 0.82), Const.CREAM)
	var y := r.position.y + 16.0
	if Net.is_host() and Net.barn_code != "":
		TextDraw.centered(self, font, 240.0, y, "YOUR BARN IS OPEN. FRIENDS JOIN WITH", 8, Const.GOLD)
		y += 22.0
		TextDraw.centered(self, Art.font_big, 240.0, y, Net.barn_code, 16, Color.WHITE)
		y += 14.0
		TextDraw.centered(self, font, 240.0, y, "silo > PLAY ONLINE > JOIN WITH A CODE", 8, Const.CREAM)
		y += 12.0
		TextDraw.centered(self, font, 240.0, y, "%d friend(s) connected" % Net.peers.size(), 8, Color("9fe8ff"))
	elif Net.is_host():
		TextDraw.centered(self, font, 240.0, y, "YOUR BARN IS OPEN  -  port %d" % Net.PORT, 8, Const.GOLD)
		y += 14.0
		TextDraw.centered(self, font, 240.0, y, "Same house / Wi-Fi: friends join  %s" % Net.lan_address(), 8, Const.CREAM)
		y += 12.0
		TextDraw.centered(self, font, 240.0, y, Net.internet_line(), 8, Color(Const.CREAM, 0.85))
		y += 12.0
		TextDraw.centered(self, font, 240.0, y, "%d friend(s) connected" % Net.peers.size(), 8, Color("9fe8ff"))
	elif _typing and _entry == "code":
		TextDraw.centered(self, font, 240.0, y, "THE BARN CODE (5 numbers)", 8, Const.GOLD)
		y += 16.0
		for i in CODE_LEN:
			var box := Rect2(240.0 - CODE_LEN * 13.0 + i * 26.0, y - 12.0, 22, 18)
			draw_rect(box.grow(1.0), Const.INK)
			draw_rect(box, Color("f4ecd8"))
			var ch := _code[i] if i < _code.length() else ("_" if i == _code.length() and int(_t * 2.0) % 2 == 0 else "")
			TextDraw.centered(self, Art.font_big, box.get_center().x, box.end.y - 4.0, ch, 8, Const.INK, Color(0, 0, 0, 0))
		y += 18.0
		for i in CODE_KEYS.size():
			var kw := 36.0
			var kx := 240.0 - (KEY_COLS * (kw + 4.0) - 4.0) * 0.5 + (i % KEY_COLS) * (kw + 4.0)
			var ky := y + int(i / KEY_COLS) * 18.0
			var kr := Rect2(kx, ky, kw, 14)
			var sel := i == _key
			draw_rect(kr.grow(1.0), Const.INK)
			draw_rect(kr, Color("c0392f") if sel else Color(Const.INK, 0.6))
			TextDraw.centered(self, font, kr.get_center().x, kr.end.y - 3.0, str(CODE_KEYS[i]), 8, Color.WHITE if sel else Const.CREAM)
		TextDraw.centered(self, font, 240.0, r.end.y - 8.0, "Ask the host for their barn code. BACK cancels.", 8, Color(Const.CREAM, 0.6))
	elif _typing:
		TextDraw.centered(self, font, 240.0, y, "THE HOST'S ADDRESS (type it, or pick keys)", 8, Const.GOLD)
		y += 16.0
		var field := Rect2(140, y - 10.0, 200, 14)
		draw_rect(field.grow(1.0), Const.INK)
		draw_rect(field, Color("f4ecd8"))
		var caret := "_" if int(_t * 2.0) % 2 == 0 else " "
		TextDraw.draw(self, font, Vector2(field.position.x + 4.0, field.end.y - 3.0), _addr + caret, 8, Const.INK, Color(0, 0, 0, 0))
		y += 14.0
		for i in KEYS.size():
			var kw := 36.0
			var kx := 240.0 - (KEY_COLS * (kw + 4.0) - 4.0) * 0.5 + (i % KEY_COLS) * (kw + 4.0)
			var ky := y + int(i / KEY_COLS) * 18.0
			var kr := Rect2(kx, ky, kw, 14)
			var sel := i == _key
			draw_rect(kr.grow(1.0), Const.INK)
			draw_rect(kr, Color("c0392f") if sel else Color(Const.INK, 0.6))
			TextDraw.centered(self, font, kr.get_center().x, kr.end.y - 3.0, str(KEYS[i]), 8, Color.WHITE if sel else Const.CREAM)
		TextDraw.centered(self, font, 240.0, r.end.y - 8.0, "Add :PORT if the host changed it. BACK cancels.", 8, Color(Const.CREAM, 0.6))
	else:
		TextDraw.centered(self, font, 240.0, y, "Host: friends join your barn from their machines,", 8, Const.CREAM)
		y += 11.0
		TextDraw.centered(self, font, 240.0, y, "your couch players keep playing as normal.", 8, Const.CREAM)
		y += 11.0
		TextDraw.centered(self, font, 240.0, y, "A barn code works anywhere; an address needs the same Wi-Fi.", 8, Const.CREAM)
	if not _typing:
		var items := _items()
		for i in items.size():
			var iy := r.position.y + (96.0 if items.size() <= 3 else 72.0) + i * 18.0
			var sel := i == _sel
			var br := Rect2(160, iy - 10.0, 160, 14)
			if not Art.draw_hslice(self, "plaque_red" if sel else "plaque_wood", br):
				draw_rect(br, Color("c0392f") if sel else Color(Const.INK, 0.6))
			TextDraw.centered(self, font, 240.0, iy + 1.0, str(items[i]), 8, Color.WHITE if sel else Const.INK, Const.INK if sel else Color(0, 0, 0, 0))
	if Net.status != "":
		TextDraw.centered(self, font, 240.0, 240.0, Net.status, 8, Color("ffe08a"))
