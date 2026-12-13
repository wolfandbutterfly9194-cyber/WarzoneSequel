import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
cob_alb = os.path.join(tex_dir, "cobra_albedo.png")
cob_nrm = os.path.join(tex_dir, "cobra_normal.png")

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, tint=(1,1,1,1), met=0.45, rough=0.38):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(cob_alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(cob_nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.15
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_mesh(obj, bev=0.018, uv_scale=1.3):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_scale
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

def build_recessed_tube(name, loc, rot_deg, length, r_outer, r_inner, mat_outer, mat_bore):
    bm = bmesh.new(); segs = 16
    y0, y1 = -length * 0.5, length * 0.5
    prof = [(y0, 0.0), (y0, r_outer), (y1, r_outer), (y1, r_inner), (y1 - length * 0.65, r_inner), (y1 - length * 0.65, 0.0)]
    rings = [[bm.verts.new((math.cos(2*math.pi*s/segs)*pr, py, math.sin(2*math.pi*s/segs)*pr)) for s in range(segs)] for py, pr in prof]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i+1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.material_index = 1 if i >= 3 else 0
    m = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, m)
    obj.location = loc; obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_outer); obj.data.materials.append(mat_bore)
    return obj

mat_team = make_mat("MiniPod_TeamCradle", (1.05, 1.08, 1.12, 1.0), 0.45, 0.38)
mat_drum = make_mat("MiniPod_DrumSteel", (0.55, 0.58, 0.62, 1.0), 0.72, 0.34)
mat_dark = make_mat("MiniPod_DarkMetal", (0.20, 0.22, 0.24, 1.0), 0.85, 0.28)
mat_bore = make_mat("MiniPod_Bore", (0.015, 0.015, 0.02, 1.0), 0.05, 0.95)

mat_red = bpy.data.materials.new(name="MiniPod_DarkRedBand"); mat_red.use_nodes = True
bsdf_r = mat_red.node_tree.nodes.get("Principled BSDF")
bsdf_r.inputs["Base Color"].default_value = (0.45, 0.035, 0.035, 1.0)
bsdf_r.inputs["Metallic"].default_value = 0.25; bsdf_r.inputs["Roughness"].default_value = 0.36

objs = []

# 1. TURRET RING & PROJECT BLUE ARMORED U-CRADLE
bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.38, depth=0.07, location=(0, 0, 0.035))
ring = bpy.context.active_object; ring.name = "MiniPod_Ring"; ring.data.materials.append(mat_dark); objs.append(ring)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.04, 0.11))
base = bpy.context.active_object; base.name = "Turret_Head_Base"
base.scale = (0.76, 0.78, 0.11); bpy.ops.object.transform_apply(scale=True)
finish_mesh(base, 0.02, 1.3); base.data.materials.append(mat_team); objs.append(base)

for side, s in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 0.34, -0.02, 0.25))
    cheek = bpy.context.active_object; cheek.name = f"Turret_Head_Arm_{side}"
    cheek.scale = (0.12, 0.64, 0.24); bpy.ops.object.transform_apply(scale=True)
    finish_mesh(cheek, 0.018, 1.4); cheek.data.materials.append(mat_team); objs.append(cheek)

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.06, depth=0.14, location=(s * 0.36, 0.02, 0.30), rotation=(0, math.radians(90), 0))
    trun = bpy.context.active_object; trun.name = f"MiniPod_Trunnion_{side}"; trun.data.materials.append(mat_dark); objs.append(trun)

# 2. SOLID GREY ARMORED DRUM + 2 DARK RED BRACES + 6 FLUSH INNER LAUNCH TUBES
pitch = 16.0
rad_p = math.radians(pitch)
fwd_y, fwd_z = math.cos(rad_p), math.sin(rad_p)
up_y, up_z = -math.sin(rad_p), math.cos(rad_p)
cx, cy, cz = 0.0, 0.04, 0.36

bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.255, depth=0.76, location=(cx, cy, cz), rotation=(math.radians(90 + pitch), 0, 0))
drum = bpy.context.active_object; drum.name = "MiniPod_Drum"
finish_mesh(drum, 0.015, 1.4); drum.data.materials.append(mat_drum); objs.append(drum)

for off in (-0.15, 0.15):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.272, depth=0.10, location=(cx, cy + off * fwd_y, cz + off * fwd_z), rotation=(math.radians(90 + pitch), 0, 0))
    band = bpy.context.active_object; band.name = f"MiniPod_DarkRedBrace_{off}"
    finish_mesh(band, 0.01, 1.5); band.data.materials.append(mat_red); objs.append(band)

bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.052, depth=0.79, location=(cx, cy, cz), rotation=(math.radians(90 + pitch), 0, 0))
hub = bpy.context.active_object; hub.name = "MiniPod_CenterHub"; hub.data.materials.append(mat_drum); objs.append(hub)

# Carve 6 deep physical cavities directly into MiniPod_Drum via Boolean Difference + dark bore liners!
for idx in range(6):
    ang = math.radians(idx * 60.0)
    ox = math.cos(ang) * 0.145
    ou = math.sin(ang) * 0.145
    tx = cx + ox
    ty = cy + ou * up_y
    tz = cz + ou * up_z

    # Boolean cutter cylinder to punch an actual 3D hole deep into the front of the drum
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.046, depth=0.55, location=(tx + 0.16*0, ty + 0.16*fwd_y, tz + 0.16*fwd_z), rotation=(math.radians(90 + pitch), 0, 0))
    cutter = bpy.context.active_object
    for target_obj in [o for o in objs if o.name == "MiniPod_Drum" or o.name.startswith("MiniPod_DarkRedBrace_")]:
        bm_mod = target_obj.modifiers.new(name=f"Hole_{idx}", type='BOOLEAN')
        bm_mod.operation = 'DIFFERENCE'
        bm_mod.object = cutter
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.modifier_apply(modifier=bm_mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # Flush dark steel rim + deep dark bore liner seated inside the carved cavity
    tube = build_recessed_tube(f"MiniPod_Tube_{idx}", (tx + 0.002*0, ty + 0.002*fwd_y, tz + 0.002*fwd_z), (pitch, 0, 0), 0.762, 0.056, 0.044, mat_dark, mat_bore)
    objs.append(tube)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(cx, cy + 0.41 * fwd_y, cz + 0.41 * fwd_z))
mz = bpy.context.active_object; mz.name = "Socket_Muzzle"; objs.append(mz)

# 4. SMALL EXHAUST VENT PANEL ON TOP REAR OF ROCKET POD
ex_y = cy - 0.25 * fwd_y + 0.245 * up_y
ex_z = cz - 0.25 * fwd_z + 0.245 * up_z
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, ex_y, ex_z))
ex_housing = bpy.context.active_object; ex_housing.name = "MiniPod_ExhaustPanel"
ex_housing.scale = (0.22, 0.16, 0.055)
ex_housing.rotation_euler = (math.radians(pitch), 0, 0)
bpy.ops.object.transform_apply(scale=True, rotation=True)
finish_mesh(ex_housing, 0.008, 1.8); ex_housing.data.materials.append(mat_dark); objs.append(ex_housing)

for slat_off in (-0.045, 0.0, 0.045):
    sy = ex_y + slat_off * fwd_y + 0.022 * up_y
    sz = ex_z + slat_off * fwd_z + 0.022 * up_z
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, sy, sz))
    slat = bpy.context.active_object; slat.name = f"MiniPod_ExhaustSlat_{slat_off}"
    slat.scale = (0.17, 0.022, 0.024)
    slat.rotation_euler = (math.radians(pitch - 18.0), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    slat.data.materials.append(mat_bore); objs.append(slat)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "turret_mini_rocket_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Mini-Pod Rocket Turret with flush inner tubes exported!")