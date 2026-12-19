extends Node3D

const DATA := "res://navigator/terrain/"
var terrain_camera: Camera3D
var high: Node3D
var low: Node3D
var receipt: Dictionary
var move: Tween
var angle := -0.55
var radius := 1.7
var altitude := 0.9
var active := false

func _ready() -> void:
	hide()
	var meta: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA + "tile.json"))
	if not meta is Dictionary or meta.get("schema") != "earthobs.terrain-tile.v1":
		return
	receipt = meta
	for name in ["far.glb.bin","near.glb.bin"]:
		var info: Dictionary = receipt.get("outputs",{}).get(name,{})
		var bytes := FileAccess.get_file_as_bytes(DATA + name)
		if bytes.size() != info.get("bytes",-1) or bytes.size() > 90000 or FileAccess.get_sha256(DATA + name) != info.get("sha256",""):
			return
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_buffer(bytes, "", state) != OK:
			return
		var asset := doc.generate_scene(state)
		if asset == null:
			return
		if name == "far.glb.bin":
			low = asset
		else:
			high = asset
		add_child(asset)
		for child in asset.find_children("*","MeshInstance3D",true,false):
			var material := StandardMaterial3D.new()
			material.vertex_color_use_as_albedo = true
			material.roughness = 0.96
			material.cull_mode = BaseMaterial3D.CULL_DISABLED
			child.material_override = material
			child.layers = 4
	terrain_camera = Camera3D.new()
	terrain_camera.cull_mask = 4
	terrain_camera.near = 0.008
	terrain_camera.far = 20.0
	terrain_camera.fov = 51
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color("#14283c")
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_color = Color("#bacbf0")
	sky.ambient_light_energy = 0.44
	terrain_camera.environment = sky
	add_child(terrain_camera)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-30, -38, 0)
	sun.light_color = Color("#ffdda7")
	sun.light_energy = 1.25
	sun.light_cull_mask = 4
	add_child(sun)

func available() -> bool:
	return terrain_camera != null

func point(state: Vector3) -> void:
	angle = state.x
	radius = state.y
	altitude = state.z
	terrain_camera.position = Vector3(sin(angle)*radius,altitude,cos(angle)*radius)
	terrain_camera.look_at(Vector3(0,0,-0.055))
	high.visible = radius < 1.28
	low.visible = not high.visible

func enter(reduced: bool) -> void:
	if not available():
		return
	leave()
	active = true
	show()
	terrain_camera.make_current()
	var start := Vector3(-0.58,1.77,1.20)
	var last := Vector3(0.45,0.92,0.42)
	point(last if reduced else start)
	if not reduced:
		move = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		move.tween_method(point,start,last,3.8)

func leave() -> void:
	if move and move.is_valid():
		move.kill()
	active = false
	hide()

func adjust(turn: float, zoom: float) -> void:
	if move and move.is_valid():
		move.kill()
	point(Vector3(angle+turn,clampf(radius*zoom,0.58,2.75),clampf(altitude*zoom,0.24,1.6)))
