extends Control

# Wave 0 placeholder. Wave 5 turns this into a real controller-claim screen
# where each player presses A on their pad to claim a slot.

signal ready_pressed
signal back_pressed

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ENTER or event.keycode == KEY_SPACE:
			ready_pressed.emit()
		elif event.keycode == KEY_ESCAPE:
			back_pressed.emit()
	elif event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_START or event.button_index == JOY_BUTTON_A:
			ready_pressed.emit()
		elif event.button_index == JOY_BUTTON_B or event.button_index == JOY_BUTTON_BACK:
			back_pressed.emit()
