import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
cob_alb = os.path.join(tex_dir, "cobra_albedo.png")
cob_nrm = os.path.join(tex_dir, "cobra_normal.png")

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, tint=(1,1,1,1), met=0.45, rough=0.38, emit=(0,0,0,1), emit_str=0.0):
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

def finish_mesh(obj, bevel_w=0.03, uv_scale=0.95):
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
    # 1. Concave curved dark glass pane (dips inward in the center!)
    bm = bmesh.new()
    nx, ny = 8, 6
    grid = []
    for iy in range(ny + 1):
        v_norm = (iy / float(ny)) * 2.0 - 1.0
        row = []
        for ix in range(nx + 1):
            u_norm = (ix / float(nx)) * 2.0 - 1.0
            # Concave dish: edges flush at 0, center dips down by -depth
            dip = -depth * (1.0 - u_norm * u_norm) * (1.0 - v_norm * v_norm * 0.75)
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

    # 2. Recessed Armored Cowl Frame surrounding the concave glass
    objs = [glass]
    frame_parts = [
        ("Top", (0, -length*0.5 - 0.022, 0.016), (width + 0.09, 0.055, 0.045)),
        ("Bot", (0,  length*0.5 + 0.022, 0.016), (width + 0.09, 0.055, 0.045)),
        ("L",   (-width*0.5 - 0.022, 0,  0.016), (0.055, length + 0.02, 0.045)),
        ("R",   ( width*0.5 + 0.022, 0,  0.016), (0.055, length + 0.02, 0.045)),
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

mat_hull = make_mat("ViperMk2_HullMat", (0.95, 0.97, 1.0, 1.0), 0.45, 0.38)
mat_dark = make_mat("ViperMk2_DarkMat", (0.28, 0.30, 0.32, 1.0), 0.78, 0.32)
mat_glass = make_glass_mat("ViperMk2_GlassyCanopy")

bm = bmesh.new()
sections = [
    (-1.14, 0.50, 0.40, 0.22, 0.74),
    (-0.22, 0.54, 0.42, 0.20, 0.78),
    ( 0.48, 0.48, 0.34, 0.20, 0.62),
    ( 1.28, 0.36, 0.25, 0.23, 0.36),
]
rings = [[bm.verts.new((-bw, y, zb)), bm.verts.new((bw, y, zb)), bm.verts.new((tw, y, zt)), bm.verts.new((-tw, y, zt))] for (y, bw, tw, zb, zt) in sections]
for i in range(len(rings) - 1):
    r0, r1 = rings[i], rings[i + 1]
    for j in range(4):
        nj = (j + 1) % 4; bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
hull_mesh = bpy.data.meshes.new("ViperMk2_HullMesh"); bm.to_mesh(hull_mesh); bm.free()
hull = bpy.data.objects.new("ViperMk2_Hull", hull_mesh); bpy.context.collection.objects.link(hull)
finish_mesh(hull, 0.035, 0.95); hull.data.materials.append(mat_hull)

cockpit_objs = build_concave_cockpit("ViperMk2_Cockpit", (0, 0.62, 0.605), (-18.0, 0, 0), 0.42, 0.15, 0.026, mat_dark, mat_glass)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.02, 0.43))
stripe = bpy.context.active_object; stripe.name = "ViperMk2_NoseRidge"
stripe.scale = (0.14, 0.36, 0.05); stripe.rotation_euler = (math.radians(-18), 0, 0)
bpy.ops.object.transform_apply(scale=True, rotation=True); finish_mesh(stripe, 0.01, 2.0); stripe.data.materials.append(mat_dark)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.78, 0.78))
engine = bpy.context.active_object; engine.name = "ViperMk2_Engine"
engine.scale = (0.68, 0.56, 0.14); bpy.ops.object.transform_apply(scale=True)
finish_mesh(engine, 0.02, 1.8); engine.data.materials.append(mat_dark)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -0.24, 0.77))
socket = bpy.context.active_object; socket.name = "Socket_Turret"

objs = [hull, stripe, engine, socket] + cockpit_objs
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "chassis_viper_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Viper Mk2 with recessed concave glassy canopy exported!")