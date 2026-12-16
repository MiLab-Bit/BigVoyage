extends SceneTree
func _init():
	var ps: PackedScene = load("res://assets/models/yongdong_city.glb")
	var root = ps.instantiate()
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = mi.mesh
		for s in range(m.get_surface_count()):
			var mat = m.surface_get_material(s)
			if mat is BaseMaterial3D:
				var bm = mat as BaseMaterial3D
				if bm.resource_name.contains("Rune") or bm.resource_name.contains("King") or s == 0:
					print("SURF ", s, " mat=", bm.resource_name,
						" emission=", bm.emission_enabled,
						" energy=", bm.emission_energy_multiplier,
						" emtex=", bm.emission_texture,
						" albedo=", bm.albedo_color,
						" metallic=", bm.metallic,
						" rough=", bm.roughness)
			else:
				print("mat type ", mat)
	quit()
