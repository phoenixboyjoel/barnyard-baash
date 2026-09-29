extends Node

# Maps player slots (0-3) to gamepad device IDs. For combat, query device IDs
# directly via Input.get_joy_*. Do NOT rely on action-based InputMap entries
# for gameplay - they fan out across all controllers and trigger every fighter.
# (Action-based InputMap is fine for menu navigation; gameplay polls devices.)

const MAX_PLAYERS := 4
const KB_SLOT := 0  # which slot uses keyboard fallback when its device is -1

var slot_devices: Array[int] = [-1, -1, -1, -1]
var _prev_buttons: Array = [{}, {}, {}, {}]
var _prev_kb: Dictionary = {}

signal player_joined(slot: int, device: int)
signal player_left(slot: int)

func _ready() -> void:
	Input.joy_connection_changed.connect(_on_joy_changed)
	# Auto-assign slot 0 to the first connected gamepad, if any.
	var pads := Input.get_connected_joypads()
	if not pads.is_empty():
		slot_devices[0] = pads[0]
		player_joined.emit(0, pads[0])

func _on_joy_changed(device: int, connected: bool) -> void:
	if connected:
		# Auto-assign to the first empty slot.
		if slot_devices[0] == -1:
			slot_devices[0] = device
			player_joined.emit(0, device)
	else:
		var slot := slot_devices.find(device)
		if slot != -1:
			slot_devices[slot] = -1
			_prev_buttons[slot] = {}
			player_left.emit(slot)

# Try to assign a device to the first free slot. Returns slot index, or -1 if full/duplicate.
func try_join(device: int) -> int:
	if device in slot_devices:
		return -1
	var slot := slot_devices.find(-1)
	if slot == -1:
		return -1
	slot_devices[slot] = device
	player_joined.emit(slot, device)
	return slot

func device_for(slot: int) -> int:
	if slot < 0 or slot >= MAX_PLAYERS:
		return -1
	return slot_devices[slot]

func get_stick(slot: int) -> Vector2:
	if slot < 0 or slot >= MAX_PLAYERS:
		return Vector2.ZERO
	var dev := slot_devices[slot]
	if dev == -1:
		# Keyboard fallback (slot 0 only by convention).
		if slot != KB_SLOT:
			return Vector2.ZERO
		var v := Vector2.ZERO
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): v.x -= 1.0
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): v.x += 1.0
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): v.y -= 1.0
		if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): v.y += 1.0
		return v
	var v := Vector2(
		Input.get_joy_axis(dev, JOY_AXIS_LEFT_X),
		Input.get_joy_axis(dev, JOY_AXIS_LEFT_Y))
	return v if v.length() > GameConfig.STICK_DEADZONE else Vector2.ZERO

func is_pressed(slot: int, button: int) -> bool:
	if slot < 0 or slot >= MAX_PLAYERS:
		return false
	var dev := slot_devices[slot]
	if dev == -1:
		if slot != KB_SLOT:
			return false
		return _kb_for_button(button)
	return Input.is_joy_button_pressed(dev, button)

# Edge-detected just-pressed. Call from _physics_process for frame-stable input.
func just_pressed(slot: int, button: int) -> bool:
	if slot < 0 or slot >= MAX_PLAYERS:
		return false
	var dev := slot_devices[slot]
	if dev == -1:
		if slot != KB_SLOT:
			return false
		var now := _kb_for_button(button)
		var key := "kb_%d" % button
		var was: bool = _prev_kb.get(key, false)
		_prev_kb[key] = now
		return now and not was
	var now := Input.is_joy_button_pressed(dev, button)
	var was: bool = _prev_buttons[slot].get(button, false)
	_prev_buttons[slot][button] = now
	return now and not was

func _kb_for_button(button: int) -> bool:
	# Keyboard fallback mapping (slot 0 testing without a gamepad).
	# Mirrors the 4-button party-game lock. LB/RB/triggers explicitly unused.
	match button:
		JOY_BUTTON_A: return Input.is_key_pressed(KEY_SPACE)      # jump
		JOY_BUTTON_B: return Input.is_key_pressed(KEY_E)          # pickup / throw / catch
		JOY_BUTTON_X: return Input.is_key_pressed(KEY_J)          # light attack
		JOY_BUTTON_Y: return Input.is_key_pressed(KEY_K)          # heavy attack
		JOY_BUTTON_START: return Input.is_key_pressed(KEY_ENTER)  # menu confirm / pause
		JOY_BUTTON_BACK: return Input.is_key_pressed(KEY_ESCAPE)  # menu cancel
		_: return false  # bumpers / triggers / right-stick unused in V1.0
