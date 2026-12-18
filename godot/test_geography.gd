extends SceneTree
const Earth = preload("res://earth.gd")
func _initialize() -> void:
	var ok := Earth.geographic(0,0).is_equal_approx(Vector3.RIGHT)
	ok = ok and Earth.geographic(90,0).is_equal_approx(Vector3.UP)
	ok = ok and Earth.geographic(0,90).is_equal_approx(Vector3.FORWARD)
	ok = ok and Earth.geographic(0,180).is_equal_approx(Vector3.LEFT)
	print("Geographic coordinate checks: ", ok)
	quit(0 if ok else 1)
