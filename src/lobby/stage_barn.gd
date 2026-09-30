class_name StageBarn
extends Stage
## The barn between matches, in cross-section. Four stalls on the ground floor
## (one per player: a join door, a mirror for the wardrobe, a +CPU plaque), the
## hay wagon in the middle (hop in = ready), and the hayloft above with the
## headbutt signs (mode, rounds, farm) and the House Rules chalkboard.

const FLOOR_Y := 222.0
const LOFT_Y := 146.0
const STALL_X: Array[float] = [0.0, 96.0, 288.0, 384.0]
const STALL_W := 96.0
const WAGON := Rect2(200, 190, 80, 32)
const WAGON_BED_Y := 204.0
const STEP_Y := 186.0
## Right edge of the open back doorway in the backdrop (tools/art/lobby.py).
const DOORWAY_END := 282.0

## Per stall: door, mirror (wardrobe), +CPU plaque, nameplate.
var stalls: Array[Dictionary] = []
## Headbutt signs hanging from the rafters.
var signs: Array[Dictionary] = []
var chalkboard := Rect2(22, 100, 54, 46)
var exit_door := Rect2(434, 101, 38, 45)
var wagon_zone := Rect2(204, 150, 72, WAGON_BED_Y - 150.0 + 2.0)
var _wheel: Texture2D
var _dresser: Texture2D
var _horse: Texture2D
var _lamp_t := 0.0


func _init() -> void:
	id = &"barn"
	display_name = "THE BARN"
	subtitle = "Pick your animal. Bonk your friends."
	music = "music_lobby"
	sky = [Color("4a2e22"), Color("7a4a30")]
	prop_weights = {&"haybale": 3, &"rubber_chicken": 3, &"egg": 2, &"balloon": 2}


func _layout() -> void:
	add_solid(Rect2(-40, FLOOR_Y, 560, 60), "planks")
	# walls: invisible, the backdrop draws them (no roof: junk drops in from above)
	add_solid(Rect2(-40, -80, 44, 380), "none")
	add_solid(Rect2(476, -80, 44, 380), "none")
	add_platform(8, 196, LOFT_Y, "beam")
	add_platform(284, 472, LOFT_Y, "beam")
	add_platform(WAGON.position.x + 4.0, WAGON.end.x - 4.0, WAGON_BED_Y, "hay")
	# a step in every stall so even a cow can climb to the loft (76 px is
	# more than a heavy animal's double jump)
	for x0 in [78.0, 174.0, 290.0, 386.0]:
		add_platform(x0, x0 + 16.0, STEP_Y, "wood")
	for i in 4:
		var x0 := STALL_X[i]
		var cx := x0 + STALL_W * 0.5
		var outer_left := i < 2
		var mirror_x := x0 + 4.0 if outer_left else x0 + STALL_W - 24.0
		var door_x := x0 + 26.0 if outer_left else x0 + 18.0
		stalls.append({
			"slot": i,
			"cx": cx,
			"home": Vector2(door_x + 26.0, FLOOR_Y),
			"door": Rect2(door_x, FLOOR_Y - 52.0, 52, 52),
			"mirror": Rect2(mirror_x, 190, 20, 32),
			"plaque": Rect2(door_x + 11.0, 159, 30, 14),
			"plate": Rect2(x0 + 8.0, LOFT_Y + 1.0, STALL_W - 16.0, 13),
		})
	signs = [
		{"id": &"mode", "rect": Rect2(90, 84, 100, 26), "swing": 0.0},
		{"id": &"farm", "rect": Rect2(288, 84, 86, 26), "swing": 0.0},
		{"id": &"rounds", "rect": Rect2(380, 84, 50, 26), "swing": 0.0},
	]
	spawns = []
	for s in stalls:
		spawns.append(s["home"])
	respawns = spawns.duplicate()
	drop_xs = [60.0, 150.0, 330.0, 420.0]
	blast = Rect2(-200, -300, 880, 700)


func _after_layout() -> void:
	_wheel = Art.tex("res://assets/art/stages/wagon_wheel.png")
	_dresser = Art.tex("res://assets/art/stages/lobby_dresser.png")
	_horse = Art.tex("res://assets/art/stages/wagon_horse.png")


func respawn_point(_rng: RandomNumberGenerator) -> Vector2:
	return Vector2(240, 120)


func home_of(slot: int) -> Vector2:
	return stalls[clampi(slot, 0, 3)]["home"]


func bump_sign(sid: StringName) -> void:
	for s in signs:
		if s["id"] == sid:
			s["swing"] = 1.0


func _hazard_tick(delta: float) -> void:
	_lamp_t += delta
	for s in signs:
		s["swing"] = maxf(0.0, float(s["swing"]) - delta * 2.2)
	queue_redraw()


# ------------------------------------------------------------------ drawing

func _draw_bg_extra(c: Node2D) -> void:
	if bg_tex != null:
		return
	# placeholder barn wall until the generated backdrop exists
	c.draw_rect(Rect2(0, 0, 480, 270), Color("5a3626"))
	for x in range(0, 480, 24):
		c.draw_rect(Rect2(x, 0, 1, 270), Color("4a2c1e"))
	c.draw_rect(Rect2(0, 0, 480, 16), Color("3a2218"))
	for x in [60.0, 180.0, 300.0, 420.0]:
		c.draw_rect(Rect2(x - 3.0, 0, 6, 92), Color("3a2218"))


func _draw_stage_extra() -> void:
	var fe := arena as FrontEnd
	for s in stalls:
		_draw_stall(s, fe)
	_draw_wagon(fe)
	for s in signs:
		_draw_sign(s, fe)
	_draw_chalkboard(fe)
	_draw_exit()


func _draw_stall(s: Dictionary, fe: FrontEnd) -> void:
	var slot: int = s["slot"]
	var p: Dictionary = Game.players[slot]
	var joined: bool = p["joined"]
	var col := Game.slot_color(slot)
	var door: Rect2 = s["door"]
	var amt := fe.door_amount(slot) if fe != null else 0.0
	# the PixelLab barn door: closed with PRESS JUMP on it, or sliding open
	# (each leaf slides away behind the wall) onto the dark stall
	var closed := Art.pl("stall_door_closed")
	var open_t := Art.pl("stall_door_open")
	var dp := door.position
	if amt > 0.0 and open_t != null:
		draw_texture(open_t, dp + Vector2(roundf((door.size.x - open_t.get_width()) * 0.5), door.size.y - open_t.get_height()))
	if amt < 1.0 and closed != null:
		var half := float(closed.get_width()) * 0.5
		var gone := roundf(half * amt)
		var ch := float(closed.get_height())
		if half - gone > 0.0:
			draw_texture_rect_region(closed, Rect2(dp.x, dp.y, half - gone, ch), Rect2(gone, 0, half - gone, ch))
			draw_texture_rect_region(closed, Rect2(dp.x + half + gone, dp.y, half - gone, ch), Rect2(half, 0, half - gone, ch))
	if amt <= 0.0:
		var blink := int(_lamp_t * 2.0) % 2 == 0
		var tag := Rect2(door.get_center().x - 15.0, dp.y + 14.0, 30, 19)
		draw_rect(tag.grow(1.0), Const.INK)
		draw_rect(tag, Color("fff4d6"))
		TextDraw.centered(self, Art.font_small, tag.get_center().x, tag.position.y + 8.0, "PRESS", 8, Const.INK if blink else Color(Const.INK, 0.6), Color(0, 0, 0, 0))
		TextDraw.centered(self, Art.font_small, tag.get_center().x, tag.position.y + 17.0, "JUMP", 8, Color("c0392f") if blink else Color("c0392f", 0.6), Color(0, 0, 0, 0))
	# the dresser mirror (wardrobe)
	var m: Rect2 = s["mirror"]
	if _dresser != null:
		draw_texture(_dresser, Vector2(m.get_center().x - _dresser.get_width() * 0.5, FLOOR_Y - _dresser.get_height()).round())
	else:
		draw_rect(m, Color("9fd8e8"))
	# +CPU / -CPU plaque, not for human stalls
	if not (joined and not p["cpu"]):
		var pr: Rect2 = s["plaque"]
		if not Art.draw_hslice(self, "plaque_red" if joined else "plaque_blue", pr):
			draw_rect(pr, Color("3a6a8a") if not joined else Color("8a3a3a"))
		TextDraw.centered(self, Art.font_small, pr.get_center().x, pr.end.y - 4.0, "-CPU" if joined else "+CPU", 8, Const.CREAM, Const.INK)
	# nameplate under the loft, with a red/green lamp like a stall light
	var pl: Rect2 = s["plate"]
	if not Art.draw_hslice(self, "nameplate", pl):
		draw_rect(pl, Color("6e4020"))
	var txt := "OPEN STALL"
	var tc := Color(Const.CREAM, 0.5)
	if joined:
		txt = ("P%d  " % (slot + 1)) + (("CPU " + ["EASY", "NORMAL", "HARD"][clampi(int(Game.rules.get("cpu_level", 1)), 0, 2)]) if p["cpu"] else Controls.device_label(str(p["device"])))
		tc = col.lightened(0.3)
	TextDraw.centered(self, Art.font_small, pl.get_center().x + 5.0, pl.end.y - 3.0, txt, 8, tc)
	if joined:
		var ready := fe != null and fe.is_ready(slot)
		var lamp := Color("5fe06a") if ready else Color("e0503a")
		draw_rect(Rect2(pl.position.x + 8.0, pl.position.y + 4.0, 5, 5), Const.INK)
		draw_rect(Rect2(pl.position.x + 9.0, pl.position.y + 5.0, 3, 3), lamp)


func _draw_wagon(fe: FrontEnd) -> void:
	var r := WAGON
	# during the countdown the horse steps into the back doorway to hitch up
	if _horse != null and fe != null and fe.countdown_left() >= 0.0:
		var fw := _horse.get_width() / 4.0
		var k := clampf((FrontEnd.COUNTDOWN - fe.countdown_left()) / 1.2, 0.0, 1.0)
		var hx := roundf(lerpf(284.0, 214.0, k))
		var frame := int(_lamp_t * 8.0) % 4 if k < 1.0 else 0
		# only the part inside the open back doorway shows: it comes from outside
		var vis := minf(fw, DOORWAY_END - hx)
		if vis > 0.0:
			var hh := float(_horse.get_height())
			# walking in facing left: mirror it, head first through the doorway
			draw_set_transform(Vector2(hx + vis, FLOOR_Y - hh), 0.0, Vector2(-1, 1))
			draw_texture_rect_region(_horse, Rect2(0, 0, vis, hh), Rect2(fw * frame + fw - vis, 0, vis, hh))
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# sign over the wagon
	var sr := Rect2(r.position.x + 4.0, 159, r.size.x - 8.0, 13)
	var plank := Art.draw_hslice(self, "nameplate", sr)
	if not plank:
		draw_rect(sr.grow(1.0), Const.INK)
		draw_rect(sr, Color("c8874a"))
	var label := "HOP IN = READY"
	var counting := fe != null and fe.countdown_left() >= 0.0
	if counting:
		label = "BAASH IN %d!" % ceili(fe.countdown_left())
	if plank:
		TextDraw.centered(self, Art.font_small, sr.get_center().x, sr.end.y - 3.0, label, 8, Const.GOLD if counting else Const.CREAM)
	else:
		TextDraw.centered(self, Art.font_small, sr.get_center().x, sr.end.y - 2.0, label, 8, Const.INK, Color("f4dc9a"))
	# the PixelLab wagon bed, standing on the floor; animals in it are drawn
	# over its sides, so they read as standing inside
	var bed := Art.pl("wagon_bed")
	# ropes from the sign down to the bed's rim
	var rim := FLOOR_Y - bed.get_height() + 1.0 if bed != null else WAGON_BED_Y
	draw_line(Vector2(sr.position.x + 6.0, sr.end.y), Vector2(r.position.x + 8.0, rim), Color("4e3018"), 1.0)
	draw_line(Vector2(sr.end.x - 6.0, sr.end.y), Vector2(r.end.x - 8.0, rim), Color("4e3018"), 1.0)
	if bed != null:
		draw_texture(bed, Vector2(roundf(r.get_center().x - bed.get_width() * 0.5), FLOOR_Y - bed.get_height()))
	else:
		draw_rect(Rect2(r.position.x, WAGON_BED_Y + 5.0, r.size.x, 8), Const.INK)
		draw_rect(Rect2(r.position.x + 1.0, WAGON_BED_Y + 6.0, r.size.x - 2.0, 6), Color("a0663a"))
		draw_rect(Rect2(r.position.x, WAGON_BED_Y - 10.0, 3, 16), Color("6e4020"))
		draw_rect(Rect2(r.end.x - 3.0, WAGON_BED_Y - 10.0, 3, 16), Color("6e4020"))
	if _wheel != null:
		var fw := _wheel.get_height()
		var fr := 0
		if fe != null and fe.countdown_left() >= 0.0:
			fr = int(_lamp_t * 10.0) % maxi(1, int(_wheel.get_width() / fw))
		for wx in [r.position.x + 14.0, r.end.x - 14.0]:
			draw_texture_rect_region(_wheel, Rect2(Vector2(wx - fw * 0.5, FLOOR_Y - fw * 0.5 - 6.0).round(), Vector2(fw, fw)).grow(-6.0), Rect2(fw * fr, 0, fw, fw))


func _draw_sign(s: Dictionary, fe: FrontEnd) -> void:
	var r: Rect2 = s["rect"]
	var sw := float(s["swing"])
	var off := Vector2(0, -sw * 4.0) + Vector2(sin(sw * 12.0) * sw * 2.0, 0)
	var rr := Rect2((r.position + off).round(), r.size)
	# ropes up to the rafters, then the PixelLab plank stretched to the sign's width
	for rx in [rr.position.x + 8.0, rr.end.x - 9.0]:
		draw_line(Vector2(rx, 6), Vector2(rx, rr.position.y + 2.0), Color("4e3018"), 1.0)
		draw_line(Vector2(rx + 1.0, 6), Vector2(rx + 1.0, rr.position.y + 2.0), Color("c8b890"), 1.0)
	if not Art.draw_hslice(self, "sign_plank", rr):
		draw_rect(rr, Color("c8874a"))
	var title := ""
	var value := ""
	match s["id"]:
		&"mode":
			title = "MODE"
			value = RulesScreen._row_value("mode")
		&"rounds":
			title = "FIRST TO"
			value = str(int(Game.rules.get("rounds_to_win", 5)))
		&"farm":
			title = "FARM"
			value = RulesScreen._row_value("stage").replace("THE ", "").replace("RANDOM ROTATION", "RANDOM")
	TextDraw.centered(self, Art.font_small, rr.get_center().x, rr.position.y - 2.0, title, 8, Const.CREAM, Const.INK)
	TextDraw.centered(self, Art.font_small, rr.get_center().x, rr.position.y + 16.0, value, 8, Const.CREAM, Const.INK)
	if fe != null and fe.headbutt_hint(s["id"]):
		TextDraw.centered(self, Art.font_small, rr.get_center().x, rr.end.y + 10.0, "JUMP INTO IT", 8, Const.GOLD)


func _draw_chalkboard(fe: FrontEnd) -> void:
	var r := chalkboard
	var t := Art.pl("chalkboard")
	if t != null:
		draw_texture(t, r.position)
	else:
		draw_rect(r, Color("2e4a3a"))
	var cx := r.get_center().x
	TextDraw.centered(self, Art.font_small, cx, r.position.y + 13.0, "HOUSE", 8, Color("e8f0e0"), Color(0, 0, 0, 0))
	TextDraw.centered(self, Art.font_small, cx, r.position.y + 22.0, "RULES", 8, Color("e8f0e0"), Color(0, 0, 0, 0))
	var line := fe.board_line() if fe != null else ""
	TextDraw.centered(self, Art.font_small, cx, r.position.y + 31.0, line, 8, Color("f0e68c"), Color(0, 0, 0, 0))


func _draw_exit() -> void:
	var r := exit_door
	var t := Art.pl("side_door")
	if t != null:
		draw_texture(t, r.position)
	TextDraw.centered(self, Art.font_small, r.get_center().x, r.position.y - 3.0, "YARD", 8, Const.CREAM)
