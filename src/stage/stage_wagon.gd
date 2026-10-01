class_name StageWagon
extends Stage
## On a hay wagon rolling down a country road at sunset. The road is not
## ground: fall off and the wagon leaves you behind. Low branches and
## signposts sweep past from the front: stay low for a branch, jump a sign.

const SPEED := 300.0
const SCROLL := 70.0
const BRANCH_Y := 148.0
const SIGN_Y := 184.0

var _obs: Array[Dictionary] = []
var _obs_t := 6.0
var _warn := -1.0
var _warn_kind: StringName = &""
var _scroll := 0.0
## Numbers each obstacle so an online client can follow it between snapshots.
var _obs_n := 0
var _scenery: Texture2D
var _wheel: Texture2D
var _horse: Texture2D
var _branch: Texture2D
var _sign: Texture2D


func _init() -> void:
	id = &"wagon"
	display_name = "THE HAY WAGON"
	subtitle = "Keep your head down."
	music = "music_wagon"
	sky = [Color("f07a4a"), Color("ffd08a")]
	prop_weights = {&"haybale": 4, &"pumpkin": 2, &"egg": 2, &"horseshoe": 2, &"milk_pail": 1, &"pitchfork": 1, &"watermelon": 1}


func _layout() -> void:
	add_solid(Rect2(96, 214, 288, 16), "planks")
	add_solid(Rect2(136, 190, 40, 24), "hay")
	add_solid(Rect2(304, 190, 40, 24), "hay")
	add_platform(200, 280, 164, "wood")
	add_platform(116, 184, 140, "wood")
	add_platform(296, 364, 140, "wood")
	spawns = [Vector2(156, 190), Vector2(324, 190), Vector2(220, 214), Vector2(260, 214)]
	respawns = [Vector2(240, 110), Vector2(150, 100), Vector2(330, 100)]
	drop_xs = [150.0, 200.0, 240.0, 280.0, 330.0]


func _after_layout() -> void:
	for n in ["scenery", "wheel", "horse", "branch", "sign"]:
		set("_" + n, Art.tex("res://assets/art/stages/wagon_%s.png" % n))
	Audio.loop_start("wagon", "wagon_loop", -8.0)


func _exit_tree() -> void:
	Audio.loop_stop("wagon")


func _physics_process(delta: float) -> void:
	_scroll += SCROLL * delta
	super._physics_process(delta)


func _obs_rect(o: Dictionary) -> Rect2:
	var x := float(o["x"])
	if o["kind"] == &"branch":
		return Rect2(x - 40.0, BRANCH_Y, 80.0, 14.0)
	return Rect2(x - 7.0, SIGN_Y, 14.0, 30.0)


func _hazard_tick(delta: float) -> void:
	if _warn >= 0.0:
		_warn -= delta
		if _warn < 0.0:
			_obs_n = (_obs_n + 1) % 128
			_obs.append({"kind": _warn_kind, "x": 520.0, "hit": [], "id": _obs_n})
			Audio.sfx("branch_whoosh", -4.0)
	else:
		_obs_t -= delta
		if _obs_t <= 0.0:
			_obs_t = arena.rng.randf_range(6.5, 9.5)
			_warn_kind = &"branch" if arena.rng.randf() < 0.5 else &"sign"
			_warn = 1.3
			Events.stage_event.emit(&"wagon_obstacle", {"kind": _warn_kind})
	var i := 0
	while i < _obs.size():
		var o := _obs[i]
		o["x"] = float(o["x"]) - SPEED * delta
		var r := _obs_rect(o)
		var hit: Array = o["hit"]
		for f in arena.fighters:
			if f.is_alive() and not f in hit and f.hittable_by(-1) and r.intersects(f.hurt_rect()):
				hit.append(f)
				var sfx := "sign_thunk" if o["kind"] == &"sign" else "hit_heavy"
				f.receive_hit(-1, 430.0, Vector2(-0.8, -0.6).normalized(), 2, true, f.center(), sfx, 0.05, &"hazard")
		for p in arena.props:
			if is_instance_valid(p) and p.pst == Prop.PSt.FREE and r.intersects(p.rect()):
				p.linear_velocity = Vector2(-260.0, -120.0)
		if float(o["x"]) < -60.0:
			_obs.remove_at(i)
			continue
		i += 1


func ai_danger(f: Fighter) -> int:
	var list: Array[Dictionary] = _obs.duplicate()
	if _warn >= 0.0:
		list.append({"kind": _warn_kind, "x": 520.0 + SPEED * _warn})
	for o in list:
		var ahead := float(o["x"]) - f.global_position.x
		if ahead < -20.0 or ahead > 110.0:
			continue
		var y := f.global_position.y
		if o["kind"] == &"sign" and y > 180.0 and ahead < 70.0:
			return 2
		if o["kind"] == &"branch" and y > 150.0 and y < 178.0:
			return 1 if f.global_position.x > 240.0 else -1
	return 0


func _draw_bg_extra(canvas: Node2D) -> void:
	if _scenery == null:
		return
	var w := float(_scenery.get_width())
	var off := fmod(_scroll, w)
	var y := 240.0 - _scenery.get_height()
	canvas.draw_texture(_scenery, Vector2(-off, y))
	canvas.draw_texture(_scenery, Vector2(w - off, y))


func _draw_stage_extra() -> void:
	# posts holding up the three boards
	for post: Array in [[206.0, 168.0, 214.0], [274.0, 168.0, 214.0], [152.0, 144.0, 190.0], [328.0, 144.0, 190.0]]:
		var pr := Rect2(float(post[0]) - 2.0, float(post[1]), 4.0, float(post[2]) - float(post[1]))
		draw_rect(pr, Const.INK)
		draw_rect(pr.grow_individual(-1.0, 0.0, -1.0, 0.0), Color("a0663a"))
	# wheels and the horse (drawn over the bed's bottom edge)
	if _wheel != null:
		var fw := _wheel.get_width() / 4
		var fr := int(_t * 12.0) % 4
		for wx in [136.0, 344.0]:
			draw_texture_rect_region(_wheel, Rect2(Vector2(wx - fw * 0.5, 232.0 - _wheel.get_height() * 0.5), Vector2(fw, _wheel.get_height())), Rect2(fw * fr, 0, fw, _wheel.get_height()))
	else:
		for wx in [136.0, 344.0]:
			draw_circle(Vector2(wx, 232.0), 12.0, Color("6e4628"))
	if _horse != null:
		var hw := _horse.get_width() / 4
		var hf := int(_t * 8.0) % 4
		draw_texture_rect_region(_horse, Rect2(Vector2(384.0, 238.0 - _horse.get_height()), Vector2(hw, _horse.get_height())), Rect2(hw * hf, 0, hw, _horse.get_height()))
	# incoming warning at the front of the wagon
	if _warn >= 0.0 and int(_warn * 8.0) % 2 == 0:
		var wy := BRANCH_Y + 7.0 if _warn_kind == &"branch" else SIGN_Y + 12.0
		draw_colored_polygon(PackedVector2Array([Vector2(472, wy - 6), Vector2(462, wy), Vector2(472, wy + 6)]), Color("ff4d3a"))
		var word := "DUCK!" if _warn_kind == &"branch" else "JUMP!"
		draw_string(Art.font_small, Vector2(434, wy - 9), word, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ff4d3a"))
	for o in _obs:
		var r := _obs_rect(o)
		if o["kind"] == &"branch":
			if _branch != null:
				draw_texture(_branch, Vector2(r.get_center().x - _branch.get_width() * 0.5, r.get_center().y - _branch.get_height() * 0.5))
				var trunk := Rect2(r.end.x - 6.0, -10.0, 5.0, r.position.y + 12.0)
				draw_rect(trunk.grow_individual(1.0, 0.0, 1.0, 0.0), Const.INK)
				draw_rect(trunk, Color("6b4128"))
			else:
				draw_rect(r, Color("6b4128"))
		else:
			if _sign != null:
				draw_texture(_sign, Vector2(r.get_center().x - _sign.get_width() * 0.5, 214.0 - _sign.get_height()))
			else:
				draw_rect(r, Color("c8874a"))


# ---------------------------------------------------------------- online mirror
## [base, warning and its kind, every obstacle: id + kind, x]. The scenery
## scroll needs nothing: it runs with the stage clock (_scroll = SCROLL * _t).
func net_pack() -> Array:
	var a := super.net_pack()
	var b := StreamPeerBuffer.new()
	b.put_u8(1 if _warn_kind == &"branch" else 0)
	b.put_u8(net_q(_warn))
	b.put_u8(mini(_obs.size(), 255))
	for o in _obs.slice(0, 255):
		b.put_u8(int(o.get("id", 0)) | (128 if o["kind"] == &"branch" else 0))
		net_put_x(b, float(o["x"]))
	a.append(b.data_array)
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null:
		return
	_scroll = SCROLL * _t
	_warn_kind = &"branch" if ra.get_u8() & 1 else &"sign"
	_warn = net_dq(ra.get_u8())
	var next_x := {}
	var rb := net_buf(b, 1)
	if rb != null:
		rb.get_u8()
		_warn = net_blend(_warn, net_dq(rb.get_u8()), k)
		for _n in rb.get_u8():
			var tag_b := rb.get_u8()
			next_x[tag_b] = net_get_x(rb)
	_obs.clear()
	for _n in ra.get_u8():
		var tag_a := ra.get_u8()
		var x := net_get_x(ra)
		if next_x.has(tag_a):
			x = lerpf(x, float(next_x[tag_a]), k)
		_obs.append({"kind": &"branch" if tag_a & 128 else &"sign", "x": x, "hit": [], "id": tag_a & 127})
