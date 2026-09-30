class_name TrainingDummy
extends Node2D
## A scarecrow on a post in the barn loft. Hit it to try your moves: it
## wobbles by how hard you hit, keeps a combo count, and shows your best hit.

const W := 14.0
const H := 30.0

var arena: Match
var _angle := 0.0
var _spin := 0.0
var _combo := 0
var _combo_t := 0.0
var _best := 0
var _flash := 0.0


func setup(p_arena: Match, feet: Vector2) -> void:
	arena = p_arena
	position = feet
	z_index = -1


func rect() -> Rect2:
	return Rect2(position.x - W * 0.5, position.y - H, W, H)


func take_attack(by: Fighter, dir: Vector2, kb: float) -> void:
	var push := signf(dir.x) if dir.x != 0.0 else float(by.facing if by != null else 1)
	_spin += push * clampf(kb / 90.0, 1.0, 9.0)
	_combo = _combo + 1 if _combo_t > 0.0 else 1
	_combo_t = 1.4
	_flash = 0.12
	var power := int(kb)
	_best = maxi(_best, power)
	var top := position + Vector2(0, -H - 6.0)
	arena.fx.hit_spark(top + Vector2(0, 12), kb > 300.0, Color("f0cf5a"))
	arena.fx.hay(top + Vector2(0, 14), 3 + int(kb / 150.0))
	Audio.sfx("hay_hit", -4.0)
	var word := "x%d!" % _combo if _combo > 1 else ("POW %d" % power)
	arena.fx.text_pop(top, word, Const.GOLD if _combo > 2 else Const.CREAM, _combo > 2 or kb > 380.0)


func _physics_process(delta: float) -> void:
	_combo_t = maxf(0.0, _combo_t - delta)
	_flash = maxf(0.0, _flash - delta)
	# a springy post: angle pulls back to upright, wobble dies out
	_spin += -_angle * 60.0 * delta
	_spin *= pow(0.02, delta)
	_angle = clampf(_angle + _spin * delta, -0.9, 0.9)
	queue_redraw()


func _draw() -> void:
	var ink := Const.INK
	# the post stays planted; everything above it wobbles
	draw_rect(Rect2(-1.5, -10.0, 3, 10), Color("6e4020"))
	draw_set_transform(Vector2(0, -10), _angle, Vector2.ONE)
	var straw := Color("e3b448") if _flash <= 0.0 else Color.WHITE
	# arms (a crossbar with straw tufts)
	draw_rect(Rect2(-10, -15, 20, 3), ink)
	draw_rect(Rect2(-9, -14, 18, 1), Color("a0663a"))
	draw_rect(Rect2(-12, -15, 2, 3), straw)
	draw_rect(Rect2(10, -15, 2, 3), straw)
	# body: an old shirt stuffed with straw
	draw_rect(Rect2(-5, -16, 10, 13), ink)
	draw_rect(Rect2(-4, -15, 8, 11), Color("5a7ab0") if _flash <= 0.0 else Color.WHITE)
	draw_rect(Rect2(-4, -10, 8, 1), Color("3e5a8a"))
	draw_rect(Rect2(-2, -4, 1, 2), straw)
	draw_rect(Rect2(1, -4, 1, 2), straw)
	# burlap head with a stitched face and a hat
	draw_rect(Rect2(-4, -24, 8, 8), ink)
	draw_rect(Rect2(-3, -23, 6, 6), Color("d9b98a") if _flash <= 0.0 else Color.WHITE)
	draw_rect(Rect2(-2, -21, 1, 1), ink)
	draw_rect(Rect2(1, -21, 1, 1), ink)
	draw_rect(Rect2(-2, -19, 4, 1), ink)
	draw_rect(Rect2(-6, -25, 12, 2), ink)
	draw_rect(Rect2(-3, -28, 6, 4), ink)
	draw_rect(Rect2(-2, -27, 4, 2), Color("8e5c32"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
