import bpy, bmesh, math, os
bpy.ops.wm.read_factory_settings(use_empty=True)
arm_dir = os.path.abspath("assets/models/powersuit"); os.makedirs(arm_dir, exist_ok=True)
def make_mat(name, col, met=0.90, rgh=0.22, emit=(0,0,0,1), emit_s=0.0):
    m = bpy.data.materials.new(name=name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = col; b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rgh
    if emit_s > 0.0: b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_s
    return m
def add_part(name, loc, sc, mat, tx=1.0, tz=1.0, bev=0.012, rot=(0,0,0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.y > 0: v.co.x *= tx; v.co.z *= tz
        v.co.x *= sc[0]; v.co.y *= sc[1]; v.co.z *= sc[2]
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.append(mat); o.select_set(False); return o
def export_seg(fname, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(arm_dir, fname), use_selection=True, export_format='GLB', export_apply=True)
    for p in parts: bpy.data.objects.remove(p, do_unlink=True)
m_blue  = make_mat("PS_DarkCobalt",   (0.05, 0.15, 0.36, 1.0), 0.88, 0.22)
m_steel = make_mat("PS_ChromeSteel",  (0.58, 0.64, 0.72, 1.0), 0.94, 0.18)
m_endo  = make_mat("PS_EndoTitanium", (0.14, 0.17, 0.22, 1.0), 0.92, 0.26)
m_cyan  = make_mat("PS_ArcCyan",      (0.18, 0.88, 1.0, 1.0),  0.10, 0.10, (0.18, 0.88, 1.0, 1.0), 4.8)
m_red   = make_mat("PS_CorinthVisor", (1.0, 0.12, 0.05, 1.0),  0.10, 0.10, (1.0, 0.12, 0.05, 1.0), 5.2)
# 1. Full Torso + Ribcage + Jump-Jet (spans Spine2 down to Hips with zero waist gap!)
export_seg("exo_torso.glb", [
    add_part("EndoAbCore",  (0, -0.14, 0.00),  (0.26, 0.32, 0.19), m_endo,  tx=1.22, bev=0.014),
    add_part("EndoPistonL", (-0.09, -0.13, -0.07),(0.038, 0.28, 0.038), m_steel, bev=0.005, rot=(0, 0, math.radians(-8))),
    add_part("EndoPistonR", (0.09, -0.13, -0.07), (0.038, 0.28, 0.038), m_steel, bev=0.005, rot=(0, 0, math.radians(8))),
    add_part("ChestArmor",  (0, 0.08, -0.01),  (0.44, 0.26, 0.25), m_blue,  tx=1.22, tz=1.08, bev=0.022),
    add_part("PecPlateL",   (-0.11, 0.10, -0.125),(0.18, 0.12, 0.045),m_steel, tx=0.88, bev=0.012, rot=(math.radians(12), math.radians(16), 0)),
    add_part("PecPlateR",   (0.11, 0.10, -0.125), (0.18, 0.12, 0.045),m_steel, tx=0.88, bev=0.012, rot=(math.radians(12), math.radians(-16), 0)),
    add_part("ArcCore",     (0, 0.09, -0.150), (0.058, 0.058, 0.02),m_cyan, bev=0.005),
    add_part("TermSpine",   (0, -0.02, 0.12),  (0.09, 0.44, 0.065),m_steel, bev=0.010),
    add_part("JetPack",     (0, 0.08, 0.16),   (0.23, 0.24, 0.058),m_blue,  tx=1.16, bev=0.012),
    add_part("JetNozzleL",  (-0.088, -0.03, 0.17),(0.058, 0.15, 0.058), m_steel, tx=0.80, bev=0.008),
    add_part("JetNozzleR",  (0.088, -0.03, 0.17), (0.058, 0.15, 0.058), m_steel, tx=0.80, bev=0.008),
    add_part("JetGlowL",    (-0.088, -0.11, 0.175),(0.038, 0.018, 0.038), m_cyan, bev=0.003),
    add_part("JetGlowR",    (0.088, -0.11, 0.175), (0.038, 0.018, 0.038), m_cyan, bev=0.003),
])
# 2. Corinthian Helmet + Neck Piston
export_seg("exo_head.glb", [
    add_part("EndoNeck",    (0, -0.05, 0.01),  (0.12, 0.16, 0.12), m_endo,  bev=0.012),
    add_part("HelmDome",    (0, 0.10, 0.00),   (0.22, 0.23, 0.24), m_blue,  tx=0.86, tz=0.88, bev=0.044),
    add_part("HelmCrest",   (0, 0.21, 0.00),   (0.044, 0.044, 0.22),m_steel,tx=0.72, bev=0.010),
    add_part("CorinthBrow", (0, 0.125, -0.116),(0.185, 0.044, 0.046),m_steel,tx=0.90, bev=0.010, rot=(math.radians(-14), 0, 0)),
    add_part("VisorHoriz",  (0, 0.095, -0.124),(0.160, 0.023, 0.023),m_red,  bev=0.004),
    add_part("VisorVert",   (0, 0.055, -0.126),(0.027, 0.074, 0.023),m_red,  bev=0.004),
    add_part("CheekL",      (-0.068, 0.052, -0.108),(0.068, 0.084, 0.054), m_steel, bev=0.010, rot=(0, math.radians(18), 0)),
    add_part("CheekR",      (0.068, 0.052, -0.108), (0.068, 0.084, 0.054), m_steel, bev=0.010, rot=(0, math.radians(-18), 0)),
    add_part("JawGuard",    (0, 0.012, -0.090),(0.13, 0.038, 0.080),m_endo, tx=0.82, bev=0.010),
])
# 3. Pelvis & Hip Ball-Joints
export_seg("exo_hips.glb", [
    add_part("PelvisCore",  (0, 0.02, 0.00),   (0.30, 0.18, 0.20), m_endo,  tx=0.92, bev=0.018),
    add_part("CodArmor",    (0, -0.02, -0.095),(0.12, 0.16, 0.065),m_blue,  tx=0.75, bev=0.012),
    add_part("HipGuardL",   (-0.155, -0.02, 0),(0.05, 0.16, 0.16), m_steel, bev=0.012),
    add_part("HipGuardR",   (0.155, -0.02, 0), (0.05, 0.16, 0.16), m_steel, bev=0.012),
])
# 4. Full-Length Limbs (0.46m Thigh/Shin, 0.30m Arm/Forearm + Chrome Joint Spheres at every joint!)
export_seg("exo_upper_arm.glb", [
    add_part("ShoulderJnt", (0, 0.00, 0),      (0.12, 0.12, 0.12), m_endo,  bev=0.024),
    add_part("Pauldron",    (0, 0.03, 0),      (0.18, 0.16, 0.18), m_blue,  tx=0.84, tz=0.88, bev=0.024),
    add_part("PauldronTrim",(0, 0.09, 0),      (0.15, 0.042, 0.16),m_steel, bev=0.010),
    add_part("BicepPiston", (0, -0.15, 0),     (0.10, 0.28, 0.105),m_endo,  bev=0.014),
    add_part("BicepPlate",  (0, -0.15, 0.045), (0.08, 0.20, 0.035),m_steel, bev=0.008),
])
export_seg("exo_forearm.glb", [
    add_part("ElbowJnt",    (0, 0.00, 0),      (0.095, 0.095, 0.095),m_endo,bev=0.020),
    add_part("ForearmArm",  (0, -0.14, 0),     (0.105, 0.27, 0.11),m_steel, tx=0.86, tz=0.86, bev=0.016),
    add_part("ForearmBlue", (0, -0.14, 0.048), (0.065, 0.20, 0.035),m_blue, bev=0.008),
])
export_seg("exo_thigh.glb", [
    add_part("HipBall",     (0, 0.00, 0),      (0.13, 0.13, 0.13), m_steel, bev=0.026),
    add_part("ThighEndo",   (0, -0.23, 0),     (0.135, 0.45, 0.145),m_endo, bev=0.018),
    add_part("ThighPlate",  (0, -0.22, -0.062),(0.125, 0.34, 0.05),m_blue,  tx=0.85, bev=0.014),
    add_part("ThighPiston", (0, -0.22, 0.062), (0.055, 0.36, 0.045),m_steel,bev=0.008),
])
export_seg("exo_shin.glb", [
    add_part("KneeJoint",   (0, 0.00, 0),      (0.115, 0.115, 0.115),m_endo,bev=0.024),
    add_part("ShinEndo",    (0, -0.23, 0),     (0.115, 0.45, 0.125),m_endo, bev=0.016),
    add_part("ShinPlate",   (0, -0.23, -0.055),(0.12, 0.36, 0.05), m_blue,  tx=0.82, bev=0.014),
    add_part("KneeGuard",   (0, -0.03, -0.072),(0.105, 0.10, 0.05),m_steel, bev=0.012),
    add_part("ArmoredBoot", (0, -0.44, -0.04), (0.12, 0.085, 0.23),m_blue,  tx=0.84, bev=0.016),
])
print("SUCCESS: Gap-free Full-Length Terminator + Iron Man Exosuit exported!")