class_name HattedSprite
extends Node2D
## An animal sprite for menus that also wears its hat, following the per-frame
## hat anchors exported by tools/gen_art.py.

var sprite: AnimatedSprite2D
var hat: Sprite2D
var animal: StringName = &""
var _hat_data: Array = []
var _meta: Dictionary = {}


func _init() -> void:
	sprite = AnimatedSprite2D.new()
	sprite.centered = false
	add_child(sprite)
	hat = Sprite2D.new()
	hat.centered = false
	hat.visible = false
	add_child(hat)


func style(p_animal: StringName, skin: int, scarf: Color, hat_id: String, anim: StringName = &"idle") -> void:
	animal = p_animal
	sprite.sprite_frames = Art.fighter_frames(p_animal)
	sprite.offset = -Art.sheet_origin(p_animal)
	sprite.material = Art.make_fighter_material(p_animal, skin, scarf, scarf.darkened(0.45))
	_hat_data = Art.sheet(p_animal).get("hat", [])
	_meta = Art.sheet(p_animal).get("anims", {})
	var t := Art.hat_tex(hat_id)
	hat.texture = t
	hat.offset = -Art.hat_anchor(hat_id)
	hat.visible = t != null
	play(anim)


func play(anim: StringName) -> void:
	if sprite.sprite_frames != null and sprite.sprite_frames.has_animation(anim):
		if sprite.animation != anim or not sprite.is_playing():
			sprite.play(anim)


func current_anim() -> StringName:
	return sprite.animation


func _process(_delta: float) -> void:
	if hat.texture == null:
		return
	var frames: Array = (_meta.get(str(sprite.animation), {}) as Dictionary).get("frames", [])
	if frames.is_empty() or sprite.frame >= frames.size():
		hat.visible = false
		return
	var gi := int(frames[sprite.frame])
	if gi >= _hat_data.size():
		hat.visible = false
		return
	var h: Array = _hat_data[gi]
	hat.visible = true
	hat.position = Vector2(float(h[0]), float(h[1])) - Art.sheet_origin(animal)
	hat.rotation = deg_to_rad(float(h[2]))
