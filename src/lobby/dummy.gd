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


func net_pack() -> Array:
	return [snappedf(_angle, 0.01), _combo, snappedf(_combo_t, 0.01), _best, snappedf(_flash, 0.01)]


func net_apply(a: Array) -> void:
	_angle = float(a[0])
	_combo = int(a[1])
	_combo_t = float(a[2])
	_best = int(a[3])
	_flash = float(a[4])
	queue_redraw()


func _physics_process(delta: float) -> void:
	if Net.mirroring():
		return
	_combo_t = maxf(0.0, _combo_t - delta)
	_flash = maxf(0.0, _flash - delta)
	# a springy post: angle pulls back to upright, wobble dies out
	_spin += -_angle * 60.0 * delta
	_spin *= pow(0.02, delta)
	_angle = clampf(_angle + _spin * delta, -0.9, 0.9)
	queue_redraw()


func _draw() -> void:
	var t := Art.pl("scarecrow")
	if t == null:
		return
	# the post stays planted; the scarecrow wobbles about its foot
	draw_set_transform(Vector2.ZERO, _angle, Vector2.ONE)
	var col := Color.WHITE if _flash <= 0.0 else Color(2.0, 2.0, 2.0)
	draw_texture(t, Vector2(-roundf(t.get_width() * 0.5), -float(t.get_height())), col)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
