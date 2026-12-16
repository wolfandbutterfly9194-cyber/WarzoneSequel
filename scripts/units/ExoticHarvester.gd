extends CharacterBody3D

const HarvesterScene = preload("res://assets/models/units/exotic_harvester.glb")

enum State { IDLE, MOVING_TO_FIELD, HARVESTING, RETURNING_TO_APPROACH, REVERSING_TO_DOCK, UNLOADING }

var state: State = State.IDLE
var is_selected: bool = false
var target_field: Node3D = null
var target_refinery: Node3D = null
var move_dest: Vector3 = Vector3.ZERO
var cargo: float = 0.0
const MAX_CARGO: float = 300.0
var tip_angle: float = 0.0

var body_root: Node3D
var dump_bed: Node3D
var laser_turret: Node3D
var crystal_fill: Node3D
var rear_hatch_piv: Node3D
var pour_stream: MeshInstance3D = null
var sel_ring: MeshInstance3D
var wheels: Array[Node3D] = []
var laser_beams: Array[MeshInstance3D] = []
var laser_sheaths: Array[MeshInstance3D] = []
var laser_sockets: Array[Node3D] = []
var impact_sparks: CPUParticles3D = null

func _ready() -> void:
    add_to_group("player_units")
    add_to_group("harvesters")

    body_root = Node3D.new()
    add_child(body_root)
    var inst := HarvesterScene.instantiate()
    body_root.add_child(inst)

    dump_bed = inst.find_child("Harvester_DumpBed", true, false) as Node3D
    laser_turret = inst.find_child("Harvester_LaserTurret", true, false) as Node3D
    crystal_fill = inst.find_child("Harvester_CrystalFill", true, false) as Node3D
    var liq_sh := Shader.new()
    liq_sh.code = "shader_type spatial;\nrender_mode cull_disabled;\nvoid fragment() {\n\tvec2 p = UV * 14.0;\n\tfloat warp = sin(p.x * 1.7 + cos(p.y * 1.9 - TIME * 3.2) * 1.6) + cos(p.y * 2.3 + TIME * 2.4);\n\tfloat fiber1 = abs(sin(p.x * 2.8 + warp * 1.4 - TIME * 4.5));\n\tfloat fiber2 = abs(cos(p.y * 3.4 - warp * 1.2 - TIME * 5.5));\n\tfloat grain = fract(sin(dot(floor(UV * 64.0), vec2(12.9898, 78.233))) * 43758.5453) * 0.06;\n\tfloat vein_v = smoothstep(0.82, 0.99, fiber1);\n\tfloat vein_c = smoothstep(0.86, 0.99, fiber2);\n\tvec3 bark = mix(vec3(0.02, 0.015, 0.04), vec3(0.09, 0.06, 0.15), fiber1 * fiber2) + grain;\n\tALBEDO = bark;\n\tEMISSION = vec3(0.46, 0.14, 0.88) * vein_v * 1.15 + vec3(0.10, 0.64, 0.95) * vein_c * 0.95;\n\tROUGHNESS = 0.22;\n\tMETALLIC = 0.58;\n}\n"
    var liq_mat := ShaderMaterial.new(); liq_mat.shader = liq_sh
    if crystal_fill is MeshInstance3D:
        var cmi := crystal_fill as MeshInstance3D
        var bm_box := BoxMesh.new()
        bm_box.size = Vector3(1.22, 0.62, 1.64)
        cmi.mesh = bm_box
        cmi.position = Vector3(0.0, 0.42, -0.84)
        cmi.material_override = liq_mat

    rear_hatch_piv = inst.find_child("Bed_RearHatchPiv", true, false) as Node3D
    var glass_vp := inst.find_child("Bed_GlassViewport", true, false) as MeshInstance3D
    if glass_vp:
        var gmat := StandardMaterial3D.new()
        gmat.albedo_color = Color(0.55, 0.88, 1.0, 0.20)
        gmat.roughness = 0.08; gmat.metallic = 0.15
        gmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
        gmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
        glass_vp.material_override = gmat

    pour_stream = MeshInstance3D.new()
    var pcm := CylinderMesh.new()
    pcm.top_radius = 0.34; pcm.bottom_radius = 0.24; pcm.height = 1.0; pcm.radial_segments = 16; pcm.cap_top = false; pcm.cap_bottom = false
    pour_stream.mesh = pcm; pour_stream.material_override = liq_mat; pour_stream.visible = false
    get_tree().current_scene.add_child(pour_stream)

    for wi in range(6):
        var tire := inst.find_child("Harv_TireRubber_" + str(wi), true, false) as MeshInstance3D
        if tire:
            var hub_center: Vector3 = tire.global_transform * tire.get_aabb().get_center()
            var axle := Node3D.new()
            body_root.add_child(axle)
            axle.global_position = hub_center
            tire.reparent(axle, true)
            for prefix in ["Harv_MetalRim_", "Harv_RimHub_"]:
                var part := inst.find_child(prefix + str(wi), true, false) as Node3D
                if part:
                    part.reparent(axle, true)
            for lug_i in range(12):
                var lug := inst.find_child("Harv_TireLug_" + str(wi) + "_" + str(lug_i), true, false) as Node3D
                if lug:
                    lug.reparent(axle, true)
            wheels.append(axle)

    for side in ["L", "R"]:
        var sock := inst.find_child("Socket_Laser_" + side, true, false) as Node3D
        if sock:
            laser_sockets.append(sock)
            var bm := MeshInstance3D.new()
            var cm := CylinderMesh.new()
            cm.top_radius = 0.024
            cm.bottom_radius = 0.036
            cm.height = 1.0
            cm.radial_segments = 12
            cm.rings = 1
            cm.cap_top = false
            cm.cap_bottom = false
            var core_mat := StandardMaterial3D.new()
            core_mat.albedo_color = Color(0.75, 0.98, 1.0, 0.95)
            core_mat.emission_enabled = true
            core_mat.emission = Color(0.25, 0.90, 1.0)
            core_mat.emission_energy_multiplier = 4.2
            core_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
            bm.mesh = cm
            bm.material_override = core_mat
            bm.visible = false
            get_tree().current_scene.add_child(bm)
            laser_beams.append(bm)

            var sm := MeshInstance3D.new()
            var scm := CylinderMesh.new()
            scm.top_radius = 0.095
            scm.bottom_radius = 0.14
            scm.height = 1.0
            scm.radial_segments = 20
            scm.rings = 1
            scm.cap_top = false
            scm.cap_bottom = false
            var sh := Shader.new()
            sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, depth_draw_never, cull_disabled;\nvoid fragment() {\n\tfloat v = 1.0 - UV.y;\n\tfloat u = UV.x * 6.28318;\n\tfloat helix1 = pow(max(0.0, sin(u * 2.0 + v * 18.0 - TIME * 22.0)), 4.0);\n\tfloat helix2 = pow(max(0.0, sin(-u * 2.0 + v * 14.0 - TIME * 16.0)), 3.0);\n\tfloat surge = pow(max(0.0, sin(v * 8.0 - TIME * 14.0)), 3.0);\n\tfloat ends = smoothstep(0.0, 0.05, v) * smoothstep(1.0, 0.90, v);\n\tvec3 col = vec3(0.08, 0.72, 1.0) * helix1 * 1.4 + vec3(0.65, 0.18, 1.0) * helix2 * 1.3 + vec3(0.45, 0.95, 1.0) * surge * 0.9;\n\tALBEDO = col * ends;\n\tALPHA = ends * clamp(helix1 + helix2 + surge * 0.5, 0.0, 1.0);\n}\n"
            var smat := ShaderMaterial.new()
            smat.shader = sh
            sm.mesh = scm
            sm.material_override = smat
            sm.visible = false
            get_tree().current_scene.add_child(sm)
            laser_sheaths.append(sm)

    sel_ring = MeshInstance3D.new()
    var tm := TorusMesh.new()
    tm.inner_radius = 1.65
    tm.outer_radius = 1.82
    tm.rings = 28
    tm.ring_segments = 6
    var rmat := StandardMaterial3D.new()
    rmat.albedo_color = Color(0.2, 0.95, 0.35, 0.9)
    rmat.emission_enabled = true
    rmat.emission = Color(0.2, 0.95, 0.35)
    rmat.emission_energy_multiplier = 2.2
    sel_ring.mesh = tm
    sel_ring.material_override = rmat
    sel_ring.position.y = 0.08
    sel_ring.scale = Vector3(1, 0.15, 1)
    sel_ring.visible = false
    add_child(sel_ring)

    impact_sparks = CPUParticles3D.new()
    impact_sparks.amount = 36
    impact_sparks.lifetime = 0.65
    impact_sparks.direction = Vector3(0, 1, 0)
    impact_sparks.spread = 65.0
    impact_sparks.initial_velocity_min = 1.4
    impact_sparks.initial_velocity_max = 3.2
    impact_sparks.gravity = Vector3(0, -4.5, 0)
    impact_sparks.emitting = false
    var sp_m := SphereMesh.new()
    sp_m.radius = 0.045
    sp_m.height = 0.09
    var sp_mat := StandardMaterial3D.new()
    sp_mat.albedo_color = Color(0.4, 0.95, 1.0)
    sp_mat.emission_enabled = true
    sp_mat.emission = Color(0.25, 0.88, 1.0)
    sp_mat.emission_energy_multiplier = 4.5
    sp_m.material = sp_mat
    impact_sparks.mesh = sp_m
    get_tree().current_scene.add_child(impact_sparks)

    update_visual_cargo()
    call_deferred("begin_auto_harvest")

func set_selected(val: bool) -> void:
    is_selected = val
    if sel_ring:
        sel_ring.visible = val
func begin_auto_harvest() -> void:
    var best_field: Node3D = null
    var best_d: float = 99999.0
    for f in get_tree().get_nodes_in_group("exotic_nodes"):
        if is_instance_valid(f) and f.exotic_amount > 50.0:
            var d: float = global_position.distance_to(f.global_position)
            if d < best_d:
                best_d = d
                best_field = f
    if best_field:
        order_harvest_field(best_field)

func order_harvest_field(field: Node3D) -> void:
    stop_unloading()
    target_field = field
    var dir := (global_position - field.global_position)
    dir.y = 0.0
    if dir.length() < 0.1:
        dir = Vector3.BACK
    move_dest = field.global_position + dir.normalized() * 6.8
    state = State.MOVING_TO_FIELD

func order_return_to_refinery(ref: Node3D = null) -> void:
    stop_unloading()
    if ref and is_instance_valid(ref):
        target_refinery = ref
    else:
        var best_r: Node3D = null
        var best_d: float = 99999.0
        for r in get_tree().get_nodes_in_group("exotic_refineries"):
            if is_instance_valid(r) and r.is_built():
                var d: float = global_position.distance_to(r.global_position)
                if d < best_d:
                    best_d = d
                    best_r = r
        target_refinery = best_r
    if is_instance_valid(target_refinery):
        move_dest = target_refinery.get_approach_world_pos()
        state = State.RETURNING_TO_APPROACH

func set_move_target(pos: Vector3) -> void:
    stop_unloading()
    move_dest = pos
    state = State.MOVING_TO_FIELD
    target_field = null

func stop_unloading() -> void:
    if is_instance_valid(target_refinery) and target_refinery.has_method("set_unloading_active"):
        target_refinery.set_unloading_active(false)
    for bm in laser_beams:
        bm.visible = false
    for sm in laser_sheaths:
        sm.visible = false
    if impact_sparks:
        impact_sparks.emitting = false

func _physics_process(delta: float) -> void:
    var is_mining := false
    var is_tipping := false

    match state:
        State.IDLE:
            if cargo >= MAX_CARGO:
                order_return_to_refinery()
            else:
                begin_auto_harvest()
        State.MOVING_TO_FIELD:
            if drive_toward(move_dest, 7.2, false, delta):
                if is_instance_valid(target_field):
                    state = State.HARVESTING
                else:
                    state = State.IDLE
        State.HARVESTING:
            if not is_instance_valid(target_field) or cargo >= MAX_CARGO:
                order_return_to_refinery()
            else:
                is_mining = true
                face_point(target_field.global_position, delta)
                var mined: float = minf(14.5 * delta, minf(MAX_CARGO - cargo, target_field.exotic_amount))
                cargo += mined
                target_field.exotic_amount -= mined
                update_visual_cargo()
                update_mining_lasers()
                if cargo >= MAX_CARGO:
                    order_return_to_refinery()
        State.RETURNING_TO_APPROACH:
            if not is_instance_valid(target_refinery):
                state = State.IDLE
            elif drive_toward(target_refinery.get_approach_world_pos(), 7.5, false, delta):
                state = State.REVERSING_TO_DOCK
        State.REVERSING_TO_DOCK:
            if not is_instance_valid(target_refinery):
                state = State.IDLE
            else:
                target_refinery.set_unloading_active(true)
                var dock_p: Vector3 = target_refinery.get_dock_world_pos()
                dock_p.x = target_refinery.global_position.x
                global_position.x = move_toward(global_position.x, dock_p.x, 1.8 * delta)
                if drive_toward(dock_p, 2.4, true, delta):
                    global_position.x = dock_p.x
                    rotation.y = lerp_angle(rotation.y, PI, 6.0 * delta)
                    state = State.UNLOADING
        State.UNLOADING:
            is_tipping = true
            if is_instance_valid(target_refinery):
                target_refinery.set_unloading_active(true)
            if tip_angle > 0.42:
                var dumped := minf(52.0 * delta, cargo)
                cargo -= dumped
                update_visual_cargo()
                if is_instance_valid(target_refinery) and target_refinery.has_method("deposit_raw_ore"):
                    target_refinery.deposit_raw_ore(dumped)
                if cargo <= 0.1:
                    cargo = 0.0
                    update_visual_cargo()
                    if is_instance_valid(target_refinery) and target_refinery.has_method("begin_laser_smelting"):
                        target_refinery.begin_laser_smelting()
                    begin_auto_harvest()

    for bm in laser_beams:
        bm.visible = is_mining
    for sm in laser_sheaths:
        sm.visible = is_mining
    if impact_sparks:
        impact_sparks.emitting = is_mining

    var target_tip := 0.68 if is_tipping else 0.0
    tip_angle = move_toward(tip_angle, target_tip, 1.3 * delta)
    if dump_bed:
        dump_bed.rotation.x = tip_angle
    if rear_hatch_piv:
        rear_hatch_piv.rotation.x = -tip_angle * 1.45
    if pour_stream:
        var pouring := is_tipping and tip_angle > 0.38 and cargo > 0.5 and is_instance_valid(target_refinery)
        pour_stream.visible = pouring
        if pouring and dump_bed:
            global_position.x = move_toward(global_position.x, target_refinery.global_position.x, 2.5 * delta)
            rotation.y = lerp_angle(rotation.y, PI, 5.0 * delta)
            var chute_p := dump_bed.to_global(Vector3(0.0, -0.02, 0.15))
            var pit_p := Vector3(target_refinery.global_position.x, target_refinery.global_position.y - 0.85, target_refinery.global_position.z + 3.225)
            pour_stream.global_position = (chute_p + pit_p) * 0.5
            pour_stream.look_at(pit_p, Vector3.UP)
            pour_stream.rotate_object_local(Vector3.RIGHT, PI * 0.5)
            pour_stream.scale = Vector3(1.0, chute_p.distance_to(pit_p), 1.0)

    snap_to_terrain(delta)

func drive_toward(dest: Vector3, spd: float, reverse: bool, delta: float) -> bool:
    var diff := dest - global_position
    diff.y = 0.0
    if diff.length() < 1.15:
        velocity = Vector3.ZERO
        return true
    var dir := diff.normalized()
    var sep := Vector3.ZERO
    if not reverse:
        for other in get_tree().get_nodes_in_group("player_units"):
            if other == self or not is_instance_valid(other):
                continue
            var od := global_position - (other as Node3D).global_position
            od.y = 0.0
            var dist := od.length()
            if dist > 0.01 and dist < 3.4:
                var away := od / dist
                var side := Vector3(-away.z, 0.0, away.x)
                sep += (away + side * 0.75) * ((3.4 - dist) / 3.4)
    var steer_dir := (dir + sep * 0.85).normalized()
    var desired_yaw := atan2(dir.x, dir.z) if reverse else atan2(-steer_dir.x, -steer_dir.z)
    rotation.y = lerp_angle(rotation.y, desired_yaw, 5.5 * delta)
    velocity = steer_dir * spd
    move_and_slide()
    var spin := (-spd if reverse else spd) * delta / 0.50
    for w in wheels:
        w.rotation.x -= spin
    return false

func face_point(pt: Vector3, delta: float) -> void:
    var diff := pt - global_position
    diff.y = 0.0
    if diff.length() > 0.1:
        rotation.y = lerp_angle(rotation.y, atan2(-diff.x, -diff.z), 5.0 * delta)

func update_visual_cargo() -> void:
    if not crystal_fill:
        return
    var ratio := clampf(cargo / MAX_CARGO, 0.0, 1.0)
    crystal_fill.visible = ratio > 0.01
    var h_scale := maxf(0.02, ratio)
    crystal_fill.scale = Vector3(1.0, h_scale, 1.0)
    crystal_fill.position.y = 0.12 + (0.31 * h_scale)

func update_mining_lasers() -> void:
    if not is_instance_valid(target_field):
        return
    if laser_turret:
        var aim_pt := target_field.global_position + Vector3(0.0, 0.55, 0.0)
        var local_dir := body_root.to_local(aim_pt) - laser_turret.position
        laser_turret.rotation.y = atan2(-local_dir.x, -local_dir.z)
    for i in range(laser_beams.size()):
        var start_p := laser_sockets[i].global_position
        var end_p := target_field.global_position + Vector3((-1.2 if i == 0 else 1.2), 0.5, 0.0)
        var bm := laser_beams[i]
        bm.global_position = (start_p + end_p) * 0.5
        bm.look_at(end_p, Vector3.UP)
        bm.rotate_object_local(Vector3.RIGHT, PI * 0.5)
        var dist_l := start_p.distance_to(end_p)
        bm.scale = Vector3(1.0, dist_l, 1.0)
        if i < laser_sheaths.size():
            var sm := laser_sheaths[i]
            sm.global_transform = bm.global_transform
            sm.scale = Vector3(1.0, dist_l, 1.0)
    if impact_sparks:
        impact_sparks.global_position = target_field.global_position + Vector3(0.0, 0.55, 0.0)

func snap_to_terrain(delta: float) -> void:
    var terrain := get_tree().current_scene.get_node_or_null("DesertTerrain")
    if terrain and terrain.has_method("get_height_at"):
        var gx := global_position.x
        var gz := global_position.z
        var h_center: float = terrain.get_height_no_crevice(gx, gz) if terrain.has_method("get_height_no_crevice") else terrain.get_height_at(gx, gz)
        global_position.y = h_center
        var hf: float = terrain.get_height_no_crevice(gx - sin(rotation.y) * 1.5, gz - cos(rotation.y) * 1.5) if terrain.has_method("get_height_no_crevice") else terrain.get_height_at(gx - sin(rotation.y) * 1.5, gz - cos(rotation.y) * 1.5)
        var hb: float = terrain.get_height_no_crevice(gx + sin(rotation.y) * 1.5, gz + cos(rotation.y) * 1.5) if terrain.has_method("get_height_no_crevice") else terrain.get_height_at(gx + sin(rotation.y) * 1.5, gz + cos(rotation.y) * 1.5)
        body_root.rotation.x = lerpf(body_root.rotation.x, clampf(atan2(hf - hb, 3.0), -0.35, 0.35), 10.0 * delta)