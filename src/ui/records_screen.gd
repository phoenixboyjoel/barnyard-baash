extends Node2D
## Barn Records: lifetime counts from every match with at least one human.

var _sprites: Array[HattedSprite] = []
var _t := 0.0


func _ready() -> void:
	Audio.music("music_lobby")
	for i in Const.ANIMALS.size():
		var s := HattedSprite.new()
		add_child(s)
		s.style(Const.ANIMALS[i], 0, Const.PLAYER_COLORS[i % 4], "")
		s.position = _cell(i) + Vector2(24, 26)
		s.z_index = 5
		_sprites.append(s)


## Twenty animals in a 5 x 4 grid.
func _cell(i: int) -> Vector2:
	return Vector2(22 + (i % 5) * 88, 32 + int(i / 5) * 40)


func _process(delta: float) -> void:
	_t += delta
	if Controls.menu_any(Controls.M.BACK) or Controls.menu_any(Controls.M.CONFIRM):
		Audio.sfx("ui_back")
		Game.go(&"title")
		return
	queue_redraw()


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("3a2a1a"), Color("7a4a2a"))
	TextDraw.centered(self, Art.font_big, 240.0, 22.0, "BARN RECORDS", 16, Const.GOLD)
	var rec := Game.records
	var wins: Dictionary = rec.get("animal_wins", {})
	var plays: Dictionary = rec.get("animal_plays", {})
	var best_id := ""
	var best_w := -1
	for i in Const.ANIMALS.size():
		var id := str(Const.ANIMALS[i])
		var c := _cell(i)
		var r := Rect2(c, Vector2(84, 37))
		TextDraw.panel(self, r, Color(Const.INK, 0.6), Color(Const.CREAM, 0.5))
		var w := int(wins.get(id, 0))
		var pl := int(plays.get(id, 0))
		if w > best_w:
			best_w = w
			best_id = id
		TextDraw.draw(self, Art.font_small, c + Vector2(52, 12), "%d W" % w, 8, Const.GOLD)
		TextDraw.draw(self, Art.font_small, c + Vector2(52, 22), "%d P" % pl, 8, Const.CREAM)
		TextDraw.draw(self, Art.font_small, c + Vector2(4, 35), Animals.get_def(Const.ANIMALS[i]).display_name, 8, Color(Const.CREAM, 0.8))
	var lines := [
		"MATCHES PLAYED: %d" % int(rec.get("matches", 0)),
		"ROUNDS PLAYED: %d" % int(rec.get("rounds", 0)),
		"ANIMALS LAUNCHED OFF THE FARM: %d" % int(rec.get("falls", 0)),
		"WALKED OFF ALL BY THEMSELVES: %d" % int(rec.get("self_kos", 0)),
		"GOALS SCORED: %d" % int(rec.get("goals", 0)),
		"BIGGEST HIT: %d" % int(rec.get("biggest_hit", 0)),
	]
	for k in lines.size():
		var col := k % 2
		var row := int(k / 2)
		TextDraw.draw(self, Art.font_small, Vector2(28 + col * 224, 202 + row * 12), lines[k], 8, Const.CREAM)
	if best_w > 0:
		TextDraw.centered(self, Art.font_small, 240.0, 244.0, "FARM FAVORITE: %s" % Animals.get_def(StringName(best_id)).display_name, 8, Const.GOLD)
	TextDraw.centered(self, Art.font_small, 240.0, 258.0, "B / ESC back", 8, Color(Const.CREAM, 0.7))
