class_name Animals
extends RefCounted
## All twenty animals. Every number that decides how an animal feels lives here.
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
		&"goose": d = _goose()
		&"llama": d = _llama()
		&"bunny": d = _bunny()
		&"frog": d = _frog()
		&"turkey": d = _turkey()
		&"cat": d = _cat()
		&"sheep": d = _sheep()
		&"skunk": d = _skunk()
		&"possum": d = _possum()
		&"dog": d = _dog()
		&"donkey": d = _donkey()
		&"hedgehog": d = _hedgehog()
		&"fox": d = _fox()
		&"raccoon": d = _raccoon()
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
	d.heavy_word = "MOO!"
	d.id = &"cow"
	d.display_name = "BESSIE"
	d.tagline = "THE COW"
	d.blurb = "Confident idiot. Stomps the ground so hard the ground files a complaint."
	d.body_size = Vector2(22, 17)
	d.weight = 1.3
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
	d.heavy_word = "BAA!"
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
	d.heavy_word = "NEIGH!"
	d.id = &"horse"
	d.display_name = "SIR REGINALD"
	d.tagline = "THE HORSE"
	d.blurb = "Tortured aristocrat. Kicks behind himself because looking at you is beneath him."
	d.body_size = Vector2(18, 19)
	d.weight = 1.32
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
		"light": mv("light", 0.05, 0.07, 0.11, [hb(0.0, 0.07, Vector2(15, -12), Vector2(17, 13), 220.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.16, 0.12, [
			hb(0.0, 0.07, Vector2(12, -10), Vector2(16, 14), 80.0, 40.0, 1, {"group": 0}),
			hb(0.08, 0.16, Vector2(12, -10), Vector2(16, 14), 215.0, 40.0, 1, {"group": 1}),
		], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.12, 0.11, 0.26, [hb(0.0, 0.11, Vector2(-16, -8), Vector2(28, 16), 660.0, 32.0, 2, {"back": true})],
			{"charge": true, "sfx": "kick", "heavy": true, "hit_sfx": "kick"}),
		"heavy_air": mv("heavy_air", 0.1, 0.1, 0.22, [hb(0.0, 0.1, Vector2(-16, -9), Vector2(18, 14), 480.0, 36.0, 2, {"back": true})],
			{"sfx": "kick", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "kick"}),
	}
	return d


static func _chicken() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "BAWK!"
	d.id = &"chicken"
	d.display_name = "NUGGET"
	d.tagline = "THE CHICKEN"
	d.blurb = "Twitchy goblin. Pecks you dizzy, then lays an egg on your head."
	d.body_size = Vector2(11, 13)
	d.weight = 0.6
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
	d.heavy_word = "OINK!"
	d.id = &"pig"
	d.display_name = "HAMLET"
	d.tagline = "THE PIG"
	d.blurb = "Gravity wizard. Loves mud, hates you, weighs more than your car."
	d.body_size = Vector2(22, 14)
	d.weight = 1.25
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
		"heavy": mv("heavy", 0.3, 0.12, 0.4, [hb(0.02, 0.12, Vector2(14, -3), Vector2(30, 12), 430.0, 70.0, 2)],
			{"charge": true, "special": "belly_flop", "sfx": "swing_heavy", "heavy": true, "hit_sfx": "bellyflop"}),
		"heavy_air": mv("heavy_air", 0.2, 1.5, 0.26, [hb(0.0, 1.5, Vector2(0, 2), Vector2(24, 10), 340.0, -70.0, 2)],
			{"special": "ground_pound", "sfx": "fastfall", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.26, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _goat() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "MEHHH!"
	d.id = &"goat"
	d.display_name = "GARY"
	d.tagline = "THE GOAT"
	d.blurb = "Climbing conspiracy theorist. Walks up walls. Screams at the sky."
	d.body_size = Vector2(16, 16)
	d.weight = 1.15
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
		"heavy": mv("heavy", 0.17, 0.12, 0.28, [hb(0.0, 0.12, Vector2(16, -9), Vector2(18, 14), 610.0, 36.0, 2)],
			{"charge": true, "lunge": Vector2(190, 0), "sfx": "swing_heavy", "heavy": true, "hit_sfx": "headbutt"}),
		"heavy_air": mv("heavy_air", 0.08, 0.2, 0.2, [
			hb(0.0, 0.07, Vector2(6, -18), Vector2(18, 12), 460.0, 60.0, 2),
			hb(0.07, 0.14, Vector2(13, -8), Vector2(14, 14), 460.0, 45.0, 2),
			hb(0.14, 0.2, Vector2(4, 2), Vector2(18, 10), 440.0, -30.0, 2),
		], {"special": "flip", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "headbutt"}),
	}
	return d


static func _goose() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "HONK!"
	d.id = &"goose"
	d.display_name = "HONKERS"
	d.tagline = "THE GOOSE"
	d.blurb = "Agent of chaos. Steals your stuff and screams about it."
	d.body_size = Vector2(14, 16)
	d.weight = 0.88
	d.run_speed = 118.0
	d.ground_accel = 1000.0
	d.jump_v = -292.0
	d.air_jump_v = -248.0
	d.air_jumps = 2
	d.gravity = 780.0
	d.fall_speed = 310.0
	d.hold_height = 18.0
	d.thief = true
	d.swimmer = true
	d.mouth = Vector2(16, -22)
	d.voice_attack = "goose_honk"
	d.voice_attack_count = 3
	d.voice_ko = "goose_honk_3"
	d.voice_select = "goose_honk_2"
	d.particle_color = Color("f6f3ec")
	d.rating = {"power": 3, "speed": 4, "weight": 2, "air": 4}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.12, [hb(0.0, 0.07, Vector2(12, -12), Vector2(13, 9), 175.0, 24.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.12, [hb(0.0, 0.12, Vector2(0, -9), Vector2(26, 18), 160.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.22, 0.16, 0.3, [hb(0.0, 0.16, Vector2(26, -10), Vector2(42, 28), 360.0, 16.0, 2, {"hitstop": 0.05})],
			{"charge": true, "special": "honk", "sfx": "goose_honk", "heavy": true, "hit_sfx": "hit_heavy"}),
		"heavy_air": mv("heavy_air", 0.1, 0.6, 0.2, [hb(0.0, 0.6, Vector2(8, -4), Vector2(18, 12), 380.0, -30.0, 2)],
			{"special": "goose_dive", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.18, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _llama() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "PTOO!"
	d.id = &"llama"
	d.display_name = "DOLLY"
	d.tagline = "THE LLAMA"
	d.blurb = "Judgmental. Spits first, asks never. Slime makes you slide."
	d.body_size = Vector2(15, 20)
	d.weight = 1.36
	d.run_speed = 112.0
	d.jump_v = -302.0
	d.air_jump_v = -290.0
	d.air_jumps = 1
	d.hold_height = 26.0
	d.mouth = Vector2(15, -21)
	d.voice_attack = "llama_hum"
	d.voice_attack_count = 2
	d.voice_ko = "llama_hum_2"
	d.voice_select = "llama_hum"
	d.particle_color = Color("f3e8cf")
	d.rating = {"power": 3, "speed": 3, "weight": 3, "air": 3}
	d.moves = {
		"light": mv("light", 0.06, 0.08, 0.13, [hb(0.0, 0.08, Vector2(13, -18), Vector2(16, 14), 210.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.06, 0.12, 0.13, [hb(0.0, 0.12, Vector2(0, -11), Vector2(28, 22), 190.0, 55.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.2, 0.08, 0.28, [], {"charge": true, "special": "spit", "sfx": "llama_spit", "heavy": true}),
		"heavy_air": mv("heavy_air", 0.12, 0.08, 0.2, [], {"special": "spit_down", "sfx": "llama_spit", "heavy": true, "air": true, "lock_x": false}),
	}
	return d


static func _bunny() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "THUMP!"
	d.id = &"bunny"
	d.display_name = "POM POM"
	d.tagline = "THE BUNNY"
	d.blurb = "Tiny, fluffy, and absolutely feral. Burrows under you. Pops up angry."
	d.body_size = Vector2(11, 12)
	d.weight = 0.78
	d.run_speed = 128.0
	d.ground_accel = 1200.0
	d.jump_v = -345.0
	d.air_jump_v = -280.0
	d.air_jumps = 2
	d.gravity = 830.0
	d.fall_speed = 320.0
	d.hold_height = 16.0
	d.voice_attack = "bunny_squeak"
	d.voice_attack_count = 2
	d.voice_ko = "bunny_squeak_2"
	d.voice_select = "bunny_thump"
	d.particle_color = Color("fbf7ef")
	d.rating = {"power": 2, "speed": 5, "weight": 1, "air": 4}
	d.moves = {
		"light": mv("light", 0.04, 0.06, 0.1, [hb(0.0, 0.06, Vector2(10, -6), Vector2(13, 10), 170.0, 26.0, 1)]),
		"light_air": mv("light_air", 0.04, 0.16, 0.1, [
			hb(0.0, 0.07, Vector2(8, -5), Vector2(16, 12), 80.0, 30.0, 1, {"group": 0}),
			hb(0.08, 0.16, Vector2(8, -5), Vector2(16, 12), 180.0, 40.0, 1, {"group": 1}),
		], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.16, 1.4, 0.24, [hb(0.0, 0.14, Vector2(0, -9), Vector2(22, 24), 540.0, 80.0, 2)],
			{"special": "burrow", "sfx": "burrow_dig", "heavy": true, "hit_sfx": "hit_heavy"}),
		"heavy_air": mv("heavy_air", 0.06, 0.6, 0.14, [hb(0.0, 0.6, Vector2(0, 2), Vector2(16, 9), 350.0, -65.0, 2)],
			{"special": "bunny_stomp", "sfx": "fastfall", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.12, "hit_sfx": "bunny_thump"}),
	}
	return d


static func _frog() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "RIBBIT!"
	d.id = &"frog"
	d.display_name = "RIBBERT"
	d.tagline = "THE FROG"
	d.blurb = "Sticky, slimy, and weirdly confident. The tongue grabs anything."
	d.body_size = Vector2(14, 11)
	d.weight = 0.92
	d.run_speed = 106.0
	d.jump_v = -328.0
	d.air_jump_v = -276.0
	d.air_jumps = 1
	d.gravity = 820.0
	d.hold_height = 14.0
	d.swimmer = true
	d.mouth = Vector2(12, -7)
	d.voice_attack = "frog_ribbit"
	d.voice_attack_count = 3
	d.voice_ko = "frog_croak"
	d.voice_select = "frog_ribbit_2"
	d.particle_color = Color("7cc85a")
	d.rating = {"power": 3, "speed": 3, "weight": 2, "air": 4}
	d.moves = {
		"light": mv("light", 0.05, 0.08, 0.13, [hb(0.0, 0.08, Vector2(22, -6), Vector2(26, 6), 150.0, 22.0, 1)], {"special": "tongue_flick", "sfx": "tongue_shoot"}),
		"light_air": mv("light_air", 0.05, 0.1, 0.12, [hb(0.0, 0.1, Vector2(16, -2), Vector2(22, 8), 165.0, 34.0, 1)], {"special": "tongue_flick", "sfx": "tongue_shoot", "air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.12, 0.9, 0.2, [], {"special": "tongue", "sfx": "tongue_shoot", "heavy": true}),
		"heavy_air": mv("heavy_air", 0.08, 0.9, 0.16, [], {"special": "tongue", "sfx": "tongue_shoot", "heavy": true, "air": true, "lock_x": false}),
	}
	return d


static func _turkey() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "GOBBLE!"
	d.id = &"turkey"
	d.display_name = "GOBBLES"
	d.tagline = "THE TURKEY"
	d.blurb = "Puffs up. Panics. Mostly panics. Huge when puffed, and bouncy."
	d.body_size = Vector2(16, 16)
	d.weight = 1.0
	d.run_speed = 112.0
	d.jump_v = -292.0
	d.air_jump_v = -256.0
	d.air_jumps = 1
	d.hold_height = 19.0
	d.voice_attack = "turkey_gobble"
	d.voice_attack_count = 3
	d.voice_ko = "turkey_gobble_3"
	d.voice_select = "turkey_gobble_2"
	d.particle_color = Color("9a6a3e")
	d.rating = {"power": 3, "speed": 3, "weight": 3, "air": 2}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.13, [hb(0.0, 0.07, Vector2(12, -10), Vector2(12, 10), 180.0, 28.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.13, [hb(0.0, 0.12, Vector2(0, -8), Vector2(26, 18), 165.0, 55.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.24, 0.1, 0.22, [hb(0.0, 0.1, Vector2(0, -14), Vector2(36, 30), 360.0, 45.0, 2)],
			{"charge": true, "special": "puff", "sfx": "puff_up", "heavy": true, "hit_sfx": "trampoline_boing"}),
		"heavy_air": mv("heavy_air", 0.15, 1.4, 0.22, [hb(0.0, 1.4, Vector2(0, 2), Vector2(20, 10), 320.0, -70.0, 2)],
			{"special": "ground_pound", "sfx": "fastfall", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.22, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _cat() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "MROWW!"
	d.id = &"cat"
	d.display_name = "MR. WHISKERS"
	d.tagline = "THE CAT"
	d.blurb = "Knocks things off ledges. On purpose. Zoomies bounce off walls."
	d.body_size = Vector2(14, 12)
	d.weight = 0.96
	d.run_speed = 132.0
	d.ground_accel = 1100.0
	d.jump_v = -306.0
	d.air_jump_v = -270.0
	d.air_jumps = 1
	d.wall_cling = true
	d.prop_bat_mult = 1.5
	d.hold_height = 15.0
	d.voice_attack = "cat_meow"
	d.voice_attack_count = 2
	d.voice_ko = "cat_yowl"
	d.voice_select = "cat_meow"
	d.particle_color = Color("f0a040")
	d.rating = {"power": 3, "speed": 5, "weight": 2, "air": 4}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.11, [hb(0.0, 0.07, Vector2(12, -8), Vector2(13, 10), 175.0, 35.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.11, [hb(0.0, 0.12, Vector2(0, -7), Vector2(24, 16), 165.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.16, 0.55, 0.3, [hb(0.0, 2.0, Vector2(6, -6), Vector2(20, 12), 420.0, 35.0, 2)],
			{"charge": true, "special": "zoomies", "sfx": "zoomies", "heavy": true, "hit_sfx": "hit_heavy"}),
		"heavy_air": mv("heavy_air", 0.08, 0.6, 0.2, [hb(0.0, 0.6, Vector2(8, -4), Vector2(16, 12), 420.0, 40.0, 2)],
			{"special": "pounce", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.14, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _sheep() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "BAA!"
	d.id = &"sheep"
	d.display_name = "WOOLBERT"
	d.tagline = "THE SHEEP"
	d.blurb = "Soft, round and sleepy. Sings you a lullaby, then throws you off a cliff."
	d.body_size = Vector2(20, 17)
	d.weight = 1.18
	d.run_speed = 104.0
	d.jump_v = -296.0
	d.air_jump_v = -262.0
	d.air_jumps = 1
	d.gravity = 780.0
	d.fall_speed = 300.0
	d.prop_kb_mult = 0.75
	d.hold_height = 22.0
	d.mouth = Vector2(16, -11)
	d.voice_attack = "sheep_baa"
	d.voice_attack_count = 2
	d.voice_ko = "sheep_baa_3"
	d.voice_select = "sheep_baa"
	d.particle_color = Color("f3ecdc")
	d.rating = {"power": 2, "speed": 2, "weight": 3, "air": 3}
	d.moves = {
		"light": mv("light", 0.06, 0.08, 0.14, [hb(0.0, 0.08, Vector2(13, -10), Vector2(14, 12), 215.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.14, 0.13, [hb(0.0, 0.14, Vector2(0, -9), Vector2(28, 22), 170.0, 55.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.3, 0.12, 0.36, [], {"charge": true, "special": "lullaby", "sfx": "lullaby", "heavy": true}),
		"heavy_air": mv("heavy_air", 0.12, 0.1, 0.12, [hb(0.0, 0.1, Vector2(0, -8), Vector2(28, 22), 245.0, 60.0, 1)],
			{"special": "wool_cloud", "sfx": "wool_poof", "heavy": true, "air": true, "lock_x": false}),
	}
	return d


static func _skunk() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "PFFT!"
	d.id = &"skunk"
	d.display_name = "STANLEY"
	d.tagline = "THE SKUNK"
	d.blurb = "Polite. Well-groomed. Absolutely lethal to stand near."
	d.body_size = Vector2(19, 13)
	d.weight = 0.95
	d.run_speed = 116.0
	d.jump_v = -300.0
	d.air_jump_v = -266.0
	d.air_jumps = 1
	d.stink_immune = true
	d.hold_height = 16.0
	d.mouth = Vector2(15, -8)
	d.voice_attack = "skunk_chitter"
	d.voice_attack_count = 1
	d.voice_ko = "skunk_squeal"
	d.voice_select = "skunk_chitter_2"
	d.particle_color = Color("f4f1ea")
	d.rating = {"power": 3, "speed": 4, "weight": 2, "air": 3}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.12, [hb(0.0, 0.07, Vector2(12, -9), Vector2(15, 12), 180.0, 35.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.12, [hb(0.0, 0.12, Vector2(0, -8), Vector2(26, 18), 165.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.24, 0.12, 0.3, [hb(0.0, 0.12, Vector2(18, -8), Vector2(24, 18), 170.0, 35.0, 1)],
			{"charge": true, "special": "stink_bomb", "sfx": "stink_spray", "heavy": true}),
		"heavy_air": mv("heavy_air", 0.06, 0.22, 0.22, [hb(0.0, 0.22, Vector2(0, 6), Vector2(18, 12), 280.0, -70.0, 2)],
			{"special": "fart_jet", "sfx": "fart", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _possum() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "X_X"
	d.id = &"possum"
	d.display_name = "OPHELIA"
	d.tagline = "THE POSSUM"
	d.blurb = "Plays dead. Is not dead. Do NOT poke her."
	d.body_size = Vector2(21, 14)
	d.weight = 0.9
	d.run_speed = 114.0
	d.jump_v = -300.0
	d.air_jump_v = -264.0
	d.air_jumps = 1
	d.throw_mult = 1.2
	d.hold_height = 16.0
	d.mouth = Vector2(16, -8)
	d.voice_attack = "possum_hiss"
	d.voice_attack_count = 2
	d.voice_ko = "possum_screech"
	d.voice_select = "possum_hiss"
	d.particle_color = Color("c9c3cf")
	d.rating = {"power": 3, "speed": 3, "weight": 2, "air": 3}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.12, [hb(0.0, 0.07, Vector2(13, -7), Vector2(14, 10), 185.0, 28.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.12, [hb(0.0, 0.12, Vector2(0, -6), Vector2(26, 16), 165.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.1, 99.0, 0.25, [], {"special": "play_dead", "sfx": "play_dead", "heavy": true}),
		"heavy_air": mv("heavy_air", 0.1, 0.8, 0.2, [hb(0.0, 0.8, Vector2(0, -2), Vector2(22, 10), 380.0, -60.0, 2)],
			{"special": "dead_drop", "sfx": "play_dead", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.2, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _dog() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "WOOF!"
	d.id = &"dog"
	d.display_name = "BISCUIT"
	d.tagline = "THE DOG"
	d.blurb = "Good boy. Best boy. Digs up things that should stay buried."
	d.body_size = Vector2(18, 15)
	d.weight = 1.08
	d.run_speed = 126.0
	d.ground_accel = 1050.0
	d.jump_v = -306.0
	d.air_jump_v = -270.0
	d.air_jumps = 1
	d.catch_window = 0.4
	d.hold_height = 18.0
	d.mouth = Vector2(16, -16)
	d.voice_attack = "dog_bark"
	d.voice_attack_count = 2
	d.voice_ko = "dog_howl"
	d.voice_select = "dog_bark_2"
	d.particle_color = Color("d9a55a")
	d.rating = {"power": 3, "speed": 4, "weight": 3, "air": 3}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.12, [hb(0.0, 0.07, Vector2(13, -8), Vector2(15, 10), 220.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.12, [hb(0.0, 0.12, Vector2(0, -7), Vector2(26, 18), 170.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.12, 0.6, 0.36, [hb(0.0, 0.6, Vector2(-15, -5), Vector2(16, 12), 300.0, 35.0, 2, {"back": true})],
			{"charge": true, "special": "dig", "sfx": "dig_dirt", "heavy": true}),
		"heavy_air": mv("heavy_air", 0.08, 0.7, 0.2, [hb(0.0, 0.7, Vector2(10, -4), Vector2(18, 12), 440.0, -35.0, 2)],
			{"special": "fetch_dive", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.14, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _donkey() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "HEE-HAW!"
	d.id = &"donkey"
	d.display_name = "DOUG"
	d.tagline = "THE DONKEY"
	d.blurb = "Will not move. Cannot be moved. Will kick."
	d.body_size = Vector2(21, 19)
	d.weight = 1.15
	d.run_speed = 104.0
	d.jump_v = -300.0
	d.air_jump_v = -262.0
	d.air_jumps = 1
	d.stubborn = true
	d.hold_height = 22.0
	d.mouth = Vector2(18, -16)
	d.voice_attack = "donkey_heehaw"
	d.voice_attack_count = 2
	d.voice_ko = "donkey_heehaw_3"
	d.voice_select = "donkey_heehaw"
	d.particle_color = Color("9a8f86")
	d.rating = {"power": 4, "speed": 2, "weight": 4, "air": 2}
	d.moves = {
		"light": mv("light", 0.06, 0.08, 0.14, [hb(0.0, 0.08, Vector2(14, -10), Vector2(15, 12), 200.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.06, 0.12, 0.13, [hb(0.0, 0.12, Vector2(4, -10), Vector2(26, 18), 180.0, 45.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.1, 99.0, 0.34, [], {"special": "stubborn", "sfx": "hoof_plant", "heavy": true, "hit_sfx": "hit_heavy"}),
		"heavy_air": mv("heavy_air", 0.08, 0.14, 0.22, [
			hb(0.0, 0.14, Vector2(14, -4), Vector2(16, 14), 420.0, 35.0, 2),
			hb(0.0, 0.14, Vector2(-14, -4), Vector2(16, 14), 420.0, 35.0, 2, {"back": true}),
		], {"sfx": "buck_kick", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.16, "hit_sfx": "hit_heavy"}),
	}
	return d


static func _hedgehog() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "SPIKY!"
	d.id = &"hedgehog"
	d.display_name = "PRICKLES"
	d.tagline = "THE HEDGEHOG"
	d.blurb = "Small, round, pointy. Rolls around like a bowling ball of regret."
	d.body_size = Vector2(14, 11)
	d.weight = 0.74
	d.run_speed = 120.0
	d.ground_accel = 1100.0
	d.jump_v = -318.0
	d.air_jump_v = -276.0
	d.air_jumps = 1
	d.gravity = 820.0
	d.spiky = true
	d.hold_height = 14.0
	d.mouth = Vector2(9, -4)
	d.voice_attack = "hedgehog_squeak"
	d.voice_attack_count = 1
	d.voice_ko = "hedgehog_squeal"
	d.voice_select = "hedgehog_huff"
	d.particle_color = Color("8a5a36")
	d.rating = {"power": 3, "speed": 4, "weight": 1, "air": 3}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.11, [hb(0.0, 0.07, Vector2(11, -6), Vector2(13, 10), 175.0, 30.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.11, [hb(0.0, 0.12, Vector2(0, -6), Vector2(22, 16), 160.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.16, 1.6, 0.28, [hb(0.0, 3.0, Vector2(0, -6), Vector2(18, 14), 400.0, 35.0, 2)],
			{"special": "spin_ball", "sfx": "spin_roll", "heavy": true, "hit_sfx": "spike_poke"}),
		"heavy_air": mv("heavy_air", 0.08, 0.8, 0.18, [hb(0.0, 0.8, Vector2(0, -4), Vector2(16, 14), 380.0, -55.0, 2)],
			{"special": "spike_bomb", "sfx": "spin_roll", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.12, "hit_sfx": "spike_poke"}),
	}
	return d


## The fox's heavy is a slip: an untouchable dash (dash_speed px/s for dash_time
## s, plus dash_charge s at full charge) that stops as soon as it has passed
## through an animal, at a wall or at a ledge, then a back kick (kick_kb at
## kick_angle) on the way out. Kicking an animal that faces away is a SNEAK
## ATTACK (sneak_mult). The air version runs once per jump.
# TODO(joel): name, tagline, blurb, heavy word, tips and announcer lines
# (data/announcer.json) are drafts from 2026-09-29; approve or rewrite.
static func _fox() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "YIP!"
	d.id = &"fox"
	d.display_name = "ROXY"
	d.tagline = "THE FOX"
	d.blurb = "Henhouse raider. Slips right through you, then kicks you from behind."
	d.body_size = Vector2(16, 14)
	d.weight = 0.84
	d.run_speed = 134.0
	d.ground_accel = 1150.0
	d.jump_v = -312.0
	d.air_jump_v = -274.0
	d.air_jumps = 1
	d.light_footed = true
	d.hold_height = 18.0
	d.mouth = Vector2(16, -16)
	d.voice_attack = "fox_yip"
	d.voice_attack_count = 2
	d.voice_ko = "fox_scream"
	d.voice_select = "fox_yip_2"
	d.particle_color = Color("dc6a2b")
	d.rating = {"power": 3, "speed": 5, "weight": 1, "air": 4}
	var slip := {"dash_speed": 380.0, "dash_time": 0.2, "dash_charge": 0.12, "kick_kb": 430.0, "kick_angle": 38.0, "sneak_mult": 1.2}
	var heavy := {"charge": true, "special": "slip", "sfx": "fox_slip", "heavy": true, "hit_sfx": "kick"}
	heavy.merge(slip)
	var heavy_air := {"special": "slip_air", "sfx": "fox_slip", "heavy": true, "air": true, "lock_x": false, "landing_lag": 0.12, "hit_sfx": "kick"}
	heavy_air.merge(slip)
	heavy_air["dash_time"] = 0.22
	d.moves = {
		"light": mv("light", 0.04, 0.06, 0.1, [hb(0.0, 0.06, Vector2(12, -9), Vector2(13, 9), 170.0, 28.0, 1)], {"hit_sfx": "peck"}),
		"light_air": mv("light_air", 0.05, 0.12, 0.11, [hb(0.0, 0.12, Vector2(0, -7), Vector2(26, 16), 160.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.1, 0.4, 0.24, [], heavy),
		"heavy_air": mv("heavy_air", 0.06, 0.4, 0.2, [], heavy_air),
	}
	return d


## The raccoon's heavy is a snatch: a swipe whose hit takes whatever the victim
## holds (the raccoon ends up holding it, and the victim only gets a shove:
## snatch_kb times the knockback). Loose or flying junk in reach is grabbed
## too. An empty-handed victim just gets swiped.
# TODO(joel): name, tagline, blurb, heavy word, tips and announcer lines
# (data/announcer.json) are drafts from 2026-09-29; approve or rewrite.
static func _raccoon() -> AnimalDef:
	var d := AnimalDef.new()
	d.heavy_word = "GIMME!"
	d.id = &"raccoon"
	d.display_name = "RINGO"
	d.tagline = "THE RACCOON"
	d.blurb = "Masked bandit. Swipes the junk right out of your hands. It's his junk now."
	d.body_size = Vector2(18, 14)
	d.weight = 1.0
	d.run_speed = 114.0
	d.jump_v = -300.0
	d.air_jump_v = -266.0
	d.air_jumps = 1
	d.wall_cling = true
	d.hold_height = 17.0
	d.mouth = Vector2(15, -14)
	d.voice_attack = "raccoon_chitter"
	d.voice_attack_count = 2
	d.voice_ko = "raccoon_screech"
	d.voice_select = "raccoon_chitter_2"
	d.particle_color = Color("8f877e")
	d.rating = {"power": 3, "speed": 3, "weight": 3, "air": 3}
	d.moves = {
		"light": mv("light", 0.05, 0.07, 0.12, [hb(0.0, 0.07, Vector2(13, -8), Vector2(14, 10), 185.0, 28.0, 1)]),
		"light_air": mv("light_air", 0.05, 0.12, 0.12, [hb(0.0, 0.12, Vector2(0, -7), Vector2(26, 16), 165.0, 50.0, 1)], {"air": true, "lock_x": false}),
		"heavy": mv("heavy", 0.14, 0.1, 0.3, [hb(0.0, 0.1, Vector2(16, -9), Vector2(22, 16), 400.0, 34.0, 2)],
			{"charge": true, "special": "snatch", "lunge": Vector2(150, 0), "sfx": "swing_heavy", "heavy": true, "hit_sfx": "hit_heavy", "snatch_kb": 0.5}),
		"heavy_air": mv("heavy_air", 0.08, 0.14, 0.2, [hb(0.0, 0.14, Vector2(11, -3), Vector2(22, 16), 360.0, 40.0, 2)],
			{"special": "snatch", "sfx": "swing_heavy", "heavy": true, "air": true, "lock_x": false, "hit_sfx": "hit_heavy", "snatch_kb": 0.5}),
	}
	return d
