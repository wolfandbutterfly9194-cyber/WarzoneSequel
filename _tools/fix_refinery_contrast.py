import bpy, bmesh, math, os

bpy.ops.wm.read_factory_settings(use_empty=True)
tex_dir = os.path.abspath("assets/textures")
bld_dir = os.path.abspath("assets/models/buildings")
os.makedirs(tex_dir, exist_ok=True); os.makedirs(bld_dir, exist_ok=True)

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels; p = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()
    return p

def hash2(ix, iy):
    n = (ix * 374761393 + iy * 668265263) ^ (ix * 1274126177)
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 65535) / 65535.0

def fbm(x, y):
    val = 0.0; amp = 0.5; freq = 0.016
    for _ in range(4):
        fx = x * freq; fy = y * freq
        ix = int(math.floor(fx)); iy = int(math.floor(fy))
        tx = fx - ix; ty = fy - iy
        tx = tx * tx * (3.0 - 2.0 * tx); ty = ty * ty * (3.0 - 2.0 * ty)
        a = hash2(ix, iy); b = hash2(ix + 1, iy); c = hash2(ix, iy + 1); d = hash2(ix + 1, iy + 1)
        val += ((a * (1.0 - tx) + b * tx) * (1.0 - ty) + (c * (1.0 - tx) + d * tx) * ty) * amp
        freq *= 2.1; amp *= 0.5
    return val

W = 1024
h_st = [0.5]*(W*W); c_st = [0.0]*(W*W*4); c_tr = [0.0]*(W*W*4)
h_cn = [0.5]*(W*W); c_cn = [0.0]*(W*W*4)
h_gr = [0.5]*(W*W); c_gr = [0.0]*(W*W*4)
c_hz = [0.0]*(W*W*4); c_pl = [0.0]*(W*W*4)

for y in range(W):
    for x in range(W):
        idx = (y * W + x) * 4
        weath = fbm(x, y)
        streak = fbm(x * 3.5, y * 0.35)
        gx = x % 512; gy = y % 512
        dist_edge = min(gx, 512 - gx, gy, 512 - gy)
        seam = 1.0 if dist_edge < 7 else 0.0
        # Wide chipped-paint / brushed metallic edge highlight (reads clearly at RTS camera zoom!)
        chip_wear = (1.0 - min(1.0, max(0.0, (dist_edge - 7) / 22.0))) * (0.45 + weath * 0.85)
        bolt = 1.0 if (((gx - 28)**2 + (gy - 28)**2 < 36) or ((gx - 484)**2 + (gy - 28)**2 < 36) or ((gx - 28)**2 + (gy - 484)**2 < 36) or ((gx - 484)**2 + (gy - 484)**2 < 36)) else 0.0
        louver = (math.sin((gy / 18.0) * math.tau) * 0.28) if (96 < gx < 416 and 310 < gy < 450) else 0.0

        h_st[y*W+x] = 0.50 - seam * 0.55 + chip_wear * 0.20 + bolt * 0.35 + louver + (weath - 0.5) * 0.28
        # Rugged dark weathered iron with bright metallic edge scuffs & rust/dust grime
        sb = 0.28 + (weath - 0.5) * 0.22 - streak * 0.10 - seam * 0.20 + chip_wear * 0.26 + bolt * 0.18 + louver * 0.35
        sb = max(0.08, min(0.88, sb))
        c_st[idx], c_st[idx+1], c_st[idx+2], c_st[idx+3] = sb * 1.02, sb * 1.00, sb * 0.98, 1.0

        tb = max(0.22, min(0.92, 0.46 + (weath - 0.5) * 0.20 - seam * 0.18 + chip_wear * 0.24 + bolt * 0.16))
        c_tr[idx], c_tr[idx+1], c_tr[idx+2], c_tr[idx+3] = tb * 1.02, tb * 1.01, tb * 0.99, 1.0

        slot = 1.0 if ((24 < (x % 128) < 104) and ((y % 32) < 13)) else 0.0
        h_gr[y*W+x] = 0.55 - slot * 0.50 - seam * 0.40 + (weath - 0.5) * 0.20
        gb = max(0.10, min(0.75, 0.34 - slot * 0.22 - seam * 0.14 + (weath - 0.5) * 0.16))
        c_gr[idx], c_gr[idx+1], c_gr[idx+2], c_gr[idx+3] = gb, gb * 1.00, gb * 1.02, 1.0

        cseam = 1.0 if dist_edge < 4 else 0.0
        h_cn[y*W+x] = 0.50 - cseam * 0.45 + (weath - 0.5) * 0.32
        cb = max(0.26, min(0.86, 0.60 - cseam * 0.26 + (weath - 0.5) * 0.22 - streak * 0.08))
        c_cn[idx], c_cn[idx+1], c_cn[idx+2], c_cn[idx+3] = cb * 1.04, cb * 1.01, cb * 0.95, 1.0

        in_stripe = ((x + y) % 96) < 48
        dirt = 0.78 + weath * 0.35
        c_hz[idx], c_hz[idx+1], c_hz[idx+2], c_hz[idx+3] = (0.78*dirt, 0.54*dirt, 0.10*dirt, 1.0) if in_stripe else (0.16*dirt, 0.17*dirt, 0.19*dirt, 1.0)

        u_n = abs((x / float(W)) - 0.5) * 2.0
        c_pl[idx], c_pl[idx+1], c_pl[idx+2], c_pl[idx+3] = 0.10 + u_n * 0.18, 0.68 + u_n * 0.24, 0.88 + u_n * 0.12, 1.0
def to_nrm(hmap, s=4.5):
    out = [0.0]*(W*W*4)
    for y in range(W):
        for x in range(W):
            l = hmap[y*W+((x-1)%W)]; r = hmap[y*W+((x+1)%W)]
            u = hmap[((y-1)%W)*W+x]; d = hmap[((y+1)%W)*W+x]
            dx, dy, dz = (l - r) * s, (u - d) * s, 1.0
            inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz); i = (y*W+x)*4
            out[i], out[i+1], out[i+2], out[i+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0
    return out

st_alb = save_img("ref_gunmetal_albedo", W, W, c_st, False); st_nrm = save_img("ref_gunmetal_normal", W, W, to_nrm(h_st, 5.0), True)
tr_alb = save_img("ref_pewter_albedo",   W, W, c_tr, False)
gr_alb = save_img("ref_grate_albedo",    W, W, c_gr, False); gr_nrm = save_img("ref_grate_normal", W, W, to_nrm(h_gr, 5.2), True)
cn_alb = save_img("ref_concrete_albedo", W, W, c_cn, False); cn_nrm = save_img("ref_concrete_normal", W, W, to_nrm(h_cn, 3.8), True)
hz_alb = save_img("ref_hazard_albedo",   W, W, c_hz, False); pl_alb = save_img("ref_plasma_albedo", W, W, c_pl, False)

def make_mat(name, alb, nrm, met=0.45, rgh=0.44, emit_s=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rgh
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_s > 0.0:
        nt.links.new(ta.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = emit_s
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.8
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.025, uv_s=0.22):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

# Balanced Metallic (0.45-0.55) so Forward+ directional sunlight illuminates every panel & bevel clearly!
mat_gun   = make_mat("Ref_SlateSteel",   st_alb, st_nrm, 0.44, 0.56)
mat_trim  = make_mat("Ref_PewterTrim",   tr_alb, st_nrm, 0.52, 0.44)
mat_grate = make_mat("Ref_DeckGrate",    gr_alb, gr_nrm, 0.48, 0.45)
mat_conc  = make_mat("Ref_CastConcrete", cn_alb, cn_nrm, 0.04, 0.72)
mat_haz   = make_mat("Ref_SafetyHazard", hz_alb, st_nrm, 0.25, 0.48)
mat_glow  = make_mat("Ref_PlasmaFluid",  pl_alb, st_nrm, 0.08, 0.16, 1.55)
mat_ore   = make_mat("Ref_CrystalOre",   pl_alb, cn_nrm, 0.25, 0.26, 1.75)
mat_pit_well = bpy.data.materials.new(name="Ref_DeepPitWell"); mat_pit_well.use_nodes = True
pbsdf = mat_pit_well.node_tree.nodes.get("Principled BSDF")
pbsdf.inputs["Base Color"].default_value = (0.012, 0.015, 0.022, 1.0)
pbsdf.inputs["Metallic"].default_value = 0.85
pbsdf.inputs["Roughness"].default_value = 0.28
robjs = []

S = 1.5; pit_y = -2.15 * S; hex_r = 1.70 * S; haz_r = 1.96 * S; outer_hex_r = 2.26 * S
bm_pad = bmesh.new(); uv_p = bm_pad.loops.layers.uv.verify()
rect_pts = [(-3.85 * S, -4.35 * S), (6.75 * S, -4.35 * S), (6.75 * S, 5.45 * S), (-3.85 * S, 5.45 * S)]
hex_pts = [(math.cos(math.radians(k * 60.0)) * outer_hex_r, pit_y + math.sin(math.radians(k * 60.0)) * outer_hex_r) for k in range(6)]
deck_top_r = [bm_pad.verts.new((px, py, 0.22)) for px, py in rect_pts]; deck_bot_r = [bm_pad.verts.new((px, py, -0.45)) for px, py in rect_pts]; deck_top_h = [bm_pad.verts.new((px, py, 0.22)) for px, py in hex_pts]
for i in range(4):
    ni = (i + 1) % 4; bm_pad.faces.new((deck_bot_r[i], deck_bot_r[ni], deck_top_r[ni], deck_top_r[i]))
for fv in [(deck_top_r[0], deck_top_r[1], deck_top_h[5], deck_top_h[4]), (deck_top_r[1], deck_top_h[0], deck_top_h[5]), (deck_top_r[1], deck_top_r[2], deck_top_h[1], deck_top_h[0]), (deck_top_r[2], deck_top_r[3], deck_top_h[2], deck_top_h[1]), (deck_top_r[3], deck_top_h[3], deck_top_h[2]), (deck_top_r[3], deck_top_r[0], deck_top_h[4], deck_top_h[3])]:
    f = bm_pad.faces.new(fv)
    for l in f.loops: l[uv_p].uv = (l.vert.co.x * 0.14 + 0.5, l.vert.co.y * 0.14 + 0.5)
pad_m = bpy.data.meshes.new("Refinery_DeckMesh"); bm_pad.to_mesh(pad_m); bm_pad.free()
pad = bpy.data.objects.new("Refinery_Pad", pad_m); bpy.context.collection.objects.link(pad); pad.data.materials.append(mat_conc); robjs.append(pad)

# Raised beveled concrete/steel perimeter curbs & hazard lane strips around the expanded concrete pad
for cname, cloc, csc, cmat in [
    ("PadCurb_F", (1.45 * S, -4.42 * S, 0.24), (10.76 * S, 0.20 * S, 0.18), mat_trim),
    ("PadCurb_B", (1.45 * S,  5.52 * S, 0.24), (10.76 * S, 0.20 * S, 0.18), mat_trim),
    ("PadCurb_L", (-3.92 * S, 0.55 * S, 0.24), (0.20 * S, 10.08 * S, 0.18), mat_trim),
    ("PadCurb_R", (6.82 * S,  0.55 * S, 0.24), (0.20 * S, 10.08 * S, 0.18), mat_trim),
    ("LaneHaz_L", (-1.55 * S, -3.35 * S, 0.23), (0.16 * S, 1.85 * S, 0.03), mat_haz),
    ("LaneHaz_R", ( 1.55 * S, -3.35 * S, 0.23), (0.16 * S, 1.85 * S, 0.03), mat_haz),
    ("BayHaz_L",  ( 4.10 * S, -1.85 * S, 0.23), (0.16 * S, 4.20 * S, 0.03), mat_haz),
    ("BayHaz_R",  ( 6.05 * S, -1.85 * S, 0.23), (0.16 * S, 4.20 * S, 0.03), mat_haz),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=cloc)
    co = bpy.context.active_object; co.name = cname; co.scale = csc; bpy.ops.object.transform_apply(scale=True)
    finish_part(co, 0.015, 0.25); co.data.materials.append(cmat); robjs.append(co)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -4.45 * S, 0.10))
step = bpy.context.active_object; step.name = "Refinery_EntryStep"; step.scale = (2.1 * S, 0.55 * S, 0.22); bpy.ops.object.transform_apply(scale=True); finish_part(step, 0.02); step.data.materials.append(mat_trim); robjs.append(step)

bm_pit = bmesh.new(); uv_pit = bm_pit.loops.layers.uv.verify()
v_out = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*outer_hex_r, pit_y + math.sin(math.radians(k*60.0))*outer_hex_r, 0.28)) for k in range(6)]
v_haz = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*haz_r, pit_y + math.sin(math.radians(k*60.0))*haz_r, 0.29)) for k in range(6)]
v_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*hex_r, pit_y + math.sin(math.radians(k*60.0))*hex_r, 0.30)) for k in range(6)]
v_bot = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*(hex_r*0.82), pit_y + math.sin(math.radians(k*60.0))*(hex_r*0.82), -2.10)) for k in range(6)]
for k in range(6):
    nk = (k + 1) % 6
    fc = bm_pit.faces.new((v_out[k], v_out[nk], v_haz[nk], v_haz[k])); fc.material_index = 0
    for l in fc.loops: l[uv_pit].uv = (l.vert.co.x * 0.25, l.vert.co.y * 0.25)
    fh = bm_pit.faces.new((v_haz[k], v_haz[nk], v_in[nk], v_in[k])); fh.material_index = 1
    for l in fh.loops: l[uv_pit].uv = (l.vert.co.x * 0.65, l.vert.co.y * 0.65)
    fw = bm_pit.faces.new((v_in[k], v_in[nk], v_bot[nk], v_bot[k])); fw.material_index = 2
    for l in fw.loops: l[uv_pit].uv = (l.vert.co.x * 0.25, l.vert.co.z * 0.4)
f_bot = bm_pit.faces.new(v_bot); f_bot.material_index = 3
for l in f_bot.loops: l[uv_pit].uv = (l.vert.co.x * 0.45 + 0.5, l.vert.co.y * 0.45 + 0.5)
pit_m = bpy.data.meshes.new("Refinery_3DPitMesh"); bm_pit.to_mesh(pit_m); bm_pit.free()
pit_obj = bpy.data.objects.new("Refinery_3DHexPit", pit_m); bpy.context.collection.objects.link(pit_obj)
pit_obj.data.materials.append(mat_conc); pit_obj.data.materials.append(mat_haz); pit_obj.data.materials.append(mat_gun); pit_obj.data.materials.append(mat_grate); robjs.append(pit_obj)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.45, location=(0, pit_y, -1.75))
pit_ore = bpy.context.active_object; pit_ore.name = "Pit_OrePile"; pit_ore.scale = (1.12, 1.12, 0.95); bpy.ops.object.transform_apply(scale=True); pit_ore.data.materials.append(mat_ore); robjs.append(pit_ore)
for side, sign in [("L", -1.0), ("R", 1.0)]:
    hinge_x = sign * hex_r
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(hinge_x, pit_y, 0.32))
    hinge = bpy.context.active_object; hinge.name = f"HexDoor_{side}"; robjs.append(hinge)
    bm_d = bmesh.new(); uv_d = bm_d.loops.layers.uv.verify()
    ang_top = math.radians(60.0) if sign > 0 else math.radians(120.0); ang_bot = math.radians(-60.0) if sign > 0 else math.radians(-120.0)
    pts_2d = [(0.0, 0.0), (math.cos(ang_top)*hex_r - hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_bot)*hex_r), (math.cos(ang_bot)*hex_r - hinge_x, math.sin(ang_bot)*hex_r)]
    bot_v = [bm_d.verts.new((px, py, -0.05)) for px, py in pts_2d]; top_v = [bm_d.verts.new((px, py, 0.05)) for px, py in pts_2d]
    fb = bm_d.faces.new(bot_v[::-1]); ft = bm_d.faces.new(top_v)
    for f_face in (fb, ft):
        for l in f_face.loops: l[uv_d].uv = (l.vert.co.x * 0.28 + 0.5, l.vert.co.y * 0.28 + 0.5)
    for i in range(len(pts_2d)):
        ni = (i + 1) % len(pts_2d)
        fs = bm_d.faces.new((bot_v[i], bot_v[ni], top_v[ni], top_v[i]))
        for l in fs.loops: l[uv_d].uv = (l.vert.co.x * 0.28, l.vert.co.z * 0.28)
    dm = bpy.data.meshes.new(f"HexDoorMesh_{side}"); bm_d.to_mesh(dm); bm_d.free()
    leaf = bpy.data.objects.new(f"HexDoorLeaf_{side}", dm); bpy.context.collection.objects.link(leaf)
    leaf.data.materials.append(mat_conc); leaf.parent = hinge; robjs.append(leaf)

    gx = sign * 2.38 * S
    for dy in (-0.22, 0.22):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, pit_y + dy, 1.45 * S))
        leg = bpy.context.active_object; leg.name = f"Ref_GantryLeg_{side}_{dy}"; leg.scale = (0.14, 0.14, 2.85 * S); bpy.ops.object.transform_apply(scale=True); leg.data.materials.append(mat_trim); robjs.append(leg)
    for dz in (0.6 * S, 1.45 * S, 2.3 * S):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, pit_y, dz))
        brace = bpy.context.active_object; brace.name = f"Ref_GantryBrace_{side}_{dz}"; brace.scale = (0.12, 0.52, 0.12); brace.rotation_euler = (math.radians(38), 0, 0); bpy.ops.object.transform_apply(scale=True, rotation=True); brace.data.materials.append(mat_trim); robjs.append(brace)
    tip_x = sign * 0.85 * S
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.26, depth=0.62, location=(tip_x, pit_y, 2.45 * S))
    lpod = bpy.context.active_object; lpod.name = f"Ref_LaserPod_{side}"; lpod.data.materials.append(mat_trim); robjs.append(lpod)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.18, location=(tip_x, pit_y, 2.15 * S))
    llens = bpy.context.active_object; llens.name = f"Ref_LaserLens_{side}"; llens.data.materials.append(mat_glow); robjs.append(llens)
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(tip_x, pit_y, 2.12 * S))
    lsock = bpy.context.active_object; lsock.name = f"Socket_RefLaser_{side}"; robjs.append(lsock)

for bz in (2.62 * S, 2.92 * S):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, pit_y, bz))
    beam = bpy.context.active_object; beam.name = f"Ref_TrussChord_{bz}"; beam.scale = (5.0 * S, 0.44, 0.12); bpy.ops.object.transform_apply(scale=True); beam.data.materials.append(mat_trim); robjs.append(beam)
for ti in range(-5, 6):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ti * 0.42 * S, pit_y, 2.77 * S))
    diag = bpy.context.active_object; diag.name = f"Ref_TrussDiag_{ti}"; diag.scale = (0.10, 0.36, 0.48); diag.rotation_euler = (0, math.radians(42 if ti % 2 == 0 else -42), 0); bpy.ops.object.transform_apply(scale=True, rotation=True); diag.data.materials.append(mat_trim); robjs.append(diag)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.75 * S, 1.45 * S))
hall = bpy.context.active_object; hall.name = "Refinery_MainHall"; hall.scale = (5.0 * S, 3.5 * S, 2.7 * S); bpy.ops.object.transform_apply(scale=True); finish_part(hall, 0.04, 0.18); hall.data.materials.append(mat_gun); robjs.append(hall)

for xi in (-2.06 * S, 2.06 * S):
    for ang_y in (36, -36):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(xi, -0.02 * S, 1.45 * S))
        xb = bpy.context.active_object; xb.name = f"Ref_XBrace_{xi}_{ang_y}"; xb.scale = (0.13, 0.13, 2.95 * S); xb.rotation_euler = (0, math.radians(ang_y), 0); bpy.ops.object.transform_apply(scale=True, rotation=True); xb.data.materials.append(mat_trim); robjs.append(xb)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.05 * S, 1.05 * S))
hood = bpy.context.active_object; hood.name = "Refinery_IntakeTunnel"; hood.scale = (3.2 * S, 1.15 * S, 1.85 * S); bpy.ops.object.transform_apply(scale=True); finish_part(hood, 0.03, 0.22); hood.data.materials.append(mat_gun); robjs.append(hood)

for b_i, bx in enumerate([-1.12 * S, -0.38 * S, 0.38 * S, 1.12 * S]):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, -0.64 * S, 1.02 * S))
    bay = bpy.context.active_object; bay.name = f"Ref_BulkheadDoor_{b_i}"; bay.scale = (0.66 * S, 0.10, 1.55 * S); bpy.ops.object.transform_apply(scale=True); finish_part(bay, 0.015, 0.25); bay.data.materials.append(mat_trim); robjs.append(bay)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.75 * S, 2.94 * S))
roof = bpy.context.active_object; roof.name = "Refinery_ArmorRoof"; roof.scale = (5.35 * S, 3.85 * S, 0.34 * S); bpy.ops.object.transform_apply(scale=True); finish_part(roof, 0.04, 0.18); roof.data.materials.append(mat_trim); robjs.append(roof)

# Automated AI Control Node with True 3D Concave Recessed Scanner Visor Bay!
bx_c = -0.85 * S; by_c = 0.55 * S; bz_c = 3.45 * S
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx_c, by_c + 0.14, bz_c))
bridge = bpy.context.active_object; bridge.name = "Refinery_ControlBridge"; bridge.scale = (2.4 * S, 1.32 * S, 0.85 * S); bpy.ops.object.transform_apply(scale=True); finish_part(bridge, 0.03, 0.22); bridge.data.materials.append(mat_gun); robjs.append(bridge)

# Top, Bottom, Left & Right Armored Visor Cowling Flanges forming a deep concave 3D recess!
for fname, floc, fsc in [
    ("VisorTop",   (bx_c, -0.22 * S, bz_c + 0.24 * S), (2.4 * S, 0.32 * S, 0.22 * S)),
    ("VisorBot",   (bx_c, -0.22 * S, bz_c - 0.24 * S), (2.4 * S, 0.32 * S, 0.22 * S)),
    ("VisorSideL", (bx_c - 1.08 * S, -0.22 * S, bz_c), (0.24 * S, 0.32 * S, 0.32 * S)),
    ("VisorSideR", (bx_c + 1.08 * S, -0.22 * S, bz_c), (0.24 * S, 0.32 * S, 0.32 * S)),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=floc)
    vf = bpy.context.active_object; vf.name = f"Ref_{fname}"; vf.scale = fsc; bpy.ops.object.transform_apply(scale=True); finish_part(vf, 0.018, 0.25); vf.data.materials.append(mat_trim); robjs.append(vf)

# Recessed Concave Curved AI Optic Strip set deep inside the armored cowling!
bm_vis = bmesh.new(); uv_v = bm_vis.loops.layers.uv.verify()
v_segs = 20; vw = 1.92 * S; vh = 0.26 * S; v_depth = 0.12
v_bot = []; v_top = []
for si in range(v_segs + 1):
    u = si / float(v_segs)
    vx = bx_c + (u - 0.5) * vw
    # Concave inward curve (deepest in the middle!)
    vy = (-0.12 * S) + math.sin(u * math.pi) * v_depth
    v_bot.append(bm_vis.verts.new((vx, vy, bz_c - vh * 0.5)))
    v_top.append(bm_vis.verts.new((vx, vy, bz_c + vh * 0.5)))
for si in range(v_segs):
    f = bm_vis.faces.new((v_bot[si], v_bot[si+1], v_top[si+1], v_top[si]))
    u0 = si / float(v_segs); u1 = (si + 1) / float(v_segs)
    f.loops[0][uv_v].uv = (u0, 0.0); f.loops[1][uv_v].uv = (u1, 0.0); f.loops[2][uv_v].uv = (u1, 1.0); f.loops[3][uv_v].uv = (u0, 1.0)
vm = bpy.data.meshes.new("ConcaveAIScannerMesh"); bm_vis.to_mesh(vm); bm_vis.free()
for p in vm.polygons: p.use_smooth = True
b_win = bpy.data.objects.new("Refinery_BridgeWindow", vm); bpy.context.collection.objects.link(b_win); b_win.data.materials.append(mat_glow); robjs.append(b_win)

# Twin Clamshell Opening Reactor Dome + Glowing Rooftop Drone Launch Pad!
dx_c = -1.45 * S; dy_c = 2.55 * S; dz_c = 3.12 * S; drad = 1.24 * S
bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=8, major_radius=drad * 0.98, minor_radius=0.14, location=(dx_c, dy_c, dz_c + 0.08))
d_collar = bpy.context.active_object; d_collar.name = "Ref_DomeCollar"; d_collar.data.materials.append(mat_haz); robjs.append(d_collar)

# Carve true open shaft hole through Refinery_ArmorRoof and Refinery_MainHall using Boolean Difference!
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=drad * 0.87, depth=4.5, location=(dx_c, dy_c, dz_c - 1.2))
cutter = bpy.context.active_object; cutter.name = "SiloBoolCutter"
for target_obj in [hall, roof]:
    b_mod = target_obj.modifiers.new(name="SiloCut", type='BOOLEAN')
    b_mod.operation = 'DIFFERENCE'; b_mod.object = cutter
    bpy.context.view_layer.objects.active = target_obj; bpy.ops.object.modifier_apply(modifier="SiloCut")
bpy.data.objects.remove(cutter, do_unlink=True)

# True 3D Hollow Cylindrical Drone Launch Silo Tube (Dark Grate Floor + Recessed Silo Walls + Subtle Ring Light)
silo_r = drad * 0.88; silo_d = 2.65 * S
bm_s = bmesh.new(); uv_s = bm_s.loops.layers.uv.verify()
s_segs = 28; s_top = []; s_bot = []
for i in range(s_segs):
    a = (i / float(s_segs)) * math.tau
    s_top.append(bm_s.verts.new((dx_c + math.cos(a) * silo_r, dy_c + math.sin(a) * silo_r, dz_c + 0.16)))
    s_bot.append(bm_s.verts.new((dx_c + math.cos(a) * silo_r, dy_c + math.sin(a) * silo_r, dz_c + 0.16 - silo_d)))
for i in range(s_segs):
    ni = (i + 1) % s_segs
    f = bm_s.faces.new((s_top[ni], s_top[i], s_bot[i], s_bot[ni]))
    f.material_index = 0
    for l in f.loops: l[uv_s].uv = (i / float(s_segs) * 4.0, (l.vert.co.z - dz_c) * 0.5)
fb_s = bm_s.faces.new(list(reversed(s_bot))); fb_s.material_index = 1
for l in fb_s.loops: l[uv_s].uv = (l.vert.co.x * 0.5, l.vert.co.y * 0.5)
sm_tube = bpy.data.meshes.new("DroneSiloTubeMesh"); bm_s.to_mesh(sm_tube); bm_s.free()
silo_obj = bpy.data.objects.new("Ref_DomeSiloTube", sm_tube); bpy.context.collection.objects.link(silo_obj)
silo_obj.data.materials.append(mat_gun); silo_obj.data.materials.append(mat_grate); robjs.append(silo_obj)

bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=6, major_radius=silo_r * 0.96, minor_radius=0.035, location=(dx_c, dy_c, dz_c + 0.10))
s_ring = bpy.context.active_object; s_ring.name = "Ref_SiloRimLight"; s_ring.data.materials.append(mat_glow); robjs.append(s_ring)

for side, sgn in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(dx_c + sgn * drad, dy_c, dz_c + 0.18))
    dpiv = bpy.context.active_object; dpiv.name = f"Ref_DomeHinge_{side}"; robjs.append(dpiv)

    bm_h = bmesh.new(); uv_h = bm_h.loops.layers.uv.verify()
    u_steps = 16; v_steps = 12
    grid_v = []
    for iv in range(v_steps + 1):
        phi = (iv / float(v_steps)) * (math.pi * 0.5)
        row_v = []
        for iu in range(u_steps + 1):
            theta = (math.pi * 0.5 if sgn < 0 else -math.pi * 0.5) + (iu / float(u_steps)) * math.pi
            vx = math.cos(phi) * math.cos(theta) * drad - (sgn * drad)
            vy = math.cos(phi) * math.sin(theta) * drad
            vz = math.sin(phi) * drad
            row_v.append(bm_h.verts.new((vx, vy, vz)))
        grid_v.append(row_v)
    for iv in range(v_steps):
        for iu in range(u_steps):
            f = bm_h.faces.new((grid_v[iv][iu], grid_v[iv][iu+1], grid_v[iv+1][iu+1], grid_v[iv+1][iu]))
            for l in f.loops: l[uv_h].uv = (l.vert.co.x * 0.35 + 0.5, l.vert.co.z * 0.35 + 0.5)
    hm = bpy.data.meshes.new(f"DomeHalfMesh_{side}"); bm_h.to_mesh(hm); bm_h.free()
    for p in hm.polygons: p.use_smooth = True
    half_obj = bpy.data.objects.new(f"Ref_DomeHalf_{side}", hm); bpy.context.collection.objects.link(half_obj)
    half_obj.data.materials.append(mat_gun); half_obj.parent = dpiv; robjs.append(half_obj)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(dx_c, dy_c, dz_c + 0.55))
dsock = bpy.context.active_object; dsock.name = "Socket_DomeLaunch"; robjs.append(dsock)
for idx_c, cy in enumerate([0.55 * S, 1.75 * S, 2.95 * S]):
    tx = -2.95 * S
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.40 * S, depth=2.15 * S, location=(tx, cy, 1.32 * S))
    tank = bpy.context.active_object; tank.name = f"Refinery_PlasmaTank_{idx_c}"
    for p in tank.data.polygons: p.use_smooth = True
    tank.data.materials.append(mat_glow); robjs.append(tank)
    for cap_z in (0.28 * S, 2.36 * S):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.48 * S, depth=0.22 * S, location=(tx, cy, cap_z))
        cap = bpy.context.active_object; cap.name = f"Ref_TankCap_{idx_c}_{cap_z}"; cap.data.materials.append(mat_trim); robjs.append(cap)
    for rib_i in range(4):
        ra = math.radians(rib_i * 90.0 + 45.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.045 * S, depth=2.25 * S, location=(tx + math.cos(ra)*0.45*S, cy + math.sin(ra)*0.45*S, 1.32 * S))
        cage = bpy.context.active_object; cage.name = f"Ref_TankCage_{idx_c}_{rib_i}"; cage.data.materials.append(mat_trim); robjs.append(cage)
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.13 * S, depth=0.36 * S, location=(tx, cy, 2.50 * S))
    vneck = bpy.context.active_object; vneck.name = f"Ref_TankRiser_{idx_c}"; vneck.data.materials.append(mat_trim); robjs.append(vneck)
    bpy.ops.mesh.primitive_torus_add(major_segments=16, minor_segments=6, major_radius=0.17 * S, minor_radius=0.035 * S, location=(tx, cy, 2.40 * S))
    tfl = bpy.context.active_object; tfl.name = f"Ref_TankFlange_{idx_c}"; tfl.data.materials.append(mat_trim); robjs.append(tfl)
    cdata = bpy.data.curves.new(name=f"Refinery_CryoElbow_{idx_c}", type='CURVE')
    cdata.dimensions = '3D'; cdata.bevel_depth = 0.13 * S; cdata.bevel_resolution = 8
    sp = cdata.splines.new('BEZIER')
    e_pts = [(tx, cy, 2.52 * S), (tx, cy, 2.76 * S), (-2.38 * S, cy, 2.76 * S)]
    sp.bezier_points.add(len(e_pts) - 1)
    for ei, ep in enumerate(e_pts):
        bp = sp.bezier_points[ei]; bp.co = ep; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
    cobj = bpy.data.objects.new(f"Refinery_CryoElbow_{idx_c}", cdata)
    bpy.context.collection.objects.link(cobj); bpy.context.view_layer.objects.active = cobj; cobj.select_set(True)
    bpy.ops.object.convert(target='MESH'); elbow = bpy.context.active_object
    finish_part(elbow, 0.005, 0.35); elbow.data.materials.append(mat_trim); robjs.append(elbow)

bm_pipe = bmesh.new(); uv_pp = bm_pipe.loops.layers.uv.verify()
p_segs = 32; r_out = 0.72 * S; r_in = 0.56 * S; z_bot = 2.85 * S; z_top = 7.35 * S; cx_p = 1.35 * S; cy_p = 2.15 * S
v_bo = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_bot)) for s in range(p_segs)]
v_to = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_top)) for s in range(p_segs)]
v_ti = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_top)) for s in range(p_segs)]
v_bi = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_bot + 0.6)) for s in range(p_segs)]
for s in range(p_segs):
    ns = (s + 1) % p_segs
    fo = bm_pipe.faces.new((v_bo[s], v_bo[ns], v_to[ns], v_to[s])); fo.material_index = 0
    for l in fo.loops: l[uv_pp].uv = (s / float(p_segs) * 2.0, l.vert.co.z * 0.22)
    bm_pipe.faces.new((v_to[s], v_to[ns], v_ti[ns], v_ti[s])).material_index = 1
    bm_pipe.faces.new((v_ti[s], v_ti[ns], v_bi[ns], v_bi[s])).material_index = 1
pipe_m = bpy.data.meshes.new("HollowChimneyPipeMesh"); bm_pipe.to_mesh(pipe_m); bm_pipe.free()
for p in pipe_m.polygons: p.use_smooth = True
chimney = bpy.data.objects.new("Refinery_LargeChimney", pipe_m); bpy.context.collection.objects.link(chimney); chimney.data.materials.append(mat_gun); chimney.data.materials.append(mat_gun); robjs.append(chimney)

for rp_i in range(4):
    ra = math.radians(rp_i * 90.0 + 35.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.065 * S, depth=4.2 * S, location=(cx_p + math.cos(ra)*(r_out+0.10), cy_p + math.sin(ra)*(r_out+0.10), 5.05 * S))
    riser = bpy.context.active_object; riser.name = f"Ref_ChimneyRiser_{rp_i}"; riser.data.materials.append(mat_trim); robjs.append(riser)

bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.96 * S, depth=0.22 * S, location=(cx_p, cy_p, 3.14 * S))
base_collar = bpy.context.active_object; base_collar.name = "Ref_ChimneyRoofCollar"; base_collar.data.materials.append(mat_trim); robjs.append(base_collar)

for cz in (3.8 * S, 5.2 * S, 6.45 * S):
    bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=8, major_radius=0.78 * S, minor_radius=0.07 * S, location=(cx_p, cy_p, cz))
    flange = bpy.context.active_object; flange.name = f"Ref_PipeFlange_{cz}"; flange.data.materials.append(mat_trim); robjs.append(flange)

bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=6, major_radius=1.08 * S, minor_radius=0.10 * S, location=(cx_p, cy_p, 6.35 * S))
walk = bpy.context.active_object; walk.name = "Ref_ChimneyCatwalk"; walk.data.materials.append(mat_trim); robjs.append(walk)
bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=6, major_radius=1.12 * S, minor_radius=0.03 * S, location=(cx_p, cy_p, 6.85 * S))
rail_top = bpy.context.active_object; rail_top.name = "Ref_ChimneyGuardrail"; rail_top.data.materials.append(mat_trim); robjs.append(rail_top)
for st_i in range(12):
    sa = (st_i / 12.0) * math.tau
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.022, depth=0.52 * S, location=(cx_p + math.cos(sa)*1.10*S, cy_p + math.sin(sa)*1.10*S, 6.60 * S))
    post = bpy.context.active_object; post.name = f"Ref_CatwalkPost_{st_i}"; post.data.materials.append(mat_trim); robjs.append(post)

# SECONDARY RIGHT-FLANK ANNEX WING (Expanded Deep Vehicle Garage for Full Flatbed Clearance)
ax_c = 5.15 * S; ay_c = 2.75 * S
# Ref_AnnexPad removed (concrete baseplate covers entire annex without Z-fighting)

bay_cx = ax_c - 0.08 * S
for wname, wloc, wsc in [
    ("Ref_AnnexWallL",  (bay_cx - 1.08 * S, ay_c, 0.96 * S), (0.28 * S, 4.55 * S, 1.72 * S)),
    ("Ref_AnnexWallR",  (bay_cx + 1.08 * S, ay_c, 0.96 * S), (0.28 * S, 4.55 * S, 1.72 * S)),
    ("Ref_AnnexWallB",  (bay_cx, ay_c + 2.12 * S, 0.96 * S), (2.44 * S, 0.32 * S, 1.72 * S)),
    ("Ref_AnnexHeader", (bay_cx, 0.54 * S, 1.66 * S),        (1.90 * S, 0.22 * S, 0.34 * S)),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=wloc)
    wo = bpy.context.active_object; wo.name = wname; wo.scale = wsc; bpy.ops.object.transform_apply(scale=True)
    finish_part(wo, 0.025, 0.20); wo.data.materials.append(mat_gun); robjs.append(wo)

for lx_in in (bay_cx - 0.90 * S, bay_cx + 0.90 * S):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx_in, ay_c, 1.35 * S))
    gl = bpy.context.active_object; gl.name = f"Ref_BayLight_{lx_in}"; gl.scale = (0.04, 3.8 * S, 0.10); bpy.ops.object.transform_apply(scale=True)
    gl.data.materials.append(mat_glow); robjs.append(gl)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ax_c - 0.06 * S, ay_c, 1.90 * S))
aroof = bpy.context.active_object; aroof.name = "Ref_AnnexRoof"
aroof.scale = (2.68 * S, 4.82 * S, 0.26 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(aroof, 0.03, 0.20); aroof.data.materials.append(mat_trim); robjs.append(aroof)

# Sliding Cargo Bay Door (slides right to reveal true hollow interior bay!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bay_cx, 0.48 * S, 0.84 * S))
adoor = bpy.context.active_object; adoor.name = "Ref_AnnexCargoDoor"
adoor.scale = (1.92 * S, 0.10, 1.38 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(adoor, 0.018, 0.25); adoor.data.materials.append(mat_trim); robjs.append(adoor)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ax_c - 0.12 * S, -0.05 * S, 0.08))
aramp = bpy.context.active_object; aramp.name = "Ref_AnnexTruckRamp"
aramp.scale = (1.65 * S, 0.72 * S, 0.22); bpy.ops.object.transform_apply(scale=True)
finish_part(aramp, 0.015, 0.25); aramp.data.materials.append(mat_haz); robjs.append(aramp)

for cz_pipe in (1.38 * S, 1.56 * S):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.045 * S, depth=1.95 * S, location=(ax_c - 0.10 * S, 0.44 * S, cz_pipe), rotation=(0, math.radians(90), 0))
    cpipe = bpy.context.active_object; cpipe.name = f"Ref_AnnexConduit_{cz_pipe}"
    cpipe.data.materials.append(mat_trim); robjs.append(cpipe)
# Single Large Heavy Wall-to-Wall Transfer Pipe connecting MainHall (X=2.48*S) directly to AnnexWallL (X=4.02*S)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.40 * S, depth=1.65 * S, location=(3.25 * S, 1.95 * S, 1.15 * S), rotation=(0, math.radians(90), 0))
big_pipe = bpy.context.active_object; big_pipe.name = "Ref_WallTransferPipe"
for p in big_pipe.data.polygons: p.use_smooth = True
big_pipe.data.materials.append(mat_trim); robjs.append(big_pipe)

for wx in (2.52 * S, 3.25 * S, 3.98 * S):
    bpy.ops.mesh.primitive_torus_add(major_segments=24, minor_segments=8, major_radius=0.46 * S, minor_radius=0.065 * S, location=(wx, 1.95 * S, 1.15 * S), rotation=(0, math.radians(90), 0))
    wfl = bpy.context.active_object; wfl.name = f"Ref_WallPipeFlange_{wx}"
    wfl.data.materials.append(mat_gun); robjs.append(wfl)
# Twin Tall Ringed Auxiliary Exhaust Stacks on Annex Roof
aux_coords = [(ax_c + 0.15 * S, 1.45 * S), (ax_c + 0.35 * S, 2.85 * S)]
for idx_ax, (sx_a, sy_a) in enumerate(aux_coords):
    bm_ax = bmesh.new(); uv_ax = bm_ax.loops.layers.uv.verify()
    ax_segs = 24; ro_a = 0.28 * S; ri_a = 0.21 * S; zb_a = 1.98 * S; zt_a = 5.12 * S
    vbo = [bm_ax.verts.new((sx_a + math.cos(k*math.tau/ax_segs)*ro_a, sy_a + math.sin(k*math.tau/ax_segs)*ro_a, zb_a)) for k in range(ax_segs)]
    vto = [bm_ax.verts.new((sx_a + math.cos(k*math.tau/ax_segs)*ro_a, sy_a + math.sin(k*math.tau/ax_segs)*ro_a, zt_a)) for k in range(ax_segs)]
    vti = [bm_ax.verts.new((sx_a + math.cos(k*math.tau/ax_segs)*ri_a, sy_a + math.sin(k*math.tau/ax_segs)*ri_a, zt_a)) for k in range(ax_segs)]
    vbi = [bm_ax.verts.new((sx_a + math.cos(k*math.tau/ax_segs)*ri_a, sy_a + math.sin(k*math.tau/ax_segs)*ri_a, zb_a + 0.45)) for k in range(ax_segs)]
    for k in range(ax_segs):
        nk = (k + 1) % ax_segs
        fo = bm_ax.faces.new((vbo[k], vbo[nk], vto[nk], vto[k]))
        for l in fo.loops: l[uv_ax].uv = (k / float(ax_segs) * 2.0, l.vert.co.z * 0.25)
        bm_ax.faces.new((vto[k], vto[nk], vti[nk], vti[k]))
        bm_ax.faces.new((vti[k], vti[nk], vbi[nk], vbi[k]))
    ax_m = bpy.data.meshes.new(f"HollowAuxMesh_{idx_ax}"); bm_ax.to_mesh(ax_m); bm_ax.free()
    for p in ax_m.polygons: p.use_smooth = True
    astack = bpy.data.objects.new(f"Ref_AuxChimney_{idx_ax}", ax_m); bpy.context.collection.objects.link(astack)
    astack.data.materials.append(mat_gun); robjs.append(astack)

    for rz_a in (2.15 * S, 3.05 * S, 3.95 * S, 4.95 * S):
        bpy.ops.mesh.primitive_torus_add(major_segments=20, minor_segments=6, major_radius=0.31 * S, minor_radius=0.04 * S, location=(sx_a, sy_a, rz_a))
        aring = bpy.context.active_object; aring.name = f"Ref_AuxRing_{idx_ax}_{rz_a}"
        aring.data.materials.append(mat_trim); robjs.append(aring)

for sname, sloc in [
    ("Socket_Chimney", (cx_p, cy_p, 6.95 * S)),
    ("Socket_AuxChimney_0", (aux_coords[0][0], aux_coords[0][1], 5.12 * S)),
    ("Socket_AuxChimney_1", (aux_coords[1][0], aux_coords[1][1], 5.12 * S)),
    ("Socket_AnnexGarage", (ax_c - 0.12 * S, 1.45 * S, 0.22)), ("Socket_AnnexExit", (ax_c - 0.12 * S, -2.8 * S, 0.22)), ("Socket_Dock", (0, -4.15 * S, 0.22)),
    ("Socket_Approach", (0, -7.8 * S, 0.22)),
]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc)
    so = bpy.context.active_object; so.name = sname; robjs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in robjs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "exotic_refinery.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Expanded Exotic Refinery with Right Annex, Transfer Pipes & Twin Aux Stacks exported!")