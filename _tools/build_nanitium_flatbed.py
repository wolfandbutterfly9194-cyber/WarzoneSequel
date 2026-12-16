import bpy, bmesh, math, os

bpy.ops.wm.read_factory_settings(use_empty=True)
tex_dir = os.path.abspath("assets/textures")
unit_dir = os.path.abspath("assets/models/units")
os.makedirs(unit_dir, exist_ok=True)
st_alb = os.path.join(tex_dir, "ref_gunmetal_albedo.png")
st_nrm = os.path.join(tex_dir, "ref_gunmetal_normal.png")
tr_alb = os.path.join(tex_dir, "ref_pewter_albedo.png")

def make_mat(name, alb, nrm, tint=(1,1,1,1), met=0.72, rgh=0.34, emit=(0,0,0,1), emit_s=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rgh
    if emit_s > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_s
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.6
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.018, uv_s=0.35):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_chassis = make_mat("Fb_Chassis", st_alb, st_nrm, (0.55, 0.58, 0.64, 1.0), 0.75, 0.36)
mat_blue    = make_mat("Fb_ProjectBlue", tr_alb, st_nrm, (0.14, 0.42, 0.88, 1.0), 0.65, 0.30)
mat_pewter  = make_mat("Fb_PewterDeck", tr_alb, st_nrm, (0.85, 0.88, 0.94, 1.0), 0.82, 0.28)
mat_tire    = make_mat("Fb_Rubber", st_alb, st_nrm, (0.22, 0.23, 0.25, 1.0), 0.12, 0.78)
mat_eye     = make_mat("Fb_AIEye", tr_alb, st_nrm, (1.0, 0.12, 0.08, 1.0), 0.2, 0.1, (1.0, 0.10, 0.05, 1.0), 4.0)
mat_ingot   = make_mat("Fb_RainbowIngot", tr_alb, st_nrm, (0.95, 0.95, 1.0, 1.0), 0.95, 0.12, (0.45, 0.85, 1.0, 1.0), 1.4)
objs = []

# Armored Automated Cab (with red AI scanner visor!) + Long Flatbed Deck
for name, loc, sc, mat in [
    ("Fb_Frame",      (0, -0.15, 0.52), (1.38, 3.65, 0.22), mat_chassis),
    ("Fb_CabBody",    (0,  1.15, 0.98), (1.36, 1.05, 0.76), mat_blue),
    ("Fb_CabVisor",   (0,  1.69, 1.08), (1.04, 0.08, 0.16), mat_eye),
    ("Fb_Flatbed",    (0, -0.78, 0.72), (1.52, 2.45, 0.16), mat_pewter),
    ("Fb_SideRailL",  (-0.74, -0.78, 0.86), (0.08, 2.42, 0.16), mat_blue),
    ("Fb_SideRailR",  ( 0.74, -0.78, 0.86), (0.08, 2.42, 0.16), mat_blue),
    ("Fb_Headache",   (0,  0.44, 1.05), (1.48, 0.10, 0.68), mat_pewter),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = sc; bpy.ops.object.transform_apply(scale=True)
    finish_part(o, 0.015); o.data.materials.append(mat); objs.append(o)

# 6 Heavy-Duty Tires on Centered Wheel Pivots
for idx_w, (wx, wy) in enumerate([(-0.76, 1.15), (0.76, 1.15), (-0.76, -0.45), (0.76, -0.45), (-0.76, -1.45), (0.76, -1.45)]):
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(wx, wy, 0.42))
    wp = bpy.context.active_object; wp.name = f"Fb_Wheel_{idx_w}"; objs.append(wp)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.42, depth=0.28, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    tr = bpy.context.active_object; tr.name = f"Fb_Tire_{idx_w}"; tr.data.materials.append(mat_tire); tr.parent = wp; objs.append(tr)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.22, depth=0.30, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    rm = bpy.context.active_object; rm.name = f"Fb_Rim_{idx_w}"; rm.data.materials.append(mat_pewter); rm.parent = wp; objs.append(rm)

# Stack of 12 Trapezoidal Pearlescent Rainbow Refined Nanitium Ingots on the Flatbed!
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -0.78, 0.82))
ingot_grp = bpy.context.active_object; ingot_grp.name = "Fb_IngotStack"; objs.append(ingot_grp)
idx_ing = 0
for layer in range(2):
    for row in range(3):
        for col in range(2):
            ix = -0.34 + col * 0.68; iy = -1.48 + row * 0.70; iz = 0.11 + layer * 0.22
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ix, iy, iz))
            ing = bpy.context.active_object; ing.name = f"RefinedIngot_{idx_ing}"
            ing.scale = (0.56, 0.58, 0.20); bpy.ops.object.transform_apply(scale=True)
            finish_part(ing, 0.025, 0.5); ing.data.materials.append(mat_ingot); ing.parent = ingot_grp; objs.append(ing)
            idx_ing += 1

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(unit_dir, "nanitium_flatbed.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Nanitium Flatbed Delivery Truck exported!")