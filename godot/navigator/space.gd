extends Node3D

const STAR_SHADER = preload("res://navigator/stars.gdshader")
const SAMPLE_PATH := "res://navigator/gaia.json"
const SAMPLE_SHA := "0cf0abafcbbdc2a5bb20357a6c71c47b1df405a3a3c1e9df16b5bcbf469a70ee"
# NASA Roman Fornax A observation target. Angular placement only.
const FORNAX_RA := 50.67375
const FORNAX_DEC := -37.2083333333
const PC_TO_SCENE := 0.1

var space_camera: Camera3D
var data: Dictionary = {}
var focus: Array = []
var stars: MultiMeshInstance3D
var evidence: MeshInstance3D
var candidate: MeshInstance3D
var roman_marker: MeshInstance3D
var travel: Tween
var mode := "earth"
var aim := Vector3.ZERO
var offset := 0

static func direction(ra: float, dec: float) -> Vector3:
	var a := deg_to_rad(ra)
	var b := deg_to_rad(dec)
	return Vector3(cos(b)*cos(a), sin(b), -cos(b)*sin(a))

static func distance_pc(parallax: float, sigma: float, sample: int) -> float:
	return 1000.0 / (parallax + float(sample)*sigma)

func _ready() -> void:
	hide()
	space_camera = Camera3D.new()
	space_camera.far = 200.0
	space_camera.cull_mask = 2
	space_camera.fov = 62.0
	var dark := Environment.new()
	dark.background_mode = Environment.BG_COLOR
	dark.background_color = Color("#030713")
	space_camera.environment = dark
	add_child(space_camera)
	roman_marker = _ring()
	add_child(roman_marker)
	_load()

func _load() -> void:
	if FileAccess.get_sha256(SAMPLE_PATH) != SAMPLE_SHA:
		return
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(SAMPLE_PATH))
	if not raw is Dictionary or raw.get("schema") != "earthobs.navigator-gaia.v1" or raw.get("frame") != "ICRS" or raw.get("epoch") != 2016:
		return
	var list: Array = raw.get("stars", [])
	if list.size() < 64 or list.size() > 256:
		return
	var seen := {}
	for row in list:
		if not row is Array or row.size() != 6 or not row[0] is String or not row[0].is_valid_int() or seen.has(row[0]):
			return
		for k in range(1,6):
			if not (row[k] is float or row[k] is int) or not is_finite(float(row[k])):
				return
		if row[1] < 0 or row[1] >= 360 or absf(row[2]) > 90 or row[3] <= 10 or row[4] <= 0 or row[4] >= row[3]:
			return
		seen[row[0]] = row
	if not seen.has(raw.get("focus_id")):
		return
	focus = seen[raw["focus_id"]]
	data = raw
	var shade := ShaderMaterial.new()
	shade.shader = STAR_SHADER
	var quad := QuadMesh.new()
	quad.size = Vector2(0.14,0.14)
	quad.material = shade
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = quad
	mm.instance_count = list.size()
	for i in range(list.size()):
		var row: Array = list[i]
		var lum := clampf((17.0-float(row[5]))/11.0,0.15,1.0)
		var RGB := Color(0.52,0.68,1.0).lerp(Color(0.99,0.96,0.86),lum)
		RGB *= 0.28+0.72*lum
		RGB.a = lum
		var pos := direction(row[1],row[2])*distance_pc(row[3],row[4],0)*PC_TO_SCENE
		mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,pos))
		mm.set_instance_color(i, RGB)
	stars = MultiMeshInstance3D.new()
	stars.multimesh = mm
	stars.layers = 2
	add_child(stars)
	var mesh := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color("#ffc779")
	mesh.surface_begin(Mesh.PRIMITIVE_LINES,mat)
	mesh.surface_add_vertex(_focus_point(-1))
	mesh.surface_add_vertex(_focus_point(1))
	mesh.surface_end()
	evidence = MeshInstance3D.new()
	evidence.mesh = mesh
	evidence.layers = 2
	add_child(evidence)
	candidate = _ring()
	add_child(candidate)
	candidate.position = _focus_point(0)

func _ring() -> MeshInstance3D:
	var mesh := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color("#ffc779")
	mesh.surface_begin(Mesh.PRIMITIVE_LINES,mat)
	for i in range(48):
		var a := TAU * float(i)/48.0
		var b := TAU * float(i+1)/48.0
		mesh.surface_add_vertex(Vector3(cos(a),sin(a),0)*0.065)
		mesh.surface_add_vertex(Vector3(cos(b),sin(b),0)*0.065)
	mesh.surface_end()
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.layers = 2
	return node

func _focus_point(sample: int) -> Vector3:
	return direction(focus[1],focus[2])*distance_pc(focus[3],focus[4],sample)*PC_TO_SCENE

func available() -> Dictionary:
	var stars_for_picker := []
	for star in data.get("stars",[]):
		stars_for_picker.append(star[0])
	return {"gaia": not focus.is_empty(), "roman":true,"star_ids":stars_for_picker}

func choose_star(id: String, reduced: bool) -> Dictionary:
	if mode != "gaia" or id.length() > 22:
		return {}
	for row in data.get("stars",[]):
		if row[0] == id:
			focus = row
			var path := ImmediateMesh.new()
			var shade := StandardMaterial3D.new()
			shade.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			shade.albedo_color = Color("#ffc779")
			path.surface_begin(Mesh.PRIMITIVE_LINES,shade)
			path.surface_add_vertex(_focus_point(-1))
			path.surface_add_vertex(_focus_point(1))
			path.surface_end()
			evidence.mesh = path
			return travel_to("gaia",reduced)
	return {}

func travel_to(dest: String, reduced: bool) -> Dictionary:
	if dest == "gaia" and focus.is_empty():
		return {"destination":"gaia","status":"unavailable"}
	if travel and travel.is_valid():
		travel.kill()
	mode = dest
	if dest == "earth":
		hide()
		return {"destination":dest,"status":"shown"}
	show()
	space_camera.make_current()
	if stars != null:
		stars.visible = dest == "gaia"
		candidate.visible = dest == "gaia"
		evidence.visible = dest == "gaia"
	roman_marker.visible = dest == "roman"
	if dest == "roman":
		var pointing := direction(FORNAX_RA,FORNAX_DEC)
		space_camera.position = Vector3.ZERO
		space_camera.look_at(pointing)
		roman_marker.position = pointing*5.0
		roman_marker.look_at(Vector3.ZERO)
		return {"destination":dest,"status":"shown","ra":FORNAX_RA,"dec":FORNAX_DEC}
	aim = _focus_point(0)
	var path := direction(focus[1]+16.0,focus[2]-18.0)
	space_camera.position = aim+path*7.0+Vector3.UP*0.55
	space_camera.look_at(aim)
	var arrival := aim+path*3.0+Vector3.UP*0.28
	if reduced:
		_camera_to(arrival)
	else:
		travel = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
		travel.tween_method(_camera_to,space_camera.position,arrival,0.90)
	var result := select_sample(0)
	result.merge({"destination":dest,"status":"shown","count":data["stars"].size(),"source_id":focus[0],
		"parallax":focus[3],"sigma":focus[4],"ra":focus[1],"dec":focus[2]},true)
	return result

func _camera_to(pos: Vector3) -> void:
	space_camera.position = pos
	space_camera.look_at(aim)
	if candidate != null and candidate.visible:
		candidate.look_at(pos)

func select_sample(sample: int) -> Dictionary:
	if mode != "gaia" or abs(sample) > 1 or focus.is_empty():
		return {}
	offset = sample
	candidate.position = _focus_point(sample)
	candidate.look_at(space_camera.position)
	return {"sample":sample,"distance_pc":distance_pc(focus[3],focus[4],sample),"source_id":focus[0]}

func orbit(dx: float, dy: float) -> void:
	if mode != "gaia":
		return
	if travel and travel.is_valid():
		travel.kill()
	var relative := space_camera.position-aim
	relative = relative.rotated(Vector3.UP,dx)
	var axis := Vector3.UP.cross(relative).normalized()
	if axis.length_squared() > 0.1:
		var proposed := relative.rotated(axis,dy)
		if absf(proposed.normalized().y) < 0.95:
			relative = proposed
	_camera_to(aim+relative)

func zoom(factor: float) -> void:
	if mode == "gaia":
		if travel and travel.is_valid():
			travel.kill()
		var delta := space_camera.position-aim
		_camera_to(aim+delta.normalized()*clampf(delta.length()*factor,0.65,9.5))
