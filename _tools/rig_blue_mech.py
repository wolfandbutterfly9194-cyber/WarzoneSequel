import bpy, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)

# 1. Import X Bot.fbx Armature in native T-Pose (matches all 14 Mixamo animations 1:1!)
bpy.ops.import_scene.fbx(filepath="assets/animations/X Bot.fbx")
arm = None
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE': arm = o
    elif o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
arm.select_set(False)
for b in arm.data.bones: b.name = b.name.replace(":", "_")

# 2. Import 2K-textured Blue Mech GLB, shift feet to Z=0.0 (+1.005m), and scale to 1.84m
bpy.ops.import_scene.gltf(filepath="assets/models/powersuit/mech_suit.glb")
mech_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for m in mech_meshes:
    mw = m.matrix_world.copy(); m.parent = None; m.matrix_world = mw
    m.location.z += 1.005
    m.scale *= 0.91
    bpy.context.view_layer.objects.active = m; m.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    m.select_set(False)

# 3. Zone-based bone assignment so Hips/Spine NEVER grab the Blue Mech's lowered A-pose arms!
for m in mech_meshes:
    m.parent = arm
    for b in arm.data.bones:
        if b.name not in m.vertex_groups: m.vertex_groups.new(name=b.name)
    for v in m.data.vertices:
        w = m.matrix_world @ v.co
        ax = abs(w.x)
        side = "Left" if w.x >= 0.0 else "Right"
        if w.z > 1.54 and ax < 0.22:
            bname = "mixamorig_Head"
        elif w.z > 1.46 and ax < 0.16:
            bname = "mixamorig_Neck"
        elif ax > 0.31 and w.z > 0.82:
            bname = f"mixamorig_{side}Arm"
        elif w.z > 1.28:
            bname = "mixamorig_Spine2"
        elif w.z > 1.14:
            bname = "mixamorig_Spine1"
        elif w.z > 0.96:
            bname = "mixamorig_Hips"
        elif w.z > 0.52:
            bname = f"mixamorig_{side}UpLeg"
        elif w.z > 0.12:
            bname = f"mixamorig_{side}Leg"
        else:
            bname = f"mixamorig_{side}Foot"
        m.vertex_groups[bname].add([v.index], 1.0, 'REPLACE')
    mod = m.modifiers.new(name="Armature", type='ARMATURE'); mod.object = arm

bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for m in mech_meshes: m.select_set(True)
bpy.ops.export_scene.gltf(filepath="assets/models/powersuit/blue_mech_rigged.glb", use_selection=True, export_format='GLB', export_skins=True)
print("SUCCESS: Clean zone-rigged 2K Blue Mech exported -> blue_mech_rigged.glb!")