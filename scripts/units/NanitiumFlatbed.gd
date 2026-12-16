extends CharacterBody3D

const HarvesterBaseScene = preload("res://assets/models/units/exotic_harvester.glb")

enum State { IDLE_IN_GARAGE, EXITING_BAY, DRIVING_TO_FACTORY, UNLOADING_INGOTS, RETURNING_TO_REFINERY, PARKING }
var state: int = State.IDLE_IN_GARAGE

var home_refinery: Node3D = null
var target_factory: Node3D = null
var exit_waypoint: Vector3 = Vector3.ZERO
var route_waypoints: Array[Vector3] = []
var ingot_amount: float = 10.0

var inst: Node3D
var ingot_stack: Node3D
var wheels: Array[Node3D] = []
var unload_timer: float = 0.0

func create_beveled_ingot_mesh(w: float, h: float, d: float) -> ArrayMesh:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var hw := w * 0.5; var hd := d * 0.5
    var tw := hw * 0.78; var td := hd * 0.80
    var b := [Vector3(-hw, 0, -hd), Vector3(hw, 0, -hd), Vector3(hw, 0, hd), Vector3(-hw, 0, hd)]
    var t := [Vector3(-tw, h, -td), Vector3(tw, h, -td), Vector3(tw, h, td), Vector3(-tw, h, td)]
    var add_quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3):
        st.set_uv(Vector2(0, 0)); st.add_vertex(p0)
        st.set_uv(Vector2(1, 0)); st.add_vertex(p1)
        st.set_uv(Vector2(1, 1)); st.add_vertex(p2)
        st.set_uv(Vector2(0, 0)); st.add_vertex(p0)
        st.set_uv(Vector2(1, 1)); st.add_vertex(p2)
        st.set_uv(Vector2(0, 1)); st.add_vertex(p3)
    add_quad.call(t[0], t[1], t[2], t[3])
    add_quad.call(b[3], b[2], b[1], b[0])
    for i in range(4):
        var ni := (i + 1) % 4
        add_quad.call(b[i], b[ni], t[ni], t[i])
    st.generate_normals()
    return st.commit()

func _ready() -> void:
    add_to_group("nanitium_flatbeds")
    inst = HarvesterBaseScene.instantiate()
    add_child(inst)

    var col := CollisionShape3D.new()
    var box := BoxShape3D.new()
    box.size = Vector3(1.6, 1.4, 3.6)
    col.shape = box; col.position.y = 0.75
    add_child(col)

    for child in inst.find_children("*", "Node3D", true, false):
        var n := child.name
        if n.begins_with("Harvester_LaserTurret") or n.begins_with("Harv_Turret") or n.begins_with("Bed_TopFrame") or n == "Bed_GlassViewport" or n.begins_with("Bed_RearHatch") or n == "Harvester_CrystalFill":
            child.visible = false
        elif n.begins_with("Harv_Wheel_"):
            wheels.append(child as Node3D)

    var bed := inst.find_child("Harvester_DumpBed", true, false) as Node3D
    var host: Node3D = bed if bed else inst
    ingot_stack = Node3D.new()
    ingot_stack.position = Vector3(0.0, 0.16, -0.84)
    ingot_stack.visible = false
    host.add_child(ingot_stack)

    # Crisp Beveled Pearlescent Rainbow Ingot Shader with Dark Edge Rim Definition so all 10 ingots read distinctly!
    var psh := Shader.new()
    psh.code = "shader_type spatial;\nvoid fragment() {\n\tfloat edge_x = smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);\n\tfloat edge_y = smoothstep(0.0, 0.14, UV.y) * smoothstep(1.0, 0.86, UV.y);\n\tfloat face_mask = edge_x * edge_y;\n\tfloat fres = pow(1.0 - abs(dot(NORMAL, VIEW)), 1.5);\n\tfloat phase = dot(NORMAL, vec3(1.4, 2.2, 0.9)) * 2.6 + UV.x * 2.2 + UV.y * 2.2 + TIME * 0.85;\n\tvec3 pearl = vec3(0.84, 0.89, 0.96);\n\tvec3 rainbow = 0.5 + 0.5 * cos(phase + vec3(0.0, 2.094, 4.188));\n\tvec3 body_col = mix(pearl, rainbow, 0.38 + fres * 0.52);\n\tALBEDO = mix(vec3(0.10, 0.13, 0.18), body_col, face_mask);\n\tEMISSION = rainbow * (0.22 + fres * 0.58) * face_mask;\n\tMETALLIC = 0.94;\n\tROUGHNESS = mix(0.38, 0.12, face_mask);\n}\n"
    var pmat := ShaderMaterial.new(); pmat.shader = psh
    var ingot_mesh := create_beveled_ingot_mesh(0.92, 0.17, 0.27)

    for layer in range(2):
        for row in range(5):
            var mi := MeshInstance3D.new()
            mi.mesh = ingot_mesh; mi.material_override = pmat
            mi.position = Vector3(0.0, layer * 0.185, -0.66 + row * 0.33)
            ingot_stack.add_child(mi)
func load_ingots() -> void:
    if ingot_stack:
        ingot_stack.visible = true

func park_in_garage(refinery: Node3D) -> void:
    home_refinery = refinery
    rotation.y = 0.0
    if ingot_stack: ingot_stack.visible = false
    state = State.IDLE_IN_GARAGE

func dispatch_delivery(refinery: Node3D, exit_pt: Vector3, factory: Node3D, amount: float = 10.0) -> void:
    home_refinery = refinery
    exit_waypoint = exit_pt
    target_factory = factory
    ingot_amount = amount
    if ingot_stack: ingot_stack.visible = true
    route_waypoints.clear()
    state = State.EXITING_BAY

func _physics_process(delta: float) -> void:
    var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
    if terrain and terrain.has_method("get_height_at"):
        var gy := float(terrain.get_height_at(global_position.x, global_position.z))
        if is_instance_valid(home_refinery):
            gy = maxf(gy, home_refinery.global_position.y + 0.08)
        global_position.y = lerpf(global_position.y, gy, 16.0 * delta)

    match state:
        State.IDLE_IN_GARAGE:
            velocity = Vector3.ZERO
            if is_instance_valid(home_refinery) and home_refinery.has_method("get_garage_world_pos"):
                var gp: Vector3 = home_refinery.get_garage_world_pos()
                global_position.x = gp.x; global_position.z = gp.z
                rotation.y = 0.0
        State.EXITING_BAY:
            if drive_toward(exit_waypoint, 3.8, delta):
                if is_instance_valid(home_refinery) and home_refinery.has_method("set_cargo_door_open"):
                    home_refinery.set_cargo_door_open(false)
                state = State.DRIVING_TO_FACTORY
        State.DRIVING_TO_FACTORY:
            if not is_instance_valid(target_factory):
                var facs := get_tree().get_nodes_in_group("unit_assembly_bays")
                if facs.size() > 0:
                    target_factory = facs[0]
            if is_instance_valid(target_factory):
                var drop_pt: Vector3 = target_factory.get_receiving_world_pos() if target_factory.has_method("get_receiving_world_pos") else target_factory.global_position + Vector3(0, 0, -9.5)
                if route_waypoints.is_empty():
                    var safe_front_z := (home_refinery.global_position.z + 11.5) if is_instance_valid(home_refinery) else (global_position.z + 8.0)
                    var side_x := target_factory.global_position.x + (9.5 if target_factory.global_position.x < global_position.x else -9.5)
                    route_waypoints = [
                        Vector3(global_position.x, 0.0, safe_front_z),
                        Vector3(side_x, 0.0, safe_front_z),
                        Vector3(side_x, 0.0, drop_pt.z - 2.0),
                        drop_pt
                    ]
                if drive_toward(route_waypoints[0], 5.8, delta):
                    route_waypoints.remove_at(0)
                    if route_waypoints.is_empty():
                        unload_timer = 1.5
                        state = State.UNLOADING_INGOTS
            else:
                var stage_pt := exit_waypoint + Vector3(0.0, 0.0, 7.5)
                if drive_toward(stage_pt, 5.2, delta):
                    unload_timer = 1.3
                    state = State.UNLOADING_INGOTS
        State.UNLOADING_INGOTS:
            unload_timer -= delta
            if unload_timer <= 0.0:
                credit_refined_nanitium()
                if is_instance_valid(home_refinery):
                    state = State.RETURNING_TO_REFINERY
                else:
                    state = State.IDLE_IN_GARAGE
        State.RETURNING_TO_REFINERY:
            if not is_instance_valid(home_refinery):
                state = State.IDLE_IN_GARAGE; return
            if route_waypoints.is_empty():
                var safe_front_z := home_refinery.global_position.z + 11.5
                route_waypoints = [
                    Vector3(global_position.x, 0.0, safe_front_z),
                    Vector3(exit_waypoint.x, 0.0, safe_front_z),
                    exit_waypoint
                ]
            if drive_toward(route_waypoints[0], 5.8, delta):
                route_waypoints.remove_at(0)
                if route_waypoints.is_empty():
                    if home_refinery.has_method("set_cargo_door_open"):
                        home_refinery.set_cargo_door_open(true)
                    state = State.PARKING
        State.PARKING:
            if not is_instance_valid(home_refinery):
                state = State.IDLE_IN_GARAGE; return
            var garage_pt: Vector3 = home_refinery.get_garage_world_pos() if home_refinery.has_method("get_garage_world_pos") else home_refinery.global_position
            if drive_toward(garage_pt, 3.2, delta):
                if home_refinery.has_method("set_cargo_door_open"):
                    home_refinery.set_cargo_door_open(false)
                state = State.IDLE_IN_GARAGE

func credit_refined_nanitium() -> void:
    if ingot_stack: ingot_stack.visible = false
    var hud := get_tree().current_scene.find_child("ResourceHUD", true, false)
    if hud:
        hud.exotic_earths += ingot_amount
        hud.flash_message("REFINED NANITIUM INGOTS DELIVERED (+%d)" % int(ingot_amount))

func drive_toward(dest: Vector3, spd: float, delta: float) -> bool:
    var flat := Vector3(dest.x - global_position.x, 0.0, dest.z - global_position.z)
    var d := flat.length()
    if d < 0.65: return true
    var dir := flat / d
    rotation.y = lerp_angle(rotation.y, atan2(dir.x, dir.z), 6.0 * delta)
    velocity = dir * spd
    move_and_slide()
    for wp in wheels:
        wp.rotate_x(spd * 2.4 * delta)
    return false