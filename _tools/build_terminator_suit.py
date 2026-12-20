import bpy, bmesh, math, os
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="assets/animations/X Bot.fbx")
arm = None
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE': arm = o
    elif o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
# Apply arm's FBX 90-deg X rotation & 0.01 scale FIRST so arm is true upright meters (Z-up in Blender -> Y-up in Godot)!
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
arm.select_set(False)
for b in arm.data.bones: b.name = b.name.replace(":", "_")
def make_mat(name, col, met=0.90, rgh=0.22, emit=(0,0,0,1), emit_s=0.0):
    m = bpy.data.materials.new(name=name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = col; b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rgh
    if emit_s > 0.0: b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_s
    return m
m_blue  = make_mat("PS_DarkCobalt",   (0.05, 0.15, 0.36, 1.0), 0.88, 0.22)
m_steel = make_mat("PS_ChromeSteel",  (0.58, 0.64, 0.72, 1.0), 0.94, 0.18)
m_endo  = make_mat("PS_EndoTitanium", (0.14, 0.17, 0.22, 1.0), 0.92, 0.26)
m_cyan  = make_mat("PS_ArcCyan",      (0.18, 0.88, 1.0, 1.0),  0.10, 0.10, (0.18, 0.88, 1.0, 1.0), 4.8)
m_red   = make_mat("PS_CorinthVisor", (1.0, 0.12, 0.05, 1.0),  0.10, 0.10, (1.0, 0.12, 0.05, 1.0), 5.2)
skinned_parts = []
# In upright Blender space (after transform_apply): X = left/right, Y = back(+)/front(-), Z = up(+)!
# Convert Mixamo cm coords (x, y_up, z_fwd) -> Blender upright meters: (x*0.01, -z_fwd*0.01, y_up*0.01)
def add_part(name, bone_name, mix_cm, size_cm, mat, tx=1.0, tz=1.0, bev=1.2, rot_deg=(0,0,0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.z > 0: v.co.x *= tx; v.co.y *= tz
        v.co.x *= size_cm[0]*0.01; v.co.y *= size_cm[2]*0.01; v.co.z *= size_cm[1]*0.01
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev*0.01, segments=2, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.parent = arm; o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (mix_cm[0]*0.01, -mix_cm[2]*0.01, mix_cm[1]*0.01)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    vg = o.vertex_groups.new(name=bone_name.replace(":", "_"))
    vg.add([v.index for v in o.data.vertices], 1.0, 'REPLACE')
    mod = o.modifiers.new(name="Armature", type='ARMATURE'); mod.object = arm
    o.data.materials.append(mat); skinned_parts.append(o)
# 1. Torso, Abdomen Pistons, Chest Cuirass & Jump-Jet (exact bone positions in upright meters!)
add_part("EndoAbCore",  "mixamorig_Spine1", (0, 124, 0),    (25, 22, 18), m_endo, tx=1.18, bev=1.4)
add_part("EndoPistonL", "mixamorig_Spine1", (-8, 124, 6),   (3.5, 20, 3.5), m_steel, bev=0.5, rot_deg=(0, 8, 0))
add_part("EndoPistonR", "mixamorig_Spine1", (8, 124, 6),    (3.5, 20, 3.5), m_steel, bev=0.5, rot_deg=(0, -8, 0))
add_part("ChestArmor",  "mixamorig_Spine2", (0, 141, -1),   (42, 22, 24), m_blue, tx=1.22, tz=1.08, bev=2.0)
add_part("PecPlateL",   "mixamorig_Spine2", (10.5, 143, 10),(16, 11, 4.5), m_steel, tx=0.88, bev=1.2, rot_deg=(12, 0, -16))
add_part("PecPlateR",   "mixamorig_Spine2", (-10.5, 143, 10),(16, 11, 4.5),m_steel, tx=0.88, bev=1.2, rot_deg=(12, 0, 16))
add_part("ArcCore",     "mixamorig_Spine2", (0, 142, 12.5), (5.5, 5.5, 2.0), m_cyan, bev=0.5)
add_part("TermSpine",   "mixamorig_Spine2", (0, 134, -13),  (8.5, 34, 6.0), m_steel, bev=1.0)
add_part("JetPack",     "mixamorig_Spine2", (0, 141, -17),  (22, 22, 5.5), m_blue, tx=1.16, bev=1.2)
add_part("JetNozzleL",  "mixamorig_Spine2", (8.5, 130, -18), (5.5, 14, 5.5), m_steel, tx=0.80, bev=0.8)
add_part("JetNozzleR",  "mixamorig_Spine2", (-8.5, 130, -18),(5.5, 14, 5.5), m_steel, tx=0.80, bev=0.8)
add_part("JetGlowL",    "mixamorig_Spine2", (8.5, 122.5, -18.5),(3.6, 1.6, 3.6), m_cyan, bev=0.3)
add_part("JetGlowR",    "mixamorig_Spine2", (-8.5, 122.5, -18.5),(3.6, 1.6, 3.6), m_cyan, bev=0.3)
# 2. Corinthian Greek T-Visor Helmet + Neck
add_part("EndoNeck",    "mixamorig_Neck",   (0, 155, -2.5), (11, 13, 11), m_endo, bev=1.0)
add_part("HelmDome",    "mixamorig_Head",   (0, 171, -1.5), (21, 22, 23), m_blue, tx=0.86, tz=0.88, bev=4.2)
add_part("HelmCrest",   "mixamorig_Head",   (0, 181.5, -1.5),(4.2, 4.2, 21), m_steel, tx=0.72, bev=1.0)
add_part("CorinthBrow", "mixamorig_Head",   (0, 173.5, 9.8),(18, 4.2, 4.5), m_steel, tx=0.90, bev=1.0, rot_deg=(-14, 0, 0))
add_part("VisorHoriz",  "mixamorig_Head",   (0, 170.5, 10.6),(15.5, 2.2, 2.2), m_red, bev=0.4)
add_part("VisorVert",   "mixamorig_Head",   (0, 166.5, 10.8),(2.6, 7.2, 2.2), m_red, bev=0.4)
add_part("CheekL",      "mixamorig_Head",   (6.5, 166.2, 9.0),(6.6, 8.2, 5.2), m_steel, bev=1.0, rot_deg=(0, 0, 18))
add_part("CheekR",      "mixamorig_Head",   (-6.5, 166.2, 9.0),(6.6, 8.2, 5.2), m_steel, bev=1.0, rot_deg=(0, 0, -18))
add_part("JawGuard",    "mixamorig_Head",   (0, 162.2, 7.2),(12.5, 3.6, 7.8), m_endo, tx=0.82, bev=1.0)
# 3. Pelvis, Arms & Legs
add_part("PelvisCore",  "mixamorig_Hips",   (0, 106, 1.0),  (28, 15, 18), m_endo, tx=0.90, bev=1.6)
add_part("CodArmor",    "mixamorig_Hips",   (0, 104, 9.5),  (11, 14, 6.0), m_blue, tx=0.75, bev=1.2)
add_part("HipGuardL",   "mixamorig_Hips",   (14.5, 104, 1.0),(4.5, 14, 14), m_steel, bev=1.0)
add_part("HipGuardR",   "mixamorig_Hips",   (-14.5, 104, 1.0),(4.5, 14, 14), m_steel, bev=1.0)
for side, sx, b_arm, b_fa, b_hd in [("L", 1, "mixamorig_LeftArm", "mixamorig_LeftForeArm", "mixamorig_LeftHand"), ("R", -1, "mixamorig_RightArm", "mixamorig_RightForeArm", "mixamorig_RightHand")]:
    add_part(f"ShoulderJnt_{side}", b_arm, (sx*16, 144, -5.5), (12, 12, 12), m_endo, bev=2.2)
    add_part(f"Pauldron_{side}",    b_arm, (sx*18, 147, -5.5), (17, 15, 17), m_blue, tx=0.84, tz=0.88, bev=2.2)
    add_part(f"PauldronRim_{side}", b_arm, (sx*18, 153, -5.5), (14, 4.0, 15), m_steel, bev=1.0)
    add_part(f"BicepEndo_{side}",   b_arm, (sx*29, 144, -5.5), (26, 9.5, 10), m_endo, bev=1.2)
    add_part(f"ElbowJnt_{side}",    b_fa,  (sx*43, 144, -5.5), (9.5, 9.5, 9.5), m_endo, bev=1.8)
    add_part(f"ForearmArm_{side}",  b_fa,  (sx*57, 144, -5.5), (26, 10.5, 11), m_steel, bev=1.4)
    add_part(f"ForearmBlue_{side}", b_fa,  (sx*57, 144, -10.2),(20, 6.5, 3.5), m_blue, bev=0.7)
    add_part(f"GauntletHand_{side}",b_hd,  (sx*76, 144, -5.5), (10, 5.5, 9.0), m_endo, bev=1.0)
for side, sx, b_up, b_lo, b_ft in [("L", 1, "mixamorig_LeftUpLeg", "mixamorig_LeftLeg", "mixamorig_LeftFoot"), ("R", -1, "mixamorig_RightUpLeg", "mixamorig_RightLeg", "mixamorig_RightFoot")]:
    add_part(f"HipBall_{side}",     b_up, (sx*8.2, 97.5, 0),   (12.5, 12.5, 12.5), m_steel, bev=2.4)
    add_part(f"ThighEndo_{side}",   b_up, (sx*8.2, 75.5, 0),   (13.5, 43, 14.5), m_endo, bev=1.8)
    add_part(f"ThighPlate_{side}",  b_up, (sx*8.2, 76.0, 6.2), (12.5, 33, 4.8), m_blue, tx=0.85, bev=1.4)
    add_part(f"KneeJoint_{side}",   b_lo, (sx*8.2, 53.1, 0.3), (11.5, 11.5, 11.5), m_endo, bev=2.2)
    add_part(f"ShinEndo_{side}",    b_lo, (sx*8.2, 31.0, -1.2),(11.5, 43, 12.5), m_endo, bev=1.6)
    add_part(f"ShinPlate_{side}",   b_lo, (sx*8.2, 31.0, 4.2), (12.0, 35, 4.8), m_blue, tx=0.82, bev=1.4)
    add_part(f"KneeGuard_{side}",   b_lo, (sx*8.2, 50.5, 6.5), (10.5, 9.5, 4.8), m_steel, bev=1.2)
    add_part(f"ArmoredBoot_{side}", b_ft, (sx*8.2, 4.5, 5.5),  (12.0, 8.8, 24.0), m_blue, tx=0.84, bev=1.6)
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for p in skinned_parts: p.select_set(True)
os.makedirs("assets/models/powersuit", exist_ok=True)
bpy.ops.export_scene.gltf(filepath="assets/models/powersuit/terminator_exosuit.glb", use_selection=True, export_format='GLB', export_skins=True)
print("SUCCESS: Upright 1.85m Terminator + Iron Man Exosuit exported!")