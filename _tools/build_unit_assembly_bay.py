import bpy, bmesh, math, os
TAU = math.pi * 2.0

bpy.ops.wm.read_factory_settings(use_empty=True)
tex_dir = os.path.abspath("assets/textures")
bld_dir = os.path.abspath("assets/models/buildings")
os.makedirs(bld_dir, exist_ok=True)

st_alb = os.path.join(tex_dir, "ref_gunmetal_albedo.png")
st_nrm = os.path.join(tex_dir, "ref_gunmetal_normal.png")
tr_alb = os.path.join(tex_dir, "ref_pewter_albedo.png")
gr_alb = os.path.join(tex_dir, "ref_grate_albedo.png")
gr_nrm = os.path.join(tex_dir, "ref_grate_normal.png")
hz_alb = os.path.join(tex_dir, "ref_hazard_albedo.png")
pl_alb = os.path.join(tex_dir, "ref_plasma_albedo.png")
conc_alb = os.path.join(tex_dir, "ref_concrete_albedo.png")
if not os.path.exists(conc_alb):
    conc_alb = tr_alb

def make_mat(name, alb, nrm, met=0.52, rgh=0.44, emit_s=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rgh
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_s > 0.0:
        nt.links.new(ta.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = emit_s
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.4
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.03, uv_s=0.18):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_gun   = make_mat("Uab_SlateSteel",   st_alb,   st_nrm, 0.46, 0.54)
mat_trim  = make_mat("Uab_PewterTrim",   tr_alb,   st_nrm, 0.55, 0.40)
mat_conc  = make_mat("Uab_BaseConcrete", conc_alb, st_nrm, 0.12, 0.72)
mat_grate = make_mat("Uab_DeckGrate",    gr_alb,   gr_nrm, 0.48, 0.46)
mat_haz   = make_mat("Uab_SafetyHazard", hz_alb,   st_nrm, 0.25, 0.48)
mat_glow  = make_mat("Uab_CyanPlasma",   pl_alb,   st_nrm, 0.12, 0.16, 1.85)

mat_glass = bpy.data.materials.new(name="Uab_VaultGlass")
mat_glass.use_nodes = True
g_bsdf = mat_glass.node_tree.nodes.get("Principled BSDF")
g_bsdf.inputs["Base Color"].default_value = (0.55, 0.88, 1.0, 1.0)
g_bsdf.inputs["Roughness"].default_value = 0.08
g_bsdf.inputs["Metallic"].default_value = 0.10
g_bsdf.inputs["Alpha"].default_value = 0.22

objs = []

# 1. HEAVY CONCRETE BASE PLATES (Zero Z-fighting staggered layers)
for name, loc, sc, mat in [
    ("Uab_ConcreteBaseMain",  (0.0,   0.0,  0.12), (12.8, 13.8, 0.30), mat_conc),
    ("Uab_ConcreteBaseAnnex", (9.9,   0.35, 0.115),(7.0,  8.6,  0.30), mat_conc),
    ("Uab_ConcreteBaseFab",   (-11.4, -1.6, 0.115),(10.0, 15.4, 0.30), mat_conc),
    ("Uab_GratePadMain",      (0.0,   0.0,  0.24), (11.6, 12.2, 0.16), mat_grate),
    ("Uab_GratePadAnnex",     (9.9,   0.35, 0.24), (5.6,  7.0,  0.16), mat_grate),
    ("Uab_VaultFrontStrip",   (0.0,  -6.15, 0.22), (8.2,  0.65, 0.22), mat_haz),
    ("Uab_VaultRearStrip",    (0.0,   6.15, 0.22), (8.2,  0.65, 0.22), mat_haz),
    ("Uab_FabExitApron",      (-10.8,-9.25, 0.22), (5.6,  1.5,  0.22), mat_haz),
    ("Uab_AnnexFrontStrip",   (9.9,  -3.75, 0.22), (5.8,  0.60, 0.22), mat_haz),
    ("Uab_AnnexRearStrip",    (9.9,   4.45, 0.22), (5.8,  0.60, 0.22), mat_haz),
    # Central 500-Bar Glass-Roofed Nanitium Vault — SOLID SEALED WALLS ON ALL 4 SIDES (No Doors!)
    ("Uab_WallLeft",          (-4.25, 0.0,  2.35), (2.7,  10.8, 4.3),  mat_gun),
    ("Uab_WallRight",         ( 4.25, 0.0,  2.35), (2.7,  10.8, 4.3),  mat_gun),
    ("Uab_VaultSolidFront",   (0.0,  -5.15, 2.35), (6.0,  0.55, 4.3),  mat_gun),
    ("Uab_VaultSolidRear",    (0.0,   5.15, 2.35), (6.0,  0.55, 4.3),  mat_gun),
    ("Uab_RoofCoamingF",      (0.0,  -5.15, 4.68), (11.6, 1.10, 0.52), mat_trim),
    ("Uab_RoofCoamingB",      (0.0,   5.15, 4.68), (11.6, 1.10, 0.52), mat_trim),
    ("Uab_RoofCoamingL",      (-4.65, 0.0,  4.68), (2.30, 9.20, 0.52), mat_trim),
    ("Uab_RoofCoamingR",      ( 4.65, 0.0,  4.68), (2.30, 9.20, 0.52), mat_trim),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = sc; bpy.ops.object.transform_apply(scale=True)
    finish_part(o, 0.035); o.data.materials.append(mat); objs.append(o)

# Vertical Armored Pilasters & Trim Ribs on the Sealed Front & Rear Vault Walls
for vy_w in (-5.45, 5.45):
    for px_r in (-2.6, 0.0, 2.6):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px_r, vy_w, 2.35))
        rib = bpy.context.active_object; rib.name = f"Uab_VaultWallRib_{vy_w}_{px_r}"
        rib.scale = (0.38, 0.22, 4.2); bpy.ops.object.transform_apply(scale=True)
        finish_part(rib, 0.02); rib.data.materials.append(mat_trim); objs.append(rib)

# Large Central Transparent Glass Skylight + Mullions over the 500-Bar Nanitium Vault
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 4.76))
main_glass = bpy.context.active_object; main_glass.name = "Uab_MainVaultGlassRoof"
main_glass.scale = (7.10, 9.20, 0.08); bpy.ops.object.transform_apply(scale=True)
main_glass.data.materials.append(mat_glass); objs.append(main_glass)

for my in (-3.0, -1.0, 1.0, 3.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, my, 4.78))
    rib = bpy.context.active_object; rib.name = f"Uab_MainGlassRibY_{my}"
    rib.scale = (7.20, 0.16, 0.16); bpy.ops.object.transform_apply(scale=True)
    rib.data.materials.append(mat_trim); objs.append(rib)
for mx in (-1.75, 0.0, 1.75):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(mx, 0.0, 4.78))
    rib = bpy.context.active_object; rib.name = f"Uab_MainGlassRibX_{mx}"
    rib.scale = (0.16, 9.30, 0.16); bpy.ops.object.transform_apply(scale=True)
    rib.data.materials.append(mat_trim); objs.append(rib)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.42))
ped = bpy.context.active_object; ped.name = "Uab_VaultDisplayDeck"
ped.scale = (5.20, 7.20, 0.24); bpy.ops.object.transform_apply(scale=True)
finish_part(ped, 0.02); ped.data.materials.append(mat_trim); objs.append(ped)

for lx in (-2.68, 2.68):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, 0.0, 4.42))
    il = bpy.context.active_object; il.name = f"Uab_BayGlow_{lx}"; il.scale = (0.12, 8.8, 0.14); bpy.ops.object.transform_apply(scale=True)
    il.data.materials.append(mat_glow); objs.append(il)

# 2. ENCLOSED CONNECTING TRANSFER CORRIDORS (Right: x = +6.45, Left to Cylindrical Rotunda: x = -6.05)
for tag, cx, cy, cw in [("R", 6.45, 0.35, 2.3), ("L", -6.05, 0.0, 2.1)]:
    for name, loc, sc, mat in [
        (f"Uab_CorrFloor_{tag}", (cx, cy, 0.42),        (cw, 2.8, 0.34), mat_trim),
        (f"Uab_CorrWallF_{tag}", (cx, cy - 1.27, 1.75), (cw, 0.26, 2.5), mat_gun),
        (f"Uab_CorrWallB_{tag}", (cx, cy + 1.27, 1.75), (cw, 0.26, 2.5), mat_gun),
        (f"Uab_CorrRoof_{tag}",  (cx, cy, 3.08),        (cw + 0.1, 2.9, 0.30), mat_trim),
        (f"Uab_CorrBelt_{tag}",  (cx, cy, 0.64),        (cw - 0.1, 1.3, 0.14), mat_haz),
        (f"Uab_CorrGlowL_{tag}", (cx, cy - 1.09, 2.65), (cw - 0.2, 0.08, 0.10), mat_glow),
        (f"Uab_CorrGlowR_{tag}", (cx, cy + 1.09, 2.65), (cw - 0.2, 0.08, 0.10), mat_glow),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object; o.name = name; o.scale = sc; bpy.ops.object.transform_apply(scale=True)
        finish_part(o, 0.02); o.data.materials.append(mat); objs.append(o)

# 3. SMALLER RIGHT-SIDE CARGO DRONE DROP-OFF BUILDING (x = 9.8, y = 0.35)
dx_c = 9.8; dy_c = 0.35; dw_x = 5.0; dw_y = 6.2; dh_z = 3.45
for name, loc, sc, mat in [
    ("Uab_DropFloor",       (dx_c, dy_c, 0.34), (dw_x - 0.3, dw_y - 0.3, 0.24), mat_grate),
    ("Uab_DropWallF",       (dx_c, dy_c - dw_y*0.5 + 0.22, dh_z*0.5 + 0.2), (dw_x, 0.44, dh_z), mat_gun),
    ("Uab_DropWallB",       (dx_c, dy_c + dw_y*0.5 - 0.22, dh_z*0.5 + 0.2), (dw_x, 0.44, dh_z), mat_gun),
    ("Uab_DropWallR",       (dx_c + dw_x*0.5 - 0.22, dy_c, dh_z*0.5 + 0.2), (0.44, dw_y, dh_z), mat_gun),
    ("Uab_DropWallL_Top",   (dx_c - dw_x*0.5 + 0.22, dy_c, 3.15), (0.44, dw_y, 1.05), mat_gun),
    ("Uab_DropWallL_F",     (dx_c - dw_x*0.5 + 0.22, dy_c - 2.05, 1.45), (0.44, 2.1, 2.5), mat_gun),
    ("Uab_DropWallL_B",     (dx_c - dw_x*0.5 + 0.22, dy_c + 2.05, 1.45), (0.44, 2.1, 2.5), mat_gun),
    ("Uab_DropRoofRimF",    (dx_c, dy_c - 2.25, dh_z + 0.32), (dw_x + 0.20, 1.75, 0.32), mat_trim),
    ("Uab_DropRoofRimB",    (dx_c, dy_c + 2.25, dh_z + 0.32), (dw_x + 0.20, 1.75, 0.32), mat_trim),
    ("Uab_DropRoofRimL",    (dx_c - 1.95, dy_c, dh_z + 0.32), (1.30, 2.75, 0.32), mat_trim),
    ("Uab_DropRoofRimR",    (dx_c + 1.95, dy_c, dh_z + 0.32), (1.30, 2.75, 0.32), mat_trim),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = sc; bpy.ops.object.transform_apply(scale=True)
    finish_part(o, 0.025); o.data.materials.append(mat); objs.append(o)

for f_off, f_sc in [
    ((dx_c, dy_c - 1.42, dh_z + 0.48), (2.95, 0.26, 0.16)),
    ((dx_c, dy_c + 1.42, dh_z + 0.48), (2.95, 0.26, 0.16)),
    ((dx_c - 1.42, dy_c, dh_z + 0.48), (0.26, 2.60, 0.16)),
    ((dx_c + 1.42, dy_c, dh_z + 0.48), (0.26, 2.60, 0.16)),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=f_off)
    rf = bpy.context.active_object; rf.name = f"Uab_HatchRim_{f_off[0]}_{f_off[1]}"; rf.scale = f_sc; bpy.ops.object.transform_apply(scale=True)
    finish_part(rf, 0.015); rf.data.materials.append(mat_haz); objs.append(rf)

for side, sgn in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(dx_c + sgn * 1.32, dy_c, dh_z + 0.50))
    hp = bpy.context.active_object; hp.name = f"Uab_RoofHatch_{side}"; objs.append(hp)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-sgn * 0.64, 0.0, 0.0))
    hl = bpy.context.active_object; hl.name = f"Uab_RoofLeaf_{side}"; hl.scale = (1.26, 2.58, 0.12); bpy.ops.object.transform_apply(scale=True)
    finish_part(hl, 0.015); hl.data.materials.append(mat_trim); hl.parent = hp; objs.append(hl)

# 4. LARGE CYLINDRICAL FABRICATION ROTUNDA (x = -10.8, y = 0.0) + FORWARD EXIT CORRIDOR FOR UNIT ROLLOUT!
fx_c = -10.8; fy_c = 0.0; fab_r = 4.65; fab_h = 6.20
for name, rad_out, rad_in, h_z, z_pos, mat in [
    ("Uab_FabPlinth",     fab_r + 0.42, 0.0,          0.46, 0.36, mat_trim),
    ("Uab_FabTurntable",  2.25,         0.0,          0.14, 0.26, mat_grate),
    ("Uab_FabMidCollar",  fab_r + 0.24, fab_r - 0.18, 0.34, 3.35, mat_trim),
    ("Uab_FabCrownRing",  fab_r + 0.36, fab_r - 0.55, 0.52, fab_h + 0.32, mat_trim),
]:
    if rad_in <= 0.01:
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=rad_out, depth=h_z, location=(fx_c, fy_c, z_pos))
        o = bpy.context.active_object; o.name = name
        for p in o.data.polygons: p.use_smooth = True
        o.data.materials.append(mat); objs.append(o)
    else:
        bm_r = bmesh.new()
        segs = 36
        v_bo = [bm_r.verts.new((fx_c + math.cos(k*TAU/segs)*rad_out, fy_c + math.sin(k*TAU/segs)*rad_out, z_pos - h_z*0.5)) for k in range(segs)]
        v_bi = [bm_r.verts.new((fx_c + math.cos(k*TAU/segs)*rad_in,  fy_c + math.sin(k*TAU/segs)*rad_in,  z_pos - h_z*0.5)) for k in range(segs)]
        v_to = [bm_r.verts.new((fx_c + math.cos(k*TAU/segs)*rad_out, fy_c + math.sin(k*TAU/segs)*rad_out, z_pos + h_z*0.5)) for k in range(segs)]
        v_ti = [bm_r.verts.new((fx_c + math.cos(k*TAU/segs)*rad_in,  fy_c + math.sin(k*TAU/segs)*rad_in,  z_pos + h_z*0.5)) for k in range(segs)]
        for k in range(segs):
            nk = (k + 1) % segs
            bm_r.faces.new((v_bo[k], v_bo[nk], v_to[nk], v_to[k]))
            bm_r.faces.new((v_bi[nk], v_bi[k], v_ti[k], v_ti[nk]))
            bm_r.faces.new((v_to[k], v_to[nk], v_ti[nk], v_ti[k]))
            bm_r.faces.new((v_bo[nk], v_bo[k], v_bi[k], v_bi[nk]))
        rm = bpy.data.meshes.new(name + "Mesh"); bm_r.to_mesh(rm); bm_r.free()
        ro = bpy.data.objects.new(name, rm); bpy.context.collection.objects.link(ro); ro.data.materials.append(mat); objs.append(ro)

bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=fab_r - 0.35, depth=0.10, location=(fx_c, fy_c, fab_h + 0.42))
fab_top_glass = bpy.context.active_object; fab_top_glass.name = "Uab_FabRoofGlass"
fab_top_glass.data.materials.append(mat_glass); objs.append(fab_top_glass)

num_seg = 12
for si in range(num_seg):
    ang = (si / float(num_seg)) * TAU
    is_front_portal = (math.sin(ang) < -0.78)
    if not is_front_portal:
        px = fx_c + math.cos(ang) * fab_r
        py = fy_c + math.sin(ang) * fab_r
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, fab_h*0.5 + 0.45))
        rib = bpy.context.active_object; rib.name = f"Uab_FabMetalRib_{si}"
        rib.scale = (0.48, 0.42, fab_h); rib.rotation_euler = (0, 0, ang)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        finish_part(rib, 0.025); rib.data.materials.append(mat_gun); objs.append(rib)

    if not is_front_portal:
        mid_ang = ang + (TAU / num_seg) * 0.5
        gx = fx_c + math.cos(mid_ang) * (fab_r - 0.04)
        gy = fy_c + math.sin(mid_ang) * (fab_r - 0.04)
        seg_w = 2.0 * fab_r * math.sin(math.pi / num_seg) - 0.32
        for tier_i, (tz, th) in enumerate([(1.90, 2.55), (4.85, 2.55)]):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, gy, tz))
            gp = bpy.context.active_object; gp.name = f"Uab_FabGlassSeg_{si}_{tier_i}"
            gp.scale = (0.08, seg_w, th); gp.rotation_euler = (0, 0, mid_ang)
            bpy.ops.object.transform_apply(scale=True, rotation=True)
            gp.data.materials.append(mat_glass); objs.append(gp)

# SEAMLESS EXIT CORRIDOR INTEGRATED INTO CYLINDER WALL (y = -3.70 to -8.45) & FLUSH WITH MID-COLLAR RING!
ex_y = -6.08; ex_len = 4.75
for name, loc, sc, mat in [
    ("Uab_ExitCorrDeck",    (fx_c, ex_y, 0.23),        (4.2, ex_len, 0.16), mat_grate),
    ("Uab_ExitCorrWallL",   (fx_c - 2.15, ex_y, 1.82), (0.36, ex_len, 3.05), mat_gun),
    ("Uab_ExitCorrWallR",   (fx_c + 2.15, ex_y, 1.82), (0.36, ex_len, 3.05), mat_gun),
    ("Uab_ExitCorrRoof",    (fx_c, ex_y, 3.38),        (4.68, ex_len + 0.15, 0.32), mat_trim),
    ("Uab_ExitCorrLintel",  (fx_c, -8.35, 3.05),       (4.1, 0.36, 0.55), mat_trim),
    ("Uab_ExitCorrStripL",  (fx_c - 1.85, ex_y, 3.16), (0.10, ex_len - 0.5, 0.10), mat_glow),
    ("Uab_ExitCorrStripR",  (fx_c + 1.85, ex_y, 3.16), (0.10, ex_len - 0.5, 0.10), mat_glow),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = sc; bpy.ops.object.transform_apply(scale=True)
    finish_part(o, 0.025); o.data.materials.append(mat); objs.append(o)

# Motorized Rollout Doors at the Mouth of the Exit Corridor (y = -8.42)
for side, sx in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(fx_c + sx * 2.15, -8.42, 1.82))
    fpiv = bpy.context.active_object; fpiv.name = f"Uab_FabDoor_{side}"; objs.append(fpiv)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-sx * 1.06, 0.0, 0.0))
    fleaf = bpy.context.active_object; fleaf.name = f"Uab_FabDoorLeaf_{side}"
    fleaf.scale = (2.10, 0.22, 2.95); bpy.ops.object.transform_apply(scale=True)
    finish_part(fleaf, 0.02); fleaf.data.materials.append(mat_gun); fleaf.parent = fpiv; objs.append(fleaf)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-sx * 1.06, -0.12, -1.14))
    fchev = bpy.context.active_object; fchev.name = f"Uab_FabDoorChev_{side}"
    fchev.scale = (2.02, 0.06, 0.50); bpy.ops.object.transform_apply(scale=True)
    fchev.data.materials.append(mat_haz); fchev.parent = fpiv; objs.append(fchev)

# 3 INTERNAL ROTATING METAL CONSTRUCTOR RINGS
for ri, (r_rad, r_thick, r_h, init_z) in enumerate([
    (3.75, 0.26, 0.28, 1.45),
    (3.25, 0.24, 0.24, 2.75),
    (2.75, 0.22, 0.22, 4.05),
]):
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(fx_c, fy_c, init_z))
    rpiv = bpy.context.active_object; rpiv.name = f"Uab_FabRing_{ri}"; objs.append(rpiv)

    bm_c = bmesh.new(); c_segs = 32
    r_in = r_rad - r_thick
    v_bo = [bm_c.verts.new((math.cos(k*TAU/c_segs)*r_rad, math.sin(k*TAU/c_segs)*r_rad, -r_h*0.5)) for k in range(c_segs)]
    v_bi = [bm_c.verts.new((math.cos(k*TAU/c_segs)*r_in,  math.sin(k*TAU/c_segs)*r_in,  -r_h*0.5)) for k in range(c_segs)]
    v_to = [bm_c.verts.new((math.cos(k*TAU/c_segs)*r_rad, math.sin(k*TAU/c_segs)*r_rad,  r_h*0.5)) for k in range(c_segs)]
    v_ti = [bm_c.verts.new((math.cos(k*TAU/c_segs)*r_in,  math.sin(k*TAU/c_segs)*r_in,   r_h*0.5)) for k in range(c_segs)]
    for k in range(c_segs):
        nk = (k + 1) % c_segs
        bm_c.faces.new((v_bo[k], v_bo[nk], v_to[nk], v_to[k]))
        bm_c.faces.new((v_bi[nk], v_bi[k], v_ti[k], v_ti[nk]))
        bm_c.faces.new((v_to[k], v_to[nk], v_ti[nk], v_ti[k]))
        bm_c.faces.new((v_bo[nk], v_bo[k], v_bi[k], v_bi[nk]))
    cm = bpy.data.meshes.new(f"FabRingMesh_{ri}"); bm_c.to_mesh(cm); bm_c.free()
    rmesh = bpy.data.objects.new(f"Uab_FabRingMesh_{ri}", cm); bpy.context.collection.objects.link(rmesh)
    rmesh.data.materials.append(mat_trim if ri % 2 == 0 else mat_gun); rmesh.parent = rpiv; objs.append(rmesh)

    for ei in range(4):
        ea = ei * (math.pi * 0.5)
        ex = math.cos(ea) * (r_in - 0.14)
        ey = math.sin(ea) * (r_in - 0.14)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ex, ey, 0.0))
        em = bpy.context.active_object; em.name = f"Uab_FabEmitter_{ri}_{ei}"
        em.scale = (0.32, 0.24, 0.20); em.rotation_euler = (0, 0, ea)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        em.data.materials.append(mat_glow); em.parent = rpiv; objs.append(em)

# Twin Exhaust Stacks & AI Control Visor on Roof Coaming
for idx_s, (sx_c, sy_c) in enumerate([(-4.45, 4.85), (4.45, 4.85)]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.42, depth=3.2, location=(sx_c, sy_c, 6.45))
    st = bpy.context.active_object; st.name = f"Uab_ExhaustStack_{idx_s}"
    for p in st.data.polygons: p.use_smooth = True
    st.data.materials.append(mat_gun); objs.append(st)

ax_b = -3.45; ay_b = -4.95; az_b = 5.38
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ax_b, ay_b + 0.25, az_b))
ai_box = bpy.context.active_object; ai_box.name = "Uab_AIControlBox"; ai_box.scale = (2.6, 1.15, 0.88); bpy.ops.object.transform_apply(scale=True)
finish_part(ai_box, 0.03); ai_box.data.materials.append(mat_gun); objs.append(ai_box)

bm_vis = bmesh.new(); uv_v = bm_vis.loops.layers.uv.verify()
v_segs = 20; vw = 2.08; vh = 0.28; v_depth = 0.14
v_bot = []; v_top = []
for si in range(v_segs + 1):
    u = si / float(v_segs)
    vx = ax_b + (u - 0.5) * vw
    vy = (ay_b - 0.40) + math.sin(u * math.pi) * v_depth
    v_bot.append(bm_vis.verts.new((vx, vy, az_b - vh * 0.5)))
    v_top.append(bm_vis.verts.new((vx, vy, az_b + vh * 0.5)))
for si in range(v_segs):
    f = bm_vis.faces.new((v_bot[si], v_bot[si+1], v_top[si+1], v_top[si]))
    u0 = si / float(v_segs); u1 = (si + 1) / float(v_segs)
    f.loops[0][uv_v].uv = (u0, 0.0); f.loops[1][uv_v].uv = (u1, 0.0); f.loops[2][uv_v].uv = (u1, 1.0); f.loops[3][uv_v].uv = (u0, 1.0)
vm = bpy.data.meshes.new("UabConcaveAIScannerMesh"); bm_vis.to_mesh(vm); bm_vis.free()
for p in vm.polygons: p.use_smooth = True
u_win = bpy.data.objects.new("Uab_ScannerOptic", vm); bpy.context.collection.objects.link(u_win); u_win.data.materials.append(mat_glow); objs.append(u_win)

for sname, sloc in [
    ("Socket_AssemblySpawn", (fx_c, fy_c, 0.34)),
    ("Socket_AssemblyExit",  (fx_c, -10.8, 0.15)),
    ("Socket_ReceivingDock", (0.0, 8.8, 0.15)),
    ("Socket_RoofDrop",      (dx_c, dy_c, dh_z + 0.62)),
    ("Socket_IngotStack",    (0.0, 0.0, 0.56)),
]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc); so = bpy.context.active_object; so.name = sname; objs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "unit_assembly_bay.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Sealed Ingot Vault + Cylindrical Assembly Rotunda Exit Corridor exported!")