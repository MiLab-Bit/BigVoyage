extends Node3D
## Yongdong city + Frost Iron King — actual engine showcase / verification rig.
## Runs in Godot 4.7.1 Forward+.  Captures named cameras on demand.

const SHOTS := [
	{"name": "00_aerial_wide", "pos": Vector3(196, 158, 248), "target": Vector3(8, 8, -4), "fov": 48.0},
	{"name": "01_overview", "pos": Vector3(128, 94, 164), "target": Vector3(0, 14, -8), "fov": 50.0},
	{"name": "02_gate", "pos": Vector3(44, 19, 172), "target": Vector3(0, 13, 99), "fov": 50.0},
	{"name": "03_main_axis", "pos": Vector3(0, 7.5, 87), "target": Vector3(0, 15, -38), "fov": 58.0},
	{"name": "04_sanctuary", "pos": Vector3(45, 24, 38), "target": Vector3(0, 6, -20), "fov": 52.0},
	{"name": "05_king_hero", "pos": Vector3(36, 16, -38), "target": Vector3(0, 16, -89), "fov": 50.0},
	{"name": "06_king_contact", "pos": Vector3(24, 17, -64), "target": Vector3(9, 17, -88), "fov": 45.0},
	{"name": "07_harbor", "pos": Vector3(188, 56, 58), "target": Vector3(108, 2, -8), "fov": 50.0},
	{"name": "08_crystals", "pos": Vector3(-112, 38, 30), "target": Vector3(-55, 16, -38), "fov": 52.0},
	{"name": "09_plan_top", "pos": Vector3(0, 300, 0.001), "target": Vector3(0, 0, 0), "ortho": 252.0},
]

var camera: Camera3D
var sun: DirectionalLight3D
var env: Environment
var hud: CanvasLayer
var title_label: Label
var hint_label: Label
var current_shot := 0
var capture_all := false
var capture_dir := ""
var use_hud := false
var auto_orbit := true
var orbit_time := 0.0
var drag := false
var last_mouse := Vector2.ZERO
var manual_until_ms := 0
var zone_labels: Node3D


func _ready() -> void:
	camera = Camera3D.new()
	camera.near = 0.5
	camera.far = 2200.0
	camera.fov = 48.0
	add_child(camera)
	camera.current = true

	var city_scene: PackedScene = load("res://assets/models/yongdong_city.glb")
	if city_scene:
		var city_inst := city_scene.instantiate()
		var city_holder := get_node("City")
		city_holder.add_child(city_inst)
		print("[Yongdong] city GLB instantiated")
		tune_king_materials(city_inst)
		enable_city_collision(city_inst)
	else:
		push_error("Failed to load yongdong_city.glb")

	setup_environment()
	setup_lights()
	setup_snow()
	setup_hud()
	setup_zone_labels()

	var args := OS.get_cmdline_user_args()
	var out := ""
	for i in range(args.size()):
		if args[i] == "--all":
			capture_all = true
		elif args[i] == "--hud":
			use_hud = true
		elif args[i].begins_with("--out="):
			out = args[i].substr(6)
		elif args[i] == "--shot" and i + 1 < args.size():
			var wanted := args[i + 1]
			for j in range(SHOTS.size()):
				if SHOTS[j]["name"] == wanted or SHOTS[j]["name"].ends_with("_" + wanted):
					current_shot = j
		elif args[i].begins_with("--shot="):
			var wanted2 := args[i].substr(7)
			for j in range(SHOTS.size()):
				if SHOTS[j]["name"] == wanted2 or SHOTS[j]["name"].ends_with("_" + wanted2):
					current_shot = j
	if out == "":
		out = ProjectSettings.globalize_path("res://captures")
	capture_dir = out
	DirAccess.make_dir_recursive_absolute(capture_dir)

	apply_shot(current_shot)
	print("[Yongdong] renderer=", RenderingServer.get_video_adapter_name(),
		" method=", ProjectSettings.get_setting("rendering/renderer/rendering_method"),
		" size=", get_viewport().get_visible_rect().size)
	var city := get_node_or_null("City")
	if city:
		var mesh_instances := 0
		var surfaces := 0
		for child in city.find_children("*", "MeshInstance3D", true, false):
			mesh_instances += 1
			var mi := child as MeshInstance3D
			if mi.mesh:
				surfaces += mi.mesh.get_surface_count()
		print("[Yongdong] imported city mesh_instances=", mesh_instances, " surfaces=", surfaces)

	if capture_all:
		await run_capture_all()
	elif "--capture" in args:
		await capture_current()
		get_tree().quit()


func enable_city_collision(city_inst: Node) -> void:
	var made := 0
	for child in city_inst.find_children("*", "MeshInstance3D", true, false):
		var mi := child as MeshInstance3D
		if mi.mesh == null:
			continue
		mi.create_trimesh_collision()
		made += 1
	print("[Yongdong] trimesh collision bodies created for ", made, " mesh instances")


func setup_zone_labels() -> void:
	zone_labels = Node3D.new()
	zone_labels.name = "ZoneLabels"
	add_child(zone_labels)
	var font: Font = null
	var fp := "res://assets/fonts/YongdongHUD.otf"
	if ResourceLoader.exists(fp):
		font = load(fp)
	var specs := [
		{"text": "① 城门区  GATE", "pos": Vector3(-50, 22, 108)},
		{"text": "② 主街轴线  AXIS", "pos": Vector3(34, 9, 28)},
		{"text": "③ 环形圣所  SANCTUARY", "pos": Vector3(0, 20, -14)},
		{"text": "④ 外围防御  WALLS", "pos": Vector3(-104, 26, 10)},
		{"text": "⑤ 冻结航道 / 冰港  HARBOUR", "pos": Vector3(138, 14, -6)},
		{"text": "霜铁之王 · 半嵌北墙", "pos": Vector3(24, 40, -88)},
	]
	for spec in specs:
		var lab := Label3D.new()
		lab.text = spec["text"]
		lab.position = spec["pos"]
		lab.font_size = 64
		lab.pixel_size = 0.18
		lab.outline_size = 12
		lab.outline_modulate = Color(0.02, 0.06, 0.08, 0.95)
		lab.modulate = Color(0.86, 0.96, 1.0, 0.96)
		lab.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lab.no_depth_test = true
		lab.shaded = false
		if font:
			lab.font = font
		zone_labels.add_child(lab)
	zone_labels.visible = false


func tune_king_materials(city_inst: Node) -> void:
	# The baked atlas is intentionally matte / weathered; keep the giant
	# statue from turning into a mirror under the cold key light.
	for child in city_inst.find_children("*", "MeshInstance3D", true, false):
		var mi := child as MeshInstance3D
		if mi.mesh == null:
			continue
		for surf in range(mi.mesh.get_surface_count()):
			var mat = mi.mesh.surface_get_material(surf)
			if not (mat is BaseMaterial3D):
				continue
			var bm := mat as BaseMaterial3D
			if not bm.resource_name.contains("KingAtlas"):
				continue
			bm.specular = 0.32
			if bm.resource_name.contains("FaceIce"):
				bm.metallic = 0.0
				bm.roughness = 0.48
				bm.specular = 0.18
			elif bm.resource_name.contains("Crystal"):
				bm.metallic = 0.0
				bm.roughness = 0.24
				bm.specular = 0.45
			elif bm.resource_name.contains("Snow"):
				bm.metallic = 0.0
				bm.roughness = 0.95
				bm.specular = 0.12
			elif bm.resource_name.contains("ArmorDark"):
				bm.metallic = 0.42
				bm.roughness = 0.62
			else:
				bm.metallic = 0.48
				bm.roughness = 0.56


func setup_environment() -> void:
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var panorama_tex: Texture2D = load("res://assets/textures/polar_sky.png")
	if panorama_tex:
		var pano := PanoramaSkyMaterial.new()
		pano.panorama = panorama_tex
		sky.sky_material = pano
	else:
		var sky_mat := ProceduralSkyMaterial.new()
		sky_mat.sky_top_color = Color("31495e")
		sky_mat.sky_horizon_color = Color("a9bfcb")
		sky_mat.ground_bottom_color = Color("263844")
		sky_mat.ground_horizon_color = Color("8ba3b2")
		sky_mat.sky_energy_multiplier = 0.72
		sky_mat.sun_angle_max = 2.5
		sky.sky_material = sky_mat
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.52
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.90
	env.fog_enabled = true
	env.fog_light_color = Color("93aab9")
	env.fog_light_energy = 0.48
	env.fog_density = 0.00115
	env.fog_aerial_perspective = 0.68
	env.ssao_enabled = true
	env.ssao_radius = 2.8
	env.ssao_intensity = 3.2
	env.ssao_power = 1.7
	env.ssao_detail = 0.7
	env.glow_enabled = true
	env.glow_intensity = 0.75
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 1.0
	env.adjustment_enabled = true
	env.adjustment_brightness = 0.97
	env.adjustment_contrast = 1.12
	env.adjustment_saturation = 0.80
	we.environment = env
	add_child(we)


func setup_lights() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "Sun_ColdDaylight"
	sun.rotation_degrees = Vector3(-54, 34, 0)
	sun.light_color = Color("dcecf7")
	sun.light_energy = 1.65
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 380.0
	sun.shadow_bias = 0.035
	sun.shadow_normal_bias = 1.2
	add_child(sun)

	var fill := DirectionalLight3D.new()
	fill.name = "Fill_BlueBounce"
	fill.rotation_degrees = Vector3(-32, -138, 0)
	fill.light_color = Color("7fa9c4")
	fill.light_energy = 0.28
	fill.shadow_enabled = false
	add_child(fill)

	var rim := DirectionalLight3D.new()
	rim.name = "Rim_Ice"
	rim.rotation_degrees = Vector3(-22, 160, 0)
	rim.light_color = Color("a7e4ef")
	rim.light_energy = 0.62
	rim.shadow_enabled = false
	add_child(rim)

	add_omni("Sanctum_RuneGlow", Vector3(0, 5.5, -14), Color("63d6ee"), 55.0, 5.0)
	add_omni("Altar_CrystalGlow", Vector3(0, 8, -14), Color("9be8f4"), 30.0, 3.0)
	add_omni("King_NicheGlow", Vector3(0, 20, -78), Color("8fe4f2"), 55.0, 9.0)
	add_omni("King_FrontFillL", Vector3(-14, 16, -62), Color("c4eaf4"), 38.0, 7.0)
	add_omni("King_FrontFillR", Vector3(16, 12, -66), Color("9fdcec"), 34.0, 5.0)
	add_omni("Harbor_IceGlow", Vector3(125, 4, -10), Color("7fcfe2"), 55.0, 2.5)


func add_omni(n: String, p: Vector3, c: Color, r: float, e: float) -> void:
	var l := OmniLight3D.new()
	l.name = n
	l.position = p
	l.light_color = c
	l.omni_range = r
	l.light_energy = e
	l.shadow_enabled = false
	add_child(l)


func setup_snow() -> void:
	var snow := GPUParticles3D.new()
	snow.name = "Weather_Snow"
	snow.amount = 2200
	snow.lifetime = 16.0
	snow.preprocess = 14.0
	snow.visibility_aabb = AABB(Vector3(-180, -20, -200), Vector3(360, 120, 400))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(135, 55, 155)
	pm.direction = Vector3(0.12, -1.0, 0.06)
	pm.spread = 18.0
	pm.gravity = Vector3(0.0, -2.2, 0.0)
	pm.initial_velocity_min = 1.2
	pm.initial_velocity_max = 3.2
	pm.scale_min = 0.045
	pm.scale_max = 0.14
	pm.color = Color(0.88, 0.95, 1.0, 0.72)
	snow.process_material = pm
	var quad := QuadMesh.new()
	quad.size = Vector2(0.16, 0.16)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.92, 0.97, 1.0, 0.75)
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.billboard_keep_scale = true
	quad.material = mat
	snow.draw_pass_1 = quad
	add_child(snow)


func setup_hud() -> void:
	hud = CanvasLayer.new()
	hud.layer = 10
	add_child(hud)
	var font: Font = null
	var font_path := "res://assets/fonts/YongdongHUD.otf"
	if ResourceLoader.exists(font_path):
		font = load(font_path)
	title_label = Label.new()
	title_label.position = Vector2(48, 38)
	title_label.add_theme_font_size_override("font_size", 34)
	title_label.add_theme_color_override("font_color", Color("e8f2f6"))
	title_label.add_theme_color_override("font_shadow_color", Color(0.02, 0.05, 0.07, 0.85))
	title_label.add_theme_constant_override("shadow_offset_x", 2)
	title_label.add_theme_constant_override("shadow_offset_y", 3)
	if font:
		title_label.add_theme_font_override("font", font)
	hud.add_child(title_label)

	hint_label = Label.new()
	hint_label.position = Vector2(50, 88)
	hint_label.add_theme_font_size_override("font_size", 17)
	hint_label.add_theme_color_override("font_color", Color(0.72, 0.84, 0.90, 0.9))
	hint_label.add_theme_color_override("font_shadow_color", Color(0.02, 0.05, 0.07, 0.85))
	hint_label.add_theme_constant_override("shadow_offset_x", 1)
	hint_label.add_theme_constant_override("shadow_offset_y", 2)
	if font:
		hint_label.add_theme_font_override("font", font)
	hud.add_child(hint_label)

	var help := Label.new()
	help.position = Vector2(48, 1010)
	help.text = "1–0 切换机位   ·   鼠标拖拽环视   ·   滚轮缩放   ·   H 标题 · L 分区标注 · F12 截图"
	help.add_theme_font_size_override("font_size", 15)
	help.add_theme_color_override("font_color", Color(0.70, 0.82, 0.88, 0.75))
	if font:
		help.add_theme_font_override("font", font)
	hud.add_child(help)
	hud.visible = false


func shot_title(idx: int) -> String:
	var names := [
		"永冻城 · 全域鸟瞰  /  YONGDONG — AERIAL WIDE",
		"永冻城 · 全城总览  /  YONGDONG — OVERVIEW",
		"城门区 · 冰砌主城墙、寒铁闸门与吊桥  /  GATE DISTRICT",
		"主街中央轴线 · 南门 → 环形圣所 → 霜铁之王  /  CENTRAL AXIS",
		"圣所核心 · 环形柱廊与符文祭坛  /  SANCTUARY CORE",
		"霜铁之王 · 坐姿半嵌北墙  /  FROST IRON KING",
		"融合节点 · 甲片与城墙几何嵌合  /  WALL FUSION CONTACT",
		"冻结航道 · 冰港与船只残骸  /  FROZEN HARBOUR",
		"冰晶尖塔群  /  CRYSTAL SPIRES",
		"平面图 · 中央轴线与四分区  /  SITE PLAN — TOP",
	]
	return names[idx] if idx < names.size() else SHOTS[idx]["name"]


func apply_shot(idx: int) -> void:
	current_shot = clampi(idx, 0, SHOTS.size() - 1)
	var s: Dictionary = SHOTS[current_shot]
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL if s.has("ortho") else Camera3D.PROJECTION_PERSPECTIVE
	if s.has("ortho"):
		camera.size = float(s["ortho"])
	else:
		camera.fov = float(s["fov"])
	camera.position = s["pos"]
	var target: Vector3 = s["target"]
	if s["name"] == "09_plan_top":
		camera.rotation_degrees = Vector3(-90, 0, 0)
	else:
		camera.look_at(target, Vector3.UP)
	camera.current = true
	title_label.text = shot_title(current_shot)
	hud.visible = use_hud
	if zone_labels and not capture_all:
		zone_labels.visible = false


func _process(delta: float) -> void:
	var move := Vector3.ZERO
	if Input.is_physical_key_pressed(KEY_W):
		move -= camera.global_transform.basis.z
	if Input.is_physical_key_pressed(KEY_S):
		move += camera.global_transform.basis.z
	if Input.is_physical_key_pressed(KEY_A):
		move -= camera.global_transform.basis.x
	if Input.is_physical_key_pressed(KEY_D):
		move += camera.global_transform.basis.x
	if Input.is_physical_key_pressed(KEY_Q):
		move -= Vector3.UP
	if Input.is_physical_key_pressed(KEY_E):
		move += Vector3.UP
	if move.length() > 0.0:
		var speed := 55.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 18.0
		camera.position += move.normalized() * speed * delta
		auto_orbit = false
	if auto_orbit and not drag and Time.get_ticks_msec() > manual_until_ms and not capture_all:
		orbit_time += delta * 0.03
		# very slow drift only in overview shot, kept subtle
		if current_shot == 0:
			var s: Dictionary = SHOTS[0]
			var base: Vector3 = s["pos"]
			var target: Vector3 = s["target"]
			var off := base - target
			var a := atan2(off.x, off.z) + sin(orbit_time) * 0.06
			var r := Vector2(off.x, off.z).length()
			camera.position = target + Vector3(sin(a) * r, off.y, cos(a) * r)
			camera.look_at(target, Vector3.UP)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode >= KEY_1 and event.keycode <= KEY_9:
			auto_orbit = false
			apply_shot(int(event.keycode - KEY_1))
		elif event.keycode == KEY_0:
			auto_orbit = false
			apply_shot(9)
		elif event.keycode == KEY_H:
			use_hud = not use_hud
			hud.visible = use_hud
		elif event.keycode == KEY_L:
			if zone_labels:
				zone_labels.visible = not zone_labels.visible
		elif event.keycode == KEY_F12:
			capture_current()
		elif event.keycode == KEY_ESCAPE:
			get_tree().quit()
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			drag = event.pressed
			last_mouse = event.position
			if drag:
				auto_orbit = false
				manual_until_ms = Time.get_ticks_msec() + 8000
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			camera.position = camera.position.lerp(SHOTS[current_shot]["target"], 0.12)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			camera.position = camera.position.lerp(SHOTS[current_shot]["target"], -0.12)
	if event is InputEventMouseMotion and drag:
		var rel: Vector2 = event.position - last_mouse
		last_mouse = event.position
		var s: Dictionary = SHOTS[current_shot]
		var target: Vector3 = s["target"]
		var off: Vector3 = camera.position - target
		var yaw: float = -rel.x * 0.005
		var pitch: float = -rel.y * 0.004
		var basis := Basis(Vector3.UP, yaw)
		off = basis * off
		off = off.rotated(camera.right, pitch)
		camera.position = target + off
		camera.look_at(target, Vector3.UP)


func wait_frames(n: int) -> void:
	for i in range(n):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw


func capture_current() -> void:
	await wait_frames(12)
	var img := get_viewport().get_texture().get_image()
	var path := capture_dir.path_join(SHOTS[current_shot]["name"] + ".png")
	var err := img.save_png(path)
	print("[Yongdong] capture ", path, " err=", err, " size=", img.get_size())


func run_capture_all() -> void:
	for i in range(SHOTS.size()):
		apply_shot(i)
		await wait_frames(18)
		var img := get_viewport().get_texture().get_image()
		var path := capture_dir.path_join(SHOTS[i]["name"] + ".png")
		var err := img.save_png(path)
		print("[Yongdong] capture ", path, " err=", err)
	# annotated overview + plan as separate evidence images
	apply_shot(0)
	zone_labels.visible = true
	await wait_frames(18)
	var img2 := get_viewport().get_texture().get_image()
	var p2 := capture_dir.path_join("01_overview_zones.png")
	img2.save_png(p2)
	print("[Yongdong] capture ", p2)

	apply_shot(9)
	zone_labels.visible = true
	await wait_frames(18)
	var img3 := get_viewport().get_texture().get_image()
	var p3 := capture_dir.path_join("09_plan_top_zones.png")
	img3.save_png(p3)
	print("[Yongdong] capture ", p3)

	use_hud = true
	apply_shot(0)
	zone_labels.visible = false
	await wait_frames(18)
	var img4 := get_viewport().get_texture().get_image()
	var p4 := capture_dir.path_join("01_overview_hud.png")
	img4.save_png(p4)
	print("[Yongdong] capture ", p4)
	write_validation_json()
	get_tree().quit()


func write_validation_json() -> void:
	var info := {
		"engine": "Godot " + Engine.get_version_info().get("string", ""),
		"engine_version": Engine.get_version_info(),
		"renderer": RenderingServer.get_video_adapter_name(),
		"render_method": ProjectSettings.get_setting("rendering/renderer/rendering_method"),
		"viewport": [get_viewport().get_visible_rect().size.x, get_viewport().get_visible_rect().size.y],
		"frames_rendered": Engine.get_frames_drawn(),
		"draw_calls_last_frame": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"primitives_last_frame": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"video_mem_used_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0,
		"shots": SHOTS.map(func(s): return s["name"]),
	}
	var f := FileAccess.open(capture_dir.path_join("engine_validation.json"), FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(info, "  "))
		f.close()
