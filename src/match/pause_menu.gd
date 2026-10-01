class_name PauseMenu
extends CanvasLayer
## Start or Esc pauses. Whoever paused drives the menu.

const ITEMS := ["RESUME", "RESTART MATCH", "QUIT TO MENU"]
## Online, a friend who paused can't restart or end the host's match.
const REMOTE_ITEMS := ["RESUME", "LEAVE GAME"]

var m: Match
var _c: Control
var _open := false
var _sel := 0
var _owner := ""
var _lost := ""


func setup(p_m: Match) -> void:
	m = p_m
	layer = 60
	process_mode = Node.PROCESS_MODE_ALWAYS
	_c = Control.new()
	_c.set_anchors_preset(Control.PRESET_FULL_RECT)
	_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_c.draw.connect(_draw_menu)
	add_child(_c)
	_c.visible = false


func net_pack() -> Array:
	return [_open, _sel, _owner, _lost]


## Online mirror: show the host's pause menu (it pauses the host's game).
func net_apply(a: Array) -> void:
	_open = a[0]
	_sel = int(a[1])
	_owner = str(a[2])
	_lost = str(a[3])
	_c.visible = _open
	_c.queue_redraw()


func _process(_delta: float) -> void:
	if Net.mirroring():
		return
	if not _open:
		if m.phase == Match.Phase.FIGHT or m.phase == Match.Phase.INTRO:
			var d := Controls.menu_any_device(Controls.M.START)
			if d != "":
				_set_open(true, d)
				return
			for s in Game.active_slots():
				var p: Dictionary = Game.players[s]
				if not p["cpu"] and not Controls.is_connected_device(str(p["device"])):
					_lost = "P%d's controller disconnected" % (s + 1)
					_set_open(true, Controls.KB1)
					return
		return
	if _lost != "":
		var any := Controls.menu_any_device(Controls.M.CONFIRM)
		if any == "":
			any = Controls.menu_any_device(Controls.M.START)
		if any != "":
			_owner = any
			_lost = ""
		_c.queue_redraw()
		return
	var dev := _owner
	# a friend who paused and then dropped off: give the game back
	if Net.is_remote(dev) and not Controls.is_connected_device(dev):
		_set_open(false, "")
		return
	if Controls.menu(dev, Controls.M.START) or Controls.menu(dev, Controls.M.BACK) and dev.begins_with("pad"):
		_set_open(false, "")
		return
	if Controls.menu(dev, Controls.M.UP):
		_sel = (_sel + _items().size() - 1) % _items().size()
		Audio.sfx("ui_move")
	if Controls.menu(dev, Controls.M.DOWN):
		_sel = (_sel + 1) % _items().size()
		Audio.sfx("ui_move")
	if Controls.menu(dev, Controls.M.CONFIRM):
		Audio.sfx("ui_confirm")
		if Net.is_remote(dev):
			_set_open(false, "")
			if _sel == 1:
				Net.kick(Net.peer_of(dev))
			return
		match _sel:
			0:
				_set_open(false, "")
			1:
				_set_open(false, "")
				Game.go(&"match")
			2:
				_set_open(false, "")
				Game.go(&"title")
	_c.queue_redraw()


func _items() -> Array:
	return REMOTE_ITEMS if Net.is_remote(_owner) else ITEMS


func _set_open(v: bool, dev: String) -> void:
	_open = v
	_owner = dev
	_sel = 0
	get_tree().paused = v
	_c.visible = v
	Audio.sfx("ui_pause")
	if v:
		Juice.trauma = 0.0


func _draw_menu() -> void:
	_c.draw_rect(Rect2(Vector2.ZERO, Const.VIEW), Color(Const.INK, 0.6))
	var r := Rect2(160, 70, 160, 110)
	TextDraw.panel(_c, r, Color("2a1f33"), Const.CREAM)
	TextDraw.centered(_c, Art.font_big, 240.0, 92.0, "PAUSED", 16, Const.GOLD)
	var items := _items()
	for i in items.size():
		var y := 118.0 + i * 16.0
		var sel := i == _sel
		if sel:
			_c.draw_rect(Rect2(r.position.x + 10.0, y - 9.0, r.size.x - 20.0, 12.0), Color(Const.GOLD, 0.25))
		TextDraw.centered(_c, Art.font_small, 240.0, y, ("> " if sel else "") + str(items[i]) + (" <" if sel else ""), 8, Const.GOLD if sel else Const.CREAM)
	if _lost != "":
		TextDraw.centered(_c, Art.font_small, 240.0, 196.0, _lost + ". Reconnect it, then press A / ENTER.", 8, Color("ff8a6a"))
	else:
		TextDraw.centered(_c, Art.font_small, 240.0, 196.0, "paused by " + Controls.device_label(_owner), 8, Color(Const.CREAM, 0.6))
