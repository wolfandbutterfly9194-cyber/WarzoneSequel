extends CharacterBody3D

const FBX_PATH := "res://assets/models/marauders/Meshy_AI_Cyborg_Flesh_Abomination_20261217_animated_mixamo_All_animation.fbx"
const TEX_ALBEDO := "res://assets/models/marauders/Meshy_AI_Cyborg_Flesh_Abomination_20261217_animated_mixamo_All_animation.png"
const TEX_METAL  := "res://assets/models/marauders/Meshy_AI_Cyborg_Flesh_Abomination_20261217_animated_mixamo_All_animation_metallic.png"
const TEX_NORMAL := "res://assets/models/marauders/Meshy_AI_Cyborg_Flesh_Abomination_20261217_animated_mixamo_All_animation_normal.png"
const TEX_ROUGH  := "res://assets/models/marauders/Meshy_AI_Cyborg_Flesh_Abomination_20261217_animated_mixamo_All_animation_roughness.png"
const ExplosionScript := preload("res://scripts/vfx/ExplosionVFX.gd")

var max_hp: float = 185.0
var hp: float = 185.0
var move_speed: float = 6.2
var aggro_range: float = 24.0
var attack_range: float = 2.45
var attack_damage: float = 22.0
var attack_cd: float = 0.0
var stagger_timer: float = 0.0
var is_dead: bool = false

var home_pos: Vector3
var patrol_target: Vector3
var patrol_wait: float = 1.5
var target_unit: Node3D = null

var rig_root: Node3D
var anim_player: AnimationPlayer
var hp_bar_fill: MeshInstance3D
var slash_vfx: MeshInstance3D
var slash_timer: float = 0.0
var attack_idx: int = 0

func _ready() -> void:
	add_to_group("enemies")
	add_to_group("enemy_targets")
	add_to_group("marauders")
	home_pos = global_position
	patrol_target = home_pos

	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new(); cap.radius = 0.52; cap.height = 2.1
	col.shape = cap; col.position.y = 1.05; add_child(col)

	if ResourceLoader.exists(FBX_PATH):
		var pk := ResourceLoader.load(FBX_PATH) as PackedScene
		if pk:
			rig_root = pk.instantiate()
			rig_root.position.y = 0.02
			add_child(rig_root)

	if rig_root:
		apply_pbr_textures()
		for c in rig_root.find_children("*", "AnimationPlayer", true, false):
			anim_player = c as AnimationPlayer
			break
		strip_root_motion_and_setup_loops()
		play_anim_by_hint("Idle")

	build_hp_bar()
	build_slash_arc()

func apply_pbr_textures() -> void:
	var mat := StandardMaterial3D.new()
	if ResourceLoader.exists(TEX_ALBEDO): mat.albedo_texture = ResourceLoader.load(TEX_ALBEDO) as Texture2D
	if ResourceLoader.exists(TEX_METAL):
		mat.metallic_texture = ResourceLoader.load(TEX_METAL) as Texture2D
		mat.metallic = 1.0
	if ResourceLoader.exists(TEX_ROUGH):
		mat.roughness_texture = ResourceLoader.load(TEX_ROUGH) as Texture2D
		mat.roughness = 1.0
	if ResourceLoader.exists(TEX_NORMAL):
		mat.normal_enabled = true
		mat.normal_texture = ResourceLoader.load(TEX_NORMAL) as Texture2D
	for m in rig_root.find_children("*", "MeshInstance3D", true, false):
		(m as MeshInstance3D).material_override = mat

func strip_root_motion_and_setup_loops() -> void:
	if not anim_player: return
	for aname in anim_player.get_animation_list():
		var anim := anim_player.get_animation(aname)
		if not anim: continue
		var low := aname.to_lower()
		if low.contains("idle") or low.contains("run") or low.contains("walk"):
			anim.loop_mode = Animation.LOOP_LINEAR
		else:
			anim.loop_mode = Animation.LOOP_NONE
		for ti in range(anim.get_track_count()):
			if anim.track_get_type(ti) == Animation.TYPE_POSITION_3D:
				var pstr := String(anim.track_get_path(ti)).to_lower()
				if pstr.contains("hips") or pstr.contains("root"):
					for ki in range(anim.track_get_key_count(ti)):
						var kv: Vector3 = anim.track_get_key_value(ti, ki)
						anim.track_set_key_value(ti, ki, Vector3(0.0, kv.y, 0.0))

func find_anim_name(hint: String) -> String:
	if not anim_player: return ""
	var h := hint.to_lower()
	for aname in anim_player.get_animation_list():
		if aname.to_lower().contains(h):
			return aname
	return ""

func play_anim_by_hint(hint: String, blend: float = 0.16, force: bool = false) -> void:
	if not anim_player: return
	var match_name := find_anim_name(hint)
	if match_name != "" and (force or anim_player.current_animation != match_name):
		anim_player.play(match_name, blend)

func build_hp_bar() -> void:
	var bg := MeshInstance3D.new()
	var qbg := QuadMesh.new(); qbg.size = Vector2(1.35, 0.14)
	var mbg := StandardMaterial3D.new(); mbg.albedo_color = Color(0.08, 0.08, 0.10, 0.85); mbg.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mbg.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; mbg.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bg.mesh = qbg; bg.material_override = mbg; bg.position.y = 2.42; add_child(bg)

	hp_bar_fill = MeshInstance3D.new()
	var qfg := QuadMesh.new(); qfg.size = Vector2(1.29, 0.09)
	var mfg := StandardMaterial3D.new(); mfg.albedo_color = Color(0.95, 0.18, 0.14); mfg.emission_enabled = true; mfg.emission = Color(0.90, 0.12, 0.08); mfg.emission_energy_multiplier = 2.2; mfg.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; mfg.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hp_bar_fill.mesh = qfg; hp_bar_fill.material_override = mfg; hp_bar_fill.position = Vector3(0, 2.42, 0.01); add_child(hp_bar_fill)

func build_slash_arc() -> void:
	slash_vfx = MeshInstance3D.new()
	var tm := TorusMesh.new(); tm.inner_radius = 0.95; tm.outer_radius = 1.45
	var sm := StandardMaterial3D.new(); sm.albedo_color = Color(1.0, 0.22, 0.10, 0.85); sm.emission_enabled = true; sm.emission = Color(1.0, 0.15, 0.05); sm.emission_energy_multiplier = 4.5; sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	slash_vfx.mesh = tm; slash_vfx.material_override = sm; slash_vfx.scale = Vector3(1.0, 0.10, 1.0); slash_vfx.position = Vector3(0, 1.15, 0.85); slash_vfx.visible = false
	add_child(slash_vfx)

func _physics_process(delta: float) -> void:
	if is_dead: return
	attack_cd = maxf(0.0, attack_cd - delta)
	stagger_timer = maxf(0.0, stagger_timer - delta)
	if slash_timer > 0.0:
		slash_timer -= delta
		if slash_vfx:
			slash_vfx.visible = slash_timer > 0.0
			slash_vfx.rotate_y(18.0 * delta)

	if stagger_timer > 0.0:
		velocity = velocity.move_toward(Vector3.ZERO, 12.0 * delta)
		move_and_slide()
		snap_to_terrain()
		return

	find_nearest_player_unit()
	if is_instance_valid(target_unit):
		var to_t := target_unit.global_position - global_position; to_t.y = 0.0
		var dist := to_t.length()
		if dist > 0.05:
			var target_yaw := atan2(to_t.x, to_t.z)
			rotation.y = lerp_angle(rotation.y, target_yaw, 10.0 * delta)
		if dist > attack_range:
			var dir := to_t.normalized()
			velocity.x = dir.x * move_speed
			velocity.z = dir.z * move_speed
			play_anim_by_hint("Running", 0.15)
		else:
			velocity.x = move_toward(velocity.x, 0.0, 16.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 16.0 * delta)
			if attack_cd <= 0.0:
				perform_claw_attack()
	else:
		process_patrol(delta)

	move_and_slide()
	snap_to_terrain()

func process_patrol(delta: float) -> void:
	var to_p := patrol_target - global_position; to_p.y = 0.0
	if to_p.length() > 0.65:
		rotation.y = lerp_angle(rotation.y, atan2(to_p.x, to_p.z), 6.0 * delta)
		var d := to_p.normalized()
		velocity.x = d.x * (move_speed * 0.42)
		velocity.z = d.z * (move_speed * 0.42)
		play_anim_by_hint("Walking", 0.2)
	else:
		velocity.x = move_toward(velocity.x, 0.0, 10.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, 10.0 * delta)
		play_anim_by_hint("Idle", 0.25)
		patrol_wait -= delta
		if patrol_wait <= 0.0:
			patrol_wait = randf_range(2.0, 4.2)
			patrol_target = home_pos + Vector3(randf_range(-7.5, 7.5), 0.0, randf_range(-7.5, 7.5))

func find_nearest_player_unit() -> void:
	var best_d := aggro_range
	var best_u: Node3D = null
	for u in get_tree().get_nodes_in_group("player_units"):
		if is_instance_valid(u):
			var d := global_position.distance_to((u as Node3D).global_position)
			if d < best_d:
				best_d = d
				best_u = u as Node3D
	target_unit = best_u

func perform_claw_attack() -> void:
	var attacks := ["Left_Slash", "Thrust_Slash", "Punch_Combo", "Charged_Slash"]
	var chosen: String = attacks[attack_idx % attacks.size()]
	attack_idx += 1
	var is_heavy := (chosen == "Charged_Slash")
	attack_cd = 1.35 if is_heavy else 0.95
	slash_timer = 0.28
	play_anim_by_hint(chosen, 0.1, true)

	var hit_pos := global_position + transform.basis.z * 1.35 + Vector3(0, 1.1, 0)
	var boom := Node3D.new(); boom.set_script(ExplosionScript)
	boom.blast_scale = 0.55 if is_heavy else 0.32
	boom.blast_color = Color(1.0, 0.18, 0.08)
	boom.is_bullet_hit = true
	boom.position = hit_pos
	get_tree().current_scene.add_child(boom)

	if is_instance_valid(target_unit) and target_unit.has_method("take_damage"):
		target_unit.take_damage(attack_damage * (1.65 if is_heavy else 1.0))

func snap_to_terrain() -> void:
	var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
	if terrain and terrain.has_method("get_height_at"):
		global_position.y = float(terrain.get_height_at(global_position.x, global_position.z))

func take_damage(amount: float) -> void:
	if is_dead: return
	hp = maxf(0.0, hp - amount)
	if hp_bar_fill:
		var ratio := clampf(hp / max_hp, 0.0, 1.0)
		hp_bar_fill.scale.x = maxf(0.01, ratio)
		hp_bar_fill.position.x = -(1.0 - ratio) * 0.645
	if hp <= 0.0:
		die()
	elif amount >= 45.0 and stagger_timer <= 0.0:
		stagger_timer = 0.42
		play_anim_by_hint("Hit_Reaction", 0.08, true)

func die() -> void:
	is_dead = true
	remove_from_group("enemies")
	remove_from_group("enemy_targets")
	if hp_bar_fill and hp_bar_fill.get_parent(): hp_bar_fill.get_parent().visible = false
	hp_bar_fill.visible = false
	play_anim_by_hint("Knock_Down", 0.1, true)
	var boom := Node3D.new(); boom.set_script(ExplosionScript)
	boom.blast_scale = 0.85
	boom.blast_color = Color(1.0, 0.35, 0.12)
	boom.position = global_position + Vector3(0, 1.0, 0)
	get_tree().current_scene.add_child(boom)
	get_tree().create_timer(1.8).timeout.connect(queue_free)
