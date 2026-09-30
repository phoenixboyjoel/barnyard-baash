extends Node
## Texture and font cache. Animal sheets are PNG + JSON pairs made by
## tools/gen_art.py. Skins and the player scarf are applied by a palette-swap
## shader, so every fighter of an animal shares one SpriteFrames.

const ANIMAL_DIR := "res://assets/art/animals/"
const SCARF := Color8(255, 0, 255)
const SCARF_DARK := Color8(170, 0, 170)
const MAX_SWAPS := 24

var font_small: Font
var font_big: Font
var theme: Theme
var fighter_shader: Shader
var _sheets: Dictionary = {}
var _frames_cache: Dictionary = {}
var _tex_cache: Dictionary = {}
var _icon_cache: Dictionary = {}
var white: Texture2D


func _ready() -> void:
	var img := Image.create(1, 1, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	white = ImageTexture.create_from_image(img)
	font_small = _load_font("res://assets/fonts/barnyard_small.ttf")
	font_big = _load_font("res://assets/fonts/barnyard_big.ttf")
	fighter_shader = load("res://src/fighter/fighter.gdshader") as Shader
	theme = Theme.new()
	theme.default_font = font_small
	theme.default_font_size = 8
	theme.set_color("font_color", "Label", Const.CREAM)
	theme.set_color("font_shadow_color", "Label", Color(Const.INK, 0.9))
	theme.set_constant("shadow_offset_x", "Label", 1)
	theme.set_constant("shadow_offset_y", "Label", 1)
	theme.set_constant("line_spacing", "Label", 0)
	get_tree().root.theme = theme


func _load_font(path: String) -> Font:
	if not ResourceLoader.exists(path):
		var f := SystemFont.new()
		f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
		f.hinting = TextServer.HINTING_NONE
		f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
		return f
	var ff := load(path) as FontFile
	if ff == null:
		return ThemeDB.fallback_font
	ff = ff.duplicate() as FontFile
	ff.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	ff.hinting = TextServer.HINTING_NONE
	ff.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	ff.generate_mipmaps = false
	return ff


func tex(path: String) -> Texture2D:
	if _tex_cache.has(path):
		return _tex_cache[path]
	var t: Texture2D = null
	if ResourceLoader.exists(path):
		t = load(path) as Texture2D
	_tex_cache[path] = t
	return t


func ui(tex_name: String) -> Texture2D:
	return tex("res://assets/art/ui/%s.png" % tex_name)


# ---- PixelLab sprites (tools/art/pixellab.py) -------------------------
var _slices: Dictionary = {}


## A sprite made with PixelLab for something the game used to draw with code.
func pl(sprite_name: String) -> Texture2D:
	return tex("res://assets/art/pixellab/%s.png" % sprite_name)


func _slice_meta() -> Dictionary:
	if _slices.is_empty():
		var f := FileAccess.open("res://assets/art/pixellab/slices.json", FileAccess.READ)
		if f != null:
			_slices = JSON.parse_string(f.get_as_text())
		if _slices.is_empty():
			_slices = {"hslice": {}, "nine": {}}
	return _slices


## The grey level (0..1) of a tintable sprite's face, so a tint colour c shows
## as c * face there. 0.0 when the sprite has no tint data.
func tint_face(sprite_name: String) -> float:
	return float(_slice_meta().get("tint_face", {}).get(sprite_name, 0.0))


## Draws a plank sprite stretched to r.size.x: both caps as drawn, the middle
## tiled (never scaled, so pixels stay square). Height is the sprite's own.
## Returns false when the sprite is missing (callers fall back to code).
func draw_hslice(c: CanvasItem, sprite_name: String, r: Rect2, modulate: Color = Color.WHITE) -> bool:
	var t := pl(sprite_name)
	var caps: Array = _slice_meta()["hslice"].get(sprite_name, [])
	if t == null or caps.size() < 2:
		return false
	var h := float(t.get_height())
	var l := float(caps[0])
	var rr := float(caps[1])
	var mid_src := float(t.get_width()) - l - rr
	var y := roundf(r.position.y)
	var x0 := roundf(r.position.x)
	var w := roundf(r.size.x)
	c.draw_texture_rect_region(t, Rect2(x0, y, l, h), Rect2(0, 0, l, h), modulate)
	var x := x0 + l
	var end := x0 + w - rr
	while x < end:
		var seg := minf(mid_src, end - x)
		c.draw_texture_rect_region(t, Rect2(x, y, seg, h), Rect2(l, 0, seg, h), modulate)
		x += seg
	c.draw_texture_rect_region(t, Rect2(end, y, rr, h), Rect2(t.get_width() - rr, 0, rr, h), modulate)
	return true


## Draws a 9-slice frame sprite over r: corners as drawn, edges and centre
## tiled. Returns false when the sprite is missing.
func draw_nine(c: CanvasItem, sprite_name: String, r: Rect2, modulate: Color = Color.WHITE, centre: bool = true) -> bool:
	var t := pl(sprite_name)
	var m: Array = _slice_meta()["nine"].get(sprite_name, [])
	if t == null or m.size() < 4:
		return false
	var tw := float(t.get_width())
	var th := float(t.get_height())
	var ml := float(m[0])
	var mt := float(m[1])
	var mr := float(m[2])
	var mb := float(m[3])
	var rx := roundf(r.position.x)
	var ry := roundf(r.position.y)
	var rw := roundf(r.size.x)
	var rh := roundf(r.size.y)
	# columns and rows of (dest start, dest size, src start, src size), middle tiled
	var cols := _tiles(rx, rw, ml, mr, tw)
	var rows := _tiles(ry, rh, mt, mb, th)
	for ci in cols.size():
		for ri in rows.size():
			var cc: Array = cols[ci]
			var rc: Array = rows[ri]
			if not centre and int(cc[4]) == 1 and int(rc[4]) == 1:
				continue
			c.draw_texture_rect_region(t, Rect2(cc[0], rc[0], cc[1], rc[1]), Rect2(cc[2], rc[2], cc[3], rc[3]), modulate)
	return true


func _tiles(start: float, size: float, a: float, b: float, src: float) -> Array:
	var out: Array = [[start, a, 0.0, a, 0]]
	var mid := src - a - b
	var x := start + a
	var end := start + size - b
	while x < end:
		var seg := minf(mid, end - x)
		out.append([x, seg, a, seg, 1])
		x += seg
	out.append([end, b, src - b, b, 2])
	return out


func prop_tex(kind: StringName) -> Texture2D:
	return tex("res://assets/art/props/%s.png" % kind)


var _hats: Array = []
var _hats_loaded := false


## [{"id", "name", "anchor": [x, y]}...] from tools/art/hats.py; "" means no hat.
func hats() -> Array:
	if not _hats_loaded:
		_hats_loaded = true
		var path := "res://assets/art/hats/hats.json"
		if FileAccess.file_exists(path):
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
			if typeof(parsed) == TYPE_ARRAY:
				_hats = parsed
	return _hats


func hat_ids() -> Array[String]:
	var out: Array[String] = [""]
	for h in hats():
		out.append(str((h as Dictionary).get("id", "")))
	return out


func hat_tex(hat_id: String) -> Texture2D:
	if hat_id == "":
		return null
	return tex("res://assets/art/hats/%s.png" % hat_id)


func hat_anchor(hat_id: String) -> Vector2:
	for h in hats():
		var d: Dictionary = h
		if str(d.get("id", "")) == hat_id:
			var an: Array = d.get("anchor", [0, 0])
			return Vector2(float(an[0]), float(an[1]))
	return Vector2.ZERO


func hat_name(hat_id: String) -> String:
	if hat_id == "":
		return "NO HAT"
	for h in hats():
		var d: Dictionary = h
		if str(d.get("id", "")) == hat_id:
			return str(d.get("name", hat_id))
	return hat_id.to_upper()


# ---------------------------------------------------------------- animals

func sheet(animal: StringName) -> Dictionary:
	if _sheets.has(animal):
		return _sheets[animal]
	var data := {}
	var json_path := ANIMAL_DIR + str(animal) + ".json"
	var png_path := ANIMAL_DIR + str(animal) + ".png"
	if FileAccess.file_exists(json_path) and ResourceLoader.exists(png_path):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(json_path))
		if typeof(parsed) == TYPE_DICTIONARY:
			data = parsed
			data["texture"] = load(png_path) as Texture2D
	_sheets[animal] = data
	return data


func has_sheet(animal: StringName) -> bool:
	return not sheet(animal).is_empty()


func skin_count(animal: StringName) -> int:
	var skins: Array = sheet(animal).get("skins", [])
	return maxi(1, skins.size())


func skin_name(animal: StringName, skin: int) -> String:
	var skins: Array = sheet(animal).get("skins", [])
	if skins.is_empty():
		return "CLASSIC"
	return str((skins[skin % skins.size()] as Dictionary).get("name", "CLASSIC"))


## The hat a look comes with ("" for most), e.g. the fox's Keytar Queen
## look wears the rocker mane.
func skin_hat(animal: StringName, skin: int) -> String:
	var skins: Array = sheet(animal).get("skins", [])
	if skins.is_empty():
		return ""
	return str((skins[skin % skins.size()] as Dictionary).get("hat", ""))


func sheet_origin(animal: StringName) -> Vector2:
	var o: Array = sheet(animal).get("origin", [24, 36])
	return Vector2(float(o[0]), float(o[1]))


func sheet_cell(animal: StringName) -> Vector2:
	var c: Array = sheet(animal).get("cell", [48, 40])
	return Vector2(float(c[0]), float(c[1]))


func fighter_frames(animal: StringName) -> SpriteFrames:
	if _frames_cache.has(animal):
		return _frames_cache[animal]
	var s := sheet(animal)
	var sf := SpriteFrames.new()
	if s.is_empty():
		_frames_cache[animal] = sf
		return sf
	var atlas: Texture2D = s["texture"]
	var cell := sheet_cell(animal)
	var cw := int(cell.x)
	var ch := int(cell.y)
	var cols := int(atlas.get_width() / cw)
	if sf.has_animation(&"default"):
		sf.remove_animation(&"default")
	var anims: Dictionary = s.get("anims", {})
	for anim_name in anims:
		var a: Dictionary = anims[anim_name]
		var sn := StringName(anim_name)
		sf.add_animation(sn)
		sf.set_animation_speed(sn, float(a.get("fps", 8)))
		sf.set_animation_loop(sn, bool(a.get("loop", true)))
		for idx in a.get("frames", []):
			var at := AtlasTexture.new()
			at.atlas = atlas
			var fi := int(idx)
			at.region = Rect2((fi % cols) * cw, int(fi / cols) * ch, cw, ch)
			sf.add_frame(sn, at)
	_frames_cache[animal] = sf
	return sf


## Palette pairs for the swap shader: skin remap plus the scarf colours.
func swap_colors(animal: StringName, skin: int, scarf: Color, scarf_dark: Color) -> Array[PackedColorArray]:
	var from := PackedColorArray()
	var to := PackedColorArray()
	var skins: Array = sheet(animal).get("skins", [])
	if not skins.is_empty():
		var sk: Dictionary = skins[skin % skins.size()]
		var src: Array = sk.get("from", [])
		var dst: Array = sk.get("to", [])
		for i in mini(src.size(), dst.size()):
			if from.size() >= MAX_SWAPS - 2:
				break
			from.append(Color(str(src[i])))
			to.append(Color(str(dst[i])))
	from.append(SCARF)
	to.append(scarf)
	from.append(SCARF_DARK)
	to.append(scarf_dark)
	while from.size() < MAX_SWAPS:
		from.append(Color(0, 0, 0, 0))
		to.append(Color(0, 0, 0, 0))
	return [from, to]


func make_fighter_material(animal: StringName, skin: int, scarf: Color, scarf_dark: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = fighter_shader
	var pairs := swap_colors(animal, skin, scarf, scarf_dark)
	m.set_shader_parameter("swap_from", pairs[0])
	m.set_shader_parameter("swap_to", pairs[1])
	m.set_shader_parameter("flash", 0.0)
	m.set_shader_parameter("outline_color", Color(0, 0, 0, 0))
	return m


## Where an animal's head is in its idle frame (cell coordinates), from the
## per-frame hat anchors the generator exports: a size.x by size.y box around
## the head, raised by lift px (for showing a hat on it). Callers clip it to
## the cell with head_draw().
func head_box(animal: StringName, size: Vector2 = Vector2(24, 24), lift: float = 0.0) -> Rect2:
	var hp := head_point(animal)
	# the face sits right of the hat point (animals face right)
	return Rect2(roundf(hp.x - size.x * 0.42), roundf(hp.y - 5.0 - lift), size.x, size.y)


## The top of the head in the idle frame (where a hat sits), cell coordinates.
func head_point(animal: StringName) -> Vector2:
	var s := sheet(animal)
	var anims: Dictionary = s.get("anims", {})
	var hat: Array = s.get("hat", [])
	var gi := 0
	if anims.has("idle"):
		var fr: Array = (anims["idle"] as Dictionary).get("frames", [0])
		gi = int(fr[0]) if not fr.is_empty() else 0
	if gi < hat.size():
		var h: Array = hat[gi]
		return Vector2(float(h[0]), float(h[1]))
	return sheet_origin(animal) + Vector2(8, -22)


## Draws the part of icon (a whole idle cell) inside box, with box's top-left
## at pos, clipped to the cell so nothing outside it smears in.
func head_draw(c: CanvasItem, icon: Texture2D, box: Rect2, pos: Vector2, modulate: Color = Color.WHITE) -> void:
	if icon == null:
		return
	var src := box.intersection(Rect2(Vector2.ZERO, icon.get_size()))
	if src.size.x <= 0.0 or src.size.y <= 0.0:
		return
	c.draw_texture_rect_region(icon, Rect2(pos + src.position - box.position, src.size), src, modulate)


## Draws tex with its top-left at pos, cut to the clip rect.
func draw_clipped(c: CanvasItem, tex: Texture2D, pos: Vector2, clip: Rect2, modulate: Color = Color.WHITE) -> void:
	if tex == null:
		return
	var dest := Rect2(pos, tex.get_size()).intersection(clip)
	if dest.size.x <= 0.0 or dest.size.y <= 0.0:
		return
	c.draw_texture_rect_region(tex, dest, Rect2(dest.position - pos, dest.size), modulate)


## One recoloured frame as a standalone texture, for portraits and icons.
func animal_icon(animal: StringName, skin: int = 0, anim: StringName = &"idle", scarf: Color = Color("c9c9c9")) -> Texture2D:
	var key := "%s|%d|%s|%s" % [animal, skin, anim, scarf.to_html()]
	if _icon_cache.has(key):
		return _icon_cache[key]
	var sf := fighter_frames(animal)
	if not sf.has_animation(anim) or sf.get_frame_count(anim) == 0:
		return null
	var at := sf.get_frame_texture(anim, 0) as AtlasTexture
	var img := at.atlas.get_image().get_region(Rect2i(at.region))
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var pairs := swap_colors(animal, skin, scarf, scarf.darkened(0.4))
	var remap := {}
	for i in pairs[0].size():
		if pairs[0][i].a > 0.0:
			remap[pairs[0][i].to_rgba32()] = pairs[1][i]
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			if c.a > 0.0 and remap.has(c.to_rgba32()):
				img.set_pixel(x, y, remap[c.to_rgba32()])
	var t := ImageTexture.create_from_image(img)
	_icon_cache[key] = t
	return t
