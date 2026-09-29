class_name AnimalDef
extends Resource

# Per-animal stats. One .tres per animal in resources/animals/.
# Adding a new animal = new .tres file. Joel can tune each animal in the inspector
# without touching code.
#
# Wave 1 push 3: scalar values only (light_*, heavy_*).
# Wave 2 will add aerial-variant fields (light_air_*, heavy_air_*) once we
# differentiate ground vs air attack feel.

@export var id: StringName = &"unset"
@export var display_name: String = "Unset"

# --- Movement ---
@export var weight: float = 1.0          # KB resistance multiplier (cow 1.4, chicken 0.65)
@export var run_speed: float = 360.0
@export var jump_impulse: float = -720.0
@export var air_jump_impulse: float = -640.0
@export var air_jumps: int = 1
@export var fast_fall_speed: float = 1400.0

# --- Light attack ---
@export var light_kb_weight: float = 200.0
@export var light_hitstun_frames: int = 6
@export var light_active_seconds: float = 0.10
@export var light_recovery_seconds: float = 0.10
@export var light_hitbox_size: Vector2 = Vector2(60, 50)
@export var light_hitbox_offset_x: float = 50.0

# --- Heavy attack ---
@export var heavy_kb_weight: float = 1100.0
@export var heavy_hitstun_frames: int = 8
@export var heavy_active_seconds: float = 0.13
@export var heavy_recovery_seconds: float = 0.30
@export var heavy_hitbox_size: Vector2 = Vector2(96, 70)
@export var heavy_hitbox_offset_x: float = 60.0

# --- Visual ---
@export var portrait: Texture2D
@export var theme_color: Color = Color.WHITE
@export var palette: Array[Color] = []
@export var sprite_frames: SpriteFrames = null  # Wave 6.5: when set, Fighter swaps the placeholder ColorRect for an AnimatedSprite2D
