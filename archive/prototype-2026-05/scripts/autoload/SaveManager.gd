extends Node

# Persistent settings + future unlock data. Reads/writes user://settings.cfg
# as JSON. Do NOT store match-mutable state here (that's RunState).

const SETTINGS_PATH := "user://settings.cfg"

var settings: Dictionary = {
	"volume_master": 1.0,
	"volume_music": 0.7,
	"volume_sfx": 1.0,
	"volume_announcer": 1.0,
	"fullscreen": false,
	"ui_text_scale": 1.0,
	"first_run_done": false,
}

func _ready() -> void:
	load_settings()

func load_settings() -> void:
	var f := FileAccess.open(SETTINGS_PATH, FileAccess.READ)
	if f == null:
		return
	var raw := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(raw)
	if parsed is Dictionary:
		for k in parsed:
			settings[k] = parsed[k]

func save_settings() -> void:
	var f := FileAccess.open(SETTINGS_PATH, FileAccess.WRITE)
	if f == null:
		push_warning("SaveManager: could not open settings file for write")
		return
	f.store_string(JSON.stringify(settings, "\t"))
	f.close()

func get_setting(key: String, default_value: Variant = null) -> Variant:
	return settings.get(key, default_value)

func set_setting(key: String, value: Variant) -> void:
	settings[key] = value
	save_settings()
