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
	if _peer != null:
		_peer.close()
	_peer = null
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	role = Role.OFFLINE
	peers.clear()
	remote.clear()
	_set_status("")


func _on_peer_connected(id: int) -> void:
	if role != Role.HOST:
		return
	peers[id] = {"index": _next_index, "ping": 0.0}
	_next_index += 1
	_set_status("Friend %d connected" % int(peers[id]["index"]))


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


func _on_failed() -> void:
	leave()
	_set_status("Could not connect")


func _on_server_gone() -> void:
	leave()
	_set_status("The host closed the barn")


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
