extends RefCounted
# No-flux boundaries and a periodic longitude seam, matching the Python solver.
# The browser uses a narrower step limit to keep a mobile device responsive.
const VERSION := "earthobs.godot_masked_diffusion.v1"
const MAX_STEPS := 32

static func parameters_ok(coefficient: Variant, steps: Variant) -> bool:
	if not (coefficient is float or coefficient is int) or not (steps is float or steps is int):
		return false
	return is_finite(float(coefficient)) and float(coefficient) >= 0.0 and float(coefficient) <= 0.24 and float(steps) >= 1.0 and float(steps) <= MAX_STEPS and floor(float(steps)) == float(steps)

static func prepare(values: Array) -> Dictionary:
	if values.size() < 3 or not values.front() is Array:
		return {}
	var height := values.size()
	var width: int = values.front().size()
	if width < 3 or width * height > 200000:
		return {}
	var initial := PackedFloat64Array()
	var index := PackedInt32Array()
	initial.resize(width * height)
	for y in range(height):
		if not values[y] is Array or values[y].size() != width:
			return {}
		for x in range(width):
			var p := y * width + x
			var value: Variant = values[y][x]
			if value == null:
				initial[p] = NAN
				continue
			if not (value is float or value is int) or not is_finite(float(value)) or value < -3 or value > 45:
				return {}
			initial[p] = float(value)
			index.append(p)
	if index.is_empty():
		return {}
	return {"initial":initial,"indices":index,"width":width,"height":height}

static func advance(state: Dictionary, old: PackedFloat64Array, coefficient: float) -> PackedFloat64Array:
	var width: int = state["width"]
	var current := old.duplicate()
	for p in state["indices"]:
		var column: int = p % width
		var base: float = old[p]
		var left := old[p + (-1 if column > 0 else width - 1)]
		var right := old[p + (1 if column < width - 1 else 1 - width)]
		var change := 0.0
		if not is_nan(left):
			change += left - base
		if not is_nan(right):
			change += right - base
		if p >= width and not is_nan(old[p - width]):
			change += old[p - width] - base
		if p + width < old.size() and not is_nan(old[p + width]):
			change += old[p + width] - base
		current[p] = base + coefficient * change
	return current

static func compare(state: Dictionary, result: PackedFloat64Array) -> Dictionary:
	var start: PackedFloat64Array = state["initial"]
	var squared := 0.0
	var largest := 0.0
	var sum_delta := 0.0
	var peak_change := -1
	for p in state["indices"]:
		var delta: float = result[p] - start[p]
		squared += delta * delta
		sum_delta += delta
		if absf(delta) > largest:
			largest = absf(delta)
			peak_change = p
	var count: int = state["indices"].size()
	return {"valid_cells":count,"rms_delta_c":sqrt(squared / count),"max_abs_delta_c":largest,"sum_delta_c":sum_delta,"peak_index":peak_change}

static func unpack(state: Dictionary, field: PackedFloat64Array) -> Array:
	var rows: Array = []
	var width: int = state["width"]
	for y in range(int(state["height"])):
		var row: Array = []
		for x in range(width):
			var item := field[y * width + x]
			row.append(null if is_nan(item) else item)
		rows.append(row)
	return rows
