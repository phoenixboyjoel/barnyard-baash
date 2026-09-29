extends CanvasLayer

# F1-toggleable debug HUD. Shows per-fighter velocity, state, stocks, animal, etc.
# Autoloaded so it persists across scene swaps.
#
# Usage: DebugOverlay.register(fighter) from spawn code; freed fighters auto-prune.

@onready var label: RichTextLabel = $Panel/Label
var _enabled: bool = false
var _fighters: Array = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	layer = 100  # ensure on top

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_F1:
		_enabled = not _enabled
		visible = _enabled

func register(f: Node) -> void:
	if f != null and not _fighters.has(f):
		_fighters.append(f)

func clear() -> void:
	_fighters.clear()

func _process(_delta: float) -> void:
	if not _enabled:
		return
	if not is_instance_valid(label):
		return
	var lines: Array = []
	var alive: Array = []
	for f in _fighters:
		if not is_instance_valid(f):
			continue
		alive.append(f)
		if not (f is Fighter):
			continue
		var fighter := f as Fighter
		var stocks := MatchManager.remaining_stocks(fighter.slot)
		var anim := "?"
		if fighter.animal_def != null:
			anim = fighter.animal_def.display_name
		var line := "P%d (%s)  stocks: %d  state: %s  vel: (%4d, %4d)  facing: %d  pos: (%d, %d)  held: %s  attacking: %s" % [
			fighter.slot + 1,
			anim,
			stocks,
			_state_name(fighter.state),
			int(fighter.velocity.x),
			int(fighter.velocity.y),
			fighter.facing,
			int(fighter.global_position.x),
			int(fighter.global_position.y),
			"YES" if fighter._held_prop != null else "no",
			"YES" if fighter._attacking else "no",
		]
		lines.append(line)
	_fighters = alive
	if lines.is_empty():
		label.text = "[F1] DebugOverlay - no registered fighters"
	else:
		label.text = "[F1 toggle | F9 reload combat.json]\n" + "\n".join(lines)

func _state_name(s: int) -> String:
	match s:
		0: return "IDLE"
		1: return "MOVE"
		2: return "AIR "
		3: return "STUN"
		4: return "KO  "
		_: return "??? "
