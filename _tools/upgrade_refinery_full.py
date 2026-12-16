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

W = 1024
h_wall = [0.5] * (W * W); c_wall = [0.0] * (W * W * 4); r_wall = [0.0] * (W * W * 4)
h_arm  = [0.5] * (W * W); c_arm  = [0.0] * (W * W * 4)

for y in range(W):
    for x in range(W):
        idx = (y * W + x) * 4
        n1 = (((x * 1664525 + y * 1013904223) >> 16) & 255) / 255.0
        n2 = math.sin(x * 0.045) * math.cos(y * 0.045) * 0.5 + 0.5
        grit = n1 * 0.10 + n2 * 0.08 + math.sin(x * 0.18 + n2 * 2.5) * 0.06
        rib = math.sin((x / 16.0) * math.tau) * 0.22
        gx = x % 256; gy = y % 256
        deep_seam = 1.0 if (gx < 6 or gy < 6) else 0.0
        bevel_lip = 1.0 if ((6 <= gx < 12) or (6 <= gy < 12) or (gx >= 250) or (gy >= 250)) else 0.0
        rivet = 1.0 if ((gx in (22, 234)) and (gy % 48 in (22, 23, 24))) else 0.0
        in_vent = (64 < gx < 192) and (64 < gy < 160)
        louver = (math.sin((gy / 12.0) * math.tau) * 0.30) if in_vent else 0.0
        h_wall[y * W + x] = 0.52 + rib + louver - deep_seam * 0.55 + bevel_lip * 0.22 + rivet * 0.35 + grit
        base = max(0.08, min(0.95, 0.48 + rib * 0.35 + louver * 0.45 - deep_seam * 0.38 + bevel_lip * 0.16 + rivet * 0.20 + grit * 0.4))
        c_wall[idx], c_wall[idx+1], c_wall[idx+2], c_wall[idx+3] = base * 0.88 + deep_seam * 0.06, base * 0.94 + deep_seam * 0.04, base * 1.05, 1.0
        rv = max(0.22, min(0.92, 0.42 + deep_seam * 0.45 - bevel_lip * 0.15 + n1 * 0.18))
        r_wall[idx], r_wall[idx+1], r_wall[idx+2], r_wall[idx+3] = rv, rv, rv, 1.0
        aseam = 1.0 if (gx < 5 or gy < 5) else 0.0
        abev  = 1.0 if ((5 <= gx < 10) or (5 <= gy < 10)) else 0.0
        ariv  = 1.0 if ((gx in (18, 238)) and (gy in (18, 128, 238))) else 0.0
        h_arm[y * W + x] = 0.5 - aseam * 0.50 + abev * 0.22 + ariv * 0.32 + grit * 0.7
        ash = max(0.12, min(0.96, 0.78 - aseam * 0.42 + abev * 0.18 + ariv * 0.22 + grit * 0.35))
        c_arm[idx], c_arm[idx+1], c_arm[idx+2], c_arm[idx+3] = ash, ash, ash, 1.0
def make_nrm(hmap, strength=6.5):
    out = [0.0] * (W * W * 4)
    for y in range(W):
        for x in range(W):
            l = hmap[y * W + ((x - 1) % W)]; r = hmap[y * W + ((x + 1) % W)]
            u = hmap[((y - 1) % W) * W + x]; d = hmap[((y + 1) % W) * W + x]
            dx, dy, dz = (l - r) * strength, (u - d) * strength, 1.0
            inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz)
            i = (y * W + x) * 4
            out[i], out[i+1], out[i+2], out[i+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0
    return out

fac_alb = save_img("refinery_wall_albedo", W, W, c_wall, False)
fac_nrm = save_img("refinery_wall_normal", W, W, make_nrm(h_wall, 6.8), True)
fac_rgh = save_img("refinery_wall_roughness", W, W, r_wall, True)
arm_alb = save_img("scifi_armor_albedo", W, W, c_arm, False)
arm_nrm = save_img("scifi_armor_normal", W, W, make_nrm(h_arm, 5.8), True)

def make_pbr_mat(name, alb_path, nrm_path, tint=(1,1,1,1), met=0.68, rough=0.36, rgh_path=None, emit=(0,0,0,1), emit_str=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met
    if rgh_path:
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = bpy.data.images.load(rgh_path); tr.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_str
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb_path)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm_path); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.6
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.035, uv_s=0.22):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_wall  = make_pbr_mat("Ref_IndustrialWall", fac_alb, fac_nrm, (0.42, 0.48, 0.56, 1.0), 0.72, 0.40, fac_rgh)
mat_blue  = make_pbr_mat("Ref_ProjectBlue", arm_alb, arm_nrm, (0.06, 0.22, 0.62, 1.0), 0.68, 0.32)
mat_dark  = make_pbr_mat("Ref_DarkSteel", fac_alb, fac_nrm, (0.16, 0.19, 0.24, 1.0), 0.85, 0.34, fac_rgh)
mat_steel = make_pbr_mat("Ref_ChromePipe", arm_alb, arm_nrm, (0.55, 0.62, 0.70, 1.0), 0.92, 0.24)
mat_gold  = make_pbr_mat("Ref_HazardTrim", arm_alb, arm_nrm, (0.85, 0.54, 0.08, 1.0), 0.55, 0.36)
mat_glow  = make_pbr_mat("Ref_PlasmaGlow", arm_alb, arm_nrm, (0.12, 0.78, 1.0, 1.0), 0.2, 0.1, None, (0.14, 0.76, 1.0, 1.0), 2.4)
mat_ore   = make_pbr_mat("Ref_DumpedOre", arm_alb, arm_nrm, (0.18, 0.75, 1.0, 1.0), 0.45, 0.22, None, (0.20, 0.68, 1.0, 1.0), 1.8)
robjs = []
S = 1.5; pit_y = -1.75 * S; hex_r = 1.78 * S; outer_hex_r = 2.18 * S

bm_pad = bmesh.new(); uv_p = bm_pad.loops.layers.uv.verify()
rect_pts = [(-3.6 * S, -3.75 * S), (3.6 * S, -3.75 * S), (3.6 * S, 4.45 * S), (-3.6 * S, 4.45 * S)]
hex_pts = [(math.cos(math.radians(k * 60.0)) * outer_hex_r, pit_y + math.sin(math.radians(k * 60.0)) * outer_hex_r) for k in range(6)]
deck_top_r = [bm_pad.verts.new((px, py, 0.20)) for px, py in rect_pts]
deck_bot_r = [bm_pad.verts.new((px, py, 0.00)) for px, py in rect_pts]
deck_top_h = [bm_pad.verts.new((px, py, 0.20)) for px, py in hex_pts]
for i in range(4):
    ni = (i + 1) % 4
    bm_pad.faces.new((deck_bot_r[i], deck_bot_r[ni], deck_top_r[ni], deck_top_r[i]))
for fv in [
    (deck_top_r[0], deck_top_r[1], deck_top_h[5], deck_top_h[4]), (deck_top_r[1], deck_top_h[0], deck_top_h[5]),
    (deck_top_r[1], deck_top_r[2], deck_top_h[1], deck_top_h[0]), (deck_top_r[2], deck_top_r[3], deck_top_h[2], deck_top_h[1]),
    (deck_top_r[3], deck_top_h[3], deck_top_h[2]), (deck_top_r[3], deck_top_r[0], deck_top_h[4], deck_top_h[3]),
]:
    f = bm_pad.faces.new(fv)
    for l in f.loops: l[uv_p].uv = (l.vert.co.x * 0.14 + 0.5, l.vert.co.y * 0.14 + 0.5)
pad_m = bpy.data.meshes.new("Refinery_DeckMesh"); bm_pad.to_mesh(pad_m); bm_pad.free()
pad = bpy.data.objects.new("Refinery_Pad", pad_m); bpy.context.collection.objects.link(pad); pad.data.materials.append(mat_dark); robjs.append(pad)

bm_pit = bmesh.new(); uv_pit = bm_pit.loops.layers.uv.verify()
v_rim_out = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*outer_hex_r, pit_y + math.sin(math.radians(k*60.0))*outer_hex_r, 0.32)) for k in range(6)]
v_rim_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*hex_r, pit_y + math.sin(math.radians(k*60.0))*hex_r, 0.32)) for k in range(6)]
v_bot_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*(hex_r*0.78), pit_y + math.sin(math.radians(k*60.0))*(hex_r*0.78), -2.10)) for k in range(6)]
for k in range(6):
    nk = (k + 1) % 6
    fc = bm_pit.faces.new((v_rim_out[k], v_rim_out[nk], v_rim_in[nk], v_rim_in[k])); fc.material_index = 0
    fw = bm_pit.faces.new((v_rim_in[k], v_rim_in[nk], v_bot_in[nk], v_bot_in[k])); fw.material_index = 1
    for l in fw.loops: l[uv_pit].uv = (l.vert.co.x * 0.25, l.vert.co.z * 0.45)
f_bot = bm_pit.faces.new(v_bot_in); f_bot.material_index = 2
pit_m = bpy.data.meshes.new("Refinery_3DPitMesh"); bm_pit.to_mesh(pit_m); bm_pit.free()
pit_obj = bpy.data.objects.new("Refinery_3DHexPit", pit_m); bpy.context.collection.objects.link(pit_obj)
pit_obj.data.materials.append(mat_gold); pit_obj.data.materials.append(mat_dark); pit_obj.data.materials.append(mat_glow); robjs.append(pit_obj)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.55, location=(0, pit_y, -1.75))
pit_ore = bpy.context.active_object; pit_ore.name = "Pit_OrePile"; pit_ore.scale = (1.15, 1.15, 0.95); bpy.ops.object.transform_apply(scale=True)
pit_ore.data.materials.append(mat_ore); robjs.append(pit_ore)

for side, sign in [("L", -1.0), ("R", 1.0)]:
    hinge_x = sign * hex_r
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(hinge_x, pit_y, 0.36))
    hinge = bpy.context.active_object; hinge.name = f"HexDoor_{side}"; robjs.append(hinge)
    bm_d = bmesh.new(); uv_d = bm_d.loops.layers.uv.verify()
    ang_top = math.radians(60.0) if sign > 0 else math.radians(120.0)
    ang_bot = math.radians(-60.0) if sign > 0 else math.radians(-120.0)
    pts_2d = [(0.0, 0.0), (math.cos(ang_top)*hex_r - hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_bot)*hex_r), (math.cos(ang_bot)*hex_r - hinge_x, math.sin(ang_bot)*hex_r)]
    bot_v = [bm_d.verts.new((px, py, -0.05)) for px, py in pts_2d]; top_v = [bm_d.verts.new((px, py, 0.05)) for px, py in pts_2d]
    bm_d.faces.new(bot_v[::-1]); ft = bm_d.faces.new(top_v)
    for l in ft.loops: l[uv_d].uv = (l.vert.co.x * 0.16 + 0.5, l.vert.co.y * 0.16 + 0.5)
    for i in range(len(pts_2d)):
        ni = (i + 1) % len(pts_2d); bm_d.faces.new((bot_v[i], bot_v[ni], top_v[ni], top_v[i]))
    dm = bpy.data.meshes.new(f"HexDoorMesh_{side}"); bm_d.to_mesh(dm); bm_d.free()
    leaf = bpy.data.objects.new(f"HexDoorLeaf_{side}", dm); bpy.context.collection.objects.link(leaf)
    leaf.data.materials.append(mat_blue); leaf.parent = hinge; robjs.append(leaf)

    gx = sign * 2.35 * S
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, pit_y, 1.45 * S))
    gp = bpy.context.active_object; gp.name = f"Refinery_GantryPillar_{side}"; gp.scale = (0.48, 0.54, 2.8 * S); bpy.ops.object.transform_apply(scale=True)
    finish_part(gp, 0.025); gp.data.materials.append(mat_dark); robjs.append(gp)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sign * 1.55 * S, pit_y, 2.75 * S))
    ga = bpy.context.active_object; ga.name = f"Refinery_GantryArm_{side}"; ga.scale = (1.75 * S, 0.40, 0.38); bpy.ops.object.transform_apply(scale=True)
    finish_part(ga, 0.02); ga.data.materials.append(mat_gold); robjs.append(ga)
    tip_x = sign * 0.85 * S
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.26, depth=0.65, location=(tip_x, pit_y, 2.48 * S))
    lpod = bpy.context.active_object; lpod.name = f"Refinery_LaserPod_{side}"; lpod.data.materials.append(mat_blue); robjs.append(lpod)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.18, location=(tip_x, pit_y, 2.18 * S))
    llens = bpy.context.active_object; llens.name = f"Refinery_LaserLens_{side}"; llens.data.materials.append(mat_glow); robjs.append(llens)
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(tip_x, pit_y, 2.15 * S))
    lsock = bpy.context.active_object; lsock.name = f"Socket_RefLaser_{side}"; robjs.append(lsock)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.65 * S, 1.45 * S))
hall = bpy.context.active_object; hall.name = "Refinery_MainHall"; hall.scale = (5.0 * S, 3.6 * S, 2.7 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(hall, 0.05); hall.data.materials.append(mat_wall); robjs.append(hall)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.65 * S, 2.94 * S))
roof = bpy.context.active_object; roof.name = "Refinery_ArmorRoof"; roof.scale = (5.35 * S, 3.95 * S, 0.34 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(roof, 0.04); roof.data.materials.append(mat_blue); robjs.append(roof)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.95 * S, 0.45 * S, 3.45 * S))
bridge = bpy.context.active_object; bridge.name = "Refinery_ControlBridge"; bridge.scale = (2.4 * S, 1.5 * S, 0.85 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(bridge, 0.03); bridge.data.materials.append(mat_dark); robjs.append(bridge)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.95 * S, -0.32 * S, 3.48 * S))
b_win = bpy.context.active_object; b_win.name = "Refinery_BridgeWindow"; b_win.scale = (1.95 * S, 0.14, 0.34 * S); bpy.ops.object.transform_apply(scale=True)
b_win.data.materials.append(mat_glow); robjs.append(b_win)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.22 * S, 1.05 * S))
hood = bpy.context.active_object; hood.name = "Refinery_IntakeTunnel"; hood.scale = (3.2 * S, 1.45 * S, 1.85 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(hood, 0.04); hood.data.materials.append(mat_dark); robjs.append(hood)

for idx_c, cy in enumerate([0.45 * S, 1.65 * S, 2.85 * S]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.44 * S, depth=2.45 * S, location=(-2.95 * S, cy, 1.32 * S))
    tank = bpy.context.active_object; tank.name = f"Refinery_PlasmaTank_{idx_c}"; tank.data.materials.append(mat_glow); robjs.append(tank)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.14 * S, depth=1.45 * S, location=(-2.35 * S, cy, 2.62 * S), rotation=(0, math.radians(90), 0))
    pipe = bpy.context.active_object; pipe.name = f"Refinery_CryoPipe_{idx_c}"; pipe.data.materials.append(mat_steel); robjs.append(pipe)

for f_idx in range(7):
    fy = (0.25 + f_idx * 0.46) * S
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.75 * S, fy, 1.55 * S))
    fin = bpy.context.active_object; fin.name = f"Refinery_HeatFin_{f_idx}"; fin.scale = (0.48 * S, 0.12 * S, 2.35 * S); bpy.ops.object.transform_apply(scale=True)
    fin.data.materials.append(mat_dark if f_idx % 2 == 0 else mat_blue); robjs.append(fin)

dish_base = (-1.65 * S, 2.45 * S, 3.08 * S)
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(dish_base[0], dish_base[1], dish_base[2] + 0.42 * S))
dish_pivot = bpy.context.active_object; dish_pivot.name = "Refinery_RadarDish"; robjs.append(dish_pivot)

bm_dish = bmesh.new()
for ri in range(5):
    t0 = ri / 5.0; t1 = (ri + 1) / 5.0
    r0 = t0 * 1.05 * S; r1 = t1 * 1.05 * S; z0 = t0*t0*0.38*S; z1 = t1*t1*0.38*S
    for s in range(24):
        a0 = (s/24.0)*math.tau; a1 = ((s+1)/24.0)*math.tau
        v0 = bm_dish.verts.new((math.cos(a0)*r0, math.sin(a0)*r0, z0)); v1 = bm_dish.verts.new((math.cos(a0)*r1, math.sin(a0)*r1, z1))
        v2 = bm_dish.verts.new((math.cos(a1)*r1, math.sin(a1)*r1, z1)); v3 = bm_dish.verts.new((math.cos(a1)*r0, math.sin(a1)*r0, z0))
        bm_dish.faces.new((v0, v1, v2, v3))
dm_dish = bpy.data.meshes.new("ParabolicDishMesh"); bm_dish.to_mesh(dm_dish); bm_dish.free()
bowl = bpy.data.objects.new("Refinery_ParabolicBowl", dm_dish); bpy.context.collection.objects.link(bowl)
bowl.rotation_euler = (math.radians(48), 0, 0); bowl.location = (0, 0, 0.28 * S); bowl.data.materials.append(mat_blue); bowl.parent = dish_pivot; robjs.append(bowl)

bm_pipe = bmesh.new(); uv_pp = bm_pipe.loops.layers.uv.verify()
p_segs = 28; r_out = 0.72 * S; r_in = 0.56 * S; z_bot = 2.85 * S; z_top = 7.25 * S; cx_p = 1.35 * S; cy_p = 2.05 * S
v_bo = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_bot)) for s in range(p_segs)]
v_to = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_top)) for s in range(p_segs)]
v_ti = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_top)) for s in range(p_segs)]
v_bi = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_bot + 0.6)) for s in range(p_segs)]
for s in range(p_segs):
    ns = (s + 1) % p_segs
    fo = bm_pipe.faces.new((v_bo[s], v_bo[ns], v_to[ns], v_to[s])); fo.material_index = 0
    for l in fo.loops: l[uv_pp].uv = (s / float(p_segs) * 2.0, l.vert.co.z * 0.25)
    bm_pipe.faces.new((v_to[s], v_to[ns], v_ti[ns], v_ti[s])).material_index = 1
    bm_pipe.faces.new((v_ti[s], v_ti[ns], v_bi[ns], v_bi[s])).material_index = 1
pipe_m = bpy.data.meshes.new("HollowChimneyPipeMesh"); bm_pipe.to_mesh(pipe_m); bm_pipe.free()
chimney = bpy.data.objects.new("Refinery_LargeChimney", pipe_m); bpy.context.collection.objects.link(chimney)
chimney.data.materials.append(mat_wall); chimney.data.materials.append(mat_dark); robjs.append(chimney)

for sname, sloc in [("Socket_Chimney", (cx_p, cy_p, 6.85 * S)), ("Socket_Dock", (0, -3.55 * S, 0.20)), ("Socket_Approach", (0, -7.2 * S, 0.20))]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc)
    so = bpy.context.active_object; so.name = sname; robjs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in robjs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "exotic_refinery.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: 1.5x Deep-Detail Refinery exported!")