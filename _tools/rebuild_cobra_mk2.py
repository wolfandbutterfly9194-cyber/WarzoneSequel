import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
cob_alb = os.path.join(tex_dir, "cobra_albedo.png")
cob_nrm = os.path.join(tex_dir, "cobra_normal.png")

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, tint=(1,1,1,1), met=0.48, rough=0.38, emit=(0,0,0,1), emit_str=0.0):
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

def make_glass_mat(name):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.065, 0.095, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.05
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    bsdf.inputs["Emission Color"].default_value = (0.02, 0.16, 0.22, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.25
    return mat

def finish_mesh(obj, bevel_w=0.03, uv_scale=0.85):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bevel_w; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_scale
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

def build_concave_cockpit(prefix, loc, rot_deg, width, length, depth, mat_frame, mat_glass):
    bm = bmesh.new()
    nx, ny = 10, 6
    grid = []
    for iy in range(ny + 1):
        v_norm = (iy / float(ny)) * 2.0 - 1.0
        row = []
        for ix in range(nx + 1):
            u_norm = (ix / float(nx)) * 2.0 - 1.0
            dip = -depth * (1.0 - u_norm * u_norm * 0.85) * (1.0 - v_norm * v_norm * 0.75)
            row.append(bm.verts.new((u_norm * width * 0.5, v_norm * length * 0.5, dip)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid[iy][ix], grid[iy][ix+1], grid[iy+1][ix+1], grid[iy+1][ix]))
    g_mesh = bpy.data.meshes.new(f"{prefix}_GlassMesh"); bm.to_mesh(g_mesh); bm.free()
    for p in g_mesh.polygons: p.use_smooth = True
    glass = bpy.data.objects.new(f"{prefix}_Glass", g_mesh)
    glass.location = loc; glass.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.collection.objects.link(glass); glass.data.materials.append(mat_glass)

    objs = [glass]
    frame_parts = [
        ("Top", (0, -length*0.5 - 0.022, 0.016), (width + 0.09, 0.055, 0.048)),
        ("Bot", (0,  length*0.5 + 0.022, 0.016), (width + 0.09, 0.055, 0.048)),
        ("L",   (-width*0.5 - 0.022, 0,  0.016), (0.055, length + 0.02, 0.048)),
        ("R",   ( width*0.5 + 0.022, 0,  0.016), (0.055, length + 0.02, 0.048)),
    ]
    for tag, off, scl in frame_parts:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        bar = bpy.context.active_object; bar.name = f"{prefix}_Cowl_{tag}"
        bar.scale = scl; bpy.ops.object.transform_apply(scale=True)
        finish_mesh(bar, 0.008, 1.5); bar.data.materials.append(mat_frame)
        bar.parent = glass; bar.location = off
        objs.append(bar)
    bpy.context.view_layer.update()
    for o in objs[1:]:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    return objs

mat_hull = make_mat("CobraMk2_Hull", (1.02, 1.04, 1.08, 1.0), 0.48, 0.38)
mat_plate = make_mat("CobraMk2_Plate", (0.78, 0.82, 0.86, 1.0), 0.62, 0.34)
mat_dark = make_mat("CobraMk2_Dark", (0.24, 0.26, 0.28, 1.0), 0.82, 0.30)
mat_cyl = make_mat("CobraMk2_DarkCyanCyl", (0.10, 0.52, 0.66, 1.0), 0.70, 0.28, (0.04, 0.28, 0.36, 1.0), 0.45)
mat_glass = make_glass_mat("CobraMk2_GlassyCanopy")

bm = bmesh.new()
secs = [
    (-1.32, 0.44, 0.52, 0.44, 0.22, 0.56, 0.76),
    (-0.72, 0.44, 0.54, 0.46, 0.22, 0.62, 0.84),
    (-0.35, 0.44, 0.54, 0.46, 0.22, 0.62, 0.80),
    ( 0.38, 0.44, 0.54, 0.44, 0.22, 0.60, 0.78),
    ( 1.05, 0.42, 0.50, 0.38, 0.22, 0.44, 0.52),
    ( 1.42, 0.38, 0.44, 0.34, 0.24, 0.34, 0.38),
]
rings = [[bm.verts.new((-bw, y, zb)), bm.verts.new((bw, y, zb)), bm.verts.new((sw, y, zs)), bm.verts.new((tw, y, zt)), bm.verts.new((-tw, y, zt)), bm.verts.new((-sw, y, zs))] for (y, bw, sw, tw, zb, zs, zt) in secs]
for i in range(len(rings) - 1):
    r0, r1 = rings[i], rings[i + 1]
    for j in range(6):
        nj = (j + 1) % 6; bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
h_mesh = bpy.data.meshes.new("CobraMk2_HullMesh"); bm.to_mesh(h_mesh); bm.free()
hull = bpy.data.objects.new("CobraMk2_Hull", h_mesh); bpy.context.collection.objects.link(hull)
finish_mesh(hull, 0.03, 0.80); hull.data.materials.append(mat_hull)

cockpit_objs = build_concave_cockpit("CobraMk2_Cockpit", (0, 0.70, 0.692), (-20.0, 0, 0), 0.56, 0.19, 0.026, mat_dark, mat_glass)

objs = [hull] + cockpit_objs
for side, s in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 0.25, 1.04, 0.53))
    cheek = bpy.context.active_object; cheek.name = f"CobraMk2_GlacisPlate_{side}"
    cheek.scale = (0.24, 0.42, 0.05); cheek.rotation_euler = (math.radians(-20), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True); finish_mesh(cheek, 0.012, 1.2); cheek.data.materials.append(mat_plate)
    objs.append(cheek)

    cx = s * 0.19
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.11, depth=0.48, location=(cx, -0.96, 0.88), rotation=(math.radians(82), 0, 0))
    cyl = bpy.context.active_object; cyl.name = f"CobraMk2_RearCyl_{side}"
    finish_mesh(cyl, 0.015, 1.5); cyl.data.materials.append(mat_cyl); objs.append(cyl)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.125, depth=0.10, location=(cx, -0.84, 0.86), rotation=(math.radians(82), 0, 0))
    band = bpy.context.active_object; band.name = f"CobraMk2_CylBand_{side}"
    band.data.materials.append(mat_dark); objs.append(band)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -1.24, 0.66))
grill = bpy.context.active_object; grill.name = "CobraMk2_ExhaustGrill"
grill.scale = (0.62, 0.14, 0.22); bpy.ops.object.transform_apply(scale=True)
finish_mesh(grill, 0.015, 1.5); grill.data.materials.append(mat_dark); objs.append(grill)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -0.06, 0.78))
socket = bpy.context.active_object; socket.name = "Socket_Turret"
objs.append(socket)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "chassis_cobra_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Cobra Mk2 with recessed concave glassy canopy exported!")