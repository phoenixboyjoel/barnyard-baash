class_name Const
extends RefCounted

const VIEW := Vector2(480, 270)
const MAX_PLAYERS := 4

const LAYER_WORLD := 1
const LAYER_PLATFORM := 2
const LAYER_FIGHTER := 4
const LAYER_PROP := 8
const LAYER_HAZARD := 16

const PLAYER_COLORS: Array[Color] = [
	Color("e8413c"), Color("3d86ee"), Color("3fc35a"), Color("f2c230"),
]
const PLAYER_COLORS_DARK: Array[Color] = [
	Color("8e1f2a"), Color("1f3f8e"), Color("1d6b34"), Color("9a6a12"),
]
const TEAM_COLORS: Array[Color] = [Color("e8413c"), Color("3d86ee")]
const TEAM_NAMES: Array[String] = ["RED BARN", "BLUE BARN"]

const ANIMALS: Array[StringName] = [&"cow", &"ram", &"horse", &"chicken", &"pig", &"goat", &"goose", &"llama", &"bunny", &"frog", &"turkey", &"cat", &"sheep", &"skunk", &"possum", &"dog", &"donkey", &"hedgehog", &"fox", &"raccoon"]

const INK := Color("1c1223")
const CREAM := Color("fff4d6")
const GOLD := Color("ffcc33")
