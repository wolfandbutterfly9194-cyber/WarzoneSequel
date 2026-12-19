class_name DesertTerrain
extends Node3D

const GRID_SIZE: int = 128
const TILE_SIZE: float = 2.0

const EXOTIC_FIELDS := [Vector2(18.0, 32.0)]

func _ready() -> void:
    build_terrain_mesh()

func _process(_delta: float) -> void:
    var holes: Array[Vector2] = []
    for r in get_tree().get_nodes_in_group("exotic_refineries"):
        if is_instance_valid(r) and (not r.has_method("is_built") or r.is_built()):
            var rp := (r as Node3D).global_position
            holes.append(Vector2(rp.x, rp.z + 3.93))
    var count := holes.size()
    while holes.size() < 8:
        holes.append(Vector2(99999.0, 99999.0))
    for child in get_children():
        if child is MeshInstance3D:
            var smat := (child as MeshInstance3D).material_override as ShaderMaterial
            if smat:
                smat.set_shader_parameter("pit_holes", holes)
                smat.set_shader_parameter("pit_hole_count", count)

func dist_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
    var ab := b - a
    var len_sq := ab.length_squared()
    if len_sq < 0.0001: return p.distance_to(a)
    var t := clampf((p - a).dot(ab) / len_sq, 0.0, 1.0)
    return p.distance_to(a + ab * t)

func dist_to_snaking_arm(p: Vector2, base_a: float, reach: float, rng_seed: float) -> float:
    var dir := Vector2(cos(base_a), sin(base_a))
    var perp := Vector2(-dir.y, dir.x)
    var min_d := 999.0
    var prev := dir * 0.45
    const STEPS := 7
    for s in range(1, STEPS + 1):
        var t := float(s) / float(STEPS)
        var r_along := lerpf(0.45, reach, t)
        # Strong organic S-curve meandering perpendicular to the radial direction!
        var snake := (sin(t * PI * 2.3 + rng_seed) * 1.35 + cos(t * PI * 3.7 - rng_seed * 1.4) * 0.55) * sin(t * PI * 0.92)
        var curr := dir * r_along + perp * snake
        var d := dist_to_segment(p, prev, curr)
        if d < min_d:
            min_d = d
        prev = curr
    return min_d

func compute_fissure_depth(wx: float, wz: float) -> float:
    var max_depth := 0.0
    var p := Vector2(wx, wz)
    const ANGLES := [0.18, 1.05, 2.02, 2.88, 3.75, 4.65, 5.45]
    for i in range(EXOTIC_FIELDS.size()):
        var center: Vector2 = EXOTIC_FIELDS[i]
        var rel := p - center
        var r := rel.length()
        if r < 0.35 or r > 11.8: continue
        for k in range(ANGLES.size()):
            var base_a: float = float(ANGLES[k]) + float(i) * 0.75
            var reach: float = 8.6 + float((k * 3 + i) % 4) * 0.85
            var rng_seed := float(k * 1.7 + i * 2.3)

            var d_main := dist_to_snaking_arm(rel, base_a, reach, rng_seed)

            # Snaking secondary fork splitting off mid-crack!
            var dir := Vector2(cos(base_a), sin(base_a))
            var perp := Vector2(-dir.y, dir.x)
            var mid_snake := (sin(0.5 * PI * 2.3 + rng_seed) * 1.35 + cos(0.5 * PI * 3.7 - rng_seed * 1.4) * 0.55)
            var fork_origin := dir * (reach * 0.48) + perp * mid_snake
            var fork_a := base_a + (0.58 if (k + i) % 2 == 0 else -0.56)
            var d_fork := dist_to_snaking_arm(rel - fork_origin, fork_a, reach * 0.52, rng_seed + 3.1)

            var d_min := minf(d_main, d_fork * 1.15)
            var half_w := lerpf(0.46, 0.17, clampf(r / 11.2, 0.0, 1.0))
            var crack := 1.0 - smoothstep(0.05, half_w, d_min)
            if crack > max_depth:
                max_depth = crack
    return max_depth

func get_height_no_crevice(wx: float, wz: float) -> float:
    var dist_hq := Vector2(wx, wz - 28.0).length()
    if dist_hq < 24.0:
        return 0.0
    var n1 := sin(wx * 0.028) * cos(wz * 0.028) + sin((wx + wz) * 0.016) * 0.65
    var n2 := cos(wx * 0.058 - wz * 0.042) * 0.30
    var pass_mask := clampf(minf(absf(wx) / 15.0, absf(wz + 12.0) / 15.0), 0.0, 1.0)
    var raw := maxf(0.0, (n1 + n2 - 0.22) * 8.5) * pass_mask
    # Smooth C1 continuous plateau curve (eliminates blocky 2m square shelves and squared shadows!)
    var terrace1 := smoothstep(0.6, 2.8, raw) * 2.6
    var terrace2 := smoothstep(3.2, 6.2, raw) * 3.8
    var h := lerpf(raw * 0.45, terrace1 + terrace2, 0.78)
    return h * smoothstep(24.0, 40.0, dist_hq)

func get_height_at(wx: float, wz: float) -> float:
    var base_h := get_height_no_crevice(wx, wz)
    var pit_cut := 0.0
    if is_inside_tree():
        for r in get_tree().get_nodes_in_group("exotic_refineries"):
            if is_instance_valid(r) and r.is_built():
                var rp := (r as Node3D).global_position
                var pit_center := Vector2(rp.x, rp.z + 3.93)
                var d_pit := Vector2(wx, wz).distance_to(pit_center)
                if d_pit < 3.25:
                    pit_cut = maxf(pit_cut, (1.0 - smoothstep(2.45, 3.25, d_pit)) * 2.85)
    var crevice := pow(compute_fissure_depth(wx, wz), 0.85)
    return base_h - crevice * 1.45 - pit_cut
func is_near_exotic_field(wx: float, wz: float) -> bool:
    var p := Vector2(wx, wz)
    for f in EXOTIC_FIELDS:
        if p.distance_to(f) < 13.5:
            return true
    return false

func build_terrain_mesh() -> void:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    st.set_smooth_group(0)

    var half_world := (GRID_SIZE * TILE_SIZE) * 0.5

    for gz in range(GRID_SIZE):
        for gx in range(GRID_SIZE):
            var x0 := gx * TILE_SIZE - half_world
            var z0 := gz * TILE_SIZE - half_world
            # Subdivide tiles near Exotic Earth fields into 6x6 micro-quads (0.33m resolution) for razor-sharp 3D crevices!
            var h_a := get_height_no_crevice(x0, z0); var h_b := get_height_no_crevice(x0 + 2.0, z0 + 2.0)
            var h_c := get_height_no_crevice(x0 + 2.0, z0); var h_d := get_height_no_crevice(x0, z0 + 2.0)
            var is_slope := maxf(absf(h_a - h_b), absf(h_c - h_d)) > 0.18
            var near_pit := false
            if is_inside_tree():
                for r in get_tree().get_nodes_in_group("exotic_refineries"):
                    if is_instance_valid(r) and Vector2(x0 + 1.0, z0 + 1.0).distance_to(Vector2((r as Node3D).global_position.x, (r as Node3D).global_position.z + 3.225)) < 4.5:
                        near_pit = true; break
            var sub := 10 if (is_near_exotic_field(x0 + 1.0, z0 + 1.0) or near_pit) else (4 if is_slope else 1)
            var step := TILE_SIZE / float(sub)

            for sz in range(sub):
                for sx in range(sub):
                    var ax0 := x0 + sx * step; var az0 := z0 + sz * step
                    var ax1 := ax0 + step; var az1 := az0 + step
                    var p00 := Vector3(ax0, get_height_at(ax0, az0), az0)
                    var p10 := Vector3(ax1, get_height_at(ax1, az0), az0)
                    var p01 := Vector3(ax0, get_height_at(ax0, az1), az1)
                    var p11 := Vector3(ax1, get_height_at(ax1, az1), az1)

                    var tris := [[p00, p10, p11], [p00, p11, p01]] if absf(p00.y - p11.y) <= absf(p10.y - p01.y) else [[p00, p10, p01], [p10, p11, p01]]
                    for tri in tris:
                        for v in tri:
                            st.set_uv(Vector2(v.x * 0.08, v.z * 0.08))
                            st.set_uv2(Vector2(compute_fissure_depth(v.x, v.z), 0.0))
                            st.add_vertex(v)

    st.generate_normals()
    st.generate_tangents()

    var sh := Shader.new()
    sh.code = """
shader_type spatial;
uniform sampler2D sand_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D cliff_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D norm_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform vec2 pit_holes[8];
uniform int pit_hole_count = 0;
varying vec3 world_pos;
varying vec3 world_nrm;
varying float crevice_depth;

void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
    crevice_depth = UV2.x;
}

void fragment() {
    for (int pi = 0; pi < pit_hole_count; pi++) {
        if (length(world_pos.xz - pit_holes[pi]) < 2.95) {
            discard;
        }
    }
    vec2 wall_shift = vec2(world_pos.y * 0.28, world_pos.y * 0.28) * smoothstep(0.05, 0.45, crevice_depth);
    vec2 uv_near = world_pos.xz * 0.075 + wall_shift;
    vec2 uv_far  = world_pos.xz * 0.017 + vec2(0.37, 0.61) + wall_shift * 0.3;

    vec3 sand_col = mix(texture(sand_tex, uv_near).rgb, texture(sand_tex, uv_far).rgb, 0.45);
    vec2 cliff_uv = vec2((world_pos.x + world_pos.z) * 0.06, world_pos.y * 0.18);
    vec3 cliff_col = texture(cliff_tex, cliff_uv).rgb;

    float slope = 1.0 - clamp(world_nrm.y, 0.0, 1.0);
    float cliff_mask = smoothstep(0.10, 0.34, slope) * (1.0 - smoothstep(0.05, 0.25, crevice_depth));

    float elev_tint = clamp(world_pos.y / 6.5, 0.0, 1.0);
    sand_col *= mix(0.92, 1.08, elev_tint);
    vec3 base_albedo = mix(sand_col, cliff_col, cliff_mask);

    vec2 fields[1] = vec2[1](vec2(18.0, 32.0));
    float field_mask = 0.0;
    float spoke_phase = 0.0;

    for (int i = 0; i < 1; i++) {
        vec2 d = world_pos.xz - fields[i];
        float r = length(d);
        float ang = atan(d.y, d.x);
        float wobble = 11.6 + sin(ang * 5.0 + float(i)) * 1.4 + cos(ang * 3.0 - float(i)) * 1.1;
        float m = 1.0 - smoothstep(wobble - 3.2, wobble + 1.2, r);
        if (m > field_mask) {
            field_mask = m;
            float jag = sin(r * 1.65 + float(i) * 1.7) * 0.13 + cos(r * 3.4 - float(i)) * 0.055;
            float spoke_id = floor(((ang + jag) * 4.0 + float(i) * 0.9) / 3.14159);
            spoke_phase = sin(spoke_id * 3.14159 + TIME * 2.4 - r * 0.65) * 0.5 + 0.5;
        }
    }

    float organic_n = texture(sand_tex, world_pos.xz * 0.19).r * 0.6 + texture(cliff_tex, world_pos.xz * 0.11).r * 0.4;
    vec3 scorch_col = mix(vec3(0.14, 0.12, 0.11), vec3(0.24, 0.20, 0.17), organic_n);

    // Smooth dark-obsidian & subtle-gold root tendrils radiating across the terrain (zero mesh spikes!)
    for (int i = 0; i < 1; i++) {
        vec2 d = world_pos.xz - fields[i];
        float r = length(d);
        if (r > 0.3 && r < 10.5) {
            float ang = atan(d.y, d.x);
            float snake = sin(r * 1.15 + float(i) * 2.1) * 0.24 + cos(r * 2.3 - float(i)) * 0.10;
            float root_wave = abs(sin((ang + snake) * 5.0 + float(i) * 1.3));
            float taper = mix(0.24, 0.04, clamp(r / 10.2, 0.0, 1.0));
            float root_mask = 0.0;
            root_mask *= (1.0 - smoothstep(0.05, 0.30, crevice_depth));
            float gold_thread = smoothstep(0.65, 0.98, 1.0 - (root_wave / max(0.01, taper))) * root_mask;
            vec3 root_col = mix(vec3(0.04, 0.04, 0.05), vec3(0.42, 0.30, 0.10), gold_thread * 0.75);
            scorch_col = mix(scorch_col, root_col, root_mask * 0.90);
        }
    }

    // Steep jagged rock walls inside the 3D crevice + deep recessed energy floor
    float trench_wall = smoothstep(0.06, 0.42, crevice_depth);
    float trench_floor = smoothstep(0.58, 0.92, crevice_depth);
    scorch_col = mix(scorch_col, cliff_col * 0.22, trench_wall);
    scorch_col = mix(scorch_col, vec3(0.01, 0.01, 0.02), trench_floor);

    vec3 purple_glow = vec3(0.68, 0.14, 1.0);
    vec3 blue_glow   = vec3(0.10, 0.68, 1.0);
    vec3 fissure_col = mix(purple_glow, blue_glow, spoke_phase);

    ALBEDO = mix(base_albedo, scorch_col, max(field_mask * 0.88, trench_wall));
    EMISSION = fissure_col * smoothstep(0.25, 0.90, crevice_depth) * 1.85;
    NORMAL_MAP = texture(norm_tex, uv_near).rgb;
    NORMAL_MAP_DEPTH = mix(0.85, 1.85, max(cliff_mask, trench_wall));
    ROUGHNESS = mix(mix(0.92, 0.84, cliff_mask), 0.78, field_mask);
}
"""
    var mat := ShaderMaterial.new()
    mat.shader = sh
    mat.set_shader_parameter("sand_tex", load("res://assets/textures/desert_sand_albedo.png"))
    mat.set_shader_parameter("cliff_tex", load("res://assets/textures/desert_cliff_albedo.png"))
    mat.set_shader_parameter("norm_tex", load("res://assets/textures/desert_normal.png"))

    var mi := MeshInstance3D.new()
    mi.mesh = st.commit()
    mi.material_override = mat
    add_child(mi)
func is_buildable_slope(center: Vector3, half_ext: Vector2, max_delta: float = 1.65) -> bool:
    var h_min := 9999.0
    var h_max := -9999.0
    for sx in [-1.0, 0.0, 1.0]:
        for sz in [-1.0, 0.0, 1.0]:
            var h := get_height_at(center.x + sx * half_ext.x, center.z + sz * half_ext.y)
            h_min = minf(h_min, h)
            h_max = maxf(h_max, h)
    return (h_max - h_min) <= max_delta

func flatten_building_pad(center: Vector3, half_ext: Vector2, blend_margin: float = 5.5, pit_offset: Vector2 = Vector2.ZERO, pit_rad: float = 0.0, pit_depth: float = 0.0) -> void:
    for child in get_children():
        if child is MeshInstance3D and (child as MeshInstance3D).mesh is ArrayMesh:
            var mi := child as MeshInstance3D
            var am := mi.mesh as ArrayMesh
            var mdt := MeshDataTool.new()
            if mdt.create_from_surface(am, 0) == OK:
                var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
                var pit_c := Vector2(center.x + pit_offset.x, center.z + pit_offset.y)
                var shape_pt := func(p: Vector3) -> Vector3:
                    var out := p
                    var dx := maxf(0.0, absf(out.x - (center.x + 1.6)) - (half_ext.x + 1.8))
                    var dz := maxf(0.0, absf(out.z - center.z) - half_ext.y)
                    var box_dist := Vector2(dx, dz).length()
                    if box_dist < blend_margin:
                        out.y = lerpf(out.y, center.y - 0.03, 1.0 - smoothstep(0.0, blend_margin, box_dist))
                    if pit_rad > 0.0:
                        var d_pit := Vector2(out.x, out.z).distance_to(pit_c)
                        if d_pit < pit_rad:
                            out.y = lerpf(out.y, center.y - pit_depth, 1.0 - smoothstep(2.45, pit_rad, d_pit))
                    return out
                for fi in range(mdt.get_face_count()):
                    var v0 := mdt.get_vertex(mdt.get_face_vertex(fi, 0))
                    var v1 := mdt.get_vertex(mdt.get_face_vertex(fi, 1))
                    var v2 := mdt.get_vertex(mdt.get_face_vertex(fi, 2))
                    var fc := (v0 + v1 + v2) / 3.0
                    if Vector2(fc.x - center.x, fc.z - center.z).length() < 12.5:
                        var m01 := (v0 + v1) * 0.5; var m12 := (v1 + v2) * 0.5; var m20 := (v2 + v0) * 0.5
                        for sub_tri in [[v0, m01, m20], [m01, v1, m12], [m20, m12, v2], [m01, m12, m20]]:
                            for sv in sub_tri:
                                var sp: Vector3 = shape_pt.call(sv)
                                st.set_uv(Vector2(sp.x * 0.08, sp.z * 0.08)); st.set_uv2(Vector2(0.0, 0.0)); st.add_vertex(sp)
                    else:
                        for sv in [v0, v1, v2]:
                            st.set_uv(Vector2(sv.x * 0.08, sv.z * 0.08)); st.set_uv2(Vector2(0.0, 0.0)); st.add_vertex(sv)
                st.generate_normals(); st.generate_tangents()
                am.clear_surfaces(); st.commit(am)
                for sc in mi.get_children():
                    if sc is StaticBody3D:
                        sc.queue_free()
                mi.create_trimesh_collision()
                var smat := mi.material_override as ShaderMaterial
                if smat:
                    var holes: Array[Vector2] = []
                    for r in get_tree().get_nodes_in_group("exotic_refineries"):
                        if is_instance_valid(r) and (not r.has_method("is_built") or r.is_built()):
                            var rp := (r as Node3D).global_position
                            holes.append(Vector2(rp.x, rp.z + 3.93))
                    while holes.size() < 8:
                        holes.append(Vector2(99999.0, 99999.0))
                    smat.set_shader_parameter("pit_holes", holes)
                    smat.set_shader_parameter("pit_hole_count", get_tree().get_nodes_in_group("exotic_refineries").size())