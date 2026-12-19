extends SceneTree

const Diffusion = preload("res://live_diffusion.gd")

func _initialize() -> void:
	# A land-masked three-by-three synthetic fixture. The upper-left 10
	# receives from 14 across the longitude seam and nothing across land.
	var state := Diffusion.prepare([[10.0,null,14.0],[null,null,null],[12.0,12.0,12.0]])
	assert(not state.is_empty())
	assert(not Diffusion.parameters_ok(0.25, 2))
	assert(not Diffusion.parameters_ok(0.24, 32.5))
	assert(not Diffusion.parameters_ok(0.12, true))
	assert(not Diffusion.parameters_ok(0.12, 33))
	assert(Diffusion.parameters_ok(0, 1))
	assert(Diffusion.prepare([[0,1,2],[0,1],[0,1,2]]).is_empty())
	var baseline: PackedFloat64Array = state["initial"]
	var result := Diffusion.advance(state, baseline, 0.12)
	assert(is_equal_approx(result[0], 10.48))
	assert(is_equal_approx(result[2], 13.52))
	assert(is_equal_approx(baseline[0], 10.0))
	assert(is_nan(result[1]))
	assert(is_equal_approx(result[6], 12.0))
	var comparison := Diffusion.compare(state, result)
	assert(absf(comparison["sum_delta_c"]) < 1e-10)
	assert(comparison["valid_cells"] == 5)
	assert(comparison["rms_delta_c"] > 0.0)
	print("PASS Godot diffusion: bounds, seam, no flux, conservation")
	var proof_path := OS.get_environment("EARTHOBS_PARITY_RECIPE")
	if not proof_path.is_empty():
		var series = JSON.parse_string(FileAccess.get_file_as_string("res://sst_series.json"))
		var frame: Dictionary = series["frames"][0]
		assert(frame["month"] == "2025-01")
		var actual := Diffusion.prepare(frame["values_c"])
		var output: PackedFloat64Array = actual["initial"]
		for iteration in range(11):
			output = Diffusion.advance(actual, output, 0.14)
		var file := FileAccess.open(proof_path, FileAccess.WRITE)
		assert(file != null)
		file.store_string(JSON.stringify({
			"schema":"earthobs.browser-experiment.v1","solver":Diffusion.VERSION,
			"classification":"numerical_scenario_not_prediction","execution":"local_godot_wasm",
			"source":{"name":"NOAA ERSST v5","month":frame["month"],"sha256":frame["raw_sha256"],"units":"degC"},
			"parameters":{"coefficient":0.14,"steps":11},"diagnostics":Diffusion.compare(actual, output),
			"field_sha256":JSON.stringify(Diffusion.unpack(actual, output), "", true, true).sha256_text()
		},"",true,true))
		file.close()
	quit()
