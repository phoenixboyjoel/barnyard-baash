extends Node
## Buses, pooled one-shot SFX, named loops and crossfaded music.
## Missing files are skipped silently so the game runs before assets exist.

const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"
const POOL_SIZE := 28
const MIN_REPEAT := 0.035

var _cache: Dictionary = {}
var _pool: Array[AudioStreamPlayer] = []
var _pool_i: int = 0
var _last_play: Dictionary = {}
var _loops: Dictionary = {}
var _music_a: AudioStreamPlayer
var _music_b: AudioStreamPlayer
var _music_current: AudioStreamPlayer
var music_name: String = ""
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rng.randomize()
	for bus in ["Music", "SFX", "Voice"]:
		if AudioServer.get_bus_index(bus) == -1:
			AudioServer.add_bus()
			var idx := AudioServer.bus_count - 1
			AudioServer.set_bus_name(idx, bus)
			AudioServer.set_bus_send(idx, "Master")
	var limiter := AudioEffectHardLimiter.new()
	limiter.ceiling_db = -1.0
	limiter.pre_gain_db = -2.0
	AudioServer.add_bus_effect(0, limiter)
	for i in POOL_SIZE:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_pool.append(p)
	_music_a = AudioStreamPlayer.new()
	_music_b = AudioStreamPlayer.new()
	for m in [_music_a, _music_b]:
		m.bus = "Music"
		add_child(m)
	_music_current = _music_a


func apply_volumes() -> void:
	_set_bus("Master", float(Game.settings.get("master", 0.8)))
	_set_bus("Music", float(Game.settings.get("music", 0.6)))
	_set_bus("SFX", float(Game.settings.get("sfx", 0.9)))
	_set_bus("Voice", float(Game.settings.get("voice", 0.9)))


func _set_bus(bus_name: String, linear: float) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx < 0:
		return
	AudioServer.set_bus_volume_db(idx, linear_to_db(maxf(linear, 0.0001)))
	AudioServer.set_bus_mute(idx, linear <= 0.001)


func _stream(path: String) -> AudioStream:
	if _cache.has(path):
		return _cache[path]
	var s: AudioStream = null
	if ResourceLoader.exists(path):
		s = load(path) as AudioStream
	_cache[path] = s
	return s


func has_sfx(sfx_name: String) -> bool:
	return _stream(SFX_DIR + sfx_name + ".wav") != null


## Plays a one-shot. Returns the player so callers may stop it early.
func sfx(sfx_name: String, volume_db: float = 0.0, pitch: float = 1.0, pitch_var: float = 0.06, bus: String = "SFX") -> AudioStreamPlayer:
	if not Net.cos("A", &"sfx", [sfx_name, volume_db, pitch, pitch_var, bus]):
		return null
	var now := Time.get_ticks_msec() / 1000.0
	if now - float(_last_play.get(sfx_name, -1.0)) < MIN_REPEAT:
		return null
	var s := _stream(SFX_DIR + sfx_name + ".wav")
	if s == null:
		return null
	_last_play[sfx_name] = now
	var p := _next_player()
	p.stream = s
	p.bus = bus
	p.volume_db = volume_db
	p.pitch_scale = maxf(0.05, pitch * (1.0 + _rng.randf_range(-pitch_var, pitch_var)))
	p.play()
	return p


## One of several numbered variants: name, name_2, name_3.
func sfx_variant(base: String, count: int, volume_db: float = 0.0, pitch_var: float = 0.06, bus: String = "SFX") -> void:
	var n := _rng.randi_range(1, count)
	var nm := base if n == 1 else "%s_%d" % [base, n]
	if not has_sfx(nm):
		nm = base
	sfx(nm, volume_db, 1.0, pitch_var, bus)


func voice(sfx_name: String, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	sfx(sfx_name, volume_db, pitch, 0.07, "Voice")


func _next_player() -> AudioStreamPlayer:
	for i in POOL_SIZE:
		var p := _pool[(_pool_i + i) % POOL_SIZE]
		if not p.playing:
			_pool_i = (_pool_i + i + 1) % POOL_SIZE
			return p
	var q := _pool[_pool_i]
	_pool_i = (_pool_i + 1) % POOL_SIZE
	return q


func loop_start(key: String, sfx_name: String, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	if not Net.cos("A", &"loop_start", [key, sfx_name, volume_db, pitch]):
		return
	if _loops.has(key):
		var existing: AudioStreamPlayer = _loops[key]
		existing.volume_db = volume_db
		existing.pitch_scale = pitch
		return
	var s := _stream(SFX_DIR + sfx_name + ".wav")
	if s == null:
		return
	if s is AudioStreamWAV and (s as AudioStreamWAV).loop_mode == AudioStreamWAV.LOOP_DISABLED:
		var w := (s as AudioStreamWAV).duplicate() as AudioStreamWAV
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_begin = 0
		w.loop_end = int(w.get_length() * w.mix_rate)
		s = w
	var p := AudioStreamPlayer.new()
	p.bus = "SFX"
	p.stream = s
	p.volume_db = volume_db
	p.pitch_scale = pitch
	add_child(p)
	p.play()
	_loops[key] = p


func loop_set(key: String, volume_db: float, pitch: float = 1.0) -> void:
	if not Net.cos("A", &"loop_set", [key, volume_db, pitch]):
		return
	if _loops.has(key):
		var p: AudioStreamPlayer = _loops[key]
		p.volume_db = volume_db
		p.pitch_scale = pitch


func loop_stop(key: String) -> void:
	if not Net.cos("A", &"loop_stop", [key]):
		return
	if not _loops.has(key):
		return
	var p: AudioStreamPlayer = _loops[key]
	_loops.erase(key)
	if is_instance_valid(p):
		p.stop()
		p.queue_free()


func stop_all_loops() -> void:
	for k in _loops.keys():
		loop_stop(k)


func music(track: String, fade: float = 0.8) -> void:
	if not Net.cos("A", &"music", [track, fade]):
		return
	if track == music_name and _music_current.playing:
		return
	music_name = track
	var s := _stream(MUSIC_DIR + track + ".ogg")
	var old := _music_current
	var nxt := _music_b if _music_current == _music_a else _music_a
	if s == null:
		_fade_out(old, fade)
		return
	if s is AudioStreamOggVorbis:
		(s as AudioStreamOggVorbis).loop = true
	nxt.stream = s
	nxt.volume_db = -40.0
	nxt.play()
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.set_ignore_time_scale(true)
	tw.tween_property(nxt, "volume_db", 0.0, fade)
	_fade_out(old, fade)
	_music_current = nxt


func music_stop(fade: float = 0.6) -> void:
	if not Net.cos("A", &"music_stop", [fade]):
		return
	music_name = ""
	_fade_out(_music_current, fade)


func music_duck(amount_db: float, seconds: float) -> void:
	if not Net.cos("A", &"music_duck", [amount_db, seconds]):
		return
	var tw := create_tween()
	tw.set_ignore_time_scale(true)
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_music_current, "volume_db", amount_db, 0.08)
	tw.tween_interval(seconds)
	tw.tween_property(_music_current, "volume_db", 0.0, 0.5)


func _fade_out(p: AudioStreamPlayer, fade: float) -> void:
	if p == null or not p.playing:
		return
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.set_ignore_time_scale(true)
	tw.tween_property(p, "volume_db", -40.0, fade)
	tw.tween_callback(p.stop)
