extends Node3D

var camera: Camera3D
var yaw := 0.0
var pitch := 0.0
var distance := 3.5

static func geographic(lat: float, lon: float, radius: float = 1.0) -> Vector3:
	var a := deg_to_rad(lat)
	var b := deg_to_rad(lon)
	return radius * Vector3(cos(a)*cos(b), sin(a), -cos(a)*sin(b))

func _ready() -> void:
	var globe := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 1.0
	sphere.height = 2.0
	sphere.radial_segments = 96
	sphere.rings = 48
	globe.mesh = sphere
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#174568")
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	globe.material_override = mat
	add_child(globe)
	var grid := ImmediateMesh.new()
	var grid_mat := StandardMaterial3D.new()
	grid_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	grid_mat.albedo_color = Color("#6b9db5")
	grid.surface_begin(Mesh.PRIMITIVE_LINES, grid_mat)
	for lat in range(-75, 76, 15):
		for lon in range(-180, 180, 3):
			grid.surface_add_vertex(geographic(lat, lon, 1.003))
			grid.surface_add_vertex(geographic(lat, lon+3, 1.003))
	for lon in range(-180, 180, 15):
		for lat in range(-90, 90, 3):
			grid.surface_add_vertex(geographic(lat, lon, 1.003))
			grid.surface_add_vertex(geographic(lat+3, lon, 1.003))
	grid.surface_end()
	var lines := MeshInstance3D.new()
	lines.mesh = grid
	add_child(lines)
	camera = Camera3D.new()
	add_child(camera)
	camera.current = true
	update_camera()
	var layer := CanvasLayer.new()
	add_child(layer)
	var label := Label.new()
	label.text = load_terrain() + "\n" + load_sst() + "\nDrag to orbit • Scroll to zoom"
	label.position = Vector2(16,16)
	layer.add_child(label)

func update_camera() -> void:
	camera.position = distance * Vector3(cos(pitch)*sin(yaw), sin(pitch), cos(pitch)*cos(yaw))
	camera.look_at(Vector3.ZERO)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		yaw -= event.relative.x * 0.005
		pitch = clampf(pitch + event.relative.y * 0.005, -1.5, 1.5)
		update_camera()
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			distance = maxf(1.25, distance * 0.9)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			distance = minf(12.0, distance * 1.1)
		update_camera()

func load_sst() -> String:
	if not FileAccess.file_exists("res://sst.json"):
		return "Geographic grid only — scientific data not loaded"
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://sst.json"))
	assert(data is Dictionary and data["units"] == "degC")
	var mesh := SphereMesh.new()
	mesh.radius = 0.009
	mesh.height = 0.018
	mesh.radial_segments = 6
	mesh.rings = 3
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mesh.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = int(data["valid_cells"])
	var n := 0
	for i in range(data["latitudes"].size()):
		for j in range(data["longitudes"].size()):
			var v = data["values_c"][i][j]
			if v == null:
				continue
			mm.set_instance_transform(n, Transform3D(Basis.IDENTITY, geographic(data["latitudes"][i],data["longitudes"][j],1.012)))
			mm.set_instance_color(n, Color("#204bff").lerp(Color("#ff5420"),clampf((float(v)+3.0)/38.0,0.0,1.0)))
			n += 1
	assert(n == mm.instance_count)
	var overlay := MultiMeshInstance3D.new()
	overlay.multimesh = mm
	add_child(overlay)
	print("SST rendered instances: ",n)
	return "NOAA ERSST v5 | "+str(data["month"])+" | reconstruction | °C\nBlue -3°C / red 35°C and above | missing cells omitted"

func load_terrain() -> String:
	if not FileAccess.file_exists("res://terrain.json"):
		return "Elevation unavailable"
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://terrain.json"))
	assert(data is Dictionary and data["units"] == "m")
	var mesh := SphereMesh.new()
	mesh.radius = 0.013
	mesh.height = 0.026
	mesh.radial_segments = 6
	mesh.rings = 3
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mesh.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	var land := []
	for p in data["points"]:
		if float(p[2]) >= 0:
			land.append(p)
	mm.instance_count = land.size()
	for i in range(land.size()):
		var p = land[i]
		var z := float(p[2])
		mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,geographic(p[0],p[1],1.006+z/6371000.0*10.0)))
		mm.set_instance_color(i,Color("#42734a").lerp(Color("#e6d5b0"),clampf(z/5000.0,0.0,1.0)))
	var layer := MultiMeshInstance3D.new()
	layer.multimesh = mm
	add_child(layer)
	print("Terrain land instances: ",land.size())
	return "NOAA ETOPO1 | sampled land elevation | vertical exaggeration 10x"
