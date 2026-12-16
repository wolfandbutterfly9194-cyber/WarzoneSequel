import bpy, bmesh, math, os, random

tex_dir = os.path.abspath("assets/textures")
res_dir = os.path.abspath("assets/models/resources")
os.makedirs(tex_dir, exist_ok=True); os.makedirs(res_dir, exist_ok=True)

def hash2(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0x7fffffff
    n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
    return ((n ^ (n >> 16)) & 0x7fffffff) / float(0x7fffffff)

def tile_noise(u, v, period, seed):
    x = u * period; y = v * period
    x0 = int(math.floor(x)); y0 = int(math.floor(y))
    fx = x - x0; fy = y - y0
    sx = fx * fx * (3.0 - 2.0 * fx); sy = fy * fy * (3.0 - 2.0 * fy)
    ix0 = x0 % period; ix1 = (x0 + 1) % period
    iy0 = y0 % period; iy1 = (y0 + 1) % period
    v00 = hash2(ix0, iy0, seed); v10 = hash2(ix1, iy0, seed)
    v01 = hash2(ix0, iy1, seed); v11 = hash2(ix1, iy1, seed)
    return (v00*(1-sx) + v10*sx)*(1-sy) + (v01*(1-sx) + v11*sx)*sy

def fbm_tile(u, v, base_p, octaves, seed):
    val = 0.0; amp = 0.5; freq = base_p; norm = 0.0
    for o in range(octaves):
        val += tile_noise(u, v, freq, seed + o * 37) * amp
        norm += amp; amp *= 0.5; freq *= 2
    return val / norm

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels; p = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()
    return p

def height_to_normal(h_map, w, strength=4.5):
    norm = [0.0] * (w * w * 4)
    for y in range(w):
        for x in range(w):
            l = h_map[y * w + ((x - 1) % w)]; r = h_map[y * w + ((x + 1) % w)]
            u = h_map[((y - 1) % w) * w + x]; d = h_map[((y + 1) % w) * w + x]
            dx, dy, dz = (l - r) * strength, (u - d) * strength, 1.0
            inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz)
            idx = (y * w + x) * 4
            norm[idx], norm[idx+1], norm[idx+2], norm[idx+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0
    return norm

W = 512
h_crys = [0.5] * (W * W); c_crys = [0.0] * (W * W * 4)
h_gold = [0.5] * (W * W); c_gold = [0.0] * (W * W * 4)
c_ground = [0.0] * (W * W * 4); h_tree = [0.5] * (W * W); c_tree = [0.0] * (W * W * 4)

for y in range(W):
    v = y / float(W)
    for x in range(W):
        u = x / float(W)
        idx = (y * W + x) * 4

        # 1. HIGH-CONTRAST FACETED SAPPHIRE-CYAN CRYSTAL TEXTURE (Dark growth bands + crisp bright ridges)
        n_c = fbm_tile(u, v, 8, 4, 11)
        striation = abs(math.sin((u * 18.0 + n_c * 2.8) * math.pi)) ** 1.6
        fracture = 1.0 if abs(fbm_tile(u, v, 6, 3, 29) - 0.5) < 0.026 else 0.0
        edge_dark = 0.35 if (u < 0.05 or u > 0.95 or v > 0.68 and v < 0.72) else 1.0
        h_crys[y * W + x] = 0.15 + striation * 0.65 + fracture * 0.35
        c_crys[idx]   = min(1.0, (0.02 + striation * 0.14 + fracture * 0.50) * edge_dark)
        c_crys[idx+1] = min(1.0, (0.14 + striation * 0.56 + fracture * 0.50) * edge_dark)
        c_crys[idx+2] = min(1.0, (0.36 + striation * 0.58 + fracture * 0.25) * edge_dark)
        c_crys[idx+3] = 1.0

        # 2. RICH METALLIC GOLD ORE BOULDER WITH SHARP AMETHYST-PURPLE VEINS
        rock = fbm_tile(u, v, 6, 4, 73)
        crag = fbm_tile(u, v, 18, 3, 91)
        ridge = 1.0 - abs(fbm_tile(u, v, 5, 4, 137) * 2.0 - 1.0)
        purple_vein = max(0.0, (ridge - 0.91) / 0.09) * 0.52
        gold_fleck = max(0.0, (crag - 0.45) / 0.55)
        h_gold[y * W + x] = rock * 0.6 + crag * 0.4 - purple_vein * 0.28

        ridge_blk = 1.0 - abs(fbm_tile(u, v, 9, 4, 271) * 2.0 - 1.0)
        black_vein = max(0.0, (ridge_blk - 0.89) / 0.11) * 0.65
        h_gold[y * W + x] -= black_vein * 0.22

        # Warm rose-copper red tinge blended into rich metallic gold
        gr = (0.76 + gold_fleck * 0.24 + rock * 0.16) * (1.0 - black_vein)
        gg = (0.42 + gold_fleck * 0.24 + rock * 0.09) * (1.0 - black_vein)
        gb = (0.11 + gold_fleck * 0.07) * (1.0 - black_vein)
        c_gold[idx]   = min(1.0, gr * (1.0 - purple_vein) + 0.44 * purple_vein)
        c_gold[idx+1] = min(1.0, gg * (1.0 - purple_vein) + 0.12 * purple_vein)
        c_gold[idx+2] = min(1.0, gb * (1.0 - purple_vein) + 0.66 * purple_vein)
        c_gold[idx+3] = 1.0

        # 3. GROUND MINERAL STAIN PATCH (Organic radial alpha mask + dark crystalline earth)
        dx = (u - 0.5) * 2.0; dy = (v - 0.5) * 2.0
        ang = math.atan2(dy, dx)
        dist = math.hypot(dx, dy)
        edge_wobble = 0.78 + 0.12 * math.sin(ang * 5.0 + 0.7) + 0.08 * math.cos(ang * 3.0 - 1.1) + (rock - 0.5) * 0.18
        alpha = max(0.0, min(1.0, (edge_wobble - dist) / 0.18))
        dust_vein = max(0.0, (ridge - 0.84) / 0.16)
        c_ground[idx]   = min(1.0, 0.13 + rock * 0.08 + dust_vein * 0.26)
        c_ground[idx+1] = min(1.0, 0.12 + rock * 0.07 + dust_vein * 0.21)
        c_ground[idx+2] = min(1.0, 0.13 + rock * 0.08 + dust_vein * 0.14)
        c_ground[idx+3] = alpha * 0.92

        # 4. DARK ROCK TREE BARK WITH GOLD, CYAN & PURPLE MINERAL VEINS
        bark_n = fbm_tile(u, v, 10, 4, 511)
        r_gold = 1.0 - abs(fbm_tile(u, v, 6, 3, 601) * 2.0 - 1.0)
        r_cyan = 1.0 - abs(fbm_tile(u, v, 7, 3, 709) * 2.0 - 1.0)
        r_purp = 1.0 - abs(fbm_tile(u, v, 5, 3, 811) * 2.0 - 1.0)
        v_gold = max(0.0, (r_gold - 0.88) / 0.12)
        v_cyan = max(0.0, (r_cyan - 0.88) / 0.12)
        v_purp = max(0.0, (r_purp - 0.88) / 0.12)

        h_tree[y * W + x] = 0.4 + bark_n * 0.4 + (v_gold + v_cyan + v_purp) * 0.2
        base_r = 0.07 + bark_n * 0.06
        base_g = 0.07 + bark_n * 0.06
        base_b = 0.09 + bark_n * 0.07
        r_blk = 1.0 - abs(fbm_tile(u, v, 11, 3, 937) * 2.0 - 1.0)
        v_blk = max(0.0, (r_blk - 0.87) / 0.13) * 0.85
        tr = min(1.0, (base_r + v_gold * 0.95 + v_cyan * 0.10 + v_purp * 0.65) * (1.0 - v_blk))
        tg = min(1.0, (base_g + v_gold * 0.72 + v_cyan * 0.88 + v_purp * 0.14) * (1.0 - v_blk))
        tb = min(1.0, (base_b + v_gold * 0.12 + v_cyan * 0.98 + v_purp * 0.95) * (1.0 - v_blk))
        c_tree[idx], c_tree[idx+1], c_tree[idx+2], c_tree[idx+3] = tr, tg, tb, 1.0

crys_alb = save_img("exotic_blue_crystal_albedo", W, W, c_crys, False)
crys_nrm = save_img("exotic_blue_crystal_normal", W, W, height_to_normal(h_crys, W, 4.5), True)
gold_alb = save_img("exotic_gold_vein_albedo", W, W, c_gold, False)
gold_nrm = save_img("exotic_gold_vein_normal", W, W, height_to_normal(h_gold, W, 5.2), True)
gnd_alb  = save_img("exotic_ground_scorch_albedo", W, W, c_ground, False)
tree_alb = save_img("exotic_tree_bark_albedo", W, W, c_tree, False)
tree_nrm = save_img("exotic_tree_bark_normal", W, W, height_to_normal(h_tree, W, 5.0), True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def make_tex_mat(name, alb, nrm=None, met=0.2, rough=0.25, emit_col=(0,0,0,1), emit_str=0.0, alpha=False):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        mat.blend_method = 'BLEND'
        nt.links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit_col
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if nrm:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.8
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_tinted_crys_mat(name, tint_rgb, emit_rgb, emit_str):
    mat = make_tex_mat(name, crys_alb, crys_nrm, 0.32, 0.14, (emit_rgb[0], emit_rgb[1], emit_rgb[2], 1.0), emit_str)
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    tex_node = bsdf.inputs["Base Color"].links[0].from_node
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
    nt.links.new(tex_node.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    return mat

mat_crys = make_tinted_crys_mat("Exotic_FacetedSapphire", (0.55, 0.78, 1.15), (0.04, 0.28, 0.72), 0.38)
mat_crys_aqua = make_tinted_crys_mat("Exotic_FacetedAqua", (0.50, 1.08, 1.05), (0.04, 0.52, 0.58), 0.44)
mat_crys_indigo = make_tinted_crys_mat("Exotic_FacetedIndigo", (0.48, 0.46, 1.15), (0.14, 0.16, 0.68), 0.36)
crys_mats = [mat_crys, mat_crys_aqua, mat_crys_indigo]
mat_gold_rock = make_tex_mat("Exotic_PurpleVeinedGold", gold_alb, gold_nrm, 0.78, 0.28, (0.0, 0.0, 0.0, 1.0), 0.0)
mat_tree = make_tex_mat("Exotic_DarkRockTreeMat", tree_alb, tree_nrm, 0.42, 0.48, (0.12, 0.18, 0.28, 1.0), 0.22)
mat_ground = make_tex_mat("Exotic_GroundCrust", gnd_alb, None, 0.05, 0.92, (0,0,0,1), 0.0, alpha=True)

def build_chiseled_crystal(name, loc, rot_deg, radius, height, mat):
    # True hexagonal crystal shaft + sharp chiseled pyramidal point (flat-shaded facets for sharp glint!)
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    sides = 6
    shaft_h = height * 0.68
    v_bot = [bm.verts.new((math.cos(i*math.tau/sides)*radius, math.sin(i*math.tau/sides)*radius, 0.0)) for i in range(sides)]
    v_mid = [bm.verts.new((math.cos(i*math.tau/sides)*radius*0.92, math.sin(i*math.tau/sides)*radius*0.92, shaft_h)) for i in range(sides)]
    v_tip = bm.verts.new((0.0, 0.0, height))
    for i in range(sides):
        ni = (i + 1) % sides
        f1 = bm.faces.new((v_bot[i], v_bot[ni], v_mid[ni], v_mid[i]))
        for l, c in zip(f1.loops, [(0,0), (1,0), (1,0.7), (0,0.7)]): l[uv].uv = c
        f2 = bm.faces.new((v_mid[i], v_mid[ni], v_tip))
        for l, c in zip(f2.loops, [(0,0.7), (1,0.7), (0.5,1.0)]): l[uv].uv = c
    bm.faces.new(v_bot[::-1])
    m = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = False # Crisp crystal facets!
    obj = bpy.data.objects.new(name, m); obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.collection.objects.link(obj); obj.data.materials.append(mat)
    return obj

def build_ore_boulder(name, loc, scale_xyz, seed, mat):
    # Sculpted jagged boulder with procedural vertex displacement so gold + purple veins wrap naturally
    random.seed(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, 0))
    obj = bpy.context.active_object; obj.name = name
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for v in bm.verts:
        disp = 0.78 + 0.34 * math.sin(v.co.x * 3.7 + seed) * math.cos(v.co.y * 4.1 - seed) + random.uniform(-0.10, 0.10)
        v.co.x *= scale_xyz[0] * disp
        v.co.y *= scale_xyz[1] * disp
        v.co.z = max(-0.15, v.co.z * scale_xyz[2] * disp + scale_xyz[2] * 0.35)
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 0.45 + 0.5, (l.vert.co.y + l.vert.co.z) * 0.45 + 0.5)
    bm.to_mesh(obj.data); bm.free()
    for p in obj.data.polygons: p.use_smooth = False # Chiseled mineral rock faces
    obj.location = loc; obj.rotation_euler = (0, 0, random.uniform(0, math.tau))
    obj.data.materials.append(mat)
    return obj

objs = []

# 1. SUBDIVIDED GROUND MINERAL STAIN MESH (13m x 13m organic stained earth patch that conforms to terrain!)
bm_g = bmesh.new(); uv_g = bm_g.loops.layers.uv.verify()
g_segs = 24; g_size = 26.0
g_verts = []
for iy in range(g_segs + 1):
    row = []
    for ix in range(g_segs + 1):
        u = ix / float(g_segs); v = iy / float(g_segs)
        row.append(bm_g.verts.new(((u - 0.5) * g_size, (v - 0.5) * g_size, 0.04)))
    g_verts.append(row)
for iy in range(g_segs):
    for ix in range(g_segs):
        f = bm_g.faces.new((g_verts[iy][ix], g_verts[iy][ix+1], g_verts[iy+1][ix+1], g_verts[iy+1][ix]))
        for l, c in zip(f.loops, [(ix/g_segs, iy/g_segs), ((ix+1)/g_segs, iy/g_segs), ((ix+1)/g_segs, (iy+1)/g_segs), (ix/g_segs, (iy+1)/g_segs)]):
            l[uv_g].uv = c
gm = bpy.data.meshes.new("Exotic_GroundPatchMesh"); bm_g.to_mesh(gm); bm_g.free()
g_obj = bpy.data.objects.new("Exotic_GroundPatch", gm); bpy.context.collection.objects.link(g_obj)
bpy.data.objects.remove(g_obj, do_unlink=True)

# 2. SKINNY GNARLED DARK-ROCK REGENERATION TREE WITH MULTI-TIERED BRANCHES
def build_tapered_branch(name, p0, p1, r0, r1, mat):
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    v0 = math.Vector(p0); v1 = math.Vector(p1)
    axis = v1 - v0; length = axis.length
    z_dir = axis.normalized()
    up_ref = math.Vector((1, 0, 0)) if abs(z_dir.z) > 0.9 else math.Vector((0, 0, 1))
    x_dir = z_dir.cross(up_ref).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    segs = 7; rings = 5
    ring_verts = []
    for ri in range(rings + 1):
        t = ri / float(rings)
        # Organic gnarl bend along branch
        bend = math.sin(t * math.pi) * 0.08
        center = v0.lerp(v1, t) + (x_dir * bend)
        rad = r0 * (1.0 - t) + r1 * t
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.tau
            pt = center + (x_dir * math.cos(a) + y_dir * math.sin(a)) * rad
            ring.append(bm.verts.new(pt))
        ring_verts.append(ring)
    for ri in range(rings):
        a0, a1 = ring_verts[ri], ring_verts[ri + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new((a0[s], a0[ns], a1[ns], a1[s]))
            for l, c in zip(f.loops, [(s/segs, ri/rings), ((s+1)/segs, ri/rings), ((s+1)/segs, (ri+1)/rings), (s/segs, (ri+1)/rings)]):
                l[uv].uv = c
    bm.faces.new(ring_verts[0][::-1]); bm.faces.new(ring_verts[-1])
    m = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = False
    obj = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(obj); obj.data.materials.append(mat)
    return obj

import mathutils
math.Vector = mathutils.Vector

# Slender twisted dark-rock trunk + gnarled surface roots
objs.append(build_tapered_branch("Exotic_TreeTrunkLower", (0, 0, 0.0), (0.09, -0.06, 2.65), 0.36, 0.22, mat_tree))
objs.append(build_tapered_branch("Exotic_TreeTrunkUpper", (0.09, -0.06, 2.58), (-0.06, 0.07, 4.95), 0.22, 0.065, mat_tree))
for rt in range(6):
    ra = (rt / 6.0) * math.tau + 0.3
    objs.append(build_tapered_branch(f"Exotic_Root_{rt}", (math.cos(ra)*0.24, math.sin(ra)*0.24, 0.55), (math.cos(ra)*1.25, math.sin(ra)*1.25, 0.02), 0.15, 0.04, mat_tree))

def build_organic_fruit(name, stem_tip, mat_stem, mat_fruit, scale_f):
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    prof = [
        (0.00, 0.000), (0.00, 0.016), (-0.08, 0.014), (-0.14, 0.042 * scale_f),
        (-0.22, 0.095 * scale_f), (-0.31, 0.105 * scale_f), (-0.40, 0.068 * scale_f), (-0.48, 0.000)
    ]
    segs = 8
    rings = []
    for pz, pr in prof:
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.tau
            wob = 1.0 + 0.12 * math.sin(a * 3.0 + scale_f * 5.0)
            ring.append(bm.verts.new((stem_tip[0] + math.cos(a)*pr*wob, stem_tip[1] + math.sin(a)*pr*wob, stem_tip[2] + pz)))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.material_index = 0 if ri < 2 else 1
            for l, c in zip(f.loops, [(s/segs, ri/7.0), ((s+1)/segs, ri/7.0), ((s+1)/segs, (ri+1)/7.0), (s/segs, (ri+1)/7.0)]):
                l[uv].uv = c
    m = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_stem); obj.data.materials.append(mat_fruit)
    return obj

# 8 Primary Branches + 16 Forked Secondary Twigs + Crystalline Blossom Tips (1.45x larger tree!)
for b_idx in range(8):
    ang = (b_idx / 8.0) * math.tau + 0.15
    z_start = 2.05 + (b_idx % 4) * 0.62
    reach = 1.65 + (b_idx % 2) * 0.38
    z_end = z_start + 1.25 + (b_idx % 3) * 0.25
    p_start = (math.cos(ang)*0.11, math.sin(ang)*0.11, z_start)
    p_mid   = (math.cos(ang)*reach, math.sin(ang)*reach, z_end)
    objs.append(build_tapered_branch(f"Exotic_PrimaryBranch_{b_idx}", p_start, p_mid, 0.13, 0.058, mat_tree))

    for fork_s in (-1.0, 1.0):
        f_ang = ang + fork_s * 0.42
        f_reach = reach + 0.85
        f_z = z_end + 0.62 + (0.22 if fork_s > 0 else 0.0)
        p_tip = (math.cos(f_ang)*f_reach, math.sin(f_ang)*f_reach, f_z)
        objs.append(build_tapered_branch(f"Exotic_SubBranch_{b_idx}_{fork_s}", p_mid, p_tip, 0.058, 0.022, mat_tree))
        bud = build_organic_fruit(f"Exotic_TreeFruit_{b_idx}_{fork_s}", p_tip, mat_tree, mat_crys_aqua if fork_s > 0 else mat_gold_rock, random.uniform(0.95, 1.35))
        objs.append(bud)

# 3. LARGE PURPLE-VEINED GOLD ORE BOULDERS (Much bigger & richly textured!)
random.seed(2026)
boulder_coords = []
for r_idx in range(22):
    ang = (r_idx / 12.0) * math.tau + random.uniform(-0.22, 0.22)
    dist = random.uniform(2.4, 9.8)
    rx = math.cos(ang) * dist; ry = math.sin(ang) * dist
    sc = random.uniform(0.75, 1.25)
    boulder_coords.append((rx, ry))
    boulder = build_ore_boulder(f"ExoticPatchBoulder_{r_idx}", (rx, ry, 0.0), (sc * 1.25, sc * 1.05, sc * 0.90), 800 + r_idx, mat_gold_rock)
    objs.append(boulder)

# 4. 38 FACETED SAPPHIRE-CYAN EXOTIC CRYSTAL SPIRES CLUSTERING AROUND THE BOULDERS & TREE
for c_idx in range(68):
    ang = random.uniform(0.0, math.tau)
    dist = random.uniform(1.5, 11.2)
    falloff = 1.0 - (dist / 12.6)
    h = random.uniform(0.60, 1.45) * (0.60 + falloff * 0.65)
    rad = random.uniform(0.13, 0.25) * (0.65 + falloff * 0.45)
    cx = math.cos(ang) * dist; cy = math.sin(ang) * dist
    sp = build_chiseled_crystal(f"ExoticPatchCrystal_{c_idx}", (cx, cy, 0.0), (random.uniform(-22, 22), random.uniform(-22, 22), random.uniform(0, 360)), rad, h, crys_mats[c_idx % 3])
    objs.append(sp)

# 5. BLACK & GOLD SURFACE ROOT VEINS CONNECTING CENTRAL TREE TO ORE CHUNKS
mat_root_vein = make_tex_mat("Exotic_BlackGoldRootVein", tree_alb, tree_nrm, 0.55, 0.42, (0.0, 0.0, 0.0, 1.0), 0.0)
nt_rv = mat_root_vein.node_tree
bsdf_rv = nt_rv.nodes.get("Principled BSDF")
tex_rv = bsdf_rv.inputs["Base Color"].links[0].from_node
mix_rv = nt_rv.nodes.new("ShaderNodeMixRGB"); mix_rv.blend_type = 'MULTIPLY'
mix_rv.inputs["Fac"].default_value = 1.0; mix_rv.inputs["Color2"].default_value = (0.42, 0.34, 0.18, 1.0)
nt_rv.links.new(tex_rv.outputs["Color"], mix_rv.inputs["Color1"])
nt_rv.links.new(mix_rv.outputs["Color"], bsdf_rv.inputs["Base Color"])

def build_ground_root_vein(name, p_start, p_end, r0, r1, seed, mat):
    random.seed(seed)
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    v0 = math.Vector((p_start[0], p_start[1], 0.04))
    v1 = math.Vector((p_end[0], p_end[1], 0.04))
    diff = v1 - v0
    perp = math.Vector((-diff.y, diff.x, 0.0)).normalized()
    segs = 6; steps = 10
    rings = []
    for st in range(steps + 1):
        t = st / float(steps)
        # Organic serpentine meander along the desert floor
        wiggle = math.sin(t * math.pi * 2.5 + seed) * 0.45 * math.sin(t * math.pi)
        center = v0.lerp(v1, t) + perp * wiggle
        rad = r0 * (1.0 - t) + r1 * t
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.tau
            # Flattened half-buried root cross-section hugging the ground
            rx = math.cos(a) * rad * 1.45
            rz = math.sin(a) * rad * 0.75
            ring.append(bm.verts.new((center.x + perp.x * rx, center.y + perp.y * rx, 0.06 + rz)))
        rings.append(ring)
    for st in range(steps):
        a0, a1 = rings[st], rings[st + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new((a0[s], a0[ns], a1[ns], a1[s]))
            for l, c in zip(f.loops, [(s/segs, st/steps*3.0), ((s+1)/segs, st/steps*3.0), ((s+1)/segs, (st+1)/steps*3.0), (s/segs, (st+1)/steps*3.0)]):
                l[uv].uv = c
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    m = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(obj); obj.data.materials.append(mat)
    return obj

# Connect central tree to boulders AND link nearby boulders to each other with black-gold root veins
for idx, (bx, by) in enumerate(boulder_coords):
    if idx % 2 == 0:
        objs.append(build_ground_root_vein(f"ExoticRootVein_Core_{idx}", (0.0, 0.0), (bx, by), 0.18, 0.08, 300 + idx, mat_root_vein))
    # Connect to nearest neighbor boulder
    best_d = 999.0; best_pt = None
    for jdx, (ox, oy) in enumerate(boulder_coords):
        if idx == jdx: continue
        d = math.hypot(bx - ox, by - oy)
        if 1.2 < d < best_d:
            best_d = d; best_pt = (ox, oy)
    if best_pt and best_d < 5.5:
        objs.append(build_ground_root_vein(f"ExoticRootVein_Link_{idx}", (bx, by), best_pt, 0.11, 0.09, 600 + idx, mat_root_vein))

# 6. NATURAL DESERT FILL: SMALL COBBLES, DRIED SCRUB TWIGS & TINY CRYSTAL SHARDS
mat_cobble = bpy.data.materials.new("Exotic_DesertCobble"); mat_cobble.use_nodes = True
mat_cobble.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.28, 0.22, 0.17, 1.0)
mat_cobble.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.90

mat_scrub = bpy.data.materials.new("Exotic_DryScrub"); mat_scrub.use_nodes = True
mat_scrub.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.24, 0.21, 0.14, 1.0)
mat_scrub.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95

random.seed(4099)
# 38 Small Weathered Desert Rocks & Pebbles scattered across the patch
# 28 Medium & Large Weathered Desert Sandstone / Basalt Rocks filling out the field
mat_sandstone = make_tex_mat("Exotic_DesertSandstone", gold_alb, gold_nrm, 0.05, 0.92, (0,0,0,1), 0.0)
nt_ss = mat_sandstone.node_tree; bsdf_ss = nt_ss.nodes.get("Principled BSDF")
tex_ss = bsdf_ss.inputs["Base Color"].links[0].from_node
mix_ss = nt_ss.nodes.new("ShaderNodeMixRGB"); mix_ss.blend_type = 'MULTIPLY'
mix_ss.inputs["Fac"].default_value = 1.0; mix_ss.inputs["Color2"].default_value = (0.58, 0.44, 0.30, 1.0)
nt_ss.links.new(tex_ss.outputs["Color"], mix_ss.inputs["Color1"])
nt_ss.links.new(mix_ss.outputs["Color"], bsdf_ss.inputs["Base Color"])

for r_fill in range(28):
    ang = random.uniform(0.0, math.tau)
    dist = random.uniform(1.2, 11.4)
    rx = math.cos(ang) * dist; ry = math.sin(ang) * dist
    sc = random.uniform(0.45, 0.92)
    rmat = mat_sandstone if (r_fill % 2 == 0) else mat_cobble
    objs.append(build_ore_boulder(f"ExoticPatchBoulder_Desert_{r_fill}", (rx, ry, 0.0), (sc * 1.25, sc * 0.95, sc * 0.65), 1800 + r_fill, rmat))

for p_idx in range(38):
    ang = random.uniform(0.0, math.tau)
    dist = random.uniform(0.8, 11.5)
    px = math.cos(ang) * dist; py = math.sin(ang) * dist
    sc = random.uniform(0.18, 0.44)
    cob = build_ore_boulder(f"ExoticPatchBoulder_Small_{p_idx}", (px, py, 0.0), (sc * 1.2, sc * 0.9, sc * 0.55), 1200 + p_idx, mat_cobble)
    objs.append(cob)

# 18 Dried Desert Scrub Clusters
for s_idx in range(18):
    ang = random.uniform(0.0, math.tau)
    dist = random.uniform(2.2, 11.8)
    sx = math.cos(ang) * dist; sy = math.sin(ang) * dist
    for twig in range(4):
        ta = ang + twig * 1.4
        tx = sx + math.cos(ta) * 0.18; ty = sy + math.sin(ta) * 0.18
        objs.append(build_tapered_branch(f"ExoticPatchCrystal_Scrub_{s_idx}_{twig}", (sx, sy, 0.0), (tx, ty, random.uniform(0.22, 0.42)), 0.025, 0.008, mat_scrub))

# 20 Tiny Crystal Shards around pebbles & roots
for sh_idx in range(20):
    ang = random.uniform(0.0, math.tau)
    dist = random.uniform(1.0, 10.5)
    cx = math.cos(ang) * dist; cy = math.sin(ang) * dist
    objs.append(build_chiseled_crystal(f"ExoticPatchCrystal_Shard_{sh_idx}", (cx, cy, 0.0), (random.uniform(-32, 32), random.uniform(-32, 32), random.uniform(0, 360)), random.uniform(0.05, 0.09), random.uniform(0.24, 0.48), mat_crys))

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(res_dir, "exotic_earth_node.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Sexy Faceted Crystals, Purple-Veined Gold Boulders & Ground Mineral Patch exported!")