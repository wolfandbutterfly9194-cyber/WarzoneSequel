extends Node3D

const ExplosionScript = preload("res://scripts/vfx/ExplosionVFX.gd")

var proj_type: String = "cannon"
var direction: Vector3 = Vector3.FORWARD
var target_node: Node3D = null
var speed: float = 48.0
var drop_speed: float = 0.0
var lifetime: float = 1.6
var damage: float = 35.0
var custom_color: Color = Color(1.0, 0.72, 0.18)

func launch(start_pos: Vector3, aim_dir: Vector3, p_type: String, p_dmg: float) -> void:
    proj_type = p_type
    direction = aim_dir.normalized()
    damage = p_dmg
    global_position = start_pos
    look_at(start_pos + direction, Vector3.UP)

func _ready() -> void:
    var mesh_inst := MeshInstance3D.new()
    var mat := StandardMaterial3D.new()
    mat.emission_enabled = true
    mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

    if proj_type == "mg" or proj_type == "magcel":
        speed = 155.0; lifetime = 0.55
        var is_mag := (proj_type == "magcel")
        var col := Color(0.22, 0.86, 1.0) if is_mag else Color(1.0, 0.86, 0.32)
        var cm := CylinderMesh.new(); cm.top_radius = 0.008; cm.bottom_radius = 0.014; cm.height = 1.15
        mat.albedo_color = Color(1.0, 1.0, 1.0)
        mat.emission = col; mat.emission_energy_multiplier = 6.5
        mesh_inst.mesh = cm; mesh_inst.material_override = mat
        mesh_inst.rotation.x = PI * 0.5; mesh_inst.position.z = -0.58
        add_child(mesh_inst)
    elif proj_type == "rocket":
        speed = 34.0; lifetime = 2.4
        var body := CylinderMesh.new(); body.top_radius = 0.015; body.bottom_radius = 0.048; body.height = 0.65
        mat.albedo_color = Color(0.75, 0.78, 0.82); mat.emission = Color(1.0, 0.42, 0.08); mat.emission_energy_multiplier = 1.6
        mesh_inst.mesh = body; mesh_inst.material_override = mat; mesh_inst.rotation.x = PI * 0.5
        add_child(mesh_inst)
        # Glowing Rocket Motor Thruster Plume
        var flame := MeshInstance3D.new(); var fm := CylinderMesh.new(); fm.top_radius = 0.01; fm.bottom_radius = 0.07; fm.height = 0.42
        var fmat := StandardMaterial3D.new(); fmat.albedo_color = Color(1.0, 0.92, 0.6); fmat.emission_enabled = true; fmat.emission = Color(1.0, 0.48, 0.1); fmat.emission_energy_multiplier = 6.0; fmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
        flame.mesh = fm; flame.material_override = fmat; flame.rotation.x = -PI * 0.5; flame.position.z = 0.48
        add_child(flame)
        add_contrail_smoke(0.42, 0.75)
    elif proj_type == "plasma":
        speed = 72.0; lifetime = 0.45
        var cm := SphereMesh.new(); cm.radius = 0.055; cm.height = 0.35
        mat.albedo_color = Color(0.85, 0.65, 1.0); mat.emission = Color(0.55, 0.22, 1.0); mat.emission_energy_multiplier = 6.0
        mesh_inst.mesh = cm; mesh_inst.material_override = mat; mesh_inst.rotation.x = PI * 0.5
        add_child(mesh_inst)
    else:
        # Heavy Supersonic AP-HE Cannon Shell + Mach Shock Collar
        speed = 68.0; lifetime = 1.5
        var cm := CylinderMesh.new(); cm.top_radius = 0.012; cm.bottom_radius = 0.052; cm.height = 0.78
        mat.albedo_color = Color(1.0, 0.95, 0.8); mat.emission = Color(1.0, 0.58, 0.12); mat.emission_energy_multiplier = 5.5
        mesh_inst.mesh = cm; mesh_inst.material_override = mat; mesh_inst.rotation.x = PI * 0.5
        add_child(mesh_inst)
        add_contrail_smoke(0.24, 0.28)

func add_contrail_smoke(sz: float, life: float) -> void:
    var trail := CPUParticles3D.new()
    trail.amount = 36; trail.lifetime = life; trail.local_coords = false
    trail.direction = Vector3.UP; trail.spread = 10.0
    trail.initial_velocity_min = 0.05; trail.initial_velocity_max = 0.35; trail.gravity = Vector3(0, 0.35, 0)
    trail.angle_max = 360.0
    var curve := Curve.new(); curve.add_point(Vector2(0.0, 0.35)); curve.add_point(Vector2(1.0, 1.65))
    trail.scale_amount_curve = curve
    var sm := QuadMesh.new(); sm.size = Vector2(sz, sz)
    var smat := StandardMaterial3D.new()
    if ResourceLoader.exists("res://addons/kenney_particle_pack/smoke_04.png"):
        smat.albedo_texture = ResourceLoader.load("res://addons/kenney_particle_pack/smoke_04.png") as Texture2D
    smat.albedo_color = Color(0.88, 0.86, 0.82, 0.52)
    smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    smat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
    smat.billboard_keep_scale = true
    smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    sm.material = smat; trail.mesh = sm; add_child(trail)

func _physics_process(delta: float) -> void:
    lifetime -= delta
    if proj_type == "rocket" and is_instance_valid(target_node):
        var desired := ((target_node.global_position + Vector3(0, 0.65, 0)) - global_position).normalized()
        direction = direction.lerp(desired, 5.2 * delta).normalized()
    elif proj_type == "cannon":
        drop_speed += 4.2 * delta

    var step := (direction * speed + Vector3.DOWN * drop_speed) * delta
    var next_pos := global_position + step
    if step.length() > 0.001:
        look_at(next_pos + step.normalized(), Vector3.UP)

    for enemy in get_tree().get_nodes_in_group("enemies"):
        if is_instance_valid(enemy):
            var tc: Vector3 = enemy.global_position + Vector3(0, 0.7, 0)
            if next_pos.distance_to(tc) <= 1.45 or global_position.distance_to(tc) <= 1.45:
                if enemy.has_method("take_damage"): enemy.take_damage(damage)
                detonate(tc)
                return

    global_position = next_pos
    var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
    var floor_y: float = float(terrain.get_height_at(global_position.x, global_position.z)) if (terrain and terrain.has_method("get_height_at")) else 0.05
    if global_position.y <= floor_y + 0.08 or lifetime <= 0.0:
        detonate(Vector3(global_position.x, maxf(floor_y + 0.05, global_position.y), global_position.z))

func detonate(hit_pos: Vector3) -> void:
    var boom := Node3D.new(); boom.set_script(ExplosionScript)
    if proj_type == "mg" or proj_type == "magcel":
        boom.blast_scale = 0.26
        boom.blast_color = Color(0.22, 0.86, 1.0) if proj_type == "magcel" else Color(1.0, 0.85, 0.30)
        boom.is_bullet_hit = true
    elif proj_type == "plasma":
        boom.blast_scale = 0.42
        boom.blast_color = Color(0.62, 0.25, 1.0)
        boom.is_bullet_hit = true
    elif proj_type == "rocket":
        boom.blast_scale = 1.35
        boom.blast_color = Color(1.0, 0.44, 0.10)
    else:
        boom.blast_scale = 1.05
        boom.blast_color = Color(1.0, 0.56, 0.14)
    boom.position = hit_pos
    get_tree().current_scene.add_child(boom)
    queue_free()