class_name DoorTransition
extends CanvasLayer
## Two barn doors slam shut, the screen swaps, the doors swing open.

const CLOSE_T := 0.22
const OPEN_T := 0.26

var _amount := 0.0
var _c: Control


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_c = Control.new()
	_c.set_anchors_preset(Control.PRESET_FULL_RECT)
	_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_c.draw.connect(_draw_doors)
	add_child(_c)


func close() -> void:
	var tw := create_tween()
	tw.set_ignore_time_scale(true)
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_method(_set_amount, 0.0, 1.0, CLOSE_T).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await tw.finished
	Audio.sfx("land_heavy", -6.0, 0.8)


func open() -> void:
	var tw := create_tween()
	tw.set_ignore_time_scale(true)
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_interval(0.06)
	tw.tween_method(_set_amount, 1.0, 0.0, OPEN_T).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	await tw.finished


func _set_amount(v: float) -> void:
	_amount = v
	_c.queue_redraw()


func _draw_doors() -> void:
	if _amount <= 0.001:
		return
	var half := Const.VIEW.x * 0.5
	var w := ceilf(half * _amount)
	# PixelLab barn-door leaf (assets/art/pixellab/barn_leaf.png): both leaves
	# slide in from the sides; the right one is the left one mirrored
	var leaf := Art.pl("barn_leaf")
	if leaf != null:
		var lw := float(leaf.get_width())
		_c.draw_texture(leaf, Vector2(w - lw, 0))
		_c.draw_set_transform(Vector2(Const.VIEW.x - w + lw, 0), 0.0, Vector2(-1, 1))
		_c.draw_texture(leaf, Vector2.ZERO)
		_c.draw_set_transform(Vector2.ZERO)
		return
	_door(Rect2(0, 0, w, Const.VIEW.y), false)
	_door(Rect2(Const.VIEW.x - w, 0, w, Const.VIEW.y), true)


func _door(r: Rect2, right: bool) -> void:
	var red := Color("b8352d")
	var dark := Color("7e2019")
	var trim := Color("f3e6c8")
	_c.draw_rect(r, red)
	var x := r.position.x
	while x < r.end.x:
		_c.draw_rect(Rect2(x, 0, 1, r.size.y), dark)
		x += 10.0
	var edge_x := r.position.x if right else r.end.x - 6.0
	_c.draw_rect(Rect2(edge_x, 0, 6, r.size.y), trim)
	_c.draw_rect(Rect2(r.position.x, 0, r.size.x, 6), trim)
	_c.draw_rect(Rect2(r.position.x, r.size.y - 6, r.size.x, 6), trim)
	if r.size.x > 40.0:
		var a := Vector2(r.position.x + 6.0 if not right else r.position.x + 6.0, 6.0)
		var b := Vector2(r.end.x - 6.0, r.size.y - 6.0)
		_c.draw_line(a, b, trim, 5.0)
		_c.draw_line(Vector2(a.x, b.y), Vector2(b.x, a.y), trim, 5.0)
	_c.draw_rect(Rect2(edge_x + (-1 if right else 6), 0, 1, r.size.y), Const.INK)
