extends StaticBody3D

const ExplosionScript = preload("res://scripts/vfx/ExplosionVFX.gd")

@export var max_hp: float = 120.0
var hp: float = 120.0
var base_mesh: MeshInstance3D
var hp_bar: MeshInstance3D
var hit_flash: float = 0.0

func _ready() -> void:
    add_to_group("enemies")
    hp = max_hp
    var col = CollisionShape3D.new()
    var shape = CylinderShape3D.new(); shape.radius = 1.3; shape.height = 1.6
    col.shape = shape; col.position.y = 0.8; add_child(col)

    base_mesh = MeshInstance3D.new()
    var cm = CylinderMesh.new(); cm.top_radius = 1.05; cm.bottom_radius = 1.35; cm.height = 1.2; cm.radial_segments = 8
    var mat = StandardMaterial3D.new(); mat.albedo_color = Color(0.36, 0.22, 0.18); mat.metallic = 0.45; mat.roughness = 0.6
    base_mesh.mesh = cm; base_mesh.material_override = mat; base_mesh.position.y = 0.6; add_child(base_mesh)

    var dome = MeshInstance3D.new()
    var sm = SphereMesh.new(); sm.radius = 0.48; sm.height = 0.65
    var dmat = StandardMaterial3D.new(); dmat.albedo_color = Color(0.95, 0.2, 0.15)
    dmat.emission_enabled = true; dmat.emission = Color(0.95, 0.15, 0.1); dmat.emission_energy_multiplier = 2.5
    dome.mesh = sm; dome.material_override = dmat; dome.position.y = 1.25; add_child(dome)

    hp_bar = MeshInstance3D.new()
    var bm = BoxMesh.new(); bm.size = Vector3(1.8, 0.12, 0.12)
    var bmat = StandardMaterial3D.new(); bmat.albedo_color = Color(0.9, 0.15, 0.15)
    bmat.emission_enabled = true; bmat.emission = Color(0.9, 0.15, 0.15)
    hp_bar.mesh = bm; hp_bar.material_override = bmat; hp_bar.position.y = 2.1; add_child(hp_bar)

func take_damage(amount: float) -> void:
    hp = max(0.0, hp - amount)
    hit_flash = 0.12
    if hp_bar: hp_bar.scale.x = max(0.01, hp / max_hp)
    if hp <= 0.0: destroy_bunker()

func destroy_bunker() -> void:
    for offset in [Vector3.ZERO, Vector3(0.6, 0.4, 0.5), Vector3(-0.6, 0.3, -0.4)]:
        var boom = Node3D.new(); boom.set_script(ExplosionScript)
        boom.position = global_position + offset + Vector3(0, 0.2, 0)
        get_tree().current_scene.add_child(boom)
    queue_free()

func _process(delta: float) -> void:
    if hit_flash > 0.0:
        hit_flash -= delta
        base_mesh.material_override.emission_enabled = true
        base_mesh.material_override.emission = Color(1.0, 0.4, 0.1)
    else:
        base_mesh.material_override.emission_enabled = false