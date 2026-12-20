import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="assets/models/powersuit/mech_suit.glb")
print("=== ANIMATIONS ===")
for a in bpy.data.actions:
    print(" ", a.name)
print("=== BONES ===")
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        for b in o.data.bones:
            print(" ", b.name)
min_z, max_z = 9999.0, -9999.0
for o in bpy.data.objects:
    if o.type == 'MESH':
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            min_z = min(min_z, wc.z); max_z = max(max_z, wc.z)
print(f"=== HEIGHT: {round(max_z - min_z, 3)}m (min_z={round(min_z, 3)}, max_z={round(max_z, 3)}) ===")