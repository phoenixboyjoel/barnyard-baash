extends Node
## Device polling for 2 keyboard layouts and any number of gamepads.
## Gameplay never uses InputMap actions: those fan out to every controller.
## Button edges are latched every rendered frame and consumed once per physics
## tick, so a tap during hitstop (time_scale 0, no physics ticks) is not lost.

enum M { UP, DOWN, LEFT, RIGHT, CONFIRM, BACK, START, ALT1, ALT2 }
const MENU_COUNT := 9

const KB1 := "kb1"
const KB2 := "kb2"
const DEADZONE := 0.3
const MENU_THRESHOLD := 0.55
const REPEAT_DELAY := 0.32
const REPEAT_RATE := 0.09

var _prev_poll: Dictionary = {}
var _latch_pressed: Dictionary = {}
var _latch_released: Dictionary = {}
var _tick_prev_held: Dictionary = {}
var _frames: Dictionary = {}

var _menu_prev: Dictionary = {}
var _menu_just: Dictionary = {}
var _menu_hold_time: Dictionary = {}
var _menu_repeat_fired: Dictionary = {}

var kb2_in_use := false
## which keys a solo Keys 1 player last moved with, so hints can show J K L
## (with W A S D) or Z X C (with the arrows)
var kb1_arrows := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -1000
	process_physics_priority = -1000


## Every device that can play here: this machine's, plus (when hosting
## online) each remote player's controller, relayed by Net.
func devices() -> Array[String]:
	var out := local_devices()
	if Net.is_host():
		out.append_array(Net.remote_devices())
	return out


func local_devices() -> Array[String]:
	var out: Array[String] = [KB1, KB2]
	for id in Input.get_connected_joypads():
		out.append("pad%d" % id)
	return out


func is_pad(device: String) -> bool:
	return device.begins_with("pad")


func pad_id(device: String) -> int:
	return int(device.substr(3)) if is_pad(device) else -1


func device_label(device: String) -> String:
	if Net.mirroring():
		# a mirror shows the host's names for the host's devices
		return str(Net.labels.get(device, "CPU" if device == "" else device.to_upper()))
	if device == KB1:
		return "KEYS 1"
	if device == KB2:
		return "KEYS 2"
	if Net.is_remote(device):
		return Net.remote_label(device)
	if is_pad(device):
		return "PAD %d" % (pad_id(device) + 1)
	return "CPU"


func rumble(device: String, weak: float, strong: float, seconds: float) -> void:
	if not is_pad(device) or not bool(Game.settings.get("rumble", true)):
		return
	Input.start_joy_vibration(pad_id(device), clampf(weak, 0.0, 1.0), clampf(strong, 0.0, 1.0), seconds)


func is_connected_device(device: String) -> bool:
	if device == KB1 or device == KB2:
		return true
	if Net.is_remote(device):
		return Net.remote.has(device)
	return is_pad(device) and pad_id(device) in Input.get_connected_joypads()


# ---------------------------------------------------------------- raw reads

func _raw_move(device: String) -> Vector2:
	if Net.is_remote(device):
		return Net.remote_move(device)
	var v := Vector2.ZERO
	if device == KB1:
		if Input.is_physical_key_pressed(KEY_A): v.x -= 1.0
		if Input.is_physical_key_pressed(KEY_D): v.x += 1.0
		if Input.is_physical_key_pressed(KEY_W): v.y -= 1.0
		if Input.is_physical_key_pressed(KEY_S): v.y += 1.0
		if v != Vector2.ZERO:
			kb1_arrows = false
		if not kb2_in_use:
			var a := Vector2.ZERO
			if Input.is_physical_key_pressed(KEY_LEFT): a.x -= 1.0
			if Input.is_physical_key_pressed(KEY_RIGHT): a.x += 1.0
			if Input.is_physical_key_pressed(KEY_UP): a.y -= 1.0
			if Input.is_physical_key_pressed(KEY_DOWN): a.y += 1.0
			if a != Vector2.ZERO:
				kb1_arrows = true
			v += a
		return v.clampf(-1.0, 1.0)
	if device == KB2:
		if Input.is_physical_key_pressed(KEY_LEFT): v.x -= 1.0
		if Input.is_physical_key_pressed(KEY_RIGHT): v.x += 1.0
		if Input.is_physical_key_pressed(KEY_UP): v.y -= 1.0
		if Input.is_physical_key_pressed(KEY_DOWN): v.y += 1.0
		return v
	var id := pad_id(device)
	if id < 0:
		return v
	v = Vector2(Input.get_joy_axis(id, JOY_AXIS_LEFT_X), Input.get_joy_axis(id, JOY_AXIS_LEFT_Y))
	if v.length() < DEADZONE:
		v = Vector2.ZERO
	if Input.is_joy_button_pressed(id, JOY_BUTTON_DPAD_LEFT): v.x = -1.0
	if Input.is_joy_button_pressed(id, JOY_BUTTON_DPAD_RIGHT): v.x = 1.0
	if Input.is_joy_button_pressed(id, JOY_BUTTON_DPAD_UP): v.y = -1.0
	if Input.is_joy_button_pressed(id, JOY_BUTTON_DPAD_DOWN): v.y = 1.0
	return v


func _key(k: Key) -> bool:
	return Input.is_physical_key_pressed(k)


func _raw_buttons(device: String) -> Array[bool]:
	if Net.is_remote(device):
		return Net.remote_buttons(device)
	if device == KB1:
		# jump is SPACE; the other three are J K L beside W A S D, Z X C beside
		# the arrows, or F G H when two players share the keyboard
		return [
			_key(KEY_SPACE),
			_key(KEY_L) or _key(KEY_C) or _key(KEY_F) or _key(KEY_E),
			_key(KEY_J) or _key(KEY_Z) or _key(KEY_G),
			_key(KEY_K) or _key(KEY_X) or _key(KEY_H),
		]
	if device == KB2:
		return [
			_key(KEY_SLASH) or _key(KEY_KP_0),
			_key(KEY_COMMA) or _key(KEY_KP_1),
			_key(KEY_PERIOD) or _key(KEY_KP_2),
			_key(KEY_M) or _key(KEY_KP_3),
		]
	var id := pad_id(device)
	if id < 0:
		return [false, false, false, false]
	return [
		Input.is_joy_button_pressed(id, JOY_BUTTON_A),
		Input.is_joy_button_pressed(id, JOY_BUTTON_B) or Input.is_joy_button_pressed(id, JOY_BUTTON_RIGHT_SHOULDER),
		Input.is_joy_button_pressed(id, JOY_BUTTON_X),
		Input.is_joy_button_pressed(id, JOY_BUTTON_Y),
	]


## A device's menu actions right now (no edges, no repeat). Clients send
## these to the host for their controllers.
func raw_menu(device: String) -> Array[bool]:
	return _raw_menu(device)


func _raw_menu(device: String) -> Array[bool]:
	if Net.is_remote(device):
		return Net.remote_menu(device)
	var m := _raw_move(device)
	var b := _raw_buttons(device)
	var out: Array[bool] = []
	out.resize(MENU_COUNT)
	out[M.UP] = m.y < -MENU_THRESHOLD
	out[M.DOWN] = m.y > MENU_THRESHOLD
	out[M.LEFT] = m.x < -MENU_THRESHOLD
	out[M.RIGHT] = m.x > MENU_THRESHOLD
	out[M.CONFIRM] = b[0]
	out[M.BACK] = b[1]
	out[M.ALT1] = b[2]
	out[M.ALT2] = b[3]
	out[M.START] = false
	if device == KB1:
		out[M.CONFIRM] = out[M.CONFIRM] or _key(KEY_ENTER)
		out[M.BACK] = out[M.BACK] or _key(KEY_ESCAPE) or _key(KEY_BACKSPACE)
		out[M.START] = _key(KEY_ESCAPE)
	elif device == KB2:
		out[M.CONFIRM] = out[M.CONFIRM] or _key(KEY_KP_ENTER)
	else:
		var id := pad_id(device)
		if id >= 0:
			out[M.START] = Input.is_joy_button_pressed(id, JOY_BUTTON_START)
			out[M.BACK] = out[M.BACK] or Input.is_joy_button_pressed(id, JOY_BUTTON_BACK)
	return out


# ---------------------------------------------------------------- latching

func _poll(device: String) -> void:
	var now := _raw_buttons(device)
	var prev: Array = _prev_poll.get(device, [false, false, false, false])
	var lp: Array = _latch_pressed.get(device, [false, false, false, false])
	var lr: Array = _latch_released.get(device, [false, false, false, false])
	for i in InputFrame.COUNT:
		if now[i] and not prev[i]:
			lp[i] = true
		elif prev[i] and not now[i]:
			lr[i] = true
	_prev_poll[device] = now
	_latch_pressed[device] = lp
	_latch_released[device] = lr


func _process(delta: float) -> void:
	for d in devices():
		_poll(d)
		_update_menu(d, delta)


func _physics_process(_delta: float) -> void:
	for d in devices():
		_poll(d)
		var f: InputFrame = _frames.get(d, null)
		if f == null:
			f = InputFrame.new()
			_frames[d] = f
		var held: Array = _prev_poll[d]
		var lp: Array = _latch_pressed[d]
		var lr: Array = _latch_released[d]
		f.move = _raw_move(d)
		for i in InputFrame.COUNT:
			f.held[i] = held[i]
			f.pressed[i] = lp[i]
			f.released[i] = lr[i]
			lp[i] = false
			lr[i] = false
	if Net.is_host():
		Net.clear_latches()


## Gameplay frame for a device, rebuilt once per physics tick.
func frame(device: String) -> InputFrame:
	var f: InputFrame = _frames.get(device, null)
	if f == null:
		f = InputFrame.new()
		_frames[device] = f
	return f


# ---------------------------------------------------------------- menus

func _update_menu(device: String, delta: float) -> void:
	var now := _raw_menu(device)
	var prev: Array = _menu_prev.get(device, [])
	if prev.is_empty():
		prev.resize(MENU_COUNT)
		# a pad that just appeared counts as already holding everything (no
		# phantom presses), but a remote controller first shows up because a
		# button went down, and that press must count
		prev.fill(not Net.is_remote(device))
	var just: Array[bool] = []
	just.resize(MENU_COUNT)
	var hold: Array = _menu_hold_time.get(device, [])
	if hold.is_empty():
		hold.resize(MENU_COUNT)
		hold.fill(0.0)
	var real_delta := delta if Engine.time_scale > 0.0 else get_process_delta_time()
	real_delta = maxf(real_delta, 1.0 / 240.0)
	for i in MENU_COUNT:
		just[i] = now[i] and not prev[i]
		if now[i]:
			hold[i] = float(hold[i]) + real_delta
			if i <= M.RIGHT and float(hold[i]) > REPEAT_DELAY:
				hold[i] = REPEAT_DELAY - REPEAT_RATE
				just[i] = true
		else:
			hold[i] = 0.0
	_menu_prev[device] = now
	_menu_just[device] = just
	_menu_hold_time[device] = hold


## True on the rendered frame the menu action went down (with auto-repeat on directions).
func menu(device: String, action: int) -> bool:
	var j: Array = _menu_just.get(device, [])
	return not j.is_empty() and bool(j[action])


func menu_held(device: String, action: int) -> bool:
	var p: Array = _menu_prev.get(device, [])
	return not p.is_empty() and bool(p[action])


## Any device, for screens that do not care who pressed.
func menu_any(action: int) -> bool:
	for d in devices():
		if menu(d, action):
			return true
	return false


## Any of this machine's own devices (never a remote player's): host-only menus.
func menu_any_local(action: int) -> bool:
	for d in local_devices():
		if menu(d, action):
			return true
	return false


func menu_any_device(action: int) -> String:
	for d in devices():
		if menu(d, action):
			return d
	return ""


func any_key_pressed() -> bool:
	for d in devices():
		for i in MENU_COUNT:
			if menu(d, i) and i >= M.CONFIRM:
				return true
	return false
