import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
cob_alb = os.path.join(tex_dir, "cobra_albedo.png")
cob_nrm = os.path.join(tex_dir, "cobra_normal.png")

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, tint=(1,1,1,1), met=0.50, rough=0.38, emit=(0,0,0,1), emit_str=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_str
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(cob_alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(cob_nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.15
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_mesh(obj, bev=0.016, uv_s=1.4):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_team = make_mat("Truck_TeamArmor", (1.05, 1.08, 1.12, 1.0), 0.45, 0.38)
mat_hazard = make_mat("Truck_HazardAmber", (1.65, 1.15, 0.18, 1.0), 0.35, 0.42)
mat_dark = make_mat("Truck_DarkSteel", (0.24, 0.26, 0.29, 1.0), 0.85, 0.28)
mat_laser = make_mat("Truck_WelderBeam", (0.20, 0.90, 1.0, 1.0), 0.1, 0.1, (0.18, 0.88, 1.0, 1.0), 5.0)

objs = []
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.35, depth=0.07, location=(0, 0, 0.035))
ring = bpy.context.active_object; ring.name = "Truck_Ring"; ring.data.materials.append(mat_dark); objs.append(ring)

# Team-colored Constructor Cab & Generator Bed (Named Turret_Head for Project Blue tint!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.08, 0.19))
cab = bpy.context.active_object; cab.name = "Turret_Head_Truck"
cab.scale = (0.72, 0.82, 0.24); bpy.ops.object.transform_apply(scale=True)
finish_mesh(cab, 0.02); cab.data.materials.append(mat_team); objs.append(cab)

# Amber Hazard Stripe Bumper & Twin Articulated Crane/Welder Booms
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.35, 0.18))
bumper = bpy.context.active_object; bumper.name = "Truck_HazardBumper"
bumper.scale = (0.76, 0.10, 0.16); bpy.ops.object.transform_apply(scale=True)
finish_mesh(bumper, 0.01); bumper.data.materials.append(mat_hazard); objs.append(bumper)

for side, s in [("L", -0.24), ("R", 0.24)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s, 0.24, 0.36))
    arm1 = bpy.context.active_object; arm1.name = f"Truck_CraneArm_{side}"
    arm1.scale = (0.09, 0.68, 0.09); arm1.rotation_euler = (math.radians(24), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    finish_mesh(arm1, 0.01); arm1.data.materials.append(mat_hazard); objs.append(arm1)

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.045, depth=0.22, location=(s, 0.56, 0.44), rotation=(math.radians(70), 0, 0))
    tip = bpy.context.active_object; tip.name = f"Truck_WelderTip_{side}"
    tip.data.materials.append(mat_laser); objs.append(tip)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0.65, 0.42))
mz = bpy.context.active_object; mz.name = "Socket_Muzzle"; objs.append(mz)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "turret_truck_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Constructor Truck turret exported!")