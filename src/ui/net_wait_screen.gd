extends Node2D
## Online client: the host is in a screen that isn't shared (settings, How to
## Play, records, House Rules). Wait here until the host comes back.

var _t := 0.0


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


func _draw() -> void:
	UiKit.sky_backdrop(self, Color("3a5a8a"), Color("8fb4d8"))
	var dots := ".".repeat(1 + int(_t * 2.0) % 3)
	TextDraw.centered(self, Art.font_big, 240.0, 120.0, "THE HOST IS IN THE MENUS" , 16, Const.GOLD)
	TextDraw.centered(self, Art.font_small, 240.0, 140.0, "Back in the barn in a moment" + dots, 8, Const.CREAM)
	TextDraw.centered(self, Art.font_small, 240.0, 250.0, "Hold START (or Esc) to leave this barn.", 8, Color(Const.CREAM, 0.7))
