extends StaticBody3D

signal construction_completed(bay: Node3D)
signal unit_fabricated(design: Dictionary, spawn_pos: Vector3, exit_pos: Vector3)

const AssemblyBayScene = preload("res://assets/models/buildings/unit_assembly_bay.glb")
const UnitCatalogRef = preload("res://scripts/data/UnitCatalog.gd")

@export var start_built: bool = false
var is_constructed: bool = false
var build_progress: float = 0.0
var holo_ghost: Node3D = null

var visual_root: Node3D
var front_door_l: Node3D
var front_door_r: Node3D
var rear_door_l: Node3D
var rear_door_r: Node3D
var fab_door_l: Node3D
var fab_door_r: Node3D
var scanner_optic: MeshInstance3D
var roof_hatch_l: Node3D
var roof_hatch_r: Node3D
var roof_open_timer: float = 0.0
var roof_open_amt: float = 0.0

var front_open_timer: float = 0.0
var rear_open_timer: float = 0.0
var fab_open_timer: float = 0.0
var front_open_amt: float = 0.0
var rear_open_amt: float = 0.0
var fab_open_amt: float = 0.0

const MAX_INGOT_BARS := 500
var ingot_multimesh_inst: MultiMeshInstance3D = null
var ingot_multimesh: MultiMesh = null
var last_displayed_bars: int = -1

var fab_rings: Array[Node3D] = []
var fab_lasers: Array[MeshInstance3D] = []
var fab_queue: Array[Dictionary] = []
var active_fab_design: Dictionary = {}
var fab_progress: float = 0.0
var fab_active: bool = false
var fab_preview_root: Node3D = null
var fab_holo_mat: Material = null

func create_beveled_ingot_mesh(w: float, h: float, d: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hw := w * 0.5
	var hd := d * 0.5
	var tw := hw * 0.78
	var td := hd * 0.80
	var b := [Vector3(-hw, 0, -hd), Vector3(hw, 0, -hd), Vector3(hw, 0, hd), Vector3(-hw, 0, hd)]
	var t := [Vector3(-tw, h, -td), Vector3(tw, h, -td), Vector3(tw, h, td), Vector3(-tw, h, td)]
	var add_q := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3):
		st.set_uv(Vector2(0, 0)); st.add_vertex(p0); st.set_uv(Vector2(1, 0)); st.add_vertex(p1); st.set_uv(Vector2(1, 1)); st.add_vertex(p2)
		st.set_uv(Vector2(0, 0)); st.add_vertex(p0); st.set_uv(Vector2(1, 1)); st.add_vertex(p2); st.set_uv(Vector2(0, 1)); st.add_vertex(p3)
	add_q.call(t[0], t[1], t[2], t[3])
	add_q.call(b[3], b[2], b[1], b[0])
	for i in range(4):
		var ni := (i + 1) % 4
		add_q.call(b[i], b[ni], t[ni], t[i])
	st.generate_normals()
	return st.commit()

func _ready() -> void:
	add_to_group("unit_assembly_bays")
	input_ray_pickable = false
	visual_root = AssemblyBayScene.instantiate()
	add_child(visual_root)

	for entry in [
		[Vector3(-4.25, 2.35, 0.0),   Vector3(2.7, 4.3, 10.8)],
		[Vector3(4.25,  2.35, 0.0),   Vector3(2.7, 4.3, 10.8)],
		[Vector3(9.8,   1.85, -0.35), Vector3(5.0, 3.6, 6.2)],
		[Vector3(-10.8, 3.10, 0.0),   Vector3(8.8, 6.2, 8.8)],
	]:
		var col := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = entry[1]
		col.shape = box
		col.position = entry[0]
		add_child(col)

	front_door_l = visual_root.find_child("Uab_FrontDoor_L", true, false) as Node3D
	front_door_r = visual_root.find_child("Uab_FrontDoor_R", true, false) as Node3D
	rear_door_l  = visual_root.find_child("Uab_RearDoor_L", true, false) as Node3D
	rear_door_r  = visual_root.find_child("Uab_RearDoor_R", true, false) as Node3D
	fab_door_l   = visual_root.find_child("Uab_FabDoor_L", true, false) as Node3D
	fab_door_r   = visual_root.find_child("Uab_FabDoor_R", true, false) as Node3D
	scanner_optic = visual_root.find_child("Uab_ScannerOptic", true, false) as MeshInstance3D
	if scanner_optic:
		var wsh := Shader.new()
		wsh.code = "shader_type spatial;\nrender_mode unshaded, cull_disabled;\nvoid fragment() {\n\tfloat scan_pos = sin(TIME * 1.35) * 0.42 + 0.5;\n\tfloat dist = abs(UV.x - scan_pos);\n\tfloat core = smoothstep(0.065, 0.0, dist);\n\tfloat trail = smoothstep(0.24, 0.0, dist) * 0.55;\n\tfloat v_mask = smoothstep(0.0, 0.22, UV.y) * smoothstep(1.0, 0.78, UV.y);\n\tfloat grille = sin(UV.x * 90.0) * 0.08 + 0.92;\n\tvec3 dark_glass = vec3(0.05, 0.01, 0.01);\n\tvec3 red_glow = vec3(1.0, 0.08, 0.04) * (core * 3.2 + trail * 1.2 + 0.12) * v_mask * grille;\n\tALBEDO = dark_glass + red_glow;\n}\n"
		var wmat := ShaderMaterial.new()
		wmat.shader = wsh
		scanner_optic.material_override = wmat

	var glass_mat := StandardMaterial3D.new()
	glass_mat.albedo_color = Color(0.54, 0.90, 1.0, 0.22)
	glass_mat.metallic = 0.18
	glass_mat.roughness = 0.06
	glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for m in visual_root.find_children("*", "MeshInstance3D", true, false):
		var mn := m.name
		if mn == "Uab_MainVaultGlassRoof" or mn == "Uab_FabRoofGlass" or mn.begins_with("Uab_FabGlassSeg_"):
			(m as MeshInstance3D).material_override = glass_mat

	roof_hatch_l = visual_root.find_child("Uab_RoofHatch_L", true, false) as Node3D
	roof_hatch_r = visual_root.find_child("Uab_RoofHatch_R", true, false) as Node3D

	for ri in range(3):
		var rp := visual_root.find_child("Uab_FabRing_" + str(ri), true, false) as Node3D
		if rp:
			fab_rings.append(rp)

	setup_fabrication_lasers()
	setup_ingot_vault_multimesh()

	if start_built:
		is_constructed = true
		build_progress = 1.0
		visual_root.visible = true
	else:
		is_constructed = false
		build_progress = 0.0
		setup_blueprint_visuals()

func setup_fabrication_lasers() -> void:
	var lmat := StandardMaterial3D.new()
	lmat.albedo_color = Color(0.22, 0.94, 1.0, 0.85)
	lmat.emission_enabled = true
	lmat.emission = Color(0.18, 0.88, 1.0)
	lmat.emission_energy_multiplier = 4.2
	lmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	lmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	for i in range(6):
		var bm := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.025
		cm.bottom_radius = 0.04
		cm.height = 1.0
		bm.mesh = cm
		bm.material_override = lmat
		bm.visible = false
		add_child(bm)
		fab_lasers.append(bm)

func queue_unit_production(design: Dictionary) -> void:
	fab_queue.append(design)
	if not fab_active:
		start_next_fabrication()

func start_next_fabrication() -> void:
	if fab_queue.is_empty():
		fab_active = false
		return
	active_fab_design = fab_queue.pop_front()
	fab_progress = 0.0
	fab_active = true
	spawn_fabrication_preview(active_fab_design)

func spawn_fabrication_preview(design: Dictionary) -> void:
	if is_instance_valid(fab_preview_root):
		fab_preview_root.queue_free()
	fab_preview_root = Node3D.new()
	var spawn_sock := visual_root.find_child("Socket_AssemblySpawn", true, false) as Node3D
	fab_preview_root.position = spawn_sock.position if spawn_sock else Vector3(-10.8, 0.34, 0.0)
	fab_preview_root.rotation.y = PI
	visual_root.add_child(fab_preview_root)

	var build_sh := Shader.new()
	build_sh.code = "shader_type spatial;\nrender_mode cull_disabled;\nuniform float reveal_y = -0.1;\nvarying float local_y;\nvoid vertex() {\n\tlocal_y = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;\n}\nvoid fragment() {\n\tif (local_y > reveal_y) discard;\n\tfloat band = smoothstep(0.22, 0.0, reveal_y - local_y);\n\tvec3 base_c = vec3(0.16, 0.48, 0.92);\n\tvec3 weld_c = vec3(0.22, 0.96, 1.0);\n\tALBEDO = mix(base_c, weld_c, band * 0.75);\n\tEMISSION = weld_c * (0.28 + band * 2.8);\n\tMETALLIC = 0.72;\n\tROUGHNESS = 0.28;\n}\n"
	var build_mat := ShaderMaterial.new()
	build_mat.shader = build_sh
	build_mat.set_shader_parameter("reveal_y", get_spawn_world_pos().y - 0.05)
	fab_holo_mat = build_mat as Variant

	var c_data: Dictionary = UnitCatalogRef.CHASSIS.get(design.get("chassis", "viper"), {})
	var p_data: Dictionary = UnitCatalogRef.PROPULSION.get(design.get("prop", "wheels"), {})
	var t_data: Dictionary = UnitCatalogRef.TURRETS.get(design.get("turret", "cannon"), {})
	var p_scale: Vector3 = c_data.get("prop_scale", Vector3.ONE)

	var p_scene = p_data.get("scene", null)
	if p_scene is PackedScene:
		var pi := (p_scene as PackedScene).instantiate()
		pi.scale = p_scale
		fab_preview_root.add_child(pi)

	var c_scene = c_data.get("scene", null)
	if c_scene is PackedScene:
		var ci := (c_scene as PackedScene).instantiate()
		ci.position.y = 0.32
		fab_preview_root.add_child(ci)

	var t_scene = t_data.get("scene", null)
	if t_scene is PackedScene:
		var ti := (t_scene as PackedScene).instantiate()
		ti.position.y = 0.72
		fab_preview_root.add_child(ti)

	for m in fab_preview_root.find_children("*", "MeshInstance3D", true, false):
		(m as MeshInstance3D).material_override = build_mat
func setup_ingot_vault_multimesh() -> void:
	var psh := Shader.new()
	psh.code = "shader_type spatial;\nvoid fragment() {\n\tfloat edge_x = smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);\n\tfloat edge_y = smoothstep(0.0, 0.14, UV.y) * smoothstep(1.0, 0.86, UV.y);\n\tfloat face_mask = edge_x * edge_y;\n\tfloat fres = pow(1.0 - abs(dot(NORMAL, VIEW)), 1.5);\n\tfloat phase = dot(NORMAL, vec3(1.4, 2.2, 0.9)) * 2.6 + UV.x * 2.2 + UV.y * 2.2 + TIME * 0.85;\n\tvec3 pearl = vec3(0.84, 0.89, 0.96);\n\tvec3 rainbow = 0.5 + 0.5 * cos(phase + vec3(0.0, 2.094, 4.188));\n\tvec3 body_col = mix(pearl, rainbow, 0.38 + fres * 0.52);\n\tALBEDO = mix(vec3(0.10, 0.13, 0.18), body_col, face_mask);\n\tEMISSION = rainbow * (0.24 + fres * 0.58) * face_mask;\n\tMETALLIC = 0.94;\n\tROUGHNESS = mix(0.38, 0.12, face_mask);\n}\n"
	var pmat := ShaderMaterial.new()
	pmat.shader = psh

	ingot_multimesh = MultiMesh.new()
	ingot_multimesh.transform_format = MultiMesh.TRANSFORM_3D
	ingot_multimesh.mesh = create_beveled_ingot_mesh(0.76, 0.13, 0.22)
	ingot_multimesh.instance_count = MAX_INGOT_BARS
	ingot_multimesh.visible_instance_count = 0

	var idx := 0
	for layer in range(10):
		for row in range(10):
			for col in range(5):
				var px := (col - 2.0) * 1.02
				var py := layer * 0.155
				var pz := (row - 4.5) * 0.72
				var rot_y := 0.04 if (layer % 2 == 1) else 0.0
				var xform := Transform3D(Basis(Vector3.UP, rot_y), Vector3(px, py, pz))
				ingot_multimesh.set_instance_transform(idx, xform)
				idx += 1

	ingot_multimesh_inst = MultiMeshInstance3D.new()
	ingot_multimesh_inst.multimesh = ingot_multimesh
	ingot_multimesh_inst.material_override = pmat
	var stack_sock := visual_root.find_child("Socket_IngotStack", true, false) as Node3D
	if stack_sock:
		stack_sock.add_child(ingot_multimesh_inst)
	else:
		ingot_multimesh_inst.position = Vector3(0.0, 0.56, 0.0)
		visual_root.add_child(ingot_multimesh_inst)

func sync_ingot_stock_display() -> void:
	if not ingot_multimesh:
		return
	var hud := get_tree().current_scene.find_child("ResourceHUD", true, false)
	var stock := int(hud.exotic_earths) if hud else 0
	var target_bars := clampi(stock, 0, MAX_INGOT_BARS)
	if target_bars != last_displayed_bars:
		last_displayed_bars = target_bars
		ingot_multimesh.visible_instance_count = target_bars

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
	holo_ghost = AssemblyBayScene.instantiate()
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
	build_progress += delta * 0.32
	if is_instance_valid(holo_ghost):
		holo_ghost.scale.y = lerpf(0.25, 1.0, build_progress)
	if build_progress >= 1.0:
		is_constructed = true
		visual_root.visible = true
		if is_instance_valid(holo_ghost):
			holo_ghost.queue_free()
			holo_ghost = null
		var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
		if terrain and terrain.has_method("flatten_building_pad"):
			terrain.flatten_building_pad(global_position, Vector2(16.5, 9.0), 5.5)
		construction_completed.emit(self)
		return true
	return false

func open_front_bay_for_rollout(duration: float = 3.2) -> void:
	front_open_timer = maxf(front_open_timer, duration)
	fab_open_timer = maxf(fab_open_timer, duration)

func open_rear_bay_for_delivery(duration: float = 3.2) -> void:
	rear_open_timer = maxf(rear_open_timer, duration)

func get_spawn_world_pos() -> Vector3:
	var s := visual_root.find_child("Socket_AssemblySpawn", true, false) as Node3D
	return s.global_position if s else global_position + Vector3(-10.8, 0.34, 0.0)

func get_exit_world_pos() -> Vector3:
	var s := visual_root.find_child("Socket_AssemblyExit", true, false) as Node3D
	return s.global_position if s else global_position + Vector3(-10.8, 0.15, 10.8)

func open_roof_hatch_for_delivery(duration: float = 3.4) -> void:
	roof_open_timer = maxf(roof_open_timer, duration)

func get_roof_drop_world_pos() -> Vector3:
	var s := visual_root.find_child("Socket_RoofDrop", true, false) as Node3D
	return s.global_position if s else global_position + Vector3(9.8, 4.05, -0.35)

func _process(delta: float) -> void:
	if not is_constructed:
		return
	sync_ingot_stock_display()

	var t_now := Time.get_ticks_msec() * 0.001
	var spin_mult := 3.4 if fab_active else 0.75
	var vert_amp := 1.45 if fab_active else 0.45
	for ri in range(fab_rings.size()):
		var rp := fab_rings[ri]
		var dir_sign := 1.0 if (ri % 2 == 0) else -1.0
		rp.rotate_y(dir_sign * (1.2 + ri * 0.45) * spin_mult * delta)
		var target_y := 1.25 + (float(ri) * 1.15) + sin(t_now * (2.2 if fab_active else 0.9) + ri * 1.4) * vert_amp
		rp.position.y = lerpf(rp.position.y, clampf(target_y, 0.95, 5.45), 4.0 * delta)

	if fab_active:
		fab_progress += delta * 0.24
		var base_y := get_spawn_world_pos().y
		var weld_y := base_y + clampf(fab_progress, 0.0, 1.0) * 1.85
		if is_instance_valid(fab_preview_root):
			fab_preview_root.rotation.y = PI
			fab_preview_root.scale = Vector3.ONE
			for m in fab_preview_root.find_children("*", "MeshInstance3D", true, false):
				var sm := (m as MeshInstance3D).material_override
				if sm is ShaderMaterial:
					(sm as ShaderMaterial).set_shader_parameter("reveal_y", weld_y)
		var target_pt := Vector3(get_spawn_world_pos().x, weld_y, get_spawn_world_pos().z)
		for li in range(fab_lasers.size()):
			var bm := fab_lasers[li]
			var ring_idx := li % maxi(1, fab_rings.size())
			if ring_idx < fab_rings.size():
				var r_node := fab_rings[ring_idx]
				var ang := r_node.rotation.y + (PI if li >= 3 else 0.0)
				var rad := 3.3 - ring_idx * 0.45
				var start_p := r_node.global_position + Vector3(cos(ang) * rad, 0.0, sin(ang) * rad)
				bm.visible = true
				bm.global_position = (start_p + target_pt) * 0.5
				bm.look_at(target_pt, Vector3.UP)
				bm.rotate_object_local(Vector3.RIGHT, PI * 0.5)
				bm.scale = Vector3(1.0, start_p.distance_to(target_pt), 1.0)
		if fab_progress >= 0.72:
			open_front_bay_for_rollout(4.5)
		if fab_progress >= 1.0:
			for bm in fab_lasers:
				bm.visible = false
			if is_instance_valid(fab_preview_root):
				fab_preview_root.queue_free()
				fab_preview_root = null
			fab_active = false
			open_front_bay_for_rollout(3.4)
			unit_fabricated.emit(active_fab_design, get_spawn_world_pos(), get_exit_world_pos())
			start_next_fabrication()
	else:
		for bm in fab_lasers:
			bm.visible = false

	if front_open_timer > 0.0:
		front_open_timer -= delta
	if rear_open_timer > 0.0:
		rear_open_timer -= delta
	if fab_open_timer > 0.0:
		fab_open_timer -= delta
	front_open_amt = move_toward(front_open_amt, 1.0 if front_open_timer > 0.0 else 0.0, 1.8 * delta)
	rear_open_amt  = move_toward(rear_open_amt,  1.0 if rear_open_timer  > 0.0 else 0.0, 1.8 * delta)
	fab_open_amt   = move_toward(fab_open_amt,   1.0 if fab_open_timer   > 0.0 else 0.0, 2.0 * delta)
	if front_door_l:
		front_door_l.rotation.y = front_open_amt * deg_to_rad(95.0)
	if front_door_r:
		front_door_r.rotation.y = -front_open_amt * deg_to_rad(95.0)
	if rear_door_l:
		rear_door_l.rotation.y  = -rear_open_amt * deg_to_rad(95.0)
	if rear_door_r:
		rear_door_r.rotation.y  = rear_open_amt * deg_to_rad(95.0)
	if fab_door_l:
		fab_door_l.rotation.y   = fab_open_amt * deg_to_rad(95.0)
	if fab_door_r:
		fab_door_r.rotation.y   = -fab_open_amt * deg_to_rad(95.0)
	if roof_open_timer > 0.0:
		roof_open_timer -= delta
	roof_open_amt = move_toward(roof_open_amt, 1.0 if roof_open_timer > 0.0 else 0.0, 2.2 * delta)
	if roof_hatch_l:
		roof_hatch_l.rotation.z = roof_open_amt * deg_to_rad(82.0)
	if roof_hatch_r:
		roof_hatch_r.rotation.z = -roof_open_amt * deg_to_rad(82.0)