class_name UiKit
extends RefCounted
## Shared drawing helpers for menus: button glyphs per device, panels,
## option rows and animal preview sprites.

const PAD_COLORS := {"A": Color("3fc35a"), "B": Color("e8413c"), "X": Color("3d86ee"), "Y": Color("f2c230")}


static func glyph_label(device: String, action: String) -> String:
	if device == Controls.KB1:
		# the keys under the hand this player is using
		var keys := ["L", "J", "K"]
		if Controls.kb2_in_use:
			keys = ["F", "G", "H"]
		elif Controls.kb1_arrows:
			keys = ["C", "Z", "X"]
		return {"jump": "SPACE", "grab": keys[0], "light": keys[1], "heavy": keys[2], "confirm": "ENTER", "back": "ESC", "start": "ESC", "alt1": keys[1], "alt2": keys[2]}.get(action, "?")
	if device == Controls.KB2:
		return {"jump": "/", "grab": ",", "light": ".", "heavy": "M", "confirm": "/", "back": ",", "start": "-", "alt1": ".", "alt2": "M"}.get(action, "?")
	return {"jump": "A", "grab": "B", "light": "X", "heavy": "Y", "confirm": "A", "back": "B", "start": "START", "alt1": "X", "alt2": "Y"}.get(action, "?")


## Draws a button glyph with its baseline at pos. Returns its width.
static func glyph(canvas: CanvasItem, pos: Vector2, device: String, action: String) -> float:
	var label := glyph_label(device, action)
	var font := Art.font_small
	if not device.begins_with("kb") and PAD_COLORS.has(label):
		var c := pos + Vector2(4, -3)
		canvas.draw_circle(c, 5.0, Const.INK)
		canvas.draw_circle(c, 4.0, PAD_COLORS[label])
		TextDraw.draw(canvas, font, c + Vector2(-2, 3), label, 8, Color.WHITE, Color(0, 0, 0, 0))
		return 10.0
	var w := maxf(8.0, TextDraw.width(font, label, 8) + 4.0)
	var r := Rect2(pos + Vector2(0, -8), Vector2(w, 10))
	canvas.draw_rect(r.grow(1.0), Const.INK)
	canvas.draw_rect(r, Color("e8e2d4"))
	canvas.draw_rect(Rect2(r.position + Vector2(0, r.size.y - 2), Vector2(r.size.x, 2)), Color("a8a296"))
	TextDraw.draw(canvas, font, pos + Vector2(2, 0), label, 8, Const.INK, Color(0, 0, 0, 0))
	return w + 2.0


## "[glyph] text" hint. Returns the width used.
static func hint(canvas: CanvasItem, pos: Vector2, device: String, action: String, text: String, col: Color = Const.CREAM) -> float:
	var w := glyph(canvas, pos, device, action)
	TextDraw.draw(canvas, Art.font_small, pos + Vector2(w + 2, 0), text, 8, col)
	return w + 4.0 + TextDraw.width(Art.font_small, text, 8)


static func generic_hint(canvas: CanvasItem, pos: Vector2, pad_label: String, key_label: String, text: String, col: Color = Const.CREAM) -> float:
	var x := pos.x
	var font := Art.font_small
	var c := Vector2(x + 4, pos.y - 3)
	canvas.draw_circle(c, 5.0, Const.INK)
	canvas.draw_circle(c, 4.0, PAD_COLORS.get(pad_label, Color("888888")))
	TextDraw.draw(canvas, font, c + Vector2(-2, 3), pad_label, 8, Color.WHITE, Color(0, 0, 0, 0))
	x += 11.0
	TextDraw.draw(canvas, font, Vector2(x, pos.y), "/", 8, Const.CREAM)
	x += 6.0
	var w := maxf(8.0, TextDraw.width(font, key_label, 8) + 4.0)
	var r := Rect2(Vector2(x, pos.y - 8), Vector2(w, 10))
	canvas.draw_rect(r.grow(1.0), Const.INK)
	canvas.draw_rect(r, Color("e8e2d4"))
	TextDraw.draw(canvas, font, Vector2(x + 2, pos.y), key_label, 8, Const.INK, Color(0, 0, 0, 0))
	x += w + 4.0
	TextDraw.draw(canvas, font, Vector2(x, pos.y), text, 8, col)
	return x + TextDraw.width(font, text, 8) - pos.x


static func make_animal_sprite(parent: Node, animal: StringName, skin: int, scarf: Color, anim: StringName = &"idle") -> AnimatedSprite2D:
	var s := AnimatedSprite2D.new()
	s.sprite_frames = Art.fighter_frames(animal)
	s.centered = false
	s.offset = -Art.sheet_origin(animal)
	s.material = Art.make_fighter_material(animal, skin, scarf, scarf.darkened(0.45))
	parent.add_child(s)
	if s.sprite_frames.has_animation(anim):
		s.play(anim)
	return s


static func restyle_animal_sprite(s: AnimatedSprite2D, animal: StringName, skin: int, scarf: Color) -> void:
	s.sprite_frames = Art.fighter_frames(animal)
	s.offset = -Art.sheet_origin(animal)
	s.material = Art.make_fighter_material(animal, skin, scarf, scarf.darkened(0.45))


static func stat_bar(canvas: CanvasItem, pos: Vector2, label: String, value: int, col: Color) -> void:
	TextDraw.draw(canvas, Art.font_small, pos, label, 8, Color(Const.CREAM, 0.8))
	for i in 5:
		var r := Rect2(pos + Vector2(34 + i * 7, -6), Vector2(5, 4))
		canvas.draw_rect(r.grow(1.0), Const.INK)
		canvas.draw_rect(r, col if i < value else Color(1, 1, 1, 0.12))


static func sky_backdrop(canvas: CanvasItem, top: Color, bottom: Color) -> void:
	var steps := 16
	for s in steps:
		canvas.draw_rect(Rect2(0, s * Const.VIEW.y / steps, Const.VIEW.x, Const.VIEW.y / steps + 1.0), top.lerp(bottom, float(s) / float(steps - 1)))


static func option_row(canvas: CanvasItem, y: float, label: String, value: String, selected: bool, x0: float = 110.0, x1: float = 370.0) -> void:
	var font := Art.font_small
	if selected:
		canvas.draw_rect(Rect2(x0 - 6, y - 9, x1 - x0 + 12, 12), Color(Const.GOLD, 0.22))
		canvas.draw_rect(Rect2(x0 - 6, y - 9, 2, 12), Const.GOLD)
	TextDraw.draw(canvas, font, Vector2(x0, y), label, 8, Const.GOLD if selected else Const.CREAM)
	var vw := TextDraw.width(font, value, 8)
	var vx := x1 - vw
	TextDraw.draw(canvas, font, Vector2(vx, y), value, 8, Color.WHITE if selected else Color(Const.CREAM, 0.85))
	if selected:
		TextDraw.draw(canvas, font, Vector2(vx - 9, y), "<", 8, Const.GOLD)
		TextDraw.draw(canvas, font, Vector2(x1 + 3, y), ">", 8, Const.GOLD)
