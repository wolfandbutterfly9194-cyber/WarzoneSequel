import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="assets/animations/X Bot.fbx")
for obj in bpy.data.objects:
    if obj.type == 'ARMATURE':
        print("ARMATURE:", obj.name)
        for b in obj.data.bones:
            print(f"  {b.name} | head={tuple(round(x,3) for x in b.head_local)} tail={tuple(round(x,3) for x in b.tail_local)}")