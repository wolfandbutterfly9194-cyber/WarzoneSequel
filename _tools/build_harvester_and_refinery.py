import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
unit_dir = os.path.abspath("assets/models/units")
bld_dir = os.path.abspath("assets/models/buildings")
armor_alb = os.path.join(tex_dir, "armor_albedo.png")
armor_nrm = os.path.join(tex_dir, "armor_normal.png")
tread_alb = os.path.join(tex_dir, "tire_tread_albedo.png") if os.path.exists(os.path.join(tex_dir, "tire_tread_albedo.png")) else armor_alb
tread_nrm = os.path.join(tex_dir, "tire_tread_normal.png") if os.path.exists(os.path.join(tex_dir, "tire_tread_normal.png")) else armor_nrm

def make_mat(name, tint=(1,1,1,1), met=0.55, rough=0.36, emit=(0,0,0,1), emit_str=0.0, use_tread=False):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_str
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(tread_alb if use_tread else armor_alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(tread_nrm if use_tread else armor_nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.3
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.02, uv_s=1.2):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

# 1. EXOTIC HARVESTER (Heavy 6x6 Industrial Mining Rig — larger than Cobra tank!)
bpy.ops.wm.read_factory_settings(use_empty=True)
mat_blue = make_mat("Harv_ProjectBlue", (0.20, 0.48, 0.90, 1.0), 0.50, 0.35)
mat_dark = make_mat("Harv_DarkSteel", (0.20, 0.22, 0.25, 1.0), 0.85, 0.30)
mat_hazard = make_mat("Harv_HazardGold", (1.45, 1.05, 0.20, 1.0), 0.45, 0.38)
mat_glass = make_mat("Harv_Canopy", (0.04, 0.14, 0.22, 1.0), 0.15, 0.08, (0.05, 0.35, 0.55, 1.0), 0.9)
mat_tire = make_mat("Harv_Tire", (0.14, 0.15, 0.16, 1.0), 0.08, 0.86, use_tread=True)
mat_ore = make_mat("Harv_ExoticOreLoad", (0.22, 0.78, 1.0, 1.0), 0.45, 0.18, (0.25, 0.65, 1.0, 1.0), 1.8)

objs = []

# Heavy Lower 6x6 Chassis Frame
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.42))
frame = bpy.context.active_object; frame.name = "Harv_ChassisFrame"
frame.scale = (1.35, 3.20, 0.28); bpy.ops.object.transform_apply(scale=True)
finish_part(frame, 0.025); frame.data.materials.append(mat_dark); objs.append(frame)

# Front Armored Cab & Cockpit Canopy (+Y is forward in Blender -> -Z in Godot)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.05, 0.82))
cab = bpy.context.active_object; cab.name = "Harv_FrontCab"
cab.scale = (1.38, 1.05, 0.62); bpy.ops.object.transform_apply(scale=True)
finish_part(cab, 0.03); cab.data.materials.append(mat_blue); objs.append(cab)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.48, 0.92))
visor = bpy.context.active_object; visor.name = "Harv_CabVisor"
visor.scale = (1.12, 0.24, 0.26); bpy.ops.object.transform_apply(scale=True)
visor.data.materials.append(mat_glass); objs.append(visor)

# Forward Dual Mining Laser Mandibles & Emitters
for side, sx in [("L", -0.56), ("R", 0.56)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 1.68, 0.56))
    arm = bpy.context.active_object; arm.name = f"Harv_LaserArm_{side}"
    arm.scale = (0.22, 0.75, 0.24); bpy.ops.object.transform_apply(scale=True)
    finish_part(arm, 0.018); arm.data.materials.append(mat_hazard); objs.append(arm)

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(sx, 2.08, 0.56))
    em = bpy.context.active_object; em.name = f"Socket_Laser_{side}"; objs.append(em)

# 6 Oversized Heavy Mining Tires
for idx_w, (wx, wy) in enumerate([(-0.84, 1.15), (0.84, 1.15), (-0.86, 0.0), (0.86, 0.0), (-0.86, -1.12), (0.86, -1.12)]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.44, depth=0.34, location=(wx, wy, 0.44), rotation=(0, math.radians(90), 0))
    whl = bpy.context.active_object; whl.name = f"Harv_Wheel_{idx_w}"
    finish_part(whl, 0.02); whl.data.materials.append(mat_tire); objs.append(whl)

# Rear Tipping Dump Bed Pivot at Rear Axle (y = -1.35, z = 0.58) so rotating X tips rear backward!
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -1.35, 0.58))
bed_pivot = bpy.context.active_object; bed_pivot.name = "Harvester_DumpBed"; objs.append(bed_pivot)

# Hollow U-Shaped Dump Hopper attached to Harvester_DumpBed
bed_parts = [
    ("Bed_Floor", (0, 0.75, 0.06), (1.36, 1.78, 0.12), mat_dark),
    ("Bed_WallL", (-0.64, 0.75, 0.38), (0.12, 1.78, 0.58), mat_blue),
    ("Bed_WallR", (0.64, 0.75, 0.38), (0.12, 1.78, 0.58), mat_blue),
    ("Bed_Front", (0, 1.58, 0.38), (1.36, 0.12, 0.58), mat_hazard),
]
for bname, bloc, bsc, bmat in bed_parts:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=bloc)
    bp = bpy.context.active_object; bp.name = bname
    bp.scale = bsc; bpy.ops.object.transform_apply(scale=True)
    finish_part(bp, 0.015); bp.data.materials.append(bmat)
    bp.parent = bed_pivot; objs.append(bp)

# Visible Glowing Exotic Crystal Ore Mound inside the Dump Bed (scales Y from 0.02 to 1.0 as hopper fills!)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.58, location=(0, 0.72, 0.14))
ore_mound = bpy.context.active_object; ore_mound.name = "Harvester_CrystalFill"
ore_mound.scale = (1.02, 1.38, 0.65); bpy.ops.object.transform_apply(scale=True)
ore_mound.data.materials.append(mat_ore)
ore_mound.parent = bed_pivot; objs.append(ore_mound)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(unit_dir, "exotic_harvester.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Exotic Harvester GLB exported!")
# 2. BLUE PROJECT EXOTIC REFINERY (Ground Hexagonal Intake Pit + 6 Animated Hex Doors + Processing Hall + Large Chimney)
bpy.ops.wm.read_factory_settings(use_empty=True)
mat_blue = make_mat("Ref_ProjectBlue", (0.20, 0.48, 0.90, 1.0), 0.50, 0.35)
mat_dark = make_mat("Ref_DarkSteel", (0.20, 0.22, 0.25, 1.0), 0.85, 0.30)
mat_hazard = make_mat("Ref_HazardGold", (1.45, 1.05, 0.20, 1.0), 0.45, 0.38)
mat_pit = make_mat("Ref_FurnaceGlow", (0.20, 0.85, 1.0, 1.0), 0.2, 0.2, (0.22, 0.82, 1.0, 1.0), 3.6)

robjs = []

# Ground Apron Pad
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.4, 0.06))
pad = bpy.context.active_object; pad.name = "Refinery_Pad"
pad.scale = (6.4, 7.6, 0.12); bpy.ops.object.transform_apply(scale=True)
finish_part(pad, 0.02); pad.data.materials.append(mat_dark); robjs.append(pad)

# Ground-Based Hexagonal Intake Pit Frame & Glowing Furnace Core at (0, -1.65, 0.12)
pit_y = -1.65
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1.95, depth=0.18, location=(0, pit_y, 0.16))
pit_rim = bpy.context.active_object; pit_rim.name = "Refinery_HexRim"
finish_part(pit_rim, 0.02); pit_rim.data.materials.append(mat_hazard); robjs.append(pit_rim)

bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1.62, depth=0.10, location=(0, pit_y, 0.14))
pit_core = bpy.context.active_object; pit_core.name = "Refinery_FurnacePit"
pit_core.data.materials.append(mat_pit); robjs.append(pit_core)

# 6 Ground-Based Triangular Hexagonal Blast Doors (HexDoor_0..5) hinged around outer edge so they swing open!
hex_r = 1.62
for k in range(6):
    a0 = math.radians(k * 60.0)
    a1 = math.radians((k + 1) * 60.0)
    v0 = (math.cos(a0) * hex_r, pit_y + math.sin(a0) * hex_r)
    v1 = (math.cos(a1) * hex_r, pit_y + math.sin(a1) * hex_r)
    hinge_x = (v0[0] + v1[0]) * 0.5
    hinge_y = (v0[1] + v1[1]) * 0.5

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(hinge_x, hinge_y, 0.25))
    hinge = bpy.context.active_object; hinge.name = f"HexDoor_{k}"; robjs.append(hinge)

    bm_d = bmesh.new()
    p_a = (v0[0] - hinge_x, v0[1] - hinge_y, 0.0)
    p_b = (v1[0] - hinge_x, v1[1] - hinge_y, 0.0)
    p_c = (-hinge_x * 0.96, (pit_y - hinge_y) * 0.96, 0.0)
    b0 = bm_d.verts.new((p_a[0], p_a[1], -0.04))
    b1 = bm_d.verts.new((p_b[0], p_b[1], -0.04))
    b2 = bm_d.verts.new((p_c[0], p_c[1], -0.04))
    t0 = bm_d.verts.new((p_a[0], p_a[1],  0.04))
    t1 = bm_d.verts.new((p_b[0], p_b[1],  0.04))
    t2 = bm_d.verts.new((p_c[0], p_c[1],  0.04))
    for fv in [(b0,b2,b1), (t0,t1,t2), (b0,b1,t1,t0), (b1,b2,t2,t1), (b2,b0,t0,t2)]:
        bm_d.faces.new(fv)
    dm = bpy.data.meshes.new(f"HexDoorMesh_{k}"); bm_d.to_mesh(dm); bm_d.free()
    leaf = bpy.data.objects.new(f"HexDoorLeaf_{k}", dm)
    bpy.context.collection.objects.link(leaf)
    leaf.data.materials.append(mat_blue if k % 2 == 0 else mat_dark)
    leaf.parent = hinge; robjs.append(leaf)

# Attached Industrial Processing Facility (+Y behind the hexagonal intake pit)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.55, 1.35))
hall = bpy.context.active_object; hall.name = "Refinery_MainHall"
hall.scale = (4.8, 3.6, 2.5); bpy.ops.object.transform_apply(scale=True)
finish_part(hall, 0.04); hall.data.materials.append(mat_blue); robjs.append(hall)

# Intake Throat Hood connecting Hexagonal Pit opening directly into the Main Facility Hall
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.15, 0.85))
hood = bpy.context.active_object; hood.name = "Refinery_IntakeHood"
hood.scale = (2.8, 1.3, 1.45); bpy.ops.object.transform_apply(scale=True)
finish_part(hood, 0.03); hood.data.materials.append(mat_dark); robjs.append(hood)

# ONE LARGE TOWERING CHIMNEY rising from the Facility Roof
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.68, depth=4.4, location=(1.15, 2.05, 4.2))
chimney = bpy.context.active_object; chimney.name = "Refinery_LargeChimney"
finish_part(chimney, 0.03); chimney.data.materials.append(mat_dark); robjs.append(chimney)

bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.78, depth=0.35, location=(1.15, 2.05, 6.2))
crown = bpy.context.active_object; crown.name = "Refinery_ChimneyCrown"
finish_part(crown, 0.02); crown.data.materials.append(mat_hazard); robjs.append(crown)

# Sockets for Chimney Smoke, Harvester Reverse Dock & Approach Waypoint
for sname, sloc in [("Socket_Chimney", (1.15, 2.05, 6.45)), ("Socket_Dock", (0, -3.25, 0.12)), ("Socket_Approach", (0, -6.8, 0.12))]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc)
    so = bpy.context.active_object; so.name = sname; robjs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in robjs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "exotic_refinery.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Exotic Refinery GLB exported!")