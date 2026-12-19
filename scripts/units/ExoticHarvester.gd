extends CharacterBody3D

const HarvesterScene = preload("res://assets/models/units/exotic_harvester.glb")
const GravArcScript = preload("res://scripts/vfx/GravArcVFX.gd")

enum State { IDLE, MOVING_TO_FIELD, HARVESTING, RETURNING_TO_APPROACH, REVERSING_TO_DOCK, UNLOADING }

var state: State = State.IDLE
var is_selected: bool = false
var target_field: Node3D = null
var target_refinery: Node3D = null
var move_dest: Vector3 = Vector3.ZERO
var cargo: float = 0.0
const MAX_CARGO: float = 300.0
var tip_angle: float = 0.0
var idle_scan_timer: float = 0.25
var hover_height: float = 0.75

var body_root: Node3D
var dump_bed: Node3D
var laser_turret: Node3D
var crystal_fill: Node3D
var rear_hatch_piv: Node3D
var pour_stream: MeshInstance3D = null
var sel_ring: MeshInstance3D
var hover_pods: Array[Node3D] = []
var laser_beams: Array[MeshInstance3D] = []
var laser_sockets: Array[Node3D] = []
var impact_sparks: CPUParticles3D = null

func _ready() -> void:
	add_to_group("player_units")
	add_to_group("harvesters")

	var col := CollisionShape3D.new()
	var box := BoxShape3D.new(); box.size = Vector3(2.1, 1.8, 3.8)
	col.shape = box; col.position.y = 1.1; add_child(col)

	body_root = Node3D.new()
	add_child(body_root)
	var inst := HarvesterScene.instantiate()
	body_root.add_child(inst)

	dump_bed = inst.find_child("Harvester_DumpBed", true, false) as Node3D
	laser_turret = inst.find_child("Harvester_LaserTurret", true, false) as Node3D
	crystal_fill = inst.find_child("Harvester_CrystalFill", true, false) as Node3D

	var liq_sh := Shader.new()
	liq_sh.code = "shader_type spatial;\nrender_mode cull_disabled;\nvarying vec3 wpos;\nvoid vertex() {\n\twpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;\n}\nvec2 rot2(vec2 p, float a) {\n\tfloat c = cos(a), s = sin(a);\n\treturn mat2(vec2(c, -s), vec2(s, c)) * p;\n}\nfloat fbm_swirl(vec2 p, float t) {\n\tfloat v = 0.0;\n\tfloat amp = 0.5;\n\tfor (int i = 0; i < 4; i++) {\n\t\tp = rot2(p * 1.95, 0.72 + float(i) * 0.35) + vec2(t * 0.35, -t * 0.28);\n\t\tv += amp * (sin(p.x + cos(p.y * 1.2 + t * 0.6)) * 0.5 + 0.5);\n\t\tamp *= 0.52;\n\t}\n\treturn v;\n}\nvoid fragment() {\n\tvec2 p = wpos.xz * 1.65;\n\tfloat t = TIME * 0.85;\n\tvec2 q = vec2(fbm_swirl(p + vec2(0.0, 0.0), t), fbm_swirl(p + vec2(4.3, 1.7), -t * 0.8));\n\tvec2 r = vec2(fbm_swirl(p + q * 2.4 + vec2(1.9, 8.2), t * 1.1), fbm_swirl(p + q * 2.4 + vec2(7.4, 3.1), -t * 0.9));\n\tfloat flow = fbm_swirl(p + r * 2.6, t * 0.7);\n\tfloat shift = sin(TIME * 0.45 + q.x * 3.1) * 0.5 + 0.5;\n\tvec3 c_obsidian = vec3(0.03, 0.015, 0.07);\n\tvec3 c_violet   = vec3(0.58, 0.12, 0.96);\n\tvec3 c_cyan     = vec3(0.08, 0.74, 1.00);\n\tvec3 c_amber    = vec3(0.95, 0.58, 0.14);\n\tvec3 mix1 = mix(c_violet, c_cyan, smoothstep(0.25, 0.78, q.y * 0.65 + shift * 0.35));\n\tvec3 mix2 = mix(mix1, c_amber, smoothstep(0.68, 0.92, r.x * flow * 1.45));\n\tfloat bright = smoothstep(0.32, 0.86, flow);\n\tALBEDO = mix(c_obsidian, mix2 * 0.35, bright);\n\tEMISSION = mix2 * (0.45 + pow(bright, 1.6) * 1.65);\n\tROUGHNESS = 0.12;\n\tMETALLIC = 0.45;\n}\n"
	var liq_mat := ShaderMaterial.new(); liq_mat.shader = liq_sh
	if crystal_fill is MeshInstance3D:
		var cmi := crystal_fill as MeshInstance3D
		var bm_box := BoxMesh.new(); bm_box.size = Vector3(1.22, 0.62, 1.64)
		cmi.mesh = bm_box; cmi.position = Vector3(0.0, 0.42, -0.84); cmi.material_override = liq_mat

	rear_hatch_piv = inst.find_child("Bed_RearHatchPiv", true, false) as Node3D
	pour_stream = MeshInstance3D.new()
	var pcm := CylinderMesh.new()
	pcm.top_radius = 0.22; pcm.bottom_radius = 0.22; pcm.height = 1.0; pcm.radial_segments = 16; pcm.cap_top = false; pcm.cap_bottom = false
	pour_stream.mesh = pcm; pour_stream.material_override = liq_mat; pour_stream.visible = false
	get_tree().current_scene.add_child(pour_stream)

	
	# Hide wheeled tires and mount 4 Electro-Gravitic Hover Thruster Pods!
	for wi in range(6):
		for prefix in ["Harv_TireRubber_", "Harv_MetalRim_", "Harv_RimHub_"]:
			var part := inst.find_child(prefix + str(wi), true, false) as Node3D
			if part: part.visible = false
		for lug_i in range(12):
			var lug := inst.find_child("Harv_TireLug_" + str(wi) + "_" + str(lug_i), true, false) as Node3D
			if lug: lug.visible = false

	build_electro_grav_pods()

	var beam_sh := Shader.new()
	beam_sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nvoid fragment() {\n\tfloat v = 1.0 - UV.y;\n\tfloat pulse = pow(max(0.0, sin(v * 20.0 - TIME * 22.0)), 3.0);\n\tALBEDO = vec3(0.18, 0.85, 1.0) * (1.2 + pulse);\n\tALPHA = 0.78;\n}\n"
	var bmat := ShaderMaterial.new(); bmat.shader = beam_sh
	for side in ["L", "R"]:
		var sock := inst.find_child("Socket_Laser_" + side, true, false) as Node3D
		if sock:
			laser_sockets.append(sock)
			var bm := MeshInstance3D.new(); var cm := CylinderMesh.new()
			cm.top_radius = 0.025; cm.bottom_radius = 0.04; cm.height = 1.0; cm.cap_top = false; cm.cap_bottom = false
			bm.mesh = cm; bm.material_override = bmat; bm.visible = false
			get_tree().current_scene.add_child(bm); laser_beams.append(bm)

	impact_sparks = CPUParticles3D.new()
	impact_sparks.amount = 32; impact_sparks.lifetime = 0.65; impact_sparks.direction = Vector3(0, 1, 0); impact_sparks.spread = 60.0
	impact_sparks.initial_velocity_min = 1.5; impact_sparks.initial_velocity_max = 3.2; impact_sparks.emitting = false
	var sp_m := SphereMesh.new(); sp_m.radius = 0.05; sp_m.height = 0.10
	var sp_mat := StandardMaterial3D.new(); sp_mat.albedo_color = Color(0.35, 0.92, 1.0); sp_mat.emission_enabled = true; sp_mat.emission = Color(0.22, 0.85, 1.0); sp_mat.emission_energy_multiplier = 4.2
	sp_m.material = sp_mat; impact_sparks.mesh = sp_m; get_tree().current_scene.add_child(impact_sparks)

	sel_ring = MeshInstance3D.new()
	var tm := TorusMesh.new(); tm.inner_radius = 1.95; tm.outer_radius = 2.25
	var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.22, 0.92, 1.0); sm.emission_enabled = true; sm.emission = Color(0.18, 0.88, 1.0); sm.emission_energy_multiplier = 3.2
	sel_ring.mesh = tm; sel_ring.material_override = sm; sel_ring.scale = Vector3(1, 0.14, 1); sel_ring.position.y = -0.62; sel_ring.visible = false
	add_child(sel_ring)

	call_deferred("auto_assign_field")

func build_electro_grav_pods() -> void:
	var pod_m := StandardMaterial3D.new(); pod_m.albedo_color = Color(0.11, 0.15, 0.20); pod_m.metallic = 0.88; pod_m.roughness = 0.25
	var glow_m := StandardMaterial3D.new(); glow_m.albedo_color = Color(0.22, 0.94, 1.0); glow_m.emission_enabled = true; glow_m.emission = Color(0.16, 0.88, 1.0); glow_m.emission_energy_multiplier = 4.6
	var cone_m := StandardMaterial3D.new(); cone_m.albedo_color = Color(0.20, 0.90, 1.0, 0.38); cone_m.emission_enabled = true; cone_m.emission = Color(0.16, 0.86, 1.0); cone_m.emission_energy_multiplier = 2.8; cone_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; cone_m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; cone_m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	# Mount 6 recessed Electro-Gravitic thruster discs directly inside the 6 wheel wells
	for sx in [-0.88, 0.88]:
		for sz in [-1.18, 0.0, 1.18]:
			var pod := Node3D.new(); pod.position = Vector3(sx, 0.42, sz); body_root.add_child(pod)
			var disc := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.34; cm.bottom_radius = 0.28; cm.height = 0.14
			disc.mesh = cm; disc.material_override = pod_m; pod.add_child(disc)

			var ring := MeshInstance3D.new(); var tm := TorusMesh.new(); tm.inner_radius = 0.22; tm.outer_radius = 0.32
			ring.mesh = tm; ring.material_override = glow_m; ring.scale = Vector3(1, 0.28, 1); ring.position.y = -0.07; pod.add_child(ring)

			var wash := MeshInstance3D.new(); var wm := CylinderMesh.new(); wm.top_radius = 0.22; wm.bottom_radius = 0.44; wm.height = 0.52; wm.cap_top = false; wm.cap_bottom = false
			wash.mesh = wm; wash.material_override = cone_m; wash.position.y = -0.34; pod.add_child(wash)
			hover_pods.append(pod)

	var grav_vfx := Node3D.new()
	grav_vfx.set_script(GravArcScript)
	grav_vfx.scale = Vector3(1.55, 1.0, 2.25)
	grav_vfx.position.y = -0.58
	body_root.add_child(grav_vfx)
func set_selected(sel: bool) -> void:
	is_selected = sel
	if sel_ring: sel_ring.visible = sel

func set_move_target(dest: Vector3) -> void:
	order_move(dest)

func order_move(dest: Vector3) -> void:
	move_dest = dest; target_field = null; state = State.MOVING_TO_FIELD
	if is_instance_valid(target_refinery) and target_refinery.has_method("set_unloading_active"):
		target_refinery.set_unloading_active(false)

func order_harvest_field(field: Node3D) -> void:
	order_harvest(field)

func order_harvest(field: Node3D) -> void:
	target_field = field; state = State.MOVING_TO_FIELD
	if is_instance_valid(target_refinery) and target_refinery.has_method("set_unloading_active"):
		target_refinery.set_unloading_active(false)

func order_return_to_refinery(ref: Node3D = null) -> void:
	if is_instance_valid(ref):
		target_refinery = ref
	else:
		var best_d := 99999.0; var best_r: Node3D = null
		for r in (get_tree().get_nodes_in_group("exotic_refineries") + get_tree().get_nodes_in_group("refineries")):
			if is_instance_valid(r) and (not r.has_method("is_built") or r.is_built()):
				var d := global_position.distance_to((r as Node3D).global_position)
				if d < best_d: best_d = d; best_r = r as Node3D
		target_refinery = best_r
	if is_instance_valid(target_refinery):
		state = State.RETURNING_TO_APPROACH

func auto_assign_field() -> void:
	var best_d := 99999.0
	var best_f: Node3D = null
	for grp in ["exotic_nodes", "exotic_fields", "exotic_deposits", "resource_nodes"]:
		for n in get_tree().get_nodes_in_group(grp):
			if not is_instance_valid(n):
				continue
			var rt := String(n.get("resource_type")) if n.get("resource_type") != null else ""
			if grp != "resource_nodes" or rt == "" or rt == "exotic" or rt == "exotic_earth" or n.name.to_lower().contains("exotic"):
				var d := global_position.distance_to((n as Node3D).global_position)
				if d < best_d:
					best_d = d
					best_f = n as Node3D
		if best_f:
			break
	if not best_f:
		for n in get_tree().current_scene.get_children():
			if n is Node3D and (n.name.to_lower().contains("resource") or n.name.to_lower().contains("exotic")):
				var d := global_position.distance_to((n as Node3D).global_position)
				if d < best_d:
					best_d = d
					best_f = n as Node3D
	if best_f:
		order_harvest(best_f)
func _physics_process(delta: float) -> void:
	for bm in laser_beams: bm.visible = false
	impact_sparks.emitting = false
	var is_tipping := (state == State.UNLOADING)
	tip_angle = move_toward(tip_angle, 0.62 if is_tipping else 0.0, 1.3 * delta)
	if dump_bed: dump_bed.rotation.x = tip_angle
	if rear_hatch_piv: rear_hatch_piv.rotation.x = -tip_angle * 1.45
	if crystal_fill:
		var fill_ratio := clampf(cargo / MAX_CARGO, 0.0, 1.0)
		crystal_fill.visible = fill_ratio > 0.02
		crystal_fill.scale.y = maxf(0.05, fill_ratio)

	match state:
		State.IDLE:
			idle_scan_timer -= delta
			if idle_scan_timer <= 0.0:
				idle_scan_timer = 1.0
				if cargo >= MAX_CARGO * 0.9: order_return_to_refinery()
				else: auto_assign_field()

		State.MOVING_TO_FIELD:
			var dest := target_field.global_position if is_instance_valid(target_field) else move_dest
			if glide_toward(dest, 8.6, false, delta):
				if is_instance_valid(target_field): state = State.HARVESTING
				else: state = State.IDLE

		State.HARVESTING:
			if not is_instance_valid(target_field):
				state = State.IDLE; return
			var f_pos := target_field.global_position
			if laser_turret:
				var dir := (f_pos - laser_turret.global_position); dir.y = 0.0
				if dir.length() > 0.1:
					laser_turret.global_rotation.y = lerp_angle(laser_turret.global_rotation.y, atan2(-dir.x, -dir.z), 5.0 * delta)
			for i in range(laser_sockets.size()):
				var sp := laser_sockets[i].global_position; var bm := laser_beams[i]; bm.visible = true
				bm.global_position = (sp + f_pos) * 0.5; bm.look_at(f_pos, Vector3.UP); bm.rotate_object_local(Vector3.RIGHT, PI * 0.5)
				bm.scale = Vector3(1.0, sp.distance_to(f_pos), 1.0)
			impact_sparks.global_position = f_pos + Vector3(0, 0.3, 0); impact_sparks.emitting = true
			cargo = minf(MAX_CARGO, cargo + 38.0 * delta)
			if cargo >= MAX_CARGO: order_return_to_refinery()

		State.RETURNING_TO_APPROACH:
			if not is_instance_valid(target_refinery):
				order_return_to_refinery()
				if not is_instance_valid(target_refinery): state = State.IDLE; return
			var app_p: Vector3 = target_refinery.get_approach_world_pos() if target_refinery.has_method("get_approach_world_pos") else target_refinery.global_position + Vector3(0.0, 0.0, 11.7)
			if glide_toward(app_p, 8.6, false, delta):
				if target_refinery.has_method("set_unloading_active"): target_refinery.set_unloading_active(true)
				state = State.REVERSING_TO_DOCK

		State.REVERSING_TO_DOCK:
			if not is_instance_valid(target_refinery):
				state = State.IDLE; return
			if target_refinery.has_method("set_unloading_active"): target_refinery.set_unloading_active(true)
			var dock_p: Vector3 = target_refinery.get_dock_world_pos() if target_refinery.has_method("get_dock_world_pos") else target_refinery.global_position + Vector3(0.0, 0.0, 6.22)
			if glide_toward(dock_p, 4.8, true, delta):
				state = State.UNLOADING

		State.UNLOADING:
			if not is_instance_valid(target_refinery):
				state = State.IDLE; return
			if target_refinery.has_method("set_unloading_active"): target_refinery.set_unloading_active(true)
			var doors_open := float(target_refinery.get("doors_open_amount")) if target_refinery.get("doors_open_amount") != null else 1.0
			if tip_angle > 0.32 and cargo > 0.5:
				var dumped := minf(75.0 * delta, cargo)
				cargo -= dumped
				if target_refinery.has_method("deposit_raw_ore"): target_refinery.deposit_raw_ore(dumped)
				if cargo <= 0.1:
					cargo = 0.0
					if target_refinery.has_method("begin_laser_smelting"): target_refinery.begin_laser_smelting()
					auto_assign_field()

	var pouring := is_tipping and tip_angle > 0.32 and cargo > 0.5 and is_instance_valid(target_refinery)
	pour_stream.visible = pouring
	if pouring:
		var pit_p: Vector3 = target_refinery.get_pit_world_pos() if target_refinery.has_method("get_pit_world_pos") else (target_refinery.global_position + Vector3(0.0, -0.85, 3.225))
		var tail_p := global_position + transform.basis.z * 1.65 + Vector3(0, 1.35, 0)
		pour_stream.global_position = (tail_p + pit_p) * 0.5
		pour_stream.look_at(pit_p, Vector3.UP); pour_stream.rotate_object_local(Vector3.RIGHT, PI * 0.5)
		pour_stream.scale = Vector3(1.0, tail_p.distance_to(pit_p), 1.0)
		impact_sparks.global_position = pit_p + Vector3(0, 0.25, 0); impact_sparks.emitting = true

	update_electro_grav_hover(delta)

func glide_toward(dest: Vector3, spd: float, reverse: bool, delta: float) -> bool:
	var to_d := Vector3(dest.x - global_position.x, 0.0, dest.z - global_position.z)
	var dist := to_d.length()
	if dist < 0.85:
		body_root.rotation.x = lerpf(body_root.rotation.x, 0.0, 5.0 * delta)
		return true
	var dir := to_d.normalized()
	var desired_yaw := atan2(dir.x, dir.z) if reverse else atan2(-dir.x, -dir.z)
	rotation.y = lerp_angle(rotation.y, desired_yaw, 5.5 * delta)
	body_root.rotation.x = lerpf(body_root.rotation.x, deg_to_rad(5.0 if reverse else -5.5), 5.0 * delta)
	global_position += dir * spd * delta
	return false

func update_electro_grav_hover(delta: float) -> void:
	var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
	var gy: float = float(terrain.get_height_at(global_position.x, global_position.z)) if (terrain and terrain.has_method("get_height_at")) else 0.0
	# Prevent dipping into excavated refinery pits by clamping floor height to nearby refinery base level
	for r in (get_tree().get_nodes_in_group("exotic_refineries") + get_tree().get_nodes_in_group("refineries")):
		if is_instance_valid(r):
			var rn := r as Node3D
			if Vector2(global_position.x - rn.global_position.x, global_position.z - rn.global_position.z).length() < 14.0:
				gy = maxf(gy, rn.global_position.y)
	var bob := sin(Time.get_ticks_msec() * 0.005) * 0.08
	global_position.y = lerpf(global_position.y, gy + hover_height + bob, 8.0 * delta)