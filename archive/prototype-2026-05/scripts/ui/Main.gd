extends Node

# Root state machine. Always loaded. Swaps sub-scenes (menus, match, result).
# Defensive signal hookup via _connect_if_present so a sub-scene that doesn't
# emit a given signal won't crash the orchestrator.

@export var title_screen: PackedScene
@export var controller_select: PackedScene
@export var debug_match: PackedScene
@export var result_screen: PackedScene

var _current: Node = null

func _ready() -> void:
	if title_screen:
		show_title()
	elif debug_match:
		# Fallback for super-early dev: jump straight into the match.
		show_match()

func swap(packed: PackedScene, configure: Callable = Callable()) -> Node:
	# Always reset time scale on scene change so slow-mo doesn't bleed across screens.
	Engine.time_scale = 1.0
	if _current and is_instance_valid(_current):
		_current.queue_free()
		_current = null
	if packed == null:
		push_error("Main.swap: null packed scene")
		return null
	var scene := packed.instantiate()
	if configure.is_valid():
		configure.call(scene)
	add_child(scene)
	_current = scene
	return scene

func _connect_if_present(node: Node, signal_name: String, callable: Callable) -> void:
	if node and node.has_signal(signal_name):
		node.connect(signal_name, callable)

# --- Flow ---

func show_title() -> void:
	var scene := swap(title_screen)
	_connect_if_present(scene, "start_pressed", show_controller_select)
	_connect_if_present(scene, "quit_pressed", _quit)

func show_controller_select() -> void:
	var scene := swap(controller_select)
	_connect_if_present(scene, "ready_pressed", show_match)
	_connect_if_present(scene, "back_pressed", show_title)

func show_match() -> void:
	var scene := swap(debug_match)
	_connect_if_present(scene, "match_ended", show_result)
	_connect_if_present(scene, "back_pressed", show_title)

func show_result(winner_slot: int = -1) -> void:
	var scene := swap(result_screen, func(node: Node) -> void:
		if "winner_slot" in node:
			node.winner_slot = winner_slot)
	_connect_if_present(scene, "rematch_pressed", show_match)
	_connect_if_present(scene, "title_pressed", show_title)

func _quit() -> void:
	get_tree().quit()
