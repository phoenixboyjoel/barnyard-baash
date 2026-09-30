class_name StageArt
extends RefCounted
## Draws terrain blocks. Uses the 8x8 tileset from tools/gen_art.py when it
## exists, otherwise flat pixel shading so the game is playable without art.

const TILE := 8
static var _tiles: Texture2D = null
static var _index: Dictionary = {}
static var _loaded := false

const FALLBACK := {
	"grass": [Color("5fb043"), Color("8a5a36"), Color("6b4128")],
	"dirt": [Color("9a6a40"), Color("8a5a36"), Color("6b4128")],
	"mud": [Color("7a5234"), Color("6b4128"), Color("4e2e1c")],
	"wood": [Color("c8874a"), Color("a0663a"), Color("6e4020")],
	"beam": [Color("9c6a3c"), Color("7a4e2a"), Color("4e3018")],
	"hay": [Color("f0cf5a"), Color("d9a93a"), Color("a67a22")],
	"stone": [Color("a7a9b3"), Color("868894"), Color("5c5e6a")],
	"fence": [Color("e8d8b8"), Color("c9b48c"), Color("8e7650")],
	"roof": [Color("c0463a"), Color("9a3228"), Color("6a2018")],
	"planks": [Color("b07a44"), Color("8e5c32"), Color("5e3a1e")],
	"trough": [Color("a0663a"), Color("7e4e2c"), Color("4e2e18")],
}


static func _load() -> void:
	if _loaded:
		return
	_loaded = true
	if ResourceLoader.exists("res://assets/art/stages/tiles.png") and FileAccess.file_exists("res://assets/art/stages/tiles.json"):
		_tiles = load("res://assets/art/stages/tiles.png") as Texture2D
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/art/stages/tiles.json"))
		if typeof(parsed) == TYPE_DICTIONARY:
			_index = parsed


static func _tile(canvas: CanvasItem, style: String, part: String, pos: Vector2, variant: int) -> bool:
	var key := "%s_%s" % [style, part]
	if not _index.has(key):
		return false
	var list: Array = _index[key]
	var cell: Array = list[variant % list.size()]
	canvas.draw_texture_rect_region(_tiles, Rect2(pos, Vector2(TILE, TILE)), Rect2(float(cell[0]) * TILE, float(cell[1]) * TILE, TILE, TILE))
	return true


static func draw_block(canvas: CanvasItem, r: Rect2, style: String, one_way: bool) -> void:
	# "none": the stage draws this block itself (the Pumpkin Patch's giant pumpkins)
	if style == "none":
		return
	_load()
	if _tiles != null and _index.has("%s_top" % style):
		if one_way:
			_draw_plank_tiles(canvas, r, style)
		else:
			_draw_solid_tiles(canvas, r, style)
		return
	var cols: Array = FALLBACK.get(style, FALLBACK["dirt"])
	if one_way:
		canvas.draw_rect(Rect2(r.position.x, r.position.y, r.size.x, 5.0), Const.INK)
		canvas.draw_rect(Rect2(r.position.x + 1.0, r.position.y + 1.0, r.size.x - 2.0, 2.0), cols[0])
		canvas.draw_rect(Rect2(r.position.x + 1.0, r.position.y + 3.0, r.size.x - 2.0, 1.0), cols[1])
		var x := r.position.x + 6.0
		while x < r.end.x - 4.0:
			canvas.draw_rect(Rect2(x, r.position.y + 1.0, 1.0, 3.0), cols[2])
			x += 12.0
		return
	canvas.draw_rect(r, cols[1])
	canvas.draw_rect(Rect2(r.position.x, r.position.y, r.size.x, 4.0), cols[0])
	canvas.draw_rect(Rect2(r.position.x, r.position.y + 4.0, r.size.x, 1.0), cols[2])
	canvas.draw_rect(Rect2(r.position.x, r.position.y, 1.0, r.size.y), Color(Const.INK, 0.6))
	canvas.draw_rect(Rect2(r.end.x - 1.0, r.position.y, 1.0, r.size.y), Color(Const.INK, 0.6))


static func _draw_plank_tiles(canvas: CanvasItem, r: Rect2, style: String) -> void:
	var n := maxi(1, int(round(r.size.x / TILE)))
	for i in n:
		var part := "top"
		if i == 0:
			part = "left"
		elif i == n - 1:
			part = "right"
		if not _tile(canvas, style, part, Vector2(r.position.x + i * TILE, r.position.y - 1.0), i):
			_tile(canvas, style, "top", Vector2(r.position.x + i * TILE, r.position.y - 1.0), i)


static func _draw_solid_tiles(canvas: CanvasItem, r: Rect2, style: String) -> void:
	var nx := maxi(1, int(ceil(r.size.x / TILE)))
	var ny := maxi(1, int(ceil(r.size.y / TILE)))
	for j in ny:
		for i in nx:
			var part := "fill"
			if j == 0:
				part = "top"
				if i == 0:
					part = "topleft"
				elif i == nx - 1:
					part = "topright"
			elif i == 0:
				part = "left"
			elif i == nx - 1:
				part = "right"
			var pos := Vector2(r.position.x + i * TILE, r.position.y + j * TILE)
			var v := (i * 7 + j * 13) % 97
			if not _tile(canvas, style, part, pos, v):
				_tile(canvas, style, "fill", pos, v)
