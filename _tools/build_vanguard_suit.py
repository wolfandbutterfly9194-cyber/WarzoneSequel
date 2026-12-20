import bpy, bmesh, math, os
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="assets/animations/X Bot.fbx")
arm = None
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE': arm = o
    elif o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
arm.select_set(False)
for b in arm.data.bones: b.name = b.name.replace(":", "_")
def make_mat(name, col, met=0.85, rgh=0.22, emit=(0,0,0,1), emit_s=0.0):
    m = bpy.data.materials.new(name=name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = col; b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rgh
    if emit_s > 0.0: b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_s
    return m
m_white = make_mat("VG_PearlArmor",   (0.86, 0.89, 0.93, 1.0), 0.35, 0.20)
m_gun   = make_mat("VG_ChromeFrame",  (0.16, 0.19, 0.24, 1.0), 0.94, 0.16)
m_suit  = make_mat("VG_CarbonRib",    (0.06, 0.07, 0.09, 1.0), 0.25, 0.52)
m_cyan  = make_mat("VG_PlasmaCyan",   (0.18, 0.90, 1.00, 1.0), 0.10, 0.10, (0.18, 0.92, 1.0, 1.0), 5.2)
skinned = []
def add_shell(name, bone, mix_cm, size_cm, mat, tx=1.0, ty=1.0, arch=0.0, bev=1.6, segs=3, rot_deg=(0,0,0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > 0: v.co.x *= tx; v.co.y *= ty
        if arch != 0.0: v.co.y += arch * (1.0 - min(1.0, (v.co.x * 2.0)**2))
        v.co.x *= size_cm[0]*0.01; v.co.y *= size_cm[2]*0.01; v.co.z *= size_cm[1]*0.01
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev*0.01, segments=segs, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.parent = arm; o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (mix_cm[0]*0.01, -mix_cm[2]*0.01, mix_cm[1]*0.01)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    vg = o.vertex_groups.new(name=bone); vg.add([v.index for v in o.data.vertices], 1.0, 'REPLACE')
    mod = o.modifiers.new(name="Armature", type='ARMATURE'); mod.object = arm
    o.data.materials.append(mat); skinned.append(o)
# 1. Sleek Aerodynamic Visor Helmet (Dark Chrome Dome + Pearl Cheek/Brow Frame + Cyan Slits)
add_shell("NeckCore",     "mixamorig_Neck",   (0, 155, -2.2), (11.5, 13, 12), m_suit, bev=2.2)
add_shell("NeckCollar",   "mixamorig_Neck",   (0, 151.5, -1.5),(25, 4.5, 22), m_white, tx=0.92, bev=1.5)
add_shell("HelmVisorCore","mixamorig_Head",   (0, 171, 0.2),  (19.5, 22.5, 22.5), m_gun, tx=0.84, ty=0.86, arch=-1.8, bev=5.2, segs=4)
add_shell("HelmCrown",    "mixamorig_Head",   (0, 174.5, -2.2),(21.5, 18.0, 22.0), m_white, tx=0.82, ty=0.85, bev=4.5, segs=3)
add_shell("HelmBrow",     "mixamorig_Head",   (0, 176.5, 8.2), (16.5, 3.8, 6.5), m_white, tx=0.85, bev=1.4, rot_deg=(-18, 0, 0))
add_shell("HelmCheekL",   "mixamorig_Head",   (7.6, 166.5, 4.2),(5.2, 11.5, 11.5), m_white, bev=1.8, rot_deg=(10, 0, -14))
add_shell("HelmCheekR",   "mixamorig_Head",   (-7.6, 166.5, 4.2),(5.2, 11.5, 11.5), m_white, bev=1.8, rot_deg=(10, 0, 14))
add_shell("HelmChin",     "mixamorig_Head",   (0, 161.2, 7.6), (11.0, 4.2, 7.5), m_gun, tx=0.78, bev=1.4)
add_shell("VisorGlowL",   "mixamorig_Head",   (5.6, 169.5, 9.6), (1.4, 7.5, 1.8), m_cyan, bev=0.3, rot_deg=(-12, 0, -14))
add_shell("VisorGlowR",   "mixamorig_Head",   (-5.6, 169.5, 9.6),(1.4, 7.5, 1.8), m_cyan, bev=0.3, rot_deg=(-12, 0, 14))
# 2. Broad V-Tapered Chest Cuirass, 4-Segment Interlocking Abs & Spinal Vertebrae (Back View!)
add_shell("TorsoCore",    "mixamorig_Spine2", (0, 138, -1.2),  (32, 24, 21), m_suit, tx=1.18, bev=3.2)
add_shell("ChestWhite",   "mixamorig_Spine2", (0, 143.5, 1.5), (39, 14.5, 22), m_white, tx=1.14, arch=-2.0, bev=2.6)
add_shell("SternumDark",  "mixamorig_Spine2", (0, 143.0, 10.6),(16, 11.5, 4.2), m_gun, tx=0.75, bev=1.2, rot_deg=(-12, 0, 0))
add_shell("ChestCyanL",   "mixamorig_Spine2", (11.5, 139.0, 9.5),(8.5, 1.6, 2.2), m_cyan, bev=0.3, rot_deg=(0, 18, -15))
add_shell("ChestCyanR",   "mixamorig_Spine2", (-11.5, 139.0, 9.5),(8.5, 1.6, 2.2), m_cyan, bev=0.3, rot_deg=(0, -18, 15))
for ai, ay in enumerate([132.5, 128.0, 123.5, 119.0]):
    w_ab = 23.0 - ai * 1.4
    add_shell(f"AbPlate_{ai}", "mixamorig_Spine1", (0, ay, 8.2), (w_ab, 3.8, 5.2), m_white, tx=0.92, arch=-1.2, bev=1.1)
    add_shell(f"AbRib_{ai}",   "mixamorig_Spine1", (0, ay, 0.5), (w_ab+3.5, 3.6, 17.5), m_suit, bev=1.2)
for si, sy in enumerate([145.5, 140.5, 135.5, 130.5, 125.5, 120.5]):
    sw = 25.0 - si * 1.8
    add_shell(f"SpineWing_{si}", "mixamorig_Spine2" if si < 3 else "mixamorig_Spine1", (0, sy, -11.5), (sw, 4.2, 5.2), m_white, tx=0.86, arch=1.4, bev=1.1)
    add_shell(f"SpineCore_{si}", "mixamorig_Spine2" if si < 3 else "mixamorig_Spine1", (0, sy, -13.2), (7.5, 3.6, 3.6), m_gun, bev=0.8)
    if si < 4:
        add_shell(f"SpineGlow_{si}", "mixamorig_Spine2" if si < 3 else "mixamorig_Spine1", (0, sy, -14.5), (4.2, 1.5, 1.6), m_cyan, bev=0.3)
# 3. Pelvis & Hip Armor Plates
add_shell("PelvisCore",   "mixamorig_Hips",   (0, 108, 0.5),   (27, 15, 19), m_suit, tx=0.92, bev=2.8)
add_shell("PelvisWhite",  "mixamorig_Hips",   (0, 106, 7.8),   (15, 13, 6.5), m_white, tx=0.72, arch=-1.0, bev=1.6)
add_shell("PelvisRear",   "mixamorig_Hips",   (0, 111, -8.8),  (25, 6.5, 5.5), m_white, tx=0.88, arch=1.2, bev=1.4)
add_shell("HipFinL",      "mixamorig_Hips",   (14.5, 108, 0.5),(4.2, 12, 14), m_white, bev=1.2, rot_deg=(0, 12, 0))
add_shell("HipFinR",      "mixamorig_Hips",   (-14.5, 108, 0.5),(4.2, 12, 14), m_white, bev=1.2, rot_deg=(0, -12, 0))
# 4. Arms, Signature Floating Plasma Shoulder Fins & Forearm Gauntlets
for side, sx, b_arm, b_fa, b_hd in [("L", 1, "mixamorig_LeftArm", "mixamorig_LeftForeArm", "mixamorig_LeftHand"), ("R", -1, "mixamorig_RightArm", "mixamorig_RightForeArm", "mixamorig_RightHand")]:
    add_shell(f"ShCap_{side}",    b_arm, (sx*18.5, 146.5, -5.5), (14, 13, 15), m_white, tx=0.85, bev=2.6)
    add_shell(f"ShEmitter_{side}",b_arm, (sx*22.5, 148.5, -5.5), (3.5, 10, 10), m_cyan, bev=0.8, rot_deg=(0, sx*22, 0))
    add_shell(f"ShWingFin_{side}",b_arm, (sx*26.5, 151.0, -6.5), (5.5, 18.5, 15.5), m_gun, tx=0.75, bev=1.6, rot_deg=(-12, sx*24, 0))
    add_shell(f"BicepSuit_{side}",b_arm, (sx*29.5, 144.0, -5.5), (25, 10.5, 11.0), m_suit, bev=2.2)
    add_shell(f"BicepArm_{side}", b_arm, (sx*30.0, 144.5, -1.5), (18, 9.5, 5.2), m_white, bev=1.3)
    add_shell(f"ElbowGun_{side}", b_fa,  (sx*43.5, 144.0, -5.5), (10, 10.5, 11), m_gun, bev=2.0)
    add_shell(f"ForearmG_{side}", b_fa,  (sx*57.5, 144.0, -5.5), (25, 11.2, 11.8), m_gun, bev=2.0)
    add_shell(f"ForearmW_{side}", b_fa,  (sx*58.0, 144.5, -10.2),(21, 7.5, 4.2), m_white, bev=1.1)
    add_shell(f"ForearmC_{side}", b_fa,  (sx*58.0, 144.5, -12.0),(12, 1.4, 1.4), m_cyan, bev=0.3)
    add_shell(f"HandG_{side}",    b_hd,  (sx*76.0, 144.0, -5.5), (10.5, 5.8, 9.5), m_white, bev=1.4)
# 5. Sculpted Thigh Armor, Knee Guards, Calves & Articulated Armored Boots
for side, sx, b_up, b_lo, b_ft in [("L", 1, "mixamorig_LeftUpLeg", "mixamorig_LeftLeg", "mixamorig_LeftFoot"), ("R", -1, "mixamorig_RightUpLeg", "mixamorig_RightLeg", "mixamorig_RightFoot")]:
    add_shell(f"ThighSuit_{side}",b_up, (sx*8.5, 75.5, 0.0),   (14.5, 43, 15.5), m_suit, bev=3.2)
    add_shell(f"ThighF_{side}",   b_up, (sx*8.8, 76.5, 6.2),   (12.2, 35, 5.2), m_white, tx=0.84, arch=-1.0, bev=1.8)
    add_shell(f"ThighOut_{side}", b_up, (sx*14.2, 77.0, 0.5),  (4.2, 33, 11.5), m_white, bev=1.4)
    add_shell(f"ThighGlow_{side}",b_up, (sx*15.6, 82.0, 2.5),  (1.4, 9.0, 1.6), m_cyan, bev=0.3)
    add_shell(f"KneeGun_{side}",  b_lo, (sx*8.5, 52.5, 5.8),   (10.5, 11.5, 5.8), m_gun, tx=0.82, bev=1.8)
    add_shell(f"ShinSuit_{side}", b_lo, (sx*8.5, 31.0, -1.2),  (12.5, 43, 13.8), m_suit, bev=2.8)
    add_shell(f"ShinF_{side}",    b_lo, (sx*8.5, 31.5, 4.8),   (10.5, 35, 5.2), m_white, tx=0.80, arch=-1.0, bev=1.6)
    add_shell(f"CalfGun_{side}",  b_lo, (sx*8.5, 34.0, -6.5),  (11.5, 28, 5.8), m_gun, tx=0.84, bev=1.8)
    add_shell(f"ShinGlow_{side}", b_lo, (sx*8.5, 36.0, 6.8),   (1.6, 8.5, 1.5), m_cyan, bev=0.3)
    add_shell(f"BootBase_{side}", b_ft, (sx*8.5, 4.8, 5.2),    (12.2, 9.2, 24.5), m_gun, tx=0.82, bev=2.0)
    add_shell(f"BootArmor_{side}",b_ft, (sx*8.5, 6.5, 6.5),    (11.2, 6.2, 18.5), m_white, tx=0.80, bev=1.5)
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for p in skinned: p.select_set(True)
os.makedirs("assets/models/powersuit", exist_ok=True)
bpy.ops.export_scene.gltf(filepath="assets/models/powersuit/vanguard_exosuit.glb", use_selection=True, export_format='GLB', export_skins=True)
print("SUCCESS: Sleek Pearl-White, Chrome-Gunmetal & Cyan Plasma Exosuit exported!")