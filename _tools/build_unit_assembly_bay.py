import bpy, bmesh, math, os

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

mat_gun   = make_mat("Uab_SlateSteel",   st_alb, st_nrm, 0.46, 0.54)
mat_trim  = make_mat("Uab_PewterTrim",   tr_alb, st_nrm, 0.55, 0.40)
mat_grate = make_mat("Uab_DeckGrate",    gr_alb, gr_nrm, 0.48, 0.46)
mat_haz   = make_mat("Uab_SafetyHazard", hz_alb, st_nrm, 0.25, 0.48)
mat_glow  = make_mat("Uab_CyanPlasma",   pl_alb, st_nrm, 0.12, 0.16, 1.85)
objs = []

# Heavy Grated Foundation Pad + Front Unit Rollout Ramp + Rear Flatbed Ingot Receiving Ramp
for name, loc, sc, mat in [
    ("Uab_BaseDeck",      (0.0,  0.0,  0.14), (11.8, 12.6, 0.34), mat_grate),
    ("Uab_FrontApron",    (0.0, -6.65, 0.08), (7.6,  1.2,  0.22), mat_haz),
    ("Uab_RearApron",     (0.0,  6.65, 0.08), (5.8,  1.2,  0.22), mat_haz),
    # Hollow Drive-Through Assembly Hall (Left Wing, Right Wing, Front Lintel, Rear Lintel, Armored Roof)
    ("Uab_WallLeft",      (-4.25, 0.0, 2.35), (2.7,  10.8, 4.3),  mat_gun),
    ("Uab_WallRight",     ( 4.25, 0.0, 2.35), (2.7,  10.8, 4.3),  mat_gun),
    ("Uab_FrontLintel",   (0.0,  -5.15, 3.85),(5.8,  0.65, 1.3),  mat_trim),
    ("Uab_RearLintel",    (0.0,   5.15, 3.85),(5.8,  0.65, 1.3),  mat_trim),
    ("Uab_MainRoof",      (0.0,   0.0,  4.68),(11.6, 11.4, 0.48), mat_trim),
    ("Uab_UpperDeck",     (0.0,   0.35, 5.18),(9.4,  8.8,  0.56), mat_gun),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = sc; bpy.ops.object.transform_apply(scale=True)
    finish_part(o, 0.035); o.data.materials.append(mat); objs.append(o)

# Glowing Cyan Plasma Power Conduits & Vertical Manifolds on Both Flanking Facades (from reference image!)
for sx in (-1.0, 1.0):
    fx = sx * 5.65
    for pz in (1.45, 2.05):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.14, depth=7.8, location=(fx, 0.0, pz), rotation=(math.radians(90), 0, 0))
        cp = bpy.context.active_object; cp.name = f"Uab_SidePlasmaPipe_{sx}_{pz}"; cp.data.materials.append(mat_glow); objs.append(cp)
    for py in (-2.6, 0.0, 2.6):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.16, depth=2.6, location=(fx, py, 2.95))
        vp = bpy.context.active_object; vp.name = f"Uab_SideVManifold_{sx}_{py}"; vp.data.materials.append(mat_trim); objs.append(vp)
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.19, depth=0.35, location=(fx, py, 1.75))
        cl = bpy.context.active_object; cl.name = f"Uab_SideClamp_{sx}_{py}"; cl.data.materials.append(mat_glow); objs.append(cl)
# Animated Dual Front Rollout Doors & Rear Receiving Doors with Hazard Chevrons + Hydraulic Rams
for end_tag, ey, hinge_dir in [("Front", -5.25, -1.0), ("Rear", 5.25, 1.0)]:
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        hx = sx * 2.85
        bpy.ops.object.empty_add(type='PLAIN_AXES', location=(hx, ey, 1.72))
        piv = bpy.context.active_object; piv.name = f"Uab_{end_tag}Door_{side}"; objs.append(piv)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-sx * 1.40, 0.0, 0.0))
        leaf = bpy.context.active_object; leaf.name = f"Uab_{end_tag}Leaf_{side}"
        leaf.scale = (2.78, 0.22, 3.05); bpy.ops.object.transform_apply(scale=True)
        finish_part(leaf, 0.02); leaf.data.materials.append(mat_gun); leaf.parent = piv; objs.append(leaf)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-sx * 1.40, hinge_dir * 0.12, -1.18))
        chev = bpy.context.active_object; chev.name = f"Uab_{end_tag}Chevron_{side}"
        chev.scale = (2.68, 0.06, 0.55); bpy.ops.object.transform_apply(scale=True)
        chev.data.materials.append(mat_haz); chev.parent = piv; objs.append(chev)

        # Heavy Hydraulic Piston Rams flanking the bay entrance
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.16, depth=2.8, location=(sx * 3.18, ey + hinge_dir * 0.22, 1.75))
        ram = bpy.context.active_object; ram.name = f"Uab_{end_tag}Ram_{side}"; ram.data.materials.append(mat_trim); objs.append(ram)

# Overhead Open-Truss Lattice Gantry Crane Arm over Front Rollout Apron (matching front concept image!)
for gx in (-3.2, 3.2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, -6.35, 2.75))
    gp = bpy.context.active_object; gp.name = f"Uab_GantryTower_{gx}"; gp.scale = (0.28, 0.28, 5.1); bpy.ops.object.transform_apply(scale=True)
    gp.data.materials.append(mat_trim); objs.append(gp)
for bz in (5.05, 5.45):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -6.35, bz))
    gb = bpy.context.active_object; gb.name = f"Uab_GantryChord_{bz}"; gb.scale = (7.2, 0.42, 0.14); bpy.ops.object.transform_apply(scale=True)
    gb.data.materials.append(mat_trim); objs.append(gb)
for ti in range(-6, 7):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ti * 0.52, -6.35, 5.25))
    gd = bpy.context.active_object; gd.name = f"Uab_GantryDiag_{ti}"; gd.scale = (0.10, 0.34, 0.52); gd.rotation_euler = (0, math.radians(42 if ti % 2 == 0 else -42), 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True); gd.data.materials.append(mat_trim); objs.append(gd)

# Rooftop Twin Exhaust Stacks, Louver Vents & Rotating Sensor Dish (matching rear concept image!)
for idx_s, (sx_c, sy_c) in enumerate([(-2.8, 3.1), (2.8, 3.1)]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.46, depth=3.4, location=(sx_c, sy_c, 6.85))
    st = bpy.context.active_object; st.name = f"Uab_ExhaustStack_{idx_s}"
    for p in st.data.polygons: p.use_smooth = True
    st.data.materials.append(mat_gun); objs.append(st)
    for rz in (5.6, 6.8, 8.1):
        bpy.ops.mesh.primitive_torus_add(major_segments=20, minor_segments=6, major_radius=0.51, minor_radius=0.055, location=(sx_c, sy_c, rz))
        rg = bpy.context.active_object; rg.name = f"Uab_StackRing_{idx_s}_{rz}"; rg.data.materials.append(mat_trim); objs.append(rg)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(-2.4, -2.4, 5.65))
dish_piv = bpy.context.active_object; dish_piv.name = "Uab_RadarDish"; objs.append(dish_piv)
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.15, location=(0, 0, 0.45))
dish = bpy.context.active_object; dish.name = "Uab_DishBowl"; dish.scale = (1.0, 1.0, 0.35); dish.rotation_euler = (math.radians(42), 0, 0)
bpy.ops.object.transform_apply(scale=True); dish.data.materials.append(mat_trim); dish.parent = dish_piv; objs.append(dish)

# Interior Assembly Strip Lights + Sockets (SpawnInside, ExitRally, RearReceiving)
for lx in (-2.55, 2.55):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, 0.0, 3.45))
    il = bpy.context.active_object; il.name = f"Uab_BayGlow_{lx}"; il.scale = (0.12, 9.2, 0.18); bpy.ops.object.transform_apply(scale=True)
    il.data.materials.append(mat_glow); objs.append(il)

# Rooftop Cargo Drone Receiving Hatch + Hazard Frame + Glowing Chute (z = 5.48)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.4, 0.4, 5.52))
rh_frame = bpy.context.active_object; rh_frame.name = "Uab_RoofHatchFrame"; rh_frame.scale = (3.4, 3.4, 0.22); bpy.ops.object.transform_apply(scale=True)
finish_part(rh_frame, 0.02); rh_frame.data.materials.append(mat_haz); objs.append(rh_frame)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.4, 0.4, 5.50))
rh_well = bpy.context.active_object; rh_well.name = "Uab_RoofHatchWell"; rh_well.scale = (2.6, 2.6, 0.12); bpy.ops.object.transform_apply(scale=True)
rh_well.data.materials.append(mat_glow); objs.append(rh_well)

for side, sgn in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(1.4 + sgn * 1.35, 0.4, 5.62))
    hp = bpy.context.active_object; hp.name = f"Uab_RoofHatch_{side}"; objs.append(hp)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-sgn * 0.66, 0.0, 0.0))
    hl = bpy.context.active_object; hl.name = f"Uab_RoofLeaf_{side}"; hl.scale = (1.30, 2.65, 0.14); bpy.ops.object.transform_apply(scale=True)
    finish_part(hl, 0.015); hl.data.materials.append(mat_trim); hl.parent = hp; objs.append(hl)

for sname, sloc in [("Socket_AssemblySpawn", (0.0, 0.0, 0.32)), ("Socket_AssemblyExit", (0.0, -9.2, 0.15)), ("Socket_ReceivingDock", (0.0, 8.8, 0.15)), ("Socket_RoofDrop", (1.4, 0.4, 5.75))]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc); so = bpy.context.active_object; so.name = sname; objs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "unit_assembly_bay.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Unit Assembly Bay GLB exported!")