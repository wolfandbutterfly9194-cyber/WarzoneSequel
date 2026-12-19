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
    var armor_mat := StandardMaterial3D.new()
    armor_mat.albedo_color = Color(0.12, 0.34, 0.70); armor_mat.metallic = 0.82; armor_mat.roughness = 0.22
    var dark_mat := StandardMaterial3D.new()
    dark_mat.albedo_color = Color(0.16, 0.19, 0.24); dark_mat.metallic = 0.88; dark_mat.roughness = 0.28
    var trim_mat := StandardMaterial3D.new()
    trim_mat.albedo_color = Color(0.66, 0.72, 0.78); trim_mat.metallic = 0.90; trim_mat.roughness = 0.20
    var cyan_mat := StandardMaterial3D.new()
    cyan_mat.albedo_color = Color(0.25, 0.90, 1.0); cyan_mat.emission_enabled = true; cyan_mat.emission = Color(0.20, 0.85, 1.0); cyan_mat.emission_energy_multiplier = 3.2
    var eye_mat := StandardMaterial3D.new()
    eye_mat.albedo_color = Color(1.0, 0.12, 0.06); eye_mat.emission_enabled = true; eye_mat.emission = Color(1.0, 0.10, 0.05); eye_mat.emission_energy_multiplier = 4.8

    # Streamlined Tapered Stealth Fuselage + Swept Nose Cone + Crimson AI Sensor Visor
    var body := MeshInstance3D.new(); var bprism := PrismMesh.new(); bprism.size = Vector3(1.10, 2.25, 0.44)
    body.mesh = bprism; body.material_override = armor_mat; body.rotation_degrees = Vector3(90, 0, 0); body.position = Vector3(0.0, 0.46, 0.12); add_child(body)

    var spine := MeshInstance3D.new(); var sbm := BoxMesh.new(); sbm.size = Vector3(0.46, 0.22, 1.65)
    spine.mesh = sbm; spine.material_override = dark_mat; spine.position = Vector3(0.0, 0.62, -0.15); add_child(spine)

    var eye := MeshInstance3D.new(); var ebm := BoxMesh.new(); ebm.size = Vector3(0.54, 0.07, 0.10)
    eye.mesh = ebm; eye.material_override = eye_mat; eye.position = Vector3(0.0, 0.46, 0.98); add_child(eye)

    # Swept Forward-Canted Outrigger Wings + Shrouded Vectored Ducted Tilt-Rotors + Twin Tail Fins
    for sx in [-1.0, 1.0]:
        var wing := MeshInstance3D.new(); var wbm := BoxMesh.new(); wbm.size = Vector3(1.25, 0.08, 0.48)
        wing.mesh = wbm; wing.material_override = armor_mat; wing.position = Vector3(sx * 0.88, 0.50, 0.02); wing.rotation_degrees = Vector3(0, -sx * 16.0, -sx * 6.0); add_child(wing)
        var tail := MeshInstance3D.new(); var tbm := BoxMesh.new(); tbm.size = Vector3(0.06, 0.36, 0.42)
        tail.mesh = tbm; tail.material_override = trim_mat; tail.position = Vector3(sx * 0.34, 0.68, -0.78); tail.rotation_degrees = Vector3(-18.0, 0, sx * 24.0); add_child(tail)

        var shroud := MeshInstance3D.new(); var rtm := TorusMesh.new(); rtm.inner_radius = 0.50; rtm.outer_radius = 0.62
        shroud.mesh = rtm; shroud.material_override = dark_mat; shroud.position = Vector3(sx * 1.48, 0.54, 0.12); add_child(shroud)
        var glow_r := MeshInstance3D.new(); var gtm := TorusMesh.new(); gtm.inner_radius = 0.48; gtm.outer_radius = 0.51
        glow_r.mesh = gtm; glow_r.material_override = cyan_mat; glow_r.position = Vector3(sx * 1.48, 0.50, 0.12); add_child(glow_r)

        var rpiv := Node3D.new(); rpiv.position = Vector3(sx * 1.48, 0.55, 0.12); add_child(rpiv); rotors.append(rpiv)
        for bi in range(3):
            var bl := MeshInstance3D.new(); var bbm := BoxMesh.new(); bbm.size = Vector3(0.96, 0.015, 0.09)
            bl.mesh = bbm; bl.material_override = trim_mat; bl.rotation.y = bi * (TAU / 3.0); rpiv.add_child(bl)

    # Underslung Armored Cargo Crate Suspended on 4 Clamp Pylons (cradling the 10 Refined Nanitium ingots!)
    var crate_root := Node3D.new(); crate_root.position = Vector3(0.0, -0.08, -0.05); add_child(crate_root)
    for px in [-0.42, 0.42]:
        for pz in [-0.58, 0.58]:
            var pylon := MeshInstance3D.new(); var pbm := BoxMesh.new(); pbm.size = Vector3(0.07, 0.42, 0.07)
            pylon.mesh = pbm; pylon.material_override = trim_mat; pylon.position = Vector3(px, 0.24, pz); crate_root.add_child(pylon)

    for entry in [
        [Vector3(0, 0.0, 0),      Vector3(0.98, 0.06, 1.54), dark_mat],
        [Vector3(-0.46, 0.16, 0), Vector3(0.06, 0.30, 1.54), trim_mat],
        [Vector3(0.46, 0.16, 0),  Vector3(0.06, 0.30, 1.54), trim_mat],
        [Vector3(0, 0.16, 0.74),  Vector3(0.98, 0.30, 0.06), armor_mat],
        [Vector3(0, 0.16, -0.74), Vector3(0.98, 0.30, 0.06), armor_mat],
    ]:
        var cw := MeshInstance3D.new(); var cbm := BoxMesh.new(); cbm.size = entry[1]
        cw.mesh = cbm; cw.material_override = entry[2]; cw.position = entry[0]; crate_root.add_child(cw)
    ingot_rack = Node3D.new(); ingot_rack.position = Vector3(0.0, 0.04, 0.0); crate_root.add_child(ingot_rack)
    var psh := Shader.new()
    psh.code = "shader_type spatial;\nvoid fragment() {\n\tfloat edge_x = smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);\n\tfloat edge_y = smoothstep(0.0, 0.14, UV.y) * smoothstep(1.0, 0.86, UV.y);\n\tfloat face_mask = edge_x * edge_y;\n\tfloat fres = pow(1.0 - abs(dot(NORMAL, VIEW)), 1.5);\n\tfloat phase = dot(NORMAL, vec3(1.4, 2.2, 0.9)) * 2.6 + UV.x * 2.2 + UV.y * 2.2 + TIME * 0.85;\n\tvec3 pearl = vec3(0.84, 0.89, 0.96);\n\tvec3 rainbow = 0.5 + 0.5 * cos(phase + vec3(0.0, 2.094, 4.188));\n\tvec3 body_col = mix(pearl, rainbow, 0.38 + fres * 0.52);\n\tALBEDO = mix(vec3(0.10, 0.13, 0.18), body_col, face_mask);\n\tEMISSION = rainbow * (0.22 + fres * 0.58) * face_mask;\n\tMETALLIC = 0.94;\n\tROUGHNESS = mix(0.38, 0.12, face_mask);\n}\n"
    var pmat := ShaderMaterial.new(); pmat.shader = psh
    var imesh := create_beveled_ingot_mesh(0.76, 0.13, 0.22)
    for layer in range(2):
        for row in range(5):
            var mi := MeshInstance3D.new(); mi.mesh = imesh; mi.material_override = pmat
            mi.position = Vector3(0.0, layer * 0.14, -0.52 + row * 0.26)
            ingot_rack.add_child(mi)

func launch_delivery(refinery: Node3D, start_pt: Vector3, bay: Node3D, amount: float = 10.0) -> void:
    home_refinery = refinery; launch_pos = start_pt; target_bay = bay; ingot_amount = amount
    global_position = start_pt; state = State.ASCENDING

func _process(delta: float) -> void:
    bob_time += delta
    for idx in range(rotors.size()):
        rotors[idx].rotate_y((38.0 if idx == 0 else -38.0) * delta)

    var cruise_y := maxf(launch_pos.y + 9.2, 14.0)
    match state:
        State.ASCENDING:
            if fly_toward(Vector3(launch_pos.x, cruise_y, launch_pos.z), 5.5, delta):
                if is_instance_valid(home_refinery) and home_refinery.has_method("set_dome_open"):
                    home_refinery.set_dome_open(false)
                state = State.FLYING_TO_BAY
        State.FLYING_TO_BAY:
            if not is_instance_valid(target_bay):
                for b in get_tree().get_nodes_in_group("unit_assembly_bays"):
                    if is_instance_valid(b) and b.has_method("is_built") and b.is_built():
                        target_bay = b; break
            var dest_roof: Vector3 = target_bay.get_roof_drop_world_pos() if (is_instance_valid(target_bay) and target_bay.has_method("get_roof_drop_world_pos")) else (launch_pos + Vector3(-12.0, 2.0, 6.0))
            if fly_toward(Vector3(dest_roof.x, cruise_y, dest_roof.z), 9.2, delta):
                if is_instance_valid(target_bay) and target_bay.has_method("open_roof_hatch_for_delivery"):
                    target_bay.open_roof_hatch_for_delivery(3.4)
                state = State.DESCENDING_TO_HATCH
        State.DESCENDING_TO_HATCH:
            var dest_roof: Vector3 = target_bay.get_roof_drop_world_pos() if (is_instance_valid(target_bay) and target_bay.has_method("get_roof_drop_world_pos")) else (launch_pos + Vector3(-12.0, 2.0, 6.0))
            if fly_toward(dest_roof + Vector3(0, 0.55, 0), 4.6, delta):
                action_timer = 1.2; state = State.DROPPING_INGOTS
        State.DROPPING_INGOTS:
            action_timer -= delta
            if action_timer <= 0.0:
                if ingot_rack: ingot_rack.visible = false
                var hud := get_tree().current_scene.find_child("ResourceHUD", true, false)
                if hud:
                    hud.exotic_earths = minf(500.0, hud.exotic_earths + ingot_amount)
                    if is_instance_valid(target_bay) and target_bay.has_method("sync_ingot_stock_display"): target_bay.sync_ingot_stock_display()
                    hud.flash_message("CARGO DRONE DELIVERED REFINED NANITIUM CRATE (+%d)" % int(ingot_amount))
                state = State.ASCENDING_FROM_HATCH
        State.ASCENDING_FROM_HATCH:
            if fly_toward(Vector3(global_position.x, cruise_y, global_position.z), 5.5, delta):
                state = State.RETURNING_TO_REFINERY
        State.RETURNING_TO_REFINERY:
            if not is_instance_valid(home_refinery):
                queue_free(); return
            if fly_toward(Vector3(launch_pos.x, cruise_y, launch_pos.z), 9.2, delta):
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
        rotation.y = lerp_angle(rotation.y, atan2(flat.x, flat.z), 6.5 * delta)
        rotation.x = lerp_angle(rotation.x, deg_to_rad(10.0), 5.0 * delta)
    else:
        rotation.x = lerp_angle(rotation.x, 0.0, 6.0 * delta)
    global_position += (diff / d) * minf(spd * delta, d)
    return false