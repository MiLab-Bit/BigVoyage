extends Node3D
## Standalone inspection scene for the reusable Frost Iron King asset.

var camera: Camera3D
var font: Font


func _ready() -> void:
	font = load("res://assets/fonts/YongdongHUD.otf") if ResourceLoader.exists("res://assets/fonts/YongdongHUD.otf") else null
	camera = Camera3D.new()
	camera.near = 0.3
	camera.far = 800.0
	camera.fov = 42.0
	camera.position = Vector3(37, 23, 52)
	add_child(camera)
	camera.look_at(Vector3(0, 14.5, 0), Vector3.UP)
	camera.current = true

	var world_env := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("1b2a36")
	sky_mat.sky_horizon_color = Color("6f8795")
	sky_mat.ground_bottom_color = Color("111b22")
	sky_mat.ground_horizon_color = Color("516875")
	sky_mat.sky_energy_multiplier = 0.55
	sky.sky_material = sky_mat
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.95
	env.ssao_enabled = true
	env.ssao_radius = 2.0
	env.ssao_intensity = 2.6
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_hdr_threshold = 1.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.8
	env.adjustment_contrast = 1.08
	world_env.environment = env
	add_child(world_env)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-48, 32, 0)
	key.light_color = Color("dceef8")
	key.light_energy = 1.8
	key.shadow_enabled = true
	key.directional_shadow_max_distance = 160.0
	add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, -145, 0)
	rim.light_color = Color("86d9e8")
	rim.light_energy = 0.8
	add_child(rim)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-16, 12, 20)
	fill.light_color = Color("bfe9f4")
	fill.light_energy = 12.0
	fill.omni_range = 45.0
	add_child(fill)

	# inspection plinth
	var plinth := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 19.0
	cyl.bottom_radius = 20.0
	cyl.height = 0.8
	cyl.radial_segments = 64
	var pm := StandardMaterial3D.new()
	pm.albedo_color = Color("263944")
	pm.roughness = 0.78
	pm.metallic = 0.08
	cyl.material = pm
	plinth.mesh = cyl
	plinth.position.y = -0.4
	add_child(plinth)

	var ps: PackedScene = load("res://assets/models/king_character.glb")
	var king := ps.instantiate()
	add_child(king)
	# material tuning for the standalone hero view
	for mi in king.find_children("*", "MeshInstance3D", true, false):
		var mesh_inst := mi as MeshInstance3D
		for s in range(mesh_inst.mesh.get_surface_count()):
			var mat = mesh_inst.mesh.surface_get_material(s)
			if mat is BaseMaterial3D:
				var bm := mat as BaseMaterial3D
				bm.specular = 0.34
				if bm.resource_name.contains("FaceIce"):
					bm.metallic = 0.0
					bm.roughness = 0.48
				elif bm.resource_name.contains("Crystal"):
					bm.metallic = 0.0
					bm.roughness = 0.22
				elif bm.resource_name.contains("Snow"):
					bm.metallic = 0.0
					bm.roughness = 0.95
				elif bm.resource_name.contains("ArmorDark"):
					bm.metallic = 0.42
					bm.roughness = 0.62
				else:
					bm.metallic = 0.48
					bm.roughness = 0.56

	# tiny human silhouettes for scale (1.8 m)
	for i in range(5):
		var body := MeshInstance3D.new()
		var cap := CapsuleMesh.new()
		cap.radius = 0.28
		cap.height = 1.25
		var sm := StandardMaterial3D.new()
		sm.albedo_color = Color("111b21")
		sm.roughness = 0.9
		cap.material = sm
		body.mesh = cap
		body.position = Vector3(-8 + i * 1.2, 0.95, 15 + (i % 2) * 1.5)
		add_child(body)

	var hud := CanvasLayer.new()
	add_child(hud)
	var title := Label.new()
	title.position = Vector2(54, 42)
	title.text = "霜铁之王 · IRON_UR_01 / 独立角色资产"
	title.add_theme_font_size_override("font_size", 34)
	title.add_theme_color_override("font_color", Color("e6f3f8"))
	if font:
		title.add_theme_font_override("font", font)
	hud.add_child(title)
	var sub := Label.new()
	sub.position = Vector2(56, 92)
	sub.text = "坐姿 · 冰晶冠状结构 · 寒铁鳞甲 · 无动态配件 · 唯一 UV0 + 2048 烘焙图集"
	sub.add_theme_font_size_override("font_size", 18)
	sub.add_theme_color_override("font_color", Color("8fb9c8"))
	if font:
		sub.add_theme_font_override("font", font)
	hud.add_child(sub)

	var args := OS.get_cmdline_user_args()
	if "--capture" in args:
		await get_tree().process_frame
		await get_tree().process_frame
		for i in range(20):
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var out := ProjectSettings.globalize_path("res://captures")
		for i in range(args.size()):
			if args[i].begins_with("--out="):
				out = args[i].substr(6)
		DirAccess.make_dir_recursive_absolute(out)
		var img := get_viewport().get_texture().get_image()
		img.save_png(out.path_join("10_king_asset.png"))
		print("[KingInspection] captured ", out.path_join("10_king_asset.png"))
		get_tree().quit()
