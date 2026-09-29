extends Node

# Tracks per-fighter stocks; emits match_ended via EventBus when one fighter remains.
# Wave 1: single round, first-to-zero-stocks loses, last-alive wins.
# Wave 2 will layer best-of-N rounds on top via a `round_index` and a per-round reset.

var stocks: Dictionary = {}   # slot -> stocks remaining
var match_active: bool = false

func _ready() -> void:
	EventBus.fighter_ko.connect(_on_fighter_ko)

func init_match(active_slots: Array) -> void:
	stocks.clear()
	for s in active_slots:
		stocks[int(s)] = GameConfig.STOCKS_DEFAULT
	match_active = true
	EventBus.match_started.emit()

func has_stocks(slot: int) -> bool:
	return int(stocks.get(slot, 0)) > 0

func remaining_stocks(slot: int) -> int:
	return int(stocks.get(slot, 0))

func _on_fighter_ko(slot: int, _by_slot: int) -> void:
	if not match_active:
		return
	if not stocks.has(slot):
		return
	stocks[slot] = max(0, int(stocks[slot]) - 1)
	if _alive_count() <= 1:
		var winner := _last_alive()
		match_active = false
		EventBus.match_ended.emit(winner)

func _alive_count() -> int:
	var n := 0
	for s in stocks.values():
		if int(s) > 0:
			n += 1
	return n

func _last_alive() -> int:
	for slot in stocks:
		if int(stocks[slot]) > 0:
			return int(slot)
	return -1
