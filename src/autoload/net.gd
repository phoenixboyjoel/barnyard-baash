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
## The matchmaker for barn codes (tools/signal, deployed to Cloudflare);
## --signal=ws://127.0.0.1:8787/ws points tests at `npm run dev` instead.
const SIGNAL_URL := "wss://barnyard-baash-signal.barnyard-baash-signal.workers.dev/ws"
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
## Online by barn code (WebRTC); null when hosting or joining by address.
var _link: RtcLink
## The current barn code ("" when playing by address or offline).
var barn_code := ""
var _next_index := 1
## Client: devices this machine has used. Once active they keep reporting
## (their releases too); idle pads nobody touched stay quiet.
var _sent_active: Dictionary = {}
var _in_seq := 0
## Host: the router's answer to "open the port" (UPnP), and the public
## address it reports. "" until it answers.
var upnp_state := ""
var public_ip := ""
## Client: round trip to the host in milliseconds (-1 until measured).
var ping_ms := -1
var _upnp: UPNP
var _upnp_thread: Thread
var _port := PORT
var _ping_t := 0.0
var _leave_hold := 0.0
var _overlay: Control
## The screens a client mirrors; any other host screen shows "waiting".
const SHARED_SCREENS := ["title", "lobby", "match", "results"]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# after Controls has built this tick's frames, before anything reads them
	process_physics_priority = -999
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(_on_failed)
	multiplayer.server_disconnected.connect(_on_server_gone)
	var layer := CanvasLayer.new()
	layer.layer = 95
	add_child(layer)
	_overlay = Control.new()
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.draw.connect(_draw_overlay)
	layer.add_child(_overlay)


## Quitting while online: say goodbye properly and give the router port back.
func _notification(what: int) -> void:
	if (what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_PREDELETE) and role != Role.OFFLINE:
		if role == Role.HOST:
			_close_router()
		if _peer != null:
			_peer.close()
		_peer = null
		if _link != null:
			_link.close()
		_link = null
		role = Role.OFFLINE
		_finish_router_thread()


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
	_port = port
	_set_status("Hosting on port %d" % port)
	if Game.autotest.is_empty():
		_open_router(port)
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
	if role == Role.HOST:
		_close_router()
	if _peer != null:
		_peer.close()
	_peer = null
	if _link != null:
		_link.close()
	_link = null
	barn_code = ""
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	role = Role.OFFLINE
	peers.clear()
	remote.clear()
	mirror = false
	_snaps.clear()
	_ev_queue.clear()
	_clock_set = false
	pending_round = {}
	ping_ms = -1
	_leave_hold = 0.0
	_set_status("")
	if was_mirror:
		_restore_own()


## Host: drop one friend (their pause menu's LEAVE GAME).
func kick(id: int) -> void:
	if role == Role.HOST and peers.has(id):
		multiplayer.multiplayer_peer.disconnect_peer(id)


## The peer id a remote device belongs to ("r2:kb1" -> 2), or 0.
func peer_of(device: String) -> int:
	if not is_remote(device):
		return 0
	return int(device.substr(1, device.find(":") - 1))


## This machine's address on the home network (what friends on the same
## Wi-Fi type in).
## Home routers hand out 192.168.x (sometimes 10.x); 172.16-31.x is usually a
## virtual adapter (WSL, Hyper-V, Docker), so it comes last.
func lan_address() -> String:
	var best := ""
	var best_rank := 99
	for a in IP.get_local_addresses():
		var rank := 99
		if a.begins_with("192.168."):
			rank = 0
		elif a.begins_with("10."):
			rank = 1
		elif a.begins_with("172."):
			var second := int(a.get_slice(".", 1))
			if second >= 16 and second <= 31:
				rank = 2
		if rank < best_rank:
			best_rank = rank
			best = a
	return best if best != "" else "127.0.0.1"


func internet_line() -> String:
	match upnp_state:
		"open":
			return "Over the internet: %s (router opened port %d)" % [public_ip, _port]
		"trying":
			return "Asking the router to open port %d..." % _port
		"failed":
			return "Internet friends: forward UDP %d on the router, or use Tailscale" % _port
	return ""


# ------------------------------------------------------------------ router (UPnP)
## Asks the router to forward the game's port, on a thread (discovery blocks
## for a second or two). Many routers say no or have UPnP off; then friends
## outside the house need a manual port forward or a VPN like Tailscale.
func _open_router(port: int) -> void:
	_finish_router_thread()
	upnp_state = "trying"
	public_ip = ""
	_upnp_thread = Thread.new()
	_upnp_thread.start(_router_work.bind(port))


func _router_work(port: int) -> void:
	var u := UPNP.new()
	var ok := false
	var ip := ""
	if u.discover(2000, 2, "InternetGatewayDevice") == UPNP.UPNP_RESULT_SUCCESS and u.get_gateway() != null and u.get_gateway().is_valid_gateway():
		# a two-hour lease, so a mapping we fail to remove expires by itself
		ok = u.add_port_mapping(port, port, "Barnyard Baash", "UDP", 7200) == UPNP.UPNP_RESULT_SUCCESS
		ip = u.query_external_address()
	_router_done.call_deferred(ok, ip, u)


func _router_done(ok: bool, ip: String, u: UPNP) -> void:
	_finish_router_thread()
	if role != Role.HOST:
		return
	_upnp = u if ok else null
	upnp_state = "open" if ok else "failed"
	public_ip = ip


func _close_router() -> void:
	if _upnp != null:
		_upnp.delete_port_mapping(_port, "UDP")
	_upnp = null
	upnp_state = ""
	public_ip = ""


func _finish_router_thread() -> void:
	if _upnp_thread != null and _upnp_thread.is_started():
		_upnp_thread.wait_to_finish()
	_upnp_thread = null


# ------------------------------------------------------------------ ping and overlay

@rpc("any_peer", "call_remote", "unreliable", 3)
func _rx_ping(t: int) -> void:
	if role == Role.HOST:
		_rx_pong.rpc_id(multiplayer.get_remote_sender_id(), t)


@rpc("authority", "call_remote", "unreliable", 3)
func _rx_pong(t: int) -> void:
	ping_ms = now_ms() - t


## Small online status line in the corner, and the leave meter on clients.
func _draw_overlay() -> void:
	if role == Role.OFFLINE or Game.main == null:
		return
	var font := Art.font_small
	var txt := ""
	# in a match only the essentials, so the corner stays clear
	var in_match := str(Game.main.current_name) == "match"
	if role == Role.HOST:
		var where := ("CODE %s" % barn_code) if barn_code != "" else lan_address()
		txt = "HOSTING  -  %d friend%s" % [peers.size(), "" if peers.size() == 1 else "s"]
		if not in_match:
			txt = "HOSTING  %s  -  %d friend%s" % [where, peers.size(), "" if peers.size() == 1 else "s"]
	elif mirror:
		txt = "ONLINE  -  %s" % ("%d ms" % ping_ms if ping_ms >= 0 else "...")
		if not in_match:
			txt += "  -  hold START to leave"
	if txt == "":
		return
	var w := TextDraw.width(font, txt, 8) + 8.0
	var r := Rect2(476.0 - w, 2.0, w, 11.0)
	_overlay.draw_rect(r, Color(Const.INK, 0.55))
	TextDraw.draw(_overlay, font, Vector2(r.position.x + 4.0, r.end.y - 2.0), txt, 8, Color(Const.CREAM, 0.8), Color(0, 0, 0, 0))
	if _leave_hold > 0.05:
		var k := clampf(_leave_hold / 1.2, 0.0, 1.0)
		var bar := Rect2(180, 120, 120, 26)
		_overlay.draw_rect(bar, Color(Const.INK, 0.85))
		TextDraw.centered(_overlay, font, 240.0, 132.0, "LEAVING THE BARN...", 8, Const.GOLD)
		_overlay.draw_rect(Rect2(186, 137, 108.0 * k, 4), Const.GOLD)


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
	_drop_players(id)


## A friend's machine left: in the barn their animals leave their stalls; in
## a match a CPU takes over so the round goes on without a pause.
func _drop_players(id: int) -> void:
	var scr: Node = Game.main.current if Game.main != null else null
	for s in Const.MAX_PLAYERS:
		var p: Dictionary = Game.players[s]
		if not p["joined"] or p["cpu"] or peer_of(str(p["device"])) != id:
			continue
		if scr is FrontEnd:
			scr.call("_leave", s)
			continue
		p["cpu"] = true
		p["device"] = ""
		if scr is Match:
			var m := scr as Match
			var f := m.fighter_for_slot(s)
			if f != null:
				f.device = ""
				f.brain = AiBrain.new(int(Game.rules.get("cpu_level", 1)), m.rng.randi())
			m.hud.banner("P%d LEFT" % (s + 1), "A CPU takes over.", Game.slot_color(s), 1.6)


func _on_connected() -> void:
	_set_status("Connected")
	if _link != null and Game.autotest.has("net"):
		print("NET channels %s" % _link.channel_report(1))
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
	var tgt: StringName = Game.main.target_name if Game.main.target_name != &"" else Game.main.current_name
	_rx_screen.rpc_id(id, str(tgt), var_to_bytes(Game.main.target_params if tgt == Game.main.target_name else Game.main.current_params))
	if scr is Match and not (scr as Match).net_round.is_empty():
		_rx_round.rpc_id(id, var_to_bytes((scr as Match).net_round))


# ================================================================== barn codes

## Browsers can't open ports, and a desktop needs the webrtc-native plugin
## for this; ENet direct IP is the other way, desktop only.
func can_use_codes() -> bool:
	return OS.has_feature("web") or _rtc_works()


func can_use_address() -> bool:
	return not OS.has_feature("web")


var _rtc_checked := -1


func _rtc_works() -> bool:
	if _rtc_checked < 0:
		_rtc_checked = 1 if WebRTCPeerConnection.new().initialize({}) == OK else 0
	return _rtc_checked == 1


func signal_url() -> String:
	return str(Game.autotest.get("signal", SIGNAL_URL))


## Open a barn that friends join with a code (works across the internet
## without router settings: the players connect peer to peer, or through
## the matchmaker's TURN relay).
func host_code() -> void:
	leave()
	_link = RtcLink.new()
	_link.joined.connect(_on_link_joined)
	_link.failed.connect(_on_link_failed)
	_link.closed.connect(_on_server_gone)
	_link.fast_packet.connect(_on_fast)
	_set_status("Getting a barn code...")
	_link.host(signal_url())


func join_code(code: String) -> void:
	leave()
	_link = RtcLink.new()
	_link.joined.connect(_on_link_joined)
	_link.failed.connect(_on_link_failed)
	_link.closed.connect(_on_server_gone)
	_link.fast_packet.connect(_on_fast)
	_set_status("Looking for barn %s..." % code)
	_link.join(signal_url(), code)


func _on_link_joined(code: String, id: int) -> void:
	barn_code = code
	multiplayer.multiplayer_peer = _link.rtc
	if id == 1:
		role = Role.HOST
		_next_index = 1
		_set_status("Barn code: %s" % code)
		if Game.autotest.has("net"):
			print("NET code=%s" % code)
	else:
		role = Role.CLIENT
		_set_status("Connecting to barn %s..." % code)


## Fast-channel packets: first byte 1 = a client's inputs, 2 = a snapshot.
const FAST_INPUT := 1
const FAST_SNAP := 2


func _on_fast(from: int, data: PackedByteArray) -> void:
	if data.is_empty():
		return
	var body := data.slice(1)
	match data[0]:
		FAST_INPUT:
			if role == Role.HOST:
				_on_input(from, body)
		FAST_SNAP:
			if role == Role.CLIENT:
				_on_snap(body)


func _on_link_failed(msg: String) -> void:
	var was_client := role == Role.CLIENT
	leave()
	_set_status(msg)
	if was_client and Game.main != null and str(Game.main.current_name) != "online":
		Game.main.show_screen(&"title")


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
		_in_seq += 1
		var bytes := var_to_bytes([_in_seq, pack])
		if _link != null and _link.has_fast(1):
			var out := PackedByteArray([FAST_INPUT])
			out.append_array(bytes)
			_link.send_fast(1, out)
		else:
			_rx_input.rpc_id(1, bytes)



@rpc("any_peer", "call_remote", "unreliable_ordered", 1)
func _rx_input(data: PackedByteArray) -> void:
	if role != Role.HOST:
		return
	_on_input(multiplayer.get_remote_sender_id(), data)


func _on_input(id: int, data: PackedByteArray) -> void:
	if not peers.has(id):
		return
	var msg: Variant = bytes_to_var(data)
	if typeof(msg) != TYPE_ARRAY or (msg as Array).size() != 2:
		return
	# the fast channel is unordered: a late, older packet must not undo a newer one
	var seq := int(msg[0])
	if seq <= int(peers[id].get("seq", 0)):
		return
	peers[id]["seq"] = seq
	var pack: Variant = msg[1]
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

const SNAP_HZ := 60.0
const INTERP_MS := 70.0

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


func _process(delta: float) -> void:
	_overlay.queue_redraw()
	if _link != null:
		_link.poll(delta)
	if role == Role.CLIENT and multiplayer.multiplayer_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
		_ping_t -= delta
		if _ping_t <= 0.0:
			_ping_t = 1.0
			_rx_ping.rpc_id(1, now_ms())
		# hold START (or Esc) to leave someone else's barn
		var holding := false
		for d in Controls.local_devices():
			if Controls.menu_held(d, Controls.M.START):
				holding = true
		_leave_hold = _leave_hold + delta / maxf(Engine.time_scale, 0.03) if holding else 0.0
		if _leave_hold > 1.2:
			leave()
			_set_status("You left the barn")
			return
	if role == Role.HOST:
		if not peers.is_empty():
			# a frame or two of slack so 60 fps frames don't skip every other send
			if now_ms() - _last_snap_ms >= int(1000.0 / SNAP_HZ) - 3:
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
		var fxl: Variant = scr.get("fx")
		return fxl if fxl != null else scr.get("_fx")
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
	# two players on this keyboard: keys 1 stops reading the arrows
	var mine := "r%d:%s" % [multiplayer.get_unique_id(), Controls.KB2]
	var kb2 := false
	for p in Game.players:
		if p["joined"] and str(p["device"]) == mine:
			kb2 = true
	Controls.kb2_in_use = kb2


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
	if not screen in SHARED_SCREENS:
		Game.main.show_screen(&"net_wait", {})
		return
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
	var bytes := var_to_bytes(snap)
	if Game.autotest.has("net_stats"):
		_stat_n += 1
		_stat_sum += bytes.size()
		_stat_max = maxi(_stat_max, bytes.size())
		if _stat_n % 150 == 0:
			print("NET snapshot bytes avg=%d max=%d (%s)" % [_stat_sum / _stat_n, _stat_max, Game.main.current_name])
	if _link == null:
		_rx_snap.rpc(bytes)
		return
	var out := PackedByteArray([FAST_SNAP])
	out.append_array(bytes)
	for id in peers:
		if not _link.send_fast(int(id), out):
			_rx_snap.rpc_id(int(id), bytes)


var _stat_n := 0
var _stat_sum := 0
var _stat_max := 0


@rpc("authority", "call_remote", "unreliable_ordered", 2)
func _rx_snap(data: PackedByteArray) -> void:
	_on_snap(data)


func _on_snap(data: PackedByteArray) -> void:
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
	# unordered delivery: keep the buffer sorted by host time, drop repeats
	var t := float(snap["t"])
	var at := _snaps.size()
	while at > 0 and float(_snaps[at - 1]["t"]) > t:
		at -= 1
	if at > 0 and float(_snaps[at - 1]["t"]) == t:
		return
	_snaps.insert(at, snap)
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
