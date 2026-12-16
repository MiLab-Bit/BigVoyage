extends SceneTree
func _init():
	var ps: PackedScene = load("res://assets/models/king_character.glb")
	var root = ps.instantiate()
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = mi.mesh
		print("mesh surfaces=", m.get_surface_count())
		for s in range(m.get_surface_count()):
			var mat = m.surface_get_material(s) as BaseMaterial3D
			if mat:
				print("surf ", s, " name=", mat.resource_name, " albedo_tex=", mat.albedo_texture,
					" albedo=", mat.albedo_color, " metal=", mat.metallic, " rough=", mat.roughness,
					" emission=", mat.emission_enabled, " uv1_tri=", mat.uv1_triplanar)
			var arrays = m.surface_get_arrays(s)
			var uvs = arrays[Mesh.ARRAY_TEX_UV]
			print(" uv count=", uvs.size(), " first=", uvs[0], " ", uvs[1])
	quit()
