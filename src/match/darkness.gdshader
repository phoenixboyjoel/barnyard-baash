shader_type canvas_item;
// LIGHTS OUT: everything goes dark except a stepped pool of light around each animal.
// lights[] are in the same local pixel space as the rect (UV * size + origin).

uniform vec2 lights[8];
uniform int count = 0;
uniform float radius = 36.0;
uniform vec2 size = vec2(520.0, 310.0);
uniform vec2 origin = vec2(-20.0, -20.0);
uniform float dark = 0.93;

void fragment() {
	vec2 p = UV * size + origin;
	float lit = 0.0;
	for (int i = 0; i < 8; i++) {
		if (i >= count) {
			break;
		}
		float d = distance(p, lights[i]);
		lit = max(lit, 1.0 - smoothstep(radius * 0.55, radius, d));
	}
	lit = floor(lit * 4.0 + 0.5) / 4.0;
	COLOR = vec4(0.02, 0.02, 0.07, dark * (1.0 - lit));
}
