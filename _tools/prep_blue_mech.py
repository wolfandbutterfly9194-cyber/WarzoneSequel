import bpy, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="assets/models/powersuit/mech_suit.glb")
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
print("ARMATURES:", len(arms))
for a in arms:
    print(" BONES:", [b.name for b in a.data.bones])
min_z, max_z = 9999.0, -9999.0
for o in bpy.data.objects:
    if o.type == 'MESH':
        for c in o.bound_box:
            wc = o.matrix_world @ Vector(c)
            min_z = min(min_z, wc.z); max_z = max(max_z, wc.z)
print(f"HEIGHT: {round(max_z - min_z, 3)}m | min_z={round(min_z, 3)} | max_z={round(max_z, 3)}")

# Create a lightweight (<3MB) unrigged FBX without embedded textures for instant Mixamo upload
for o in list(bpy.data.objects):
    if o.type == 'MESH':
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for m in list(o.modifiers):
            if m.type == 'ARMATURE': o.modifiers.remove(m)
        o.data.materials.clear()
        if len(o.data.polygons) > 15000:
            dec = o.modifiers.new(name="Dec", type='DECIMATE'); dec.ratio = 15000.0 / len(o.data.polygons)
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="Dec")
for o in list(bpy.data.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.fbx(filepath="assets/models/powersuit/blue_mech_light.fbx", use_selection=False, path_mode='STRIP')
print("LIGHT FBX SIZE (MB):", round(os.path.getsize("assets/models/powersuit/blue_mech_light.fbx") / (1024*1024), 2))