extends SubViewportContainer
const GravArcScript = preload("res://scripts/vfx/GravArcVFX.gd")

var viewport: SubViewport
var cam_pivot: Node3D
var cam: Camera3D
var turntable: Node3D
var prop_holder: Node3D
var chassis_holder: Node3D
var turret_holder: Node3D

var cam_dist: float = 3.4
var is_orbiting: bool = false
var auto_spin: bool = true

func _ready() -> void:
    custom_minimum_size = Vector2(380, 270)
    stretch = true
    mouse_filter = Control.MOUSE_FILTER_STOP

    viewport = SubViewport.new()
    viewport.size = Vector2i(380, 270)
    viewport.own_world_3d = true
    viewport.transparent_bg = false
    viewport.msaa_3d = Viewport.MSAA_4X
    add_child(viewport)

    var env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color(0.03, 0.06, 0.05)
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color(0.4, 0.55, 0.48)
    env.ambient_light_energy = 1.1
    var we = WorldEnvironment.new()
    we.environment = env
    viewport.add_child(we)

    # Key Light + Cool Cyan Rim Light
    var key_light = DirectionalLight3D.new()
    key_light.rotation_degrees = Vector3(-42, 38, 0)
    key_light.light_color = Color(1.0, 0.96, 0.9)
    key_light.light_energy = 1.8
    viewport.add_child(key_light)

    var rim_light = DirectionalLight3D.new()
    rim_light.rotation_degrees = Vector3(-25, -145, 0)
    rim_light.light_color = Color(0.2, 0.85, 1.0)
    rim_light.light_energy = 1.2
    viewport.add_child(rim_light)

    # Centered Camera Rig
    cam_pivot = Node3D.new()
    cam_pivot.position = Vector3(0, 0.55, 0)
    viewport.add_child(cam_pivot)

    cam = Camera3D.new()
    cam.look_at_from_position(Vector3(0, 1.45, cam_dist), Vector3.ZERO, Vector3.UP)
    cam_pivot.add_child(cam)

    # Futuristic Turntable Pedestal Disc + Outer Neon Ring
    var disc = MeshInstance3D.new()
    var cm = CylinderMesh.new(); cm.top_radius = 1.45; cm.bottom_radius = 1.58; cm.height = 0.08; cm.radial_segments = 32
    var dmat = StandardMaterial3D.new(); dmat.albedo_color = Color(0.08, 0.13, 0.11); dmat.metallic = 0.7; dmat.roughness = 0.35
    disc.mesh = cm; disc.material_override = dmat; disc.position.y = -0.04
    viewport.add_child(disc)

    var ring = MeshInstance3D.new()
    var tm = TorusMesh.new(); tm.inner_radius = 1.48; tm.outer_radius = 1.56; tm.rings = 36; tm.ring_segments = 6
    var rmat = StandardMaterial3D.new(); rmat.albedo_color = Color(0.2, 0.95, 0.45)
    rmat.emission_enabled = true; rmat.emission = Color(0.2, 0.95, 0.45); rmat.emission_energy_multiplier = 2.4
    ring.mesh = tm; ring.material_override = rmat; ring.scale = Vector3(1.0, 0.12, 1.0)
    viewport.add_child(ring)

    turntable = Node3D.new()
    viewport.add_child(turntable)
    prop_holder = Node3D.new(); turntable.add_child(prop_holder)
    chassis_holder = Node3D.new(); turntable.add_child(chassis_holder)
    turret_holder = Node3D.new(); turntable.add_child(turret_holder)

func _gui_input(event: InputEvent) -> void:
    if event is InputEventMouseButton:
        if event.button_index == MOUSE_BUTTON_WHEEL_UP:
            cam_dist = clamp(cam_dist - 0.35, 2.0, 6.5)
            accept_event()
        elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
            cam_dist = clamp(cam_dist + 0.35, 2.0, 6.5)
            accept_event()
        elif event.button_index == MOUSE_BUTTON_LEFT:
            is_orbiting = event.pressed
            if event.pressed: auto_spin = false
    elif event is InputEventMouseMotion and is_orbiting:
        turntable.rotate_y(event.relative.x * 0.015)

func update_preview(c_id: String, p_id: String, t_id: String) -> void:
    for h in [prop_holder, chassis_holder, turret_holder]:
        for c in h.get_children(): c.queue_free()
    var prop = UnitCatalog.PROPULSION[p_id]["scene"].instantiate()
    prop.scale = UnitCatalog.CHASSIS[c_id]["prop_scale"]
    for child in prop.find_children("*", "MeshInstance3D", true, false):
        if child is MeshInstance3D:
            if child.name.begins_with("ArmoredSkirt_") or child.name.begins_with("TrackSkirt_") or child.name.begins_with("HoverPad_") or (child.name.begins_with("Thruster_") and not child.name.begins_with("ThrusterGlow_")):
                var mat = child.get_active_material(0)
                if mat is StandardMaterial3D:
                    var dup = mat.duplicate()
                    dup.albedo_color = Color(0.26, 0.56, 0.95)
                    child.set_surface_override_material(0, dup)
    if p_id == "hover":
        var arc = Node3D.new()
        arc.set_script(GravArcScript)
        arc.move_intensity = 0.25
        prop.add_child(arc)
    prop_holder.add_child(prop)
    var chassis = UnitCatalog.CHASSIS[c_id]["scene"].instantiate()
    chassis_holder.add_child(chassis)
    var turret = UnitCatalog.TURRETS[t_id]["scene"].instantiate()
    for t_child in turret.find_children("*", "MeshInstance3D", true, false):
        if t_child is MeshInstance3D and (t_child.name.begins_with("DualHMG_Head") or t_child.name.begins_with("Turret_Head") or t_child.name.begins_with("Rocket_Box")):
            var t_mat = t_child.get_active_material(0)
            if t_mat is StandardMaterial3D:
                var t_dup = t_mat.duplicate()
                t_dup.albedo_color = Color(0.26, 0.56, 0.95)
                t_child.set_surface_override_material(0, t_dup)
    var socket = chassis.find_child("Socket_Turret", true, false)
    if socket: turret.position = socket.position
    turret_holder.add_child(turret)

func _process(delta: float) -> void:
    if auto_spin and turntable:
        turntable.rotate_y(0.65 * delta)
    if cam:
        cam.position.z = lerp(cam.position.z, cam_dist, 10.0 * delta)
        cam.position.y = lerp(cam.position.y, cam_dist * 0.44, 10.0 * delta)
        cam.look_at(cam_pivot.global_position, Vector3.UP)