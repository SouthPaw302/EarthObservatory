extends SceneTree

const TerrainPilot = preload("res://navigator/terrain.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var pilot := TerrainPilot.new()
	root.add_child(pilot)
	assert(pilot.available() and pilot.low.find_children("*","MeshInstance3D",true,false).size() > 0)
	assert(pilot.high.find_children("*","MeshInstance3D",true,false).size() > 0)
	pilot.enter(true)
	assert(pilot.active and pilot.high.visible and not pilot.low.visible)
	pilot.adjust(0.2,2.0)
	assert(not pilot.high.visible and pilot.low.visible)
	pilot.leave()
	assert(not pilot.active and not pilot.visible)
	print("PASS: terrain bytes, native geometry, reduced-motion arrival and detail switching")
	quit()
