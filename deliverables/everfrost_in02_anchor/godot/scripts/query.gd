extends SceneTree

func _init():
	for cls in ["Environment", "ProceduralSkyMaterial"]:
		print("=== ", cls)
		for p in ClassDB.class_get_property_list(cls):
			var n: String = p.get("name", "")
			if n in ["background_mode","sky","ambient_light_source","ambient_light_color","ambient_light_energy","reflected_light_source","tonemap_mode","tonemap_exposure","fog_enabled","fog_light_color","fog_light_energy","fog_density","fog_height","fog_height_density","fog_aerial_perspective","volumetric_fog_enabled","volumetric_fog_density","volumetric_fog_albedo","ssao_enabled","ssao_radius","ssao_intensity","ssao_power","ssao_detail","glow_enabled","glow_intensity","glow_bloom","glow_hdr_threshold","adjustment_enabled","adjustment_saturation","adjustment_contrast","adjustment_brightness","sky_top_color","sky_horizon_color","ground_bottom_color","ground_horizon_color","sun_angle_max","sun_curve","sky_energy_multiplier"]:
				print(n, " type=", p.get("type"), " hint=", p.get("hint_string"))
	quit()
