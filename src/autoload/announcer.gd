extends CanvasLayer
## MC Hayseed, the barn-mouse hype man. Listens to Events, picks a line,
## types it out with babble blips. One line at a time; higher priority lines
## interrupt, low priority lines are dropped when he is busy.
## Queue pattern after pfs: godot/ui-toast-queue @ 2026-04-20.

const LINES_PATH := "res://data/announcer.json"
const CHARS_PER_SEC := 38.0
const HOLD := 1.5
const MAX_QUEUE := 2
## MC Hayseed's name on the wooden speech sign: the sign's own barn red
const SIGN_NAME := Color("8c2428")

var lines: Dictionary = {}
var _match: Node = null
var _c: Control
var _text := ""
var _shown := 0.0
var _hold_t := 0.0
var _visible_t := 0.0
var _priority := 0
var _queue: Array[Dictionary] = []
var _cool: Dictionary = {}
var _rng := RandomNumberGenerator.new()
var _last_line: Dictionary = {}
var _blip_i := 0
var _mouth := false
var _recent_kos: Array[Dictionary] = []
var _idle_t := 0.0
var _slide := 0.0
var _portrait: Texture2D


func _ready() -> void:
	layer = 45
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rng.randomize()
	if FileAccess.file_exists(LINES_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(LINES_PATH))
		if typeof(parsed) == TYPE_DICTIONARY:
			lines = parsed
	_c = Control.new()
	_c.set_anchors_preset(Control.PRESET_FULL_RECT)
	_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_c.draw.connect(_draw_box)
	add_child(_c)
	_portrait = Art.ui("hayseed")
	Events.fighter_ko.connect(_on_ko)
	Events.fighter_dizzy.connect(func(s: int) -> void: _say_cat("dizzy", 2, {"victim": _name(s), "victim_animal": _animal(s)}, 6.0))
	Events.fighter_grabbed.connect(func(a: int, b: int) -> void: _say_cat("grab", 2, {"killer": _name(a), "victim": _name(b), "victim_animal": _animal(b)}, 6.0))
	Events.prop_caught.connect(func(s: int, _k: StringName) -> void: _say_cat("catch", 3, {"killer": _name(s)}, 5.0))
	Events.team_slap.connect(func(a: int, b: int, v: int) -> void: _say_cat("team_slap", 3, {"killer": _name(b), "partner": _name(a), "victim": _name(v)}, 6.0))
	Events.last_stock.connect(func(s: int) -> void: _say_cat("last_stock", 2, {"victim": _name(s)}, 8.0))
	Events.sudden_death.connect(func() -> void: _say_cat("sudden_death", 5, {}, 0.0))
	Events.stage_event.connect(_on_stage_event)
	Events.round_started.connect(_on_round_started)
	Events.round_ended.connect(_on_round_ended)
	Events.match_ended.connect(_on_match_ended)
	Events.modifier_announced.connect(func(_id: StringName) -> void: pass)
	Events.prop_stolen.connect(func(a: int, b: int) -> void: _say_cat("steal", 3, {"killer": _name(a), "victim": _name(b)}, 5.0))
	Events.fighter_slimed.connect(func(_a: int, b: int) -> void: _say_cat("slimed", 2, {"victim": _name(b)}, 6.0))
	Events.fighter_confused.connect(func(_a: int, b: int) -> void: _say_cat("confused", 2, {"victim": _name(b)}, 6.0))
	Events.mode_event.connect(_on_mode_event)
	Events.fighter_slept.connect(func(a: int, b: int) -> void: _say_cat("slept", 3, {"victim": _name(b), "killer": _name(a)}, 6.0))
	Events.rude_awakening.connect(func(a: int, b: int) -> void: _say_cat("rude", 3, {"victim": _name(b), "killer": _name(a)}, 6.0))
	Events.fighter_stinky.connect(func(_a: int, b: int) -> void: _say_cat("stinky", 2, {"victim": _name(b)}, 8.0))
	Events.possum_surprise.connect(func(a: int, b: int) -> void: _say_cat("surprise", 4, {"killer": _name(a), "victim": _name(b)}, 4.0))
	Events.dug_up.connect(func(a: int, _k: StringName) -> void: _say_cat("dug", 2, {"killer": _name(a)}, 10.0))
	Events.donkey_buck.connect(func(a: int, n: int) -> void: _say_cat("buck", 3 if n >= 2 else 2, {"killer": _name(a)}, 6.0))
	Events.fox_sneak.connect(func(a: int, b: int) -> void: _say_cat("sneak", 3, {"killer": _name(a), "victim": _name(b)}, 6.0))
	Events.raccoon_snatch.connect(func(a: int, b: int) -> void: _say_cat("snatch", 3 if b >= 0 else 2, {"killer": _name(a), "victim": _name(b) if b >= 0 else "somebody"}, 6.0))
	Events.final_ko.connect(func(_s: int) -> void: _say_cat("final_ko", 6, {}, 0.0))
	Events.happening.connect(_on_happening)
	Events.perk_phase.connect(func() -> void: _say_cat("perk_phase", 3, {}, 0.0))
	Events.ghost_rise.connect(func(s: int) -> void: _say_cat("ghost", 2, {"victim": _name(s)}, 6.0))
	Events.revenge.connect(func(g: int, v: int) -> void: _say_cat("revenge", 5, {"killer": _name(g), "victim": _name(v)}, 0.0))
	Events.fighter_pied.connect(func(_a: int, b: int) -> void: _say_cat("pied", 2, {"victim": _name(b)}, 6.0))
	Events.lassoed.connect(func(v: int, by: int) -> void: _say_cat("lassoed", 2, {"victim": _name(v), "killer": _name(by)}, 6.0))
	Events.raked.connect(func(v: int) -> void: _say_cat("raked", 3, {"victim": _name(v)}, 6.0))
	Events.perk_picked.connect(func(s: int, id: StringName) -> void: _say_cat("perk_pick", 2, {"killer": _name(s), "perk": Perks.card_name(id)}, 2.5))


func set_match(m: Node) -> void:
	_match = m
	_recent_kos.clear()
	_idle_t = 0.0
	if m == null:
		clear()


func clear() -> void:
	_queue.clear()
	_text = ""
	_hold_t = 0.0


func say(text: String, priority: int = 1) -> void:
	if not Net.cos("N", &"say", [text, priority]):
		return
	if text == "":
		return
	if _text != "" and _shown < _text.length() + CHARS_PER_SEC * HOLD * 0.5:
		if priority > _priority:
			_start(text, priority)
			return
		if _queue.size() < MAX_QUEUE and priority >= 2:
			_queue.append({"text": text, "p": priority})
		return
	_start(text, priority)


func say_category(cat: String, priority: int = 1, vars: Dictionary = {}) -> void:
	if not Net.cos("N", &"say_category", [cat, priority, vars]):
		return
	_say_cat(cat, priority, vars, 0.0)


func _start(text: String, priority: int) -> void:
	_text = text
	_shown = 0.0
	_priority = priority
	_hold_t = 0.0
	_blip_i = 0
	_idle_t = 0.0
	if Game.settings.get("announcer_voice", true) and priority >= 4 and _rng.randf() < 0.5:
		Audio.voice("voice_hey", -8.0, _rng.randf_range(0.95, 1.1))


func _pick(cat: String) -> String:
	var list: Array = lines.get(cat, [])
	if list.is_empty():
		return ""
	var last := int(_last_line.get(cat, -1))
	var idx := _rng.randi() % list.size()
	if list.size() > 1 and idx == last:
		idx = (idx + 1) % list.size()
	_last_line[cat] = idx
	return str(list[idx])


func _say_cat(cat: String, priority: int, vars: Dictionary, cooldown: float) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if cooldown > 0.0 and now < float(_cool.get(cat, 0.0)):
		return
	_cool[cat] = now + cooldown
	var line := _pick(cat)
	for k in vars:
		line = line.replace("{%s}" % k, str(vars[k]))
	say(line, priority)


func _name(slot: int) -> String:
	if slot < 0 or slot >= Game.players.size():
		return "THE FARM"
	var p: Dictionary = Game.players[slot]
	var animal: StringName = p["animal"]
	if _match != null:
		var f: Fighter = _match.fighter_for_slot(slot)
		if f != null:
			animal = f.def.id
	var dup := 0
	for s in Game.active_slots():
		var other: StringName = Game.players[s]["animal"]
		if _match != null:
			var of: Fighter = _match.fighter_for_slot(s)
			if of != null:
				other = of.def.id
		if other == animal:
			dup += 1
	var dn := Animals.get_def(animal).display_name
	if dup > 1:
		return "P%d %s" % [slot + 1, dn]
	return dn


func _animal(slot: int) -> String:
	if slot < 0 or slot >= Game.players.size():
		return "animal"
	var animal: StringName = Game.players[slot]["animal"]
	if _match != null:
		var f: Fighter = _match.fighter_for_slot(slot)
		if f != null:
			animal = f.def.id
	return str(animal)


func _on_ko(victim: int, killer: int, info: Dictionary) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	_recent_kos = _recent_kos.filter(func(k: Dictionary) -> bool: return now - float(k["t"]) < 4.0)
	var doubles := _recent_kos.filter(func(k: Dictionary) -> bool: return now - float(k["t"]) < 1.2)
	var streak := _recent_kos.filter(func(k: Dictionary) -> bool: return killer >= 0 and int(k["killer"]) == killer)
	_recent_kos.append({"t": now, "killer": killer, "victim": victim})
	var vars := {"victim": _name(victim), "killer": _name(killer), "victim_animal": _animal(victim)}
	if not doubles.is_empty():
		_say_cat("double_ko", 4, vars, 0.0)
	elif streak.size() >= 1:
		_say_cat("multi_ko", 4, vars, 0.0)
	elif info.get("first_blood", false) and killer >= 0:
		_say_cat("first_blood", 4, vars, 0.0)
	elif info.get("star", false):
		_say_cat("star_ko", 3, vars, 0.0)
	elif killer < 0 and info.get("hazard", false):
		_say_cat("hazard_ko", 3, vars, 0.0)
	elif killer < 0:
		_say_cat("self_ko", 3, vars, 0.0)
	else:
		_say_cat("ko", 3, vars, 0.0)


func _on_stage_event(ev: StringName, _data: Dictionary) -> void:
	match ev:
		&"tractor_warning":
			_say_cat("tractor", 2, {}, 10.0)
		&"hose_warning":
			_say_cat("hose", 2, {}, 10.0)
		&"lantern_drop":
			_say_cat("lantern", 3, {}, 6.0)
		&"wind_warning":
			_say_cat("wind", 2, {}, 10.0)
		&"silo_burst":
			_say_cat("silo", 1, {}, 20.0)
		&"catfish_warning":
			_say_cat("catfish", 2, {}, 10.0)
		&"wheel_spin":
			_say_cat("wheel_spin", 2, {}, 10.0)
		&"wheel_result":
			_say_cat("wheel_result", 3, {"mod": _data.get("name", "")}, 0.0)
		&"tornado_warning":
			_say_cat("tornado", 3, {}, 8.0)
		&"ufo_warning":
			_say_cat("ufo", 2, {}, 8.0)
		&"silo_pour":
			_say_cat("silo_pour", 2, {}, 10.0)
		&"wagon_obstacle":
			_say_cat("wagon_branch" if _data.get("kind", &"") == &"branch" else "wagon_sign", 3, {}, 4.0)
		&"crows":
			_say_cat("crows", 2, {}, 10.0)
		&"icicles":
			_say_cat("icicles", 2, {}, 10.0)
		&"hive_drop":
			_say_cat("hive", 3, {"killer": _name(int(_data.get("slot", -1)))}, 6.0)
		&"abducted":
			_say_cat("abducted", 4, {"victim": _name(int(_data.get("slot", -1)))}, 0.0)


func _on_mode_event(ev: StringName, data: Dictionary) -> void:
	match ev:
		&"goal":
			var team := int(data.get("team", 0))
			_say_cat("goal", 5, {"team": Const.TEAM_NAMES[team]}, 0.0)
		&"egg_close":
			_say_cat("egg_close", 3, {"killer": _name(int(data.get("slot", -1)))}, 10.0)
		&"hot_pass":
			_say_cat("hot_pass", 2, {"killer": _name(int(data.get("slot", -1)))}, 4.0)
		&"hot_boom":
			_say_cat("hot_boom", 5, {"victim": _name(int(data.get("slot", -1)))}, 0.0)
		&"mud_close":
			_say_cat("mud_close", 3, {"killer": _name(int(data.get("slot", -1)))}, 10.0)
		&"animal_shuffle":
			_say_cat("animal_shuffle", 4, {}, 0.0)
		&"mud_moving":
			_say_cat("mud_moving", 1, {}, 9.0)


func _on_happening(ev: StringName, ph: StringName, data: Dictionary) -> void:
	match ph:
		&"warn":
			_say_cat("ev_" + str(ev), 5, {}, 0.0)
		&"start":
			if ev == &"farmer":
				_say_cat("ev_freeze", 6, {}, 0.0)
		&"caught":
			_say_cat("ev_caught", 5, {"victim": _name(int(data.get("slot", -1)))}, 1.5)
		&"crowned":
			_say_cat("ev_crowned", 5, {"winner": _name(int(data.get("slot", -1)))}, 0.0)
		&"end":
			if ev == &"farmer":
				_say_cat("ev_all_clear", 3, {}, 0.0)


func _on_round_started(n: int) -> void:
	if _match == null:
		return
	var st: Node = _match.stage
	var mod: Dictionary = _match.modifier
	var mode_id := str(_match.mode.id) if _match.mode != null else "brawl"
	if not mod.is_empty():
		_say_cat("modifier", 4, {"mod": mod["name"]}, 0.0)
	elif n > 1 and _match.modifier_level() > 0 and _rng.randf() < 0.5:
		_say_cat("classic", 3, {}, 0.0)
	elif str(Game.rules.get("mode", "")) == "party" and n == 1:
		_say_cat("mode_party", 4, {}, 0.0)
	elif (n == 1 or str(Game.rules.get("mode", "")) == "party") and lines.has("mode_" + mode_id):
		_say_cat("mode_" + mode_id, 4, {}, 0.0)
	elif n == 1:
		_say_cat("match_start", 4, {}, 0.0)
	else:
		_say_cat("round_start", 3, {"round": n, "stage": st.display_name}, 0.0)


func _on_round_ended(winner: int, is_team: bool) -> void:
	if winner < 0:
		_say_cat("draw", 5, {}, 0.0)
		return
	var w := Const.TEAM_NAMES[winner] if is_team else _name(winner)
	_say_cat("round_win", 5, {"winner": w}, 0.0)


func _on_match_ended(winner: int, is_team: bool) -> void:
	var w := Const.TEAM_NAMES[winner] if is_team else _name(winner)
	_say_cat("match_win", 6, {"winner": w}, 0.0)


func _process(delta: float) -> void:
	var real := 1.0 / 60.0
	if Engine.time_scale > 0.0:
		real = delta / Engine.time_scale
	real = minf(real, 0.05)
	if _text != "":
		var before := int(_shown)
		_shown += real * CHARS_PER_SEC
		var after := int(_shown)
		for i in range(before, mini(after, _text.length())):
			_blip(_text[i])
		if _shown >= _text.length():
			_hold_t += real
			_mouth = false
			if _hold_t > HOLD + _text.length() * 0.012:
				_text = ""
				_priority = 0
				if not _queue.is_empty():
					var nxt: Dictionary = _queue.pop_front()
					_start(str(nxt["text"]), int(nxt["p"]))
		_slide = minf(1.0, _slide + real * 8.0)
	else:
		_slide = maxf(0.0, _slide - real * 6.0)
		if _match != null and _match.fighting:
			_idle_t += real
			if _idle_t > 14.0:
				_idle_t = 0.0
				_say_cat("idle", 1, {}, 0.0)
	_c.queue_redraw()


func _blip(ch: String) -> void:
	var lower := ch.to_lower()
	if not "aeiou".contains(lower):
		if lower != " " and _blip_i % 3 == 0:
			_mouth = not _mouth
		return
	_blip_i += 1
	if _blip_i % 2 == 1:
		return
	_mouth = true
	if not Game.settings.get("announcer_voice", true):
		return
	var loud := ch == ch.to_upper()
	Audio.voice("voice_" + lower, -9.0 if not loud else -6.0, _rng.randf_range(0.92, 1.12) * (1.08 if loud else 1.0))


func _draw_box() -> void:
	if _slide <= 0.0:
		return
	var font := Art.font_small
	var x := -220.0 * (1.0 - _slide) + 4.0
	var y := 4.0
	var text_w := 176.0
	var shown := _text.substr(0, int(_shown)) if _text != "" else ""
	var wrapped := _wrap(font, shown if _text != "" else "", text_w)
	var full_lines := _wrap(font, _text, text_w).size() if _text != "" else 1
	var h := maxf(28.0, 13.0 + full_lines * 10.0)
	var r := Rect2(x + 28.0, y, text_w + 10.0, h)
	# PixelLab wooden speech sign, its tail leaning toward the portrait
	var sign := Art.draw_nine(_c, "speech_sign", r)
	if sign:
		var tail := Art.pl("speech_tail")
		if tail != null:
			_c.draw_texture(tail, Vector2(roundf(r.position.x) + 5.0, roundf(r.end.y) - 2.0))
	else:
		TextDraw.panel(_c, r, Color("2a1f33"), Const.INK, Color(1, 1, 1, 0.12))
		_c.draw_rect(Rect2(r.position.x, r.position.y, r.size.x, 1.0), Const.GOLD)
	var pr := Rect2(x, y, 26.0, 26.0)
	TextDraw.panel(_c, pr, Color("f2c230"), Const.INK)
	if _portrait != null:
		var fw := _portrait.get_width() / 2.0
		var src := Rect2(fw if _mouth and _text != "" else 0.0, 0.0, fw, _portrait.get_height())
		_c.draw_texture_rect_region(_portrait, Rect2(pr.position + Vector2(1, 1), Vector2(24, 24)), src)
	else:
		_c.draw_circle(pr.get_center() + Vector2(0, 2), 8.0, Color("9a9aa8"))
		_c.draw_circle(pr.get_center() + Vector2(-7, -5), 4.0, Color("9a9aa8"))
		_c.draw_circle(pr.get_center() + Vector2(7, -5), 4.0, Color("9a9aa8"))
		_c.draw_rect(Rect2(pr.get_center() + Vector2(-5, 0), Vector2(10, 2)), Const.INK)
		_c.draw_rect(Rect2(pr.get_center() + Vector2(-1, 5), Vector2(2, 2 if not _mouth else 3)), Color("f28aa0"))
	# dark lettering on the light sign, the old gold and cream on the flat box
	var name_col := SIGN_NAME if sign else Const.GOLD
	var text_col := Const.INK if sign else Const.CREAM
	var no_line := Color(0, 0, 0, 0)
	TextDraw.draw(_c, font, Vector2(r.position.x + 5.0, r.position.y + 9.0), "MC HAYSEED", 8, name_col, no_line if sign else Const.INK)
	for i in wrapped.size():
		TextDraw.draw(_c, font, Vector2(r.position.x + 5.0, r.position.y + 19.0 + i * 10.0), wrapped[i], 8, text_col, no_line if sign else Const.INK)


func _wrap(font: Font, text: String, width: float) -> Array[String]:
	var out: Array[String] = []
	var line := ""
	for word in text.split(" "):
		var trial := word if line == "" else line + " " + word
		if font.get_string_size(trial, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x > width and line != "":
			out.append(line)
			line = word
		else:
			line = trial
	if line != "":
		out.append(line)
	return out
