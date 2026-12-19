extends SceneTree

const Navigator = preload("res://navigator/space.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var scene := Navigator.new()
	root.add_child(scene)
	assert(scene.available().gaia and scene.available().roman and scene.available().star_ids.size() == 106)
	var gaia := scene.travel_to("gaia", true)
	assert(gaia.status == "shown" and gaia.count >= 64)
	var near := scene.select_sample(1)
	var far := scene.select_sample(-1)
	assert(near.source_id == far.source_id and near.distance_pc < gaia.distance_pc and gaia.distance_pc < far.distance_pc)
	assert(scene.select_sample(5).is_empty())
	var another: String = scene.available().star_ids.filter(func(id): return id != gaia.source_id)[0]
	assert(scene.choose_star(another,true).source_id == another and scene.select_sample(0).source_id == another)
	assert(scene.choose_star("unknown",true).is_empty())
	var roman := scene.travel_to("roman",true)
	assert(roman.ra == 50.67375 and roman.dec < -37.0 and scene.candidate.visible == false and scene.stars.visible == false)
	assert(scene.select_sample(0).is_empty())
	assert(scene.travel_to("earth",true).status == "shown" and not scene.visible)
	print("PASS Navigator: restored Gaia sample, same-source alternatives, angular Roman target, and Earth return")
	quit()
