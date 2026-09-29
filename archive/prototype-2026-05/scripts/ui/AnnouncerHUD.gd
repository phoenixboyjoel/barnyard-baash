extends CanvasLayer

# MC Hayseed subtitle hud. Listens to EventBus, picks a line from announcer_lines.json,
# fades it in/out as a big bottom-of-screen banner.
# Wave 4 will replace the subtitle with real VO via AudioManager.play_announcer().

const LINES_PATH := "res://data/announcer_lines.json"

const DISPLAY_SECONDS := 2.2
const FADE_IN := 0.15
const FADE_OUT := 0.5
const COOLDOWN := 0.8   # min seconds between announcer events to avoid stomping

@onready var label: Label = $Container/Label

var _lines: Dictionary = {}
var _last_fired_at: float = -10.0
var _ko_streak: int = 0
var _last_ko_at: float = -10.0
var _first_blood_done: bool = false
var _active_tween: Tween = null

func _ready() -> void:
	layer = 99
	visible = true
	if is_instance_valid(label):
		label.visible = true
	_set_label_alpha(0.0)
	_load_lines()
	# Hook EventBus
	if not EventBus.match_started.is_connected(_on_match_started):
		EventBus.match_started.connect(_on_match_started)
	if not EventBus.match_ended.is_connected(_on_match_ended):
		EventBus.match_ended.connect(_on_match_ended)
	if not EventBus.fighter_hit.is_connected(_on_fighter_hit):
		EventBus.fighter_hit.connect(_on_fighter_hit)
	if not EventBus.fighter_ko.is_connected(_on_fighter_ko):
		EventBus.fighter_ko.connect(_on_fighter_ko)
	print("[AnnouncerHUD] ready, %d categories loaded" % _lines.size())

func _set_label_alpha(a: float) -> void:
	if not is_instance_valid(label):
		return
	# Use visible toggle for the binary on/off (sidesteps a Godot 4.6 modulate quirk in autoload CanvasLayers).
	# Alpha threshold is 0.05 - anything above shows the label fully.
	label.visible = (a > 0.05)
	var c := label.modulate
	c.a = clampf(a, 0.0, 1.0)
	label.modulate = c

func _load_lines() -> void:
	var f := FileAccess.open(LINES_PATH, FileAccess.READ)
	if f == null:
		push_warning("AnnouncerHUD: announcer_lines.json not found")
		return
	var raw := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(raw)
	if parsed is Dictionary:
		_lines = parsed

func _say(category: String) -> void:
	if not _lines.has(category):
		return
	var pool: Array = _lines[category]
	if pool.is_empty():
		return
	var now := Time.get_ticks_msec() / 1000.0
	if now - _last_fired_at < COOLDOWN:
		return
	_last_fired_at = now
	var line: String = pool[randi() % pool.size()]
	_show_line(line)

var _hide_at_msec: int = -1

func _show_line(text: String) -> void:
	if not is_instance_valid(label):
		return
	print("[AnnouncerHUD] ", text)
	label.text = text
	_set_label_alpha(1.0)
	# Schedule a hide via real-time check in _process so it works regardless of time_scale.
	_hide_at_msec = Time.get_ticks_msec() + int((DISPLAY_SECONDS + FADE_OUT) * 1000.0)

func _process(_delta: float) -> void:
	if _hide_at_msec < 0:
		return
	var now := Time.get_ticks_msec()
	if now >= _hide_at_msec:
		_set_label_alpha(0.0)
		_hide_at_msec = -1
		return
	# Linear fade-out during the last FADE_OUT seconds.
	var time_left_ms := _hide_at_msec - now
	if time_left_ms < int(FADE_OUT * 1000.0):
		var fade_pct := float(time_left_ms) / (FADE_OUT * 1000.0)
		_set_label_alpha(clampf(fade_pct, 0.0, 1.0))

# --- Event handlers ---

func _on_match_started() -> void:
	_first_blood_done = false
	_ko_streak = 0
	_say("match_start")

func _on_match_ended(_winner: int) -> void:
	_say("match_end")

func _on_fighter_hit(_target: Node, _source: Node, _hit_data: Resource) -> void:
	if not _first_blood_done:
		_first_blood_done = true
		_say("first_blood")

func _on_fighter_ko(slot: int, by_slot: int) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if now - _last_ko_at < 1.0:
		_ko_streak += 1
	else:
		_ko_streak = 1
	_last_ko_at = now

	if _ko_streak >= 3:
		_say("multi_ko")
	elif _ko_streak == 2:
		_say("double_ko")
	elif by_slot == -1 or by_slot == slot:
		_say("self_ko")
	else:
		_say("ko")
