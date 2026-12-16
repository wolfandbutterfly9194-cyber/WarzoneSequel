import bpy, bmesh, math, os

bpy.ops.wm.read_factory_settings(use_empty=True)
tex_dir = os.path.abspath("assets/textures")
unit_dir = os.path.abspath("assets/models/units")
os.makedirs(unit_dir, exist_ok=True)

arm_alb = os.path.join(tex_dir, "scifi_armor_albedo.png")
arm_nrm = os.path.join(tex_dir, "scifi_armor_normal.png")
fac_alb = os.path.join(tex_dir, "refinery_wall_albedo.png")
fac_nrm = os.path.join(tex_dir, "refinery_wall_normal.png")

def make_pbr_mat(name, alb_path, nrm_path, tint=(1,1,1,1), met=0.65, rough=0.32, emit=(0,0,0,1), emit_str=0.0):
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
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.45
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.022, uv_s=0.55):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_blue    = make_pbr_mat("Harv_PlayerBlue", arm_alb, arm_nrm, (0.14, 0.44, 0.92, 1.0), 0.65, 0.28)
mat_metal   = make_pbr_mat("Harv_TexturedMetal", fac_alb, fac_nrm, (0.28, 0.32, 0.38, 1.0), 0.85, 0.32)
mat_dark    = make_pbr_mat("Harv_ChassisDark", arm_alb, arm_nrm, (0.13, 0.15, 0.19, 1.0), 0.82, 0.34)
mat_rim     = make_pbr_mat("Harv_MetallicRim", arm_alb, arm_nrm, (0.78, 0.82, 0.88, 1.0), 0.94, 0.20)
mat_gold    = make_pbr_mat("Harv_AmberTrim", arm_alb, arm_nrm, (0.96, 0.68, 0.14, 1.0), 0.55, 0.34)
mat_tire = bpy.data.materials.new(name="Harv_ThickRubber"); mat_tire.use_nodes = True
nt_t = mat_tire.node_tree; bsdf_t = nt_t.nodes.get("Principled BSDF")
bsdf_t.inputs["Base Color"].default_value = (0.014, 0.015, 0.017, 1.0)
bsdf_t.inputs["Metallic"].default_value = 0.0
bsdf_t.inputs["Roughness"].default_value = 0.88
tn_t = nt_t.nodes.new("ShaderNodeTexImage"); tn_t.image = bpy.data.images.load(fac_nrm); tn_t.image.colorspace_settings.name = 'Non-Color'
nm_t = nt_t.nodes.new("ShaderNodeNormalMap"); nm_t.inputs["Strength"].default_value = 1.6
nt_t.links.new(tn_t.outputs["Color"], nm_t.inputs["Color"]); nt_t.links.new(nm_t.outputs["Normal"], bsdf_t.inputs["Normal"])
mat_glow    = make_pbr_mat("Harv_CyanEmitter", arm_alb, arm_nrm, (0.18, 0.90, 1.0, 1.0), 0.2, 0.1, (0.20, 0.88, 1.0, 1.0), 4.5)
mat_ore     = make_pbr_mat("Harv_ExoticCargo", arm_alb, arm_nrm, (0.22, 0.82, 1.0, 1.0), 0.5, 0.15, (0.24, 0.76, 1.0, 1.0), 2.5)

objs = []

# 1. HEAVY TEXTURED METAL CHASSIS FRAME + FRONT BULL-BAR BUMPER + WHEEL ARCH FENDERS
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.05, 0.52))
chassis = bpy.context.active_object; chassis.name = "Harv_HeavyChassis"
chassis.scale = (1.44, 3.45, 0.38); bpy.ops.object.transform_apply(scale=True)
finish_part(chassis, 0.03); chassis.data.materials.append(mat_dark); objs.append(chassis)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.82, 0.54))
bumper = bpy.context.active_object; bumper.name = "Harv_FrontRamBumper"
bumper.scale = (1.68, 0.26, 0.34); bpy.ops.object.transform_apply(scale=True)
finish_part(bumper, 0.025); bumper.data.materials.append(mat_metal); objs.append(bumper)

# Armored Wheel Arch Fenders over all 6 tires
for side, sx in [("L", -0.88), ("R", 0.88)]:
    for idx_f, fy in enumerate([1.22, 0.0, -1.22]):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, fy, 0.96))
        fend = bpy.context.active_object; fend.name = f"Harv_Fender_{side}_{idx_f}"
        fend.scale = (0.48, 0.96, 0.12); bpy.ops.object.transform_apply(scale=True)
        finish_part(fend, 0.018); fend.data.materials.append(mat_metal); objs.append(fend)

# 2. PLAYER-COLORED BLUE DRIVER'S CAB + SLOPED ARMORED WINDSHIELD + CAB ROOF RACK
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.08, 0.98))
cab = bpy.context.active_object; cab.name = "Harv_PlayerBlueCab"
cab.scale = (1.50, 1.18, 0.68); cab.rotation_euler = (math.radians(-6), 0, 0)
bpy.ops.object.transform_apply(scale=True, rotation=True)
finish_part(cab, 0.04); cab.data.materials.append(mat_blue); objs.append(cab)

# Sloped Armored Windshield Visor + Side Cab Doors in Player Blue
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.65, 1.04))
visor = bpy.context.active_object; visor.name = "Harv_CabWindshield"
visor.scale = (1.22, 0.18, 0.26); visor.rotation_euler = (math.radians(-18), 0, 0)
bpy.ops.object.transform_apply(scale=True, rotation=True)
visor.data.materials.append(mat_glow); objs.append(visor)

for sx in (-0.77, 0.77):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 1.08, 0.96))
    door = bpy.context.active_object; door.name = f"Harv_CabDoor_{sx}"
    door.scale = (0.08, 0.86, 0.54); bpy.ops.object.transform_apply(scale=True)
    finish_part(door, 0.015); door.data.materials.append(mat_gold); objs.append(door)

# 3. 6 THICK OFF-ROAD TIRES WITH DEEP LUGS & RECESSED METALLIC RIMS
for idx_w, (wx, wy) in enumerate([(-0.92, 1.22), (0.92, 1.22), (-0.94, 0.0), (0.94, 0.0), (-0.94, -1.22), (0.94, -1.22)]):
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(wx, wy, 0.50))
    w_piv = bpy.context.active_object; w_piv.name = f"Harv_Wheel_{idx_w}"; objs.append(w_piv)

    # Thick wide rubber tire carcass
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.50, depth=0.46, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    tire = bpy.context.active_object; tire.name = f"Harv_TireRubber_{idx_w}"
    finish_part(tire, 0.045); tire.data.materials.append(mat_tire); tire.parent = w_piv; objs.append(tire)

    # Raised off-road tread lugs around tire circumference
    for lug_i in range(12):
        la = (lug_i / 12.0) * math.tau
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, math.cos(la)*0.50, math.sin(la)*0.50), rotation=(la, 0, 0))
        lug = bpy.context.active_object; lug.name = f"Harv_TireLug_{idx_w}_{lug_i}"
        lug.scale = (0.44, 0.05, 0.09); bpy.ops.object.transform_apply(scale=True)
        lug.data.materials.append(mat_tire); lug.parent = w_piv; objs.append(lug)

    # Recessed Shiny Metallic Rim + Outer Beadlock Ring + Center Hubcap
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.28, depth=0.48, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    rim = bpy.context.active_object; rim.name = f"Harv_MetalRim_{idx_w}"
    rim.data.materials.append(mat_rim); rim.parent = w_piv; objs.append(rim)

    out_sign = -1.0 if wx < 0 else 1.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.12, depth=0.08, location=(out_sign * 0.25, 0, 0), rotation=(0, math.radians(90), 0))
    hub = bpy.context.active_object; hub.name = f"Harv_RimHub_{idx_w}"
    hub.data.materials.append(mat_gold); hub.parent = w_piv; objs.append(hub)

# 4. TEXTURED METAL REAR ORE STORAGE BED (Hinged at Rear Axle for Upward-Forward Tipping!)
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -1.52, 0.66))
bed_pivot = bpy.context.active_object; bed_pivot.name = "Harvester_DumpBed"; objs.append(bed_pivot)

# Enclosed Armored Containment Vault + 4-Frame Top Viewport Cowling + Rear Discharge Chute!
bed_specs = [
    ("Bed_Floor",      (0, 0.85, 0.06),     (1.52, 1.94, 0.14), mat_dark),
    ("Bed_WallL",      (-0.70, 0.85, 0.46), (0.14, 1.94, 0.74), mat_metal),
    ("Bed_WallR",      (0.70, 0.85, 0.46),  (0.14, 1.94, 0.74), mat_metal),
    ("Bed_Bulkhead",   (0, 1.76, 0.46),     (1.52, 0.14, 0.74), mat_blue),
    ("Bed_TopFrameL",  (-0.56, 0.85, 0.84), (0.40, 1.94, 0.09), mat_blue),
    ("Bed_TopFrameR",  (0.56, 0.85, 0.84),  (0.40, 1.94, 0.09), mat_blue),
    ("Bed_TopFrameF",  (0, 1.62, 0.84),     (0.84, 0.36, 0.09), mat_gold),
    ("Bed_TopFrameB",  (0, 0.06, 0.84),     (0.84, 0.30, 0.09), mat_gold),
    ("Bed_RibL1",      (-0.78, 0.45, 0.46), (0.06, 0.14, 0.72), mat_gold),
    ("Bed_RibL2",      (-0.78, 1.25, 0.46), (0.06, 0.14, 0.72), mat_gold),
    ("Bed_RibR1",      (0.78, 0.45, 0.46),  (0.06, 0.14, 0.72), mat_gold),
    ("Bed_RibR2",      (0.78, 1.25, 0.46),  (0.06, 0.14, 0.72), mat_gold),
]
for bname, bloc, bsc, bmat in bed_specs:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=bloc)
    bp = bpy.context.active_object; bp.name = bname
    bp.scale = bsc; bpy.ops.object.transform_apply(scale=True)
    finish_part(bp, 0.016); bp.data.materials.append(bmat)
    bp.parent = bed_pivot; objs.append(bp)

# Hinged Rear Discharge Gate (swings open when tipping ore into the Refinery pit!)
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -0.08, 0.80))
hatch_piv = bpy.context.active_object; hatch_piv.name = "Bed_RearHatchPiv"; hatch_piv.parent = bed_pivot; objs.append(hatch_piv)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.0, -0.34))
hatch = bpy.context.active_object; hatch.name = "Bed_RearHatch"
hatch.scale = (1.28, 0.10, 0.64); bpy.ops.object.transform_apply(scale=True)
finish_part(hatch, 0.015); hatch.data.materials.append(mat_dark); hatch.parent = hatch_piv; objs.append(hatch)

# Armored Glass Top Viewport Window (replaced with transparent glass shader in Godot!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.85, 0.84))
glass_vp = bpy.context.active_object; glass_vp.name = "Bed_GlassViewport"
glass_vp.scale = (0.76, 1.28, 0.04); bpy.ops.object.transform_apply(scale=True)
glass_vp.data.materials.append(mat_ore); glass_vp.parent = bed_pivot; objs.append(glass_vp)

# Dark Iridescent Obsidian-Violet Root-Matter Mass inside the Containment Vault!
mat_root_fill = bpy.data.materials.new(name="Harv_RootSubstance")
mat_root_fill.use_nodes = True
bsdf_rf = mat_root_fill.node_tree.nodes.get("Principled BSDF")
bsdf_rf.inputs["Base Color"].default_value = (0.06, 0.04, 0.09, 1.0)
bsdf_rf.inputs["Metallic"].default_value = 0.55
bsdf_rf.inputs["Roughness"].default_value = 0.28
bsdf_rf.inputs["Emission Color"].default_value = (0.34, 0.14, 0.68, 1.0)
bsdf_rf.inputs["Emission Strength"].default_value = 1.15

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.58, location=(0, 0.84, 0.14))
ore_mound = bpy.context.active_object; ore_mound.name = "Harvester_CrystalFill"
ore_mound.scale = (1.02, 1.44, 0.56); bpy.ops.object.transform_apply(scale=True)
ore_mound.data.materials.append(mat_root_fill); ore_mound.parent = bed_pivot; objs.append(ore_mound)
# 5. ROOF-MOUNTED ROTATING DUAL MINING LASER TURRET ON TOP OF THE DRIVER'S CAB
bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.38, depth=0.14, location=(0, 1.05, 1.38))
ring_base = bpy.context.active_object; ring_base.name = "Harv_TurretRingBase"
ring_base.data.materials.append(mat_dark); objs.append(ring_base)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 1.05, 1.46))
turret_piv = bpy.context.active_object; turret_piv.name = "Harvester_LaserTurret"; objs.append(turret_piv)

# Armored Turret Housing + Top Capacitor Coils
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.04, 0.22))
t_head = bpy.context.active_object; t_head.name = "Harv_TurretHousing"
t_head.scale = (0.76, 0.72, 0.36); bpy.ops.object.transform_apply(scale=True)
finish_part(t_head, 0.025); t_head.data.materials.append(mat_metal)
t_head.parent = turret_piv; objs.append(t_head)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.10, 0.42))
t_cap = bpy.context.active_object; t_cap.name = "Harv_TurretBlueCap"
t_cap.scale = (0.58, 0.52, 0.12); bpy.ops.object.transform_apply(scale=True)
finish_part(t_cap, 0.015); t_cap.data.materials.append(mat_blue)
t_cap.parent = turret_piv; objs.append(t_cap)

# Twin Heavy Mining Laser Barrels + Cooling Shrouds + Glowing Emitter Lenses
for side, sx in [("L", -0.26), ("R", 0.26)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.075, depth=0.92, location=(sx, 0.56, 0.22), rotation=(math.radians(90), 0, 0))
    brl = bpy.context.active_object; brl.name = f"Harv_LaserBarrel_{side}"
    brl.data.materials.append(mat_rim); brl.parent = turret_piv; objs.append(brl)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.36, 0.22))
    shroud = bpy.context.active_object; shroud.name = f"Harv_BarrelShroud_{side}"
    shroud.scale = (0.18, 0.44, 0.18); bpy.ops.object.transform_apply(scale=True)
    finish_part(shroud, 0.015); shroud.data.materials.append(mat_gold)
    shroud.parent = turret_piv; objs.append(shroud)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.068, location=(sx, 1.03, 0.22))
    lens = bpy.context.active_object; lens.name = f"Harv_LaserLens_{side}"
    lens.data.materials.append(mat_glow); lens.parent = turret_piv; objs.append(lens)

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(sx, 1.06, 0.22))
    sock = bpy.context.active_object; sock.name = f"Socket_Laser_{side}"
    sock.parent = turret_piv; objs.append(sock)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(unit_dir, "exotic_harvester.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Upgraded Exotic Harvester with thick rimmed tires & roof dual-laser turret exported!")