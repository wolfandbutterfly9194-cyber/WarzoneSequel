extends Node3D

var flash_light: OmniLight3D
var fireball: MeshInstance3D
var ring: MeshInstance3D
var age: float = 0.0
var duration: float = 0.5

func _ready() -> void:
    # 1. Dynamic Impact Light
    flash_light = OmniLight3D.new()
    flash_light.light_color = Color(1.0, 0.55, 0.15)
    flash_light.light_energy = 6.0
    flash_light.omni_range = 7.5
    add_child(flash_light)

    # 2. Expanding PS2 Fireball Sphere
    fireball = MeshInstance3D.new()
    var sm = SphereMesh.new()
    sm.radius = 0.35
    sm.height = 0.7
    var fmat = StandardMaterial3D.new()
    fmat.albedo_color = Color(1.0, 0.65, 0.15, 0.95)
    fmat.emission_enabled = true
    fmat.emission = Color(1.0, 0.45, 0.05)
    fmat.emission_energy_multiplier = 3.0
    fmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    fireball.mesh = sm
    fireball.material_override = fmat
    add_child(fireball)

    # 3. Ground Shockwave Ring
    ring = MeshInstance3D.new()
    var tm = TorusMesh.new()
    tm.inner_radius = 0.35
    tm.outer_radius = 0.5
    var rmat = StandardMaterial3D.new()
    rmat.albedo_color = Color(1.0, 0.8, 0.4, 0.8)
    rmat.emission_enabled = true
    rmat.emission = Color(1.0, 0.6, 0.2)
    rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    ring.mesh = tm
    ring.material_override = rmat
    ring.position.y = 0.06
    add_child(ring)

    # 4. Localized Rising Impact Smoke Puffs (No flying cubes!)
    var smoke = CPUParticles3D.new()
    smoke.one_shot = true
    smoke.explosiveness = 0.9
    smoke.amount = 10
    smoke.lifetime = 0.65
    smoke.direction = Vector3.UP
    smoke.spread = 25.0
    smoke.initial_velocity_min = 0.8
    smoke.initial_velocity_max = 2.0
    smoke.gravity = Vector3(0, 1.5, 0)
    var curve = Curve.new()
    curve.add_point(Vector2(0.0, 1.0))
    curve.add_point(Vector2(1.0, 0.0))
    smoke.scale_amount_curve = curve
    var pmesh = SphereMesh.new()
    pmesh.radius = 0.2
    pmesh.height = 0.4
    pmesh.radial_segments = 6
    pmesh.rings = 4
    var pmat = StandardMaterial3D.new()
    pmat.albedo_color = Color(0.28, 0.27, 0.26, 0.65)
    pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    pmesh.material = pmat
    smoke.mesh = pmesh
    add_child(smoke)
    smoke.emitting = true

func _process(delta: float) -> void:
    age += delta
    var t = clamp(age / duration, 0.0, 1.0)
    fireball.scale = Vector3.ONE * lerp(0.5, 3.0, t)
    fireball.material_override.albedo_color.a = 1.0 - t
    ring.scale = Vector3(lerp(0.5, 4.2, t), 0.2, lerp(0.5, 4.2, t))
    ring.material_override.albedo_color.a = (1.0 - t) * 0.75
    flash_light.light_energy = lerp(6.0, 0.0, t)
    if age >= 0.75:
        queue_free()