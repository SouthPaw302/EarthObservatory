extends Node3D

const LiveDiffusion = preload("res://live_diffusion.gd")
const SpaceNavigator = preload("res://navigator/space.gd")
const GlobeShader = preload("res://navigator/globe.gdshader")

const TerrainPilot = preload("res://navigator/terrain.gd")

var camera: Camera3D
var pilot: Node3D
var space: Node3D
var flight: Tween
var yaw := 0.0
var pitch := 0.0
var distance := 3.5
var grid_node: MeshInstance3D
var terrain_node: MeshInstance3D
var coast_node: MeshInstance3D
var ocean_node: MultiMeshInstance3D
var sst_series: Dictionary = {}
var scenario_data: Dictionary = {}
var scenario_variants: Array = []
var scenario_ids: Array = []
var studio_movie := false
var browser_dispatch: JavaScriptObject
var live_run_pending := false
var live_result: Dictionary = {}
var current_sst_index := 0
var sst_months: Array = []
var atmosphere_node: MeshInstance3D
var reference_panel: PanelContainer
var reference_texture: TextureRect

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
	var mat := ShaderMaterial.new()
	mat.shader = GlobeShader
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
	grid_node = lines
	camera = Camera3D.new()
	camera.cull_mask = 1
	var globe_environment := Environment.new()
	globe_environment.background_mode = Environment.BG_COLOR
	globe_environment.background_color = Color("#080f20")
	camera.environment = globe_environment
	add_child(camera)
	camera.current = true
	update_camera()
	var layer := CanvasLayer.new()
	add_child(layer)
	var label := Label.new()
	label.text = load_terrain() + "\n" + load_sst() + "\n" + load_scenario() + "\nDrag to orbit • Scroll to zoom"
	label.position = Vector2(16,16)
	layer.add_child(label)
	if not OS.has_environment("GODRENDER_SCENE_CONFIG"):
		space = SpaceNavigator.new()
		add_child(space)
		pilot = TerrainPilot.new()
		add_child(pilot)
	if OS.has_feature("web"):
		label.visible = false
		_setup_browser_bridge()
	_set_layer("terrain")
	if OS.has_environment("GODRENDER_SCENE_CONFIG"):
		_start_studio_movie(label)
	if "--capture" in OS.get_cmdline_user_args():
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("/tmp/earth.png")
		get_tree().quit()

func _start_studio_movie(label: Label) -> void:
	var config = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GODRENDER_SCENE_CONFIG")))
	if config is Dictionary and config.get("parameters",{}).get("classification") == "terrain_visualization":
		_start_terrain_movie(label,config)
		return
	if not config is Dictionary or ocean_node == null:
		get_tree().quit(2)
		return
	var source_path: String = config.get("paths", {}).get("source", "")
	var coordinates_path: String = config.get("paths", {}).get("clean", "")
	if (FileAccess.get_sha256(source_path) != config.get("hashes", {}).get("source", "")
		or FileAccess.get_sha256("res://sst_series.json") != config.get("hashes", {}).get("clean", "")
		or FileAccess.get_sha256(coordinates_path) != config.get("hashes", {}).get("clean", "")):
		get_tree().quit(2)
		return
	var source = JSON.parse_string(FileAccess.get_file_as_string(source_path))
	if not source is Dictionary or source.get("classification") != "numerical_scenario_not_prediction":
		get_tree().quit(2)
		return
	scenario_data = source
	_set_layer("scenario")
	label.text = "NOAA ERSST v5 | " + str(source["source"]["month"]) + "\nNumerical sensitivity experiment · NOT a forecast"
	distance = 2.3
	update_camera()
	var receipt := FileAccess.open(OS.get_environment("GODRENDER_SCENE_RECEIPT"), FileAccess.WRITE)
	if receipt == null:
		get_tree().quit(2)
		return
	receipt.store_string(JSON.stringify({"loaded_textures": config["hashes"], "parameters": config["parameters"]}))
	receipt.close()
	studio_movie = true

func _start_terrain_movie(label: Label, config: Dictionary) -> void:
	var source: String = config.get("paths",{}).get("source","")
	var clean: String = config.get("paths",{}).get("clean","")
	var hashes: Dictionary = config.get("hashes",{})
	if (FileAccess.get_sha256(source) != hashes.get("source","")
			or FileAccess.get_sha256("res://navigator/terrain/tile.json") != hashes.get("source","")
			or FileAccess.get_sha256(clean) != hashes.get("clean","")
			or FileAccess.get_sha256("res://navigator/terrain/near.glb.bin") != hashes.get("clean","")):
		get_tree().quit(3)
		return
	pilot = TerrainPilot.new()
	add_child(pilot)
	if not pilot.available():
		get_tree().quit(3)
		return
	label.hide()
	yaw = -0.58
	pitch = 0.35
	distance = 3.1
	update_camera()
	_open_pilot(false)
	var receipt := FileAccess.open(OS.get_environment("GODRENDER_SCENE_RECEIPT"),FileAccess.WRITE)
	if receipt == null:
		get_tree().quit(3)
		return
	receipt.store_string(JSON.stringify({"loaded_textures":hashes,"parameters":config["parameters"]}))
	receipt.close()

func _process(delta: float) -> void:
	if studio_movie:
		yaw -= delta * 0.42
		update_camera()

func update_camera() -> void:
	camera.position = distance * Vector3(cos(pitch)*sin(yaw), sin(pitch), cos(pitch)*cos(yaw))
	camera.look_at(Vector3.ZERO)
	if OS.has_feature("web"):
		_report_camera()

func _unhandled_input(event: InputEvent) -> void:
	if pilot != null and pilot.active:
		if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
			pilot.adjust(-event.relative.x * 0.006,1.0)
		if event is InputEventMouseButton and event.pressed:
			if event.button_index == MOUSE_BUTTON_WHEEL_UP:
				pilot.adjust(0.0,0.90)
			elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
				pilot.adjust(0.0,1.10)
		return
	if space != null and space.mode != "earth":
		if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
			space.orbit(-event.relative.x*0.004, event.relative.y*0.004)
		if event is InputEventMouseButton and event.pressed:
			if event.button_index == MOUSE_BUTTON_WHEEL_UP:
				space.zoom(0.9)
			elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
				space.zoom(1.1)
		return
	if flight and flight.is_valid() and (event is InputEventMouseButton or
			(event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT))):
		flight.kill()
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
	if not FileAccess.file_exists("res://sst_series.json"):
		return "NOAA SST history unavailable — no reconstruction frames loaded"
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://sst_series.json"))
	if not data is Dictionary or data.get("units") != "degC":
		return "NOAA SST format invalid"
	if data.get("frames", []).is_empty():
		return "NOAA SST sequence empty"
	sst_series = data
	sst_months.clear()
	for frame in data["frames"]:
		sst_months.append(frame["month"])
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
	var frame = data["frames"][0]
	for i in range(data["latitudes"].size()):
		for j in range(data["longitudes"].size()):
			var v = frame["values_c"][i][j]
			if v == null:
				continue
			mm.set_instance_transform(n, Transform3D(Basis.IDENTITY, geographic(float(data["latitudes"][i]),float(data["longitudes"][j]),1.012)))
			mm.set_instance_color(n, _sst_color(float(v)))
			n += 1
	assert(n == mm.instance_count)
	var overlay := MultiMeshInstance3D.new()
	overlay.multimesh = mm
	add_child(overlay)
	ocean_node = overlay
	print("SST rendered instances: ",n)
	return "NOAA ERSST v5 | "+str(sst_months.size())+" qualified monthly reconstructions | °C"

func _sst_color(value: float) -> Color:
	return Color("#204bff").lerp(Color("#ff5420"), clampf((value + 3.0) / 38.0, 0.0, 1.0))

func _set_sst_frame(index: int) -> void:
	current_sst_index = index
	if ocean_node == null or index < 0 or index >= sst_months.size():
		return
	var frame = sst_series["frames"][index]
	var mm := ocean_node.multimesh
	var n := 0
	for row in frame["values_c"]:
		for value in row:
			if value == null:
				continue
			mm.set_instance_color(n, _sst_color(float(value)))
			n += 1
	assert(n == mm.instance_count)
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'period',value:'" + str(sst_months[index]) + "'},location.origin);")

func load_scenario() -> String:
	if FileAccess.file_exists("res://variants.json"):
		var bundle = JSON.parse_string(FileAccess.get_file_as_string("res://variants.json"))
		if bundle is Dictionary and bundle.get("schema") == "earthobs.scenario-variants.v1" and bundle.get("variants",[]) is Array:
			for index in range(bundle["variants"].size()):
				var v = bundle["variants"][index]
				if v is Dictionary and v.get("classification") == "numerical_scenario_not_prediction" and v.get("result",{}).get("valid_cells") == 10988:
					scenario_variants.append(v)
					var ids: Array = bundle["ids"] if bundle.get("ids") is Array else []
					scenario_ids.append(str(ids[index]) if index < ids.size() else "")
			if not scenario_variants.is_empty():
				scenario_data = scenario_variants[0]
				print("Source-backed scenario variants: ",scenario_variants.size())
				return "Source-backed scenario variants: "+str(scenario_variants.size())+" (not a forecast)"
	if not FileAccess.file_exists("res://scenario.json"):
		return "Scenario absent — no extrapolated observations"
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://scenario.json"))
	if not data is Dictionary or data.get("schema") != "earthobs.scenario-result.v1":
		return "Scenario schema rejected"
	if data.get("classification") != "numerical_scenario_not_prediction":
		return "Scenario classification rejected"
	if data.get("result", {}).get("valid_cells") != 10988 or sst_series.is_empty():
		return "Scenario grid unavailable"
	var cells = data["result"].get("values_c", [])
	if cells.size() != sst_series["latitudes"].size():
		return "Scenario latitude dimensions rejected"
	for row in cells:
		if not row is Array or row.size() != sst_series["longitudes"].size():
			return "Scenario longitude dimensions rejected"
	scenario_data = data
	print("NUMERICAL SCENARIO loaded; not a weather forecast")
	return "NOAA-source constrained numerical experiment — NOT a forecast"

func _paint_sst(values: Array) -> void:
	if ocean_node == null:
		return
	var mm = ocean_node.multimesh
	var n := 0
	for row in values:
		for value in row:
			if value == null:
				continue
			if n >= mm.instance_count:
				return
			mm.set_instance_color(n, _sst_color(float(value)))
			n += 1
	assert(n == mm.instance_count)

func load_terrain() -> String:
	if not FileAccess.file_exists("res://terrain.json"):
		return "Elevation unavailable"
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://terrain.json"))
	var heights := {}
	var lats := []
	var lons := []
	for p in data["points"]:
		var a := float(p[0])
		var b := float(p[1])
		heights[Vector2(a,b)] = float(p[2])
		if not lats.has(a): lats.append(a)
		if not lons.has(b): lons.append(b)
	lats.sort()
	lons.sort()
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var coast := ImmediateMesh.new()
	var cm := StandardMaterial3D.new()
	cm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	cm.albedo_color = Color("#e9e5b5")
	coast.surface_begin(Mesh.PRIMITIVE_LINES,cm)
	var count := 0
	var segments := 0
	for i in range(lats.size()-1):
		for j in range(lons.size()):
			var k := (j+1)%lons.size()
			var q := [Vector2(lats[i],lons[j]),Vector2(lats[i+1],lons[j]),Vector2(lats[i+1],lons[k]),Vector2(lats[i],lons[k])]
			for tri in [[0,1,2],[0,2,3]]:
				if not heights.has(q[tri[0]]) or not heights.has(q[tri[1]]) or not heights.has(q[tri[2]]): continue
				var crossings := []
				for n in range(3):
					var p: Vector2 = q[tri[n]]
					var h: float = heights[p]
					var radius := 1.004+maxf(h,0.0)/6371000.0*10.0
					var color := Color("#164568") if h<0 else Color("#42734a").lerp(Color("#e6d5b0"),clampf(h/5000.0,0.0,1.0))
					surface.set_color(color)
					surface.add_vertex(geographic(p.x,p.y,radius))
					var other: Vector2 = q[tri[(n+1)%3]]
					var oh: float = heights[other]
					if (h<0)!=(oh<0):
						var t := h/(h-oh)
						var delta := wrapf(other.y-p.y,-180.0,180.0)
						crossings.append(geographic(lerpf(p.x,other.x,t),p.y+delta*t,1.006))
				count += 1
				if crossings.size()==2:
					coast.surface_add_vertex(crossings[0])
					coast.surface_add_vertex(crossings[1])
					segments += 1
	assert(count>20000 and segments>100)
	var mat := ShaderMaterial.new()
	mat.shader = GlobeShader
	mat.set_shader_parameter("terrain_colors",true)
	surface.set_material(mat)
	var terrain := MeshInstance3D.new()
	terrain.mesh = surface.commit()
	add_child(terrain)
	terrain_node = terrain
	coast.surface_end()
	var outline := MeshInstance3D.new()
	outline.mesh = coast
	add_child(outline)
	coast_node = outline
	var atmosphere := MeshInstance3D.new()
	var shell := SphereMesh.new()
	shell.radius = 1.045
	shell.height = 2.09
	shell.radial_segments = 96
	shell.rings = 48
	atmosphere.mesh = shell
	var shader := Shader.new()
	shader.code = "shader_type spatial; render_mode unshaded, cull_front, depth_draw_never; void fragment(){ ALBEDO=vec3(0.22,0.55,1.0); ALPHA=pow(1.0-abs(dot(normalize(NORMAL),normalize(VIEW))),3.0)*0.65; }"
	var glow := ShaderMaterial.new()
	glow.shader = shader
	atmosphere.material_override = glow
	add_child(atmosphere)
	atmosphere_node = atmosphere
	print("Terrain triangles: ",count," coastline segments: ",segments)
	return "NOAA ETOPO1 | 2-degree interpolated terrain | 10x relief | derived zero-elevation coastline"


# The browser controls send explicit commands, never scientific data values.
func _setup_browser_bridge() -> void:
	var browser := JavaScriptBridge.get_interface("window")
	browser_dispatch = JavaScriptBridge.create_callback(_browser_message)
	browser.godotDispatch = browser_dispatch
	JavaScriptBridge.eval("window.addEventListener('message', function(event) { if (event.source !== window.parent || event.origin !== location.origin || !event.data || event.data.source !== 'planetary-overwatch') return; window.godotDispatch(JSON.stringify(event.data)); });")
	JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'ready'}, location.origin);")
	_report_camera()
	if not scenario_variants.is_empty():
		var options := []
		for index in range(scenario_variants.size()):
			var req: Dictionary = scenario_variants[index]["request"]
			options.append({"coefficient": req["parameters"]["coefficient"], "steps": req["parameters"]["steps"], "id": scenario_ids[index]})
		JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'experiment_options',value:" + JSON.stringify(options) + "},location.origin);")
	var has_terrain := FileAccess.file_exists("res://terrain.json")
	var has_sst := FileAccess.file_exists("res://sst_series.json")
	var has_scenario := not scenario_data.is_empty()
	JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'datasets',terrain:" + str(has_terrain).to_lower() + ",sst:" + str(has_sst).to_lower() + ",scenario:" + str(has_scenario).to_lower() + "}, location.origin);")
	JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'periods',value:" + JSON.stringify(sst_months) + "}, location.origin);")
	var destinations: Dictionary = space.available()
	destinations["terrain"] = pilot.available()
	_post_experiment("navigator_available",destinations)

func _post_experiment(name: String, value: Dictionary) -> void:
	JavaScriptBridge.eval("window.parent.postMessage(" + JSON.stringify({"source":"earthobservatory-godot","name":name,"value":value}) + ",location.origin);")

# Illustrations occupy a separate canvas panel; never touch the scientific scene.
func _visual_reference(request: Variant) -> void:
	if not request is Dictionary:
		return
	var id: Variant = request.get("id")
	if not (id is int or id is float) or id < 1 or id > 2147483647 or float(id) != floorf(float(id)):
		return
	var state := "rejected"
	if request.get("clear", false) == true:
		if reference_panel != null:
			reference_panel.hide()
			reference_texture.texture = null
		state = "cleared"
	else:
		var encoded: Variant = request.get("png")
		if encoded is String and encoded.length() <= 1398104:
			var data := Marshalls.base64_to_raw(encoded)
			if _reference_header_valid(data):
				var image := Image.new()
				if image.load_png_from_buffer(data) == OK and image.get_width() <= 1024 and image.get_height() <= 1024:
					_show_visual_reference(image)
					state = "shown"
	_post_experiment("visual_reference", {"id":id,"status":state})

static func _reference_header_valid(data: PackedByteArray) -> bool:
	if data.size() < 33 or data.size() > 1048576:
		return false
	var signature := PackedByteArray([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82])
	if data.slice(0, 16) != signature:
		return false
	var w := (data[16] << 24) | (data[17] << 16) | (data[18] << 8) | data[19]
	var h := (data[20] << 24) | (data[21] << 16) | (data[22] << 8) | data[23]
	return w > 0 and h > 0 and w <= 1024 and h <= 1024

func _show_visual_reference(image: Image) -> void:
	if reference_panel == null:
		var canvas := CanvasLayer.new()
		add_child(canvas)
		reference_panel = PanelContainer.new()
		reference_panel.position = Vector2(12, 12)
		reference_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		canvas.add_child(reference_panel)
		var content := VBoxContainer.new()
		content.mouse_filter = Control.MOUSE_FILTER_IGNORE
		reference_panel.add_child(content)
		var title := Label.new()
		title.text = "Illustration • not data"
		title.mouse_filter = Control.MOUSE_FILTER_IGNORE
		content.add_child(title)
		reference_texture = TextureRect.new()
		reference_texture.custom_minimum_size = Vector2(140, 88)
		reference_texture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		reference_texture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		reference_texture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		content.add_child(reference_texture)
	reference_texture.texture = ImageTexture.create_from_image(image)
	reference_panel.show()

func _run_live_experiment(request: Variant) -> void:
	if not request is Dictionary or live_run_pending:
		return
	var key: Variant = request.get("id")
	var month: Variant = request.get("month")
	if not key is String or key.length() != 36 or not month is String:
		return
	var coefficient: Variant = request.get("coefficient")
	var steps: Variant = request.get("steps")
	var source_index := sst_months.find(month)
	if source_index < 0 or ocean_node == null or not LiveDiffusion.parameters_ok(coefficient, steps):
		_post_experiment("live_experiment_error", {"id":key,"message":"Choose a bundled NOAA month and valid parameters."})
		return
	var frame: Dictionary = sst_series["frames"][source_index]
	var source_hash: String = frame.get("raw_sha256", "")
	var state: Dictionary = LiveDiffusion.prepare(frame["values_c"])
	if source_hash.length() != 64 or state.is_empty() or state["indices"].size() != int(sst_series["valid_cells"]):
		_post_experiment("live_experiment_error", {"id":key,"message":"This source grid is not ready for computation."})
		return
	live_run_pending = true
	var values: PackedFloat64Array = state["initial"]
	for iteration in range(int(steps)):
		values = LiveDiffusion.advance(state, values, float(coefficient))
		if iteration % 2 == 1:
			await get_tree().process_frame
	var metrics: Dictionary = LiveDiffusion.compare(state, values)
	live_run_pending = false
	if absf(metrics["sum_delta_c"]) > 0.000001:
		_post_experiment("live_experiment_error", {"id":key,"message":"The conservation check failed; no result was shown."})
		return
	var rows: Array = LiveDiffusion.unpack(state, values)
	var peak: int = metrics["peak_index"]
	metrics.erase("peak_index")
	if peak >= 0:
		var width: int = state["width"]
		metrics["peak_location"] = {"lat":sst_series["latitudes"][floori(float(peak) / width)],
			"lon":sst_series["longitudes"][peak % width]}
	live_result = {"id":key,"month_index":source_index,"values_c":rows}
	_show_live_experiment(false)
	_post_experiment("live_experiment_result", {
		"id":key,"schema":"earthobs.browser-experiment.v1","solver":LiveDiffusion.VERSION,
		"classification":"numerical_scenario_not_prediction","execution":"local_godot_wasm",
		"source":{"name":"NOAA ERSST v5","month":month,"sha256":source_hash,"units":"degC"},
		"parameters":{"coefficient":float(coefficient),"steps":int(steps)},"diagnostics":metrics,
		"field_sha256":JSON.stringify(rows, "", true, true).sha256_text()
	})

func _show_live_experiment(baseline: bool) -> void:
	if live_result.is_empty():
		return
	if baseline:
		current_sst_index = live_result["month_index"]
		_set_layer("sst")
	else:
		scenario_data = {"result":{"values_c":live_result["values_c"]}}
		_set_layer("scenario")

func _set_layer(layer_name: String) -> void:
	if terrain_node != null:
		terrain_node.visible = layer_name == "terrain"
	if coast_node != null:
		coast_node.visible = layer_name == "terrain"
	if ocean_node != null:
		ocean_node.visible = layer_name in ["sst","scenario"]
		if layer_name == "scenario" and not scenario_data.is_empty():
			_paint_sst(scenario_data["result"]["values_c"])
		elif layer_name == "sst" and not sst_series.is_empty() and current_sst_index < sst_series["frames"].size():
			_paint_sst(sst_series["frames"][current_sst_index]["values_c"])

func _flight_frame(state: Vector3) -> void:
	yaw = state.x
	pitch = state.y
	distance = state.z
	update_camera()

func _fly_earth(request: Dictionary) -> void:
	var lat: Variant = request.get("lat")
	var lon: Variant = request.get("lon")
	if not (lat is int or lat is float) or not (lon is int or lon is float):
		return
	if not is_finite(lat) or not is_finite(lon) or absf(lat) > 90 or absf(lon) > 180:
		return
	if flight and flight.is_valid():
		flight.kill()
	var start := Vector3(yaw,pitch,distance)
	var end := Vector3(yaw + wrapf(deg_to_rad(lon+90)-yaw,-PI,PI), clampf(deg_to_rad(lat),-1.5,1.5),1.45)
	if request.get("reduced") == true:
		_flight_frame(end)
	else:
		flight = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
		flight.tween_method(_flight_frame,start,end,1.15)
	_post_experiment("navigator_place",{"lat":lat,"lon":lon})

func _open_pilot(reduced: bool) -> void:
	if not pilot.available():
		return
	_set_layer("terrain")
	if reduced:
		pilot.enter(true)
	else:
		# Approach the tile on the global model before switching geographic scale.
		var target := Vector3(yaw + wrapf(deg_to_rad(7.445)-yaw,-PI,PI),deg_to_rad(35.595),1.2)
		flight = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
		flight.tween_method(_flight_frame,Vector3(yaw,pitch,distance),target,1.25)
		flight.tween_callback(pilot.enter.bind(false))
	if OS.has_feature("web"):
		_post_experiment("navigator_arrival",{"destination":"terrain","status":"shown","tile":pilot.receipt})

func _navigator(request: Variant) -> void:
	if not request is Dictionary or request.get("destination") not in ["earth","gaia","roman","terrain"]:
		return
	var dest: String = request["destination"]
	if flight and flight.is_valid():
		flight.kill()
	pilot.leave()
	if dest == "terrain":
		space.travel_to("earth",true)
		camera.make_current()
		_open_pilot(request.get("reduced") == true)
		return
	var result: Dictionary = space.travel_to(dest,request.get("reduced") == true)
	if dest == "earth":
		camera.make_current()
		update_camera()
	_post_experiment("navigator_arrival", result)

func _browser_message(arguments: Array) -> void:
	if arguments.is_empty() or not arguments[0] is String or arguments[0].length() > 1400000:
		return
	var event = JSON.parse_string(arguments[0])
	if not event is Dictionary:
		return
	match str(event.get("name", "")):
		"navigator":
			_navigator(event.get("value"))
		"navigator_place":
			if space.mode == "earth" and not pilot.active and event.get("value") is Dictionary:
				_fly_earth(event["value"])
		"navigator_star":
			var target: Variant = event.get("value")
			if target is Dictionary and target.get("id") is String:
				var arrival: Dictionary = space.choose_star(target["id"],target.get("reduced") == true)
				if not arrival.is_empty():
					_post_experiment("navigator_arrival",arrival)
		"navigator_sample":
			var value: Variant = event.get("value")
			# JSON parses browser numbers as floats. Accept only exact named samples.
			if (value is int or value is float) and is_finite(float(value)) and absf(float(value)) <= 1.0 and float(value) == floorf(float(value)):
				var sample: Dictionary = space.select_sample(int(value))
				if not sample.is_empty():
					_post_experiment("navigator_sample",sample)
		"layer":
			if event.get("value", "") in ["terrain", "sst", "grid", "scenario"]:
				if event.get("value", "") == "scenario" and scenario_data.is_empty():
					return
				_set_layer(str(event["value"]))
		"grid":
			if grid_node != null:
				grid_node.visible = event.get("value", false) == true
		"atmosphere":
			if atmosphere_node != null:
				atmosphere_node.visible = event.get("value", false) == true
		"period":
			if event.get("value") is float or event.get("value") is int:
				_set_sst_frame(int(event["value"]))
		"experiment":
			if event.get("value") is float or event.get("value") is int:
				var index = int(event["value"])
				if index >= 0 and index < scenario_variants.size():
					scenario_data = scenario_variants[index]
					_set_layer("scenario")
					JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'experiment_selected',value:" + JSON.stringify(scenario_ids[index]) + "},location.origin);")
		"visual_reference":
			_visual_reference(event.get("value"))
		"live_experiment":
			_run_live_experiment(event.get("value"))
		"live_experiment_view":
			var view = event.get("value")
			if view is Dictionary and not live_result.is_empty() and view.get("id") == live_result["id"]:
				_show_live_experiment(view.get("baseline") == true)

		"camera":
			if pilot.active:
				match str(event.get("value", "")):
					"left": pilot.adjust(0.18,1.0)
					"right": pilot.adjust(-0.18,1.0)
					"zoom_in": pilot.adjust(0.0,0.86)
					"zoom_out": pilot.adjust(0.0,1.16)
					"reset": pilot.enter(true)
				return
			if space.mode == "gaia":
				match str(event.get("value", "")):
					"left": space.orbit(0.16,0.0)
					"right": space.orbit(-0.16,0.0)
					"zoom_in": space.zoom(0.88)
					"zoom_out": space.zoom(1.12)
					"reset": _post_experiment("navigator_arrival",space.travel_to("gaia",true))
				return
			if space.mode != "earth":
				return
			if flight and flight.is_valid():
				flight.kill()
			match str(event.get("value", "")):
				"left": yaw -= 0.15
				"right": yaw += 0.15
				"zoom_in": distance = maxf(1.25, distance * 0.88)
				"zoom_out": distance = minf(12.0, distance * 1.12)
				"reset":
					yaw = 0.0
					pitch = 0.0
					distance = 3.5
			update_camera()

func _report_camera() -> void:
	if not OS.has_feature("web"):
		return
	# Center of the globe in the camera view, not a ground-truth picked location.
	var lat := rad_to_deg(pitch)
	var lon := wrapf(rad_to_deg(yaw) - 90.0, -180.0, 180.0)
	JavaScriptBridge.eval("window.parent.postMessage({source:'earthobservatory-godot',name:'camera',lat:" + str(lat) + ",lon:" + str(lon) + ",distance:" + str(distance) + "},location.origin);")
