extends Node2D
## Podium, awards and what-next menu.

const ITEMS := ["REMATCH", "CHANGE ANIMALS", "MAIN MENU"]
const AWARDS := [
	{"key": "kos", "title": "HEAVY HITTER", "desc": "most knockouts", "min": 1},
	{"key": "self_kos", "title": "GRAVITY'S FAVORITE", "desc": "walked off the most", "min": 1},
	{"key": "throws", "title": "QUARTERBACK", "desc": "most things thrown", "min": 2},
	{"key": "launched", "title": "SPACE PROGRAM", "desc": "launched the most", "min": 2},
	{"key": "dizzied", "title": "SEEING STARS", "desc": "dizzy the most", "min": 1},
	{"key": "catches", "title": "BUTTER HOOVES", "desc": "caught the most junk", "min": 1},
	{"key": "team_slaps", "title": "BEST FRIENDS", "desc": "most team slaps", "min": 1},
	{"key": "grabs", "title": "FORKLIFT", "desc": "picked up the most animals", "min": 1},
	{"key": "prop_hits", "title": "JUNK DEALER", "desc": "most prop hits", "min": 2},
]

var _order: Array[int] = []
var _sprites: Array[HattedSprite] = []
var _awards: Array[Dictionary] = []
var _t := 0.0
var _sel := 0
var _fx: FxLayer
var _confetti_t := 0.0


func _ready() -> void:
	Audio.music("music_results")
	Audio.sfx("jingle_match_win")
	Audio.sfx("applause", -2.0)
	_fx = FxLayer.new()
	add_child(_fx)
	var slots := Game.active_slots()
	_order = slots.duplicate()
	_order.sort_custom(func(a: int, b: int) -> bool:
		var wa := _wins(a)
		var wb := _wins(b)
		if wa != wb:
			return wa > wb
		var ka := int(Game.stats[a]["kos"]) - int(Game.stats[a]["falls"])
		var kb := int(Game.stats[b]["kos"]) - int(Game.stats[b]["falls"])
		return ka > kb)
	var podium := _podium_positions()
	for i in _order.size():
		var s := _order[i]
		var p: Dictionary = Game.players[s]
		var winner := _is_winner(s)
		var spr := HattedSprite.new()
		add_child(spr)
		spr.style(p["animal"], int(p["skin"]), Game.slot_color(s), str(p.get("hat", "")), &"dance" if winner else &"idle")
		spr.scale = Vector2(2, 2) if i == 0 else Vector2.ONE
		spr.position = podium[i]
		spr.z_index = 5
		_sprites.append(spr)
	_compute_awards()


func _wins(s: int) -> int:
	if Game.is_teams():
		return Game.team_wins[int(Game.players[s]["team"])]
	return Game.round_wins[s]


func _is_winner(s: int) -> bool:
	if Game.is_teams():
		return int(Game.players[s]["team"]) == Game.last_winner
	return s == Game.last_winner


func _podium_positions() -> Array[Vector2]:
	return [Vector2(240, 150), Vector2(150, 176), Vector2(330, 184), Vector2(400, 196)]


func _compute_awards() -> void:
	var slots := Game.active_slots()
	var used := {}
	for a in AWARDS:
		var best := -1
		var best_v := -1.0
		var tie := false
		for s in slots:
			var v := float(Game.stats[s].get(a["key"], 0))
			if v > best_v:
				best_v = v
				best = s
				tie = false
			elif v == best_v:
				tie = true
		if best >= 0 and best_v >= float(a["min"]) and not tie and not used.has(best):
			_awards.append({"slot": best, "title": a["title"], "desc": a["desc"], "value": int(best_v)})
			used[best] = true
		if _awards.size() >= 3:
			break


## Online: the host's cursor and clock for its mirrors.
func net_pack() -> Array:
	return [_sel, snappedf(_t, 0.01)]


func net_apply(a: Array, _b: Array, _k: float) -> void:
	_sel = int(a[0])
	_t = float(a[1])


func _process(delta: float) -> void:
	if Net.mirroring():
		for i in _sprites.size():
			if _is_winner(_order[i]):
				_sprites[i].position.y = _podium_positions()[i].y - absf(sin(_t * 5.0)) * 6.0
		queue_redraw()
		return
	_t += delta
	_confetti_t -= delta
	if _confetti_t <= 0.0 and _t < 6.0:
		_confetti_t = 0.5
		_fx.confetti(Vector2(randf_range(120, 360), -4), 12)
	# online, the host's own controllers run this menu (a friend can't send
	# the host to the main menu)
	if _t > 1.0:
		if Controls.menu_any_local(Controls.M.LEFT) or Controls.menu_any_local(Controls.M.UP):
			_sel = (_sel + ITEMS.size() - 1) % ITEMS.size()
			Audio.sfx("ui_move")
		if Controls.menu_any_local(Controls.M.RIGHT) or Controls.menu_any_local(Controls.M.DOWN):
			_sel = (_sel + 1) % ITEMS.size()
			Audio.sfx("ui_move")
		if Controls.menu_any_local(Controls.M.CONFIRM):
			Audio.sfx("ui_confirm")
			match _sel:
				0:
					Game.go(&"match")
				1:
					Game.go(&"lobby")
				2:
					Game.go(&"title")
	for i in _sprites.size():
		var s := _sprites[i]
		if _is_winner(_order[i]):
			s.position.y = _podium_positions()[i].y - absf(sin(_t * 5.0)) * 6.0
	queue_redraw()


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("f08a5a"), Color("ffd89a"))
	for i in 10:
		var a := _t * 0.2 + i * TAU / 10.0
		var p := Vector2(240, 150) + Vector2(cos(a), sin(a)) * 400.0
		var p2 := Vector2(240, 150) + Vector2(cos(a + 0.12), sin(a + 0.12)) * 400.0
		draw_colored_polygon(PackedVector2Array([Vector2(240, 150), p, p2]), Color(1, 1, 1, 0.12))
	var font := Art.font_small
	var title := "%s WINS!" % (Const.TEAM_NAMES[Game.last_winner] if Game.is_teams() else Game.slot_name(Game.last_winner))
	var col := Const.TEAM_COLORS[Game.last_winner] if Game.is_teams() else Game.slot_color(Game.last_winner)
	var pop := clampf(_t / 0.4, 0.0, 1.0)
	TextDraw.centered(self, Art.font_big, 240.0, 28.0, title, 24 if pop >= 1.0 else 16, col, Const.INK, 2)
	if not Game.is_teams() and Game.last_winner >= 0:
		var def := Animals.get_def(Game.players[Game.last_winner]["animal"])
		TextDraw.centered(self, font, 240.0, 40.0, "%s, %s, RULES THE FARM" % [def.display_name, def.tagline], 8, Const.INK, Color(1, 1, 1, 0.5))
	var heights := [36.0, 24.0, 16.0, 8.0]
	var pos := _podium_positions()
	for i in _order.size():
		var s := _order[i]
		var base := pos[i]
		var h: float = heights[i]
		var w := 64.0 if i == 0 else 48.0
		var r := Rect2(base.x - w * 0.5, base.y, w, h + 60.0)
		# PixelLab podium block; the lower steps a shade darker
		if not Art.draw_nine(self, "podium", r, Color.WHITE if i == 0 else Color(0.9, 0.9, 0.9)):
			draw_rect(r.grow(1.0), Const.INK)
			draw_rect(r, Color("c0392f") if i == 0 else Color("8e2820"))
			draw_rect(Rect2(r.position, Vector2(w, 3)), Color("f3e6c8"))
		TextDraw.centered(self, Art.font_big, base.x, base.y + 16.0, str(i + 1), 8, Const.GOLD)
		TextDraw.centered(self, font, base.x, base.y + 26.0, Game.slot_name(s), 8, Game.slot_color(s).lightened(0.3))
		var st: Dictionary = Game.stats[s]
		TextDraw.centered(self, font, base.x, base.y + 35.0, "%d KO  %d FALL" % [int(st["kos"]), int(st["falls"])], 8, Color(Const.CREAM, 0.85))
		# the perk cards this animal collected over the match
		var owned: Array = Game.perks[s]
		var per_row := 4
		for k in mini(owned.size(), 8):
			var ix := base.x - (mini(owned.size(), per_row) * 11.0) * 0.5 + (k % per_row) * 11.0
			PerkPicker.draw_small_icon(self, owned[k], Vector2(ix, base.y + 40.0 + int(k / per_row) * 11.0))
		if _is_winner(s):
			var cy := base.y - (80.0 if i == 0 else 40.0) - absf(sin(_t * 5.0)) * 6.0
			_crown(Vector2(base.x, cy))
	var ay := 60.0
	for k in _awards.size():
		var a: Dictionary = _awards[k]
		var ar := Rect2(6, ay + k * 26.0, 118, 22)
		if _t < 1.0 + k * 0.4:
			continue
		TextDraw.panel(self, ar, Color(Const.INK, 0.8), Game.slot_color(int(a["slot"])))
		TextDraw.draw(self, font, ar.position + Vector2(4, 9), a["title"], 8, Const.GOLD)
		TextDraw.draw(self, font, ar.position + Vector2(4, 19), "%s: %s" % [Game.slot_name(int(a["slot"])), a["desc"]], 8, Color(Const.CREAM, 0.85))
	var bx := 90.0
	for i in ITEMS.size():
		var sel := i == _sel
		var w := 96.0
		var br := Rect2(bx + i * (w + 8.0), 246, w, 16)
		# PixelLab plaques, the barn lobby's: red when picked, plain wood when not
		if not Art.draw_hslice(self, "plaque_red" if sel else "plaque_wood", Rect2(br.position.x, br.position.y + 1.0, w, 14.0)):
			draw_rect(br.grow(1.0), Const.INK)
			draw_rect(br, Color("c0392f") if sel else Color(Const.INK, 0.7))
		# dark lettering on the plain wood plaque reads better than faded cream
		TextDraw.centered(self, font, br.get_center().x, br.position.y + 12.0, ITEMS[i], 8, Color.WHITE if sel else Const.INK, Const.INK if sel else Color(0, 0, 0, 0))


func _crown(c: Vector2) -> void:
	var tex := Art.pl("crown")
	if tex != null:
		draw_texture(tex, (c - tex.get_size() * 0.5).round())
		return
	var pts := PackedVector2Array([c + Vector2(-8, 4), c + Vector2(-8, -4), c + Vector2(-4, 0), c + Vector2(0, -6), c + Vector2(4, 0), c + Vector2(8, -4), c + Vector2(8, 4)])
	var outline := PackedVector2Array()
	for p in pts:
		outline.append(p)
	draw_colored_polygon(pts, Const.GOLD)
	outline.append(pts[0])
	draw_polyline(outline, Const.INK, 1.0)
	draw_rect(Rect2(c + Vector2(-1, -1), Vector2(2, 2)), Color("e8413c"))
