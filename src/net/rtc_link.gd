class_name RtcLink
extends RefCounted
## Online by barn code: WebRTC between players, introduced by the matchmaker
## (tools/signal, a Cloudflare Worker). Works in the browser build and, with
## the webrtc-native plugin (addons/webrtc_native), on desktop.
##
## The host asks the matchmaker for a code; a friend joins with it and makes a
## WebRTC offer to the host; offers, answers and ICE candidates travel through
## the matchmaker, then the players talk directly (or through a TURN relay the
## matchmaker hands out). Once connected, WebRTCMultiplayerPeer behaves like
## any MultiplayerPeer, so Net's RPCs and snapshots work unchanged.

signal joined(code: String, id: int)
signal failed(msg: String)
signal closed
## A packet on the fast channel (Net: inputs and snapshots).
signal fast_packet(from: int, data: PackedByteArray)

## Godot 4.6's WebRTCMultiplayerPeer spells "maxPacketLifetime" in a way
## browsers and webrtc-native ignore, so its "unreliable" channels arrive
## reliable (measured: life=-1 retr=-1 on all of them). Inputs and snapshots
## are worthless late, so they get this channel instead: negotiated on both
## sides with the same id, unordered, never retransmitted.
const FAST_ID := 60

## RPC channels 1, 2, 3 (Net: inputs, snapshots, ping).
const CHANNELS := [MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED, MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED,
	MultiplayerPeer.TRANSFER_MODE_UNRELIABLE]

var rtc: WebRTCMultiplayerPeer
var code := ""
var my_id := 0
var hosting := false

var _ws := WebSocketPeer.new()
var _url := ""
var _first := {}
var _ice: Array = []
var _conns: Dictionary = {}
var _open := false
var _ping_t := 0.0
var _fast: Dictionary = {}


## Host: open a barn and get its code.
func host(url: String) -> void:
	hosting = true
	_connect(url, {"t": "host"})


## Friend: join the barn with this code.
func join(url: String, barn_code: String) -> void:
	hosting = false
	_connect(url, {"t": "join", "code": barn_code})


func _connect(url: String, first: Dictionary) -> void:
	_url = url
	_first = first
	var err := _ws.connect_to_url(url)
	if err != OK:
		failed.emit("Can't reach the matchmaker (error %d)" % err)


func close() -> void:
	for c in _conns.values():
		(c as WebRTCPeerConnection).close()
	_conns.clear()
	_fast.clear()
	if rtc != null:
		rtc.close()
	_ws.close()
	_open = false


## Send on the fast channel to one peer; false if it isn't open yet.
func send_fast(to: int, data: PackedByteArray) -> bool:
	var ch: WebRTCDataChannel = _fast.get(to)
	if ch == null or ch.get_ready_state() != WebRTCDataChannel.STATE_OPEN:
		return false
	return ch.put_packet(data) == OK


func has_fast(to: int) -> bool:
	var ch: WebRTCDataChannel = _fast.get(to)
	return ch != null and ch.get_ready_state() == WebRTCDataChannel.STATE_OPEN


## Call every frame: the matchmaker socket and the fast channels need polling
## (the WebRTC peer itself is polled by the SceneTree's multiplayer).
func poll(delta: float) -> void:
	for id in _fast:
		var ch: WebRTCDataChannel = _fast[id]
		ch.poll()
		while ch.get_available_packet_count() > 0:
			fast_packet.emit(int(id), ch.get_packet())
	_ws.poll()
	var state := _ws.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		if not _open:
			_open = true
			_send(_first)
		_ping_t -= delta
		if _ping_t <= 0.0:
			# keeps the matchmaker connection alive without waking the server
			_ping_t = 30.0
			_ws.send_text("ping")
		while _ws.get_available_packet_count() > 0:
			var txt := _ws.get_packet().get_string_from_utf8()
			if txt == "pong":
				continue
			var msg: Variant = JSON.parse_string(txt)
			if typeof(msg) == TYPE_DICTIONARY:
				_on_message(msg)
	elif state == WebSocketPeer.STATE_CLOSED and _open:
		_open = false
		# the matchmaker is only needed to introduce players: a closed socket
		# after everyone is in is fine for a client, but a host can't take
		# new friends any more
		if my_id == 0:
			failed.emit("Lost the matchmaker")


func _send(msg: Dictionary) -> void:
	if _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_ws.send_text(JSON.stringify(msg))


func _on_message(m: Dictionary) -> void:
	match str(m.get("t", "")):
		"joined":
			code = str(m["code"])
			my_id = int(m["id"])
			_ice = m.get("ice", [])
			rtc = WebRTCMultiplayerPeer.new()
			if hosting:
				rtc.create_server(CHANNELS)
			else:
				rtc.create_client(my_id, CHANNELS)
				# a friend offers to the host
				var c := _new_conn(1)
				c.create_offer()
			joined.emit(code, my_id)
		"offer":
			var from := int(m["from"])
			var c2 := _new_conn(from)
			c2.set_remote_description("offer", str(m["sdp"]))
		"answer":
			var c3: WebRTCPeerConnection = _conns.get(int(m["from"]))
			if c3 != null:
				c3.set_remote_description("answer", str(m["sdp"]))
		"cand":
			var c4: WebRTCPeerConnection = _conns.get(int(m["from"]))
			if c4 != null:
				c4.add_ice_candidate(str(m["mid"]), int(m["index"]), str(m["name"]))
		"gone":
			var id := int(m["id"])
			_conns.erase(id)
			if rtc != null and rtc.has_peer(id):
				rtc.remove_peer(id)
		"closed":
			closed.emit()
		"error":
			failed.emit(str(m.get("msg", "Matchmaker error")))


func _new_conn(peer_id: int) -> WebRTCPeerConnection:
	var c := WebRTCPeerConnection.new()
	c.initialize({"iceServers": _ice})
	c.session_description_created.connect(func(type: String, sdp: String) -> void:
		c.set_local_description(type, sdp)
		_send({"t": type, "to": peer_id, "sdp": sdp}))
	c.ice_candidate_created.connect(func(mid: String, index: int, cand: String) -> void:
		_send({"t": "cand", "to": peer_id, "mid": mid, "index": index, "name": cand}))
	_fast[peer_id] = c.create_data_channel("fast", {"negotiated": true, "id": FAST_ID, "ordered": false, "maxRetransmits": 0})
	rtc.add_peer(c, peer_id)
	_conns[peer_id] = c
	return c


## Debug: what the browser/plugin actually made of the data channels (Godot
## may spell maxPacketLifeTime wrongly, which would make "unreliable" reliable).
func channel_report(peer_id: int) -> String:
	if rtc == null or not rtc.has_peer(peer_id):
		return "no peer"
	var info: Dictionary = rtc.get_peer(peer_id)
	var out: Array[String] = []
	var f: WebRTCDataChannel = _fast.get(peer_id)
	if f != null:
		out.append("FAST ordered=%s life=%d retr=%d state=%d" % [f.is_ordered(), f.get_max_packet_life_time(), f.get_max_retransmits(), f.get_ready_state()])
	for ch in info.get("channels", []):
		var dc := ch as WebRTCDataChannel
		if dc != null:
			out.append("%s ordered=%s life=%d retr=%d" % [dc.get_label(), dc.is_ordered(), dc.get_max_packet_life_time(), dc.get_max_retransmits()])
	return ", ".join(out)
