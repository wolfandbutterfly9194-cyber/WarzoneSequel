import bpy, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="assets/models/marauders/Meshy_AI_Cyborg_Flesh_Abomination_20261217_animated_mixamo_All_animation.fbx")
print("=== MARAUDER ANIMATIONS ===")
for a in bpy.data.actions: print(" ", a.name)
min_z, max_z = 9999.0, -9999.0
for o in bpy.data.objects:
    if o.type == 'MESH':
        for c in o.bound_box:
            wc = o.matrix_world @ Vector(c)
            min_z = min(min_z, wc.z); max_z = max(max_z, wc.z)
print(f"=== MARAUDER HEIGHT: {round(max_z - min_z, 3)}m | min_z={round(min_z, 3)} ===")