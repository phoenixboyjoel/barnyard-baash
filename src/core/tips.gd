class_name Tips
extends RefCounted
## One-line tips for the downtime between rounds (scoreboard and perk pick).
## Dealt from a shuffled deck so nobody sees a repeat until all have shown.

const LIST := [
	"Hold HEAVY to charge it. A full charge launches way further.",
	"Press GRAB just before thrown junk hits you to CATCH it.",
	"Every hit fills your rattle meter. Rattled animals fly further.",
	"DIZZY animals can be picked up with GRAB and thrown off the farm.",
	"Hold DOWN + JUMP to drop through wooden platforms.",
	"Aim your throws with the stick: up lobs, down spikes.",
	"Two animals hitting one target at once is a TEAM SLAP: extra launch.",
	"FARMER'S COMING? Freeze. Anybody still moving goes in the sack.",
	"Knocked out? As a ghost, LIGHT drops eggs and HEAVY yells BOO.",
	"Cursed perk cards are strong, with a catch. Read the small print.",
	"The slingshot holds six pebbles. The corn cannon has two big booms.",
	"Hold LIGHT with the leaf blower to push everybody away.",
	"A cream pie to the face means left is right for a while.",
	"Hit a sleeping animal for a rude wake-up: it flies extra far.",
	"Possums play dead. Hit one and get a SURPRISE.",
	"The donkey soaks up hits, then bucks back harder for each one.",
	"Grabbing a hedgehog hurts. Hit it instead.",
	"The fox slips right through you, then kicks. Turn around!",
	"Holding junk near a raccoon? It's about to be HIS junk.",
	"Skunk clouds make everyone stinky. Except the skunk.",
	"Charge the dog's HEAVY longer to dig up rarer junk. Even weapons.",
	"Mud Wallow: only one animal in the mud scores. Shove them out!",
	"Golden Egg: getting hit drops the egg. Go bonk the holder.",
	"Hot Potato: land any hit to pass the ticking egg.",
	"Mud slows everyone in the Pig Pen. Except the pig.",
	"Swimming? Jump to paddle up.",
	"Hold a balloon and you float.",
	"Horseshoes come back like a boomerang. Duck.",
	"Attacks change in the air. Try HEAVY in the air with every animal.",
	"About a third of rounds are CLASSIC: no wild rule at all.",
	"Losing rounds is how you get perks. Perks stack all match.",
	"Try ANIMAL SHUFFLE in House Rules: a new animal every round.",
	"Lasso: LIGHT throws the loop. Whoever it catches gets YOINKED.",
	"A rake on the ground is a trap. Yes, even the one you threw.",
]

static var _deck: Array = []


static func next(rng: RandomNumberGenerator) -> String:
	if _deck.is_empty():
		_deck = range(LIST.size())
		for i in range(_deck.size() - 1, 0, -1):
			var j := rng.randi() % (i + 1)
			var tmp = _deck[i]
			_deck[i] = _deck[j]
			_deck[j] = tmp
	return LIST[int(_deck.pop_back())]
