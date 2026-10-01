class_name FxLayer
extends Node2D
## Cheap pixel particles, afterimages, impact words and KO blasts, all drawn
## in one _draw call. Everything snaps to whole pixels.

class P:
	var pos: Vector2
	var vel: Vector2
	var grav: float
	var drag: float
	var life: float
	var max_life: float
	var size: Vector2
	var color: Color
	var fade: bool = true
	var shrink: bool = false

class Word:
	var pos: Vector2
	var text: String
	var color: Color
	var life: float
	var max_life: float
	var big: bool
	var vy: float

class Ghost:
	var tex: Texture2D
	var pos: Vector2
	var offset: Vector2
	var rot: float
	var flip: bool
	var color: Color
	var life: float

class Beam:
	var pos: Vector2
	var dir: Vector2
	var color: Color
	var life: float
	var max_life: float

class Flyer:
	var tex: Texture2D
	var pos: Vector2
	var vel: Vector2
	var rot: float
	var spin: float
	var life: float
	var offset: Vector2

class Ring:
	var pos: Vector2
	var radius: float
	var color: Color
	var life: float
	var max_life: float

const MAX_P := 700
const WORDS_LIGHT := ["BOP!", "POK!", "BONK!"]
const WORDS_HEAVY := ["WHAM!", "THWACK!", "KAPOW!", "BAASH!", "WALLOP!", "SMACK!"]

var _ps: Array[P] = []
var _words: Array[Word] = []
var _ghosts: Array[Ghost] = []
var _beams: Array[Beam] = []
var _rings: Array[Ring] = []
var _flyers: Array[Flyer] = []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	z_index = 40


func _add(pos: Vector2, vel: Vector2, life: float, size: Vector2, color: Color, grav: float = 0.0, drag: float = 0.0) -> P:
	if _ps.size() >= MAX_P:
		_ps.pop_front()
	var p := P.new()
	p.pos = pos
	p.vel = vel
	p.life = life
	p.max_life = life
	p.size = size
	p.color = color
	p.grav = grav
	p.drag = drag
	_ps.append(p)
	return p


func _rv(speed_min: float, speed_max: float, ang_min: float = 0.0, ang_max: float = TAU) -> Vector2:
	var a := _rng.randf_range(ang_min, ang_max)
	return Vector2(cos(a), sin(a)) * _rng.randf_range(speed_min, speed_max)


func dust(pos: Vector2, count: int) -> void:
	if not Net.cos("F", &"dust", [pos, count]):
		return
	for i in count:
		var v := Vector2(_rng.randf_range(-40.0, 40.0), _rng.randf_range(-30.0, -5.0))
		var c := Color(0.86, 0.78, 0.62, 0.9) if _rng.randf() < 0.7 else Color(0.7, 0.6, 0.45, 0.9)
		var p := _add(pos + Vector2(_rng.randf_range(-4, 4), -1), v, _rng.randf_range(0.25, 0.5), Vector2(2, 2), c, -20.0, 2.5)
		p.shrink = true


func puff_ring(pos: Vector2, color: Color, feathery: bool) -> void:
	if not Net.cos("F", &"puff_ring", [pos, color, feathery]):
		return
	for i in 8:
		var a := i * TAU / 8.0
		var v := Vector2(cos(a) * 50.0, sin(a) * 18.0 + 10.0)
		_add(pos + Vector2(0, -2), v, 0.25, Vector2(2, 1), color, 0.0, 4.0)
	if feathery:
		feathers(pos + Vector2(0, -6), 2)


func feathers(pos: Vector2, count: int) -> void:
	if not Net.cos("F", &"feathers", [pos, count]):
		return
	for i in count:
		var p := _add(pos, _rv(20.0, 60.0, PI, TAU), _rng.randf_range(0.6, 1.0), Vector2(2, 1), Color("fff8ea"), 60.0, 3.0)
		p.fade = true


func hay(pos: Vector2, count: int) -> void:
	if not Net.cos("F", &"hay", [pos, count]):
		return
	for i in count:
		var c := Color("e8c25a") if _rng.randf() < 0.6 else Color("c79a35")
		_add(pos, _rv(40.0, 140.0, PI * 1.05, PI * 1.95), _rng.randf_range(0.5, 0.9), Vector2(_rng.randi_range(1, 3), 1), c, 260.0, 1.0)


func splash(pos: Vector2, color: Color, count: int) -> void:
	if not Net.cos("F", &"splash", [pos, color, count]):
		return
	for i in count:
		_add(pos, _rv(40.0, 150.0, PI * 1.1, PI * 1.9), _rng.randf_range(0.35, 0.6), Vector2(2, 2), color, 420.0, 0.5)


func chunks(pos: Vector2, color: Color, count: int) -> void:
	if not Net.cos("F", &"chunks", [pos, color, count]):
		return
	for i in count:
		var c := color.darkened(_rng.randf_range(0.0, 0.3))
		_add(pos, _rv(60.0, 160.0, PI * 1.1, PI * 1.9), _rng.randf_range(0.5, 0.8), Vector2(3, 2), c, 480.0, 0.3)


func poof(pos: Vector2) -> void:
	if not Net.cos("F", &"poof", [pos]):
		return
	for i in 10:
		var p := _add(pos, _rv(15.0, 45.0), _rng.randf_range(0.3, 0.5), Vector2(3, 3), Color(1, 1, 1, 0.85), -10.0, 3.0)
		p.shrink = true


func sparkle(pos: Vector2, color: Color) -> void:
	if not Net.cos("F", &"sparkle", [pos, color]):
		return
	for i in 6:
		_add(pos, _rv(30.0, 70.0), 0.35, Vector2(1, 1), color, 0.0, 3.0)


func stars(pos: Vector2) -> void:
	if not Net.cos("F", &"stars", [pos]):
		return
	for i in 5:
		_add(pos, _rv(30.0, 80.0, PI * 1.1, PI * 1.9), 0.5, Vector2(2, 2), Const.GOLD, 200.0, 1.0)


func hit_spark(pos: Vector2, heavy: bool, color: Color) -> void:
	if not Net.cos("F", &"hit_spark", [pos, heavy, color]):
		return
	var n := 12 if heavy else 6
	for i in n:
		var c := Color.WHITE if i % 2 == 0 else color.lightened(0.3)
		var p := _add(pos, _rv(90.0 if heavy else 60.0, 240.0 if heavy else 140.0), _rng.randf_range(0.12, 0.25), Vector2(2, 2) if heavy else Vector2(1, 1), c, 0.0, 6.0)
		p.shrink = heavy
	ring(pos, 10.0 if heavy else 6.0, Color.WHITE)


func ring(pos: Vector2, radius: float, color: Color) -> void:
	if not Net.cos("F", &"ring", [pos, radius, color]):
		return
	var r := Ring.new()
	r.pos = pos
	r.radius = radius
	r.color = color
	r.life = 0.22
	r.max_life = 0.22
	_rings.append(r)


func text_pop(pos: Vector2, text: String, color: Color, big: bool = false) -> void:
	if not Net.cos("F", &"text_pop", [pos, text, color, big]):
		return
	var w := Word.new()
	w.pos = pos
	w.text = text
	w.color = color
	w.life = 0.9
	w.max_life = 0.9
	w.big = big
	w.vy = -26.0
	_words.append(w)
	if _words.size() > 10:
		_words.pop_front()


func impact_word(pos: Vector2, speed: float) -> void:
	if not Net.cos("F", &"impact_word", [pos, speed]):
		return
	if speed < 260.0:
		return
	var word: String = WORDS_HEAVY[_rng.randi() % WORDS_HEAVY.size()] if speed > 380.0 else WORDS_LIGHT[_rng.randi() % WORDS_LIGHT.size()]
	text_pop(pos + Vector2(0, -8), word, Color("fff27a") if speed > 450.0 else Const.CREAM, speed > 450.0)


func ghost(tex: Texture2D, pos: Vector2, offset: Vector2, rot: float, flip: bool, color: Color) -> void:
	var g := Ghost.new()
	g.tex = tex
	g.pos = pos
	g.offset = offset
	g.rot = rot
	g.flip = flip
	g.color = color
	g.life = 0.18
	_ghosts.append(g)
	if _ghosts.size() > 40:
		_ghosts.pop_front()


func ko_blast(pos: Vector2, dir: Vector2, color: Color) -> void:
	if not Net.cos("F", &"ko_blast", [pos, dir, color]):
		return
	var b := Beam.new()
	b.pos = pos
	b.dir = dir.normalized()
	b.color = color
	b.life = 0.55
	b.max_life = 0.55
	_beams.append(b)
	for i in 30:
		var a := dir.angle() + _rng.randf_range(-0.9, 0.9)
		var v := Vector2(cos(a), sin(a)) * _rng.randf_range(80.0, 320.0)
		var c := color if i % 3 else Color.WHITE
		var p := _add(pos, v, _rng.randf_range(0.3, 0.7), Vector2(3, 3) if i % 4 == 0 else Vector2(2, 2), c, 0.0, 2.5)
		p.shrink = true
	ring(pos, 22.0, color)


func honk_waves(pos: Vector2, dir: int) -> void:
	if not Net.cos("F", &"honk_waves", [pos, dir]):
		return
	for i in 3:
		var r := Ring.new()
		r.pos = pos + Vector2(dir * i * 7.0, 0.0)
		r.radius = 6.0 + i * 5.0
		r.color = Color.WHITE
		r.life = 0.25 + i * 0.07
		r.max_life = r.life
		_rings.append(r)
	for i in 8:
		var a := (0.0 if dir > 0 else PI) + randf_range(-0.5, 0.5)
		_add(pos, Vector2(cos(a), sin(a)) * randf_range(120.0, 220.0), 0.25, Vector2(2, 1), Color(1, 1, 1, 0.9), 0.0, 4.0)


## The sheep's lullaby: soft blue rings and drifting music notes.
func sleep_wave(pos: Vector2, radius: float) -> void:
	if not Net.cos("F", &"sleep_wave", [pos, radius]):
		return
	for i in 3:
		var r := Ring.new()
		r.pos = pos
		r.radius = radius * (0.55 + i * 0.25)
		r.color = Color("b8c8ff")
		r.life = 0.45 + i * 0.12
		r.max_life = r.life
		_rings.append(r)
	for i in 6:
		var a := i * TAU / 6.0 + _rng.randf_range(-0.3, 0.3)
		text_pop(pos + Vector2(cos(a), sin(a) * 0.6) * radius * 0.6, "~" if i % 2 else "z", Color("dfe6ff"))


## Dirt flung backwards by a digging dog.
func dirt(pos: Vector2, dir: float) -> void:
	if not Net.cos("F", &"dirt", [pos, dir]):
		return
	for i in 3:
		var v := Vector2(dir * _rng.randf_range(60.0, 150.0), _rng.randf_range(-170.0, -60.0))
		var c := Color("8e5c34") if _rng.randf() < 0.6 else Color("6b4424")
		_add(pos, v, _rng.randf_range(0.35, 0.6), Vector2(2, 2), c, 520.0, 0.4)


func popcorn(pos: Vector2, count: int) -> void:
	if not Net.cos("F", &"popcorn", [pos, count]):
		return
	for i in count:
		var c := Color("fff2b0") if i % 3 else Color("ffd23a")
		_add(pos, _rv(80.0, 220.0, PI * 1.05, PI * 1.95), _rng.randf_range(0.5, 0.9), Vector2(2, 2), c, 420.0, 0.6)


func confetti(pos: Vector2, count: int) -> void:
	if not Net.cos("F", &"confetti", [pos, count]):
		return
	var cols := [Color("e8413c"), Color("3d86ee"), Color("3fc35a"), Color("f2c230"), Color.WHITE, Color("ff8ad8")]
	for i in count:
		_add(pos, _rv(60.0, 220.0, PI * 1.05, PI * 1.95), _rng.randf_range(1.2, 2.2), Vector2(2, 1), cols[i % cols.size()], 140.0, 1.4)


## A texture tumbling through the air (a hat knocked off by a big hit).
func flying_tex(tex: Texture2D, pos: Vector2, vel: Vector2, spin: float, offset: Vector2) -> void:
	var fl := Flyer.new()
	fl.tex = tex
	fl.pos = pos
	fl.vel = vel
	fl.spin = spin
	fl.rot = 0.0
	fl.life = 2.5
	fl.offset = offset
	_flyers.append(fl)


func clear_all() -> void:
	_flyers.clear()
	_ps.clear()
	_words.clear()
	_ghosts.clear()
	_beams.clear()
	_rings.clear()


func _process(delta: float) -> void:
	var i := 0
	while i < _ps.size():
		var p := _ps[i]
		p.life -= delta
		if p.life <= 0.0:
			_ps.remove_at(i)
			continue
		p.vel.y += p.grav * delta
		if p.drag > 0.0:
			p.vel *= maxf(0.0, 1.0 - p.drag * delta)
		p.pos += p.vel * delta
		i += 1
	for w in _words:
		w.life -= delta
		w.pos.y += w.vy * delta
		w.vy *= maxf(0.0, 1.0 - 3.0 * delta)
	_words = _words.filter(func(w: Word) -> bool: return w.life > 0.0)
	for g in _ghosts:
		g.life -= delta
	_ghosts = _ghosts.filter(func(g: Ghost) -> bool: return g.life > 0.0)
	for b in _beams:
		b.life -= delta
	_beams = _beams.filter(func(b: Beam) -> bool: return b.life > 0.0)
	for r in _rings:
		r.life -= delta
	_rings = _rings.filter(func(r: Ring) -> bool: return r.life > 0.0)
	for fl in _flyers:
		fl.life -= delta
		fl.vel.y += 500.0 * delta
		fl.pos += fl.vel * delta
		fl.rot += fl.spin * delta
	_flyers = _flyers.filter(func(fl: Flyer) -> bool: return fl.life > 0.0 and fl.pos.y < 400.0)
	queue_redraw()


func _draw() -> void:
	for g in _ghosts:
		var a := g.life / 0.18 * 0.5
		draw_set_transform(g.pos.round(), g.rot, Vector2(-1.0 if g.flip else 1.0, 1.0))
		draw_texture(g.tex, g.offset, Color(g.color.r, g.color.g, g.color.b, a))
	for fl in _flyers:
		draw_set_transform(fl.pos.round(), fl.rot, Vector2.ONE)
		draw_texture(fl.tex, fl.offset)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for b in _beams:
		var t := b.life / b.max_life
		var back := -b.dir
		var perp := Vector2(-back.y, back.x)
		var length := 260.0 * (1.2 - t * 0.2)
		var w0 := 26.0 * t
		var pts := PackedVector2Array([
			b.pos + perp * w0, b.pos - perp * w0,
			b.pos + back * length - perp * 2.0 * t, b.pos + back * length + perp * 2.0 * t,
		])
		draw_colored_polygon(pts, Color(b.color, 0.75 * t))
		var w1 := w0 * 0.45
		var pts2 := PackedVector2Array([
			b.pos + perp * w1, b.pos - perp * w1,
			b.pos + back * length * 0.8, b.pos + back * length * 0.8,
		])
		draw_colored_polygon(pts2, Color(1, 1, 1, 0.9 * t))
	for r in _rings:
		var t2 := 1.0 - r.life / r.max_life
		draw_arc(r.pos.round(), r.radius * (0.4 + t2), 0.0, TAU, 20, Color(r.color, 1.0 - t2), 1.0)
	for p in _ps:
		var col := p.color
		if p.fade:
			col.a *= clampf(p.life / p.max_life * 1.5, 0.0, 1.0)
		var s := p.size
		if p.shrink:
			s = (p.size * clampf(p.life / p.max_life + 0.3, 0.0, 1.0)).ceil()
		draw_rect(Rect2(p.pos.round() - (s * 0.5).floor(), s), col)
	for w in _words:
		var font: Font = Art.font_big if w.big else Art.font_small
		var fs := 8
		var t3 := w.life / w.max_life
		var col2 := Color(w.color, clampf(t3 * 2.0, 0.0, 1.0))
		var size := font.get_string_size(w.text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var pos := (w.pos - Vector2(size.x * 0.5, 0.0)).round()
		for o in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(1, 1)]:
			draw_string(font, pos + o, w.text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(Const.INK, col2.a))
		draw_string(font, pos, w.text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col2)
