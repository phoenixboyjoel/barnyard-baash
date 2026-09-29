shader_type canvas_item;
// Palette swap (skins and player scarf), hit flash and a 1-px player outline.
// Swaps match colours exactly: sheet PNGs import lossless, and skins use
// pattern colours only a few units away from the base colour.
// In a canvas_item fragment, COLOR already includes the texture colour, so the
// node modulate is carried separately from vertex() to avoid squaring colours.

uniform vec4 swap_from[24];
uniform vec4 swap_to[24];
uniform float flash = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform vec4 outline_color : source_color = vec4(0.0);
uniform float dim = 0.0;

varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a > 0.5) {
		for (int i = 0; i < 24; i++) {
			if (swap_from[i].a > 0.5 && distance(c.rgb, swap_from[i].rgb) < 0.0025) {
				c.rgb = swap_to[i].rgb;
				break;
			}
		}
		c.rgb = mix(c.rgb, flash_color.rgb, flash);
		c.rgb = mix(c.rgb, c.rgb * vec3(0.55, 0.55, 0.7), dim);
	} else if (outline_color.a > 0.0) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float n = texture(TEXTURE, UV + vec2(px.x, 0.0)).a + texture(TEXTURE, UV - vec2(px.x, 0.0)).a
			+ texture(TEXTURE, UV + vec2(0.0, px.y)).a + texture(TEXTURE, UV - vec2(0.0, px.y)).a;
		if (n > 0.5) {
			c = outline_color;
		}
	}
	COLOR = c * tint;
}
