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
	label.text = "EarthObservatory | Geographic grid only — scientific data not loaded\nDrag to orbit • Scroll to zoom"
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
