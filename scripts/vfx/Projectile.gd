extends Node3D

const ExplosionScript = preload("res://scripts/vfx/ExplosionVFX.gd")

var proj_type: String = "cannon"
var direction: Vector3 = Vector3.FORWARD
var target_node: Node3D = null
var speed: float = 36.0
var drop_speed: float = 0.0
var lifetime: float = 1.8
var damage: float = 35.0

func _ready() -> void:
    var mesh_inst = MeshInstance3D.new()
    var mat = StandardMaterial3D.new()
    mat.emission_enabled = true

    if proj_type == "mg":
        speed = 54.0; lifetime = 0.65
        var cm = CapsuleMesh.new(); cm.radius = 0.025; cm.height = 0.55
        mat.albedo_color = Color(1.0, 0.95, 0.5)
        mat.emission = Color(1.0, 0.85, 0.2); mat.emission_energy_multiplier = 5.0
        mesh_inst.mesh = cm
    elif proj_type == "rocket":
        speed = 28.0; lifetime = 2.2
        var cm = CylinderMesh.new(); cm.top_radius = 0.02; cm.bottom_radius = 0.055; cm.height = 0.5
        mat.albedo_color = Color(0.9, 0.35, 0.15)
        mat.emission = Color(1.0, 0.45, 0.1); mat.emission_energy_multiplier = 3.5
        mesh_inst.mesh = cm
        add_smoke_trail(0.14, 0.35)
    else:
        speed = 36.0; lifetime = 1.8
        var cm = CapsuleMesh.new(); cm.radius = 0.05; cm.height = 0.42
        mat.albedo_color = Color(1.0, 0.9, 0.4)
        mat.emission = Color(1.0, 0.65, 0.1); mat.emission_energy_multiplier = 4.0
        mesh_inst.mesh = cm
        add_smoke_trail(0.10, 0.22)

    mesh_inst.material_override = mat
    mesh_inst.rotation.x = PI * 0.5
    add_child(mesh_inst)
func add_smoke_trail(sz: float, life: float) -> void:
    var trail = CPUParticles3D.new()
    trail.amount = 18; trail.lifetime = life; trail.local_coords = false
    trail.direction = Vector3.UP; trail.spread = 15.0
    trail.initial_velocity_min = 0.1; trail.initial_velocity_max = 0.35; trail.gravity = Vector3(0, 0.5, 0)
    var curve = Curve.new(); curve.add_point(Vector2(0.0, 1.0)); curve.add_point(Vector2(1.0, 0.0))
    trail.scale_amount_curve = curve
    var sm = BoxMesh.new(); sm.size = Vector3(sz, sz, sz)
    var smat = StandardMaterial3D.new(); smat.albedo_color = Color(0.75, 0.75, 0.75, 0.45); smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    sm.material = smat; trail.mesh = sm; add_child(trail)

func _physics_process(delta: float) -> void:
    lifetime -= delta
    if proj_type == "rocket" and is_instance_valid(target_node):
        var desired = ((target_node.global_position + Vector3(0, 0.6, 0)) - global_position).normalized()
        direction = direction.lerp(desired, 5.5 * delta).normalized()
    elif proj_type == "cannon":
        drop_speed += 5.5 * delta

    var step = (direction * speed + Vector3.DOWN * drop_speed) * delta
    global_position += step
    if step.length() > 0.001:
        look_at(global_position + step.normalized(), Vector3.UP)

    for enemy in get_tree().get_nodes_in_group("enemies"):
        if is_instance_valid(enemy):
            if global_position.distance_to(enemy.global_position + Vector3(0, 0.7, 0)) <= 1.45:
                if enemy.has_method("take_damage"): enemy.take_damage(damage)
                detonate(global_position)
                return

    if global_position.y <= 0.05 or lifetime <= 0.0:
        detonate(Vector3(global_position.x, 0.05, global_position.z))

func detonate(hit_pos: Vector3) -> void:
    if proj_type != "mg":
        var boom = Node3D.new(); boom.set_script(ExplosionScript)
        boom.position = hit_pos
        if proj_type == "rocket": boom.scale = Vector3.ONE * 0.75
        get_tree().current_scene.add_child(boom)
    queue_free()