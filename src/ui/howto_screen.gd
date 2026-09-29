extends Node2D
## Four pages: controls, the rules of hitting, the six animals, props and farms.

const PAGES := ["CONTROLS", "HOW TO WIN", "THE ANIMALS", "JUNK AND FARMS"]

var _page := 0
var _t := 0.0
var _sprites: Array[AnimatedSprite2D] = []


func _ready() -> void:
	Audio.music("music_lobby")
	for i in Const.ANIMALS.size():
		var a: StringName = Const.ANIMALS[i]
		var s := UiKit.make_animal_sprite(self, a, 0, Const.PLAYER_COLORS[i % 4], &"idle")
		s.position = Vector2(36 + (i % 2) * 224, 78 + int(i / 2) * 54)
		s.z_index = 5
		_sprites.append(s)
	_show_sprites()


func _show_sprites() -> void:
	for s in _sprites:
		s.visible = _page == 2


func _process(delta: float) -> void:
	_t += delta
	if Controls.menu_any(Controls.M.LEFT):
		_page = (_page + PAGES.size() - 1) % PAGES.size()
		Audio.sfx("ui_move")
		_show_sprites()
	if Controls.menu_any(Controls.M.RIGHT) or Controls.menu_any(Controls.M.CONFIRM):
		if Controls.menu_any(Controls.M.CONFIRM) and _page == PAGES.size() - 1:
			Audio.sfx("ui_back")
			Game.go(&"title")
			return
		_page = (_page + 1) % PAGES.size()
		Audio.sfx("ui_move")
		_show_sprites()
	if Controls.menu_any(Controls.M.BACK):
		Audio.sfx("ui_back")
		Game.go(&"title")
		return
	queue_redraw()


func _line(y: float, text: String, col: Color = Const.CREAM, x: float = 24.0) -> void:
	TextDraw.draw(self, Art.font_small, Vector2(x, y), text, 8, col)


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("2a3a2a"), Color("4a6a3a"))
	TextDraw.centered(self, Art.font_big, 240.0, 22.0, "HOW TO BAASH", 16, Const.GOLD)
	for i in PAGES.size():
		var w := 104.0
		var r := Rect2(24 + i * (w + 4.0), 30, w, 12)
		var sel := i == _page
		draw_rect(r.grow(1.0), Const.INK)
		draw_rect(r, Color("c0392f") if sel else Color(Const.INK, 0.6))
		TextDraw.centered(self, Art.font_small, r.get_center().x, r.position.y + 10.0, PAGES[i], 8, Color.WHITE if sel else Color(Const.CREAM, 0.6))
	var body := Rect2(16, 48, 448, 190)
	TextDraw.panel(self, body, Color(Const.INK, 0.72), Const.CREAM)
	match _page:
		0:
			_page_controls()
		1:
			_page_rules()
		2:
			_page_animals()
		3:
			_page_junk()
	TextDraw.centered(self, Art.font_small, 240.0, 256.0, "< > turn the page    B / ESC back", 8, Color(Const.CREAM, 0.8))


func _page_controls() -> void:
	var font := Art.font_small
	var rows := [
		["MOVE", "LEFT STICK / D-PAD", "W A S D", "ARROWS"],
		["JUMP", "A", "SPACE", "/"],
		["GRAB / THROW", "B", "F", ","],
		["LIGHT ATTACK", "X", "G", "."],
		["HEAVY ATTACK", "Y", "H", "M"],
		["PAUSE", "START", "ESC", "ESC"],
	]
	TextDraw.draw(self, font, Vector2(30, 64), "ACTION", 8, Const.GOLD)
	TextDraw.draw(self, font, Vector2(130, 64), "GAMEPAD", 8, Const.GOLD)
	TextDraw.draw(self, font, Vector2(250, 64), "KEYS 1", 8, Const.GOLD)
	TextDraw.draw(self, font, Vector2(350, 64), "KEYS 2", 8, Const.GOLD)
	for i in rows.size():
		var y := 80.0 + i * 13.0
		var row: Array = rows[i]
		TextDraw.draw(self, font, Vector2(30, y), row[0], 8, Const.CREAM)
		TextDraw.draw(self, font, Vector2(130, y), row[1], 8, Color("9fe8ff"))
		TextDraw.draw(self, font, Vector2(250, y), row[2], 8, Color("9fe8ff"))
		TextDraw.draw(self, font, Vector2(350, y), row[3], 8, Color("9fe8ff"))
	_line(168, "Four buttons. That's the whole game. No combos, no specials, no shields.", Const.GOLD)
	_line(182, "Attacks change in the air. Hold HEAVY on the ground to charge it up.")
	_line(194, "Hold DOWN + JUMP to drop through wooden platforms.")
	_line(206, "Hold GRAB to wind up a throw. Aim with the stick: up lobs, down spikes.")
	_line(218, "Keys 1 also works with E / J / K. Solo? Arrows work for Keys 1 too.", Color(Const.CREAM, 0.7))
	_line(230, "Two players can share one keyboard: Keys 1 on the left, Keys 2 on the right.", Color(Const.CREAM, 0.7))


func _page_rules() -> void:
	_line(64, "KNOCK THEM OFF THE FARM", Const.GOLD)
	_line(76, "There is no health. Every hit shoves. Fly past the edge of the screen and you fall.")
	_line(88, "Each round you get a few lives. Last animal standing wins the round.")
	_line(100, "First to win enough rounds wins the match.")
	_line(118, "RATTLE AND DIZZY", Const.GOLD)
	_line(130, "Every hit you take fills your rattle meter, and a rattled animal flies further.")
	_line(142, "Fill it all the way and you go DIZZY when you land. Mash buttons to shake it off.")
	_line(154, "Anyone can pick up a dizzy animal with GRAB and throw it like farm junk.")
	_line(172, "THE GOOD STUFF", Const.GOLD)
	_line(184, "Press GRAB just before thrown junk hits you to CATCH it.")
	_line(196, "Two animals hitting the same target at once is a TEAM SLAP: extra launch.")
	_line(208, "Hit the junk lying around to bat it at people.")
	_line(220, "The farm fights back: tractors, hoses, lanterns and wind don't pick sides.")


func _page_animals() -> void:
	for i in Const.ANIMALS.size():
		var def := Animals.get_def(Const.ANIMALS[i])
		var x := 64.0 + (i % 2) * 224.0
		var y := 62.0 + int(i / 2) * 54.0
		TextDraw.draw(self, Art.font_big, Vector2(x, y), def.display_name, 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(x + TextDraw.width(Art.font_big, def.display_name, 8) + 5, y), def.tagline, 8, Color(Const.CREAM, 0.7))
		var lines: Array = _animal_lines(def.id)
		for k in lines.size():
			TextDraw.draw(self, Art.font_small, Vector2(x, y + 11.0 + k * 10.0), lines[k], 8, Const.CREAM)


func _animal_lines(id: StringName) -> Array:
	match id:
		&"cow":
			return ["HEAVY: stomp sends shockwaves both ways", "AIR HEAVY: cannonball dive, spikes down"]
		&"ram":
			return ["HEAVY: armored battering charge", "AIR HEAVY: headfirst air dash"]
		&"horse":
			return ["HEAVY: huge BACK kick. Face away!", "Fastest runner, longest legs"]
		&"chicken":
			return ["HEAVY: peck flurry, fills rattle fast", "AIR HEAVY: lays an egg bomb. 3 air jumps, glide"]
		&"pig":
			return ["HEAVY: belly flop. Heaviest animal", "AIR HEAVY: ground pound. Fast in mud"]
		&"goat":
			return ["HEAVY: charging headbutt", "Clings to walls and wall-jumps. Never slips"]
	return []


func _page_junk() -> void:
	var items := [
		["haybale", "HAYBALE", "Heavy and slow. Big shove."],
		["pitchfork", "PITCHFORK", "Flies straight, sticks in walls."],
		["milk_pail", "MILK PAIL", "Splashes a slippery puddle."],
		["egg", "EGG", "Fast. Rattles whoever it hits."],
		["pumpkin", "PUMPKIN", "Rolls along the floor."],
		["beehive", "BEEHIVE", "Releases a very angry swarm."],
		["horseshoe", "HORSESHOE", "Comes back to you. Lucky."],
	]
	for i in items.size():
		var it: Array = items[i]
		var y := 62.0 + i * 13.0
		var t := Art.prop_tex(StringName(it[0]))
		if t != null:
			draw_texture(t, Vector2(30 - t.get_width() * 0.5, y - 8 - t.get_height() * 0.5 + 4))
		TextDraw.draw(self, Art.font_small, Vector2(48, y), it[1], 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(118, y), it[2], 8, Const.CREAM)
	_line(164, "THE FARMS", Const.GOLD)
	_line(176, "BARNYARD: tractor on the ground floor, slippery silo grain.")
	_line(188, "HAYLOFT: open pits and a lantern you can drop on people.")
	_line(200, "PIG PEN: mud slows everyone but the pig. Watch for the hose.")
	_line(212, "WINDMILL HILL: ride the sails. Wind gusts shove everyone.")
	_line(226, "BARNYARD CHAOS mode adds a random wild rule to every round.", Color(Const.CREAM, 0.75))
