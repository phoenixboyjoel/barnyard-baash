class_name MatchHud
extends CanvasLayer
## Player cards, countdown, banners, off-screen bubbles and the between-round
## scoreboard, all drawn by hand so every pixel lines up.

## the prize ribbon's own red, for banners with no colour of their own
const RIBBON_RED := Color("b22c29")

var m: Match
var _c: Control
var _banner := ""
var _banner_sub := ""
var _banner_col := Const.CREAM
var _banner_t := -1.0
var _banner_len := 1.6
var _count := -1
var _count_t := 0.0
var _time := 0.0
var _elim: Dictionary = {}
var _board_t := -1.0
var _icons: Dictionary = {}


func setup(p_m: Match) -> void:
	m = p_m
	layer = 20
	_c = Control.new()
	_c.set_anchors_preset(Control.PRESET_FULL_RECT)
	_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_c.draw.connect(_draw_hud)
	add_child(_c)


## Round intro, Duck Game style: the farm, then the party mode (when it
## changes), then this round's rule or CLASSIC ROUND, one quick card each.
func on_round_start() -> void:
	if not Net.cos("H", &"on_round_start", []):
		return
	_elim.clear()
	_board_t = -1.0
	_count = -1
	_queue.clear()
	_queue_t = 0.0
	var title := "ROUND %d" % Game.round_number
	banner(title, m.stage.display_name + "  -  " + m.stage.subtitle, Const.CREAM, 1.0)
	var at := 1.0
	if m.mode.id != &"brawl" and (Game.round_number == 1 or str(Game.rules.get("mode", "")) == "party"):
		_queue.append([at, m.mode.display_name, m.mode.description, Const.GOLD, 1.1, ""])
		at += 1.1
	if m.shuffled:
		_queue.append([at, "ANIMAL SHUFFLE!", "Everybody is somebody new.", Color("7ad7ff"), 1.1, "shuffle"])
		Events.mode_event.emit(&"animal_shuffle", {})
		at += 1.1
	if not m.modifier.is_empty():
		_queue.append([at, str(m.modifier["name"]), str(m.modifier["desc"]), Color("ff8ad8"), 1.5, "modifier_reveal"])
		Events.modifier_announced.emit(m.modifier["id"])
	elif m.modifier_level() > 0:
		_queue.append([at, "CLASSIC ROUND", "No tricks. Just BAASH.", Color("8fe07a"), 1.1, "classic_round"])


var _queue: Array = []
var _queue_t := 0.0


func banner(text: String, sub: String, col: Color, length: float = 1.8) -> void:
	if not Net.cos("H", &"banner", [text, sub, col, length]):
		return
	_banner = text
	_banner_sub = sub
	_banner_col = col
	_banner_t = 0.0
	_banner_len = length


func countdown(n: int) -> void:
	if not Net.cos("H", &"countdown", [n]):
		return
	_count = n
	_count_t = 0.0


func eliminated(slot: int) -> void:
	if not Net.cos("H", &"eliminated", [slot]):
		return
	_elim[slot] = true


func round_over() -> void:
	if not Net.cos("H", &"round_over", []):
		return
	if m.is_draw:
		banner("DRAW!", "Nobody wins. Everybody loses.", Const.CREAM, 2.4)
	elif Game.is_teams():
		banner("%s WINS!" % Const.TEAM_NAMES[m.round_winner_team], "Round %d" % Game.round_number, Const.TEAM_COLORS[m.round_winner_team], 2.4)
	else:
		var f := m.fighter_for_slot(m.round_winner)
		var who := Game.slot_name(m.round_winner)
		banner("%s WINS!" % who, "%s takes the round" % (f.def.display_name if f else ""), Game.slot_color(m.round_winner), 2.4)


## Tip for the downtime between rounds; the perk picker shows it too.
var tip := ""


func scoreboard() -> void:
	if not Net.cos("H", &"scoreboard", []):
		return
	_board_t = 0.0
	_banner_t = -1.0


func _icon(slot: int) -> Texture2D:
	var p: Dictionary = Game.players[slot]
	var key := "%s|%d|%d" % [p["animal"], int(p["skin"]), slot]
	if not _icons.has(key):
		_icons[key] = Art.animal_icon(p["animal"], int(p["skin"]), &"idle", Game.slot_color(slot))
	return _icons[key]


func _process(delta: float) -> void:
	var real := delta if Engine.time_scale > 0.0 else 1.0 / 60.0
	if Engine.time_scale > 0.0:
		real = delta / Engine.time_scale
	_time += real
	if not _queue.is_empty():
		_queue_t += real
		var q: Array = _queue[0]
		if _queue_t >= float(q[0]):
			_queue.pop_front()
			banner(str(q[1]), str(q[2]), q[3], float(q[4]))
			if str(q[5]) != "":
				Audio.sfx(str(q[5]), -3.0)
	if _banner_t >= 0.0:
		_banner_t += real
		if _banner_t > _banner_len:
			_banner_t = -1.0
	if _count >= 0 or _count == 0:
		_count_t += real
		if _count_t > 0.9:
			_count = -1
	if _board_t >= 0.0:
		_board_t += real
	_c.queue_redraw()


func _draw_hud() -> void:
	if Game.demo and int(_time * 1.5) % 2 == 0:
		TextDraw.centered(_c, Art.font_big, 240.0, 40.0, "DEMO - PRESS ANY BUTTON", 8, Const.GOLD)
	if m.mode != null and m.phase == Match.Phase.FIGHT:
		m.mode.draw_hud(_c)
	_draw_cards()
	_draw_offscreen()
	_draw_timer()
	if _board_t >= 0.0:
		_draw_board()
	if _banner_t >= 0.0:
		_draw_banner()
	if _count >= 0:
		_draw_count()


func _draw_cards() -> void:
	var slots := Game.active_slots()
	var n := slots.size()
	if n == 0:
		return
	var w := 92.0
	var gap := 6.0
	var total := n * w + (n - 1) * gap
	var x0 := (Const.VIEW.x - total) * 0.5
	var font := Art.font_small
	for i in n:
		var s := slots[i]
		var f := m.fighter_for_slot(s)
		var col := Game.slot_color(s)
		var r := Rect2(x0 + i * (w + gap), Const.VIEW.y - 18.0, w, 16.0)
		var dead: bool = _elim.has(s)
		TextDraw.panel(_c, r, Color(Const.INK, 0.6) if not dead else Color(0.1, 0.08, 0.12, 0.4), Const.INK)
		_c.draw_rect(Rect2(r.position, Vector2(3, r.size.y)), col)
		var ic := _icon(s)
		if ic != null and f != null:
			# crop around each animal's own head (tall animals like the goose used to lose
			# the top of the head to a fixed crop measured up from the feet)
			var cell := Art.sheet_cell(f.def.id)
			var crop := Art.head_box(f.def.id, Vector2(26, 21)).intersection(Rect2(Vector2.ZERO, cell))
			_c.draw_texture_rect_region(ic, Rect2(r.position + Vector2(4, r.size.y - 1.0 - crop.size.y), crop.size), crop, Color(1, 1, 1, 0.35) if dead else Color.WHITE)
		var name := Game.slot_name(s)
		TextDraw.draw(_c, font, r.position + Vector2(33, 8), name, 8, col.lightened(0.2), Const.INK)
		var owned: Array = Game.perks[s]
		for k in mini(owned.size(), 5):
			PerkPicker.draw_small_icon(_c, owned[k], Vector2(r.position.x + 33.0 + k * 11.0, r.position.y - 12.0))
		if owned.size() > 5:
			TextDraw.draw(_c, font, Vector2(r.position.x + 33.0 + 5 * 11.0, r.position.y - 4.0), "+%d" % (owned.size() - 5), 8, Const.CREAM, Const.INK)
		if f != null:
			var sx := r.position.x + 33.0
			if m.mode.uses_stocks():
				for k in mini(maxi(0, f.stocks), 8):
					_heart(Vector2(sx + k * 7.0, r.position.y + 10.0), col)
			else:
				TextDraw.draw(_c, font, Vector2(sx, r.position.y + 16.0), m.mode.card_value(s), 8, Const.GOLD, Const.INK)
				var prog := m.mode.card_progress(s)
				if prog >= 0.0:
					_c.draw_rect(Rect2(r.position.x + 4.0, r.end.y - 3.0, (r.size.x - 8.0), 2.0), Color(1, 1, 1, 0.12))
					_c.draw_rect(Rect2(r.position.x + 4.0, r.end.y - 3.0, (r.size.x - 8.0) * prog, 2.0), Const.GOLD)
			var wins := Game.round_wins[s]
			for k in wins:
				_star(Vector2(r.end.x - 6.0 - k * 6.0, r.position.y + 3.0), Const.GOLD)
			if f.rattle > 0.0 and not dead:
				var pct := f.rattle / Fighter.RATTLE_MAX
				var bw := 26.0
				var bx := r.end.x - bw - 4.0
				var by := r.position.y + 12.0
				_c.draw_rect(Rect2(bx - 1, by - 1, bw + 2, 4), Const.INK)
				var rc := Color("9fe8ff") if f.st == Fighter.St.DIZZY else Color("ffcc33").lerp(Color("ff4d3a"), pct)
				_c.draw_rect(Rect2(bx, by, bw * pct, 2), rc)
		if dead:
			TextDraw.draw(_c, font, r.position + Vector2(60, 15), "OUT", 8, Color("ff6a4d"), Const.INK)


func _heart(p: Vector2, col: Color) -> void:
	var pts := [Vector2(0, 0), Vector2(1, 0), Vector2(3, 0), Vector2(4, 0)]
	_c.draw_rect(Rect2(p + Vector2(-1, -1), Vector2(7, 5)), Const.INK)
	_c.draw_rect(Rect2(p, Vector2(2, 2)), col)
	_c.draw_rect(Rect2(p + Vector2(3, 0), Vector2(2, 2)), col)
	_c.draw_rect(Rect2(p + Vector2(0, 1), Vector2(5, 2)), col)
	_c.draw_rect(Rect2(p + Vector2(1, 3), Vector2(3, 1)), col)
	_c.draw_rect(Rect2(p + Vector2(1, 0), Vector2(1, 1)), Color(1, 1, 1, 0.6))
	pts.clear()


func _star(p: Vector2, col: Color) -> void:
	_c.draw_rect(Rect2(p + Vector2(-1, -2), Vector2(3, 5)), Const.INK)
	_c.draw_rect(Rect2(p + Vector2(-2, -1), Vector2(5, 3)), Const.INK)
	_c.draw_rect(Rect2(p + Vector2(0, -1), Vector2(1, 3)), col)
	_c.draw_rect(Rect2(p + Vector2(-1, 0), Vector2(3, 1)), col)


func _draw_offscreen() -> void:
	for f in m.fighters:
		if f.st == Fighter.St.KO or f.eliminated:
			continue
		var p := m.world_to_screen(f.center())
		var margin := 6.0
		if p.x >= 0 and p.x <= Const.VIEW.x and p.y >= 0 and p.y <= Const.VIEW.y:
			continue
		var cp := Vector2(clampf(p.x, 10.0, Const.VIEW.x - 10.0), clampf(p.y, 10.0, Const.VIEW.y - 30.0))
		var dist := (p - cp).length()
		var rad := clampf(9.0 - dist * 0.02, 5.0, 9.0)
		_c.draw_circle(cp, rad + 1.0, Const.INK)
		_c.draw_circle(cp, rad, f.color)
		var dir := (p - cp).normalized()
		var tip := cp + dir * (rad + 4.0)
		var perp := Vector2(-dir.y, dir.x)
		_c.draw_colored_polygon(PackedVector2Array([tip, cp + dir * rad + perp * 3.0, cp + dir * rad - perp * 3.0]), f.color)
		TextDraw.centered(_c, Art.font_small, cp.x, cp.y + 3.0, str(f.slot + 1), 8, Const.CREAM, Const.INK)
		margin = 0.0


func _draw_timer() -> void:
	var limit := int(Game.rules.get("time_limit", 90))
	if limit <= 0 or m.phase != Match.Phase.FIGHT:
		return
	if m.sudden:
		if int(_time * 4.0) % 2 == 0:
			TextDraw.centered(_c, Art.font_big, Const.VIEW.x * 0.5, 12.0, "SUDDEN DEATH", 8, Color("ff5a3a"))
		return
	var left := maxf(0.0, limit - m.round_time)
	var txt := "%d" % ceili(left)
	var col := Const.CREAM if left > 10.0 else (Color("ff5a3a") if int(_time * 4.0) % 2 == 0 else Const.CREAM)
	TextDraw.centered(_c, Art.font_big, Const.VIEW.x * 0.5, 12.0, txt, 8, col)


func _draw_banner() -> void:
	var t := _banner_t
	var pop := clampf(t / 0.15, 0.0, 1.0)
	var out := clampf((_banner_len - t) / 0.2, 0.0, 1.0)
	var a := minf(pop, out)
	var y := 108.0 + (1.0 - pop) * -10.0
	if _draw_ribbon(y, a):
		return
	var bw := Const.VIEW.x
	_c.draw_rect(Rect2(0, y - 18.0, bw, 30.0 if _banner_sub != "" else 22.0), Color(Const.INK, 0.72 * a))
	_c.draw_rect(Rect2(0, y - 18.0, bw, 1.0), Color(_banner_col, 0.9 * a))
	_c.draw_rect(Rect2(0, y + (11.0 if _banner_sub != "" else 3.0), bw, 1.0), Color(_banner_col, 0.9 * a))
	var size := 16
	TextDraw.centered(_c, Art.font_big, Const.VIEW.x * 0.5, y, _banner, size, Color(_banner_col, a), Color(Const.INK, a), 1)
	if _banner_sub != "":
		TextDraw.centered(_c, Art.font_small, Const.VIEW.x * 0.5, y + 9.0, _banner_sub, 8, Color(Const.CREAM, a), Color(Const.INK, a))


## The banner on a PixelLab prize ribbon (assets/art/pixellab/ribbon.png, made
## grey at import) tinted with the banner's colour. Plain cream banners get the
## ribbon's own red. Returns false when the sprite is missing.
func _draw_ribbon(y: float, a: float) -> bool:
	var face := Art.tint_face("ribbon")
	if face <= 0.0:
		return false
	var tint := _banner_col
	if tint.s < 0.25:
		tint = RIBBON_RED / face
	# the title (19 px tall above its baseline, outline included) sits inside
	# the ribbon; the subtitle hangs under it on a dark tag
	var w := maxf(140.0, roundf(TextDraw.width(Art.font_big, _banner, 16)) + 48.0)
	var r := Rect2(roundf((Const.VIEW.x - w) * 0.5), roundf(y) - 23.0, w, 30.0)
	if not Art.draw_nine(_c, "ribbon", r, Color(tint, a)):
		return false
	var dark_text := (tint * face).get_luminance() > 0.6
	var ink := Color(Const.INK, a)
	TextDraw.centered(_c, Art.font_big, Const.VIEW.x * 0.5, y, _banner, 16, ink if dark_text else Color(Const.CREAM, a), Color(0, 0, 0, 0) if dark_text else ink, 1)
	if _banner_sub != "":
		var sw := TextDraw.width(Art.font_small, _banner_sub, 8) + 10.0
		_c.draw_rect(Rect2(roundf((Const.VIEW.x - sw) * 0.5), roundf(y) + 8.0, roundf(sw), 11.0), Color(Const.INK, 0.72 * a))
		TextDraw.centered(_c, Art.font_small, Const.VIEW.x * 0.5, y + 16.0, _banner_sub, 8, Color(Const.CREAM, a), ink)
	return true


func _draw_count() -> void:
	var t := _count_t
	var s := 32 if _count > 0 else 24
	var txt := str(_count) if _count > 0 else "BAASH!"
	var col := Const.CREAM if _count > 0 else Const.GOLD
	var a := clampf((0.9 - t) / 0.3, 0.0, 1.0)
	# below the round/modifier card so its description stays readable
	var y := 176.0 - clampf(t / 0.1, 0.0, 1.0) * 8.0
	TextDraw.centered(_c, Art.font_big, Const.VIEW.x * 0.5, y, txt, s, Color(col, a), Color(Const.INK, a), 2)


static func draw_tip(c: CanvasItem, text: String, y: float) -> void:
	if text == "":
		return
	var full := "TIP: " + text
	var w := TextDraw.width(Art.font_small, full, 8) + 12.0
	c.draw_rect(Rect2(240.0 - w * 0.5, y - 10.0, w, 13.0), Color(Const.INK, 0.8))
	TextDraw.centered(c, Art.font_small, 240.0, y, full, 8, Color("9fe8ff"))


func _draw_board() -> void:
	var slots := Game.active_slots()
	var need := int(Game.rules.get("rounds_to_win", 3))
	var h := 26.0 + slots.size() * 22.0
	var r := Rect2(120, 135 - h * 0.5, 240, h)
	TextDraw.panel(_c, r, Color(Const.INK, 0.85), Const.CREAM)
	draw_tip(_c, tip, r.end.y + 16.0)
	TextDraw.centered(_c, Art.font_big, 240.0, r.position.y + 13.0, "FIRST TO %d" % need, 8, Const.GOLD)
	for i in slots.size():
		var s := slots[i]
		var y := r.position.y + 22.0 + i * 22.0
		var col := Game.slot_color(s)
		var ic := _icon(s)
		var p: Dictionary = Game.players[s]
		if ic != null:
			var org := Art.sheet_origin(p["animal"])
			var crop := Rect2(org.x - 14.0, org.y - 20.0, 28.0, 20.0)
			_c.draw_texture_rect_region(ic, Rect2(r.position.x + 6.0, y, 28.0, 20.0), crop)
		TextDraw.draw(_c, Art.font_small, Vector2(r.position.x + 38.0, y + 13.0), Game.slot_name(s), 8, col.lightened(0.2))
		var wins := Game.team_wins[int(p["team"])] if Game.is_teams() else Game.round_wins[s]
		for k in need:
			var sp := Vector2(r.position.x + 90.0 + k * 16.0, y + 9.0)
			_c.draw_rect(Rect2(sp - Vector2(6, 6), Vector2(12, 12)), Const.INK)
			_c.draw_rect(Rect2(sp - Vector2(5, 5), Vector2(10, 10)), Color(1, 1, 1, 0.08))
			if k < wins:
				var fresh: bool = (k == wins - 1) and s == m.round_winner or (Game.is_teams() and k == wins - 1 and int(p["team"]) == m.round_winner_team)
				var sc := 1.0
				if fresh:
					sc = clampf(_board_t / 0.35, 0.0, 1.0)
					sc = 1.0 + (1.0 - sc) * 1.5 if sc > 0.0 else 0.0
				if sc > 0.0:
					var sz := 8.0 * sc
					_c.draw_rect(Rect2(sp - Vector2(sz, sz) * 0.5, Vector2(sz, sz)), Const.GOLD)
					_c.draw_rect(Rect2(sp - Vector2(sz, sz) * 0.5, Vector2(sz, 1)), Color(1, 1, 1, 0.6))
