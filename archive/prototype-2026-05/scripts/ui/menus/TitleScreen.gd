extends Control

signal start_pressed
signal quit_pressed

func _ready() -> void:
	if has_node("VBox/StartButton"):
		($VBox/StartButton as Button).pressed.connect(func() -> void: start_pressed.emit())
	if has_node("VBox/QuitButton"):
		($VBox/QuitButton as Button).pressed.connect(func() -> void: quit_pressed.emit())

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ENTER or event.keycode == KEY_SPACE:
			start_pressed.emit()
	elif event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_START or event.button_index == JOY_BUTTON_A:
			start_pressed.emit()
