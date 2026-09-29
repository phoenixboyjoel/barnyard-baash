extends Control

signal rematch_pressed
signal title_pressed

@export var winner_slot: int = -1

func _ready() -> void:
	if has_node("VBox/WinnerLabel"):
		var label := $VBox/WinnerLabel as Label
		label.text = "Winner: P%d" % (winner_slot + 1) if winner_slot >= 0 else "Winner: ?"
	if has_node("VBox/RematchButton"):
		($VBox/RematchButton as Button).pressed.connect(func() -> void: rematch_pressed.emit())
	if has_node("VBox/TitleButton"):
		($VBox/TitleButton as Button).pressed.connect(func() -> void: title_pressed.emit())

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ENTER or event.keycode == KEY_SPACE:
			rematch_pressed.emit()
		elif event.keycode == KEY_ESCAPE:
			title_pressed.emit()
	elif event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_A or event.button_index == JOY_BUTTON_START:
			rematch_pressed.emit()
		elif event.button_index == JOY_BUTTON_B or event.button_index == JOY_BUTTON_BACK:
			title_pressed.emit()
