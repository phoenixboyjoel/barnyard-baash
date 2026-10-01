class_name PerkPicker
extends CanvasLayer
## Between rounds, ROUNDS style: every animal that did not win the round (the
## losing team, or everyone on a draw) picks one of three perk cards at the
## same time, each on its own controller. CPUs pick after a short think. Ten
## seconds on the clock; whoever is still dithering gets the highlighted card.

signal finished

const TIME := 10.0
const ROW_H := 54.0
const CARD := Vector2(132, 50)

var m: Match
var rows: Array[Dictionary] = []
var _t := 0.0
var _done_t := -1.0
var _c: Node2D
var _icons: Texture2D
var _tip_drawn := false
## Online mirror: shows the host's picker, no input or rolls of its own.
var puppet := false


func setup(p_m: Match, pickers: Array[int]) -> void:
	m = p_m
	layer = 5
	_icons = Art.tex("res://assets/art/ui/perk_icons.png")
	for s in Game.active_slots():
		var p: Dictionary = Game.players[s]
		var picks := s in pickers
		var hand: Array = []
		if picks:
			hand.assign(Perks.roll(m.rng, Game.perks[s]))
		rows.append({
			"slot": s,
			"picks": picks,
			"hand": hand,
			"sel": 1,
			"picked": -1,
			"cpu": bool(p["cpu"]) or str(p["device"]) == "",
			"device": str(p["device"]),
			"think": m.rng.randf_range(0.6, 1.6),
		})
	_c = Node2D.new()
	add_child(_c)
	_c.draw.connect(_draw_all)
	Audio.sfx("modifier_reveal", -4.0)


## Online: per row slot, flags, selection, pick and the hand as perk indexes.
func net_pack() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.put_half(_t)
	b.put_half(_done_t)
	for r in rows:
		b.put_u8(int(r["slot"]))
		b.put_u8((1 if r["picks"] else 0) | (2 if r["cpu"] else 0))
		b.put_u8(int(r["sel"]))
		b.put_8(int(r["picked"]))
		var hand: Array = r["hand"]
		b.put_u8(hand.size())
		for id in hand:
			b.put_u8(maxi(0, Perks.ORDER.find(StringName(str(id)))))
	return b.data_array


func net_setup(p_m: Match) -> void:
	m = p_m
	layer = 5
	puppet = true
	_icons = Art.tex("res://assets/art/ui/perk_icons.png")
	_c = Node2D.new()
	add_child(_c)
	_c.draw.connect(_draw_all)


func net_apply(a: PackedByteArray) -> void:
	var r := StreamPeerBuffer.new()
	r.data_array = a
	_t = r.get_half()
	_done_t = r.get_half()
	rows.clear()
	while r.get_position() < a.size():
		var slot := r.get_u8()
		var fl := r.get_u8()
		var sel := r.get_u8()
		var picked := r.get_8()
		var hand: Array = []
		for i in r.get_u8():
			hand.append(Perks.ORDER[clampi(r.get_u8(), 0, Perks.ORDER.size() - 1)])
		rows.append({"slot": slot, "picks": fl & 1 != 0, "hand": hand, "sel": sel, "picked": picked, "cpu": fl & 2 != 0,
			"device": str(Game.players[slot]["device"]), "think": 0.0})
	_c.queue_redraw()


func _process(delta: float) -> void:
	if puppet:
		return
	_t += delta
	if _done_t >= 0.0:
		_done_t += delta
		if _done_t > 0.9:
			_done_t = -99.0
			finished.emit()
		_c.queue_redraw()
		return
	var waiting := false
	for r in rows:
		if not r["picks"] or int(r["picked"]) >= 0:
			continue
		var hand: Array = r["hand"]
		if hand.is_empty():
			r["picked"] = 0
			continue
		if r["cpu"]:
			r["think"] = float(r["think"]) - delta
			if float(r["think"]) <= 0.0:
				r["sel"] = m.rng.randi() % hand.size()
				_pick(r)
			else:
				waiting = true
			continue
		var dev: String = r["device"]
		if Controls.menu(dev, Controls.M.UP) or Controls.menu(dev, Controls.M.LEFT):
			r["sel"] = (int(r["sel"]) + hand.size() - 1) % hand.size()
			Audio.sfx("ui_move", -6.0)
		if Controls.menu(dev, Controls.M.DOWN) or Controls.menu(dev, Controls.M.RIGHT):
			r["sel"] = (int(r["sel"]) + 1) % hand.size()
			Audio.sfx("ui_move", -6.0)
		if Controls.menu(dev, Controls.M.CONFIRM) or Controls.menu(dev, Controls.M.ALT1):
			_pick(r)
			continue
		waiting = true
	if _t >= TIME:
		for r in rows:
			if r["picks"] and int(r["picked"]) < 0 and not (r["hand"] as Array).is_empty():
				_pick(r)
		waiting = false
	if not waiting and _t > 0.5:
		_done_t = 0.0
	_c.queue_redraw()


func _pick(r: Dictionary) -> void:
	var hand: Array = r["hand"]
	var i := clampi(int(r["sel"]), 0, hand.size() - 1)
	r["picked"] = i
	var id: StringName = hand[i]
	var s := int(r["slot"])
	(Game.perks[s] as Array).append(id)
	Audio.sfx("cursed_card" if Perks.is_cursed(id) else "ui_confirm", -4.0)
	Events.perk_picked.emit(s, id)


# ================================================================== drawing

func _draw_all() -> void:
	_c.draw_rect(Rect2(0, 0, Const.VIEW.x, Const.VIEW.y), Color(0.05, 0.03, 0.08, 0.72))
	# right of MC Hayseed's speech box, which sits top-left
	TextDraw.centered(_c, Art.font_big, 334.0, 17.0, "PICK A PERK", 16, Const.GOLD, Const.INK, 2)
	TextDraw.centered(_c, Art.font_small, 334.0, 29.0, "Losers pick. Perks last all match.", 8, Color(Const.CREAM, 0.8))
	var left := maxf(0.0, TIME - _t)
	TextDraw.draw(_c, Art.font_big, Vector2(452, 18), "%d" % ceili(left), 16, Color("ff5a3a") if left < 3.0 else Const.CREAM, Const.INK)
	var y0 := 38.0 + (4 - rows.size()) * ROW_H * 0.5
	_tip_drawn = false
	for k in rows.size():
		_draw_row(rows[k], y0 + k * ROW_H)


func _draw_row(r: Dictionary, y: float) -> void:
	var s := int(r["slot"])
	var col := Game.slot_color(s)
	var tag := Rect2(4, y, 56, CARD.y)
	TextDraw.panel(_c, tag, Color(Const.INK, 0.8), col)
	var a := Animals.get_def(StringName(str(Game.players[s]["animal"])))
	TextDraw.draw(_c, Art.font_small, tag.position + Vector2(4, 11), Game.slot_name(s), 8, col.lightened(0.25), Const.INK)
	TextDraw.draw(_c, Art.font_small, tag.position + Vector2(4, 22), a.display_name.left(9), 8, Const.CREAM, Const.INK)
	var owned: Array = Game.perks[s]
	for k in mini(owned.size(), 8):
		_icon_small(owned[k], tag.position + Vector2(4 + (k % 4) * 12, 28 + int(k / 4) * 11))
	if not r["picks"]:
		var box := Rect2(64, y, 3 * CARD.x + 2 * 8.0, CARD.y)
		TextDraw.panel(_c, box, Color(Const.INK, 0.45), Color(col, 0.6))
		var tip := m.hud.tip if m != null and m.hud != null and not _tip_drawn else ""
		if tip == "":
			TextDraw.centered(_c, Art.font_big, box.get_center().x, box.get_center().y + 4.0, "WON THE ROUND", 8, Color(col, 0.9), Const.INK)
			return
		# the winner has nothing to pick, so their row carries the tip
		_tip_drawn = true
		TextDraw.centered(_c, Art.font_big, box.get_center().x, box.get_center().y - 4.0, "WON THE ROUND", 8, Color(col, 0.9), Const.INK)
		TextDraw.centered(_c, Art.font_small, box.get_center().x, box.get_center().y + 13.0, "TIP: " + tip, 8, Color("9fe8ff"), Const.INK)
		return
	var hand: Array = r["hand"]
	var picked := int(r["picked"])
	for i in hand.size():
		var id: StringName = hand[i]
		var x := 64.0 + i * (CARD.x + 8.0)
		var sel := i == int(r["sel"]) and picked < 0
		var bob := -2.0 if sel and int(_t * 4.0) % 2 == 0 else 0.0
		var rect := Rect2(Vector2(x, y + bob), CARD)
		var dim := picked >= 0 and i != picked
		_draw_card(rect, id, col, sel, picked == i, dim)


func _draw_card(rect: Rect2, id: StringName, player_col: Color, sel: bool, chosen: bool, dim: bool) -> void:
	var cc := Perks.card_color(id)
	var alpha := 0.35 if dim else 1.0
	if sel or chosen:
		_c.draw_rect(rect.grow(2.0), Color(player_col, alpha))
	_c.draw_rect(rect.grow(1.0), Color(Const.INK, alpha))
	_c.draw_rect(rect, Color(0.16, 0.12, 0.2, alpha))
	# PixelLab wood frame as the card's edge; the title carries the card colour
	var framed := Art.draw_nine(_c, "wood_frame", rect, Color(1, 1, 1, alpha), false)
	if not framed:
		_c.draw_rect(Rect2(rect.position, Vector2(rect.size.x, 3.0)), Color(cc, alpha))
	_icon_big(id, rect.position + Vector2(6 if framed else 4, 9 if framed else 6), alpha)
	var title := Perks.card_name(id)
	var tf: Font = Art.font_big if Art.font_big.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x <= rect.size.x - 36.0 else Art.font_small
	TextDraw.draw(_c, tf, rect.position + Vector2(32, 14 if framed else 13), title, 8, Color(cc.lightened(0.35), alpha), Color(Const.INK, alpha))
	var lines := _wrap(Perks.card_desc(id), rect.size.x - (40.0 if framed else 36.0))
	for k in mini(lines.size(), 3):
		TextDraw.draw(_c, Art.font_small, rect.position + Vector2(32, 24 + k * 9), lines[k], 8, Color(Const.CREAM, 0.9 * alpha))
	if chosen:
		TextDraw.centered(_c, Art.font_big, rect.get_center().x + 8.0, rect.end.y - 3.0, "PICKED!", 8, Const.GOLD, Const.INK)


func _wrap(text: String, width: float) -> Array[String]:
	var out: Array[String] = []
	var line := ""
	for word in text.split(" "):
		var trial := word if line == "" else line + " " + word
		if Art.font_small.get_string_size(trial, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x > width and line != "":
			out.append(line)
			line = word
		else:
			line = trial
	if line != "":
		out.append(line)
	return out


func _icon_big(id: StringName, pos: Vector2, alpha: float = 1.0) -> void:
	var i := Perks.icon_index(id)
	if _icons != null and i >= 0:
		_c.draw_texture_rect_region(_icons, Rect2(pos, Vector2(24, 24)), Rect2(i * 24, 0, 24, 24), Color(1, 1, 1, alpha))
	else:
		_c.draw_rect(Rect2(pos, Vector2(24, 24)), Color(Perks.card_color(id), alpha))


func _icon_small(id: StringName, pos: Vector2) -> void:
	PerkPicker.draw_small_icon(_c, id, pos)


## 10x10 perk icon, shared by the HUD and the results screen.
static func draw_small_icon(canvas: CanvasItem, id: StringName, pos: Vector2) -> void:
	var tex := Art.tex("res://assets/art/ui/perk_icons_small.png")
	var i := Perks.icon_index(id)
	if tex != null and i >= 0:
		canvas.draw_texture_rect_region(tex, Rect2(pos, Vector2(10, 10)), Rect2(i * 10, 0, 10, 10))
	else:
		canvas.draw_rect(Rect2(pos - Vector2(1, 1), Vector2(10, 10)), Const.INK)
		canvas.draw_rect(Rect2(pos, Vector2(8, 8)), Perks.card_color(id))
