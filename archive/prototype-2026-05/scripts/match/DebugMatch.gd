extends Node2D

# Wave 1 placeholder match scene. Spawns one fighter per active slot,
# wires KillPlanes to fighter death/respawn, hands off match-end to MatchManager,
# spawns starter haybales, and registers fighters with DebugOverlay (F1).
#
# Animal assignment per slot is hardcoded for testing (P1=Cow, P2=Ram, P3=Horse, P4=Cow).
# Wave 2's CharacterSelect screen replaces this with player picks.

signal match_ended(winner_slot: int)
signal back_pressed

const FIGHTER_SCENE := preload("res://scenes/fighter/Fighter.tscn")
const HAYBALE_SCENE := preload("res://scenes/props/Haybale.tscn")
const PITCHFORK_SCENE := preload("res://scenes/props/Pitchfork.tscn")
const EGG_SCENE := preload("res://scenes/props/Egg.tscn")
const MILK_PAIL_SCENE := preload("res://scenes/props/MilkPail.tscn")
const GRAIN_BURST_SCENE := preload("res://scenes/fx/GrainBurst.tscn")
const HAY_MOTES_SCENE := preload("res://scenes/fx/HayMotes.tscn")

const SILO_BURST_PERIOD := 8.0        # silo grain bursts every N seconds (placeholder cadence)
const SILO_BURST_POSITION := Vector2(1380, 280)  # above RightPlat - visible in current camera view

const COW_DEF: Resource = preload("res://resources/animals/cow.tres")
const RAM_DEF: Resource = preload("res://resources/animals/ram.tres")
const HORSE_DEF: Resource = preload("res://resources/animals/horse.tres")
const CHICKEN_DEF: Resource = preload("res://resources/animals/chicken.tres")
const PIG_DEF: Resource = preload("res://resources/animals/pig.tres")
const GOAT_DEF: Resource = preload("res://resources/animals/goat.tres")

# Cycle order for the F2 hot-swap (slot 0 only, for solo testing).
const ANIMAL_CYCLE: Array = [COW_DEF, RAM_DEF, HORSE_DEF, CHICKEN_DEF, PIG_DEF, GOAT_DEF]
const ANIMAL_DEFS_BY_ID := {
	&"cow": COW_DEF,
	&"ram": RAM_DEF,
	&"horse": HORSE_DEF,
	&"chicken": CHICKEN_DEF,
	&"pig": PIG_DEF,
	&"goat": GOAT_DEF,
}
var _animal_index: int = 0

const RESPAWN_DELAY := 1.5

@onready var camera: Camera2D = $Camera
@onready var spawn_points: Node2D = $SpawnPoints
@onready var fighters_holder: Node2D = $Fighters
@onready var props_holder: Node2D = $Props
@onready var killplanes: Node2D = $KillPlanes

var _fighters: Array[Node2D] = []
var _silo_timer: Timer = null
var _hay_motes: GPUParticles2D = null

func _ready() -> void:
	_spawn_fighters()
	_spawn_haybales()
	_spawn_ambient_motes()
	_start_silo_timer()
	_connect_killplanes()
	if camera and camera.has_method("register"):
		for f in _fighters:
			camera.register(f)
	# Initialize match state machine.
	var slots: Array = []
	for f in _fighters:
		slots.append(f.slot)
	MatchManager.init_match(slots)
	if not EventBus.match_ended.is_connected(_on_match_ended_eb):
		EventBus.match_ended.connect(_on_match_ended_eb)
	# Register all fighters with the F1 debug overlay.
	for f in _fighters:
		DebugOverlay.register(f)

# --- Spawn fighters ---

func _spawn_fighters() -> void:
	_spawn_one(0)
	var pads := Input.get_connected_joypads()
	if pads.size() >= 2 and InputRouter.device_for(1) == -1:
		InputRouter.try_join(pads[1])
		_spawn_one(1)
	if pads.size() >= 3 and InputRouter.device_for(2) == -1:
		InputRouter.try_join(pads[2])
		_spawn_one(2)
	if pads.size() >= 4 and InputRouter.device_for(3) == -1:
		InputRouter.try_join(pads[3])
		_spawn_one(3)

func _spawn_one(slot: int) -> void:
	var f: Fighter = FIGHTER_SCENE.instantiate() as Fighter
	f.slot = slot
	f.animal_def = _animal_for_slot(slot)
	var spawn_node: Node2D = null
	if spawn_points and spawn_points.get_child_count() > slot:
		spawn_node = spawn_points.get_child(slot) as Node2D
	f.global_position = spawn_node.global_position if spawn_node else Vector2(960 + slot * 120, 400)
	# Tint Body so each player is visually distinct (Wave 0/1 placeholder for player rings).
	var tint := _slot_color(slot)
	if f.has_node("Body"):
		var body_node: Node = f.get_node("Body")
		if body_node is ColorRect:
			(body_node as ColorRect).color = tint
	fighters_holder.add_child(f)
	_fighters.append(f)

# --- Stage events: silo grain-burst + ambient hay motes ---

func _spawn_ambient_motes() -> void:
	# Drifting yellow hay specks across the whole stage. Sells the "barn" atmosphere.
	_hay_motes = HAY_MOTES_SCENE.instantiate() as GPUParticles2D
	_hay_motes.global_position = Vector2(960, 540)
	add_child(_hay_motes)
	_hay_motes.emitting = true

func _start_silo_timer() -> void:
	_silo_timer = Timer.new()
	_silo_timer.wait_time = SILO_BURST_PERIOD
	_silo_timer.one_shot = false
	_silo_timer.autostart = true
	_silo_timer.timeout.connect(_fire_silo_burst)
	add_child(_silo_timer)

func _fire_silo_burst() -> void:
	# Spawn grain particles at the silo location. Wave 6 will turn this into a real
	# slip-floor + screen-shake event; for now it's a visual telegraph.
	var burst := GRAIN_BURST_SCENE.instantiate() as GPUParticles2D
	burst.global_position = SILO_BURST_POSITION
	burst.emitting = true
	if not burst.finished.is_connected(burst.queue_free):
		burst.finished.connect(burst.queue_free)
	add_child(burst)
	EventBus.stage_event.emit(&"silo_burst", {"position": SILO_BURST_POSITION})

func _animal_for_slot(slot: int) -> Resource:
	# Honor CharacterSelect pick if any; otherwise round-robin so multi-pad tests see variety.
	var picked: StringName = RunState.get_animal(slot)
	if picked != &"" and ANIMAL_DEFS_BY_ID.has(picked):
		var def: Resource = ANIMAL_DEFS_BY_ID[picked]
		# Sync _animal_index with the picked animal so F2 cycles forward correctly.
		if slot == 0:
			var idx := ANIMAL_CYCLE.find(def)
			if idx >= 0:
				_animal_index = idx
		return def
	return ANIMAL_CYCLE[slot % ANIMAL_CYCLE.size()]

func _slot_color(slot: int) -> Color:
	# P1=red, P2=blue, P3=green, P4=yellow.
	match slot:
		0: return Color(0.85, 0.30, 0.25)
		1: return Color(0.25, 0.50, 0.85)
		2: return Color(0.30, 0.75, 0.40)
		3: return Color(0.92, 0.78, 0.20)
		_: return Color.WHITE

# --- Spawn props ---

func _spawn_haybales() -> void:
	if props_holder == null:
		return
	# Variety pack: 2 haybales (one floor, one platform), 1 pitchfork, 1 milk pail, 2 eggs.
	# Pickup-and-throw chaos density.
	var spawns: Array = [
		[HAYBALE_SCENE,    Vector2(1080, 700)],
		[HAYBALE_SCENE,    Vector2(1380, 480)],
		[PITCHFORK_SCENE,  Vector2(540, 480)],
		[MILK_PAIL_SCENE,  Vector2(760, 700)],
		[EGG_SCENE,        Vector2(640, 700)],
		[EGG_SCENE,        Vector2(1240, 700)],
	]
	for entry in spawns:
		var scene: PackedScene = entry[0]
		var pos: Vector2 = entry[1]
		var p := scene.instantiate() as RigidBody2D
		p.global_position = pos
		props_holder.add_child(p)

# --- Killplane / KO / respawn ---

func _connect_killplanes() -> void:
	if not killplanes:
		return
	for kp in killplanes.get_children():
		if kp is Area2D:
			var area := kp as Area2D
			if not area.body_entered.is_connected(_on_killplane_entered):
				area.body_entered.connect(_on_killplane_entered)

func _on_killplane_entered(body: Node) -> void:
	if not (body is Fighter):
		return
	var f := body as Fighter
	if f.state == Fighter.State.KO:
		return
	EventBus.fighter_ko.emit(f.slot, -1)  # -1 = self-KO
	f.die()
	if MatchManager.has_stocks(f.slot):
		var t := get_tree().create_timer(RESPAWN_DELAY)
		t.timeout.connect(func() -> void:
			if is_instance_valid(f):
				var spawn := _random_spawn()
				if spawn:
					f.respawn(spawn.global_position))

func _random_spawn() -> Node2D:
	if not spawn_points or spawn_points.get_child_count() == 0:
		return null
	var idx := randi() % spawn_points.get_child_count()
	return spawn_points.get_child(idx) as Node2D

# --- Match-end routing ---

func _on_match_ended_eb(winner_slot: int) -> void:
	match_ended.emit(winner_slot)

# --- Input ---

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ESCAPE:
			back_pressed.emit()
		elif event.keycode == KEY_F2:
			_cycle_slot0_animal()
	elif event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_START:
		back_pressed.emit()

# F2 cycles P1's animal so Joel can solo-test all 6 animals without a 2nd pad.
# Also updates RunState so the choice persists into Rematch.
func _cycle_slot0_animal() -> void:
	if _fighters.is_empty():
		return
	_animal_index = (_animal_index + 1) % ANIMAL_CYCLE.size()
	var f := _fighters[0] as Fighter
	if f == null:
		return
	f.animal_def = ANIMAL_CYCLE[_animal_index]
	if f.has_method("_apply_animal_def"):
		f.call("_apply_animal_def")
	if f.animal_def != null:
		RunState.set_animal(0, f.animal_def.id)
	print("[F2] Slot 0 -> %s" % (f.animal_def.display_name if f.animal_def else "?"))
