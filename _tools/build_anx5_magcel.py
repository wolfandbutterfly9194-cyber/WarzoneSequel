import bpy, bmesh, math, os
bpy.ops.wm.read_factory_settings(use_empty=True)
wpn_dir = os.path.abspath("assets/models/weapons"); os.makedirs(wpn_dir, exist_ok=True)
def make_mat(name, col, met=0.80, rgh=0.28, emit=(0,0,0,1), emit_s=0.0, alpha=1.0):
    m = bpy.data.materials.new(name=name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = col; b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rgh
    if emit_s > 0.0: b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha; m.blend_method = 'BLEND'
    return m
def add_box(name, loc, sc, mat, bev=0.004, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = sc
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    if bev > 0.0:
        md = o.modifiers.new(name="Bevel", type='BEVEL'); md.width = bev; md.segments = 2
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(mat); return o
m_dark = make_mat("ANX_CarbonPolymer", (0.09, 0.10, 0.12, 1.0), 0.35, 0.42)
m_ti   = make_mat("ANX_TitaniumUpper", (0.44, 0.47, 0.52, 1.0), 0.88, 0.24)
m_brl  = make_mat("ANX_BarrelSteel",   (0.22, 0.25, 0.30, 1.0), 0.92, 0.20)
m_cyan = make_mat("ANX_MagCelGlow",    (0.18, 0.72, 1.00, 1.0), 0.10, 0.12, (0.18, 0.75, 1.0, 1.0), 4.2)
m_mag  = make_mat("ANX_SmokedMag",     (0.12, 0.14, 0.17, 1.0), 0.15, 0.18, (0,0,0,1), 0.0, 0.68)
objs = []
# Origin (0,0,0) is centered in the Pistol Grip! Forward barrel points along +Y in Blender (-> -Z in Godot)
objs.append(add_box("ANX_PistolGrip", (0, -0.015, -0.035), (0.034, 0.052, 0.115), m_dark, 0.005, (math.radians(-16), 0, 0)))
objs.append(add_box("ANX_LowerRecv",  (0, 0.055, 0.022),   (0.038, 0.175, 0.056), m_dark, 0.004))
objs.append(add_box("ANX_UpperRecv",  (0, 0.065, 0.068),   (0.040, 0.195, 0.044), m_ti,   0.005))
objs.append(add_box("ANX_TopRailRec", (0, 0.065, 0.094),   (0.022, 0.190, 0.010), m_dark, 0.002))
objs.append(add_box("ANX_ChargeBar",  (0, 0.055, 0.072),   (0.042, 0.085, 0.012), m_cyan, 0.001))
# Angled Smoked Magazine + Blue Charge Cells
objs.append(add_box("ANX_Magazine",   (0, 0.105, -0.055),  (0.028, 0.062, 0.145), m_mag,  0.003, (math.radians(10), 0, 0)))
objs.append(add_box("ANX_MagCells",   (0, 0.082, -0.062),  (0.030, 0.010, 0.095), m_cyan, 0.001, (math.radians(10), 0, 0)))
# Skeletonized Tactical Stock & Buffer Tube (-Y)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.015, depth=0.14, location=(0, -0.10, 0.068), rotation=(math.radians(90), 0, 0))
bt = bpy.context.active_object; bt.name = "ANX_BufferTube"; bt.data.materials.append(m_brl); objs.append(bt)
objs.append(add_box("ANX_StockTop",   (0, -0.165, 0.068),  (0.032, 0.145, 0.034), m_dark, 0.004))
objs.append(add_box("ANX_StockButt",  (0, -0.225, 0.022),  (0.034, 0.028, 0.115), m_dark, 0.004))
objs.append(add_box("ANX_StockStrut", (0, -0.175, 0.005),  (0.022, 0.110, 0.020), m_dark, 0.003, (math.radians(-26), 0, 0)))
# Extended Twin-Rail Magnetic Shroud (Split Top & Bottom Rails) + Longer Heavy Barrel!
objs.append(add_box("ANX_ShroudTop",  (0, 0.345, 0.082),   (0.042, 0.365, 0.026), m_dark, 0.004))
objs.append(add_box("ANX_ShroudBot",  (0, 0.335, 0.028),   (0.042, 0.345, 0.028), m_dark, 0.004))
objs.append(add_box("ANX_ShroudCol",  (0, 0.178, 0.056),   (0.044, 0.038, 0.072), m_ti,   0.004))
for vi in range(5):
    objs.append(add_box(f"ANX_SideGlow_{vi}", (0, 0.23 + vi * 0.058, 0.082), (0.044, 0.032, 0.008), m_cyan, 0.001))
bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.013, depth=0.44, location=(0, 0.385, 0.056), rotation=(math.radians(90), 0, 0))
brl = bpy.context.active_object; brl.name = "ANX_ExtendedBarrel"; brl.data.materials.append(m_brl); objs.append(brl)
objs.append(add_box("ANX_MuzzleBrake",(0, 0.615, 0.056),   (0.028, 0.046, 0.030), m_ti,   0.003))
# Crackling Blue Magnetic Coil Arcs along the Exposed Barrel Channel + Flip-Up Sights
for ai, ang in enumerate([-18, 14, -12, 16]):
    objs.append(add_box(f"ANX_MagArc_{ai}", (0, 0.24 + ai * 0.075, 0.056), (0.018, 0.072, 0.012), m_cyan, 0.001, (0, math.radians(ang), math.radians(ang))))
for sy in (0.01, 0.50):
    objs.append(add_box(f"ANX_Sight_{sy}", (0, sy, 0.106), (0.020, 0.026, 0.018), m_dark, 0.002))
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(wpn_dir, "anx5_magcel.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Extended-barrel ANX-5 MagCel Assault Rifle exported!")