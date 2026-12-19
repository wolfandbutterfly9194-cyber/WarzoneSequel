extends StaticBody3D

signal construction_completed(refinery: Node3D)

const RefineryScene = preload("res://assets/models/buildings/exotic_refinery.glb")
const CargoDroneScript = preload("res://scripts/units/NanitiumCargoDrone.gd")

@export var start_built: bool = false
var is_constructed: bool = false
var build_progress: float = 0.0
var holo_ghost: Node3D = null

var visual_root: Node3D
var door_left: Node3D
var door_right: Node3D
var radar_dish: Node3D
var pit_ore_pile: Node3D
var annex_cargo_door: Node3D
var annex_door_closed_x: float = 0.0
var cargo_door_open: bool = false
var cargo_door_slide: float = 0.0

var tank_meshes: Array[MeshInstance3D] = []
var tank_mats: Array[ShaderMaterial] = []
var tank_levels: Array[float] = [0.0, 0.0, 0.0]
const MAX_TANK_CAP: float = 300.0
var active_fill_tank: int = 0
var is_draining_tanks: bool = false
var drain_timer: float = 0.0
var post_drain_wait: float = 0.0
var dome_hinge_l: Node3D
var dome_hinge_r: Node3D
var dome_open: bool = false
var dome_open_amt: float = 0.0

var doors_open_amount: float = 0.0
var is_unloading: bool = false
var is_smelting: bool = false
var stored_raw_ore: float = 0.0
const MAX_PIT_ORE: float = 300.0

var chimney_smoke: CPUParticles3D
var aux_smokes: Array[CPUParticles3D] = []
var pit_light: OmniLight3D
var gantry_lasers: Array[MeshInstance3D] = []
var gantry_sockets: Array[Node3D] = []
var laser_hotspot: MeshInstance3D
var smelt_sparks: CPUParticles3D
var smelt_haze: CPUParticles3D

func _ready() -> void:
	add_to_group("refineries")
	add_to_group("exotic_refineries")
	add_to_group("buildings")
	visual_root = RefineryScene.instantiate()
	visual_root.scale = Vector3(1.22, 1.22, 1.22)
	add_child(visual_root)

	door_left = visual_root.find_child("HexDoor_L", true, false) as Node3D
	door_right = visual_root.find_child("HexDoor_R", true, false) as Node3D
	radar_dish = visual_root.find_child("Ref_RadarDish", true, false) as Node3D
	pit_ore_pile = visual_root.find_child("Pit_OrePile", true, false) as Node3D
	annex_cargo_door = visual_root.find_child("Ref_AnnexCargoDoor", true, false) as Node3D
	if annex_cargo_door:
		annex_door_closed_x = annex_cargo_door.position.x

	if pit_ore_pile:
		pit_ore_pile.visible = false
	var rsh := Shader.new()
	rsh.code = "shader_type spatial;\nrender_mode cull_disabled;\nvarying vec3 wpos;\nvoid vertex() {\n\twpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;\n}\nvec2 rot2(vec2 p, float a) {\n\tfloat c = cos(a), s = sin(a);\n\treturn mat2(vec2(c, -s), vec2(s, c)) * p;\n}\nfloat fbm_swirl(vec2 p, float t) {\n\tfloat v = 0.0;\n\tfloat amp = 0.5;\n\tfor (int i = 0; i < 4; i++) {\n\t\tp = rot2(p * 1.95, 0.72 + float(i) * 0.35) + vec2(t * 0.35, -t * 0.28);\n\t\tv += amp * (sin(p.x + cos(p.y * 1.2 + t * 0.6)) * 0.5 + 0.5);\n\t\tamp *= 0.52;\n\t}\n\treturn v;\n}\nvoid fragment() {\n\tvec2 p = wpos.xz * 1.65;\n\tfloat t = TIME * 0.85;\n\tvec2 q = vec2(fbm_swirl(p + vec2(0.0, 0.0), t), fbm_swirl(p + vec2(4.3, 1.7), -t * 0.8));\n\tvec2 r = vec2(fbm_swirl(p + q * 2.4 + vec2(1.9, 8.2), t * 1.1), fbm_swirl(p + q * 2.4 + vec2(7.4, 3.1), -t * 0.9));\n\tfloat flow = fbm_swirl(p + r * 2.6, t * 0.7);\n\tfloat shift = sin(TIME * 0.45 + q.x * 3.1) * 0.5 + 0.5;\n\tvec3 c_obsidian = vec3(0.03, 0.015, 0.07);\n\tvec3 c_violet = vec3(0.58, 0.12, 0.96);\n\tvec3 c_cyan = vec3(0.08, 0.74, 1.00);\n\tvec3 c_amber = vec3(0.95, 0.58, 0.14);\n\tvec3 mix1 = mix(c_violet, c_cyan, smoothstep(0.25, 0.78, q.y * 0.65 + shift * 0.35));\n\tvec3 mix2 = mix(mix1, c_amber, smoothstep(0.68, 0.92, r.x * flow * 1.45));\n\tfloat bright = smoothstep(0.32, 0.86, flow);\n\tALBEDO = mix(c_obsidian, mix2 * 0.35, bright);\n\tEMISSION = mix2 * (0.45 + pow(bright, 1.6) * 1.65);\n\tROUGHNESS = 0.12;\n\tMETALLIC = 0.45;\n}\n"
	var rmat := ShaderMaterial.new()
	rmat.shader = rsh
	var hex_liq_mi := MeshInstance3D.new()
	var hex_liq := CylinderMesh.new()
	hex_liq.top_radius = 2.42
	hex_liq.bottom_radius = 1.98
	hex_liq.height = 1.65
	hex_liq.radial_segments = 6
	hex_liq_mi.mesh = hex_liq
	hex_liq_mi.material_override = rmat
	hex_liq_mi.position = Vector3(0.0, -2.55, 3.225)
	hex_liq_mi.rotation.y = deg_to_rad(30.0)
	hex_liq_mi.visible = false
	visual_root.add_child(hex_liq_mi)
	pit_ore_pile = hex_liq_mi

	pit_light = OmniLight3D.new()
	pit_light.light_color = Color(0.25, 0.85, 1.0)
	pit_light.light_energy = 1.4
	pit_light.omni_range = 12.0
	pit_light.position = Vector3(0.0, 1.2, 3.225)
	visual_root.add_child(pit_light)

	setup_gantry_lasers()
	dome_hinge_l = visual_root.find_child("Ref_DomeHinge_L", true, false) as Node3D
	dome_hinge_r = visual_root.find_child("Ref_DomeHinge_R", true, false) as Node3D

	var tank_sh := Shader.new()
	tank_sh.code = "shader_type spatial;\nrender_mode cull_back;\nuniform float fill_level = 0.0;\nvoid fragment() {\n\tfloat h_norm = clamp(1.0 - UV.y, 0.0, 1.0);\n\tfloat meniscus = smoothstep(fill_level + 0.02, fill_level - 0.02, h_norm) * step(0.005, fill_level);\n\tfloat fres = pow(1.0 - abs(dot(NORMAL, VIEW)), 2.2);\n\tfloat u = UV.x * 6.28318;\n\tfloat v = UV.y * 4.0;\n\tfloat swirl1 = sin(u * 2.0 + v * 5.0 - TIME * 2.8) * 0.5 + 0.5;\n\tfloat swirl2 = cos(-u * 3.0 + v * 7.0 - TIME * 3.6) * 0.5 + 0.5;\n\tfloat eddies = sin(u * 5.0 - v * 9.0 + TIME * 4.2) * 0.5 + 0.5;\n\tfloat core_turb = pow(swirl1 * swirl2, 1.3) * 0.75 + eddies * 0.25;\n\tvec3 deep_teal = vec3(0.03, 0.24, 0.42);\n\tvec3 mid_cyan = vec3(0.10, 0.68, 0.92);\n\tvec3 hot_arc = vec3(0.65, 0.96, 1.00);\n\tvec3 liq_col = mix(deep_teal, mid_cyan, core_turb) + hot_arc * pow(core_turb, 2.6) * 0.85;\n\tvec3 glass_col = vec3(0.04, 0.08, 0.12);\n\tALBEDO = mix(glass_col, liq_col * 0.55, meniscus);\n\tEMISSION = mix(vec3(0.04, 0.16, 0.24) * fres, (liq_col * (1.25 + core_turb * 1.4)) + hot_arc * fres * 0.65, meniscus);\n\tROUGHNESS = 0.12;\n\tMETALLIC = 0.20;\n}\n"
	for ti in range(3):
		var tk := visual_root.find_child("Refinery_PlasmaTank_" + str(ti), true, false) as MeshInstance3D
		if tk:
			var tmat := ShaderMaterial.new()
			tmat.shader = tank_sh
			tmat.set_shader_parameter("fill_level", 0.0)
			tk.material_override = tmat
			tank_meshes.append(tk)
			tank_mats.append(tmat)

	var b_win := visual_root.find_child("Refinery_BridgeWindow", true, false) as MeshInstance3D
	if b_win:
		var wsh := Shader.new()
		wsh.code = "shader_type spatial;\nrender_mode unshaded;\nvoid fragment() {\n\tfloat scan_pos = sin(TIME * 1.35) * 0.42 + 0.5;\n\tfloat dist = abs(UV.x - scan_pos);\n\tfloat core = smoothstep(0.065, 0.0, dist);\n\tfloat trail = smoothstep(0.24, 0.0, dist) * 0.55;\n\tfloat v_mask = smoothstep(0.0, 0.22, UV.y) * smoothstep(1.0, 0.78, UV.y);\n\tfloat grille = sin(UV.x * 90.0) * 0.08 + 0.92;\n\tvec3 dark_glass = vec3(0.05, 0.01, 0.01);\n\tvec3 red_glow = vec3(1.0, 0.08, 0.04) * (core * 2.4 + trail) * v_mask * grille;\n\tALBEDO = dark_glass + red_glow;\n}\n"
		var wmat := ShaderMaterial.new()
		wmat.shader = wsh
		b_win.material_override = wmat
	setup_chimney_particles()

	if start_built:
		var terrain_init := get_tree().current_scene.get_node_or_null("DesertTerrain")
		if terrain_init and terrain_init.has_method("flatten_building_pad"):
			terrain_init.flatten_building_pad(global_position + Vector3(2.1, 0, 0), Vector2(10.8, 9.2), 5.0, Vector2(-2.1, 3.93), 3.25, 2.85)
		is_constructed = true
		build_progress = 1.0
		visual_root.visible = true
	else:
		is_constructed = false
		build_progress = 0.0
		setup_blueprint_visuals()

func setup_gantry_lasers() -> void:
	var sh := Shader.new()
	sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nvoid fragment() {\n\tfloat v = 1.0 - UV.y;\n\tfloat fresnel = pow(abs(dot(NORMAL, VIEW)), 1.6);\n\tfloat plasma_ripples = sin(v * 48.0 - TIME * 42.0) * 0.5 + 0.5;\n\tfloat shock_ring = pow(max(0.0, sin(v * 16.0 - TIME * 26.0)), 6.0);\n\tfloat ends = smoothstep(0.0, 0.02, v) * smoothstep(1.0, 0.96, v);\n\tvec3 outer_crimson = vec3(0.95, 0.04, 0.12) * (0.85 + plasma_ripples * 0.65);\n\tvec3 inner_core = vec3(1.0, 0.78, 0.80) * pow(fresnel, 2.2) * 2.8;\n\tvec3 pulse_flare = vec3(1.0, 0.25, 0.15) * shock_ring * 2.2;\n\tALBEDO = (outer_crimson + inner_core + pulse_flare) * ends;\n\tALPHA = ends * clamp(0.42 + fresnel * 0.58 + shock_ring * 0.35, 0.0, 1.0);\n}\n"
	var smat := ShaderMaterial.new()
	smat.shader = sh
	for side in ["L", "R"]:
		var sock := visual_root.find_child("Socket_RefLaser_" + side, true, false) as Node3D
		if sock:
			gantry_sockets.append(sock)
			var beam := MeshInstance3D.new()
			var cm := CylinderMesh.new()
			cm.top_radius = 0.026
			cm.bottom_radius = 0.038
			cm.height = 1.0
			cm.radial_segments = 24
			cm.cap_top = false
			cm.cap_bottom = false
			beam.mesh = cm
			beam.material_override = smat
			beam.visible = false
			get_tree().current_scene.add_child(beam)
			gantry_lasers.append(beam)

	laser_hotspot = MeshInstance3D.new()
	var hqm := QuadMesh.new()
	hqm.size = Vector2(0.85, 0.85)
	var hsh := Shader.new()
	hsh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nvoid fragment() {\n\tvec2 d = (UV - vec2(0.5)) * 2.0;\n\tfloat r = length(d);\n\tfloat glow = exp(-r * r * 5.5);\n\tfloat ring = smoothstep(0.48, 0.54, r) * (1.0 - smoothstep(0.54, 0.66, r)) * (0.5 + 0.5 * sin(TIME * 24.0));\n\tALBEDO = vec3(1.0, 0.16, 0.14) * glow * 3.2 + vec3(1.0, 0.82, 0.85) * pow(glow, 3.0) * 3.5 + vec3(1.0, 0.22, 0.12) * ring * 1.6;\n\tALPHA = clamp(glow + ring * 0.6, 0.0, 1.0);\n}\n"
	var hmat := ShaderMaterial.new()
	hmat.shader = hsh
	hqm.material = hmat
	laser_hotspot.mesh = hqm
	laser_hotspot.rotation_degrees.x = -90.0
	laser_hotspot.visible = false
	get_tree().current_scene.add_child(laser_hotspot)

	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for py in range(64):
		for px in range(64):
			var dx := (px - 31.5) / 31.5
			var dy := (py - 31.5) / 31.5
			var dist := sqrt(dx * dx + dy * dy)
			var a := clampf(pow(1.0 - smoothstep(0.05, 0.95, dist), 2.4), 0.0, 1.0)
			img.set_pixel(px, py, Color(1.0, 1.0, 1.0, a))
	var soft_tex := ImageTexture.create_from_image(img)

	var sp_mat := StandardMaterial3D.new()
	sp_mat.albedo_texture = soft_tex
	sp_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sp_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	sp_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sp_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	sp_mat.vertex_color_use_as_albedo = true
	var sp_qm := QuadMesh.new()
	sp_qm.size = Vector2(0.085, 0.085)
	sp_qm.material = sp_mat

	var sp_grad := Gradient.new()
	sp_grad.set_color(0, Color(1.0, 0.92, 0.85, 1.0))
	sp_grad.add_point(0.35, Color(1.0, 0.22, 0.14, 0.95))
	sp_grad.set_color(1, Color(0.65, 0.05, 0.10, 0.0))

	smelt_sparks = CPUParticles3D.new()
	smelt_sparks.amount = 64
	smelt_sparks.lifetime = 0.55
	smelt_sparks.explosiveness = 0.15
	smelt_sparks.direction = Vector3(0, 1, 0)
	smelt_sparks.spread = 68.0
	smelt_sparks.initial_velocity_min = 2.2
	smelt_sparks.initial_velocity_max = 4.8
	smelt_sparks.gravity = Vector3(0, -6.5, 0)
	smelt_sparks.emitting = false
	smelt_sparks.mesh = sp_qm
	smelt_sparks.color_ramp = sp_grad
	get_tree().current_scene.add_child(smelt_sparks)

	var hz_mat := StandardMaterial3D.new()
	hz_mat.albedo_texture = soft_tex
	hz_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	hz_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	hz_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hz_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	hz_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	hz_mat.vertex_color_use_as_albedo = true
	var hz_qm := QuadMesh.new()
	hz_qm.size = Vector2(1.85, 1.85)
	hz_qm.material = hz_mat

	var hz_grad := Gradient.new()
	hz_grad.set_color(0, Color(0.85, 0.12, 0.25, 0.0))
	hz_grad.add_point(0.30, Color(0.95, 0.16, 0.22, 0.22))
	hz_grad.add_point(0.70, Color(0.55, 0.14, 0.78, 0.14))
	hz_grad.set_color(1, Color(0.25, 0.10, 0.45, 0.0))

	smelt_haze = CPUParticles3D.new()
	smelt_haze.amount = 22
	smelt_haze.lifetime = 1.85
	smelt_haze.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	smelt_haze.emission_sphere_radius = 1.15
	smelt_haze.direction = Vector3(0, 1, 0)
	smelt_haze.spread = 22.0
	smelt_haze.initial_velocity_min = 0.65
	smelt_haze.initial_velocity_max = 1.35
	smelt_haze.gravity = Vector3(0, 0.25, 0)
	smelt_haze.emitting = false
	smelt_haze.mesh = hz_qm
	smelt_haze.color_ramp = hz_grad
	get_tree().current_scene.add_child(smelt_haze)

func deposit_raw_ore(amount: float) -> void:
	stored_raw_ore = minf(MAX_PIT_ORE, stored_raw_ore + amount)
	update_pit_ore_visual()

func begin_laser_smelting() -> void:
	is_unloading = false
	if stored_raw_ore > 0.5:
		is_smelting = true

func update_pit_ore_visual() -> void:
	if not pit_ore_pile:
		return
	var ratio := clampf(stored_raw_ore / MAX_PIT_ORE, 0.0, 1.0)
	pit_ore_pile.visible = ratio > 0.005
	pit_ore_pile.scale = Vector3.ONE
	pit_ore_pile.position.y = lerpf(-2.55, -1.05, ratio)

func start_as_blueprint() -> void:
	start_built = false
	is_constructed = false
	build_progress = 0.0
	if visual_root:
		setup_blueprint_visuals()

func setup_blueprint_visuals() -> void:
	visual_root.visible = false
	if is_instance_valid(holo_ghost):
		return
	holo_ghost = RefineryScene.instantiate()
	holo_ghost.scale = Vector3(1.22, 1.22, 1.22)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.20, 0.88, 1.0, 0.16)
	mat.emission_enabled = true
	mat.emission = Color(0.18, 0.82, 1.0)
	mat.emission_energy_multiplier = 1.15
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for m in holo_ghost.find_children("*", "MeshInstance3D", true, false):
		(m as MeshInstance3D).material_override = mat
	add_child(holo_ghost)

func is_built() -> bool:
	return is_constructed

func cancel_blueprint() -> void:
	if is_constructed:
		return
	if is_instance_valid(holo_ghost):
		holo_ghost.queue_free()
	queue_free()

func advance_construction(delta: float) -> bool:
	if is_constructed:
		return true
	build_progress += delta * 0.34
	if is_instance_valid(holo_ghost):
		holo_ghost.scale.y = lerpf(0.25, 1.0, build_progress)
	if build_progress >= 1.0:
		is_constructed = true
		visual_root.visible = true
		if is_instance_valid(holo_ghost):
			holo_ghost.queue_free()
			holo_ghost = null
		construction_completed.emit(self)
		return true
	return false

func setup_chimney_particles() -> void:
	var sock := visual_root.find_child("Socket_Chimney", true, false) as Node3D
	if not sock:
		return
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for py in range(64):
		for px in range(64):
			var dx := (px - 31.5) / 31.5
			var dy := (py - 31.5) / 31.5
			var d := sqrt(dx * dx + dy * dy)
			var wisp := clampf(1.0 - smoothstep(0.15, 0.95, d), 0.0, 1.0)
			var swirl := 0.78 + 0.22 * sin(px * 0.28 + cos(py * 0.24) * 2.0)
			img.set_pixel(px, py, Color(0.22, 0.38, 0.54, pow(wisp, 2.6) * swirl * 0.24))
	var smoke_tex := ImageTexture.create_from_image(img)

	var smat := StandardMaterial3D.new()
	smat.albedo_texture = smoke_tex
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	smat.vertex_color_use_as_albedo = true

	var qm := QuadMesh.new()
	qm.size = Vector2(3.1, 3.1)
	qm.material = smat

	var curve := Curve.new()
	curve.add_point(Vector2(0.0, 0.45))
	curve.add_point(Vector2(0.45, 1.35))
	curve.add_point(Vector2(1.0, 2.25))

	var grad := Gradient.new()
	grad.set_color(0, Color(0.45, 0.62, 0.78, 0.0))
	grad.add_point(0.18, Color(0.42, 0.58, 0.74, 0.82))
	grad.set_color(1, Color(0.32, 0.46, 0.60, 0.0))

	chimney_smoke = CPUParticles3D.new()
	chimney_smoke.amount = 95
	chimney_smoke.lifetime = 4.2
	chimney_smoke.direction = Vector3(0, 1, 0)
	chimney_smoke.spread = 22.0
	chimney_smoke.initial_velocity_min = 1.6
	chimney_smoke.initial_velocity_max = 3.0
	chimney_smoke.gravity = Vector3(0.42, 0.22, 0.18)
	chimney_smoke.scale_amount_curve = curve
	chimney_smoke.color_ramp = grad
	chimney_smoke.mesh = qm
	chimney_smoke.emitting = false
	sock.add_child(chimney_smoke)

	var nanite_mat := StandardMaterial3D.new()
	nanite_mat.albedo_color = Color(0.35, 0.92, 1.0, 0.95)
	nanite_mat.emission_enabled = true
	nanite_mat.emission = Color(0.22, 0.88, 1.0)
	nanite_mat.emission_energy_multiplier = 4.2
	var nm := SphereMesh.new()
	nm.radius = 0.016
	nm.height = 0.032
	nm.radial_segments = 6
	nm.rings = 3
	nm.material = nanite_mat

	var nanites := CPUParticles3D.new()
	nanites.amount = 110
	nanites.lifetime = 3.4
	nanites.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	nanites.emission_sphere_radius = 0.75
	nanites.direction = Vector3(0, 1, 0)
	nanites.spread = 32.0
	nanites.initial_velocity_min = 1.4
	nanites.initial_velocity_max = 3.1
	nanites.gravity = Vector3(0.45, 0.15, 0.20)
	nanites.tangential_accel_min = 1.2
	nanites.tangential_accel_max = 2.6
	nanites.mesh = nm
	nanites.emitting = false
	sock.add_child(nanites)
	aux_smokes.append(nanites)

	var aux_qm := QuadMesh.new()
	aux_qm.size = Vector2(1.15, 1.15)
	aux_qm.material = smat

	for aux_name in ["Socket_AuxChimney_0", "Socket_AuxChimney_1"]:
		var asock := visual_root.find_child(aux_name, true, false) as Node3D
		if asock:
			var asm := chimney_smoke.duplicate() as CPUParticles3D
			asm.mesh = aux_qm
			asm.initial_velocity_min = 0.9
			asm.initial_velocity_max = 1.8
			asm.emitting = false
			asock.add_child(asm)
			aux_smokes.append(asm)

			var anan := nanites.duplicate() as CPUParticles3D
			anan.emission_sphere_radius = 0.24
			anan.initial_velocity_min = 0.9
			anan.initial_velocity_max = 1.9
			anan.emitting = false
			asock.add_child(anan)
			aux_smokes.append(anan)

func set_unloading_active(active: bool) -> void:
	is_unloading = active

func get_dock_world_pos() -> Vector3:
	var sock := visual_root.find_child("Socket_Dock", true, false) as Node3D
	return sock.global_position if sock else global_position + Vector3(0, 0, 3.06)

func get_approach_world_pos() -> Vector3:
	var sock := visual_root.find_child("Socket_Approach", true, false) as Node3D
	return sock.global_position if sock else global_position + Vector3(0, 0, 11.7)

func _process(delta: float) -> void:
	if not is_constructed:
		return
	if radar_dish:
		radar_dish.rotate_y(0.9 * delta)
	var target_open := 1.0 if (is_unloading or is_smelting) else 0.0
	doors_open_amount = move_toward(doors_open_amount, target_open, 1.5 * delta)
	if door_left:
		door_left.rotation.z = doors_open_amount * deg_to_rad(108.0)
	if door_right:
		door_right.rotation.z = -doors_open_amount * deg_to_rad(108.0)

	dome_open_amt = move_toward(dome_open_amt, 1.0 if dome_open else 0.0, 1.5 * delta)
	if dome_hinge_l:
		dome_hinge_l.rotation.z = dome_open_amt * deg_to_rad(78.0)
	if dome_hinge_r:
		dome_hinge_r.rotation.z = -dome_open_amt * deg_to_rad(78.0)

	if is_draining_tanks:
		drain_timer -= delta
		var frac := clampf(drain_timer / 8.0, 0.0, 1.0)
		for ti in range(3):
			tank_levels[ti] = frac * MAX_TANK_CAP
			if ti < tank_mats.size():
				tank_mats[ti].set_shader_parameter("fill_level", frac)
		if drain_timer <= 0.0:
			is_draining_tanks = false
			active_fill_tank = 0
			for ti in range(3):
				tank_levels[ti] = 0.0
				if ti < tank_mats.size():
					tank_mats[ti].set_shader_parameter("fill_level", 0.0)
			post_drain_wait = 5.0

	if post_drain_wait > 0.0:
		post_drain_wait -= delta
		if post_drain_wait <= 1.2:
			dome_open = true
		if post_drain_wait <= 0.0:
			post_drain_wait = 0.0
			dispatch_flatbed_delivery()

	if is_smelting and doors_open_amount > 0.75:
		var t_sweep := Time.get_ticks_msec() * 0.0032
		var sweep_off := Vector3(cos(t_sweep) * 0.58, 0.0, sin(t_sweep * 1.35) * 0.58)
		var ore_surface_y := (pit_ore_pile.global_position.y + 0.825) if pit_ore_pile else (global_position.y - 1.35)
		var pit_target := Vector3(global_position.x + sweep_off.x, ore_surface_y, global_position.z + 3.93 + sweep_off.z)
		if laser_hotspot:
			laser_hotspot.visible = true
			laser_hotspot.global_position = pit_target + Vector3(0, 0.03, 0)
			laser_hotspot.rotate_y(8.0 * delta)
		if smelt_sparks:
			smelt_sparks.global_position = pit_target + Vector3(0, 0.05, 0)
			smelt_sparks.emitting = true
		if smelt_haze:
			smelt_haze.global_position = Vector3(global_position.x, ore_surface_y + 0.25, global_position.z + 3.93)
			smelt_haze.emitting = true
		for i in range(gantry_sockets.size()):
			var sp := gantry_sockets[i].global_position
			var bm := gantry_lasers[i]
			bm.visible = true
			bm.global_position = (sp + pit_target) * 0.5
			bm.look_at(pit_target, Vector3.UP)
			bm.rotate_object_local(Vector3.RIGHT, PI * 0.5)
			bm.scale = Vector3(1.0, sp.distance_to(pit_target), 1.0)
		var smelted := minf(28.0 * delta, stored_raw_ore)
		stored_raw_ore -= smelted
		update_pit_ore_visual()
		fill_next_processed_tank(smelted)
		if stored_raw_ore <= 0.05:
			stored_raw_ore = 0.0
			update_pit_ore_visual()
			is_smelting = false
	else:
		for bm in gantry_lasers:
			bm.visible = false
		if smelt_sparks:
			smelt_sparks.emitting = false
		if smelt_haze:
			smelt_haze.emitting = false
		if laser_hotspot:
			laser_hotspot.visible = false
	if chimney_smoke:
		chimney_smoke.emitting = is_smelting
	for asm in aux_smokes:
		asm.emitting = is_smelting
	if pit_light:
		pit_light.light_energy = (doors_open_amount * 3.0) + (4.5 if is_smelting else 0.0)

func fill_next_processed_tank(amount: float) -> void:
	if is_draining_tanks or active_fill_tank >= 3:
		return
	tank_levels[active_fill_tank] = minf(MAX_TANK_CAP, tank_levels[active_fill_tank] + amount)
	if active_fill_tank < tank_mats.size():
		tank_mats[active_fill_tank].set_shader_parameter("fill_level", tank_levels[active_fill_tank] / MAX_TANK_CAP)
	if tank_levels[active_fill_tank] >= MAX_TANK_CAP - 0.5:
		tank_levels[active_fill_tank] = MAX_TANK_CAP
		if stored_raw_ore < 15.0:
			stored_raw_ore = 0.0
			update_pit_ore_visual()
		active_fill_tank += 1
		if active_fill_tank >= 3:
			is_draining_tanks = true
			drain_timer = 8.0
			var hud := get_tree().current_scene.find_child("ResourceHUD", true, false)
			if hud:
				hud.flash_message("ALL 3 TANKS FULL — PRESSING REFINED NANITIUM INGOTS (5s)")

func set_dome_open(open_state: bool) -> void:
	dome_open = open_state

func get_dome_launch_world_pos() -> Vector3:
	var sock := visual_root.find_child("Socket_DomeLaunch", true, false) as Node3D
	return sock.global_position if sock else (global_position + Vector3(-2.18, 5.4, -3.82))

func dispatch_flatbed_delivery() -> void:
	dome_open = true
	var launch_p := get_dome_launch_world_pos()
	var drone := Node3D.new()
	drone.set_script(CargoDroneScript)
	get_tree().current_scene.add_child(drone)
	var built_bay: Node3D = null
	for b in get_tree().get_nodes_in_group("unit_assembly_bays"):
		if is_instance_valid(b) and b.has_method("is_built") and b.is_built():
			built_bay = b
			break
	drone.launch_delivery(self, launch_p, built_bay, 10.0)