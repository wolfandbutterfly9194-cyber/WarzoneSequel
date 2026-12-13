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

def finish_mesh(obj, bev=0.02, uv_scale=1.3):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_scale
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

def build_hollow_tube(name, loc, y_start, y_end, r_outer, r_inner, bore_depth, mat_outer, mat_bore):
    # Revolved hollow barrel along +Y axis with deep dark bore
    bm = bmesh.new()
    segs = 18
    prof = [
        (y_start, 0.0),
        (y_start, r_outer),
        (y_end, r_outer),
        (y_end, r_inner),
        (y_end - bore_depth, r_inner),
        (y_end - bore_depth, 0.0)
    ]
    rings = []
    for py, pr in prof:
        ring = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            ring.append(bm.verts.new((math.cos(ang) * pr, py, math.sin(ang) * pr)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        is_bore = (i >= 3)
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.material_index = 1 if is_bore else 0
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_outer)
    obj.data.materials.append(mat_bore)
    return obj

mat_team = make_mat("DualHMG_TeamArmor", (1.05, 1.08, 1.12, 1.0), 0.45, 0.38)
mat_mantlet = make_mat("DualHMG_SteelMantlet", (0.58, 0.64, 0.70, 1.0), 0.72, 0.30)
mat_dark = make_mat("DualHMG_DarkMetal", (0.24, 0.26, 0.28, 1.0), 0.85, 0.28)
mat_steel = make_mat("DualHMG_BarrelSteel", (0.52, 0.56, 0.60, 1.0), 0.88, 0.24)
mat_bore = make_mat("DualHMG_HollowBore", (0.03, 0.03, 0.035, 1.0), 0.10, 0.90)

objs = []

bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.34, depth=0.07, location=(0, 0, 0.035))
ring = bpy.context.active_object; ring.name = "DualHMG_Ring"
ring.data.materials.append(mat_dark); objs.append(ring)

bm = bmesh.new()
secs = [
    (-0.48, 0.36, 0.28, 0.06, 0.24),
    (-0.18, 0.40, 0.31, 0.06, 0.35),
    ( 0.22, 0.38, 0.30, 0.06, 0.32),
    ( 0.42, 0.35, 0.28, 0.06, 0.22),
]
r_list = [[bm.verts.new((-bw, y, zb)), bm.verts.new((bw, y, zb)), bm.verts.new((tw, y, zt)), bm.verts.new((-tw, y, zt))] for (y, bw, tw, zb, zt) in secs]
for i in range(len(r_list) - 1):
    r0, r1 = r_list[i], r_list[i + 1]
    for j in range(4):
        nj = (j + 1) % 4; bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
bm.faces.new(r_list[0][::-1]); bm.faces.new(r_list[-1])
h_mesh = bpy.data.meshes.new("DualHMG_HeadMesh"); bm.to_mesh(h_mesh); bm.free()
head = bpy.data.objects.new("DualHMG_Head", h_mesh); bpy.context.collection.objects.link(head)
finish_mesh(head, 0.025, 1.2); head.data.materials.append(mat_team); objs.append(head)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.08, 0.36))
hatch = bpy.context.active_object; hatch.name = "DualHMG_TopHatch"
hatch.scale = (0.32, 0.28, 0.05); bpy.ops.object.transform_apply(scale=True)
finish_mesh(hatch, 0.01, 1.6); hatch.data.materials.append(mat_dark); objs.append(hatch)

for side, s in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 0.38, -0.22, 0.20))
    vent = bpy.context.active_object; vent.name = f"DualHMG_SideVent_{side}"
    vent.scale = (0.08, 0.36, 0.14); bpy.ops.object.transform_apply(scale=True)
    finish_mesh(vent, 0.01, 1.8); vent.data.materials.append(mat_dark); objs.append(vent)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.46, 0.17))
mantlet = bpy.context.active_object; mantlet.name = "DualHMG_Mantlet"
mantlet.scale = (0.58, 0.16, 0.17); bpy.ops.object.transform_apply(scale=True)
finish_mesh(mantlet, 0.018, 1.4); mantlet.data.materials.append(mat_mantlet); objs.append(mantlet)

for side, bx in [("L", -0.17), ("R", 0.17)]:
    shroud = build_hollow_tube(f"HMG_Shroud_{side}", (bx, 0, 0.17), 0.50, 0.94, 0.062, 0.044, 0.06, mat_dark, mat_bore)
    barrel = build_hollow_tube(f"Barrel_{side}", (bx, 0, 0.17), 0.90, 1.28, 0.038, 0.023, 0.22, mat_steel, mat_bore)
    brake = build_hollow_tube(f"HMG_MuzzleBrake_{side}", (bx, 0, 0.17), 1.27, 1.38, 0.049, 0.026, 0.12, mat_dark, mat_bore)
    objs.extend([shroud, barrel, brake])

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(bx, 1.40, 0.17))
    mz = bpy.context.active_object; mz.name = f"Socket_Muzzle_{side}"; objs.append(mz)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "turret_twin_mg_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Hollow Dual HMG Mk2 barrels exported!")