class_name Perks
extends RefCounted
## ROUNDS-style perk cards. After every round the animals that did not win
## (the losing team, or everyone on a draw) each pick one of three cards. Perks
## last the rest of the match and stack; they are the catch-up mechanic.

## id -> name, description, colour theme, and whether it can be taken again.
const CARDS := {
	&"big_bones": {"name": "BIG BONES", "desc": "Bigger, and much harder to launch.", "col": "e8413c", "stack": false},
	&"shrimpy": {"name": "SHRIMPY", "desc": "Tiny and quick. Hard to hit.", "col": "3fc35a", "stack": false},
	&"springy": {"name": "SPRINGY HOOVES", "desc": "Jump higher. One extra air jump.", "col": "3d86ee", "stack": false},
	&"beefcake": {"name": "BEEFCAKE", "desc": "Your hits launch 20% harder.", "col": "e8413c", "stack": true},
	&"second_wind": {"name": "SECOND WIND", "desc": "One extra life every round.", "col": "f2c230", "stack": false},
	&"hard_hat": {"name": "HARD HAT", "desc": "Your first big hit each life bounces off.", "col": "f2c230", "stack": false},
	&"glider": {"name": "GLIDER", "desc": "Hold jump to glide down slowly.", "col": "3d86ee", "stack": false},
	&"quarterback": {"name": "QUARTERBACK", "desc": "Throw junk harder. Catch it easier.", "col": "3fc35a", "stack": false},
	&"gassy": {"name": "GASSY", "desc": "Getting hit lets one rip. Stink cloud!", "col": "3fc35a", "stack": false},
	&"porcupine": {"name": "PORCUPINE", "desc": "Hit me up close and get poked back.", "col": "e8413c", "stack": false},
	&"chill_pill": {"name": "CHILL PILL", "desc": "Rattle builds half as fast.", "col": "3d86ee", "stack": false},
	&"egg_layer": {"name": "EGG LAYER", "desc": "Lay a free egg every few seconds.", "col": "f2c230", "stack": false},
	&"speed_demon": {"name": "SPEED DEMON", "desc": "Run 20% faster.", "col": "3d86ee", "stack": false},
	&"unbothered": {"name": "UNBOTHERED", "desc": "Immune to slime, stink, confusion, sleep.", "col": "ff8ad8", "stack": false},
	&"heavy_lander": {"name": "HEAVY LANDER", "desc": "Hard landings make a shockwave.", "col": "e8413c", "stack": false},
	&"glass_cannon": {"name": "GLASS CANNON", "desc": "CURSED: your hits +40%, you take +30%.", "col": "8a4ade", "stack": false, "cursed": true},
	&"jetpack": {"name": "JETPACK HOOVES", "desc": "Hold jump in the air to hover.", "col": "3d86ee", "stack": false},
	&"magnet": {"name": "JUNK MAGNET", "desc": "Loose junk drifts toward you.", "col": "3fc35a", "stack": false},
	&"last_laugh": {"name": "LAST LAUGH", "desc": "Get knocked out? Take them with you. KABOOM.", "col": "e8413c", "stack": false},
	&"lucky_clover": {"name": "LUCKY CLOVER", "desc": "One hit in five just... misses you.", "col": "3fc35a", "stack": false},
	&"bulldozer": {"name": "BULLDOZER", "desc": "CURSED: shove anyone you run into. Hard to stop.", "col": "8a4ade", "stack": false, "cursed": true},
}
const ORDER: Array[StringName] = [&"big_bones", &"shrimpy", &"springy", &"beefcake", &"second_wind", &"hard_hat", &"glider",
	&"quarterback", &"gassy", &"porcupine", &"chill_pill", &"egg_layer", &"speed_demon", &"unbothered", &"heavy_lander",
	&"glass_cannon", &"jetpack", &"magnet", &"last_laugh", &"lucky_clover", &"bulldozer"]
const HAND := 3


static func card_name(id: StringName) -> String:
	return str(CARDS.get(id, {}).get("name", str(id).to_upper()))


static func card_desc(id: StringName) -> String:
	return str(CARDS.get(id, {}).get("desc", ""))


static func card_color(id: StringName) -> Color:
	return Color(str(CARDS.get(id, {}).get("col", "c9c9c9")))


static func is_cursed(id: StringName) -> bool:
	return bool(CARDS.get(id, {}).get("cursed", false))


static func icon_index(id: StringName) -> int:
	return ORDER.find(id)


## Three different cards this animal can still take. Big Bones and Shrimpy
## cancel each other out, so owning one removes the other from the deck.
static func roll(rng: RandomNumberGenerator, owned: Array) -> Array[StringName]:
	var pool: Array[StringName] = []
	for id in ORDER:
		if id in owned and not bool(CARDS[id]["stack"]):
			continue
		if (id == &"big_bones" and &"shrimpy" in owned) or (id == &"shrimpy" and &"big_bones" in owned):
			continue
		pool.append(id)
	var hand: Array[StringName] = []
	while hand.size() < HAND and not pool.is_empty():
		var i := rng.randi() % pool.size()
		hand.append(pool[i])
		pool.remove_at(i)
	return hand
