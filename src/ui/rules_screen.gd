extends Node2D
## Match rules. Any controller can drive it. Remembered between sessions.

const MODES := ["ffa", "teams", "chaos"]
const MODE_NAMES := ["FREE-FOR-ALL", "TEAMS", "BARNYARD CHAOS"]
const MODE_DESC := [
	"Every animal for itself. Last one standing takes the round.",
	"Red Barn versus Blue Barn. Your own attacks never hit your team.",
	"Free-for-all with a random wild rule every round.",
]
const STAGES := ["random", "barnyard", "hayloft", "pigpen", "windmill"]
const STAGE_NAMES := ["RANDOM ROTATION", "THE BARNYARD", "THE HAYLOFT", "THE PIG PEN", "WINDMILL HILL"]
const STAGE_DESC := [
	"A different farm every round.",
	"Wide open yard. A tractor crosses the ground floor. The silo spills slippery grain.",
	"Rafters over open pits, lit by one lantern. Hit the lantern three times to drop it.",
	"Mud slows everyone but the pig. The farmer's hose blasts the ground floor.",
	"Ride the windmill's sails. Gusts of wind shove everyone sideways.",
]
const TIMERS := [0, 60, 90, 120]
const PROPS := ["OFF", "SOME", "LOTS", "CHAOS"]
const CPU := ["EASY", "NORMAL", "HARD"]
const ROWS := ["mode", "stage", "rounds", "stocks", "timer", "props", "hazards", "cpu", "go"]

var _sel := 0
var _t := 0.0


func _ready() -> void:
	Audio.music("music_lobby")


func _row_value(key: String) -> String:
	var r := Game.rules
	match key:
		"mode":
			return MODE_NAMES[maxi(0, MODES.find(str(r["mode"])))]
		"stage":
			return STAGE_NAMES[maxi(0, STAGES.find(str(r["stage"])))]
		"rounds":
			return str(r["rounds_to_win"])
		"stocks":
			return str(r["stocks"])
		"timer":
			return "OFF" if int(r["time_limit"]) == 0 else "%d SEC" % int(r["time_limit"])
		"props":
			return PROPS[clampi(int(r["props"]), 0, 3)]
		"hazards":
			return "ON" if r["hazards"] else "OFF"
		"cpu":
			return CPU[clampi(int(r["cpu_level"]), 0, 2)]
	return ""


func _row_label(key: String) -> String:
	return {"mode": "MODE", "stage": "STAGE", "rounds": "ROUNDS TO WIN", "stocks": "LIVES PER ROUND", "timer": "ROUND TIMER",
		"props": "FARM JUNK", "hazards": "STAGE HAZARDS", "cpu": "CPU SKILL", "go": ""}.get(key, key)


func _row_desc(key: String) -> String:
	var r := Game.rules
	match key:
		"mode":
			return MODE_DESC[maxi(0, MODES.find(str(r["mode"])))]
		"stage":
			return STAGE_DESC[maxi(0, STAGES.find(str(r["stage"])))]
		"rounds":
			return "First animal to win this many rounds wins the match."
		"stocks":
			return "Falls you can survive each round before you are out."
		"timer":
			return "When time runs out: sudden death. Everything hits harder."
		"props":
			return "How much throwable junk falls from the hayloft."
		"hazards":
			return "Tractors, hoses, lanterns and wind."
		"cpu":
			return "How hard the computer animals try."
		"go":
			return "Pick your animals."
	return ""


func _change(key: String, d: int) -> void:
	var r := Game.rules
	match key:
		"mode":
			r["mode"] = MODES[(MODES.find(str(r["mode"])) + d + MODES.size()) % MODES.size()]
		"stage":
			r["stage"] = STAGES[(STAGES.find(str(r["stage"])) + d + STAGES.size()) % STAGES.size()]
		"rounds":
			r["rounds_to_win"] = clampi(int(r["rounds_to_win"]) + d, 1, 9)
		"stocks":
			r["stocks"] = clampi(int(r["stocks"]) + d, 1, 5)
		"timer":
			var i := TIMERS.find(int(r["time_limit"]))
			r["time_limit"] = TIMERS[(maxi(0, i) + d + TIMERS.size()) % TIMERS.size()]
		"props":
			r["props"] = (int(r["props"]) + d + 4) % 4
		"hazards":
			r["hazards"] = not bool(r["hazards"])
		"cpu":
			r["cpu_level"] = (int(r["cpu_level"]) + d + 3) % 3
	Audio.sfx("ui_move")


func _process(delta: float) -> void:
	_t += delta
	if Controls.menu_any(Controls.M.UP):
		_sel = (_sel + ROWS.size() - 1) % ROWS.size()
		Audio.sfx("ui_move")
	if Controls.menu_any(Controls.M.DOWN):
		_sel = (_sel + 1) % ROWS.size()
		Audio.sfx("ui_move")
	var key: String = ROWS[_sel]
	if key != "go":
		if Controls.menu_any(Controls.M.LEFT):
			_change(key, -1)
		if Controls.menu_any(Controls.M.RIGHT):
			_change(key, 1)
	if Controls.menu_any(Controls.M.CONFIRM):
		if key == "go":
			Audio.sfx("ui_confirm")
			Game.save_all()
			Game.go(&"lobby")
		else:
			_change(key, 1)
	if Controls.menu_any(Controls.M.BACK):
		Audio.sfx("ui_back")
		Game.save_all()
		Game.go(&"title")
	queue_redraw()


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("2a1f33"), Color("5a2e4e"))
	for i in 12:
		var x := fmod(i * 53.0 + _t * 8.0, 520.0) - 20.0
		draw_rect(Rect2(x, 20 + (i * 37) % 200, 2, 2), Color(1, 1, 1, 0.15))
	TextDraw.centered(self, Art.font_big, 240.0, 30.0, "HOUSE RULES", 16, Const.GOLD)
	var r := Rect2(96, 42, 288, 160)
	TextDraw.panel(self, r, Color(Const.INK, 0.75), Const.CREAM)
	for i in ROWS.size():
		var key: String = ROWS[i]
		var y := 58.0 + i * 16.0
		if key == "go":
			var sel := i == _sel
			var bw := 120.0
			var br := Rect2(240.0 - bw * 0.5, y - 9.0, bw, 13.0)
			draw_rect(br.grow(1.0), Const.INK)
			draw_rect(br, Color("c0392f") if sel else Color("6a2a2a"))
			TextDraw.centered(self, Art.font_small, 240.0, y + 1.0, "PICK ANIMALS  >", 8, Color.WHITE if sel else Color(Const.CREAM, 0.7))
			continue
		UiKit.option_row(self, y, _row_label(key), _row_value(key), i == _sel, 112.0, 368.0)
	var desc := _row_desc(ROWS[_sel])
	TextDraw.centered(self, Art.font_small, 240.0, 218.0, desc, 8, Color(Const.CREAM, 0.9))
	var x := 118.0
	x += UiKit.generic_hint(self, Vector2(x, 252.0), "A", "ENTER", "SELECT", Const.CREAM) + 16.0
	UiKit.generic_hint(self, Vector2(x, 252.0), "B", "ESC", "BACK", Const.CREAM)
