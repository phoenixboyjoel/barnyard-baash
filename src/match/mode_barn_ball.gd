class_name ModeBarnBall
extends ModeRules
## Barnyard soccer on the pitch. Red Barn defends the left goal, Blue Barn
## the right. Hit, kick or bump the ball in. First to 3 goals takes the round.

const TARGET := 3
const LEFT_GOAL := Rect2(8, 170, 38, 56)
const RIGHT_GOAL := Rect2(434, 170, 38, 56)
const NET_TAG := 4

var goals: Array[int] = [0, 0]
var ball: Prop = null
var _reset_t := -1.0
var _golden := false


func _init() -> void:
	id = &"barn_ball"
	display_name = "BARN BALL"
	description = "Teams. Knock the ball into the other barn's goal. First to 3."


func forced_stage() -> StringName:
	return &"pitch"


func uses_stocks() -> bool:
	return false


func stocks_for_round() -> int:
	return 99


func allow_props() -> bool:
	return false


func allow_hazards() -> bool:
	return false


func respawn_delay() -> float:
	return 1.0


func round_start() -> void:
	goals = [0, 0]
	_golden = false
	_reset_t = -1.0
	_spawn_ball()


func _spawn_ball() -> void:
	if ball != null and is_instance_valid(ball):
		ball.queue_free()
	ball = m.spawn_prop(&"barn_ball", Vector2(240, 120))
	ball.linear_velocity = Vector2(0, 40)


func tick(delta: float) -> void:
	if _reset_t >= 0.0:
		_reset_t -= delta
		if _reset_t < 0.0:
			_kickoff()
		return
	if ball == null or not is_instance_valid(ball):
		_spawn_ball()
		return
	var c := ball.global_position
	if LEFT_GOAL.has_point(c):
		_score(1)
	elif RIGHT_GOAL.has_point(c):
		_score(0)


func _score(team: int) -> void:
	goals[team] += 1
	Audio.sfx("goal_horn")
	Audio.sfx("crowd_cheer", -3.0)
	Juice.shake(0.4)
	m.fx.confetti(ball.global_position, 40)
	m.hud.banner("GOOOAL!", "%s  %d - %d" % [Const.TEAM_NAMES[team], goals[0], goals[1]], Const.TEAM_COLORS[team], 1.8)
	Events.mode_event.emit(&"goal", {"team": team})
	for f in m.fighters:
		if f.team == team:
			Game.stat_add(f.slot, "goals")
	ball.queue_free()
	ball = null
	_reset_t = 1.8


func _kickoff() -> void:
	_spawn_ball()
	for i in m.fighters.size():
		var f := m.fighters[i]
		if f.st == Fighter.St.KO:
			continue
		f.velocity = Vector2.ZERO
		f.global_position = m.stage.spawns[i % m.stage.spawns.size()]
	Audio.sfx("whistle")


func on_ko(_f: Fighter, _killer: int) -> bool:
	return false


func check_end() -> Dictionary:
	for t in 2:
		if goals[t] >= TARGET:
			for f in m.fighters:
				if f.team == t:
					return {"winner": f.slot, "team": t, "draw": false}
			return {"draw": true}
	if _golden and goals[0] != goals[1]:
		var t2 := 0 if goals[0] > goals[1] else 1
		for f in m.fighters:
			if f.team == t2:
				return {"winner": f.slot, "team": t2, "draw": false}
	return {}


func on_time_up() -> void:
	if goals[0] == goals[1]:
		_golden = true
		m.hud.banner("GOLDEN GOAL!", "Next goal wins.", Const.GOLD, 1.8)
		Audio.sfx("whistle")
		return
	var t := 0 if goals[0] > goals[1] else 1
	for f in m.fighters:
		if f.team == t:
			m.force_round_end({"winner": f.slot, "team": t, "draw": false})
			return


func card_value(slot: int) -> String:
	var f := m.fighter_for_slot(slot)
	if f == null:
		return ""
	return Const.TEAM_NAMES[f.team].split(" ")[0]


func draw_hud(c: Control) -> void:
	var y := 38.0
	var txt := "%d  -  %d" % [goals[0], goals[1]]
	TextDraw.centered(c, Art.font_big, 240.0, y, txt, 16, Const.CREAM)
	TextDraw.draw(c, Art.font_small, Vector2(186.0 - TextDraw.width(Art.font_small, "RED", 8), y - 4.0), "RED", 8, Const.TEAM_COLORS[0])
	TextDraw.draw(c, Art.font_small, Vector2(294.0, y - 4.0), "BLUE", 8, Const.TEAM_COLORS[1])


func cleanup() -> void:
	if ball != null and is_instance_valid(ball):
		ball.queue_free()


## Online: [tag, red goals, blue goals] (3 bytes). The ball is a prop and the
## goals are part of the pitch, so both mirror on their own.
func net_pack() -> Array:
	var b := _net_buf(NET_TAG)
	b.put_u8(clampi(goals[0], 0, 255))
	b.put_u8(clampi(goals[1], 0, 255))
	return [b.data_array]


func net_apply(a: Array) -> void:
	var r := _net_reader(a, NET_TAG)
	if r == null:
		return
	goals[0] = r.get_u8()
	goals[1] = r.get_u8()
