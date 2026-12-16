extends Node3D

enum State { ASCENDING, FLYING_TO_BAY, DESCENDING_TO_HATCH, DROPPING_INGOTS, ASCENDING_FROM_HATCH, RETURNING_TO_REFINERY, LANDING_IN_DOME }
var state: int = State.ASCENDING

var home_refinery: Node3D = null
var target_bay: Node3D = null
var launch_pos: Vector3 = Vector3.ZERO
var ingot_amount: float = 10.0

var rotors: Array[Node3D] = []
var ingot_rack: Node3D
var action_timer: float = 0.0
var bob_time: float = 0.0

func create_beveled_ingot_mesh(w: float, h: float, d: float) -> ArrayMesh:
    var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var hw := w * 0.5; var hd := d * 0.5; var tw := hw * 0.78; var td := hd * 0.80
    var b := [Vector3(-hw, 0, -hd), Vector3(hw, 0, -hd), Vector3(hw, 0, hd), Vector3(-hw, 0, hd)]
    var t := [Vector3(-tw, h, -td), Vector3(tw, h, -td), Vector3(tw, h, td), Vector3(-tw, h, td)]
    var add_q := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3):
        st.set_uv(Vector2(0, 0)); st.add_vertex(p0); st.set_uv(Vector2(1, 0)); st.add_vertex(p1); st.set_uv(Vector2(1, 1)); st.add_vertex(p2)
        st.set_uv(Vector2(0, 0)); st.add_vertex(p0); st.set_uv(Vector2(1, 1)); st.add_vertex(p2); st.set_uv(Vector2(0, 1)); st.add_vertex(p3)
    add_q.call(t[0], t[1], t[2], t[3]); add_q.call(b[3], b[2], b[1], b[0])
    for i in range(4):
        var ni := (i + 1) % 4; add_q.call(b[i], b[ni], t[ni], t[i])
    st.generate_normals(); return st.commit()

func _ready() -> void:
    add_to_group("nanitium_drones")
    var body_mat := StandardMaterial3D.new()
    body_mat.albedo_color = Color(0.14, 0.36, 0.72); body_mat.metallic = 0.75; body_mat.roughness = 0.28
    var trim_mat := StandardMaterial3D.new()
    trim_mat.albedo_color = Color(0.58, 0.62, 0.68); trim_mat.metallic = 0.85; trim_mat.roughness = 0.25
    var eye_mat := StandardMaterial3D.new()
    eye_mat.albedo_color = Color(1.0, 0.12, 0.06); eye_mat.emission_enabled = true; eye_mat.emission = Color(1.0, 0.1, 0.05); eye_mat.emission_energy_multiplier = 4.5

    var hull := MeshInstance3D.new(); var hbm := BoxMesh.new(); hbm.size = Vector3(1.15, 0.42, 1.85)
    hull.mesh = hbm; hull.material_override = body_mat; hull.position.y = 0.35; add_child(hull)

    var eye := MeshInstance3D.new(); var ebm := BoxMesh.new(); ebm.size = Vector3(0.75, 0.10, 0.08)
    eye.mesh = ebm; eye.material_override = eye_mat; eye.position = Vector3(0.0, 0.38, 0.94); add_child(eye)

    # Twin Outrigger Tilt-Rotor Nacelles + Spinning Blades
    for sx in [-1.0, 1.0]:
        var arm := MeshInstance3D.new(); var abm := BoxMesh.new(); abm.size = Vector3(1.1, 0.12, 0.28)
        arm.mesh = abm; arm.material_override = trim_mat; arm.position = Vector3(sx * 0.95, 0.42, 0.0); add_child(arm)
        var ring := MeshInstance3D.new(); var rtm := TorusMesh.new(); rtm.inner_radius = 0.56; rtm.outer_radius = 0.66
        ring.mesh = rtm; ring.material_override = trim_mat; ring.position = Vector3(sx * 1.48, 0.46, 0.0); add_child(ring)
        var rpiv := Node3D.new(); rpiv.position = Vector3(sx * 1.48, 0.48, 0.0); add_child(rpiv); rotors.append(rpiv)
        for bi in range(2):

            var bl := MeshInstance3D.new(); var bbm := BoxMesh.new(); bbm.size = Vector3(1.08, 0.02, 0.12)
            bl.mesh = bbm; bl.material_override = body_mat; bl.rotation.y = bi * PI * 0.5; rpiv.add_child(bl)

    # Ventral Cargo Cradle with 10 Beveled Pearlescent Rainbow Refined Nanitium Ingots!
    ingot_rack = Node3D.new(); ingot_rack.position = Vector3(0.0, -0.05, 0.0); add_child(ingot_rack)
    var psh := Shader.new()
    psh.code = "shader_type spatial;\nvoid fragment() {\n\tfloat edge_x = smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);\n\tfloat edge_y = smoothstep(0.0, 0.14, UV.y) * smoothstep(1.0, 0.86, UV.y);\n\tfloat face_mask = edge_x * edge_y;\n\tfloat fres = pow(1.0 - abs(dot(NORMAL, VIEW)), 1.5);\n\tfloat phase = dot(NORMAL, vec3(1.4, 2.2, 0.9)) * 2.6 + UV.x * 2.2 + UV.y * 2.2 + TIME * 0.85;\n\tvec3 pearl = vec3(0.84, 0.89, 0.96);\n\tvec3 rainbow = 0.5 + 0.5 * cos(phase + vec3(0.0, 2.094, 4.188));\n\tvec3 body_col = mix(pearl, rainbow, 0.38 + fres * 0.52);\n\tALBEDO = mix(vec3(0.10, 0.13, 0.18), body_col, face_mask);\n\tEMISSION = rainbow * (0.22 + fres * 0.58) * face_mask;\n\tMETALLIC = 0.94;\n\tROUGHNESS = mix(0.38, 0.12, face_mask);\n}\n"
    var pmat := ShaderMaterial.new(); pmat.shader = psh
    var imesh := create_beveled_ingot_mesh(0.76, 0.14, 0.22)
    for layer in range(2):
        for row in range(5):
            var mi := MeshInstance3D.new(); mi.mesh = imesh; mi.material_override = pmat
            mi.position = Vector3(0.0, layer * 0.15, -0.54 + row * 0.27)
            ingot_rack.add_child(mi)

func launch_delivery(refinery: Node3D, start_pt: Vector3, bay: Node3D, amount: float = 10.0) -> void:
    home_refinery = refinery; launch_pos = start_pt; target_bay = bay; ingot_amount = amount
    global_position = start_pt; state = State.ASCENDING

func _process(delta: float) -> void:
    bob_time += delta
    for idx in range(rotors.size()):
        rotors[idx].rotate_y((34.0 if idx == 0 else -34.0) * delta)

    var cruise_y := maxf(launch_pos.y + 8.5, 13.5)
    match state:
        State.ASCENDING:
            var top_p := Vector3(launch_pos.x, cruise_y, launch_pos.z)
            if fly_toward(top_p, 5.5, delta):
                if is_instance_valid(home_refinery) and home_refinery.has_method("set_dome_open"):
                    home_refinery.set_dome_open(false)
                state = State.FLYING_TO_BAY
        State.FLYING_TO_BAY:
            if not is_instance_valid(target_bay):
                var bays := get_tree().get_nodes_in_group("unit_assembly_bays")
                for b in bays:
                    if is_instance_valid(b) and b.has_method("is_built") and b.is_built():
                        target_bay = b; break
            var dest_roof: Vector3 = target_bay.get_roof_drop_world_pos() if (is_instance_valid(target_bay) and target_bay.has_method("get_roof_drop_world_pos")) else (launch_pos + Vector3(-12.0, 2.0, 6.0))
            var hover_p := Vector3(dest_roof.x, cruise_y, dest_roof.z)
            if fly_toward(hover_p, 8.8, delta):
                if is_instance_valid(target_bay) and target_bay.has_method("open_roof_hatch_for_delivery"):
                    target_bay.open_roof_hatch_for_delivery(3.4)
                state = State.DESCENDING_TO_HATCH
        State.DESCENDING_TO_HATCH:
            var dest_roof: Vector3 = target_bay.get_roof_drop_world_pos() if (is_instance_valid(target_bay) and target_bay.has_method("get_roof_drop_world_pos")) else (launch_pos + Vector3(-12.0, 2.0, 6.0))
            if fly_toward(dest_roof + Vector3(0, 0.65, 0), 4.6, delta):
                action_timer = 1.2; state = State.DROPPING_INGOTS
        State.DROPPING_INGOTS:
            action_timer -= delta
            if action_timer <= 0.0:
                if ingot_rack: ingot_rack.visible = false
                var hud := get_tree().current_scene.find_child("ResourceHUD", true, false)
                if hud:
                    hud.exotic_earths += ingot_amount
                    hud.flash_message("CARGO DRONE DELIVERED REFINED NANITIUM INGOTS (+%d)" % int(ingot_amount))
                state = State.ASCENDING_FROM_HATCH
        State.ASCENDING_FROM_HATCH:
            var up_p := Vector3(global_position.x, cruise_y, global_position.z)
            if fly_toward(up_p, 5.5, delta):
                state = State.RETURNING_TO_REFINERY
        State.RETURNING_TO_REFINERY:
            if not is_instance_valid(home_refinery):
                queue_free(); return
            var ret_hover := Vector3(launch_pos.x, cruise_y, launch_pos.z)
            if fly_toward(ret_hover, 8.8, delta):
                if home_refinery.has_method("set_dome_open"):
                    home_refinery.set_dome_open(true)
                state = State.LANDING_IN_DOME
        State.LANDING_IN_DOME:
            if not is_instance_valid(home_refinery):
                queue_free(); return
            if fly_toward(launch_pos, 4.4, delta):
                if home_refinery.has_method("set_dome_open"):
                    home_refinery.set_dome_open(false)
                queue_free()

func fly_toward(dest: Vector3, spd: float, delta: float) -> bool:
    var diff := dest - global_position
    var d := diff.length()
    if d < 0.35: return true
    var flat := Vector3(diff.x, 0.0, diff.z)
    if flat.length() > 0.2:
        rotation.y = lerp_angle(rotation.y, atan2(flat.x, flat.z), 6.0 * delta)
    global_position += (diff / d) * minf(spd * delta, d)
    return false