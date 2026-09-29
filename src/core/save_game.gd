# pfs: godot/save-versioned-json @ 2026-07-11  (rev nogit)
class_name SaveGame
extends RefCounted
## Settings and last-used rules, stored as versioned JSON under user://.
## Adapted from the library card: one slot, no migrations yet.

const SAVE_VERSION := 1
const SLOT_DIR := "user://saves"

const MIGRATIONS := {}


static func slot_path(slot: int) -> String:
	return "%s/slot_%02d.json" % [SLOT_DIR, slot]


static func save(slot: int, data: Dictionary) -> Error:
	DirAccess.make_dir_recursive_absolute(SLOT_DIR)
	var payload := data.duplicate(true)
	payload["version"] = SAVE_VERSION
	payload["saved_at"] = Time.get_datetime_string_from_system(true)
	return _atomic_write(slot_path(slot), JSON.stringify(payload, "\t"))


static func load_slot(slot: int) -> Dictionary:
	var path := slot_path(slot)
	if not FileAccess.file_exists(path):
		return {}
	var handle := FileAccess.open(path, FileAccess.READ)
	if handle == null:
		push_error("save: cannot open %s (%d)" % [path, FileAccess.get_open_error()])
		return {}
	var text := handle.get_as_text()
	handle.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("save: %s is not a JSON object; leaving it alone for forensics" % path)
		return {}
	return migrate(parsed as Dictionary)


static func migrate(data: Dictionary) -> Dictionary:
	var version := int(data.get("version", 1))
	var guard := 0
	while version < SAVE_VERSION:
		if not MIGRATIONS.has(version):
			push_error("save: no migration from v%d; refusing to guess" % version)
			return {}
		data = Callable(SaveGame, MIGRATIONS[version]).call(data)
		version = int(data.get("version", version + 1))
		guard += 1
		assert(guard <= 64, "save: migration chain does not terminate")
	if version > SAVE_VERSION:
		push_warning("save: file is v%d, this build reads v%d. Not loading." % [version, SAVE_VERSION])
		return {}
	return data


static func _atomic_write(path: String, text: String) -> Error:
	var tmp := path + ".tmp"
	var bak := path + ".bak"
	var handle := FileAccess.open(tmp, FileAccess.WRITE)
	if handle == null:
		return FileAccess.get_open_error()
	handle.store_string(text)
	handle.flush()
	handle.close()
	if FileAccess.file_exists(path):
		if FileAccess.file_exists(bak):
			DirAccess.remove_absolute(bak)
		var moved := DirAccess.rename_absolute(path, bak)
		if moved != OK:
			return moved
	return DirAccess.rename_absolute(tmp, path)
