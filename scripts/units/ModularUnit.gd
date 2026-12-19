extends CharacterBody3D

const ProjectileScript = preload("res://scripts/vfx/Projectile.gd")
const GravArcScript = preload("res://scripts/vfx/GravArcVFX.gd")

@export var chassis_id: String = "viper"
@export var propulsion_id: String = "wheels"
@export var turret_id: String = "cannon"
var team_color: Color = Color(0.26, 0.56, 0.95)

var max_hp: float = 100.0
var hp: float = 100.0
var move_speed: float = 8.5
var turn_speed: float = 4.6
var wheel_radius: float = 0.32
var prop_mode: String = "wheels"
var hover_time: float = 0.0
var grav_arc_vfx: Node3D = null
var thruster_plumes: Array[Node3D] = []
var thruster_particles: Array[CPUParticles3D] = []

var is_selected: bool = false
var selection_ring: MeshInstance3D
var body_root: Node3D
var current_prop_node: Node3D
var target_pos: Vector3
var has_target: bool = false
var bay_rollout_exit: Vector3 = Vector3.ZERO
var bay_rollout_rally: Vector3 = Vector3.ZERO
var is_bay_rolling_out: bool = false
var rollout_waypoints: Array[Vector3] = []
var combat_target: Node3D = null
var build_target: Node3D = null
var weld_beam: MeshInstance3D = null

var attack_range: float = 16.0
var weapon_damage: float = 35.0
var fire_interval: float = 1.15
var proj_type: String = "cannon"
var burst_count: int = 1
var burst_remaining: int = 0
var burst_timer: float = 0.0
var fire_cooldown: float = 0.0
var mg_toggle: bool = false

var wheel_pivots: Array[Node3D] = []
var steer_pivots: Array[Node3D] = []
var track_mat_l: StandardMaterial3D
var track_mat_r: StandardMaterial3D
var turret_node: Node3D
var barrel_node: Node3D
var muzzle_nodes: Array[Node3D] = []
var muzzle_light: OmniLight3D
var muzzle_timer: float = 0.0
var barrel_rest_pos: Vector3
var recoil_offset: float = 0.0

func _ready() -> void:
	add_to_group("player_units")
	if rollout_waypoints.size() > 0:
		target_pos = rollout_waypoints[0]
		has_target = true
	else:
		target_pos = global_position
	body_root = Node3D.new()
	add_child(body_root)
	create_selection_ring()
	assemble_from_ids(chassis_id, propulsion_id, turret_id)
	apply_team_colors()

func create_selection_ring() -> void:
	selection_ring = MeshInstance3D.new()
	var tm = TorusMesh.new(); tm.inner_radius = 1.25; tm.outer_radius = 1.4; tm.rings = 24; tm.ring_segments = 6
	var mat = StandardMaterial3D.new(); mat.albedo_color = Color(0.15, 0.95, 0.3, 0.9)
	mat.emission_enabled = true; mat.emission = Color(0.15, 0.95, 0.3); mat.emission_energy_multiplier = 2.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	selection_ring.mesh = tm; selection_ring.material_override = mat
	selection_ring.scale = Vector3(1.0, 0.15, 1.0); selection_ring.position.y = 0.05
	selection_ring.visible = false; add_child(selection_ring)

func start_bay_rollout(exit_pt: Vector3, rally_pt: Vector3) -> void:
	bay_rollout_exit = exit_pt
	bay_rollout_rally = rally_pt
	is_bay_rolling_out = true
	collision_layer = 0
	collision_mask = 0
	rotation.y = PI
	target_pos = exit_pt
	has_target = true
func set_selected(selected: bool) -> void:
	is_selected = selected
	if selection_ring: selection_ring.visible = selected
func assemble_from_ids(c_id: String, p_id: String, t_id: String) -> void:
	chassis_id = c_id; propulsion_id = p_id; turret_id = t_id
	for child in body_root.get_children(): child.queue_free()
	wheel_pivots.clear(); steer_pivots.clear(); muzzle_nodes.clear()
	track_mat_l = null; track_mat_r = null; turret_node = null; barrel_node = null

	var c_data = UnitCatalog.CHASSIS[c_id]
	var p_data = UnitCatalog.PROPULSION[p_id]
	var t_data = UnitCatalog.TURRETS[t_id]

	max_hp = c_data["hp"]; hp = max_hp
	move_speed = p_data["base_speed"] * c_data["speed_mult"]
	turn_speed = p_data["base_turn"] * c_data["turn_mult"]
	wheel_radius = p_data["wheel_radius"]; prop_mode = p_data["mode"]
	weapon_damage = t_data["damage"]; fire_interval = t_data["interval"]
	attack_range = t_data["range"]; proj_type = t_data["proj_type"]; burst_count = t_data["burst"]

	current_prop_node = p_data["scene"].instantiate()
	current_prop_node.scale = c_data["prop_scale"]
	body_root.add_child(current_prop_node)
	for child in current_prop_node.find_children("*", "MeshInstance3D", true, false):
		if child.name.begins_with("Wheel_") or child.name.begins_with("RoadWheel_"):
			var sp_y = Node3D.new(); sp_y.position = child.position; current_prop_node.add_child(sp_y)
			var sp_x = Node3D.new(); sp_y.add_child(sp_x); child.reparent(sp_x); child.position = Vector3.ZERO
			wheel_pivots.append(sp_x)
			if child.name.ends_with("FL") or child.name.ends_with("FR"): steer_pivots.append(sp_y)
		elif child is MeshInstance3D and child.name.begins_with("TrackBelt_"):
			var mat = child.get_active_material(0)
			if mat is StandardMaterial3D:
				var dup = mat.duplicate(); child.set_surface_override_material(0, dup)
				if child.name.ends_with("L"): track_mat_l = dup
				else: track_mat_r = dup

	var chassis = c_data["scene"].instantiate()
	body_root.add_child(chassis)

	var socket = chassis.find_child("Socket_Turret", true, false)
	turret_node = t_data["scene"].instantiate()
	if socket: socket.add_child(turret_node)
	else: body_root.add_child(turret_node)

	barrel_node = turret_node.find_child("Turret_Barrel", true, false)
	if barrel_node: barrel_rest_pos = barrel_node.position
	for child in turret_node.get_children():
		if child.name.begins_with("Socket_Muzzle"): muzzle_nodes.append(child)

	muzzle_light = OmniLight3D.new()
	muzzle_light.light_color = Color(1.0, 0.75, 0.25); muzzle_light.light_energy = 0.0; muzzle_light.omni_range = 6.0
	turret_node.add_child(muzzle_light)

func cycle_propulsion() -> void:
	var order = ["wheels", "tracks", "hover"]
	assemble_from_ids(chassis_id, order[(order.find(propulsion_id) + 1) % order.size()], turret_id)

func fire_weapon() -> void:
	fire_cooldown = fire_interval; burst_remaining = burst_count; burst_timer = 0.0
func spawn_barrel_smoke(pos: Vector3, dir: Vector3) -> void:
	var puff = CPUParticles3D.new(); puff.one_shot = true; puff.explosiveness = 1.0; puff.amount = 6; puff.lifetime = 0.35
	puff.direction = (dir + Vector3(0, 0.35, 0)).normalized(); puff.spread = 25.0; puff.initial_velocity_min = 1.8; puff.initial_velocity_max = 4.0; puff.gravity = Vector3(0, 1.2, 0)
	var curve = Curve.new(); curve.add_point(Vector2(0.0, 1.0)); curve.add_point(Vector2(1.0, 0.0)); puff.scale_amount_curve = curve
	var pmesh = QuadMesh.new(); pmesh.size = Vector2(0.55, 0.55)
	var pmat = StandardMaterial3D.new(); if ResourceLoader.exists("res://addons/kenney_particle_pack/smoke_07.png"): pmat.albedo_texture = ResourceLoader.load("res://addons/kenney_particle_pack/smoke_07.png") as Texture2D
	pmat.albedo_color = Color(0.75, 0.72, 0.68, 0.55); pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; pmat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pmesh.material = pmat; puff.mesh = pmesh; puff.position = pos; get_tree().current_scene.add_child(puff); puff.emitting = true
	get_tree().create_timer(0.45).timeout.connect(puff.queue_free)

func set_move_target(pos: Vector3) -> void:
	target_pos = Vector3(pos.x, global_position.y, pos.z); has_target = true

func set_attack_target(enemy: Node3D) -> void:
	combat_target = enemy
	if is_instance_valid(enemy) and global_position.distance_to(enemy.global_position) > attack_range * 0.85:
		set_move_target(enemy.global_position + (global_position - enemy.global_position).normalized() * (attack_range * 0.75))

func spawn_single_shot() -> void:
	if not turret_node or not is_instance_valid(combat_target): burst_remaining = 0; return
	recoil_offset = 0.24 if proj_type == "cannon" else 0.06; muzzle_timer = 0.06
	if muzzle_light: muzzle_light.light_energy = 4.5
	var fire_dir = (-turret_node.global_transform.basis.z).normalized()
	var spawn_pos = turret_node.global_position + (fire_dir * 1.2)
	if not muzzle_nodes.is_empty():
		mg_toggle = !mg_toggle
		spawn_pos = muzzle_nodes[(1 if mg_toggle else 0) % muzzle_nodes.size()].global_position
	if muzzle_light: muzzle_light.global_position = spawn_pos
	if proj_type != "mg": spawn_barrel_smoke(spawn_pos, fire_dir)
	var proj = Node3D.new(); proj.set_script(ProjectileScript)
	proj.proj_type = proj_type; proj.direction = fire_dir; proj.damage = weapon_damage
	proj.target_node = combat_target; proj.position = spawn_pos
	get_tree().current_scene.add_child(proj)

func _physics_process(delta: float) -> void:
	fire_cooldown = max(0.0, fire_cooldown - delta)
	if burst_remaining > 0:
		burst_timer -= delta
		if burst_timer <= 0.0:
			spawn_single_shot(); burst_remaining -= 1; burst_timer = 0.12
	if is_bay_rolling_out:
		var flat_exit := Vector3(bay_rollout_exit.x - global_position.x, 0.0, bay_rollout_exit.z - global_position.z)
		if flat_exit.length() > 0.35:
			var dir_e := flat_exit.normalized()
			rotation.y = lerp_angle(rotation.y, atan2(-dir_e.x, -dir_e.z), 10.0 * delta)
			global_position += dir_e * maxf(move_speed, 6.5) * delta
			animate_parts(delta, maxf(move_speed, 6.5), 0.0, 0.0)
			return
		else:
			is_bay_rolling_out = false
			collision_layer = 1
			collision_mask = 1
			set_move_target(bay_rollout_rally)
	process_constructor_ai(delta)
	update_combat_ai(delta)
	var forward_speed: float = 0.0; var steer_angle: float = 0.0; var turn_rate: float = 0.0
	if has_target:
		var to_target = target_pos - global_position; to_target.y = 0.0
		if to_target.length() <= 0.65 and rollout_waypoints.size() > 1:
			rollout_waypoints.pop_front()
			target_pos = rollout_waypoints[0]
			to_target = target_pos - global_position; to_target.y = 0.0
		if to_target.length() > 0.45:
			var angle_diff = (-global_transform.basis.z).signed_angle_to(to_target.normalized(), Vector3.UP)
			turn_rate = clamp(angle_diff, -turn_speed * delta, turn_speed * delta)
			rotate_y(turn_rate); steer_angle = clamp(angle_diff, -0.45, 0.45)
			forward_speed = move_speed * max(0.25, cos(angle_diff))
			velocity = -global_transform.basis.z * forward_speed
		else:
			has_target = false; velocity = Vector3.ZERO
	else:
		velocity = velocity.move_toward(Vector3.ZERO, move_speed * 3.0 * delta)
	for ally in get_tree().get_nodes_in_group("player_units"):
		if ally != self and is_instance_valid(ally):
			var away = global_position - ally.global_position; away.y = 0.0
			if away.length() < 2.4 and away.length() > 0.01: velocity += away.normalized() * 3.5
	velocity += get_separation_vector(2.9) * 5.5
	move_and_slide()
	var terrain = get_tree().current_scene.get_node_or_null("DesertTerrain")
	if terrain and terrain.has_method("get_height_at"):
		global_position.y = lerpf(global_position.y, terrain.get_height_at(global_position.x, global_position.z), 14.0 * delta)
	animate_parts(delta, forward_speed, steer_angle, turn_rate)

func update_combat_ai(delta: float) -> void:
	if is_constructor(): return
	if not is_instance_valid(combat_target) or global_position.distance_to(combat_target.global_position) > attack_range * 1.2:
		combat_target = null; var best_dist = attack_range
		for enemy in get_tree().get_nodes_in_group("enemies"):
			if is_instance_valid(enemy) and global_position.distance_to(enemy.global_position) < best_dist:
				best_dist = global_position.distance_to(enemy.global_position); combat_target = enemy
	if is_instance_valid(combat_target):
		if aim_turret_at(combat_target.global_position + Vector3(0, 0.5, 0), delta) and fire_cooldown <= 0.0 and burst_remaining <= 0:
			fire_weapon()

func animate_parts(delta: float, speed: float, steer_angle: float, turn_rate: float) -> void:
	if prop_mode == "hover":
		hover_time += delta * 5.0; body_root.position.y = 0.14 + sin(hover_time) * 0.05
		body_root.rotation.z = lerp(body_root.rotation.z, -turn_rate * 4.5, 8.0 * delta)
		body_root.rotation.x = lerp(body_root.rotation.x, -speed * 0.012, 8.0 * delta)
	else:
		body_root.position.y = 0.0; body_root.rotation.z = 0.0; body_root.rotation.x = 0.0
		for wp in wheel_pivots: wp.rotate_x(-(speed * delta) / (0.25 if wp.get_child(0).name.begins_with('Wheel_F') else wheel_radius))
		for sp in steer_pivots: sp.rotation.y = lerp_angle(sp.rotation.y, steer_angle, 10.0 * delta)
		if track_mat_l: track_mat_l.uv1_offset.x += (speed * 0.45 - turn_rate * 4.0) * delta
		if track_mat_r: track_mat_r.uv1_offset.x += (speed * 0.45 + turn_rate * 4.0) * delta
	if barrel_node:
		recoil_offset = move_toward(recoil_offset, 0.0, 1.4 * delta)
		barrel_node.position = barrel_rest_pos + Vector3(0, 0, recoil_offset)
	if muzzle_timer > 0.0:
		muzzle_timer -= delta
		if muzzle_timer <= 0.0 and muzzle_light: muzzle_light.light_energy = 0.0

func aim_turret_at(world_point: Vector3, delta: float) -> bool:
	if not turret_node: return false
	var local_target = turret_node.get_parent().to_local(world_point)
	var target_yaw = atan2(-local_target.x, -local_target.z)
	turret_node.rotation.y = lerp_angle(turret_node.rotation.y, target_yaw, 7.0 * delta)
	return abs(angle_difference(turret_node.rotation.y, target_yaw)) < 0.15

func apply_team_colors() -> void:
	var col := Color(0.26, 0.56, 0.95)
	if team_color.a > 0.1 and (team_color.r + team_color.g + team_color.b) > 0.05:
		col = team_color
	for m in body_root.find_children("*", "MeshInstance3D", true, false):
		var n: String = m.name
		var is_team_part := (
			n.contains("ArmoredSkirt") or
			n.contains("TrackSkirt") or
			n.contains("HoverPad") or
			(n.contains("Thruster") and not n.contains("ThrusterGlow")) or
			n.contains("DualHMG_Head") or
			n.contains("Turret_Head") or
			n.contains("Rocket_Box")
		)
		if is_team_part and m.mesh:
			for s in range(m.mesh.get_surface_count()):
				var base_mat = m.get_active_material(s)
				var mat := StandardMaterial3D.new()
				if base_mat is StandardMaterial3D:
					mat = base_mat.duplicate()
				mat.albedo_color = col
				m.set_surface_override_material(s, mat)

func is_constructor() -> bool:
	return turret_id == "truck"

func set_build_target(pool: Node3D) -> void:
	build_target = pool
	combat_target = null
	if is_instance_valid(pool):
		set_move_target(pool.global_position)

func process_constructor_ai(delta: float) -> void:
	if not is_constructor() or not is_instance_valid(build_target) or (build_target.has_method("is_built") and build_target.is_built()):
		build_target = null
		if weld_beam: weld_beam.visible = false
		return
	var weld_reach := 16.5 if build_target.is_in_group("unit_assembly_bays") else 10.5; var dist := global_position.distance_to(build_target.global_position)
	if dist <= weld_reach:
		set_move_target(global_position)
		var to_pool := build_target.global_position - global_position; to_pool.y = 0
		if turret_node and to_pool.length() > 0.1:
			var target_yaw := atan2(-to_pool.x, -to_pool.z) - rotation.y
			turret_node.rotation.y = lerp_angle(turret_node.rotation.y, target_yaw, 10.0 * delta)
		if not weld_beam:
			weld_beam = MeshInstance3D.new()
			var cm := CylinderMesh.new(); cm.top_radius = 0.05; cm.bottom_radius = 0.05; cm.height = 1.0
			var wmat := StandardMaterial3D.new(); wmat.albedo_color = Color(0.25, 0.92, 1.0, 0.85)
			wmat.emission_enabled = true; wmat.emission = Color(0.2, 0.85, 1.0); wmat.emission_energy_multiplier = 4.5
			weld_beam.mesh = cm; weld_beam.material_override = wmat
			get_tree().current_scene.add_child(weld_beam)
		var start_p := global_position + Vector3(0, 1.1, 0)
		var end_p := build_target.global_position + Vector3(0, 0.4, 0)
		weld_beam.visible = true
		weld_beam.global_position = (start_p + end_p) * 0.5
		weld_beam.look_at(end_p, Vector3.UP)
		weld_beam.rotate_object_local(Vector3.RIGHT, PI * 0.5)
		weld_beam.scale = Vector3(1.0, start_p.distance_to(end_p), 1.0)
		if build_target.advance_construction(delta):
			weld_beam.visible = false
			build_target = null
	else:
		if weld_beam: weld_beam.visible = false

func get_separation_vector(radius: float = 2.8) -> Vector3:
	var push := Vector3.ZERO
	for other in get_tree().get_nodes_in_group("player_units"):
		if other == self or not is_instance_valid(other):
			continue
		var diff := global_position - (other as Node3D).global_position
		diff.y = 0.0
		var dist := diff.length()
		if dist > 0.01 and dist < radius:
			var away := diff / dist
			var side := Vector3(-away.z, 0.0, away.x)
			var weight := (radius - dist) / radius
			push += (away * 1.15 + side * 0.65) * weight
	return push
