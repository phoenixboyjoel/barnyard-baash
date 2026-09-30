extends Node2D
## How to play: controls, the rules of hitting, every animal (six to a HERD
## page, as many pages as the roster needs), the party modes, the junk and
## the farms.

const PER_HERD := 6

var _pages: Array[String] = []
var _page := 0
var _t := 0.0
var _sprites: Array[HattedSprite] = []


func _ready() -> void:
	Audio.music("music_lobby")
	_pages = ["CONTROLS", "WINNING"]
	for k in ceili(float(Const.ANIMALS.size()) / PER_HERD):
		_pages.append("HERD %d" % (k + 1))
	_pages.append_array(["MODES", "EVENTS", "JUNK", "FARMS"])
	for i in Const.ANIMALS.size():
		var a: StringName = Const.ANIMALS[i]
		var s := HattedSprite.new()
		add_child(s)
		s.style(a, 0, Const.PLAYER_COLORS[i % 4], "")
		var k := i % PER_HERD
		s.position = Vector2(36 + (k % 2) * 224, 86 + int(k / 2) * 54)
		s.z_index = 5
		_sprites.append(s)
	_show_sprites()


func _show_sprites() -> void:
	for i in _sprites.size():
		_sprites[i].visible = _pages[_page].begins_with("HERD") and int(i / PER_HERD) == _page - 2


func _process(delta: float) -> void:
	_t += delta
	if Controls.menu_any(Controls.M.LEFT):
		_page = (_page + _pages.size() - 1) % _pages.size()
		Audio.sfx("ui_move")
		_show_sprites()
	if Controls.menu_any(Controls.M.RIGHT) or Controls.menu_any(Controls.M.CONFIRM):
		if Controls.menu_any(Controls.M.CONFIRM) and _page == _pages.size() - 1:
			Audio.sfx("ui_back")
			Game.go(&"title")
			return
		_page = (_page + 1) % _pages.size()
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
	TextDraw.centered(self, Art.font_big, 240.0, 20.0, "HOW TO BAASH", 16, Const.GOLD)
	# each tab as wide as its label, so any number of pages fits the row
	var gap := 3.0
	var widths: Array[float] = []
	var total := -gap
	for label in _pages:
		widths.append(TextDraw.width(Art.font_small, label, 8) + 8.0)
		total += widths[-1] + gap
	var x := roundf(240.0 - total * 0.5)
	for i in _pages.size():
		var r := Rect2(x, 28, widths[i], 12)
		x += widths[i] + gap
		var sel := i == _page
		draw_rect(r.grow(1.0), Const.INK)
		draw_rect(r, Color("c0392f") if sel else Color(Const.INK, 0.6))
		TextDraw.centered(self, Art.font_small, r.get_center().x, r.position.y + 10.0, _pages[i], 8, Color.WHITE if sel else Color(Const.CREAM, 0.6))
	var body := Rect2(16, 46, 448, 194)
	TextDraw.panel(self, body, Color(Const.INK, 0.72), Const.CREAM)
	var page := _pages[_page]
	if page.begins_with("HERD"):
		_page_animals((_page - 2) * PER_HERD)
	match page:
		"CONTROLS":
			_page_controls()
		"WINNING":
			_page_rules()
		"MODES":
			_page_modes()
		"EVENTS":
			_page_happenings()
		"JUNK":
			_page_junk()
		"FARMS":
			_page_farms()
	TextDraw.centered(self, Art.font_small, 240.0, 256.0, "< > turn the page    B / ESC back", 8, Color(Const.CREAM, 0.8))


func _page_controls() -> void:
	var font := Art.font_small
	var rows := [
		["MOVE", "LEFT STICK / D-PAD", "W A S D", "ARROWS"],
		["JUMP", "A", "SPACE", "/"],
		["GRAB / THROW", "B", "L  (or C)", ","],
		["LIGHT ATTACK", "X", "J  (or Z)", "."],
		["HEAVY ATTACK", "Y", "K  (or X)", "M"],
		["PAUSE", "START", "ESC", "ESC"],
	]
	TextDraw.draw(self, font, Vector2(30, 62), "ACTION", 8, Const.GOLD)
	TextDraw.draw(self, font, Vector2(130, 62), "GAMEPAD", 8, Const.GOLD)
	TextDraw.draw(self, font, Vector2(250, 62), "KEYS 1", 8, Const.GOLD)
	TextDraw.draw(self, font, Vector2(350, 62), "KEYS 2", 8, Const.GOLD)
	for i in rows.size():
		var y := 76.0 + i * 12.0
		var row: Array = rows[i]
		TextDraw.draw(self, font, Vector2(30, y), row[0], 8, Const.CREAM)
		TextDraw.draw(self, font, Vector2(130, y), row[1], 8, Color("9fe8ff"))
		TextDraw.draw(self, font, Vector2(250, y), row[2], 8, Color("9fe8ff"))
		TextDraw.draw(self, font, Vector2(350, y), row[3], 8, Color("9fe8ff"))
	_line(158, "Four buttons. That's the whole game. No combos, no specials, no shields.", Const.GOLD)
	_line(170, "Attacks change in the air. Hold HEAVY on the ground to charge most of them.")
	_line(182, "Hold DOWN + JUMP to drop through wooden platforms. Jump to swim in water.")
	_line(194, "Hold GRAB to wind up a throw. Aim with the stick: up lobs, down spikes.")
	_line(206, "Some junk is usable: LIGHT while holding an air horn honks it.")
	_line(218, "Solo on a keyboard: W A S D with J K L, or the arrows with Z X C. SPACE jumps.", Color(Const.CREAM, 0.7))
	_line(230, "Sharing one keyboard: Keys 1 is W A S D + F G H, Keys 2 is the arrows + , . M", Color(Const.CREAM, 0.7))


func _page_rules() -> void:
	_line(62, "KNOCK THEM OFF THE FARM", Const.GOLD)
	_line(74, "There is no health. Every hit shoves. Fly past the edge of the screen and you fall.")
	_line(86, "Quick rounds: one life, last animal standing wins. First to five takes the match.")
	_line(98, "Every round: a new farm and usually a wild rule. Losers pick a PERK CARD.")
	_line(114, "RATTLE AND DIZZY", Const.GOLD)
	_line(126, "Every hit you take fills your rattle meter, and a rattled animal flies further.")
	_line(138, "Fill it all the way and you go DIZZY when you land. Mash buttons to shake it off.")
	_line(150, "Anyone can pick up a dizzy animal with GRAB and throw it like farm junk.")
	_line(166, "THE GOOD STUFF", Const.GOLD)
	_line(178, "Press GRAB just before thrown junk hits you to CATCH it.")
	_line(190, "Two animals hitting the same target at once is a TEAM SLAP: extra launch.")
	_line(202, "Slimed? You slide. Confused? Left is right. Swimming? Jump to paddle up.")
	_line(214, "Knocked out? You come back as a GHOST: LIGHT drops eggs, HEAVY yells BOO.")


func _page_animals(start: int) -> void:
	for i in mini(PER_HERD, Const.ANIMALS.size() - start):
		var def := Animals.get_def(Const.ANIMALS[start + i])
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
			return ["HEAVY: stomp. Shockwaves roll out", "AIR HEAVY: cannonball dive"]
		&"ram":
			return ["HEAVY: armored battering charge", "AIR HEAVY: headfirst air dash"]
		&"horse":
			return ["HEAVY: huge BACK kick. Face away!", "Fastest runner, longest legs"]
		&"chicken":
			return ["HEAVY: peck flurry. Rattles fast", "Egg bombs. 3 air jumps. Glides"]
		&"pig":
			return ["HEAVY: belly flop. Very heavy", "Ground pound. Fast in mud"]
		&"goat":
			return ["HEAVY: charging headbutt", "Wall-jumps and never slips"]
		&"goose":
			return ["HEAVY: HONK. A shout that shoves", "GRAB steals held junk. Swims"]
		&"llama":
			return ["HEAVY: spit. Slimed animals slide", "AIR HEAVY: spits straight down"]
		&"bunny":
			return ["HEAVY: burrow, let go to pop up", "AIR HEAVY: stomp. Huge jumps"]
		&"frog":
			return ["HEAVY: tongue grabs anything", "Aim UP to grapple walls"]
		&"turkey":
			return ["HEAVY: puff up huge and bouncy", "Puffed up, everyone bounces off"]
		&"cat":
			return ["HEAVY: zoomies. Bounces off walls", "Bats junk hard. Climbs walls"]
		&"sheep":
			return ["HEAVY: lullaby puts foes to sleep", "AIR HEAVY: float. Soft vs junk"]
		&"skunk":
			return ["HEAVY: stink cloud. Slow + rattle", "AIR HEAVY: fart jet. Stink-proof"]
		&"possum":
			return ["Hold HEAVY: play dead. SURPRISE!", "AIR HEAVY: dead drop. Throws far"]
		&"dog":
			return ["HEAVY: dig up junk. Charge: rarer", "AIR HEAVY: fetch dive. Good catch"]
		&"donkey":
			return ["Hold HEAVY: soak hits, then BUCK", "Standing still: hard to launch"]
		&"hedgehog":
			return ["Hold HEAVY: roll. Let go to stop", "Spike bomb in air. Ouch to grab"]
		&"fox":
			return ["HEAVY: slip through, kick behind", "Tiptoes over peels and rakes"]
		&"raccoon":
			return ["HEAVY: swipe steals held junk", "Grabs loose junk too. Climbs walls"]
	return []


func _page_modes() -> void:
	var modes := [
		["FREE-FOR-ALL", "Everybody for themselves. Last one standing wins."],
		["PARTY MIX", "A different party mode every single round."],
		["TEAMS", "Red Barn vs Blue Barn. No friendly fire from attacks."],
		["BARNYARD CHAOS", "A random wild rule every round. 15 of them."],
		["GOLDEN EGG", "Hold the golden egg to score. First to 20. Nobody's out."],
		["BARN BALL", "Soccer with animals. Bonk the ball in. First to 3 goals."],
		["HOT POTATO", "One life. A ticking egg sticks to someone. Hit to pass it."],
		["MUD WALLOW", "Sit in the mud alone to score. It moves! Pigs wallow faster."],
	]
	for i in modes.size():
		var m: Array = modes[i]
		var y := 56.0 + i * 23.0
		TextDraw.draw(self, Art.font_big, Vector2(30, y), m[0], 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(30, y + 11.0), m[1], 8, Const.CREAM)


func _page_happenings() -> void:
	var evs := [
		["FARMER'S COMING!", "When he looks, FREEZE. Move and he bags you. Knock others into moving!"],
		["BARN SHUFFLE", "Everybody swaps places. Poof."],
		["DINNER TIME", "The bell drags everyone into one big pile."],
		["KING OF THE HAY", "Stand on the golden hay the longest: extra life and a crown."],
		["CHICKEN CURSE", "Everybody is a chicken for a while. Bawk."],
		["LIGHTS OUT / RAINING COWS", "Hayloft, fair and storm blackouts. Cows fall where shadows grow."],
		["FLOOD / CHICKEN STAMPEDE", "Swim for it. Jump the stampede or get trampled."],
	]
	for i in evs.size():
		var e: Array = evs[i]
		var y := 58.0 + i * 25.0
		TextDraw.draw(self, Art.font_big, Vector2(30, y), e[0], 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(30, y + 11.0), e[1], 8, Const.CREAM)


func _page_junk() -> void:
	var items := [
		["haybale", "HAYBALE", "Heavy shove"], ["pitchfork", "PITCHFORK", "Sticks in walls"],
		["milk_pail", "MILK PAIL", "Slippery splash"], ["egg", "EGG", "Fast, rattles"],
		["pumpkin", "PUMPKIN", "Rolls along"], ["beehive", "BEEHIVE", "Angry bees"],
		["horseshoe", "HORSESHOE", "Comes back"], ["rubber_chicken", "RUBBER CHICKEN", "Confuses"],
		["banana_peel", "BANANA PEEL", "Slip trap"], ["watermelon", "WATERMELON", "Seed burst"],
		["bowling_ball", "BOWLING BALL", "Rolls. STRIKE!"], ["balloon", "BALLOON", "Hold to float"],
		["air_horn", "AIR HORN", "LIGHT to honk"], ["firework", "FIREWORK", "Rockets, boom"],
		["hot_egg", "HOT EGG", "Ticking bomb"], ["golden_egg", "GOLDEN EGG", "Golden Egg mode"],
		["slingshot", "SLINGSHOT", "LIGHT: 6 pebbles"], ["corn_cannon", "CORN CANNON", "LIGHT: popcorn boom"],
		["leaf_blower", "LEAF BLOWER", "Hold LIGHT: whoosh"], ["cream_pie", "CREAM PIE", "Splat. Confused."],
		["lasso", "LASSO", "LIGHT: YOINK!"], ["rake", "RAKE", "Don't step on it"],
	]
	for i in items.size():
		var it: Array = items[i]
		var col := i % 2
		var row := int(i / 2)
		var x := 30.0 + col * 220.0
		var y := 58.0 + row * 16.0
		var t := Art.prop_tex(StringName(it[0]))
		if t != null:
			draw_texture(t, Vector2(x + 8.0 - t.get_width() * 0.5, y - 4.0 - t.get_height() * 0.5))
		TextDraw.draw(self, Art.font_small, Vector2(x + 22.0, y), it[1], 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(x + 110.0, y), it[2], 8, Const.CREAM)


func _page_farms() -> void:
	var farms := [
		["THE BARNYARD", "Tractor on the ground floor. Slippery silo grain."],
		["THE HAYLOFT", "Open pits. Hit the lantern three times to drop it."],
		["THE PIG PEN", "Mud slows everyone but the pig. Watch for the hose."],
		["WINDMILL HILL", "Ride the sails. Wind gusts shove everyone."],
		["THE DUCK POND", "Swim, hop lily pads. A catfish eats swimmers."],
		["THE COUNTY FAIR", "Trampolines, bouncy castle, a prize wheel of chaos."],
		["TORNADO ALLEY", "A twister crawls across and flings everyone."],
		["CROP CIRCLES", "A UFO beams animals up. Keep moving."],
		["THE CHICKEN COOP", "Tight perches. The hens lay eggs into the fight."],
		["THE SILO", "Catwalks over pits. Pouring grain shoves you down."],
		["THE ORCHARD", "Tree branches, a ditch. Don't smack the beehive."],
		["THE HAY WAGON", "On a moving wagon. Duck branches, jump signs."],
		["THE FROZEN POND", "All ice. Icicles drop where they glint."],
		["THE PUMPKIN PATCH", "Giant pumpkins. Crows swoop across in a line."],
	]
	for i in farms.size():
		var f: Array = farms[i]
		var y := 58.0 + i * 13.0
		TextDraw.draw(self, Art.font_small, Vector2(26, y), f[0], 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, Vector2(136, y), f[1], 8, Const.CREAM)
