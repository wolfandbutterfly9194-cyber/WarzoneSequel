import bpy, bmesh, math, os

bpy.ops.wm.read_factory_settings(use_empty=True)
tex_dir = os.path.abspath("assets/textures")
bld_dir = os.path.abspath("assets/models/buildings")
os.makedirs(bld_dir, exist_ok=True)
arm_alb = os.path.join(tex_dir, "scifi_armor_albedo.png")
arm_nrm = os.path.join(tex_dir, "scifi_armor_normal.png")
fac_alb = os.path.join(tex_dir, "refinery_wall_albedo.png")
fac_nrm = os.path.join(tex_dir, "refinery_wall_normal.png")

def make_pbr_mat(name, alb_path, nrm_path, tint=(1,1,1,1), met=0.62, rough=0.32, emit=(0,0,0,1), emit_str=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_str
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb_path)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm_path); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.35
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.03, uv_s=0.35):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_wall  = make_pbr_mat("Ref_IndustrialWall", fac_alb, fac_nrm, (0.34, 0.40, 0.48, 1.0), 0.62, 0.36)
mat_blue  = make_pbr_mat("Ref_ProjectBlue", arm_alb, arm_nrm, (0.14, 0.42, 0.88, 1.0), 0.65, 0.30)
mat_dark  = make_pbr_mat("Ref_DarkSteel", arm_alb, arm_nrm, (0.14, 0.17, 0.21, 1.0), 0.85, 0.28)
mat_steel = make_pbr_mat("Ref_ChromePipe", arm_alb, arm_nrm, (0.62, 0.68, 0.75, 1.0), 0.92, 0.22)
mat_gold  = make_pbr_mat("Ref_HazardTrim", arm_alb, arm_nrm, (0.95, 0.68, 0.12, 1.0), 0.50, 0.34)
mat_glow  = make_pbr_mat("Ref_PlasmaGlow", arm_alb, arm_nrm, (0.16, 0.88, 1.0, 1.0), 0.2, 0.1, (0.18, 0.86, 1.0, 1.0), 4.2)
mat_amber = make_pbr_mat("Ref_BeaconAmber", arm_alb, arm_nrm, (1.0, 0.55, 0.10, 1.0), 0.2, 0.1, (1.0, 0.52, 0.08, 1.0), 4.5)
robjs = []

S = 1.5
pit_y = -1.75 * S
hex_r = 1.78 * S
outer_hex_r = 2.18 * S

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
    (deck_top_r[0], deck_top_r[1], deck_top_h[5], deck_top_h[4]),
    (deck_top_r[1], deck_top_h[0], deck_top_h[5]),
    (deck_top_r[1], deck_top_r[2], deck_top_h[1], deck_top_h[0]),
    (deck_top_r[2], deck_top_r[3], deck_top_h[2], deck_top_h[1]),
    (deck_top_r[3], deck_top_h[3], deck_top_h[2]),
    (deck_top_r[3], deck_top_r[0], deck_top_h[4], deck_top_h[3]),
]:
    f = bm_pad.faces.new(fv)
    for l in f.loops: l[uv_p].uv = (l.vert.co.x * 0.16 + 0.5, l.vert.co.y * 0.16 + 0.5)
pad_m = bpy.data.meshes.new("Refinery_DeckMesh"); bm_pad.to_mesh(pad_m); bm_pad.free()
pad = bpy.data.objects.new("Refinery_Pad", pad_m); bpy.context.collection.objects.link(pad)
pad.data.materials.append(mat_dark); robjs.append(pad)

bm_pit = bmesh.new(); uv_pit = bm_pit.loops.layers.uv.verify()
v_rim_out = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*outer_hex_r, pit_y + math.sin(math.radians(k*60.0))*outer_hex_r, 0.30)) for k in range(6)]
v_rim_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*hex_r, pit_y + math.sin(math.radians(k*60.0))*hex_r, 0.30)) for k in range(6)]
v_bot_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*(hex_r*0.76), pit_y + math.sin(math.radians(k*60.0))*(hex_r*0.76), -1.45)) for k in range(6)]
for k in range(6):
    nk = (k + 1) % 6
    fc = bm_pit.faces.new((v_rim_out[k], v_rim_out[nk], v_rim_in[nk], v_rim_in[k])); fc.material_index = 0
    fw = bm_pit.faces.new((v_rim_in[k], v_rim_in[nk], v_bot_in[nk], v_bot_in[k])); fw.material_index = 1
    for l in fw.loops: l[uv_pit].uv = (l.vert.co.x * 0.3, l.vert.co.z * 0.5)
f_bot = bm_pit.faces.new(v_bot_in); f_bot.material_index = 2
pit_m = bpy.data.meshes.new("Refinery_3DPitMesh"); bm_pit.to_mesh(pit_m); bm_pit.free()
pit_obj = bpy.data.objects.new("Refinery_3DHexPit", pit_m); bpy.context.collection.objects.link(pit_obj)
pit_obj.data.materials.append(mat_gold); pit_obj.data.materials.append(mat_dark); pit_obj.data.materials.append(mat_glow)
robjs.append(pit_obj)

for side, sign in [("L", -1.0), ("R", 1.0)]:
    hinge_x = sign * hex_r
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(hinge_x, pit_y, 0.34))
    hinge = bpy.context.active_object; hinge.name = f"HexDoor_{side}"; robjs.append(hinge)
    bm_d = bmesh.new(); uv_d = bm_d.loops.layers.uv.verify()
    ang_top = math.radians(60.0) if sign > 0 else math.radians(120.0)
    ang_bot = math.radians(-60.0) if sign > 0 else math.radians(-120.0)
    pts_2d = [(0.0, 0.0), (math.cos(ang_top)*hex_r - hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_bot)*hex_r), (math.cos(ang_bot)*hex_r - hinge_x, math.sin(ang_bot)*hex_r)]
    bot_v = [bm_d.verts.new((px, py, -0.05)) for px, py in pts_2d]
    top_v = [bm_d.verts.new((px, py,  0.05)) for px, py in pts_2d]
    bm_d.faces.new(bot_v[::-1]); ft = bm_d.faces.new(top_v)
    for l in ft.loops: l[uv_d].uv = (l.vert.co.x * 0.2 + 0.5, l.vert.co.y * 0.2 + 0.5)
    for i in range(len(pts_2d)):
        ni = (i + 1) % len(pts_2d)
        bm_d.faces.new((bot_v[i], bot_v[ni], top_v[ni], top_v[i]))
    dm = bpy.data.meshes.new(f"HexDoorMesh_{side}"); bm_d.to_mesh(dm); bm_d.free()
    leaf = bpy.data.objects.new(f"HexDoorLeaf_{side}", dm)
    bpy.context.collection.objects.link(leaf); leaf.data.materials.append(mat_blue); leaf.parent = hinge; robjs.append(leaf)
for cname, cloc, csc in [
    ("Curb_L", (-3.52 * S, 0.35 * S, 0.26), (0.16, 8.1 * S, 0.14)),
    ("Curb_R", ( 3.52 * S, 0.35 * S, 0.26), (0.16, 8.1 * S, 0.14)),
    ("Curb_B", (0.0,       4.37 * S, 0.26), (7.1 * S, 0.16, 0.14)),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=cloc)
    cb = bpy.context.active_object; cb.name = f"Refinery_{cname}"; cb.scale = csc; bpy.ops.object.transform_apply(scale=True)
    finish_part(cb, 0.02); cb.data.materials.append(mat_gold); robjs.append(cb)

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

for bx in (-2.0 * S, 2.0 * S):
    for by, rot_x in [(0.05 * S, 12), (3.25 * S, -12)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, 1.25 * S))
        but = bpy.context.active_object; but.name = f"Refinery_Buttress_{bx}_{by}"; but.scale = (0.52 * S, 0.65 * S, 2.4 * S); but.rotation_euler = (math.radians(rot_x), 0, 0)
        bpy.ops.object.transform_apply(scale=True, rotation=True); finish_part(but, 0.03); but.data.materials.append(mat_blue); robjs.append(but)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.22 * S, 1.05 * S))
hood = bpy.context.active_object; hood.name = "Refinery_IntakeTunnel"; hood.scale = (3.2 * S, 1.45 * S, 1.85 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(hood, 0.04); hood.data.materials.append(mat_dark); robjs.append(hood)

for s_sign in (-1.0, 1.0):
    gx = s_sign * 2.35 * S
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, -1.75 * S, 1.35 * S))
    gp = bpy.context.active_object; gp.name = f"Refinery_GantryPillar_{s_sign}"; gp.scale = (0.42, 0.48, 2.6 * S); bpy.ops.object.transform_apply(scale=True)
    finish_part(gp, 0.02); gp.data.materials.append(mat_dark); robjs.append(gp)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s_sign * 1.65 * S, -1.75 * S, 2.65 * S))
    ga = bpy.context.active_object; ga.name = f"Refinery_GantryArm_{s_sign}"; ga.scale = (1.55 * S, 0.34, 0.34); bpy.ops.object.transform_apply(scale=True)
    finish_part(ga, 0.02); ga.data.materials.append(mat_gold); robjs.append(ga)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.22, location=(gx, -1.75 * S, 2.75 * S))
    bcn = bpy.context.active_object; bcn.name = f"Refinery_DockBeacon_{s_sign}"; bcn.data.materials.append(mat_amber); robjs.append(bcn)

for idx_c, cy in enumerate([0.45 * S, 1.65 * S, 2.85 * S]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.44 * S, depth=2.45 * S, location=(-2.95 * S, cy, 1.32 * S))
    tank = bpy.context.active_object; tank.name = f"Refinery_PlasmaTank_{idx_c}"; tank.data.materials.append(mat_glow); robjs.append(tank)
    for rz in (0.4 * S, 1.32 * S, 2.25 * S):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.51 * S, depth=0.16 * S, location=(-2.95 * S, cy, rz))
        ring = bpy.context.active_object; ring.name = f"Refinery_TankRing_{idx_c}_{rz}"; ring.data.materials.append(mat_dark); robjs.append(ring)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.14 * S, depth=1.45 * S, location=(-2.35 * S, cy, 2.62 * S), rotation=(0, math.radians(90), 0))
    pipe = bpy.context.active_object; pipe.name = f"Refinery_CryoPipe_{idx_c}"; pipe.data.materials.append(mat_steel); robjs.append(pipe)

bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.18 * S, depth=3.0 * S, location=(-2.95 * S, 1.65 * S, 2.68 * S), rotation=(math.radians(90), 0, 0))
hdr_pipe = bpy.context.active_object; hdr_pipe.name = "Refinery_CryoHeader"; hdr_pipe.data.materials.append(mat_gold); robjs.append(hdr_pipe)

for f_idx in range(7):
    fy = (0.25 + f_idx * 0.46) * S
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.75 * S, fy, 1.55 * S))
    fin = bpy.context.active_object; fin.name = f"Refinery_HeatFin_{f_idx}"; fin.scale = (0.48 * S, 0.12 * S, 2.35 * S); bpy.ops.object.transform_apply(scale=True)
    fin.data.materials.append(mat_dark if f_idx % 2 == 0 else mat_blue); robjs.append(fin)
for cap_x in (-0.35 * S, 0.35 * S):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cap_x, 2.55 * S, 3.32 * S))
    cap = bpy.context.active_object; cap.name = f"Refinery_RooftopCapacitor_{cap_x}"; cap.scale = (0.55 * S, 1.25 * S, 0.52 * S); bpy.ops.object.transform_apply(scale=True)
    finish_part(cap, 0.02); cap.data.materials.append(mat_steel); robjs.append(cap)

dish_base = (-1.65 * S, 2.45 * S, 3.08 * S)
bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.34 * S, depth=0.28 * S, location=(dish_base[0], dish_base[1], dish_base[2] + 0.14 * S))
ped = bpy.context.active_object; ped.name = "Refinery_DishPedestal"; ped.data.materials.append(mat_dark); robjs.append(ped)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(dish_base[0], dish_base[1], dish_base[2] + 0.42 * S))
dish_pivot = bpy.context.active_object; dish_pivot.name = "Refinery_RadarDish"; robjs.append(dish_pivot)

bm_dish = bmesh.new(); uv_ds = bm_dish.loops.layers.uv.verify()
d_segs = 24; d_rings = 5; d_rad = 1.05 * S; d_thick = 0.055
front_rings = []; back_rings = []
for ri in range(d_rings + 1):
    t = ri / float(d_rings); r_cur = t * d_rad; z_cur = (t * t) * 0.38 * S
    fr = []; br = []
    for s in range(d_segs):
        a = (s / float(d_segs)) * math.tau
        fr.append(bm_dish.verts.new((math.cos(a)*r_cur, math.sin(a)*r_cur, z_cur)))
        br.append(bm_dish.verts.new((math.cos(a)*r_cur, math.sin(a)*r_cur, z_cur - d_thick)))
    front_rings.append(fr); back_rings.append(br)
for ri in range(d_rings):
    for s in range(d_segs):
        ns = (s + 1) % d_segs
        f1 = bm_dish.faces.new((front_rings[ri][s], front_rings[ri+1][s], front_rings[ri+1][ns], front_rings[ri][ns]))
        f2 = bm_dish.faces.new((back_rings[ri][s], back_rings[ri][ns], back_rings[ri+1][ns], back_rings[ri+1][s]))
        for l in f1.loops: l[uv_ds].uv = (l.vert.co.x * 0.3 + 0.5, l.vert.co.y * 0.3 + 0.5)
for s in range(d_segs):
    ns = (s + 1) % d_segs
    bm_dish.faces.new((front_rings[-1][s], back_rings[-1][s], back_rings[-1][ns], front_rings[-1][ns]))
dm_dish = bpy.data.meshes.new("ParabolicDishMesh"); bm_dish.to_mesh(dm_dish); bm_dish.free()
for p in dm_dish.polygons: p.use_smooth = True
bowl = bpy.data.objects.new("Refinery_ParabolicBowl", dm_dish); bpy.context.collection.objects.link(bowl)
bowl.rotation_euler = (math.radians(48), 0, 0); bowl.location = (0, 0, 0.28 * S)
bowl.data.materials.append(mat_blue); bowl.parent = dish_pivot; robjs.append(bowl)

bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.055 * S, depth=0.75 * S, location=(0, 0, 0.36 * S))
horn = bpy.context.active_object; horn.name = "Refinery_DishFeedHorn"; horn.data.materials.append(mat_dark); horn.parent = bowl; robjs.append(horn)
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.10 * S, location=(0, 0, 0.76 * S))
tip = bpy.context.active_object; tip.name = "Refinery_DishEmitter"; tip.data.materials.append(mat_glow); tip.parent = bowl; robjs.append(tip)

for st_i in range(3):
    sa = math.radians(st_i * 120.0 + 30.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.022 * S, depth=0.80 * S, location=(math.cos(sa)*0.45*S, math.sin(sa)*0.45*S, 0.52*S))
    strut = bpy.context.active_object; strut.name = f"Refinery_DishStrut_{st_i}"; strut.rotation_euler = (math.sin(sa)*0.68, -math.cos(sa)*0.68, 0)
    strut.data.materials.append(mat_gold); strut.parent = bowl; robjs.append(strut)

bm_pipe = bmesh.new(); uv_pp = bm_pipe.loops.layers.uv.verify()
p_segs = 28; r_out = 0.72 * S; r_in = 0.56 * S; z_bot = 2.85 * S; z_top = 7.25 * S
cx_p = 1.35 * S; cy_p = 2.05 * S
v_bo = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_bot)) for s in range(p_segs)]
v_to = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_top)) for s in range(p_segs)]
v_ti = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_top)) for s in range(p_segs)]
v_bi = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_bot + 0.6)) for s in range(p_segs)]
for s in range(p_segs):
    ns = (s + 1) % p_segs
    fo = bm_pipe.faces.new((v_bo[s], v_bo[ns], v_to[ns], v_to[s])); fo.material_index = 0
    for l in fo.loops: l[uv_pp].uv = (s / float(p_segs) * 2.0, l.vert.co.z * 0.25)
    fr = bm_pipe.faces.new((v_to[s], v_to[ns], v_ti[ns], v_ti[s])); fr.material_index = 1
    fi = bm_pipe.faces.new((v_ti[s], v_ti[ns], v_bi[ns], v_bi[s])); fi.material_index = 1
pipe_m = bpy.data.meshes.new("HollowChimneyPipeMesh"); bm_pipe.to_mesh(pipe_m); bm_pipe.free()
for p in pipe_m.polygons: p.use_smooth = True
chimney = bpy.data.objects.new("Refinery_LargeChimney", pipe_m); bpy.context.collection.objects.link(chimney)
chimney.data.materials.append(mat_wall); chimney.data.materials.append(mat_dark); robjs.append(chimney)

for cz in (3.7 * S, 5.3 * S, 6.95 * S):
    bpy.ops.mesh.primitive_torus_add(major_segments=24, minor_segments=8, major_radius=0.76 * S, minor_radius=0.085 * S, location=(cx_p, cy_p, cz))
    flange = bpy.context.active_object; flange.name = f"Refinery_PipeFlange_{cz}"; flange.data.materials.append(mat_gold if cz > 6.5 * S else mat_dark); robjs.append(flange)

for side_l, lx in [("L", cx_p - 0.22), ("R", cx_p + 0.22)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.03, depth=3.8 * S, location=(lx, cy_p - r_out - 0.14, 5.0 * S))
    rail = bpy.context.active_object; rail.name = f"Refinery_LadderRail_{side_l}"; rail.data.materials.append(mat_gold); robjs.append(rail)
for rung_i in range(12):
    rz = (3.25 + rung_i * 0.32) * S
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.022, depth=0.44, location=(cx_p, cy_p - r_out - 0.14, rz), rotation=(0, math.radians(90), 0))
    rung = bpy.context.active_object; rung.name = f"Refinery_LadderRung_{rung_i}"; rung.data.materials.append(mat_steel); robjs.append(rung)

for sname, sloc in [("Socket_Chimney", (cx_p, cy_p, 6.85 * S)), ("Socket_Dock", (0, -3.55 * S, 0.20)), ("Socket_Approach", (0, -7.2 * S, 0.20))]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc)
    so = bpy.context.active_object; so.name = sname; robjs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in robjs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "exotic_refinery.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: 1.5x Larger Detailed Blue Project Refinery exported!")