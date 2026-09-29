class_name InputFrame
extends RefCounted

const JUMP := 0
const GRAB := 1
const LIGHT := 2
const HEAVY := 3
const COUNT := 4

var move: Vector2 = Vector2.ZERO
var held: Array[bool] = [false, false, false, false]
var pressed: Array[bool] = [false, false, false, false]
var released: Array[bool] = [false, false, false, false]


func any_pressed() -> bool:
	return pressed[0] or pressed[1] or pressed[2] or pressed[3]


func set_from_held(prev: InputFrame, new_move: Vector2, new_held: Array[bool]) -> void:
	move = new_move
	for i in COUNT:
		var was: bool = prev.held[i] if prev != null else false
		held[i] = new_held[i]
		pressed[i] = new_held[i] and not was
		released[i] = was and not new_held[i]


func copy_from(other: InputFrame) -> void:
	move = other.move
	for i in COUNT:
		held[i] = other.held[i]
		pressed[i] = other.pressed[i]
		released[i] = other.released[i]


func clear() -> void:
	move = Vector2.ZERO
	for i in COUNT:
		held[i] = false
		pressed[i] = false
		released[i] = false
