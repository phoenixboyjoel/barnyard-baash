class_name LobbyHud
extends MatchHud
## Overlay for the front end: wardrobe and House Rules panels, the join
## prompt, stall hints and the start countdown. Banners and the big countdown
## number come from MatchHud.

const PANEL_W := 104.0
## picker grid cells: one head each
const CELL := 24.0
const GAP := 2.0
## the hat grid raises its view of the head so tall hats fit
const HAT_LIFT := 8.0


func on_round_start() -> void:
	pass


func _draw_hud() -> void:
	var fe := m as FrontEnd
	if fe == null:
		return
	if Game.demo and int(_time * 1.5) % 2 == 0:
		TextDraw.centered(_c, Art.font_big, 240.0, 40.0, "DEMO - PRESS ANY BUTTON", 8, Const.GOLD)
	if fe.room == &"yard":
		_draw_yard(fe)
	else:
		_draw_barn(fe)
	for slot in fe.panels.keys():
		var pn: Dictionary = fe.panels[slot]
		if pn["kind"] == &"wardrobe" and pn.has("grid"):
			_draw_grid(fe, int(slot), pn)
		elif pn["kind"] == &"wardrobe":
			_draw_wardrobe(fe, int(slot), int(pn["row"]))
		else:
			_draw_rules(fe, int(slot), int(pn["row"]))
	if _banner_t >= 0.0:
		_draw_banner()
	if _count >= 0:
		_draw_count()


func _draw_yard(fe: FrontEnd) -> void:
	var font := Art.font_small
	if fe.humans().is_empty():
		if int(_time * 2.0) % 2 == 0:
			var w := 170.0
			UiKit.generic_hint(_c, Vector2(240.0 - w * 0.5, 138.0), "A", "SPACE", "PRESS ANY BUTTON", Const.CREAM)
	else:
		TextDraw.centered(_c, font, 240.0, 138.0, "WALK TO A DOOR AND PUSH UP", 8, Color(Const.CREAM, 0.9))
	TextDraw.draw(_c, font, Vector2(4, 266), "PHOENIX FEATHER STUDIOS", 8, Color(Const.CREAM, 0.7))
	var v := "v" + str(ProjectSettings.get_setting("application/config/version", "0"))
	TextDraw.draw(_c, font, Vector2(476.0 - TextDraw.width(font, v, 8), 266), v, 8, Color(Const.CREAM, 0.7))


func _draw_barn(fe: FrontEnd) -> void:
	var font := Art.font_small
	# station prompts over each human's head
	for f in fe.fighters:
		if Game.players[f.slot]["cpu"] or fe.panels.has(f.slot) or not f.on_floor():
			continue
		var st := fe.station_at(f)
		var tip := ""
		match st:
			&"wardrobe":
				tip = "UP: WARDROBE"
			&"rules":
				tip = "UP: HOUSE RULES"
			&"yard":
				tip = "UP: BACK OUTSIDE"
		if tip != "":
			var p := f.center() + Vector2(0, -f.body_h() - 14.0)
			var half := TextDraw.width(font, tip, 8) * 0.5 + 2.0
			p.x = clampf(p.x, half, 480.0 - half)
			TextDraw.centered(_c, font, p.x, p.y, tip, 8, Const.GOLD)
	# bottom bar: what's stopping the match
	var b := fe.start_blocker()
	var msg := b if b != "" else "GET READY!"
	if fe.countdown_left() >= 0.0:
		msg = "BAASH IN %d  -  HEAVY: GO NOW" % ceili(fe.countdown_left())
	var w := TextDraw.width(font, msg, 8) + 12.0
	var r := Rect2(240.0 - w * 0.5, 255.0, w, 12.0)
	_c.draw_rect(r, Color(Const.INK, 0.8))
	TextDraw.centered(_c, font, 240.0, r.end.y - 2.0, msg, 8, Const.GOLD if b == "" else Const.CREAM)
	TextDraw.draw(_c, font, Vector2(4, 266), "START: LEAVE", 8, Color(Const.CREAM, 0.5))


func _panel_rect(slot: int, h: float, w: float = PANEL_W) -> Rect2:
	var fe := m as FrontEnd
	var x := 240.0 - w * 0.5
	if fe.stage is StageBarn:
		var sb := fe.stage as StageBarn
		x = clampf(float(sb.stalls[slot]["cx"]) - w * 0.5, 4.0, 476.0 - w)
	# below MC Hayseed's speech box
	return Rect2(roundf(x), 40.0, w, h)


func _draw_wardrobe(fe: FrontEnd, slot: int, row: int) -> void:
	var rows := fe.wardrobe_rows()
	var r := _panel_rect(slot, 42.0 + rows.size() * 13.0)
	var col := Game.slot_color(slot)
	TextDraw.panel(_c, r, Color(Const.INK, 0.9), col)
	TextDraw.centered(_c, Art.font_small, r.get_center().x, r.position.y + 11.0, "P%d WARDROBE" % (slot + 1), 8, col.lightened(0.3))
	TextDraw.centered(_c, Art.font_small, r.get_center().x, r.end.y - 14.0, "JUMP: SEE ALL", 8, Color(Const.CREAM, 0.6))
	TextDraw.centered(_c, Art.font_small, r.get_center().x, r.end.y - 4.0, "HEAVY: RANDOM", 8, Color(Const.CREAM, 0.6))
	var p: Dictionary = Game.players[slot]
	var def := Animals.get_def(p["animal"])
	for i in rows.size():
		var key: String = rows[i]
		var y := r.position.y + 24.0 + i * 13.0
		var sel := i == row
		if sel:
			_c.draw_rect(Rect2(r.position.x + 3.0, y - 9.0, r.size.x - 6.0, 12.0), Color(col, 0.3))
		var val := ""
		match key:
			"animal":
				val = def.display_name
			"look":
				val = Art.skin_name(p["animal"], int(p["skin"]))
			"hat":
				var h := str(p.get("hat", ""))
				val = "NO HAT" if h == "" else h.replace("_", " ").to_upper()
			"team":
				val = Const.TEAM_NAMES[int(p["team"]) % 2]
			"done":
				val = "DONE"
		if key == "done":
			TextDraw.centered(_c, Art.font_small, r.get_center().x, y, val, 8, Const.GOLD if sel else Const.CREAM)
			continue
		var txt := ("< %s >" % val) if sel else val
		TextDraw.centered(_c, Art.font_small, r.get_center().x, y, txt, 8, Const.GOLD if sel else Const.CREAM)


## Mario Kart style: every animal (or look, or hat) at once as heads in a
## grid, 4 across. The cursor is the pick; the stall's animal changes with it.
func _draw_grid(fe: FrontEnd, slot: int, pn: Dictionary) -> void:
	var what := str(pn["grid"])
	var items := fe.grid_items(slot, what)
	var n := items.size()
	if n == 0:
		return
	var cols := FrontEnd.GRID_COLS
	var rows := ceili(float(n) / cols)
	var w := cols * CELL + (cols - 1) * GAP + 12.0
	var h := 17.0 + rows * (CELL + GAP) - GAP + 26.0
	var r := _panel_rect(slot, h, w)
	var col := Game.slot_color(slot)
	TextDraw.panel(_c, r, Color(Const.INK, 0.92), col)
	var title: String = {"animal": "ANIMALS", "look": "LOOKS", "hat": "HATS"}.get(what, "")
	TextDraw.centered(_c, Art.font_small, r.get_center().x, r.position.y + 11.0, "P%d %s" % [slot + 1, title], 8, col.lightened(0.3))
	var p: Dictionary = Game.players[slot]
	var cur := clampi(int(pn["cur"]), 0, n - 1)
	var blink := int(_time * 4.0) % 2 == 0
	for i in n:
		var cell := Rect2(r.position.x + 6.0 + (i % cols) * (CELL + GAP), r.position.y + 16.0 + int(i / cols) * (CELL + GAP), CELL, CELL)
		var sel := i == cur
		_c.draw_rect(cell, Color(col, 0.4) if sel else Color(1, 1, 1, 0.08))
		match what:
			"animal":
				_grid_head(StringName(str(items[i])), 0, "", col, cell, 0.0)
			"look":
				_grid_head(p["animal"], int(items[i]), "", col, cell, 0.0)
			"hat":
				_grid_head(p["animal"], int(p["skin"]), str(items[i]), col, cell, HAT_LIFT)
				if str(items[i]) == "":
					TextDraw.centered(_c, Art.font_small, cell.get_center().x, cell.position.y + 8.0, "NONE", 8, Const.CREAM)
		if sel:
			_c.draw_rect(cell.grow(1.0), Const.GOLD if blink else col.lightened(0.4), false, 1.0)
	var label := ""
	match what:
		"animal":
			label = Animals.get_def(StringName(str(items[cur]))).display_name
		"look":
			label = Art.skin_name(p["animal"], int(items[cur]))
		"hat":
			label = Art.hat_name(str(items[cur]))
	TextDraw.centered(_c, Art.font_small, r.get_center().x, r.end.y - 14.0, label, 8, Const.GOLD)
	TextDraw.centered(_c, Art.font_small, r.get_center().x, r.end.y - 4.0, "JUMP: PICK", 8, Color(Const.CREAM, 0.6))


## One head in a grid cell. lift raises the view so a hat on it shows.
func _grid_head(animal: StringName, skin: int, hat_id: String, col: Color, cell: Rect2, lift: float) -> void:
	var icon := Art.animal_icon(animal, skin, &"idle", col)
	var box := Art.head_box(animal, cell.size, lift)
	Art.head_draw(_c, icon, box, cell.position)
	if hat_id == "":
		return
	var at := Art.head_point(animal) - Art.hat_anchor(hat_id)
	Art.draw_clipped(_c, Art.hat_tex(hat_id), cell.position + at - box.position, cell)


func _draw_rules(fe: FrontEnd, slot: int, row: int) -> void:
	var rows := fe.rules_rows()
	var r := Rect2(110, 38, 260, 24.0 + rows.size() * 12.0 + 4.0)
	var col := Game.slot_color(slot)
	TextDraw.panel(_c, r, Color(Const.INK, 0.92), Const.CREAM)
	TextDraw.centered(_c, Art.font_big, 240.0, r.position.y + 13.0, "HOUSE RULES", 8, Const.GOLD)
	for i in rows.size():
		var key: String = rows[i]
		var y := r.position.y + 28.0 + i * 12.0
		var sel := i == row
		if sel:
			_c.draw_rect(Rect2(r.position.x + 4.0, y - 9.0, r.size.x - 8.0, 11.0), Color(col, 0.3))
		TextDraw.draw(_c, Art.font_small, Vector2(r.position.x + 10.0, y), RulesScreen._row_label(key), 8, Const.GOLD if sel else Const.CREAM)
		var v := RulesScreen._row_value(key)
		if sel:
			v = "< " + v + " >"
		TextDraw.draw(_c, Art.font_small, Vector2(r.end.x - 10.0 - TextDraw.width(Art.font_small, v, 8), y), v, 8, Const.GOLD if sel else Color(Const.CREAM, 0.85))
	var desc := RulesScreen._row_desc(rows[clampi(row, 0, rows.size() - 1)])
	var dw := TextDraw.width(Art.font_small, desc, 8) + 12.0
	_c.draw_rect(Rect2(240.0 - dw * 0.5, r.end.y + 3.0, dw, 12.0), Color(Const.INK, 0.9))
	TextDraw.centered(_c, Art.font_small, 240.0, r.end.y + 13.0, desc, 8, Color(Const.CREAM, 0.85))
