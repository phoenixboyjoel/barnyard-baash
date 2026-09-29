class_name Animals
extends RefCounted
## The six animals. Every number that decides how an animal feels lives here.
## Hitbox pos is relative to the feet, x mirrored by facing. angle is degrees
## above horizontal in the facing direction (negative spikes downward).
## Hitbox t0/t1 are seconds into the active phase. Hits in the same group
## connect once per target.

static var _cache: Dictionary = {}


static func get_def(id: StringName) -> AnimalDef:
	if _cache.has(id):
		return _cache[id]
	var d: AnimalDef
	match id:
		&"cow": d = _cow()
		&"ram": d = _ram()
		&"horse": d = _horse()
		&"chicken": d = _chicken()
		&"pig": d = _pig()
		&"goat": d = _goat()
		_: d = _cow()
	_cache[id] = d
	return d


static func hb(t0: float, t1: float, pos: Vector2, size: Vector2, kb: float, angle: float, rattle: int, extra: Dictionary = {}) -> Dictionary:
	var h := {"t0": t0, "t1": t1, "pos": pos, "size": size, "kb": kb, "angle": angle, "rattle": rattle, "group": 0, "back": false, "hitstop": 0.0}
	h.merge(extra, true)
	return h


static func mv(anim: String, startup: float, active: float, recovery: float, hitboxes: Array, extra: Dictionary = {}) -> Dictionary:
	var m := {
		"anim": anim, "startup": startup, "active": active, "recovery": recovery,
		"hitboxes": hitboxes, "charge": false, "charge_max": 0.8, "special": "",
		"lunge": Vector2.ZERO, "landing_lag": 0.08, "sfx": "swing_light", "heavy": false,
		"air": false, "gravity_scale": 1.0, "lock_x": true, "armor": false, "hit_sfx": "hit_light",
	}
	m.merge(extra, true)
	return m


static func _cow() -> AnimalDef:
	var d := AnimalDef.new()
	d.id = &"cow"
	d.display_name = "BESSIE"
	d.tagline = "THE COW"
	d.blurb = "Confident idiot. Stomps the ground so hard the ground files a complaint."
	d.body_size = Vector2(22, 17)
	d.weight = 1.35
	d.run_speed = 100.0
	d.ground_accel = 760.0
	d.jump_v = -292.0
	d.air_jump_v = -262.0
	d.air_jumps = 1
	d.gravity = 820.0
	d.fall_speed = 345.0
	d.fast_fall_speed = 460.0
	d.hold_height = 20.0
	d.voice_attack = "cow_moo"
	d.voice_attack_count = 2
	d.voice_ko = "cow_moo_3"
	d.voice_select = "cow_moo_2"
	d.particle_color = Color("f5f0e6")
	d.rating = {"power": 5, "speed": 2, "weight": 4, "air": 2}
	d.moves = {
		"light": mv("light", 0.06, 0.08, 0.15, [hb(0.0, 0.08, Vector2(15, -8), Vector2(14, 10), 185.0, 22.0, 1)]),
		"light_air": mv("light_air", 0.06, 0.12, 0.14, [hb(0.0, 0.12, Vector2(4, -9), Vector2(30, 18), 175.0, 48.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.24, 0.1, 0.34, [hb(0.0, 0.1, Vector2(15, -5), Vector2(22, 12), 440.0, 62.0, 2)],
			{"charge": true, "special": "stomp", "sfx": "swing_heavy", "heavy": true, "hit_sfx": "hit_heavy"}),
		"heavy_air": mv("heavy_air", 0.14, 1.4, 0.2, [hb(0.0, 1.4, Vector2(0, 2), Vector2(22, 10), 330.0, -72.0, 2)],
			{"special": "dive", "sfx": "fastfall", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.22, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _ram() -> AnimalDef:
	var d := AnimalDef.new()
	d.id = &"ram"
	d.display_name = "BARRY"
	d.tagline = "THE RAM"
	d.blurb = "Headfirst decision-maker. Has never once looked where he was going."
	d.body_size = Vector2(19, 15)
	d.weight = 1.1
	d.run_speed = 118.0
	d.jump_v = -296.0
	d.air_jump_v = -266.0
	d.air_jumps = 1
	d.hold_height = 18.0
	d.voice_attack = "ram_baa"
	d.voice_attack_count = 2
	d.voice_ko = "ram_baa_3"
	d.voice_select = "ram_baa_2"
	d.particle_color = Color("efe6d2")
	d.rating = {"power": 4, "speed": 4, "weight": 3, "air": 3}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.13, [hb(0.0, 0.07, Vector2(14, -8), Vector2(12, 10), 190.0, 26.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.14, 0.14, [hb(0.0, 0.14, Vector2(0, -8), Vector2(28, 22), 170.0, 52.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.2, 0.3, 0.32, [hb(0.0, 1.2, Vector2(12, -7), Vector2(14, 13), 500.0, 26.0, 2)],
			{"charge": true, "special": "ram_charge", "sfx": "ram_charge", "heavy": true, "armor": true, "hit_sfx": "headbutt"}),
		"heavy_air": mv("heavy_air", 0.08, 0.24, 0.22, [hb(0.0, 0.24, Vector2(12, -7), Vector2(14, 13), 430.0, 22.0, 2)],
			{"special": "air_dash", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "headbutt"}),
	}
	return d


static func _horse() -> AnimalDef:
	var d := AnimalDef.new()
	d.id = &"horse"
	d.display_name = "SIR REGINALD"
	d.tagline = "THE HORSE"
	d.blurb = "Tortured aristocrat. Kicks behind himself because looking at you is beneath him."
	d.body_size = Vector2(18, 19)
	d.weight = 1.26
	d.run_speed = 132.0
	d.ground_accel = 820.0
	d.jump_v = -318.0
	d.air_jump_v = -282.0
	d.air_jumps = 1
	d.hold_height = 23.0
	d.voice_attack = "horse_snort"
	d.voice_attack_count = 1
	d.voice_ko = "horse_neigh"
	d.voice_select = "horse_neigh_2"
	d.particle_color = Color("b0703c")
	d.rating = {"power": 4, "speed": 5, "weight": 3, "air": 4}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.11, [hb(0.0, 0.07, Vector2(15, -12), Vector2(16, 12), 205.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.16, 0.12, [
			hb(0.0, 0.07, Vector2(12, -10), Vector2(16, 14), 80.0, 40.0, 1, {"group": 0}),
			hb(0.08, 0.16, Vector2(12, -10), Vector2(16, 14), 215.0, 40.0, 1, {"group": 1}),
		], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.15, 0.1, 0.28, [hb(0.0, 0.1, Vector2(-16, -8), Vector2(24, 14), 660.0, 32.0, 2, {"back": true})],
			{"charge": true, "sfx": "kick", "heavy": true, "hit_sfx": "kick"}),
		"heavy_air": mv("heavy_air", 0.1, 0.1, 0.22, [hb(0.0, 0.1, Vector2(-16, -9), Vector2(18, 14), 480.0, 36.0, 2, {"back": true})],
			{"sfx": "kick", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "kick"}),
	}
	return d


static func _chicken() -> AnimalDef:
	var d := AnimalDef.new()
	d.id = &"chicken"
	d.display_name = "NUGGET"
	d.tagline = "THE CHICKEN"
	d.blurb = "Twitchy goblin. Pecks you dizzy, then lays an egg on your head."
	d.body_size = Vector2(11, 13)
	d.weight = 0.66
	d.run_speed = 122.0
	d.ground_accel = 1100.0
	d.jump_v = -282.0
	d.air_jump_v = -218.0
	d.air_jumps = 3
	d.gravity = 760.0
	d.fall_speed = 300.0
	d.glide = true
	d.glide_speed = 52.0
	d.hold_height = 15.0
	d.voice_attack = "chicken_cluck"
	d.voice_attack_count = 3
	d.voice_ko = "chicken_bawk"
	d.voice_select = "chicken_cluck_2"
	d.particle_color = Color("fff8ea")
	d.rating = {"power": 2, "speed": 4, "weight": 1, "air": 5}
	var pecks: Array = []
	for i in 5:
		pecks.append(hb(i * 0.065, i * 0.065 + 0.04, Vector2(11, -7), Vector2(12, 9), 70.0, 12.0, 1, {"group": i, "hitstop": 0.012}))
	pecks.append(hb(0.33, 0.39, Vector2(12, -7), Vector2(14, 11), 310.0, 32.0, 1, {"group": 5}))
	d.moves = {
		"light": mv("light", 0.03, 0.05, 0.09, [hb(0.0, 0.05, Vector2(10, -7), Vector2(11, 8), 125.0, 18.0, 1)], {"sfx": "peck", "hit_sfx": "peck"}),
		"light_air": mv("light_air", 0.04, 0.1, 0.1, [hb(0.0, 0.1, Vector2(0, -7), Vector2(22, 16), 140.0, 58.0, 1)],
			{"air": true, "lock_x": false, "special": "flap"}),
		"heavy": mv("heavy", 0.14, 0.4, 0.26, pecks, {"charge": false, "special": "flurry", "sfx": "peck", "heavy": true, "hit_sfx": "peck"}),
		"heavy_air": mv("heavy_air", 0.08, 0.06, 0.18, [], {"special": "egg_bomb", "sfx": "chicken_cluck", "heavy": true, "air": true, "lock_x": false}),
	}
	return d


static func _pig() -> AnimalDef:
	var d := AnimalDef.new()
	d.id = &"pig"
	d.display_name = "HAMLET"
	d.tagline = "THE PIG"
	d.blurb = "Gravity wizard. Loves mud, hates you, weighs more than your car."
	d.body_size = Vector2(22, 14)
	d.weight = 1.3
	d.run_speed = 92.0
	d.ground_accel = 700.0
	d.air_accel = 500.0
	d.jump_v = -286.0
	d.air_jump_v = -256.0
	d.air_jumps = 1
	d.gravity = 860.0
	d.fall_speed = 360.0
	d.fast_fall_speed = 500.0
	d.mud_immune = true
	d.hold_height = 17.0
	d.voice_attack = "pig_oink"
	d.voice_attack_count = 3
	d.voice_ko = "pig_squeal"
	d.voice_select = "pig_oink_2"
	d.particle_color = Color("f4a3b4")
	d.rating = {"power": 5, "speed": 1, "weight": 5, "air": 2}
	d.moves = {
		"light": mv("light", 0.06, 0.08, 0.16, [hb(0.0, 0.08, Vector2(15, -6), Vector2(13, 10), 190.0, 14.0, 1)]),
		"light_air": mv("light_air", 0.06, 0.12, 0.14, [hb(0.0, 0.12, Vector2(2, -7), Vector2(28, 16), 195.0, 40.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.3, 0.12, 0.4, [hb(0.02, 0.12, Vector2(14, -3), Vector2(30, 12), 450.0, 70.0, 2)],
			{"charge": true, "special": "belly_flop", "sfx": "swing_heavy", "heavy": true, "hit_sfx": "bellyflop"}),
		"heavy_air": mv("heavy_air", 0.2, 1.5, 0.26, [hb(0.0, 1.5, Vector2(0, 2), Vector2(24, 10), 340.0, -70.0, 2)],
			{"special": "ground_pound", "sfx": "fastfall", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.26, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _goat() -> AnimalDef:
	var d := AnimalDef.new()
	d.id = &"goat"
	d.display_name = "GARY"
	d.tagline = "THE GOAT"
	d.blurb = "Climbing conspiracy theorist. Walks up walls. Screams at the sky."
	d.body_size = Vector2(16, 16)
	d.weight = 1.08
	d.run_speed = 122.0
	d.jump_v = -310.0
	d.air_jump_v = -270.0
	d.air_jumps = 1
	d.wall_cling = true
	d.sure_footed = true
	d.hold_height = 19.0
	d.voice_attack = "goat_bleat"
	d.voice_attack_count = 2
	d.voice_ko = "goat_scream"
	d.voice_select = "goat_bleat_2"
	d.particle_color = Color("d9d2c4")
	d.rating = {"power": 3, "speed": 4, "weight": 3, "air": 4}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.11, [hb(0.0, 0.07, Vector2(13, -10), Vector2(14, 12), 222.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.1, 0.12, [hb(0.0, 0.1, Vector2(9, -3), Vector2(16, 12), 185.0, 46.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.17, 0.12, 0.28, [hb(0.0, 0.12, Vector2(16, -9), Vector2(18, 14), 580.0, 36.0, 2)],
			{"charge": true, "lunge": Vector2(190, 0), "sfx": "swing_heavy", "heavy": true, "hit_sfx": "headbutt"}),
		"heavy_air": mv("heavy_air", 0.08, 0.2, 0.2, [
			hb(0.0, 0.07, Vector2(6, -18), Vector2(18, 12), 460.0, 60.0, 2),
			hb(0.07, 0.14, Vector2(13, -8), Vector2(14, 14), 460.0, 45.0, 2),
			hb(0.14, 0.2, Vector2(4, 2), Vector2(18, 10), 440.0, -30.0, 2),
		], {"special": "flip", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "headbutt"}),
	}
	return d
