extends Node
## Online play, host-authoritative (docs/design.md, Online).
##
## One machine HOSTS: it runs the only simulation, exactly like couch play.
## Every controller on a joined machine (a CLIENT) is relayed to the host and
## shows up there as one more input device ("r<peer>:<device>"), so joining a
## stall, the wardrobe, matches, perks and menus work for remote players with
## no special cases. Clients mirror the host's screens (see the mirror code
## further down). Transport is ENet over UDP, direct IP for now; a Steam lobby
## transport can replace it later without touching the rest.

enum Role { OFFLINE, HOST, CLIENT }

const PORT := 24680
## Remote machines a host accepts. Player slots are still capped at four.
const MAX_PEERS := 3
const BUTTONS := 4

signal status_changed(text: String)

var role: int = Role.OFFLINE
var status := ""
## Host: peer id -> {"index": 1.., "ping": seconds}
var peers: Dictionary = {}
## Host: remote device id -> {"move": Vector2, "held": [bool x4], "menu": [bool x9],
## "latch": [bool x4], "mlatch": [bool x9]}
var remote: Dictionary = {}

var _peer: ENetMultiplayerPeer
var _next_index := 1
## Client: devices this machine has used. Once active they keep reporting
## (their releases too); idle pads nobody touched stay quiet.
var _sent_active: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# after Controls has built this tick's frames, before anything reads them
	process_physics_priority = -999
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(_on_failed)
	multiplayer.server_disconnected.connect(_on_server_gone)


func is_online() -> bool:
	return role != Role.OFFLINE


func is_host() -> bool:
	return role == Role.HOST


func is_client() -> bool:
	return role == Role.CLIENT


## True on a client while it follows the host (its own game is switched off).
func mirroring() -> bool:
	return role == Role.CLIENT and mirror


func _set_status(text: String) -> void:
	status = text
	status_changed.emit(text)


# ================================================================== connect

## Opens this machine to friends on port. Returns OK or the ENet error.
func host(port: int = PORT) -> Error:
	leave()
	var p := ENetMultiplayerPeer.new()
	var err := p.create_server(port, MAX_PEERS)
	if err != OK:
		_set_status("Could not open port %d (error %d)" % [port, err])
		return err
	p.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	_peer = p
	multiplayer.multiplayer_peer = p
	role = Role.HOST
	_next_index = 1
	_set_status("Hosting on port %d" % port)
	return OK


func join(address: String, port: int = PORT) -> Error:
	leave()
	var p := ENetMultiplayerPeer.new()
	var err := p.create_client(address, port)
	if err != OK:
		_set_status("Could not reach %s (error %d)" % [address, err])
		return err
	p.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	_peer = p
	multiplayer.multiplayer_peer = p
	role = Role.CLIENT
	_set_status("Connecting to %s..." % address)
	return OK


func leave() -> void:
	var was_mirror := mirroring()
	if _peer != null:
		_peer.close()
	_peer = null
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	role = Role.OFFLINE
	peers.clear()
	remote.clear()
	mirror = false
	_snaps.clear()
	_ev_queue.clear()
	_clock_set = false
	pending_round = {}
	_set_status("")
	if was_mirror:
		_restore_own()


func _on_peer_connected(id: int) -> void:
	if role != Role.HOST:
		return
	peers[id] = {"index": _next_index, "ping": 0.0}
	_next_index += 1
	_set_status("Friend %d connected" % int(peers[id]["index"]))
	_welcome(id)


func _on_peer_disconnected(id: int) -> void:
	if role != Role.HOST:
		return
	peers.erase(id)
	for d in remote.keys():
		if str(d).begins_with("r%d:" % id):
			remote.erase(d)
	_set_status("A friend left")


func _on_connected() -> void:
	_set_status("Connected")
	_own_state = {"players": Game.players.duplicate(true), "rules": Game.rules.duplicate(true)}


func _on_failed() -> void:
	leave()
	_set_status("Could not connect")


func _on_server_gone() -> void:
	leave()
	_set_status("The host closed the barn")


## Client: back from someone else's barn to our own picks and rules.
var _own_state: Dictionary = {}


func _restore_own() -> void:
	Engine.time_scale = 1.0
	Audio.stop_all_loops()
	if not _own_state.is_empty():
		Game.players.assign(_own_state["players"])
		Game.rules = _own_state["rules"]
	_own_state = {}
	if Game.main != null:
		Game.main.show_screen(&"title")


## Host: a friend just connected; bring them to where we are.
func _welcome(id: int) -> void:
	if Game.main == null:
		return
	_rx_game.rpc_id(id, var_to_bytes(game_state(true)))
	var scr: Node = Game.main.current
	_rx_screen.rpc_id(id, str(Game.main.current_name), var_to_bytes(Game.main.current_params))
	if scr is Match and not (scr as Match).net_round.is_empty():
		_rx_round.rpc_id(id, var_to_bytes((scr as Match).net_round))


# ================================================================== remote input

## Host: the remote devices currently connected, for Controls.devices().
func remote_devices() -> Array[String]:
	var out: Array[String] = []
	for d in remote.keys():
		out.append(str(d))
	return out


func is_remote(device: String) -> bool:
	return device.begins_with("r") and device.contains(":")


func remote_move(device: String) -> Vector2:
	var r: Dictionary = remote.get(device, {})
	return r.get("move", Vector2.ZERO)


## Held buttons, plus any press that arrived since the last physics tick (so a
## tap shorter than a packet interval still lands once).
func remote_buttons(device: String) -> Array[bool]:
	var out: Array[bool] = [false, false, false, false]
	var r: Dictionary = remote.get(device, {})
	if r.is_empty():
		return out
	var h: Array = r["held"]
	var l: Array = r["latch"]
	for i in BUTTONS:
		out[i] = bool(h[i]) or bool(l[i])
	return out


func remote_menu(device: String) -> Array[bool]:
	var out: Array[bool] = []
	out.resize(Controls.MENU_COUNT)
	out.fill(false)
	var r: Dictionary = remote.get(device, {})
	if r.is_empty():
		return out
	var m: Array = r["menu"]
	var l: Array = r["mlatch"]
	for i in Controls.MENU_COUNT:
		out[i] = bool(m[i]) or bool(l[i])
	return out


## Controls calls this after each physics tick has read the latched presses.
func clear_latches() -> void:
	for d in remote:
		var r: Dictionary = remote[d]
		(r["latch"] as Array).fill(false)
		(r["mlatch"] as Array).fill(false)


func remote_label(device: String) -> String:
	var id := int(device.substr(1, device.find(":") - 1))
	if peers.has(id):
		return "ONLINE %d" % int(peers[id]["index"])
	return "ONLINE"


func _physics_process(_delta: float) -> void:
	if role == Role.CLIENT and multiplayer.multiplayer_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
		_send_inputs()


## Client: every local controller's state, every physics tick. Bits 0-3 are
## the buttons (held or pressed this tick), 4-12 the menu actions.
func _send_inputs() -> void:
	var pack: Array = []
	for d in Controls.local_devices():
		var f := Controls.frame(d)
		var bits := 0
		for i in BUTTONS:
			if f.held[i] or f.pressed[i]:
				bits |= 1 << i
		var m := Controls.raw_menu(d)
		for i in Controls.MENU_COUNT:
			if m[i]:
				bits |= 1 << (BUTTONS + i)
		if bits == 0 and f.move == Vector2.ZERO and not _sent_active.has(d):
			continue
		if bits != 0 or f.move != Vector2.ZERO:
			_sent_active[d] = true
		pack.append([d, snappedf(f.move.x, 0.01), snappedf(f.move.y, 0.01), bits])
	if not pack.is_empty():
		_rx_input.rpc_id(1, var_to_bytes(pack))



@rpc("any_peer", "call_remote", "unreliable_ordered", 1)
func _rx_input(data: PackedByteArray) -> void:
	if role != Role.HOST:
		return
	var id := multiplayer.get_remote_sender_id()
	if not peers.has(id):
		return
	var pack: Variant = bytes_to_var(data)
	if typeof(pack) != TYPE_ARRAY:
		return
	for e in pack:
		if typeof(e) != TYPE_ARRAY or (e as Array).size() < 4:
			continue
		var dev := "r%d:%s" % [id, str(e[0])]
		var r: Dictionary = remote.get(dev, {})
		if r.is_empty():
			var mb: Array[bool] = []
			mb.resize(Controls.MENU_COUNT)
			mb.fill(false)
			r = {"move": Vector2.ZERO, "held": [false, false, false, false], "latch": [false, false, false, false],
				"menu": mb.duplicate(), "mlatch": mb.duplicate()}
			remote[dev] = r
		r["move"] = Vector2(float(e[1]), float(e[2])).limit_length(1.0)
		var bits := int(e[3])
		for i in BUTTONS:
			var on := (bits >> i) & 1 == 1
			r["held"][i] = on
			if on:
				r["latch"][i] = true
		for i in Controls.MENU_COUNT:
			var on2 := (bits >> (BUTTONS + i)) & 1 == 1
			r["menu"][i] = on2
			if on2:
				r["mlatch"][i] = true


# ================================================================== mirror
# The host runs the only game. Clients follow its screens with the simulation
# switched off ("mirror" mode) and draw what the host sends:
# - the screen and its params, and each round's setup (reliable),
# - Game's shared state (players, rules, perks, scores) whenever it changes,
# - a snapshot of the current screen 30 times a second (unreliable),
# - every sound, effect, shake, banner and announcer line as an event
#   (reliable), played when the client's view reaches that moment.
# Clients show the host's past by INTERP_MS so two snapshots are always there
# to blend between.

const SNAP_HZ := 30.0
const INTERP_MS := 100.0

## Client: following the host's screens (no local simulation).
var mirror := false
## Client: device id -> label, as the host names them ("ONLINE 1", "PAD 1").
var labels: Dictionary = {}
## Client: the last round setup, kept until the match screen is ready for it.
var pending_round: Dictionary = {}

var _last_snap_ms := 0
var _events: Array = []
var _last_game := PackedByteArray()
var _snaps: Array = []
var _ev_queue: Array = []
var _clock_off := 0.0
var _clock_set := false
var _replay_key := ""


func now_ms() -> int:
	return Time.get_ticks_msec()


func _process(_delta: float) -> void:
	if role == Role.HOST:
		if not peers.is_empty():
			if now_ms() - _last_snap_ms >= int(1000.0 / SNAP_HZ):
				_last_snap_ms = now_ms()
				_send_snapshot()
			_flush_events()
	elif role == Role.CLIENT and mirror:
		_mirror_tick()


# ------------------------------------------------------------------ cosmetics

## Every sound, effect, shake, banner and announcer line goes through here
## first. Offline it just says yes. The host records the call for its clients
## and plays it. A mirroring client plays only the exact call being replayed,
## so nothing its own (switched-off) game would do plays twice.
func cos(target: String, method: StringName, args: Array = []) -> bool:
	if role == Role.HOST:
		if not peers.is_empty():
			_events.append([now_ms(), target, method, args])
		return true
	if role == Role.CLIENT and mirror:
		return _replay_key == target + "." + str(method)
	return true


## Client: run one cosmetic call locally as if the host had sent it (the
## music when a mirrored screen opens, before any event arrives).
func as_replay(target: String, method: StringName, fn: Callable) -> void:
	var was := _replay_key
	_replay_key = target + "." + str(method)
	fn.call()
	_replay_key = was


func _flush_events() -> void:
	if _events.is_empty():
		return
	_rx_events.rpc(var_to_bytes(_events))
	_events.clear()


@rpc("authority", "call_remote", "reliable", 0)
func _rx_events(data: PackedByteArray) -> void:
	var evs: Variant = bytes_to_var(data)
	if typeof(evs) == TYPE_ARRAY:
		_ev_queue.append_array(evs)


func _replay(e: Array) -> void:
	var target := str(e[1])
	var method := StringName(str(e[2]))
	var obj: Object = _resolve(target)
	if obj == null or not obj.has_method(method):
		return
	_replay_key = target + "." + str(method)
	obj.callv(method, e[3])
	_replay_key = ""


## A cosmetic target by its short name: A audio, J juice, N announcer, and on
## the current screen F effects, H the HUD, V<slot> a fighter's visual.
func _resolve(target: String) -> Object:
	match target:
		"A":
			return Audio
		"J":
			return Juice
		"N":
			return Announcer
	var scr: Node = Game.main.current if Game.main != null else null
	if scr == null:
		return null
	if target == "F":
		return scr.get("fx")
	if target == "H":
		return scr.get("hud")
	if target.begins_with("V") and scr is Match:
		var f: Fighter = (scr as Match).fighter_for_slot(int(target.substr(1)))
		return f.visual if f != null else null
	return null


# ------------------------------------------------------------------ shared state

## What every machine needs to agree on outside the current screen.
## Match stats (hits, throws...) change on every hit, so they only travel with
## screen changes and round starts (the results screen is where they show).
func game_state(with_stats: bool = false) -> Dictionary:
	var lab := {}
	for p in Game.players:
		var d := str(p["device"])
		if d != "":
			lab[d] = Controls.device_label(d)
	var g := {
		"players": Game.players, "rules": Game.rules, "perks": Game.perks,
		"round_wins": Game.round_wins, "team_wins": Game.team_wins, "round_number": Game.round_number,
		"last_winner": Game.last_winner, "round_mode": Game.round_mode, "labels": lab,
	}
	if with_stats:
		g["stats"] = Game.stats
	return g


@rpc("authority", "call_remote", "reliable", 0)
func _rx_game(data: PackedByteArray) -> void:
	var g: Variant = bytes_to_var(data)
	if typeof(g) != TYPE_DICTIONARY:
		return
	var d: Dictionary = g
	Game.players.assign(d["players"])
	Game.rules = d["rules"]
	Game.perks = d["perks"]
	if d.has("stats"):
		Game.stats.assign(d["stats"])
	Game.round_wins.assign(d["round_wins"])
	Game.team_wins.assign(d["team_wins"])
	Game.round_number = int(d["round_number"])
	Game.last_winner = int(d["last_winner"])
	Game.round_mode = str(d["round_mode"])
	labels = d["labels"]


# ------------------------------------------------------------------ screens

## Host: main switched screens; clients follow.
func host_screen(screen: StringName, params: Dictionary) -> void:
	if role != Role.HOST or peers.is_empty():
		return
	_send_game(true)
	_rx_screen.rpc(str(screen), var_to_bytes(params))


## Host: a match round began; clients build the same farm.
func host_round(setup: Dictionary) -> void:
	if role != Role.HOST or peers.is_empty():
		return
	_send_game(true)
	_rx_round.rpc(var_to_bytes(setup))


@rpc("authority", "call_remote", "reliable", 0)
func _rx_screen(screen: String, params: PackedByteArray) -> void:
	if role != Role.CLIENT:
		return
	var pr: Variant = bytes_to_var(params)
	_snaps.clear()
	mirror = true
	pending_round = {}
	Game.main.show_screen(StringName(screen), pr if typeof(pr) == TYPE_DICTIONARY else {})


@rpc("authority", "call_remote", "reliable", 0)
func _rx_round(data: PackedByteArray) -> void:
	var s: Variant = bytes_to_var(data)
	if typeof(s) != TYPE_DICTIONARY:
		return
	pending_round = s
	var scr: Node = Game.main.current
	# the barn is a Match too, but a round setup is only for the match screen
	# (it may arrive while the client is still walking out of the barn)
	if scr != null and str(Game.main.current_name) == "match" and scr.has_method("mirror_round"):
		scr.call("mirror_round")


func _send_game(force: bool = false) -> void:
	var gs := var_to_bytes(game_state())
	if force or gs != _last_game:
		_last_game = gs
		_rx_game.rpc(var_to_bytes(game_state(true)) if force else gs)


func _send_snapshot() -> void:
	_send_game()
	var scr: Node = Game.main.current if Game.main != null else null
	if scr == null:
		return
	var snap := {"t": now_ms(), "ts": Engine.time_scale, "s": str(Game.main.current_name)}
	if scr.has_method("net_pack"):
		snap["d"] = scr.call("net_pack")
	_rx_snap.rpc(var_to_bytes(snap))


@rpc("authority", "call_remote", "unreliable_ordered", 2)
func _rx_snap(data: PackedByteArray) -> void:
	if role != Role.CLIENT:
		return
	var s: Variant = bytes_to_var(data)
	if typeof(s) != TYPE_DICTIONARY:
		return
	var snap: Dictionary = s
	# host clock minus ours, minus the trip: the largest value seen is the
	# closest to the true offset, so jump up to it and drift down slowly
	var off := float(snap["t"]) - now_ms()
	if not _clock_set or off > _clock_off:
		_clock_off = off
		_clock_set = true
	else:
		_clock_off = lerpf(_clock_off, off, 0.01)
	_snaps.append(snap)
	if _snaps.size() > 30:
		_snaps.pop_front()


func _mirror_tick() -> void:
	if not _clock_set:
		return
	var view := now_ms() + _clock_off - INTERP_MS
	while not _ev_queue.is_empty() and float(_ev_queue[0][0]) <= view:
		_replay(_ev_queue.pop_front())
	if _snaps.is_empty():
		return
	var a: Dictionary = _snaps[0]
	var b: Dictionary = _snaps[0]
	for i in _snaps.size():
		if float(_snaps[i]["t"]) <= view:
			a = _snaps[i]
			b = _snaps[mini(i + 1, _snaps.size() - 1)]
	var span := float(b["t"]) - float(a["t"])
	var k := clampf((view - float(a["t"])) / span, 0.0, 1.0) if span > 0.0 else 0.0
	Engine.time_scale = float(a["ts"])
	var scr: Node = Game.main.current
	if scr == null or str(Game.main.current_name) != str(a["s"]) or not scr.has_method("net_apply") or not a.has("d"):
		return
	var bd: Dictionary = b["d"] if str(b["s"]) == str(a["s"]) and b.has("d") else a["d"]
	scr.call("net_apply", a["d"], bd, k)
