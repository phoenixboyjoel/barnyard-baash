shader_type canvas_item;
// Pushes a farm's painted backdrop behind the action: less saturation, less
// contrast, a little atmospheric haze toward the farm's ambient colour. The
// gameplay layer (tiles, animals, junk) is drawn without it, so it pops.

uniform float saturation : hint_range(0.0, 1.0) = 0.72;
uniform float contrast : hint_range(0.0, 1.0) = 0.72;
uniform float pivot : hint_range(0.0, 1.0) = 0.42;
uniform vec4 haze : source_color = vec4(0.62, 0.72, 0.80, 1.0);
uniform float haze_amount : hint_range(0.0, 1.0) = 0.12;

void fragment() {
	vec4 c = COLOR;
	float l = dot(c.rgb, vec3(0.2126, 0.7152, 0.0722));
	vec3 rgb = mix(vec3(l), c.rgb, saturation);
	rgb = (rgb - vec3(pivot)) * contrast + vec3(pivot);
	rgb = mix(rgb, haze.rgb, haze_amount);
	COLOR = vec4(clamp(rgb, 0.0, 1.0), c.a);
}
