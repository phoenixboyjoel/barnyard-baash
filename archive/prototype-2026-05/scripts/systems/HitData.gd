class_name HitData
extends Resource

# Carries per-hit data from a Hitbox to a Fighter on overlap.
# Wave 1: kb_weight + hitstun_frames are the only knobs. No DI, no angle, no %-damage.

@export var kb_weight: float = 200.0       # impulse magnitude before target.weight division
@export var hitstun_frames: int = 6         # 60Hz frames; clamped to GameConfig.HITSTUN_MAX_SECONDS
@export var attack_kind: StringName = &"light"   # &"light" or &"heavy" (informational, for SFX/VFX later)
@export var hit_id: StringName = &""        # for dedup; usually source_slot + attack_kind + tick

static func make_light() -> HitData:
	var hd := HitData.new()
	hd.kb_weight = GameConfig.KB_LIGHT_DEFAULT
	hd.hitstun_frames = GameConfig.HITSTUN_FRAMES_LIGHT
	hd.attack_kind = &"light"
	return hd

static func make_heavy() -> HitData:
	var hd := HitData.new()
	hd.kb_weight = GameConfig.KB_HEAVY_DEFAULT
	hd.hitstun_frames = GameConfig.HITSTUN_FRAMES_HEAVY
	hd.attack_kind = &"heavy"
	return hd
