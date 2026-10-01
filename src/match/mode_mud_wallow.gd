class_name ModeMudWallow
extends ModeRules
## King of the hill with a mud puddle. Stand in the mud alone to score a point
## a second; anyone else in it stops the clock. Every few seconds the puddle
## slurps away to a new spot. Pigs wallow faster. Nobody is ever out.

const TARGET := 12.0
const MOVE_EVERY := 10.0
const WARN := 2.2
const W := 60.0
const PIG_RATE := 1.25
const MUD := Color("5a3a22")
const MUD_MID := Color("7a5230")
const MUD_TOP := Color("8f6538")
const MUD_SHINE := Color("b88a55")
const NET_TAG := 3

var points: Array[float] = [0.0, 0.0, 0.0, 0.0]
var zone := Rect2()
var next_zone := Rect2()
var scorers: Array[Fighter] = []
var contested := false
var _move_t := 0.0
var _t := 0.0
var _splash_t := 0.0
var _contest_t := 0.0
var _last_whole: Array[int] = [0, 0, 0, 0]
var _bubbles: Array[Dictionary] = []
var _node: Node2D
var _stat := {"contested": 0.0, "scored": 0.0, "empty": 0.0}


func _init() -> void:
	id = &"mud_wallow"
	display_name = "MUD WALLOW"
	description = "Stand in the mud alone to score. The puddle moves! First to 12."


func uses_stocks() -> bool:
	return false


func stocks_for_round() -> int:
	return 99


## Bouncy Castle turns every floor into a trampoline: nobody could sit still.
func allow_modifier(mod: Dictionary) -> bool:
	return not mod.get("bouncy", false)


func respawn_delay() -> float:
	return 1.2


func round_start() -> void:
	points = [0.0, 0.0, 0.0, 0.0]
	_last_whole = [0, 0, 0, 0]
	scorers.clear()
	contested = false
	_move_t = 0.0
	_t = 0.0
	_bubbles.clear()
	_stat = {"contested": 0.0, "scored": 0.0, "empty": 0.0}
	next_zone = Rect2()
	zone = _pick_zone(Rect2())
	_make_node()


## The puddle's own world node: above the stage tiles, below the animals.
func _make_node() -> void:
	_node = Node2D.new()
	_node.draw.connect(_draw_world)
	m.world.add_child(_node)
	m.world.move_child(_node, m.stage.get_index() + 1)


## A flat stretch of ground wide enough for the puddle, away from the last one,
## never on a trampoline.
func _pick_zone(avoid: Rect2) -> Rect2:
	var cands: Array[Rect2] = []
	var widest := Rect2()
	for n in m.stage.nav:
		var r: Rect2 = n["rect"]
		if r.size.x > widest.size.x:
			widest = r
		if r.size.x >= W + 6.0 and r.position.y > 60.0 and r.position.y < 240.0:
			cands.append(r)
	if cands.is_empty():
		cands.append(widest)
	var best := Rect2()
	var best_d := -1.0
	var any := Rect2()
	for attempt in 24:
		var base := cands[m.rng.randi() % cands.size()]
		var lo := base.position.x + W * 0.5
		var cx := m.rng.randf_range(lo, maxf(lo, base.end.x - W * 0.5))
		var z := Rect2(cx - W * 0.5, base.position.y - 3.0, W, 4.0)
		if any.size.x <= 0.0:
			any = z
		var clear := true
		for bn in m.stage.bounces:
			if (bn["rect"] as Rect2).grow(4.0).intersects(z):
				clear = false
				break
		# nothing solid sitting on the spot (the hay bales on the wagon bed)
		var above := Rect2(z.position.x, z.position.y - 22.0, W, 21.0)
		for bl in m.stage.blocks:
			if not bl["one_way"] and (bl["rect"] as Rect2).intersects(above):
				clear = false
				break
		if not clear:
			continue
		if avoid.size.x <= 0.0:
			return z
		var d := z.get_center().distance_to(avoid.get_center())
		if d > 110.0:
			return z
		if d > best_d:
			best_d = d
			best = z
	return best if best.size.x > 0.0 else any


func _on_zone(f: Fighter) -> bool:
	return f.is_alive() and f.st != Fighter.St.SPAWN and f.is_on_floor() \
		and zone.grow_individual(2.0, 10.0, 2.0, 3.0).has_point(f.global_position)


func tick(delta: float) -> void:
	_t += delta
	_tick_bubbles(delta)
	if _node != null and is_instance_valid(_node):
		_node.queue_redraw()
	if m.phase != Match.Phase.FIGHT:
		return
	_move_t += delta
	if _move_t >= MOVE_EVERY - WARN and next_zone.size.x <= 0.0:
		next_zone = _pick_zone(zone)
		Audio.sfx("bubbles", -4.0)
		Events.mode_event.emit(&"mud_moving", {})
	if _move_t >= MOVE_EVERY:
		_move_t = 0.0
		m.fx.splash(zone.get_center(), MUD_MID, 12)
		zone = next_zone
		next_zone = Rect2()
		m.fx.splash(zone.get_center() + Vector2(0, -2), MUD_MID, 18)
		Audio.sfx("mud_squelch", -2.0)
	scorers.clear()
	var teams := {}
	for f in m.fighters:
		if _on_zone(f):
			scorers.append(f)
			teams[f.team if Game.is_teams() else f.slot] = true
	var was_contested := contested
	contested = teams.size() > 1
	_stat["contested" if contested else ("empty" if scorers.is_empty() else "scored")] += delta
	_splash_t -= delta
	if not scorers.is_empty() and _splash_t <= 0.0:
		_splash_t = 0.3
		for f in scorers:
			if absf(f.velocity.x) > 20.0:
				m.fx.splash(f.global_position, MUD_MID, 3)
	_contest_t -= delta
	if contested:
		# only when a contest starts, so it doesn't pile onto the impact words
		if not was_contested and _contest_t <= 0.0:
			_contest_t = 2.5
			m.fx.text_pop(zone.get_center() + Vector2(0, -34), "CONTESTED!", Const.CREAM)
		return
	for f in scorers:
		var rate := PIG_RATE if f.def.id == &"pig" else 1.0
		points[f.slot] += delta * rate / float(scorers.size())
		var whole := int(points[f.slot])
		if whole != _last_whole[f.slot]:
			_last_whole[f.slot] = whole
			Audio.sfx("point_tick", -8.0)
			if whole % 5 == 0:
				m.fx.sparkle(f.center() + Vector2(0, -18), Const.GOLD)
			if int(TARGET) - whole == 5:
				Events.mode_event.emit(&"mud_close", {"slot": f.slot})


func _tick_bubbles(delta: float) -> void:
	if zone.size.x <= 0.0:
		return
	if m.rng.randf() < delta * 3.0:
		_bubbles.append({"x": m.rng.randf_range(6.0, W - 6.0), "t": 0.0, "life": m.rng.randf_range(0.5, 0.9)})
	for b in _bubbles:
		b["t"] = float(b["t"]) + delta
	_bubbles = _bubbles.filter(func(b: Dictionary) -> bool: return float(b["t"]) < float(b["life"]))


func on_ko(_f: Fighter, _killer: int) -> bool:
	return false


func _team_points(t: int) -> float:
	var s := 0.0
	for f in m.fighters:
		if f.team == t:
			s += points[f.slot]
	return s


func check_end() -> Dictionary:
	if Game.is_teams():
		for t in 2:
			if _team_points(t) >= TARGET:
				for f in m.fighters:
					if f.team == t:
						return {"winner": f.slot, "team": t, "draw": false}
		return {}
	for f in m.fighters:
		if points[f.slot] >= TARGET:
			_log_end("target")
			return {"winner": f.slot, "team": f.team, "draw": false}
	return {}


func _log_end(why: String) -> void:
	if Game.autotest.has("autotest"):
		m.event_log.append("MUD round=%d %s pts=%s scored=%.1f contested=%.1f empty=%.1f" % [Game.round_number, why, str(points.map(func(p: float) -> int: return int(p))), _stat["scored"], _stat["contested"], _stat["empty"]])


func on_time_up() -> void:
	_log_end("time")
	var best := -1
	var best_v := -1.0
	var tie := false
	for f in m.fighters:
		var v := _team_points(f.team) if Game.is_teams() else points[f.slot]
		if v > best_v + 0.001:
			best_v = v
			best = f.slot
			tie = false
		elif absf(v - best_v) <= 0.001 and (not Game.is_teams() or m.fighter_for_slot(best).team != f.team):
			tie = true
	if best < 0 or tie or best_v <= 0.0:
		m.force_round_end({"draw": true})
	else:
		m.force_round_end({"winner": best, "team": m.fighter_for_slot(best).team, "draw": false})


func card_value(slot: int) -> String:
	return str(int(points[slot]))


func card_progress(slot: int) -> float:
	return clampf(points[slot] / TARGET, 0.0, 1.0)


func cleanup() -> void:
	scorers.clear()


# ------------------------------------------------------------------ drawing

func _draw_world() -> void:
	if zone.size.x <= 0.0:
		return
	if next_zone.size.x > 0.0:
		_draw_next(next_zone)
	var leaving := next_zone.size.x > 0.0
	var pulse := 0.5 + 0.5 * sin(_t * 5.0)
	# a faint column so the puddle reads from across the screen
	var col := Color(0.75, 0.5, 0.25, 0.07 + 0.06 * pulse)
	if contested:
		col = Color(1.0, 1.0, 1.0, 0.1 + 0.1 * absf(sin(_t * 9.0)))
	elif not scorers.is_empty():
		col = Color(Game.slot_color(scorers[0].slot), 0.12 + 0.08 * pulse)
	_node.draw_rect(Rect2(zone.position.x + 4.0, zone.position.y - 56.0, W - 8.0, 56.0), col)
	var alpha := 1.0
	if leaving:
		alpha = 0.55 + 0.45 * absf(sin(_t * 12.0))
	_draw_puddle(zone, alpha)
	var cx := zone.get_center().x
	var top := zone.position.y - 64.0
	if contested:
		return
	if not scorers.is_empty():
		var s := scorers[0].slot
		TextDraw.centered(_node, Art.font_small, cx, top, "%d" % int(points[s]), 8, Game.slot_color(s))
	elif _move_t < 1.2 and m.phase == Match.Phase.FIGHT:
		# fresh puddle: a bouncing arrow
		var by := top + 4.0 + sin(_t * 10.0) * 3.0
		var tri := PackedVector2Array([Vector2(cx - 5, by), Vector2(cx + 5, by), Vector2(cx, by + 6)])
		_node.draw_colored_polygon(tri, Const.GOLD)


## Rows of the mud mound as (y offset from the ground surface, inset per side).
const ROWS := [[-4, 9], [-3, 5], [-2, 2], [-1, 0], [0, -1], [1, -1], [2, 0]]


func _draw_puddle(z: Rect2, alpha: float) -> void:
	var x := z.position.x
	var s := z.position.y + 3.0
	var ink := Color(Const.INK, alpha)
	# outline first, one pixel out from every row
	for i in ROWS.size():
		var dy := float(ROWS[i][0])
		var ins := float(ROWS[i][1])
		_node.draw_rect(Rect2(x + ins - 1.0, s + dy, W - ins * 2.0 + 2.0, 1.0), ink)
	_node.draw_rect(Rect2(x + 9.0, s - 5.0, W - 18.0, 1.0), ink)
	for i in ROWS.size():
		var dy := float(ROWS[i][0])
		var ins := float(ROWS[i][1])
		var c := MUD_TOP if dy <= -3.0 else (MUD_MID if dy <= -1.0 else MUD)
		_node.draw_rect(Rect2(x + ins, s + dy, W - ins * 2.0, 1.0), Color(c, alpha))
	for i in 3:
		var hx := x + 12.0 + i * 15.0 + roundf(sin(_t * 1.7 + i * 2.1) * 2.0)
		_node.draw_rect(Rect2(hx, s - 3.0, 4.0 - i % 2, 1.0), Color(MUD_SHINE, alpha))
	for b in _bubbles:
		var k := float(b["t"]) / float(b["life"])
		var bx := x + float(b["x"])
		if k < 0.8:
			var r := roundf(1.0 + k * 1.8)
			_node.draw_rect(Rect2(bx - r - 1.0, s - 4.0 - r * 2.0 - 1.0, r * 2.0 + 2.0, r * 2.0 + 1.0), ink)
			_node.draw_rect(Rect2(bx - r, s - 4.0 - r * 2.0, r * 2.0, r * 2.0), Color(MUD_TOP, alpha))
			_node.draw_rect(Rect2(bx - r, s - 4.0 - r * 2.0, 1.0, 1.0), Color(MUD_SHINE, alpha))
		else:
			_node.draw_rect(Rect2(bx - 3.0, s - 7.0, 1.0, 1.0), Color(MUD_SHINE, alpha))
			_node.draw_rect(Rect2(bx + 2.0, s - 7.0, 1.0, 1.0), Color(MUD_SHINE, alpha))


## The spot the puddle is about to move to: a dashed outline and a countdown.
func _draw_next(z: Rect2) -> void:
	var left := MOVE_EVERY - _move_t
	var s := z.position.y + 3.0
	var on := int(_t * 8.0) % 2 == 0
	for i in int(W / 6.0):
		if (i % 2 == 0) == on:
			_node.draw_rect(Rect2(z.position.x + i * 6.0, s - 3.0, 4.0, 1.0), Color(MUD_SHINE, 0.9))
	TextDraw.centered(_node, Art.font_small, z.get_center().x, z.position.y - 14.0, "%d" % ceili(left), 8, MUD_SHINE)


# ------------------------------------------------------------------ online mirror

## Online: tag, flags (puddle 1, next spot 2, contested 4, first scorer + 1 in
## bits 4-7), the puddle and next spot (1/16 px), the move clock, points x4 in
## hundredths and the bubbles: 17-31 bytes. The puddle's pulse clock is the
## round clock, which the match already mirrors.
func net_pack() -> Array:
	var b := _net_buf(NET_TAG)
	var flags := 0
	if zone.size.x > 0.0:
		flags |= 1
	if next_zone.size.x > 0.0:
		flags |= 2
	if contested:
		flags |= 4
	if not scorers.is_empty() and is_instance_valid(scorers[0]):
		flags |= (scorers[0].slot + 1) << 4
	b.put_u8(flags)
	if zone.size.x > 0.0:
		Happenings.net_put_px(b, zone.position.x)
		Happenings.net_put_px(b, zone.position.y)
	if next_zone.size.x > 0.0:
		Happenings.net_put_px(b, next_zone.position.x)
		Happenings.net_put_px(b, next_zone.position.y)
	b.put_half(_move_t)
	_put_points(b, points)
	b.put_u8(_bubbles.size())
	for bb in _bubbles:
		b.put_u8(clampi(int(float(bb["x"]) * 4.0), 0, 255))
		b.put_u8(clampi(int(float(bb["t"]) / float(bb["life"]) * 255.0), 0, 255))
	return [b.data_array]


func net_apply(a: Array) -> void:
	var r := _net_reader(a, NET_TAG)
	if r == null:
		return
	var flags := r.get_u8()
	zone = Rect2()
	next_zone = Rect2()
	if flags & 1:
		var zx := Happenings.net_get_px(r)
		var zy := Happenings.net_get_px(r)
		zone = Rect2(zx, zy, W, 4.0)
	if flags & 2:
		var nx := Happenings.net_get_px(r)
		var ny := Happenings.net_get_px(r)
		next_zone = Rect2(nx, ny, W, 4.0)
	contested = flags & 4 != 0
	scorers.clear()
	var first := (flags >> 4) - 1
	if first >= 0:
		var f := m.fighter_for_slot(first)
		if f != null:
			scorers.append(f)
	_move_t = r.get_half()
	_get_points(r, points)
	_bubbles.clear()
	for i in r.get_u8():
		var bx := r.get_u8() / 4.0
		_bubbles.append({"x": bx, "t": r.get_u8() / 255.0, "life": 1.0})
	_t = m.round_time
	# round_start never runs on a client, and each new round clears the world
	if _node == null or not is_instance_valid(_node) or _node.is_queued_for_deletion():
		if m.stage == null or not is_instance_valid(m.stage):
			return
		_make_node()
	_node.queue_redraw()
