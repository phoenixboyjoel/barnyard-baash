class_name RulesScreen
extends Node2D
## Match rules. Any controller can drive it. Remembered between sessions.

const MODES := ["ffa", "party", "teams", "chaos", "golden_egg", "barn_ball", "hot_potato", "mud_wallow"]
const MODE_NAMES := ["FREE-FOR-ALL", "PARTY MIX", "TEAMS", "BARNYARD CHAOS", "GOLDEN EGG", "BARN BALL", "HOT POTATO", "MUD WALLOW"]
const MODE_DESC := [
	"Every animal for itself. Last one standing takes the round.",
	"A different party mode every round: brawl, chaos, egg, potato, mud.",
	"Red Barn versus Blue Barn. Your own attacks never hit your team.",
	"Every round a wild rule, and the farm's surprises come twice as often.",
	"Keep-away. Hold the golden egg to score. Nobody is ever out.",
	"Barnyard soccer, Red Barn vs Blue Barn. Bonk the ball into the goal.",
	"One life. A ticking egg sticks to someone. Hit to pass it on.",
	"King of the hill in a mud puddle that keeps moving. Nobody is ever out.",
]
const STAGES := ["random", "barnyard", "hayloft", "pigpen", "windmill", "duckpond", "fair", "tornado", "cropcircle", "coop", "silo", "orchard", "wagon", "frozen", "pumpkins"]
const STAGE_NAMES := ["RANDOM ROTATION", "THE BARNYARD", "THE HAYLOFT", "THE PIG PEN", "WINDMILL HILL", "THE DUCK POND", "THE COUNTY FAIR", "TORNADO ALLEY", "CROP CIRCLES",
	"THE CHICKEN COOP", "THE SILO", "THE ORCHARD", "THE HAY WAGON", "THE FROZEN POND", "THE PUMPKIN PATCH"]
const STAGE_DESC := [
	"A different farm every round.",
	"Wide open yard. A tractor crosses the ground floor. The silo spills slippery grain.",
	"Rafters over open pits, lit by one lantern. Hit the lantern three times to drop it.",
	"Mud slows everyone but the pig. The farmer's hose blasts the ground floor.",
	"Ride the windmill's sails. Gusts of wind shove everyone sideways.",
	"Swim in the pond, hop the lily pads. Something big lives down there.",
	"Trampolines, a bouncy castle, and a prize wheel full of bad ideas.",
	"A tornado crawls across the farm, sucks everyone up and flings them.",
	"A UFO picks a victim and beams them up. Keep moving.",
	"Tight perches in a cosy coop. The hens keep laying eggs into the fight.",
	"Catwalks over two pits. Roof hatches pour grain that shoves you down.",
	"Two apple trees, a plank on ropes, a ditch. Don't hit the beehive.",
	"Fight on a moving hay wagon. Duck the branches, jump the signs.",
	"Everything is ice except the snowbanks. Icicles drop from the sky.",
	"Giant pumpkins, a scarecrow, and crows that swoop across in a line.",
]
const TIMERS := [0, 60, 90, 120]
const PROPS := ["OFF", "SOME", "LOTS", "CHAOS"]
const CPU := ["EASY", "NORMAL", "HARD"]
const EVENTS := ["OFF", "SOME", "LOTS"]
const MODIFIERS := ["OFF", "SOME", "EVERY ROUND"]
const PERKS := ["OFF", "LOSERS PICK"]
const ROWS := ["mode", "stage", "rounds", "stocks", "timer", "modifiers", "perks", "events", "ghosts", "shuffle", "props", "hazards", "cpu", "go"]

var _sel := 0
var _t := 0.0


func _ready() -> void:
	Audio.music("music_lobby")


static func _row_value(key: String) -> String:
	var r := Game.rules
	match key:
		"mode":
			return MODE_NAMES[maxi(0, MODES.find(str(r["mode"])))]
		"stage":
			if str(r["mode"]) == "barn_ball":
				return "BARN BALL PITCH"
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
		"events":
			return EVENTS[clampi(int(r.get("events", 1)), 0, 2)]
		"modifiers":
			if str(r["mode"]) == "chaos":
				return "EVERY ROUND"
			return MODIFIERS[clampi(int(r.get("modifiers", 1)), 0, 2)]
		"perks":
			return PERKS[clampi(int(r.get("perks", 1)), 0, 1)]
		"ghosts":
			return "ON" if int(r.get("ghosts", 1)) > 0 else "OFF"
		"shuffle":
			return "ON" if int(r.get("shuffle", 0)) > 0 else "OFF"
		"cpu":
			return CPU[clampi(int(r["cpu_level"]), 0, 2)]
	return ""


static func _row_label(key: String) -> String:
	return {"mode": "MODE", "stage": "STAGE", "rounds": "ROUNDS TO WIN", "stocks": "LIVES PER ROUND", "timer": "ROUND TIMER",
		"props": "FARM JUNK", "hazards": "STAGE HAZARDS", "events": "PARTY EVENTS", "modifiers": "ROUND MODIFIERS", "perks": "PERK CARDS", "ghosts": "REVENGE GHOSTS", "shuffle": "ANIMAL SHUFFLE", "cpu": "CPU SKILL", "go": ""}.get(key, key)


static func _row_desc(key: String) -> String:
	var r := Game.rules
	match key:
		"mode":
			return MODE_DESC[maxi(0, MODES.find(str(r["mode"])))]
		"stage":
			return STAGE_DESC[maxi(0, STAGES.find(str(r["stage"])))]
		"rounds":
			return "First animal to win this many rounds wins the match."
		"stocks":
			if str(r["mode"]) in ["golden_egg", "barn_ball", "mud_wallow"]:
				return "Not used in this mode: you always come back."
			if str(r["mode"]) == "hot_potato":
				return "Hot Potato is always one life."
			return "Falls you can survive each round before you are out."
		"timer":
			return "When time runs out: sudden death. Everything hits harder."
		"props":
			return "How much throwable junk falls from the hayloft."
		"hazards":
			return "Tractors, hoses, lanterns and wind."
		"events":
			return "Mid-round surprises: FARMER'S COMING, raining cows, lights out..."
		"modifiers":
			if str(r["mode"]) == "chaos":
				return "Barnyard Chaos always rolls a wild rule."
			return "A wild rule per round: moon gravity, butter floors... SOME keeps a few classic."
		"perks":
			return "After each round the losers pick a perk card. Perks stack all match."
		"ghosts":
			return "Knocked out? Float back as a ghost and drop eggs on the living."
		"shuffle":
			return "After round 1, everyone gets a random new animal every round."
		"cpu":
			return "How hard the computer animals try."
		"go":
			return "Pick your animals."
	return ""


static func _change(key: String, d: int) -> void:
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
		"events":
			r["events"] = (int(r.get("events", 1)) + d + 3) % 3
		"modifiers":
			r["modifiers"] = (int(r.get("modifiers", 1)) + d + 3) % 3
		"perks":
			r["perks"] = 1 - clampi(int(r.get("perks", 1)), 0, 1)
		"ghosts":
			r["ghosts"] = 1 - clampi(int(r.get("ghosts", 1)), 0, 1)
		"shuffle":
			r["shuffle"] = 1 - clampi(int(r.get("shuffle", 0)), 0, 1)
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
	var r := Rect2(96, 42, 288, 184)
	TextDraw.panel(self, r, Color(Const.INK, 0.75), Const.CREAM)
	for i in ROWS.size():
		var key: String = ROWS[i]
		var y := 55.0 + i * 12.0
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
	TextDraw.centered(self, Art.font_small, 240.0, 232.0, desc, 8, Color(Const.CREAM, 0.9))
	var x := 118.0
	x += UiKit.generic_hint(self, Vector2(x, 252.0), "A", "ENTER", "SELECT", Const.CREAM) + 16.0
	UiKit.generic_hint(self, Vector2(x, 252.0), "B", "ESC", "BACK", Const.CREAM)
