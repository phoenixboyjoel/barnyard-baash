class_name LobbyBrain
extends AiBrain
## A CPU animal hanging around the barn. It never picks fights: it pootles
## around its stall, hops, shows off a move now and then, and climbs into the
## wagon when the humans do. The front end sets `goal` every tick.

var goal := Vector2(240, 222)
var calm := true
var _fidget := 1.0


func think(f: Fighter, delta: float) -> InputFrame:
	for i in 4:
		_want_tap[i] = false
		_want_hold[i] = false
	_move = Vector2.ZERO
	_fidget -= delta
	match f.st:
		Fighter.St.HELD, Fighter.St.DIZZY:
			_mash(f)
		Fighter.St.HITSTUN, Fighter.St.THROWN, Fighter.St.SPAWN:
			pass
		_:
			var dx := goal.x - f.global_position.x
			if absf(dx) > 10.0 or absf(goal.y - f.global_position.y) > 20.0:
				_seek(f, goal, 8.0)
			elif _fidget <= 0.0:
				_fidget = rng.randf_range(1.2, 3.2)
				var r := rng.randf()
				if r < 0.35 and f.is_on_floor():
					_tap(InputFrame.JUMP)
				elif r < 0.55 and not _human_near(f, 44.0):
					_tap(InputFrame.LIGHT)
				elif r < 0.75:
					_move.x = -1.0 if rng.randf() < 0.5 else 1.0
	return _finalize()


func _human_near(f: Fighter, radius: float) -> bool:
	for o in f.arena.fighters:
		if o != f and o.brain == null and o.center().distance_to(f.center()) < radius:
			return true
	return false
