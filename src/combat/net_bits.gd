class_name NetBits
extends RefCounted
## Compact snapshot fields for the world entities an online client mirrors
## (projectiles, clouds, bees, ghosts; see Match.net_pack_extras). A position
## is two signed 16-bit numbers in quarter pixels (4 bytes, good to +-8191 px),
## a 0..1 amount or an angle is one byte.

const POS_SCALE := 4.0

## script path -> what net_kind() sends (the script's uid, shorter than its path)
static var _kinds: Dictionary = {}


## The name a client can load() n's script by: its uid text when it has one
## (about 12 bytes shorter per entity per snapshot than the res:// path).
static func kind(n: Object) -> String:
	var path := (n.get_script() as Script).resource_path
	var k: String = _kinds.get(path, "")
	if k == "":
		var id := ResourceLoader.get_resource_uid(path)
		k = ResourceUID.id_to_text(id) if id != ResourceUID.INVALID_ID else path
		_kinds[path] = k
	return k


static func put_pos(b: StreamPeerBuffer, p: Vector2) -> void:
	b.put_16(clampi(roundi(p.x * POS_SCALE), -32768, 32767))
	b.put_16(clampi(roundi(p.y * POS_SCALE), -32768, 32767))


## The position stored at byte offset of a, blended toward the same field of b.
static func pos_at(a: PackedByteArray, b: PackedByteArray, k: float, offset: int = 0) -> Vector2:
	var pa := Vector2(a.decode_s16(offset), a.decode_s16(offset + 2)) / POS_SCALE
	if b.size() < offset + 4:
		return pa
	var pb := Vector2(b.decode_s16(offset), b.decode_s16(offset + 2)) / POS_SCALE
	return pa.lerp(pb, k)


static func unit(v: float) -> int:
	return clampi(roundi(v * 255.0), 0, 255)


## The 0..1 amount stored at byte offset of a, blended toward b's.
static func unit_at(a: PackedByteArray, b: PackedByteArray, k: float, offset: int) -> float:
	var va := a.decode_u8(offset) / 255.0
	if b.size() <= offset:
		return va
	return lerpf(va, b.decode_u8(offset) / 255.0, k)


static func angle(a: float) -> int:
	return roundi(wrapf(a, 0.0, TAU) / TAU * 256.0) & 255


static func angle_of(v: int) -> float:
	return v / 256.0 * TAU


static func reader(a: PackedByteArray, offset: int = 0) -> StreamPeerBuffer:
	var r := StreamPeerBuffer.new()
	r.data_array = a
	r.seek(offset)
	return r
