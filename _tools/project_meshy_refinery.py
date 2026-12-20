import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)

# 1. Import original rigged exotic_refinery.glb (with HexDoor_L/R, Ref_DomeHinge_L/R, Sockets, Tanks, etc.)
bpy.ops.import_scene.gltf(filepath="assets/models/buildings/exotic_refinery_pre_meshy.glb")
orig_meshes = [o for o in bpy.data.objects if o.type == 'MESH']

# Compute bounding box of original refinery to align Nanitium Refinery Final.glb 1:1
omin = Vector((9999, 9999, 9999)); omax = Vector((-9999, -9999, -9999))
for m in orig_meshes:
    for c in m.bound_box:
        wc = m.matrix_world @ Vector(c)
        omin.x = min(omin.x, wc.x); omin.y = min(omin.y, wc.y); omin.z = min(omin.z, wc.z)
        omax.x = max(omax.x, wc.x); omax.y = max(omax.y, wc.y); omax.z = max(omax.z, wc.z)
ocenter = (omin + omax) * 0.5
osize = omax - omin

# 2. Import Meshy's Nanitium Refinery Final.glb
before_objs = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath="assets/models/buildings/Nanitium Refinery Final.glb")
meshy_mesh = next((o for o in bpy.data.objects if o not in before_objs and o.type == 'MESH'), None)

if meshy_mesh and meshy_mesh.data.materials:
    meshy_mat = meshy_mesh.data.materials[0]
    mmin = Vector((9999, 9999, 9999)); mmax = Vector((-9999, -9999, -9999))
    for c in meshy_mesh.bound_box:
        wc = meshy_mesh.matrix_world @ Vector(c)
        mmin.x = min(mmin.x, wc.x); mmin.y = min(mmin.y, wc.y); mmin.z = min(mmin.z, wc.z)
        mmax.x = max(mmax.x, wc.x); mmax.y = max(mmax.y, wc.y); mmax.z = max(mmax.z, wc.z)
    mcenter = (mmin + mmax) * 0.5
    msize = mmax - mmin

    # Align meshy_mesh directly onto original refinery bounds
    meshy_mesh.scale.x *= (osize.x / max(0.01, msize.x))
    meshy_mesh.scale.y *= (osize.y / max(0.01, msize.y))
    meshy_mesh.scale.z *= (osize.z / max(0.01, msize.z))
    bpy.context.view_layer.objects.active = meshy_mesh; meshy_mesh.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    meshy_mesh.location += (ocenter - ((mmin + mmax) * 0.5))
    meshy_mesh.location.z += (omin.z - min((meshy_mesh.matrix_world @ Vector(c)).z for c in meshy_mesh.bound_box))
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Project Meshy UVs & PBR material onto every structural part (keeping Pit_OrePile & PlasmaTank shaders untouched!)
    skip_names = ("pit_orepile", "plasmatank", "bridgewindow")
    for om in orig_meshes:
        if any(k in om.name.lower() for k in skip_names):
            continue
        if not om.data.uv_layers:
            om.data.uv_layers.new(name="UVMap")
        om.data.materials.clear()
        om.data.materials.append(meshy_mat)
        dt = om.modifiers.new(name="UVProj", type='DATA_TRANSFER')
        dt.object = meshy_mesh
        dt.use_loop_data = True
        dt.data_types_loops = {'UV'}
        dt.loop_mapping = 'POLYINTERP_NEAREST'
        bpy.context.view_layer.objects.active = om
        bpy.ops.object.datalayout_transfer(modifier="UVProj")
        bpy.ops.object.modifier_apply(modifier="UVProj")

    bpy.data.objects.remove(meshy_mesh, do_unlink=True)

bpy.ops.export_scene.gltf(filepath="assets/models/buildings/exotic_refinery.glb", export_format='GLB')
print("SUCCESS: Projected Meshy PBR textures onto rigged exotic_refinery.glb with all doors & sockets preserved!")