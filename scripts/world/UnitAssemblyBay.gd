extends StaticBody3D

signal construction_completed(bay: Node3D)

const AssemblyBayScene = preload("res://assets/models/buildings/unit_assembly_bay.glb")

@export var start_built: bool = false
var is_constructed: bool = false
var build_progress: float = 0.0
var holo_ghost: Node3D = null

var visual_root: Node3D
var front_door_l: Node3D
var front_door_r: Node3D
var rear_door_l: Node3D
var rear_door_r: Node3D
var radar_dish: Node3D
var roof_hatch_l: Node3D
var roof_hatch_r: Node3D
var roof_open_timer: float = 0.0
var roof_open_amt: float = 0.0

var front_open_timer: float = 0.0
var rear_open_timer: float = 0.0
var front_open_amt: float = 0.0
var rear_open_amt: float = 0.0

func _ready() -> void:
    add_to_group("unit_assembly_bays")
    input_ray_pickable = false
    visual_root = AssemblyBayScene.instantiate()
    add_child(visual_root)

    # Left & Right wing colliders (leaving the central drive-through assembly bay unobstructed!)
    for entry in [
        [Vector3(-4.25, 2.35, 0.0), Vector3(2.7, 4.3, 10.8)],
        [Vector3(4.25, 2.35, 0.0),  Vector3(2.7, 4.3, 10.8)],
    ]:
        var col := CollisionShape3D.new(); var box := BoxShape3D.new(); box.size = entry[1]
        col.shape = box; col.position = entry[0]; add_child(col)

    front_door_l = visual_root.find_child("Uab_FrontDoor_L", true, false) as Node3D
    front_door_r = visual_root.find_child("Uab_FrontDoor_R", true, false) as Node3D
    rear_door_l  = visual_root.find_child("Uab_RearDoor_L", true, false) as Node3D
    rear_door_r  = visual_root.find_child("Uab_RearDoor_R", true, false) as Node3D
    radar_dish   = visual_root.find_child("Uab_RadarDish", true, false) as Node3D
    roof_hatch_l = visual_root.find_child("Uab_RoofHatch_L", true, false) as Node3D
    roof_hatch_r = visual_root.find_child("Uab_RoofHatch_R", true, false) as Node3D

    if start_built:
        is_constructed = true; build_progress = 1.0; visual_root.visible = true
    else:
        is_constructed = false; build_progress = 0.0; setup_blueprint_visuals()

func start_as_blueprint() -> void:
    start_built = false; is_constructed = false; build_progress = 0.0
    if visual_root: setup_blueprint_visuals()

func setup_blueprint_visuals() -> void:
    visual_root.visible = false
    if is_instance_valid(holo_ghost): return
    holo_ghost = AssemblyBayScene.instantiate()
    var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.20, 0.88, 1.0, 0.16)
    mat.emission_enabled = true; mat.emission = Color(0.18, 0.82, 1.0); mat.emission_energy_multiplier = 1.15; mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    for m in holo_ghost.find_children("*", "MeshInstance3D", true, false): (m as MeshInstance3D).material_override = mat
    add_child(holo_ghost)

func is_built() -> bool: return is_constructed

func cancel_blueprint() -> void:
    if is_constructed: return
    if is_instance_valid(holo_ghost): holo_ghost.queue_free()
    queue_free()

func advance_construction(delta: float) -> bool:
    if is_constructed: return true
    build_progress += delta * 0.32
    if is_instance_valid(holo_ghost): holo_ghost.scale.y = lerpf(0.25, 1.0, build_progress)
    if build_progress >= 1.0:
        is_constructed = true; visual_root.visible = true
        if is_instance_valid(holo_ghost): holo_ghost.queue_free(); holo_ghost = null
        var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
        if terrain and terrain.has_method("flatten_building_pad"):
            terrain.flatten_building_pad(global_position, Vector2(6.4, 7.2), 5.5)
        construction_completed.emit(self); return true
    return false

func open_front_bay_for_rollout(duration: float = 3.2) -> void:
    front_open_timer = maxf(front_open_timer, duration)

func open_rear_bay_for_delivery(duration: float = 3.2) -> void:
    rear_open_timer = maxf(rear_open_timer, duration)

func get_spawn_world_pos() -> Vector3:
    var s := visual_root.find_child("Socket_AssemblySpawn", true, false) as Node3D
    return s.global_position if s else global_position + Vector3(0, 0.3, 0)

func get_exit_world_pos() -> Vector3:
    var s := visual_root.find_child("Socket_AssemblyExit", true, false) as Node3D
    return s.global_position if s else global_position + Vector3(0, 0.1, 9.2)

func open_roof_hatch_for_delivery(duration: float = 3.4) -> void:
    roof_open_timer = maxf(roof_open_timer, duration)

func get_roof_drop_world_pos() -> Vector3:
    var s := visual_root.find_child("Socket_RoofDrop", true, false) as Node3D
    return s.global_position if s else global_position + Vector3(1.4, 5.75, -0.4)

func _process(delta: float) -> void:
    if not is_constructed: return
    if radar_dish: radar_dish.rotate_y(0.75 * delta)
    if front_open_timer > 0.0: front_open_timer -= delta
    if rear_open_timer > 0.0: rear_open_timer -= delta
    front_open_amt = move_toward(front_open_amt, 1.0 if front_open_timer > 0.0 else 0.0, 1.8 * delta)
    rear_open_amt  = move_toward(rear_open_amt,  1.0 if rear_open_timer  > 0.0 else 0.0, 1.8 * delta)
    if front_door_l: front_door_l.rotation.y = front_open_amt * deg_to_rad(95.0)
    if front_door_r: front_door_r.rotation.y = -front_open_amt * deg_to_rad(95.0)
    if rear_door_l:  rear_door_l.rotation.y  = -rear_open_amt * deg_to_rad(95.0)
    if rear_door_r:  rear_door_r.rotation.y  = rear_open_amt * deg_to_rad(95.0)
    if roof_open_timer > 0.0: roof_open_timer -= delta
    roof_open_amt = move_toward(roof_open_amt, 1.0 if roof_open_timer > 0.0 else 0.0, 2.2 * delta)
    if roof_hatch_l: roof_hatch_l.rotation.z = roof_open_amt * deg_to_rad(82.0)
    if roof_hatch_r: roof_hatch_r.rotation.z = -roof_open_amt * deg_to_rad(82.0)