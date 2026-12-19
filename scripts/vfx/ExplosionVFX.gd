extends Node3D

var blast_scale: float = 1.0
var is_bullet_hit: bool = false
var blast_color: Color = Color(1.0, 0.52, 0.14)
var age: float = 0.0
const DURATION: float = 1.25

var wave_mesh: MeshInstance3D
var wave_mat: StandardMaterial3D
var flash_light: OmniLight3D

func load_kenney_tex(fname: String) -> Texture2D:
	var p := "res://addons/kenney_particle_pack/" + fname
	return ResourceLoader.load(p) as Texture2D if ResourceLoader.exists(p) else null

func make_billboard_mat(tex: Texture2D, col: Color, additive: bool = true, emit_e: float = 2.8) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex
	m.albedo_color = col
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	m.vertex_color_use_as_albedo = true
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if additive:
		m.emission_enabled = true
		m.emission = col
		m.emission_energy_multiplier = emit_e
	return m

func _ready() -> void:
	flash_light = OmniLight3D.new()
	flash_light.light_color = blast_color
	flash_light.light_energy = 11.0 * blast_scale
	flash_light.omni_range = 16.0 * blast_scale
	flash_light.position.y = 0.55
	add_child(flash_light)

	var circle_tex := load_kenney_tex("circle_05.png")
	wave_mesh = MeshInstance3D.new()
	var wqm := QuadMesh.new(); wqm.size = Vector2(2.2, 2.2)
	wave_mat = StandardMaterial3D.new()
	wave_mat.albedo_texture = circle_tex
	wave_mat.albedo_color = Color(blast_color.r, blast_color.g, blast_color.b, 0.90)
	wave_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	wave_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	wave_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	wave_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	wave_mesh.mesh = wqm; wave_mesh.material_override = wave_mat
	wave_mesh.rotation_degrees = Vector3(-90, 0, 0); wave_mesh.position.y = 0.08
	add_child(wave_mesh)

	var flame_tex := load_kenney_tex("flame_04.png")
	var fire := CPUParticles3D.new()
	fire.one_shot = true; fire.explosiveness = 0.95; fire.amount = maxi(6, int(14 * blast_scale)); fire.lifetime = 0.52
	fire.direction = Vector3.UP; fire.spread = 85.0
	fire.initial_velocity_min = 1.2 * blast_scale; fire.initial_velocity_max = 3.8 * blast_scale
	fire.gravity = Vector3(0, 2.5, 0); fire.damping_min = 2.5; fire.damping_max = 3.5; fire.angle_max = 360.0
	var f_grad := Gradient.new()
	f_grad.colors = PackedColorArray([Color(1.0, 0.96, 0.78, 1.0), Color(blast_color.r, blast_color.g, blast_color.b, 0.92), Color(0.25, 0.08, 0.02, 0.0)])
	fire.color_ramp = f_grad
	var f_curve := Curve.new(); f_curve.add_point(Vector2(0.0, 0.45)); f_curve.add_point(Vector2(0.35, 1.25)); f_curve.add_point(Vector2(1.0, 0.2))
	fire.scale_amount_curve = f_curve
	var fqm := QuadMesh.new(); fqm.size = Vector2(1.75 * blast_scale, 1.75 * blast_scale)
	fqm.material = make_billboard_mat(flame_tex, Color.WHITE, true, 3.4)
	fire.mesh = fqm; fire.position.y = 0.35
	add_child(fire); fire.emitting = true

	var smoke_tex := load_kenney_tex("smoke_04.png")
	var smoke := CPUParticles3D.new()
	smoke.one_shot = true; smoke.explosiveness = 0.90; smoke.amount = maxi(8, int(18 * blast_scale)); smoke.lifetime = 1.15
	smoke.direction = Vector3.UP; smoke.spread = 55.0
	smoke.initial_velocity_min = 1.8 * blast_scale; smoke.initial_velocity_max = 4.8 * blast_scale
	smoke.gravity = Vector3(0, 1.6, 0); smoke.damping_min = 1.8; smoke.damping_max = 2.4; smoke.angle_max = 360.0
	var s_grad := Gradient.new()
	s_grad.colors = PackedColorArray([Color(0.22, 0.20, 0.19, 0.78), Color(0.14, 0.13, 0.13, 0.45), Color(0.10, 0.10, 0.10, 0.0)])
	smoke.color_ramp = s_grad
	var s_curve := Curve.new(); s_curve.add_point(Vector2(0.0, 0.5)); s_curve.add_point(Vector2(1.0, 1.85))
	smoke.scale_amount_curve = s_curve
	var sqm := QuadMesh.new(); sqm.size = Vector2(1.85 * blast_scale, 1.85 * blast_scale)
	sqm.material = make_billboard_mat(smoke_tex, Color.WHITE, false, 0.0)
	smoke.mesh = sqm; smoke.position.y = 0.40
	add_child(smoke); smoke.emitting = true

	var spark_tex := load_kenney_tex("spark_06.png")
	var sparks := CPUParticles3D.new()
	sparks.one_shot = true; sparks.explosiveness = 0.98; sparks.amount = maxi(10, int(26 * blast_scale)); sparks.lifetime = 0.65
	sparks.direction = Vector3.UP; sparks.spread = 80.0
	sparks.initial_velocity_min = 6.0 * blast_scale; sparks.initial_velocity_max = 15.0 * blast_scale
	sparks.gravity = Vector3(0, -15.0, 0); sparks.angle_max = 360.0
	var spm := QuadMesh.new(); spm.size = Vector2(0.32 * blast_scale, 0.32 * blast_scale)
	spm.material = make_billboard_mat(spark_tex, blast_color, true, 4.5)
	sparks.mesh = spm; sparks.position.y = 0.35
	add_child(sparks); sparks.emitting = true

func _process(delta: float) -> void:
	age += delta
	var t := clampf(age / DURATION, 0.0, 1.0)
	if wave_mesh and wave_mat:
		var ws := lerpf(0.25, 2.8 * blast_scale, 1.0 - pow(1.0 - t, 2.8))
		wave_mesh.scale = Vector3(ws, ws, 1.0)
		wave_mat.albedo_color.a = (1.0 - t) * 0.90
	if flash_light:
		flash_light.light_energy = maxf(0.0, (1.0 - t * 3.5) * 11.0 * blast_scale)
	if age >= DURATION:
		queue_free()
