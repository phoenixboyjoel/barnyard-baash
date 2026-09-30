class_name TextDraw
extends RefCounted
## Pixel text with a hard 1-px outline, drawn into any CanvasItem.

const OFFSETS: Array[Vector2] = [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]


static func width(font: Font, text: String, size: int) -> float:
	return font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x


static func draw(canvas: CanvasItem, font: Font, pos: Vector2, text: String, size: int, color: Color, outline: Color = Const.INK, thick: int = 1) -> void:
	var p := pos.round()
	if outline.a > 0.0:
		for o in OFFSETS:
			canvas.draw_string(font, p + o * thick, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, outline)
		if thick > 1:
			for o in OFFSETS:
				canvas.draw_string(font, p + o, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, outline)
	canvas.draw_string(font, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)


static func centered(canvas: CanvasItem, font: Font, center_x: float, baseline_y: float, text: String, size: int, color: Color, outline: Color = Const.INK, thick: int = 1) -> void:
	var w := width(font, text, size)
	draw(canvas, font, Vector2(center_x - w * 0.5, baseline_y), text, size, color, outline, thick)


## Panels big enough to carry it get the PixelLab barn-wood frame
## (assets/art/pixellab/panel_thin.png), drawn just outside r so contents keep
## their room; a 1-px line in the border colour stays inside so player-coloured
## panels still read as theirs. Small panels keep the flat look.
const FRAME_MIN := Vector2(80, 40)
const FRAME_OUT := 6.0


static func panel(canvas: CanvasItem, r: Rect2, fill: Color, border: Color = Const.INK, light: Color = Color(1, 1, 1, 0.18)) -> void:
	if r.size.x >= FRAME_MIN.x and r.size.y >= FRAME_MIN.y:
		canvas.draw_rect(r, fill)
		if Art.draw_nine(canvas, "panel_thin", r.grow(FRAME_OUT), Color.WHITE, false):
			if border != Const.INK and border != Const.CREAM:
				canvas.draw_rect(r.grow(-1.0), Color(border, 0.9), false, 1.0)
			return
	canvas.draw_rect(r.grow(1.0), border)
	canvas.draw_rect(r, fill)
	canvas.draw_rect(Rect2(r.position, Vector2(r.size.x, 1.0)), light)
