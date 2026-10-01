class_name StageOrchard
extends Stage
## An apple orchard at golden hour: two trees whose branches are the ledges,
## a plank hung between them on ropes, a ditch in the middle, and a beehive
## hanging over it that really should not be hit.

var hive: Hive


func _init() -> void:
	id = &"orchard"
	display_name = "THE ORCHARD"
	subtitle = "Leave the bees alone."
	music = "music_windmill"
	sky = [Color("f2a95a"), Color("ffe0a0")]
	prop_weights = {&"pumpkin": 3, &"watermelon": 2, &"haybale": 2, &"egg": 2, &"beehive": 2, &"horseshoe": 1, &"pitchfork": 1, &"banana_peel": 1}


func _layout() -> void:
	add_solid(Rect2(40, 222, 176, 64), "grass")
	add_solid(Rect2(264, 222, 176, 64), "grass")
	add_platform(56, 168, 162, "beam")
	add_platform(92, 148, 118, "beam")
	add_platform(312, 424, 162, "beam")
	add_platform(332, 388, 118, "beam")
	add_platform(200, 280, 140, "wood")
	spawns = [Vector2(100, 222), Vector2(380, 222), Vector2(170, 222), Vector2(310, 222)]
	respawns = [Vector2(240, 100), Vector2(120, 90), Vector2(360, 90)]
	drop_xs = [100.0, 170.0, 240.0, 310.0, 380.0]


func _after_layout() -> void:
	hive = Hive.new()
	add_child(hive)
	hive.setup(arena, Vector2(240, 0), 72.0)
	arena.hittables.append(hive)


# ---------------------------------------------------------------- online mirror
## [base, hive]
func net_pack() -> Array:
	var a := super.net_pack()
	a.append(hive.net_pack() if hive != null else PackedByteArray())
	return a


func net_apply(a: Array, b: Array, k: float) -> void:
	super.net_apply(a, b, k)
	var ra := net_buf(a, 1)
	if ra == null or hive == null or ra.get_size() < 7:
		return
	var rb := net_buf(b, 1)
	hive.net_apply(ra.data_array, rb.data_array if rb != null else PackedByteArray(), k)
