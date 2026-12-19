shader_type spatial;
render_mode unshaded, cull_disabled;

uniform bool terrain_colors = false;
varying vec3 globe_dir;

void vertex() {
	globe_dir = normalize(VERTEX);
}

void fragment() {
	vec3 n = normalize(globe_dir);
	vec3 sun = normalize(vec3(-0.63, 0.42, 0.66));
	float lit = max(dot(n, sun), 0.0);
	float edge = smoothstep(0.96, 0.995, 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))));
	float land = terrain_colors ? smoothstep(0.22, 0.40, COLOR.g) : 0.0;
	vec3 sea = mix(vec3(0.012,0.047,0.100),vec3(0.04,0.24,0.40),0.40+0.60*lit);
	float sheen = pow(max(dot(reflect(-sun,normalize(NORMAL)),normalize(VIEW)),0.0),34.0);
	float texture_grain = sin(n.x*202.0)*sin(n.y*241.0)*sin(n.z*174.0);
	vec3 rock = COLOR.rgb*(0.25+0.76*lit)*(0.98+0.02*texture_grain);
	ALBEDO = mix(sea+vec3(0.17,0.28,0.38)*sheen*lit,rock,land)
		+ vec3(0.07,0.16,0.30)*edge;
}
