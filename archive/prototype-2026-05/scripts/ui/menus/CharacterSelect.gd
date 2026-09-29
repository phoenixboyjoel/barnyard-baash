extends Control

# Wave 2 character-select screen. P1 picks animal from a 6-cell grid.
# Pick stored in RunState.animal_picks[slot] -> animal_id (StringName).
# DebugMatch reads RunState on spawn so picks persist across rematch.
#
# Wave 1 push 6: P1 only (keyboard / pad slot 0). Wave 2 polish adds per-pad
# claim flow (each player presses A on their pad to claim a slot, then picks).

signal ready_pressed
signal back_pressed

const ANIMAL_IDS: Array = [&"cow", &"ram", &"horse", &"chicken", &"pig", &"goat"]
const ANIMAL_NAMES: Array = ["Cow", "Ram", "Horse", "Chicken", "Pig", "Goat"]
const ANIMAL_COLORS: Array = [
	Color(0.96, 0.96, 0.92, 1),
	Color(0.85, 0.78, 0.65, 1),
	Color(0.65, 0.45, 0.30, 1),
	Color(1.00, 0.95, 0.65, 1),
	Color(1.00, 0.78, 0.78, 1),
	Color(0.92, 0.88, 0.80, 1),
]

@onready var grid: GridContainer = $VBox/Grid
@onready var status_label: Label = $VBox/Status

var locked: int = -1
var _buttons: Array[Button] = []

func _ready() -> void:
	# Reset picks at fresh entry so a returning player doesn't auto-start with old pick.
	RunState.animal_picks.clear()
	_build_grid()
	_update_status()
	# Focus first cell so stick/arrows + Enter immediately work.
	if not _buttons.is_empty():
		_buttons[0].grab_focus()

func _build_grid() -> void:
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 16)
	for i in ANIMAL_IDS.size():
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(220, 220)
		btn.text = "\n\n\n\n\n\n\n%s" % ANIMAL_NAMES[i]
		btn.add_theme_font_size_override("font_size", 28)
		# Big colored square as background image (placeholder for portrait).
		var bg := ColorRect.new()
		bg.color = ANIMAL_COLORS[i]
		bg.set_anchors_preset(Control.PRESET_FULL_RECT)
		bg.offset_left = 16
		bg.offset_top = 16
		bg.offset_right = -16
		bg.offset_bottom = -64
		bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		btn.add_child(bg)
		var idx := i
		btn.pressed.connect(func() -> void: _on_pick(idx))
		grid.add_child(btn)
		_buttons.append(btn)

func _on_pick(idx: int) -> void:
	if locked == idx:
		# Already locked on this animal -> start match.
		ready_pressed.emit()
		return
	locked = idx
	RunState.set_animal(0, ANIMAL_IDS[idx])
	_update_status()

func _update_status() -> void:
	if not is_instance_valid(status_label):
		return
	if locked >= 0:
		status_label.text = "P1 LOCKED: %s   -   press A/Enter again to start  |  B/ESC to unlock" % ANIMAL_NAMES[locked]
		status_label.modulate = Color(0.65, 1.0, 0.65, 1)
	else:
		status_label.text = "P1: pick your animal   -   stick/arrows to navigate  |  A/Enter to lock"
		status_label.modulate = Color.WHITE

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ESCAPE:
			if locked >= 0:
				locked = -1
				RunState.animal_picks.erase(0)
				_update_status()
			else:
				back_pressed.emit()
	elif event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_B or event.button_index == JOY_BUTTON_BACK:
			if locked >= 0:
				locked = -1
				RunState.animal_picks.erase(0)
				_update_status()
			else:
				back_pressed.emit()
		elif event.button_index == JOY_BUTTON_START:
			if locked >= 0:
				ready_pressed.emit()
