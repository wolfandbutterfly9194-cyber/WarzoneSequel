import bpy, os
bpy.ops.wm.read_factory_settings(use_empty=True)

# 1. Import Mixamo's natively rigged cyber_soldier_rigged.fbx directly (keep its exact clean Mixamo skin weights!)
bpy.ops.import_scene.fbx(filepath="assets/models/powersuit/cyber_soldier_rigged.fbx")
arm = None
meshes = []
for o in bpy.data.objects:
    if o.type == 'ARMATURE': arm = o
    elif o.type == 'MESH': meshes.append(o)

# 2. Import textures/materials from advanced_cybernetic_soldier.glb and assign to the Mixamo-rigged mesh!
bpy.ops.import_scene.gltf(filepath="assets/models/powersuit/advanced_cybernetic_soldier.glb")
tex_mats = []
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o not in meshes:
        if o.data.materials: tex_mats = list(o.data.materials)
        bpy.data.objects.remove(o, do_unlink=True)
    elif o.type == 'ARMATURE' and o != arm:
        bpy.data.objects.remove(o, do_unlink=True)

for m in meshes:
    m.data.materials.clear()
    for tm in tex_mats: m.data.materials.append(tm)

for b in arm.data.bones: b.name = b.name.replace(":", "_")

# 3. Apply Armature transform & plant feet squarely on Z=0.0 (+0.94m)
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
arm.location.z += 0.94
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for m in meshes: m.select_set(True)
bpy.ops.export_scene.gltf(filepath="assets/models/powersuit/cyber_soldier_final.glb", use_selection=True, export_format='GLB', export_skins=True)
print("SUCCESS: Native Mixamo-weighted cyber_soldier_final.glb exported with zero DataTransfer warping!")