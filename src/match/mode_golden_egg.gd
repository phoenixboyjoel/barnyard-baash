class_name ModeGoldenEgg
extends ModeRules
## Keep-away. Hold the golden egg to score a point a second. Getting hit
## drops it. First to the target wins the round. Nobody is ever out.

const TARGET := 20.0
const NET_TAG := 1

var points: Array[float] = [0.0, 0.0, 0.0, 0.0]
var egg: Prop = null
var _respawn_t := 0.0
var _last_whole: Array[int] = [0, 0, 0, 0]
## Online client: the host's egg holder (the egg prop here is only a puppet).
var _net_holder := -1


func _init() -> void:
	id = &"golden_egg"
	display_name = "GOLDEN EGG"
	description = "Hold the golden egg to score. First to 20 wins the round."


func uses_stocks() -> bool:
	return false


func stocks_for_round() -> int:
	return 99


func respawn_delay() -> float:
	return 1.2


func round_start() -> void:
	points = [0.0, 0.0, 0.0, 0.0]
	_last_whole = [0, 0, 0, 0]
	_spawn_egg()


func _spawn_egg() -> void:
	egg = m.spawn_prop(&"golden_egg", Vector2(240, 40))
	_respawn_t = 0.0
	m.fx.sparkle(Vector2(240, 40), Const.GOLD)
	Audio.sfx("golden_chime", -2.0)


func holder() -> Fighter:
	if net_mirror:
		return m.fighter_for_slot(_net_holder) if _net_holder >= 0 else null
	if egg != null and is_instance_valid(egg) and egg.pst == Prop.PSt.HELD and egg.holder is Fighter:
		return egg.holder as Fighter
	return null


func tick(delta: float) -> void:
	if egg == null or not is_instance_valid(egg):
		_respawn_t += delta
		if _respawn_t > 1.5:
			_spawn_egg()
		return
	var h := holder()
	for f in m.fighters:
		f.speed_bonus = 0.92 if f == h else 1.0
	if h == null:
		return
	points[h.slot] += delta
	var whole := int(points[h.slot])
	if whole != _last_whole[h.slot]:
		_last_whole[h.slot] = whole
		Audio.sfx("point_tick", -8.0)
		if whole % 5 == 0:
			m.fx.sparkle(h.center() + Vector2(0, -18), Const.GOLD)
		if int(TARGET) - whole == 5:
			Events.mode_event.emit(&"egg_close", {"slot": h.slot})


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
				return _team_win(t)
		return {}
	for f in m.fighters:
		if points[f.slot] >= TARGET:
			return {"winner": f.slot, "team": f.team, "draw": false}
	return {}


func _team_win(t: int) -> Dictionary:
	for f in m.fighters:
		if f.team == t:
			return {"winner": f.slot, "team": t, "draw": false}
	return {"draw": true}


func on_time_up() -> void:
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


func draw_hud(c: Control) -> void:
	var h := holder()
	if h != null:
		var p := h.center() + Vector2(0, -h.body_h() - 26.0)
		TextDraw.centered(c, Art.font_small, p.x, p.y, "%d" % int(points[h.slot]), 8, Const.GOLD)


func cleanup() -> void:
	for f in m.fighters:
		f.speed_bonus = 1.0


## Online: [tag, holder slot + 1, points x4 in hundredths] (10 bytes).
func net_pack() -> Array:
	var b := _net_buf(NET_TAG)
	var h := holder()
	b.put_u8(h.slot + 1 if h != null else 0)
	_put_points(b, points)
	return [b.data_array]


func net_apply(a: Array) -> void:
	var r := _net_reader(a, NET_TAG)
	if r == null:
		return
	_net_holder = r.get_u8() - 1
	_get_points(r, points)
