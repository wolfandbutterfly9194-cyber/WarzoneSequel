extends StaticBody3D

const OilPoolScene = preload("res://assets/models/resources/oil_pool.glb")
const CollectorScene = preload("res://assets/models/resources/matter_collector.glb")
const ExoticScene = preload("res://assets/models/resources/exotic_earth_node.glb")

@export var resource_type: String = "oil"
var has_collector: bool = false
var blueprint_placed: bool = false
var build_progress: float = 0.0
var exotic_amount: float = 4800.0
const MAX_EXOTIC_AMOUNT: float = 6000.0
var visual_root: Node3D
var spinner_ring: Node3D
var holo_ring: MeshInstance3D
var tree_pivot: Node3D
var exotic_inst: Node3D
var wind_time: float = randf() * 10.0

func _ready() -> void:
	visual_root = Node3D.new()
	add_child(visual_root)
	var col := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 1.5 if resource_type == "oil" else 1.6
	input_ray_pickable = false
	cyl.height = 1.8
	col.shape = cyl
	col.position.y = 0.5
	add_child(col)
	if resource_type == "oil":
		add_to_group("oil_pools")
		visual_root.add_child(OilPoolScene.instantiate())
	else:
		add_to_group("exotic_nodes")
		exotic_inst = ExoticScene.instantiate()
		visual_root.add_child(exotic_inst)
		setup_tree_wind_pivot(exotic_inst)
		call_deferred("meld_to_terrain")

func sample_min_footprint_height(terrain: Node, wx: float, wz: float, radius: float) -> float:
	var h_min: float = float(terrain.get_height_at(wx, wz))
	for off in [Vector2(radius, 0), Vector2(-radius, 0), Vector2(0, radius), Vector2(0, -radius)]:
		var h_pt: float = float(terrain.get_height_at(wx + off.x, wz + off.y))
		if h_pt < h_min:
			h_min = h_pt
	return h_min

func setup_tree_wind_pivot(inst: Node3D) -> void:
	tree_pivot = Node3D.new()
	tree_pivot.name = "TreeWindPivot"
	inst.add_child(tree_pivot)
	for child in inst.find_children("*", "MeshInstance3D", true, false):
		var m := child as MeshInstance3D
		if m.name.begins_with("Exotic_Tree") or m.name.begins_with("Exotic_PrimaryBranch") or m.name.begins_with("Exotic_SubBranch"):
			m.reparent(tree_pivot, true)

func meld_to_terrain() -> void:
	if not is_instance_valid(exotic_inst):
		return
	var terrain = get_tree().current_scene.get_node_or_null("DesertTerrain")
	if not terrain or not terrain.has_method("get_height_at"):
		return
	var base_h: float = float(terrain.get_height_at(global_position.x, global_position.z))
	global_position.y = base_h
	var root_mat: Material = null
	for child in exotic_inst.find_children("*", "MeshInstance3D", true, false):
		var m := child as MeshInstance3D
		var keep_mesh := m.name.begins_with("Exotic_Tree") or m.name.begins_with("Exotic_PrimaryBranch") or m.name.begins_with("Exotic_SubBranch") or m.name.begins_with("Exotic_Root_") or m.name.begins_with("ExoticRootVein_")
		if not keep_mesh:
			m.visible = false
		elif m.name.begins_with("Exotic_Tree"):
			root_mat = m.get_active_material(0)
		elif m.name.begins_with("Exotic_Root_"):
			var wx: float = global_position.x + m.position.x
			var wz: float = global_position.z + m.position.z
			m.position.y = (float(terrain.get_height_at(wx, wz)) - base_h) - 0.05
		elif m.name.begins_with("ExoticRootVein_") and m.mesh is ArrayMesh:
			m.visible = true
			if root_mat == null:
				root_mat = m.get_active_material(0)
			var mdt := MeshDataTool.new()
			if mdt.create_from_surface(m.mesh, 0) == OK:
				for vi in range(mdt.get_vertex_count()):
					var v := mdt.get_vertex(vi)
					var wx: float = global_position.x + v.x
					var wz: float = global_position.z + v.z
					var surf_y: float = float(terrain.get_height_no_crevice(wx, wz)) if terrain.has_method("get_height_no_crevice") else float(terrain.get_height_at(wx, wz))
					v.y = (surf_y - base_h) + v.y + 0.03
					mdt.set_vertex(vi, v)
				m.mesh.clear_surfaces()
				mdt.commit_to_surface(m.mesh)
				var st := SurfaceTool.new(); st.create_from(m.mesh, 0); st.generate_normals(); st.generate_tangents(); m.mesh = st.commit()
	spawn_crack_sprouting_roots(terrain, base_h, root_mat)
	spawn_nanite_clouds()

func spawn_crack_sprouting_roots(terrain: Node, base_h: float, base_mat: Material) -> void:
	var rmat := base_mat.duplicate() if base_mat is BaseMaterial3D else StandardMaterial3D.new()
	if rmat is BaseMaterial3D:
		(rmat as BaseMaterial3D).emission_enabled = true
		(rmat as BaseMaterial3D).emission = Color(0.14, 0.24, 0.42)
		(rmat as BaseMaterial3D).emission_energy_multiplier = 0.45
	# Sprout 22 twisting crystalline root tendrils rising out of the ground fissures & radiating from the trunk!
	var rng := RandomNumberGenerator.new()
	rng.seed = int(absf(global_position.x * 73.0 + global_position.z * 137.0)) + 42
	for i in range(22):
		var ang := (float(i) / 22.0) * TAU + rng.randf_range(-0.18, 0.18)
		var dist := rng.randf_range(1.6, 8.2)
		var lx := cos(ang) * dist
		var lz := sin(ang) * dist
		var wx := global_position.x + lx
		var wz := global_position.z + lz
		var gy: float = float(terrain.get_height_at(wx, wz))
		var stem := Node3D.new()
		stem.position = Vector3(lx, (gy - base_h) - 0.18, lz)
		stem.rotation = Vector3(rng.randf_range(-0.32, 0.32), rng.randf_range(0.0, TAU), rng.randf_range(-0.32, 0.32))
		visual_root.add_child(stem)
		var seg_count := rng.randi_range(3, 5)
		var cur_pos := Vector3.ZERO
		var cur_dir := Vector3(cos(ang) * 0.35, 1.0, sin(ang) * 0.35).normalized()
		var rad := rng.randf_range(0.075, 0.13)
		for s in range(seg_count):
			var seg_len := rng.randf_range(0.32, 0.58)
			var cm := CylinderMesh.new()
			cm.top_radius = rad * 0.62; cm.bottom_radius = rad; cm.height = seg_len; cm.radial_segments = 7
			var mi := MeshInstance3D.new(); mi.mesh = cm; mi.material_override = rmat
			mi.position = cur_pos + cur_dir * (seg_len * 0.5)
			mi.quaternion = Quaternion(Vector3.UP, cur_dir)
			stem.add_child(mi)
			cur_pos += cur_dir * (seg_len * 0.92)
			cur_dir = (cur_dir + Vector3(rng.randf_range(-0.45, 0.45), rng.randf_range(0.15, 0.45), rng.randf_range(-0.45, 0.45))).normalized()
			rad *= 0.64
func place_collector_blueprint() -> void:
	if resource_type != "oil" or has_collector or blueprint_placed:
		return
	blueprint_placed = true
	holo_ring = MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 1.55
	tm.outer_radius = 1.72
	tm.rings = 28
	tm.ring_segments = 6
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.25, 0.85, 1.0, 0.85)
	mat.emission_enabled = true
	mat.emission = Color(0.2, 0.8, 1.0)
	mat.emission_energy_multiplier = 3.5
	holo_ring.mesh = tm
	holo_ring.material_override = mat
	holo_ring.position.y = 0.25
	holo_ring.scale = Vector3(1, 0.2, 1)
	visual_root.add_child(holo_ring)

func advance_construction(delta: float) -> bool:
	if has_collector:
		return true
	if not blueprint_placed:
		place_collector_blueprint()
	build_progress += delta * 0.45
	if holo_ring:
		holo_ring.rotate_y(3.0 * delta)
		holo_ring.position.y = 0.25 + build_progress * 1.1
	if build_progress >= 1.0:
		if holo_ring:
			holo_ring.queue_free()
			holo_ring = null
		return build_matter_collector()
	return false

func is_built() -> bool:
	return has_collector

func build_matter_collector() -> bool:
	if resource_type != "oil" or has_collector:
		return false
	has_collector = true
	blueprint_placed = false
	add_to_group("matter_collectors")
	var inst := CollectorScene.instantiate()
	visual_root.add_child(inst)
	spinner_ring = inst.find_child("Transmuter_Ring_1.35", true, false)
	return true

func _process(delta: float) -> void:
	if has_collector and spinner_ring:
		spinner_ring.rotate_y(2.2 * delta)
	elif resource_type == "exotic":
		wind_time += delta
		if tree_pivot:
			var gust := sin(wind_time * 1.35) * 0.038 + sin(wind_time * 2.9 + 0.8) * 0.014
			var cross_sway := cos(wind_time * 1.15 + 0.4) * 0.028 + sin(wind_time * 2.4) * 0.011
			tree_pivot.rotation.z = gust
			tree_pivot.rotation.x = cross_sway
		if exotic_amount < MAX_EXOTIC_AMOUNT:
			exotic_amount = minf(MAX_EXOTIC_AMOUNT, exotic_amount + 18.0 * delta)
func make_miasma_shader_mat(col_a: Color, col_b: Color, is_stream: bool = false) -> ShaderMaterial:
	var sh := Shader.new()
	if is_stream:
		sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nuniform vec4 color_primary : source_color;\nuniform vec4 color_secondary : source_color;\nvoid vertex() {\n\tMODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(normalize(cross(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[2].xyz)), 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(normalize(INV_VIEW_MATRIX[2].xyz), 0.0), MODEL_MATRIX[3]);\n\tMODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));\n}\nvoid fragment() {\n\tvec2 p = UV * 2.0 - 1.0;\n\tfloat ribbon_x = 1.0 - abs(p.x + sin(p.y * 4.5 - TIME * 3.8) * 0.28);\n\tfloat fade_y = smoothstep(-1.0, -0.35, p.y) * (1.0 - smoothstep(0.15, 1.0, p.y));\n\tfloat wisp = sin(p.y * 8.0 - TIME * 5.2) * 0.25 + 0.75;\n\tfloat alpha = pow(clamp(ribbon_x, 0.0, 1.0), 2.2) * fade_y * wisp;\n\tvec3 col = mix(color_primary.rgb, color_secondary.rgb, p.y * 0.5 + 0.5);\n\tALBEDO = col * alpha * 0.95 * COLOR.a;\n\tALPHA = alpha * color_primary.a * COLOR.a;\n}\n"
	else:
		sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nuniform vec4 color_primary : source_color;\nuniform vec4 color_secondary : source_color;\nvoid vertex() {\n\tMODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(normalize(cross(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[2].xyz)), 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(normalize(INV_VIEW_MATRIX[2].xyz), 0.0), MODEL_MATRIX[3]);\n\tMODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));\n}\nvoid fragment() {\n\tvec2 p = UV * 2.0 - 1.0;\n\tfloat dist = length(p);\n\tfloat ang = atan(p.y, p.x);\n\tfloat wisp = sin(ang * 3.0 + TIME * 1.2 - dist * 4.0) * 0.14 + cos(ang * 5.0 - TIME * 0.9) * 0.08;\n\tfloat alpha = pow(clamp(1.0 - (dist + wisp), 0.0, 1.0), 2.1);\n\tvec3 col = mix(color_primary.rgb, color_secondary.rgb, sin(TIME * 1.4 + dist * 3.0) * 0.5 + 0.5);\n\tALBEDO = col * alpha * 0.68 * COLOR.a;\n\tALPHA = alpha * color_primary.a * COLOR.a;\n}\n"
	var smat := ShaderMaterial.new()
	smat.shader = sh
	smat.set_shader_parameter("color_primary", col_a)
	smat.set_shader_parameter("color_secondary", col_b)
	return smat

func make_nanite_shader_mat(core_col: Color, halo_col: Color) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nuniform vec4 core_color : source_color;\nuniform vec4 halo_color : source_color;\nvoid vertex() {\n\tMODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);\n\tMODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));\n}\nvoid fragment() {\n\tvec2 p = UV * 2.0 - 1.0;\n\tfloat r = length(p);\n\tfloat cross_glint = max(0.0, 1.0 - abs(p.x) * 7.5) * max(0.0, 1.0 - abs(p.y) * 1.6) + max(0.0, 1.0 - abs(p.y) * 7.5) * max(0.0, 1.0 - abs(p.x) * 1.6);\n\tfloat core = pow(clamp(1.0 - r * 2.2, 0.0, 1.0), 3.0);\n\tfloat halo = pow(clamp(1.0 - r, 0.0, 1.0), 2.5) * 0.65;\n\tfloat pulse = 0.75 + 0.35 * sin(TIME * 6.5 + r * 12.0);\n\tvec3 final_col = (halo_color.rgb * halo + core_color.rgb * (core + cross_glint * 0.75)) * pulse * 2.4;\n\tALBEDO = final_col;\n\tALPHA = clamp(halo + core + cross_glint * 0.6, 0.0, 1.0);\n}\n"
	var smat := ShaderMaterial.new()
	smat.shader = sh
	smat.set_shader_parameter("core_color", core_col)
	smat.set_shader_parameter("halo_color", halo_col)
	return smat

func spawn_nanite_clouds() -> void:
	var fade_grad := Gradient.new()
	fade_grad.offsets = PackedFloat32Array([0.0, 0.22, 0.72, 1.0])
	fade_grad.colors = PackedColorArray([Color(1, 1, 1, 0.0), Color(1, 1, 1, 1.0), Color(1, 1, 1, 1.0), Color(1, 1, 1, 0.0)])
	# 1. DENSE LOW-LYING MIASMA FOG BLANKET HANGING OVER THE CRACKS
	var fog_layers := [
		{"ca": Color(0.64, 0.14, 1.0, 0.42), "cb": Color(0.14, 0.60, 1.0, 0.42), "amt": 130, "rin": 0.6, "rout": 8.8, "sz": Vector2(4.0, 2.2)},
		{"ca": Color(0.10, 0.70, 1.0, 0.38), "cb": Color(0.58, 0.16, 0.96, 0.38), "amt": 130, "rin": 1.2, "rout": 9.8, "sz": Vector2(4.5, 2.5)}
	]
	for fl in fog_layers:
		var fpt := CPUParticles3D.new()
		fpt.amount = fl["amt"]
		fpt.lifetime = 6.5
		fpt.preprocess = 0.0
		fpt.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
		fpt.emission_ring_axis = Vector3.UP
		fpt.emission_ring_height = 0.25
		fpt.emission_ring_radius = fl["rout"]
		fpt.emission_ring_inner_radius = fl["rin"]
		fpt.direction = Vector3(0, 1, 0)
		fpt.spread = 55.0
		fpt.initial_velocity_min = 0.02
		fpt.initial_velocity_max = 0.08
		fpt.gravity = Vector3.ZERO
		fpt.orbit_velocity_min = -0.08
		fpt.orbit_velocity_max = 0.08
		var fc := Curve.new()
		fc.add_point(Vector2(0.0, 0.45))
		fc.add_point(Vector2(0.35, 1.15))
		fc.add_point(Vector2(0.80, 1.35))
		fc.add_point(Vector2(1.0, 0.0))
		fpt.scale_amount_curve = fc
		fpt.color_ramp = fade_grad
		var fqm := QuadMesh.new()
		fqm.size = fl["sz"]
		fqm.material = make_miasma_shader_mat(fl["ca"], fl["cb"], false)
		fpt.mesh = fqm
		fpt.position.y = 0.18
		visual_root.add_child(fpt)

	# 2. VERTICAL STREAMING MIASMA FLOWS RISING STRAIGHT OUT OF THE CREVICES
	var stream_layers := [
		{"ca": Color(0.72, 0.18, 1.0, 0.48), "cb": Color(0.18, 0.78, 1.0, 0.32), "amt": 75, "rin": 0.8, "rout": 8.2},
		{"ca": Color(0.14, 0.76, 1.0, 0.48), "cb": Color(0.65, 0.20, 1.0, 0.32), "amt": 75, "rin": 1.2, "rout": 8.8}
	]
	for sl in stream_layers:
		var spt := CPUParticles3D.new()
		spt.amount = sl["amt"]
		spt.lifetime = 2.4
		spt.preprocess = 0.0
		spt.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
		spt.emission_ring_axis = Vector3.UP
		spt.emission_ring_height = 0.15
		spt.emission_ring_radius = sl["rout"]
		spt.emission_ring_inner_radius = sl["rin"]
		spt.direction = Vector3(0, 1, 0)
		spt.spread = 8.0
		spt.initial_velocity_min = 0.85
		spt.initial_velocity_max = 1.55
		spt.gravity = Vector3(0, 0.18, 0)
		var sc := Curve.new()
		sc.add_point(Vector2(0.0, 0.4))
		sc.add_point(Vector2(0.3, 1.0))
		sc.add_point(Vector2(1.0, 0.6))
		spt.scale_amount_curve = sc
		spt.color_ramp = fade_grad
		var sqm := QuadMesh.new()
		sqm.size = Vector2(0.68, 2.8)
		sqm.material = make_miasma_shader_mat(sl["ca"], sl["cb"], true)
		spt.mesh = sqm
		spt.position.y = 0.45
		visual_root.add_child(spt)

	# 3. LUMINOUS STAR-FLARE NANITE SWARMS SPIRALING OUTWARD FROM TREE & RETURNING WITH ORE
	var nanite_swarms := [
		{"core": Color(0.85, 0.98, 1.0), "halo": Color(0.12, 0.78, 1.0), "amt": 150, "rin": 0.4, "rout": 2.4, "vel": 2.9, "racc": -0.48, "orb": 0.85, "life": 4.2, "y": 1.6, "sz": 0.34},
		{"core": Color(0.95, 0.85, 1.0), "halo": Color(0.58, 0.28, 1.0), "amt": 130, "rin": 4.2, "rout": 10.5, "vel": 1.15, "racc": -0.88, "orb": -0.90, "life": 4.0, "y": 0.65, "sz": 0.30},
		{"core": Color(1.0, 0.96, 0.80), "halo": Color(1.0, 0.72, 0.15), "amt": 95,  "rin": 1.2, "rout": 7.8, "vel": 1.65, "racc": -0.38, "orb": 0.65, "life": 3.6, "y": 1.15, "sz": 0.28}
	]
	for ns in nanite_swarms:
		var pt := CPUParticles3D.new()
		pt.amount = ns["amt"]
		pt.lifetime = ns["life"]
		pt.preprocess = 0.0
		pt.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
		pt.emission_ring_axis = Vector3.UP
		pt.emission_ring_height = 1.5
		pt.emission_ring_radius = ns["rout"]
		pt.emission_ring_inner_radius = ns["rin"]
		pt.spread = 180.0
		pt.flatness = 0.78
		pt.initial_velocity_min = ns["vel"] * 0.65
		pt.initial_velocity_max = ns["vel"] * 1.15
		pt.gravity = Vector3(0, 0.04, 0)
		pt.radial_accel_min = ns["racc"] * 1.15
		pt.radial_accel_max = ns["racc"] * 0.85
		pt.orbit_velocity_min = ns["orb"] * 0.55
		pt.orbit_velocity_max = ns["orb"] * 1.65
		pt.tangential_accel_min = -1.85
		pt.tangential_accel_max = 1.85
		pt.damping_min = 0.25
		pt.damping_max = 0.85
		pt.angle_min = -180.0
		pt.angle_max = 180.0
		pt.angular_velocity_min = -95.0
		pt.angular_velocity_max = 95.0
		var curve := Curve.new()
		curve.add_point(Vector2(0.0, 0.15))
		curve.add_point(Vector2(0.28, 1.15))
		curve.add_point(Vector2(0.75, 0.85))
		curve.add_point(Vector2(1.0, 0.0))
		pt.scale_amount_curve = curve
		var qm := QuadMesh.new()
		qm.size = Vector2(ns["sz"], ns["sz"])
		qm.material = make_nanite_shader_mat(ns["core"], ns["halo"])
		pt.mesh = qm
		pt.position.y = ns["y"]
		visual_root.add_child(pt)
