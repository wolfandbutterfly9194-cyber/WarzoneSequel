extends CharacterBody3D

const ANIM_DIR := "res://assets/animations/"
const XBOT_PATH := "res://assets/animations/X Bot.fbx"
const ANX5_PATH := "res://assets/models/weapons/anx5_magcel.glb"
const ShellScene := preload("res://scripts/vfx/Projectile.gd")
const ExplosionScene := preload("res://scripts/vfx/ExplosionVFX.gd")

var synapse_active: bool = false
var is_selected: bool = false
var is_aiming: bool = false
var is_firing: bool = false
var cam_yaw: float = 0.0
var cam_pitch: float = -0.04
var weapon_idx: int = 0
const WEAPON_NAMES := ["ANX-5 MAGCEL ASSAULT RIFLE", "ARC PLASMA SCATTERGUN", "SHOULDER MICRO-MISSILES"]
var fire_cd: float = 0.0
var melee_cd: float = 0.0
var melee_timer: float = 0.0
var recoil_pitch: float = 0.0
var aim_bones: Array[int] = []

var rig_root: Node3D
var mech_torso: Node3D
var mech_arm_l: Node3D
var mech_arm_r: Node3D
var mech_leg_l: Node3D
var mech_leg_r: Node3D
var walk_phase: float = 0.0
var skel: Skeleton3D
var anim_player: AnimationPlayer
var cam_pivot: Node3D
var cam_arm: SpringArm3D
var tps_cam: Camera3D
var muzzle_pt: Node3D
var muzzle_flash: MeshInstance3D
var muzzle_light: OmniLight3D
var flash_timer: float = 0.0
var laser_beam: MeshInstance3D
var melee_arc: MeshInstance3D
var sel_ring: MeshInstance3D
func _ready() -> void:
	add_to_group("player_units")
	add_to_group("commander_suit")
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new(); cap.radius = 0.42; cap.height = 1.85
	col.shape = cap; col.position.y = 0.92; add_child(col)

	sel_ring = MeshInstance3D.new()
	var rtm := TorusMesh.new(); rtm.inner_radius = 0.62; rtm.outer_radius = 0.72
	var rmat := StandardMaterial3D.new(); rmat.albedo_color = Color(0.25, 0.90, 1.0); rmat.emission_enabled = true; rmat.emission = Color(0.2, 0.85, 1.0); rmat.emission_energy_multiplier = 3.0
	sel_ring.mesh = rtm; sel_ring.material_override = rmat; sel_ring.scale = Vector3(1, 0.15, 1); sel_ring.position.y = 0.05; sel_ring.visible = false
	
	add_child(sel_ring)

	var xbot_res := ResourceLoader.load(XBOT_PATH) as PackedScene if ResourceLoader.exists(XBOT_PATH) else null
	if xbot_res:
		rig_root = xbot_res.instantiate()
	else:
		rig_root = Node3D.new()
	rig_root.rotation.y = PI
	add_child(rig_root)
	for c in rig_root.find_children("*", "Skeleton3D", true, false): skel = c as Skeleton3D; break
	for c in rig_root.find_children("*", "AnimationPlayer", true, false): anim_player = c as AnimationPlayer; break
	if not anim_player: anim_player = AnimationPlayer.new(); rig_root.add_child(anim_player)
	load_mixamo_animations()
	dress_blue_project_armor()
	setup_re4_camera()
func set_selected(val: bool) -> void:
	is_selected = val and not synapse_active
	if sel_ring: sel_ring.visible = is_selected

func is_constructor() -> bool:
	return false

func set_move_target(_pos: Vector3) -> void:
	pass

func play_ps_anim(anim_key: String, blend: float = 0.16, force: bool = false) -> void:
	if not anim_player: return
	if anim_player.has_animation(anim_key) and (force or anim_player.current_animation != anim_key):
		anim_player.play(anim_key, blend)

func load_mixamo_animations() -> void:
	if not anim_player: return
	var lib := AnimationLibrary.new()
	var skel_rel := String(rig_root.get_path_to(skel)) if skel else "Armature/Skeleton3D"
	var files := {
		"idle": "rifle aiming idle.fbx",
		"run": "rifle run.fbx",
		"walk": "walking.fbx",
		"walk_back": "walking backwards.fbx",
		"run_back": "run backwards.fbx",
		"strafe_l": "strafe.fbx",
		"strafe_r": "strafe (2).fbx",
		"jump": "jump forward.fbx"
	}
	for key in files:
		var path: String = ANIM_DIR + files[key]
		if ResourceLoader.exists(path):
			var packed := load(path) as PackedScene
			if packed:
				var tmp := packed.instantiate()
				var ap: AnimationPlayer = null
				for c in tmp.find_children("*", "AnimationPlayer", true, false): ap = c as AnimationPlayer; break
				if ap and ap.get_animation_list().size() > 0:
					var anim := ap.get_animation(ap.get_animation_list()[0]).duplicate() as Animation
					anim.loop_mode = Animation.LOOP_NONE if key == "jump" else Animation.LOOP_LINEAR
					for ti in range(anim.get_track_count()):
						var pstr := String(anim.track_get_path(ti))
						if pstr.contains(":"):
							anim.track_set_path(ti, NodePath(skel_rel + ":" + pstr.substr(pstr.find(":") + 1)))
						if anim.track_get_type(ti) == Animation.TYPE_POSITION_3D:
							if pstr.contains("Hips") or not pstr.contains(":"):
								for ki in range(anim.track_get_key_count(ti)):
									var kv: Vector3 = anim.track_get_key_value(ti, ki)
									anim.track_set_key_value(ti, ki, Vector3(0.0, kv.y, 0.0))
					lib.add_animation(key, anim)
				tmp.queue_free()
	if anim_player.has_animation_library(""): anim_player.remove_animation_library("")
	anim_player.add_animation_library("", lib)
	play_ps_anim("idle", 0.1)

func dress_blue_project_armor() -> void:
	var armor_m := StandardMaterial3D.new(); armor_m.albedo_color = Color(0.08, 0.24, 0.56); armor_m.metallic = 0.85; armor_m.roughness = 0.25
	var joint_m := StandardMaterial3D.new(); joint_m.albedo_color = Color(0.14, 0.17, 0.22); joint_m.metallic = 0.90; joint_m.roughness = 0.30
	var cyan_m  := StandardMaterial3D.new(); cyan_m.albedo_color = Color(0.25, 0.92, 1.0); cyan_m.emission_enabled = true; cyan_m.emission = Color(0.20, 0.88, 1.0); cyan_m.emission_energy_multiplier = 3.6
	for m in rig_root.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		mi.material_override = joint_m if mi.name.to_lower().contains("joint") else armor_m

	var rhand: BoneAttachment3D = null
	if skel:
		for bi in range(skel.get_bone_count()):
			if skel.get_bone_name(bi).contains("RightHand"):
				rhand = BoneAttachment3D.new(); rhand.name = "RightHandAttach"; rhand.bone_name = skel.get_bone_name(bi); skel.add_child(rhand)
				break
	if rhand:
		var wpn_holder := Node3D.new(); wpn_holder.name = "ANX5_WeaponHolder"; wpn_holder.scale = Vector3(1.25, 1.25, 1.25); rhand.add_child(wpn_holder)
		if ResourceLoader.exists(ANX5_PATH):
			var anx_scene := ResourceLoader.load(ANX5_PATH) as PackedScene
			if anx_scene: wpn_holder.add_child(anx_scene.instantiate())
		muzzle_pt = Node3D.new(); muzzle_pt.position = Vector3(0.0, 0.115, -0.66); wpn_holder.add_child(muzzle_pt)
		muzzle_flash = MeshInstance3D.new(); var mfm := QuadMesh.new(); mfm.size = Vector2(0.34, 0.34)
		var mfmat := StandardMaterial3D.new()
		if ResourceLoader.exists("res://addons/kenney_particle_pack/muzzle_02.png"):
			mfmat.albedo_texture = ResourceLoader.load("res://addons/kenney_particle_pack/muzzle_02.png") as Texture2D
		mfmat.albedo_color = Color(0.55, 0.92, 1.0); mfmat.emission_enabled = true; mfmat.emission = Color(0.22, 0.80, 1.0)
		mfmat.emission_energy_multiplier = 5.5; mfmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mfmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; mfmat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; mfmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		muzzle_flash.mesh = mfm; muzzle_flash.material_override = mfmat; muzzle_flash.visible = false; muzzle_pt.add_child(muzzle_flash)
		muzzle_light = OmniLight3D.new(); muzzle_light.light_color = Color(0.25, 0.82, 1.0); muzzle_light.light_energy = 0.0; muzzle_light.omni_range = 7.5; muzzle_pt.add_child(muzzle_light)

	laser_beam = MeshInstance3D.new(); var lcm := CylinderMesh.new(); lcm.top_radius = 0.007; lcm.bottom_radius = 0.007; lcm.height = 1.0
	var lmat := StandardMaterial3D.new(); lmat.albedo_color = Color(1.0, 0.12, 0.08, 0.80); lmat.emission_enabled = true; lmat.emission = Color(1.0, 0.1, 0.05); lmat.emission_energy_multiplier = 4.0; lmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	laser_beam.mesh = lcm; laser_beam.material_override = lmat; laser_beam.visible = false; get_tree().current_scene.add_child(laser_beam)

	melee_arc = MeshInstance3D.new(); var atm := TorusMesh.new(); atm.inner_radius = 1.15; atm.outer_radius = 1.55
	melee_arc.mesh = atm; melee_arc.material_override = cyan_m; melee_arc.scale = Vector3(1, 0.12, 1); melee_arc.position = Vector3(0, 1.15, -0.6); melee_arc.visible = false; add_child(melee_arc)
func setup_re4_camera() -> void:
	cam_pivot = Node3D.new(); cam_pivot.position = Vector3(0.0, 1.48, 0.0); add_child(cam_pivot)
	tps_cam = Camera3D.new(); tps_cam.position = Vector3(0.56, 0.12, 2.35); tps_cam.fov = 58.0; cam_pivot.add_child(tps_cam)
func set_synapse_active(active: bool) -> void:
	synapse_active = active
	if sel_ring: sel_ring.visible = false
	if active:
		cam_yaw = rotation.y; cam_pitch = -0.04; Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		if tps_cam:
			tps_cam.current = true
			tps_cam.make_current()
	else:
		is_aiming = false; is_firing = false; if laser_beam: laser_beam.visible = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _unhandled_input(event: InputEvent) -> void:
	if not synapse_active:
		is_firing = false
		return
	if event is InputEventMouseMotion:
		var sens := 0.0022 if is_aiming else 0.0034
		cam_yaw -= event.relative.x * sens
		cam_pitch = clampf(cam_pitch - event.relative.y * sens, -0.75, 0.65)
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			is_aiming = event.pressed
		elif event.button_index == MOUSE_BUTTON_LEFT:
			is_firing = event.pressed
			if is_firing and fire_cd <= 0.0:
				fire_weapon()
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			weapon_idx = (weapon_idx + 1) % 3
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			weapon_idx = (weapon_idx + 2) % 3
	elif event is InputEventKey and event.pressed:
		if event.keycode == KEY_1: weapon_idx = 0
		elif event.keycode == KEY_2: weapon_idx = 1
		elif event.keycode == KEY_3: weapon_idx = 2
		elif event.keycode == KEY_F: trigger_melee()

func _physics_process(delta: float) -> void:
	fire_cd = maxf(0.0, fire_cd - delta)
	melee_cd = maxf(0.0, melee_cd - delta)
	if melee_timer > 0.0:
		melee_timer -= delta
		if melee_arc:
			melee_arc.visible = melee_timer > 0.0
			melee_arc.rotate_y(16.0 * delta)
	if not is_on_floor():
		velocity.y -= 22.0 * delta
	if not synapse_active:
		is_firing = false
		velocity.x = move_toward(velocity.x, 0.0, 12.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, 12.0 * delta)
		move_and_slide()
		if anim_player and anim_player.current_animation != "idle" and anim_player.has_animation("idle"):
			anim_player.play("idle", 0.2)
		return

	if not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		is_firing = false

	tps_cam.fov = lerpf(tps_cam.fov, 40.0 if is_aiming else 58.0, 12.0 * delta)
	tps_cam.position = tps_cam.position.lerp(Vector3(0.52, 0.14, 1.32) if is_aiming else Vector3(0.56, 0.12, 2.35), 12.0 * delta)
	rotation.y = cam_yaw
	cam_pivot.rotation.x = cam_pitch

	var in_vec := Vector2.ZERO
	if Input.is_key_pressed(KEY_W): in_vec.y += 1.0
	if Input.is_key_pressed(KEY_S): in_vec.y -= 1.0
	if Input.is_key_pressed(KEY_A): in_vec.x -= 1.0
	if Input.is_key_pressed(KEY_D): in_vec.x += 1.0
	var t_node := get_tree().current_scene.get_node_or_null("DesertTerrain")
	var grounded := is_on_floor() or (t_node != null and global_position.y <= float(t_node.get_height_at(global_position.x, global_position.z)) + 0.12)
	if Input.is_key_pressed(KEY_SPACE) and grounded:
		velocity.y = 8.2
		if anim_player and anim_player.has_animation("jump"):
			anim_player.play("jump", 0.1)

	var sprinting := Input.is_key_pressed(KEY_SHIFT) and not is_aiming and in_vec.y > 0.1
	var spd := 1.65 if is_aiming else (4.25 if sprinting else 1.85)
	if anim_player: anim_player.speed_scale = 1.05
	var move_dir := (Vector3(-sin(cam_yaw), 0.0, -cos(cam_yaw)) * in_vec.y + Vector3(cos(cam_yaw), 0.0, -sin(cam_yaw)) * in_vec.x)
	if move_dir.length() > 0.01: move_dir = move_dir.normalized()
	velocity.x = move_dir.x * spd
	velocity.z = move_dir.z * spd
	move_and_slide()
	if rig_root: rig_root.position = Vector3.ZERO
	var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
	if terrain and terrain.has_method("get_height_at"):
		var gy := float(terrain.get_height_at(global_position.x, global_position.z))
		if global_position.y < gy:
			global_position.y = gy
			if velocity.y < 0.0: velocity.y = 0.0

	if is_firing and fire_cd <= 0.0:
		fire_weapon()
	update_locomotion_anim(in_vec, sprinting)
	update_aim_laser()

func update_locomotion_anim(in_vec: Vector2, sprinting: bool) -> void:
	if not anim_player: return
	var cur := anim_player.current_animation
	if (cur == "jump" or cur == "kick") and anim_player.is_playing():
		return
	var desired := "idle"
	if in_vec.length() > 0.1:
		if absf(in_vec.x) > absf(in_vec.y):
			desired = "strafe_l" if in_vec.x < 0.0 else "strafe_r"
		elif in_vec.y > 0.0:
			desired = "run" if sprinting else "walk"
		else:
			desired = "run_back" if sprinting else "walk_back"
	play_ps_anim(desired, 0.16)
func get_aim_direction() -> Vector3:
	var aim_basis := Basis(Vector3.UP, cam_yaw) * Basis(Vector3.RIGHT, cam_pitch)
	return (-aim_basis.z).normalized()

func get_aim_hit_point() -> Vector3:
	var ray_dir := get_aim_direction()
	var ray_orig := cam_pivot.global_position + ray_dir * 1.2
	var q := PhysicsRayQueryParameters3D.create(ray_orig, ray_orig + ray_dir * 120.0)
	q.exclude = [self.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	return hit["position"] if not hit.is_empty() else (ray_orig + ray_dir * 95.0)

func update_aim_laser() -> void:
	if not laser_beam: return
	laser_beam.visible = is_aiming and muzzle_pt != null
	if laser_beam.visible:
		var p0 := muzzle_pt.global_position
		var p1 := get_aim_hit_point()
		laser_beam.global_position = (p0 + p1) * 0.5
		laser_beam.look_at(p1, Vector3.UP)
		laser_beam.rotate_object_local(Vector3.RIGHT, PI * 0.5)
		laser_beam.scale = Vector3(1.0, p0.distance_to(p1), 1.0)

func fire_weapon() -> void:
	if not muzzle_pt: return
	recoil_pitch = minf(recoil_pitch + 0.045, 0.16)
	flash_timer = 0.055
	var p0 := muzzle_pt.global_position
	var target_p := get_aim_hit_point()
	var ptype := "magcel" if weapon_idx == 0 else ("plasma" if weapon_idx == 1 else "rocket")
	var w_col := Color(0.22, 0.86, 1.0) if weapon_idx == 0 else (Color(0.62, 0.25, 1.0) if weapon_idx == 1 else Color(1.0, 0.45, 0.12))
	if muzzle_light: muzzle_light.light_color = w_col
	if muzzle_flash and muzzle_flash.material_override:
		(muzzle_flash.material_override as StandardMaterial3D).emission = w_col
		(muzzle_flash.material_override as StandardMaterial3D).albedo_color = w_col
	var pellets := 6 if weapon_idx == 1 else 1
	fire_cd = 0.13 if weapon_idx == 0 else (0.55 if weapon_idx == 1 else 0.72)
	var dmg := 24.0 if weapon_idx == 0 else (18.0 if weapon_idx == 1 else 95.0)
	for pi in range(pellets):
		var dir := (target_p - p0).normalized()
		if pellets > 1:
			dir = (dir + Vector3(randf_range(-0.07, 0.07), randf_range(-0.04, 0.04), randf_range(-0.07, 0.07))).normalized()
		var sh := Node3D.new()
		sh.set_script(ShellScene)
		sh.proj_type = ptype
		sh.direction = dir
		sh.damage = dmg
		get_tree().current_scene.add_child(sh)
		sh.launch(p0, dir, ptype, dmg)
func trigger_melee() -> void:
	if melee_cd > 0.0: return
	melee_cd = 0.65; melee_timer = 0.30; 
	var fwd := Vector3(-sin(cam_yaw), 0.0, -cos(cam_yaw)); velocity += fwd * 9.5
	var hit_center := global_position + fwd * 1.45 + Vector3(0, 1.0, 0)
	for enemy in get_tree().get_nodes_in_group("enemy_targets"):
		if is_instance_valid(enemy) and (enemy as Node3D).global_position.distance_to(hit_center) <= 2.8:
			if enemy.has_method("take_damage"): enemy.take_damage(65.0)
			var ex := Node3D.new(); ex.set_script(ExplosionScene); get_tree().current_scene.add_child(ex); ex.global_position = (enemy as Node3D).global_position + Vector3(0, 1.0, 0)

class AimPitchModifier extends SkeletonModifier3D:
	var suit_owner: Node = null
	func find_bone_idx(sk: Skeleton3D, hint: String) -> int:
		for bi in range(sk.get_bone_count()):
			if sk.get_bone_name(bi).contains(hint): return bi
		return -1

	func apply_world_pitch(sk: Skeleton3D, bi: int, pitch_rad: float) -> void:
		if bi < 0: return
		var p_idx := sk.get_bone_parent(bi)
		var p_basis := sk.global_transform.basis
		if p_idx >= 0: p_basis = p_basis * sk.get_bone_global_pose(p_idx).basis
		var world_right: Vector3 = suit_owner.global_transform.basis.x.normalized()
		var local_axis := (p_basis.inverse() * world_right).normalized()
		sk.set_bone_pose_rotation(bi, Quaternion(local_axis, pitch_rad) * sk.get_bone_pose_rotation(bi))

	func _process_modification() -> void:
		var sk := get_skeleton()
		if not sk or not suit_owner or not suit_owner.synapse_active:
			return
		var total_pitch: float = suit_owner.cam_pitch + suit_owner.recoil_pitch
		apply_world_pitch(sk, find_bone_idx(sk, "Spine1"), total_pitch * 0.35)
		apply_world_pitch(sk, find_bone_idx(sk, "Spine2"), total_pitch * 0.40)
		apply_world_pitch(sk, find_bone_idx(sk, "Head"), total_pitch * 0.25)
		var sb: Basis = suit_owner.global_transform.basis
		var aim_basis := sb.rotated(sb.x.normalized(), total_pitch)
		var wh := suit_owner.find_child("ANX5_WeaponHolder", true, false) as Node3D
		var rh := suit_owner.find_child("RightHandAttach", true, false) as Node3D
		if wh and rh:
			wh.global_transform = Transform3D(aim_basis.scaled(Vector3(1.18, 1.18, 1.18)), rh.global_position - aim_basis.z * 0.06 + aim_basis.y * 0.01)

func _process(delta: float) -> void:
	recoil_pitch = move_toward(recoil_pitch, 0.0, 0.65 * delta)
	if flash_timer > 0.0:
		flash_timer -= delta
		if muzzle_flash:
			muzzle_flash.visible = flash_timer > 0.0
			muzzle_flash.rotate_z(24.0 * delta)
		if muzzle_light:
			muzzle_light.light_energy = 5.5 if flash_timer > 0.0 else 0.0
	if skel and skel.get_node_or_null("AimPitchMod") == null:
		var mod := AimPitchModifier.new()
		mod.name = "AimPitchMod"
		mod.suit_owner = self
		skel.add_child(mod)
