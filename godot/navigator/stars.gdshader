shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		vec4(normalize(INV_VIEW_MATRIX[0].xyz)*(0.44+COLOR.a), 0.0),
		vec4(normalize(INV_VIEW_MATRIX[1].xyz)*(0.44+COLOR.a), 0.0),
		vec4(normalize(INV_VIEW_MATRIX[2].xyz), 0.0),
		MODEL_MATRIX[3]);
}
void fragment() {
	float r = length(UV*2.0-1.0);
	ALBEDO = COLOR.rgb;
	ALPHA = (1.0-smoothstep(0.62,1.0,r))*(0.78*exp(-r*r*26.0)+0.22*exp(-r*r*4.0));
}
