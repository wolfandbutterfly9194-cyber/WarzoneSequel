extends Node3D

const ExplosionScript = preload("res://scripts/vfx/ExplosionVFX.gd")

var direction: Vector3 = Vector3.FORWARD
var speed: float = 36.0
var drop_speed: float = 0.0
var lifetime: float = 1.8
var damage: float = 35.0

func _ready() -> void:
    var mesh_inst = MeshInstance3D.new()
    var cm = CapsuleMesh.new(); cm.radius = 0.05; cm.height = 0.42
    var mat = StandardMaterial3D.new(); mat.albedo_color = Color(1.0, 0.9, 0.4)
    mat.emission_enabled = true; mat.emission = Color(1.0, 0.65, 0.1); mat.emission_energy_multiplier = 4.0
    mesh_inst.mesh = cm; mesh_inst.material_override = mat; mesh_inst.rotation.x = PI * 0.5; add_child(mesh_inst)

    var trail = CPUParticles3D.new()
    trail.amount = 20; trail.lifetime = 0.25; trail.local_coords = false
    trail.direction = Vector3.UP; trail.spread = 15.0
    trail.initial_velocity_min = 0.1; trail.initial_velocity_max = 0.4; trail.gravity = Vector3(0, 0.5, 0)
    var curve = Curve.new(); curve.add_point(Vector2(0.0, 1.0)); curve.add_point(Vector2(1.0, 0.0))
    trail.scale_amount_curve = curve
    var sm = BoxMesh.new(); sm.size = Vector3(0.11, 0.11, 0.11)
    var smat = StandardMaterial3D.new(); smat.albedo_color = Color(0.75, 0.75, 0.75, 0.45); smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    sm.material = smat; trail.mesh = sm; add_child(trail)

func _physics_process(delta: float) -> void:
    lifetime -= delta
    drop_speed += 5.5 * delta
    var step = (direction * speed + Vector3.DOWN * drop_speed) * delta
    global_position += step
    look_at(global_position + step.normalized(), Vector3.UP)

    for enemy in get_tree().get_nodes_in_group("enemies"):
        if is_instance_valid(enemy):
            var target_center = enemy.global_position + Vector3(0, 0.7, 0)
            if global_position.distance_to(target_center) <= 1.45:
                if enemy.has_method("take_damage"): enemy.take_damage(damage)
                detonate(global_position)
                return

    if global_position.y <= 0.05 or lifetime <= 0.0:
        detonate(Vector3(global_position.x, 0.05, global_position.z))

func detonate(hit_pos: Vector3) -> void:
    var boom = Node3D.new(); boom.set_script(ExplosionScript)
    boom.position = hit_pos
    get_tree().current_scene.add_child(boom)
    queue_free()