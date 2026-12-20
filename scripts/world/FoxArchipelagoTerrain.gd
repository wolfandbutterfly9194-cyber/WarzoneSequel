class_name FoxArchipelagoTerrain
extends Node3D

const MAP_SIZE: int = 1024
const HALF_EXT: float = 512.0
const SEA_LEVEL: float = 0.0
const BASE_ELEV: float = 2.4

const EXOTIC_FIELDS := [Vector2(18.0, 32.0)]

var terrain_3d: Terrain3D = null
var height_img: Image = null
var control_img: Image = null
var color_img: Image = null
var ocean_mesh: MeshInstance3D = null
var pit_holes: Array[Vector2] = []

func _ready() -> void:
	build_fox_archipelago_terrain()
	build_bering_sea_ocean()
	spawn_aleutian_trees_and_harbor()

func _process(_delta: float) -> void:
	var holes: Array[Vector2] = []
	for r in get_tree().get_nodes_in_group("exotic_refineries"):
		if is_instance_valid(r) and (not r.has_method("is_built") or r.is_built()):
			var rp := (r as Node3D).global_position
			holes.append(Vector2(rp.x, rp.z + 3.93))
	if holes.size() != pit_holes.size():
		pit_holes = holes
		if terrain_3d and terrain_3d.data:
			for h_pt in pit_holes:
				carve_refinery_pit_hole(h_pt)

func ridge_fbm(wx: float, wz: float, p_seed: float = 0.0) -> float:
	var sum := 0.0
	var amp := 0.54
	var freq := 0.022
	for i in range(4):
		var a := float(i) * 0.68 + p_seed
		var rx := wx * cos(a) - wz * sin(a)
		var rz := wx * sin(a) + wz * cos(a)
		var n := sin(rx * freq + p_seed) * cos(rz * freq * 1.09 - p_seed * 0.7)
		var r := 1.0 - absf(n)
		sum += r * r * amp
		amp *= 0.48
		freq *= 2.08
	return sum

func capsule_dist(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var l2 := ab.length_squared()
	if l2 < 0.001:
		return p.distance_to(a)
	var t := clampf((p - a).dot(ab) / l2, 0.0, 1.0)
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
		var snake := (sin(t * PI * 2.3 + rng_seed) * 1.35 + cos(t * PI * 3.7 - rng_seed * 1.4) * 0.55) * sin(t * PI * 0.92)
		var curr := dir * r_along + perp * snake
		var d := capsule_dist(p, prev, curr)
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
		if r < 0.35 or r > 11.8:
			continue
		for k in range(ANGLES.size()):
			var base_a: float = float(ANGLES[k]) + float(i) * 0.75
			var reach: float = 8.6 + float((k * 3 + i) % 4) * 0.85
			var rng_seed := float(k * 1.7 + i * 2.3)
			var d_main := dist_to_snaking_arm(rel, base_a, reach, rng_seed)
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

var current_map_id: String = "umnak"

func load_island_map(map_id: String) -> void:
	current_map_id = map_id
	for child in get_children():
		child.queue_free()
	terrain_3d = null
	crisp_surface_mesh = null
	ocean_mesh = null
	pit_holes.clear()
	build_fox_archipelago_terrain()
	build_bering_sea_ocean()
	spawn_aleutian_trees_and_harbor()

func sample_archipelago_height(wx: float, wz: float) -> float:
	var p := Vector2(wx, wz)
	var crag := ridge_fbm(wx, wz, 1.7)
	var fjord_noise := (ridge_fbm(wx * 1.45, wz * 1.45, 4.3) - 0.45) * 24.0

	# Sheltered landing / Mother Base pad at (0, 24) on every island so deployment & construction always work cleanly
	var d_hq := Vector2(wx * 0.80, (wz - 24.0) * 1.05).length()
	var hq_flat := 1.0 - smoothstep(24.0, 38.0, d_hq)
	var h := -6.0

	if current_map_id == "umnak":
		# MAP 1: UMNAK ISLAND (Nikolski Cove, Mount Vsevidof & Samalga/Adugok islets - Reference Image 1)
		var d_main := capsule_dist(p, Vector2(-175.0, 125.0), Vector2(185.0, -95.0)) + fjord_noise * 0.85
		var pinch := 1.0 - smoothstep(10.0, 32.0, p.distance_to(Vector2(65.0, -25.0)))
		var mask := clampf((1.0 - smoothstep(38.0, 68.0, d_main)) - pinch * 0.38, 0.0, 1.0)
		# Nikolski sheltered southern harbor cove
		var d_nikolski := capsule_dist(p, Vector2(-18.0, 50.0), Vector2(22.0, 74.0))
		mask = clampf(mask - (1.0 - smoothstep(14.0, 30.0, d_nikolski)) * 0.88, 0.0, 1.0)
		# Mount Vsevidof stratovolcano cone (-35, -18) + NE plateau ridge (125, -62)
		var d_vsev := p.distance_to(Vector2(-38.0, -22.0))
		var vsev_cone := pow(clampf(1.0 - d_vsev / 68.0, 0.0, 1.0), 1.3) * (32.0 + crag * 12.0)
		var ne_ridge := (1.0 - smoothstep(14.0, 52.0, capsule_dist(p, Vector2(95.0, -45.0), Vector2(165.0, -85.0)))) * (14.0 + crag * 16.0)
		h = lerpf(-6.0, BASE_ELEV + (vsev_cone + ne_ridge) * (1.0 - hq_flat), mask)
		h = lerpf(h, BASE_ELEV, hq_flat * mask)
		# Samalga I. & Adugok I. off the SW tip
		for islet in [Vector2(-235.0, 165.0), Vector2(-135.0, 138.0), Vector2(-75.0, 92.0)]:
			var di := p.distance_to(islet) + fjord_noise * 0.3
			var im := 1.0 - smoothstep(12.0, 26.0, di)
			h = maxf(h, lerpf(-6.0, 1.4 + crag * 9.0 * im, im))

	elif current_map_id == "unalaska":
		# MAP 2: UNALASKA ISLAND (Deep fjord fingers, Beaver Inlet, Makushin Volcano - Reference Image 2)
		var d_main := capsule_dist(p, Vector2(-210.0, 135.0), Vector2(145.0, -65.0)) + fjord_noise * 1.15
		var mask := 1.0 - smoothstep(42.0, 76.0, d_main)
		# Carve deep finger-like fjords along the SE coast (Beaver Inlet) & northern Unalaska Bay
		for f_idx in range(5):
			var fa := Vector2(-120.0 + float(f_idx) * 58.0, 95.0 - float(f_idx) * 32.0)
			var fb := fa + Vector2(-18.0, -34.0)
			var df := capsule_dist(p, fa, fb) + fjord_noise * 0.25
			mask = clampf(mask - (1.0 - smoothstep(9.0, 22.0, df)) * 0.92, 0.0, 1.0)
		# Makushin Volcano massive northern dome (-28, -58)
		var d_mak := p.distance_to(Vector2(-28.0, -58.0))
		var mak_cone := pow(clampf(1.0 - d_mak / 74.0, 0.0, 1.0), 1.25) * (35.0 + crag * 13.0)
		var spine := (1.0 - smoothstep(10.0, 48.0, capsule_dist(p, Vector2(-190.0, 120.0), Vector2(120.0, -55.0)))) * (12.0 + crag * 18.0)
		h = lerpf(-6.0, BASE_ELEV + (mak_cone + spine) * (1.0 - hq_flat), mask)
		h = lerpf(h, BASE_ELEV, hq_flat * mask)

	elif current_map_id == "akutan":
		# MAP 3: AKUTAN & AKUN ISLANDS (Twin volcanic islands separated by Akutan Pass - Reference Image 3)
		var d_akutan := capsule_dist(p, Vector2(-135.0, 28.0), Vector2(-32.0, 12.0)) + fjord_noise * 0.9
		var m_akutan := 1.0 - smoothstep(34.0, 62.0, d_akutan)
		var p_akutan := pow(clampf(1.0 - p.distance_to(Vector2(-88.0, -6.0)) / 54.0, 0.0, 1.0), 1.3) * (28.0 + crag * 12.0)
		var h_aku := lerpf(-6.0, BASE_ELEV + p_akutan * (1.0 - hq_flat), m_akutan)
		h_aku = lerpf(h_aku, BASE_ELEV, hq_flat * m_akutan)

		var d_akun := capsule_dist(p, Vector2(68.0, -36.0), Vector2(155.0, 18.0)) + fjord_noise * 1.1
		var m_akun := 1.0 - smoothstep(28.0, 56.0, d_akun)
		var p_akun := (1.0 - smoothstep(10.0, 44.0, d_akun)) * (16.0 + crag * 18.0)
		var h_akn := lerpf(-6.0, 1.8 + p_akun, m_akun)
		h = maxf(h_aku, h_akn)

	else:
		# MAP 4: UNIMAK ISLAND (Pogromni Volcano, Mount Shishaldin & False Pass - Reference Image 4)
		var d_unimak := capsule_dist(p, Vector2(-185.0, 95.0), Vector2(185.0, -75.0)) + fjord_noise * 0.95
		var mask := 1.0 - smoothstep(48.0, 82.0, d_unimak)
		# False Pass narrow eastern channel around x = +225
		var d_fp := capsule_dist(p, Vector2(215.0, -125.0), Vector2(235.0, 25.0))
		mask = clampf(mask - (1.0 - smoothstep(10.0, 24.0, d_fp)) * 0.95, 0.0, 1.0)
		# Pogromni Volcano (SW) & towering Mount Shishaldin cone (NE)
		var d_pog := p.distance_to(Vector2(-125.0, 55.0))
		var pog_cone := pow(clampf(1.0 - d_pog / 58.0, 0.0, 1.0), 1.3) * (28.0 + crag * 11.0)
		var d_shish := p.distance_to(Vector2(65.0, -45.0))
		var shish_cone := pow(clampf(1.0 - d_shish / 72.0, 0.0, 1.0), 1.2) * (38.0 + crag * 14.0)
		h = lerpf(-6.0, BASE_ELEV + (pog_cone + shish_cone) * (1.0 - hq_flat), mask)
		h = lerpf(h, BASE_ELEV, hq_flat * mask)

	var micro_relief := (sin(wx * 0.42 + wz * 0.31) * cos(wz * 0.47 - wx * 0.29)) * 0.14 * smoothstep(2.6, 5.5, h)
	var crevice := pow(compute_fissure_depth(wx, wz), 0.85)
	return h + micro_relief - crevice * 1.45
func pack_terrain3d_control(base_id: int, overlay_id: int, blend_0_255: int, auto_sh: bool = false) -> float:
	var bits: int = ((base_id & 0x1F) << 27) | ((overlay_id & 0x1F) << 22) | ((blend_0_255 & 0xFF) << 14) | (1 if auto_sh else 0)
	var spb := StreamPeerBuffer.new()
	spb.resize(4)
	spb.put_32(bits)
	spb.seek(0)
	return spb.get_float()

func compute_biome_data(wx: float, wz: float, h: float, slope: float) -> Array:
	var fissure := compute_fissure_depth(wx, wz)
	var grain := (sin(wx * 0.08) * cos(wz * 0.08) * 0.5 + 0.5) * 0.6 + (sin(wx * 0.23 - wz * 0.19) * 0.5 + 0.5) * 0.4

	if fissure > 0.12:
		var pulse := 0.5 + 0.5 * sin(wx * 0.6 + wz * 0.6)
		var core := Color(0.65, 0.20, 1.0).lerp(Color(0.12, 0.82, 1.0), pulse)
		var fcol := Color(0.16, 0.18, 0.22).lerp(core, smoothstep(0.12, 0.75, fissure))
		return [fcol, pack_terrain3d_control(1, 2, 140, false)]

	var base_id := 0
	var over_id := 1
	var blend := 0
	var moss_deep := Color(0.24, 0.35, 0.20).lerp(Color(0.38, 0.44, 0.25), grain)
	var col := moss_deep

	if h < 0.90:
		base_id = 2
		over_id = 0
		blend = int(clampf(smoothstep(0.15, 0.90, h) * 255.0, 0.0, 255.0))
		col = Color(0.14, 0.17, 0.21).lerp(moss_deep, float(blend) / 255.0)
	elif slope > 0.20:
		base_id = 0
		over_id = 1
		blend = int(clampf(smoothstep(0.20, 0.48, slope) * 255.0, 0.0, 255.0))
		col = col.lerp(Color(0.22, 0.25, 0.30), float(blend) / 255.0)

	var snow_t := smoothstep(10.5, 17.5, h + grain * 2.2) * (1.0 - smoothstep(0.42, 0.76, slope))
	if snow_t > 0.05:
		base_id = 1 if slope > 0.24 else 0
		over_id = 3
		blend = int(clampf(snow_t * 255.0, 0.0, 255.0))
		col = col.lerp(Color(0.92, 0.96, 1.02), snow_t)

	var d_hq := Vector2(wx * 0.85, (wz - 24.0) * 1.05).length()
	if d_hq < 23.0 and h > 1.8:
		var pad_t := 1.0 - smoothstep(18.0, 23.0, d_hq)
		base_id = 0
		over_id = 2
		blend = maxi(blend, int(pad_t * 170.0))
		col = col.lerp(Color(0.36, 0.40, 0.44), pad_t * 0.60)

	return [col, pack_terrain3d_control(base_id, over_id, blend, false)]

func register_pbr_texture_slot(slot_id: int, tex_name: String, prefix: String, uv_sc: float) -> void:
	var alb_tex := load("res://assets/textures/%s_albedo.png" % prefix) as Texture2D
	var nrm_tex := load("res://assets/textures/%s_normal.png" % prefix) as Texture2D
	if not alb_tex or not nrm_tex:
		return
	var ta := Terrain3DTextureAsset.new()
	ta.name = tex_name
	ta.id = slot_id
	ta.albedo_texture = alb_tex
	ta.normal_texture = nrm_tex
	ta.uv_scale = uv_sc
	ta.normal_depth = 1.8
	if ta.has_method("set_detiling_rotation"):
		ta.set_detiling_rotation(0.5)
	if ta.has_method("set_detiling_shift"):
		ta.set_detiling_shift(0.5)
	terrain_3d.assets.set_texture_asset(slot_id, ta)

func build_fox_archipelago_terrain() -> void:
	height_img = Image.create(MAP_SIZE, MAP_SIZE, false, Image.FORMAT_RF)
	control_img = Image.create(MAP_SIZE, MAP_SIZE, false, Image.FORMAT_RF)
	color_img = Image.create(MAP_SIZE, MAP_SIZE, false, Image.FORMAT_RGB8)

	for pz in range(MAP_SIZE):
		var wz := float(pz) - HALF_EXT
		for px in range(MAP_SIZE):
			var wx := float(px) - HALF_EXT
			height_img.set_pixel(px, pz, Color(sample_archipelago_height(wx, wz), 0.0, 0.0, 1.0))

	for pz in range(MAP_SIZE):
		var wz := float(pz) - HALF_EXT
		for px in range(MAP_SIZE):
			var wx := float(px) - HALF_EXT
			var h_c := height_img.get_pixel(px, pz).r
			var h_r := height_img.get_pixel(mini(MAP_SIZE - 1, px + 1), pz).r
			var h_d := height_img.get_pixel(px, mini(MAP_SIZE - 1, pz + 1)).r
			var slope := Vector2(h_r - h_c, h_d - h_c).length()
			var bdata := compute_biome_data(wx, wz, h_c, slope)
			color_img.set_pixel(px, pz, bdata[0])
			control_img.set_pixel(px, pz, Color(bdata[1], 0.0, 0.0, 1.0))

	terrain_3d = Terrain3D.new()
	terrain_3d.name = "FoxTerrain3D"
	terrain_3d.free_editor_textures = false

	var t_assets := Terrain3DAssets.new()
	terrain_3d.assets = t_assets
	register_pbr_texture_slot(0, "AleutianTundra", "fox_tundra",    0.35)
	register_pbr_texture_slot(1, "AleutianBasalt", "fox_basalt",    0.28)
	register_pbr_texture_slot(2, "VolcanicSand",   "fox_blacksand", 0.45)
	register_pbr_texture_slot(3, "GlacialSnow",    "fox_snow",      0.35)

	var t_mat := Terrain3DMaterial.new()
	t_mat.show_checkered = false
	t_mat.world_background = Terrain3DMaterial.NONE
	t_mat.show_colormap = true
	terrain_3d.material = t_mat

	add_child(terrain_3d)

	var imported: Array[Image] = []
	imported.resize(Terrain3DRegion.TYPE_MAX)
	imported[Terrain3DRegion.TYPE_HEIGHT] = height_img
	imported[Terrain3DRegion.TYPE_CONTROL] = control_img
	imported[Terrain3DRegion.TYPE_COLOR] = color_img
	terrain_3d.data.import_images(imported, Vector3(-HALF_EXT, 0.0, -HALF_EXT), 0.0, 1.0)
	rebuild_crisp_archipelago_surface()

var crisp_surface_mesh: MeshInstance3D = null

func rebuild_crisp_archipelago_surface() -> void:
	if not height_img or not color_img:
		return
	if is_instance_valid(crisp_surface_mesh):
		crisp_surface_mesh.queue_free()
	if terrain_3d:
		terrain_3d.visible = false

	const STEP := 1
	var gw := MAP_SIZE / STEP
	var gh := MAP_SIZE / STEP
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var verts := PackedVector3Array()
	var cols := PackedColorArray()
	verts.resize(gw * gh)
	cols.resize(gw * gh)

	for gz in range(gh):
		var pz := gz * STEP
		var wz := float(pz) - HALF_EXT
		for gx in range(gw):
			var px := gx * STEP
			var wx := float(px) - HALF_EXT
			var i := gz * gw + gx
			verts[i] = Vector3(wx, height_img.get_pixel(px, pz).r, wz)
			cols[i] = color_img.get_pixel(px, pz)

	for gz in range(gh - 1):
		for gx in range(gw - 1):
			var i0 := gz * gw + gx
			var i1 := i0 + 1
			var i2 := i0 + gw
			var i3 := i2 + 1
			if verts[i0].y < -3.0 and verts[i1].y < -3.0 and verts[i2].y < -3.0 and verts[i3].y < -3.0:
				continue
			for idx in [i0, i1, i2, i1, i3, i2]:
				st.set_color(cols[idx])
				st.add_vertex(verts[idx])

	st.generate_normals()
	var mesh := st.commit()

	var sh := Shader.new()
	sh.code = """
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

uniform sampler2D tex_tundra : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_basalt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_sand   : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_snow   : source_color, filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 w_pos;
varying vec3 w_nrm;

vec3 tri_tex(sampler2D t, vec3 p, vec3 n, float s) {
	vec3 w = pow(abs(n), vec3(4.0));
	w /= max(w.x + w.y + w.z, 0.0001);
	return texture(t, p.zy * s).rgb * w.x + texture(t, p.xz * s).rgb * w.y + texture(t, p.xy * s).rgb * w.z;
}

float hash21(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x), mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);
}

float detail_fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	mat2 rot = mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	for (int i = 0; i < 4; i++) {
		v += a * vnoise(p);
		p = rot * p * 2.13;
		a *= 0.5;
	}
	return v;
}

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	float slope = 1.0 - clamp(w_nrm.y, 0.0, 1.0);
	float h = w_pos.y;
	vec3 vcol = COLOR.rgb;

	// Domain-warped UVs eliminate square tiling; muted sub-arctic Aleutian color grading matches real Alaska tundra
	float macro_n = detail_fbm(w_pos.xz * 0.028);
	float patch_n = detail_fbm(w_pos.xz * 0.085 + vec2(3.7, -2.4));
	vec2 warp_xz = w_pos.xz + vec2(macro_n - 0.5, patch_n - 0.5) * 9.5;
	vec3 rot_pos = vec3(warp_xz.x * 0.84 - warp_xz.y * 0.54, w_pos.y, warp_xz.x * 0.54 + warp_xz.y * 0.84);

	// Deep, rich sub-arctic olive-moss & dark peat tundra (zero washed-out lime green!)
	vec3 t_lo = tri_tex(tex_tundra, rot_pos, w_nrm, 0.05);
	vec3 t_hi = tri_tex(tex_tundra, vec3(warp_xz.x, w_pos.y, warp_xz.y), w_nrm, 0.45);
	vec3 c_tundra = mix(t_lo, t_hi, 0.58) * vec3(0.42, 0.48, 0.36);
	vec3 dark_heath = vec3(0.18, 0.15, 0.10) * (0.70 + patch_n * 0.55);
	vec3 wet_peat   = vec3(0.08, 0.10, 0.08);
	c_tundra = mix(c_tundra, dark_heath, smoothstep(0.44, 0.76, patch_n) * 0.65);
	c_tundra = mix(c_tundra, wet_peat,   smoothstep(0.58, 0.84, macro_n) * 0.58);

	// Dark volcanic black basalt cliffs & black-sand beaches
	vec3 c_basalt = mix(tri_tex(tex_basalt, w_pos, w_nrm, 0.06), tri_tex(tex_basalt, rot_pos, w_nrm, 0.48), 0.62) * vec3(0.28, 0.30, 0.35);
	vec3 c_sand   = mix(tri_tex(tex_sand,   w_pos, w_nrm, 0.18), tri_tex(tex_sand,   rot_pos, w_nrm, 0.95), 0.60) * vec3(0.44, 0.46, 0.49);
	vec3 c_snow   = mix(tri_tex(tex_snow,   w_pos, w_nrm, 0.08), tri_tex(tex_snow,   rot_pos, w_nrm, 0.52), 0.50) * vec3(0.82, 0.86, 0.92);

	float beach_w = 1.0 - smoothstep(0.20, 1.65 + macro_n * 0.45, h);
	float wet_w   = 1.0 - smoothstep(0.0, 0.60, h);
	float cliff_w = smoothstep(0.06, 0.22, slope + (patch_n - 0.5) * 0.05);
	float snow_w  = smoothstep(8.6, 14.8, h + (macro_n - 0.45) * 3.8) * (1.0 - smoothstep(0.28, 0.55, slope));

	vec3 surf = mix(c_tundra, c_sand * mix(1.0, 0.38, wet_w), beach_w);
	surf = mix(surf, c_basalt, cliff_w);
	surf = mix(surf, c_snow, snow_w);

	float micro_grit = detail_fbm(w_pos.xz * 2.8);
	surf *= (0.64 + micro_grit * 0.72);
	if (vcol.b > vcol.g * 1.35 && vcol.b > 0.30) {
		surf = mix(surf, vcol * 1.35, 0.82);
		EMISSION = vcol * 0.90;
	}

	float g0 = detail_fbm(w_pos.xz * 2.8);
	float gx = detail_fbm((w_pos.xz + vec2(0.06, 0.0)) * 2.8);
	float gz = detail_fbm((w_pos.xz + vec2(0.0, 0.06)) * 2.8);
	float bump = mix(0.55, 1.35, cliff_w);
	vec3 n_pert = normalize(w_nrm + vec3((g0 - gx) * bump, 0.0, (g0 - gz) * bump));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_pert, 0.0)).xyz);

	ALBEDO = surf;
	ROUGHNESS = mix(mix(0.88, 0.28, 1.0 - smoothstep(0.0, 0.55, h)), 0.58, snow_w);
	METALLIC = 0.04;
}
"""
	var smat := ShaderMaterial.new()
	smat.shader = sh
	smat.set_shader_parameter("tex_tundra", load("res://assets/textures/fox_tundra_albedo.png"))
	smat.set_shader_parameter("tex_basalt", load("res://assets/textures/fox_basalt_albedo.png"))
	smat.set_shader_parameter("tex_sand",   load("res://assets/textures/fox_blacksand_albedo.png"))
	smat.set_shader_parameter("tex_snow",   load("res://assets/textures/fox_snow_albedo.png"))

	crisp_surface_mesh = MeshInstance3D.new()
	crisp_surface_mesh.name = "FoxCrispSurfaceMesh"
	crisp_surface_mesh.mesh = mesh
	crisp_surface_mesh.material_override = smat
	add_child(crisp_surface_mesh)
func spawn_aleutian_basalt_rocks() -> void:
	# Build a displaced icosahedron volcanic boulder mesh with sharp flat-shaded facets!
	var t := (1.0 + sqrt(5.0)) * 0.5
	var raw_v := [
		Vector3(-1,  t,  0), Vector3( 1,  t,  0), Vector3(-1, -t,  0), Vector3( 1, -t,  0),
		Vector3( 0, -1,  t), Vector3( 0,  1,  t), Vector3( 0, -1, -t), Vector3( 0,  1, -t),
		Vector3( t,  0, -1), Vector3( t,  0,  1), Vector3(-t,  0, -1), Vector3(-t,  0,  1),
	]
	var v_disp: Array[Vector3] = []
	for i in range(raw_v.size()):
		var v: Vector3 = raw_v[i].normalized()
		var crag := 0.78 + 0.34 * absf(sin(float(i) * 2.37 + 0.8))
		v.y *= 0.78
		v_disp.append(v * crag)

	var faces := [
		[0,11,5], [0,5,1], [0,1,7], [0,7,10], [0,10,11],
		[1,5,9], [5,11,4], [11,10,2], [10,7,6], [7,1,8],
		[3,9,4], [3,4,2], [3,2,6], [3,6,8], [3,8,9],
		[4,9,5], [2,4,11], [6,2,10], [8,6,7], [9,8,1],
	]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f in faces:
		var p0 := v_disp[f[0]]
		var p1 := v_disp[f[1]]
		var p2 := v_disp[f[2]]
		var n := (p1 - p0).cross(p2 - p0).normalized()
		for p in [p0, p1, p2]:
			st.set_normal(n)
			st.add_vertex(p)
	var rock_mesh := st.commit()

	var rmat := StandardMaterial3D.new()
	rmat.albedo_texture = load("res://assets/textures/fox_basalt_albedo.png")
	rmat.albedo_color = Color(0.76, 0.80, 0.86)
	rmat.normal_enabled = true
	rmat.normal_texture = load("res://assets/textures/fox_basalt_normal.png")
	rmat.normal_scale = 2.6
	rmat.roughness = 0.86
	rmat.uv1_triplanar = true
	rmat.uv1_scale = Vector3(0.55, 0.55, 0.55)

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = rock_mesh
	var xforms: Array[Transform3D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 981998

	# Place 420 valid rocky boulder clusters along island shorelines, cliff toes & mountain ridges
	var placed_clusters := 0
	var attempts := 0
	while placed_clusters < 420 and attempts < 9000:
		attempts += 1
		var cx := rng.randf_range(-460.0, 460.0)
		var cz := rng.randf_range(-255.0, 275.0)
		if Vector2(cx, cz - 24.0).length() < 34.0:
			continue
		var ch := sample_archipelago_height(cx, cz)
		if ch < -0.10 or ch > 6.8:
			continue
		var h_r := sample_archipelago_height(cx + 1.0, cz)
		var h_d := sample_archipelago_height(cx, cz + 1.0)
		var slope := Vector2(h_r - ch, h_d - ch).length()
		if ch > 1.5 and slope < 0.13:
			continue
		placed_clusters += 1
		var count_in_cluster := rng.randi_range(3, 8)
		for bi in range(count_in_cluster):
			var wx := cx + rng.randf_range(-4.5, 4.5)
			var wz := cz + rng.randf_range(-4.5, 4.5)
			if Vector2(wx, wz - 24.0).length() < 35.0:
				continue
			var h := sample_archipelago_height(wx, wz)
			if h < -0.15 or h > 7.2:
				continue
			var sc := rng.randf_range(0.45, 2.35) * (0.45 if bi > 2 else 1.15)
			var b := Basis(Vector3.UP, rng.randf_range(0.0, TAU)).rotated(Vector3.RIGHT, rng.randf_range(-0.35, 0.35))
			b = b.scaled(Vector3(sc * rng.randf_range(0.85, 1.35), sc * rng.randf_range(0.55, 1.10), sc * rng.randf_range(0.85, 1.35)))
			xforms.append(Transform3D(b, Vector3(wx, h - sc * 0.42, wz)))

	mm.instance_count = xforms.size()
	for idx in range(xforms.size()):
		mm.set_instance_transform(idx, xforms[idx])

	var mmi := MultiMeshInstance3D.new()
	mmi.name = "AleutianBasaltRocks"
	mmi.multimesh = mm
	mmi.material_override = rmat
	add_child(mmi)

func build_sitka_spruce_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1998

	var trunk_r := 0.15
	var trunk_h := 3.4
	for s in range(6):
		var a0 := float(s) * TAU / 6.0
		var a1 := float(s + 1) * TAU / 6.0
		var b0 := Vector3(cos(a0) * trunk_r, 0.0, sin(a0) * trunk_r)
		var b1 := Vector3(cos(a1) * trunk_r, 0.0, sin(a1) * trunk_r)
		var t0 := Vector3(cos(a0) * 0.04, trunk_h, sin(a0) * 0.04)
		var t1 := Vector3(cos(a1) * 0.04, trunk_h, sin(a1) * 0.04)
		var bark := Color(0.16, 0.11, 0.07)
		var n_tr := Vector3(cos((a0 + a1) * 0.5), 0.0, sin((a0 + a1) * 0.5))
		for v in [b0, b1, t1, b0, t1, t0]:
			st.set_normal(n_tr)
			st.set_color(bark)
			st.add_vertex(v)

	# 8 dense overlapping tiers of drooping Aleutian Sitka spruce boughs
	for tier in range(8):
		var ft := float(tier) / 7.0
		var y_base := lerpf(0.45, 2.95, ft)
		var y_tip := y_base + lerpf(0.72, 0.38, ft)
		var r_outer := lerpf(1.42, 0.26, ft)
		var branches := 9 - int(tier / 2.0)
		for bi in range(branches):
			var a := (float(bi) / float(branches)) * TAU + float(tier) * 0.52 + rng.randf_range(-0.14, 0.14)
			var dir := Vector3(cos(a), 0.0, sin(a))
			var side := Vector3(-dir.z, 0.0, dir.x)
			var len_b := r_outer * rng.randf_range(0.88, 1.16)
			var w_b := len_b * 0.54
			var p_root := Vector3(0.0, y_tip, 0.0)
			var p_tip := dir * len_b + Vector3(0.0, y_base - 0.18, 0.0)
			var p_l := dir * (len_b * 0.42) + side * w_b + Vector3(0.0, y_base + 0.05, 0.0)
			var p_r := dir * (len_b * 0.42) - side * w_b + Vector3(0.0, y_base + 0.05, 0.0)
			var col_top := Color(0.08, 0.21, 0.12).lerp(Color(0.16, 0.32, 0.19), ft)
			var col_edge := Color(0.04, 0.12, 0.07)
			var n1 := (p_l - p_root).cross(p_tip - p_root).normalized()
			for v in [p_root, p_l, p_tip]:
				st.set_normal(n1)
				st.set_color(col_top if v == p_root else col_edge)
				st.add_vertex(v)
			var n2 := (p_tip - p_root).cross(p_r - p_root).normalized()
			for v in [p_root, p_tip, p_r]:
				st.set_normal(n2)
				st.set_color(col_top if v == p_root else col_edge)
				st.add_vertex(v)

	return st.commit()

func create_pine_needle_texture() -> ImageTexture:
	var w := 512
	var h := 512
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	var rng := RandomNumberGenerator.new()
	rng.seed = 2026

	# Central woody twig & 8 lateral sub-twigs so every bough has feathery gaps!
	for y in range(16, 488):
		var t := float(y - 16) / 472.0
		var sw := int(round(3.5 * (1.0 - t * 0.72)))
		for dx in range(-sw, sw + 1):
			img.set_pixel(256 + dx, y, Color(0.28, 0.20, 0.13, 1.0))

	var shoots := [
		[256.0, 24.0, 0.0, 460.0, 1.0],
		[256.0, 75.0, -0.58, 210.0, 0.72],
		[256.0, 82.0,  0.58, 210.0, 0.72],
		[256.0, 165.0, -0.52, 185.0, 0.65],
		[256.0, 172.0,  0.52, 185.0, 0.65],
		[256.0, 255.0, -0.46, 150.0, 0.56],
		[256.0, 262.0,  0.46, 150.0, 0.56],
		[256.0, 340.0, -0.40, 110.0, 0.46],
		[256.0, 346.0,  0.40, 110.0, 0.46],
	]

	for sh in shoots:
		var sx0: float = sh[0]
		var sy0: float = sh[1]
		var sang: float = sh[2]
		var slen: float = sh[3]
		var sscale: float = sh[4]
		var n_count := int(slen * 0.95)
		for ni in range(n_count):
			var t := float(ni) / float(n_count)
			var side := -1.0 if (ni % 2 == 0) else 1.0
			var bx := sx0 + sin(sang) * (slen * t)
			var by := sy0 + cos(sang) * (slen * t)
			var nang := sang + side * (0.58 + (1.0 - t) * 0.28 + rng.randf_range(-0.14, 0.14))
			var nlen := (54.0 * (1.0 - t * 0.55) + 14.0) * sscale * rng.randf_range(0.75, 1.15)
			var shade := rng.randf_range(0.82, 1.25)
			for s in range(28):
				var st := float(s) / 27.0
				var px := int(round(bx + sin(nang) * nlen * st))
				var py := int(round(by + cos(nang) * nlen * st))
				if px >= 1 and px < w - 1 and py >= 1 and py < h - 1:
					var col := Color((0.15 + 0.09 * st) * shade, (0.31 + 0.15 * st) * shade, (0.14 + 0.06 * st) * shade, 1.0)
					img.set_pixel(px, py, col)
					if st < 0.55:
						img.set_pixel(px + 1, py, col)

	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func add_cylinder_limb(st: SurfaceTool, p0: Vector3, p1: Vector3, r0: float, r1: float, segs: int = 6) -> void:
	var axis := p1 - p0
	var len_a := axis.length()
	if len_a < 0.001:
		return
	var dir := axis / len_a
	var ref := Vector3.RIGHT if absf(dir.y) > 0.9 else Vector3.UP
	var u := dir.cross(ref).normalized()
	var v := dir.cross(u).normalized()
	for i in range(segs):
		var a0 := float(i) * TAU / float(segs)
		var a1 := float(i + 1) * TAU / float(segs)
		var d0 := u * cos(a0) + v * sin(a0)
		var d1 := u * cos(a1) + v * sin(a1)
		var b0 := p0 + d0 * r0
		var b1 := p0 + d1 * r0
		var t0 := p1 + d0 * r1
		var t1 := p1 + d1 * r1
		st.set_normal(d0); st.set_uv(Vector2(float(i)/segs, 0.0)); st.add_vertex(b0)
		st.set_normal(d1); st.set_uv(Vector2(float(i+1)/segs, 0.0)); st.add_vertex(b1)
		st.set_normal(d1); st.set_uv(Vector2(float(i+1)/segs, len_a)); st.add_vertex(t1)
		st.set_normal(d0); st.set_uv(Vector2(float(i)/segs, 0.0)); st.add_vertex(b0)
		st.set_normal(d1); st.set_uv(Vector2(float(i+1)/segs, len_a)); st.add_vertex(t1)
		st.set_normal(d0); st.set_uv(Vector2(float(i)/segs, len_a)); st.add_vertex(t0)

func add_arched_frond_card(st: SurfaceTool, root: Vector3, dir: Vector3, length: float, width: float, droop: float) -> void:
	var fwd := Vector3(dir.x, 0.0, dir.z)
	if fwd.length() < 0.01:
		fwd = Vector3.FORWARD
	fwd = fwd.normalized()
	var side := fwd.cross(Vector3.UP).normalized()

	# Build a 3-segment V-cupped, arched frond card so needles drape naturally instead of looking like flat paddles!
	var rows := []
	for s in range(4):
		var t := float(s) / 3.0
		var p_c := root + fwd * (length * t) + Vector3(0.0, dir.y * length * t - droop * (t * t) + sin(t * PI) * 0.07, 0.0)
		var hw := width * 0.5 * (0.55 + 0.45 * sin(t * PI * 0.85))
		var cup_y := hw * 0.24
		rows.append([p_c - side * hw + Vector3(0.0, cup_y, 0.0), p_c, p_c + side * hw + Vector3(0.0, cup_y, 0.0), t])

	for s in range(3):
		var r0 = rows[s]
		var r1 = rows[s + 1]
		var nL: Vector3 = ((r0[1] as Vector3) - (r0[0] as Vector3)).cross((r1[0] as Vector3) - (r0[0] as Vector3)).normalized()
		st.set_normal(nL); st.set_uv(Vector2(0.0, r0[3])); st.add_vertex(r0[0])
		st.set_normal(nL); st.set_uv(Vector2(0.5, r0[3])); st.add_vertex(r0[1])
		st.set_normal(nL); st.set_uv(Vector2(0.5, r1[3])); st.add_vertex(r1[1])
		st.set_normal(nL); st.set_uv(Vector2(0.0, r0[3])); st.add_vertex(r0[0])
		st.set_normal(nL); st.set_uv(Vector2(0.5, r1[3])); st.add_vertex(r1[1])
		st.set_normal(nL); st.set_uv(Vector2(0.0, r1[3])); st.add_vertex(r1[0])

		var nR: Vector3 = ((r0[2] as Vector3) - (r0[1] as Vector3)).cross((r1[1] as Vector3) - (r0[1] as Vector3)).normalized()
		st.set_normal(nR); st.set_uv(Vector2(0.5, r0[3])); st.add_vertex(r0[1])
		st.set_normal(nR); st.set_uv(Vector2(1.0, r0[3])); st.add_vertex(r0[2])
		st.set_normal(nR); st.set_uv(Vector2(1.0, r1[3])); st.add_vertex(r1[2])
		st.set_normal(nR); st.set_uv(Vector2(0.5, r0[3])); st.add_vertex(r0[1])
		st.set_normal(nR); st.set_uv(Vector2(1.0, r1[3])); st.add_vertex(r1[2])
		st.set_normal(nR); st.set_uv(Vector2(0.5, r1[3])); st.add_vertex(r1[1])

func build_lsystem_spruce_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1998

	var st_bark := SurfaceTool.new()
	st_bark.begin(Mesh.PRIMITIVE_TRIANGLES)

	var st_leaf := SurfaceTool.new()
	st_leaf.begin(Mesh.PRIMITIVE_TRIANGLES)

	# 1. Tall, furrowed grey-brown Sitka spruce trunk (6.2m tall)
	var trunk_segs := 7
	var trunk_h := 6.2
	var prev_p := Vector3.ZERO
	var prev_r := 0.23
	for s in range(1, trunk_segs + 1):
		var t := float(s) / float(trunk_segs)
		var sway := Vector3(sin(t * 2.2) * 0.08, 0.0, cos(t * 1.9) * 0.06)
		var next_p := Vector3(0.0, t * trunk_h, 0.0) + sway
		var next_r := lerpf(0.23, 0.025, pow(t, 0.85))
		add_cylinder_limb(st_bark, prev_p, next_p, prev_r, next_r, 7)
		prev_p = next_p
		prev_r = next_r

	# 2. Lower trunk branch stubs/knots (y = 0.9m to 2.5m)
	for ki in range(14):
		var ky := rng.randf_range(0.85, 2.55)
		var ka := rng.randf_range(0.0, TAU)
		var kdir := Vector3(cos(ka), rng.randf_range(-0.15, 0.20), sin(ka)).normalized()
		var k0 := Vector3(0.0, ky, 0.0) + kdir * 0.11
		var k1 := k0 + kdir * rng.randf_range(0.16, 0.34)
		add_cylinder_limb(st_bark, k0, k1, 0.042, 0.018, 5)

	# 3. Airy, windswept upper crown boughs (y = 2.45m to 6.15m) with arched feathery spruce fronds
	# 3. Fuller, bushier windswept upper crown boughs (y = 2.25m to 6.18m) with dense 3D spruce fronds
	var whorls := 15
	for wi in range(whorls):
		var ft := float(wi) / float(whorls - 1)
		var wy := lerpf(2.25, 6.15, ft)
		var max_reach := lerpf(2.05, 0.48, pow(ft, 0.82))
		var bough_count := 5 if wi % 2 == 0 else 6
		for bi in range(bough_count):
			if rng.randf() < 0.08 and wi < 11:
				continue
			var ang := (float(bi) / float(bough_count)) * TAU + float(wi) * 1.15 + rng.randf_range(-0.28, 0.28)
			var reach := max_reach * rng.randf_range(0.75, 1.25)
			var h_dir := Vector3(cos(ang), 0.0, sin(ang))
			var side_v := h_dir.cross(Vector3.UP).normalized()
			var p_root := Vector3(0.0, wy, 0.0)
			var droop := 0.36 * (1.0 - ft * 0.62)
			var p_mid := p_root + h_dir * (reach * 0.52) + Vector3(0.0, -droop * 0.45, 0.0)
			var p_tip := p_root + h_dir * reach + Vector3(0.0, -droop + 0.14 * ft, 0.0)
			add_cylinder_limb(st_bark, p_root, p_mid, 0.048 * (1.0 - ft * 0.5), 0.026, 5)
			add_cylinder_limb(st_bark, p_mid, p_tip, 0.026, 0.012, 4)

			var b_dir := (p_tip - p_root).normalized()
			add_arched_frond_card(st_leaf, p_root + h_dir * 0.12, b_dir, reach * 1.02, reach * 0.84, droop * 0.85)
			add_arched_frond_card(st_leaf, p_root + h_dir * 0.22 + Vector3(0, 0.08, 0), (b_dir + Vector3(0, 0.24, 0)).normalized(), reach * 0.78, reach * 0.68, droop * 0.45)
			var dir_l := (h_dir * 0.80 + side_v * 0.60 + Vector3(0.0, b_dir.y, 0.0)).normalized()
			var dir_r := (h_dir * 0.80 - side_v * 0.60 + Vector3(0.0, b_dir.y, 0.0)).normalized()
			add_arched_frond_card(st_leaf, p_mid, dir_l, reach * 0.72, reach * 0.60, droop * 0.55)
			add_arched_frond_card(st_leaf, p_mid, dir_r, reach * 0.72, reach * 0.60, droop * 0.55)

	# Crown spire needle tufts
	for ti in range(4):
		var ta := float(ti) * TAU * 0.25 + 0.3
		var tdir := Vector3(cos(ta) * 0.32, 0.94, sin(ta) * 0.32).normalized()
		add_arched_frond_card(st_leaf, Vector3(0.0, 5.82, 0.0), tdir, 0.68, 0.38, 0.04)

	var arr_mesh := ArrayMesh.new()
	var bark_mat := StandardMaterial3D.new()
	bark_mat.albedo_color = Color(0.42, 0.39, 0.36)
	if ResourceLoader.exists("res://assets/textures/fox_basalt_albedo.png"):
		bark_mat.albedo_texture = load("res://assets/textures/fox_basalt_albedo.png")
		bark_mat.uv1_scale = Vector3(2.5, 1.2, 1.0)
	if ResourceLoader.exists("res://assets/textures/fox_basalt_normal.png"):
		bark_mat.normal_enabled = true
		bark_mat.normal_texture = load("res://assets/textures/fox_basalt_normal.png")
		bark_mat.normal_scale = 1.8
	bark_mat.roughness = 0.92

	var leaf_mat := StandardMaterial3D.new()
	leaf_mat.albedo_texture = create_pine_needle_texture()
	leaf_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	leaf_mat.alpha_scissor_threshold = 0.45
	leaf_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	leaf_mat.roughness = 0.78
	leaf_mat.backlight_enabled = true
	leaf_mat.backlight = Color(0.24, 0.42, 0.20)

	arr_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, st_bark.commit_to_arrays())
	arr_mesh.surface_set_material(0, bark_mat)
	arr_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, st_leaf.commit_to_arrays())
	arr_mesh.surface_set_material(1, leaf_mat)
	return arr_mesh
func spawn_aleutian_trees_and_harbor() -> void:
	var tree_mesh := build_lsystem_spruce_mesh()
	if not tree_mesh or tree_mesh.get_surface_count() == 0:
		return

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = tree_mesh
	var xforms: Array[Transform3D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 42098

	# A. Dense Sitka Spruce Forests climbing steep dark-rock mountain slopes & coastal tree-lines (Photos 4, 7, 8)
	for grove in range(180):
		var gx := rng.randf_range(-420.0, 420.0)
		var gz := rng.randf_range(-240.0, 240.0)
		if Vector2(gx, gz - 24.0).length() < 34.0:
			continue
		var gh := sample_archipelago_height(gx, gz)
		if gh < 1.65 or gh > 11.2:
			continue
		var trees_in_grove := rng.randi_range(8, 22)
		for ti in range(trees_in_grove):
			var wx := gx + rng.randf_range(-8.5, 8.5)
			var wz := gz + rng.randf_range(-8.5, 8.5)
			if Vector2(wx, wz - 24.0).length() < 33.0:
				continue
			var h := sample_archipelago_height(wx, wz)
			# Climb slopes right up to the sub-alpine snowline (1.65m .. 11.5m), allowing steep mountain hillsides!
			if h < 1.65 or h > 11.5:
				continue
			var h_r := sample_archipelago_height(wx + 1.0, wz)
			var h_d := sample_archipelago_height(wx, wz + 1.0)
			if Vector2(h_r - h, h_d - h).length() > 0.58:
				continue
			var alt_scale := lerpf(1.25, 0.65, clampf((h - 2.0) / 9.5, 0.0, 1.0))
			var sc := rng.randf_range(0.75, 1.45) * alt_scale
			var b := Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc * rng.randf_range(0.92, 1.28), sc))
			xforms.append(Transform3D(b, Vector3(wx, h - 0.18, wz)))

	mm.instance_count = xforms.size()
	for idx in range(xforms.size()):
		mm.set_instance_transform(idx, xforms[idx])

	var mmi := MultiMeshInstance3D.new()
	mmi.name = "AleutianSitkaSpruce"
	mmi.multimesh = mm
	add_child(mmi)

	# B. Dense Coastal Alder & Crowberry Scrub Bushes bordering the forest edge & rocky headlands (Photo 5 & 8)
	var st_shrub := SurfaceTool.new()
	st_shrub.begin(Mesh.PRIMITIVE_TRIANGLES)
	for sb in range(14):
		var sa := float(sb) * TAU / 14.0 + sin(float(sb) * 1.7) * 0.25
		var sdir := Vector3(cos(sa) * 0.88, 0.45 + (sb % 3) * 0.14, sin(sa) * 0.88).normalized()
		add_arched_frond_card(st_shrub, Vector3(0.0, 0.06, 0.0), sdir, 0.92, 0.78, 0.22)
	var shrub_mesh := st_shrub.commit()

	var shrub_mat := StandardMaterial3D.new()
	shrub_mat.albedo_texture = (tree_mesh.surface_get_material(1) as StandardMaterial3D).albedo_texture
	shrub_mat.albedo_color = Color(0.72, 0.82, 0.56)
	shrub_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	shrub_mat.alpha_scissor_threshold = 0.42
	shrub_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	shrub_mat.roughness = 0.85

	var mm_shrub := MultiMesh.new()
	mm_shrub.transform_format = MultiMesh.TRANSFORM_3D
	mm_shrub.mesh = shrub_mesh
	var sxforms: Array[Transform3D] = []
	for si in range(3600):
		var wx := rng.randf_range(-410.0, 410.0)
		var wz := rng.randf_range(-235.0, 235.0)
		if Vector2(wx, wz - 24.0).length() < 31.0:
			continue
		var h := sample_archipelago_height(wx, wz)
		if h < 1.35 or h > 9.5:
			continue
		var h_r := sample_archipelago_height(wx + 1.0, wz)
		var h_d := sample_archipelago_height(wx, wz + 1.0)
		if Vector2(h_r - h, h_d - h).length() > 0.45:
			continue
		var sc := rng.randf_range(0.65, 1.55)
		var b := Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc * rng.randf_range(0.72, 1.12), sc))
		sxforms.append(Transform3D(b, Vector3(wx, h - 0.08, wz)))
	mm_shrub.instance_count = sxforms.size()
	for idx in range(sxforms.size()):
		mm_shrub.set_instance_transform(idx, sxforms[idx])
	var mmi_shrub := MultiMeshInstance3D.new()
	mmi_shrub.name = "AleutianShrubs"
	mmi_shrub.multimesh = mm_shrub
	mmi_shrub.material_override = shrub_mat
	add_child(mmi_shrub)

	# C. Tall Beach-Edge Ryegrass & Tundra Grass Tufts concentrated along upper pebble beaches & clearings (Photo 8)
	var st_grass := SurfaceTool.new()
	st_grass.begin(Mesh.PRIMITIVE_TRIANGLES)
	for gi in range(12):
		var ga := float(gi) * TAU / 12.0 + 0.2
		var gdir := Vector3(cos(ga), 0.0, sin(ga))
		var gside := gdir.cross(Vector3.UP).normalized()
		var lean := 0.24 + (gi % 3) * 0.09
		var gh := 0.48 + (gi % 2) * 0.18
		var p0 := gdir * 0.04 - gside * 0.05
		var p1 := gdir * 0.04 + gside * 0.05
		var p2 := gdir * (0.04 + lean) + Vector3(0.0, gh, 0.0)
		var gn := (p1 - p0).cross(p2 - p0).normalized()
		var c_bot := Color(0.14, 0.20, 0.10)
		var c_tip := Color(0.36, 0.40, 0.20) if gi % 2 == 0 else Color(0.24, 0.34, 0.16)
		st_grass.set_normal(gn); st_grass.set_color(c_bot); st_grass.add_vertex(p0)
		st_grass.set_normal(gn); st_grass.set_color(c_bot); st_grass.add_vertex(p1)
		st_grass.set_normal(gn); st_grass.set_color(c_tip); st_grass.add_vertex(p2)
	var grass_mesh := st_grass.commit()

	var grass_mat := StandardMaterial3D.new()
	grass_mat.vertex_color_use_as_albedo = true
	grass_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	grass_mat.roughness = 0.86

	var mm_grass := MultiMesh.new()
	mm_grass.transform_format = MultiMesh.TRANSFORM_3D
	mm_grass.mesh = grass_mesh
	var gxforms: Array[Transform3D] = []
	var g_placed := 0
	var g_tries := 0
	while g_placed < 6500 and g_tries < 45000:
		g_tries += 1
		var wx := rng.randf_range(-400.0, 400.0)
		var wz := rng.randf_range(-230.0, 230.0)
		if Vector2(wx, wz - 24.0).length() < 28.0:
			continue
		var h := sample_archipelago_height(wx, wz)
		# Favor the upper beach grass line (1.2m..2.8m) and lower tundra meadows (2.8m..6.5m)
		if h < 1.25 or h > 6.5:
			continue
		if h > 2.8 and rng.randf() > 0.35:
			continue
		var h_r := sample_archipelago_height(wx + 1.0, wz)
		var h_d := sample_archipelago_height(wx, wz + 1.0)
		if Vector2(h_r - h, h_d - h).length() > 0.28:
			continue
		g_placed += 1
		var sc := rng.randf_range(0.85, 1.75)
		var b := Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc * rng.randf_range(0.90, 1.45), sc))
		gxforms.append(Transform3D(b, Vector3(wx, h - 0.04, wz)))
	mm_grass.instance_count = gxforms.size()
	for idx in range(gxforms.size()):
		mm_grass.set_instance_transform(idx, gxforms[idx])
	var mmi_grass := MultiMeshInstance3D.new()
	mmi_grass.name = "AleutianGrassTufts"
	mmi_grass.multimesh = mm_grass
	mmi_grass.material_override = grass_mat
	add_child(mmi_grass)
func build_bering_sea_ocean() -> void:
	ocean_mesh = MeshInstance3D.new()
	ocean_mesh.name = "BeringSeaOcean"
	var pm := PlaneMesh.new()
	pm.size = Vector2(2600.0, 2600.0)
	pm.subdivide_width = 48
	pm.subdivide_depth = 48

	var d_img := Image.create(MAP_SIZE, MAP_SIZE, false, Image.FORMAT_RGBA8)
	for pz in range(MAP_SIZE):
		for px in range(MAP_SIZE):
			var h := height_img.get_pixel(px, pz).r
			var depth_norm := clampf(-h / 6.0, 0.0, 1.0)
			d_img.set_pixel(px, pz, Color(depth_norm, 0.0, 0.0, 1.0))
	var depth_tex := ImageTexture.create_from_image(d_img)

	var osh := Shader.new()
	osh.code = """
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

uniform sampler2D depth_map;
varying vec3 wpos;

float hash21(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x), mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);
}

float organic_sea(vec2 p, float t) {
	mat2 r1 = mat2(vec2(0.82, -0.57), vec2(0.57, 0.82));
	mat2 r2 = mat2(vec2(-0.48, -0.88), vec2(0.88, -0.48));
	vec2 q = r1 * (p * 0.14) + vec2(t * 0.09, -t * 0.06);
	float warp = vnoise(q * 0.65);
	float n1 = vnoise(q + warp * 1.4);
	float n2 = vnoise(r2 * (p * 0.36) + vec2(-t * 0.14, t * 0.11) - warp * 0.9);
	float n3 = vnoise(r1 * (p * 0.88) + vec2(t * 0.21, t * 0.17));
	return n1 * 0.50 + n2 * 0.33 + n3 * 0.17;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float h0 = organic_sea(wpos.xz, TIME);
	float hx = organic_sea(wpos.xz + vec2(0.22, 0.0), TIME);
	float hz = organic_sea(wpos.xz + vec2(0.0, 0.22), TIME);
	vec3 n_world = normalize(vec3((h0 - hx) * 1.6, 1.0, (h0 - hz) * 1.6));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);

	vec2 map_uv = clamp((wpos.xz + vec2(512.0)) / 1024.0, vec2(0.0), vec2(1.0));
	float water_depth = textureLod(depth_map, map_uv, 0.0).r * 6.0;
	float shallow_t = 1.0 - smoothstep(0.0, 2.5, water_depth);

	float fres = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.6);
	vec3 abyss_bering = vec3(0.020, 0.058, 0.095);
	vec3 swell_teal   = vec3(0.048, 0.142, 0.198);
	vec3 shallow_jade = vec3(0.075, 0.225, 0.245);
	vec3 sky_reflect  = vec3(0.36, 0.47, 0.56);

	vec3 col = mix(abyss_bering, swell_teal, smoothstep(0.24, 0.78, h0));
	col = mix(col, shallow_jade, shallow_t * 0.72);

	float whitecap = smoothstep(0.76, 0.92, h0) * 0.16;
	float surf_wave = sin(water_depth * 6.0 - TIME * 2.4 + h0 * 3.0) * 0.5 + 0.5;
	float shore_foam = (1.0 - smoothstep(0.0, 0.42, water_depth)) * smoothstep(0.45, 0.88, surf_wave * 0.65 + h0 * 0.45);
	float lace_foam = (1.0 - smoothstep(0.0, 0.14, water_depth)) * 0.72;
	float foam = clamp(whitecap + shore_foam * 0.70 + lace_foam, 0.0, 1.0);

	col = mix(col, sky_reflect, fres * 0.58);
	ALBEDO = mix(col, vec3(0.84, 0.90, 0.95), foam);
	ROUGHNESS = mix(0.20, 0.65, foam);
	METALLIC = 0.10;
	SPECULAR = 0.78;
}
"""
	var omat := ShaderMaterial.new()
	omat.shader = osh
	omat.set_shader_parameter("depth_map", depth_tex)
	ocean_mesh.mesh = pm
	ocean_mesh.material_override = omat
	ocean_mesh.position = Vector3(0.0, SEA_LEVEL, 0.0)
	add_child(ocean_mesh)
func get_height_at(wx: float, wz: float) -> float:
	if terrain_3d and terrain_3d.data:
		var h := terrain_3d.data.get_height(Vector3(wx, 0.0, wz))
		if not is_nan(h):
			return h
	return sample_archipelago_height(wx, wz)

func is_buildable_slope(center: Vector3, half_ext: Vector2, max_delta: float = 1.65) -> bool:
	var h_min := 9999.0
	var h_max := -9999.0
	for sx in [-1.0, 0.0, 1.0]:
		for sz in [-1.0, 0.0, 1.0]:
			var h := get_height_at(center.x + sx * half_ext.x, center.z + sz * half_ext.y)
			if h < SEA_LEVEL + 0.4:
				return false
			h_min = minf(h_min, h)
			h_max = maxf(h_max, h)
	return (h_max - h_min) <= max_delta

func carve_refinery_pit_hole(pit_center: Vector2) -> void:
	if not height_img or not terrain_3d or not terrain_3d.data:
		return
	var cx := int(round(pit_center.x + HALF_EXT))
	var cz := int(round(pit_center.y + HALF_EXT))
	for dz in range(-5, 6):
		for dx in range(-5, 6):
			var px := clampi(cx + dx, 0, MAP_SIZE - 1)
			var pz := clampi(cz + dz, 0, MAP_SIZE - 1)
			var d := Vector2(float(dx), float(dz)).length()
			if d < 3.4:
				var cur_h := height_img.get_pixel(px, pz).r
				var cut := (1.0 - smoothstep(2.2, 3.4, d)) * 2.85
				height_img.set_pixel(px, pz, Color(cur_h - cut, 0.0, 0.0, 1.0))
				color_img.set_pixel(px, pz, Color(0.12, 0.14, 0.16))
	var imported: Array[Image] = []
	imported.resize(Terrain3DRegion.TYPE_MAX)
	imported[Terrain3DRegion.TYPE_HEIGHT] = height_img
	imported[Terrain3DRegion.TYPE_CONTROL] = control_img
	imported[Terrain3DRegion.TYPE_COLOR] = color_img
	terrain_3d.data.import_images(imported, Vector3(-HALF_EXT, 0.0, -HALF_EXT), 0.0, 1.0)
	rebuild_crisp_archipelago_surface()

func flatten_building_pad(center: Vector3, half_ext: Vector2, blend_margin: float = 5.5, pit_offset: Vector2 = Vector2.ZERO, pit_rad: float = 0.0, pit_depth: float = 0.0) -> void:
	if not height_img or not terrain_3d or not terrain_3d.data:
		return
	var min_px := clampi(int(floor(center.x - half_ext.x - blend_margin - 2.0 + HALF_EXT)), 0, MAP_SIZE - 1)
	var max_px := clampi(int(ceil(center.x + half_ext.x + blend_margin + 4.0 + HALF_EXT)), 0, MAP_SIZE - 1)
	var min_pz := clampi(int(floor(center.z - half_ext.y - blend_margin - 2.0 + HALF_EXT)), 0, MAP_SIZE - 1)
	var max_pz := clampi(int(ceil(center.z + half_ext.y + blend_margin + 2.0 + HALF_EXT)), 0, MAP_SIZE - 1)
	var pit_c := Vector2(center.x + pit_offset.x, center.z + pit_offset.y)

	for pz in range(min_pz, max_pz + 1):
		var wz := float(pz) - HALF_EXT
		for px in range(min_px, max_px + 1):
			var wx := float(px) - HALF_EXT
			var cur_h := height_img.get_pixel(px, pz).r
			var dx := maxf(0.0, absf(wx - (center.x + 1.6)) - (half_ext.x + 1.8))
			var dz := maxf(0.0, absf(wz - center.z) - half_ext.y)
			var box_dist := Vector2(dx, dz).length()
			if box_dist < blend_margin:
				var blend := 1.0 - smoothstep(0.0, blend_margin, box_dist)
				cur_h = lerpf(cur_h, center.y - 0.03, blend)
				var cur_c := color_img.get_pixel(px, pz)
				color_img.set_pixel(px, pz, cur_c.lerp(Color(0.36, 0.40, 0.44), blend * 0.60))
			if pit_rad > 0.0:
				var d_pit := Vector2(wx, wz).distance_to(pit_c)
				if d_pit < pit_rad:
					cur_h = lerpf(cur_h, center.y - pit_depth, 1.0 - smoothstep(2.2, pit_rad, d_pit))
			height_img.set_pixel(px, pz, Color(cur_h, 0.0, 0.0, 1.0))

	var imported: Array[Image] = []
	imported.resize(Terrain3DRegion.TYPE_MAX)
	imported[Terrain3DRegion.TYPE_HEIGHT] = height_img
	imported[Terrain3DRegion.TYPE_CONTROL] = control_img
	imported[Terrain3DRegion.TYPE_COLOR] = color_img
	terrain_3d.data.import_images(imported, Vector3(-HALF_EXT, 0.0, -HALF_EXT), 0.0, 1.0)
	rebuild_crisp_archipelago_surface()