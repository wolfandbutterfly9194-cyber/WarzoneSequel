import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
armor_alb = os.path.join(tex_dir, "armor_albedo.png")
armor_nrm = os.path.join(tex_dir, "armor_normal.png")

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_armor_mat(name, tint=(1,1,1,1), met=0.45, rough=0.42):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met
    bsdf.inputs["Roughness"].default_value = rough
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(armor_alb)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 1.0; mix.inputs["B"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["A"]); nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(armor_nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.85
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def apply_uv_bevel(obj, bevel_w=0.04, uv_scale=1.3):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = bevel_w; mod.segments = 2
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_scale
            if az >= ax and az >= ay: l[uv].uv = (co.x, co.y)
            elif ax >= ay: l[uv].uv = (co.y, co.z)
            else: l[uv].uv = (co.x, co.z)
    bm.to_mesh(obj.data); bm.free()

def export_objs(filename, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, filename), use_selection=True, export_format='GLB', export_apply=True)

# 1. COBRA MK2 MEDIUM CHASSIS
clear()
mat_hull = make_armor_mat("Cobra_Hull", (0.88, 0.94, 0.84, 1.0), 0.48, 0.40)
mat_trim = make_armor_mat("Cobra_Trim", (0.38, 0.42, 0.45, 1.0), 0.72, 0.34)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.50))
hull = bpy.context.active_object; hull.name = "CobraMk2_Hull"
hull.scale = (1.48, 2.45, 0.52); bpy.ops.object.transform_apply(scale=True)
bm = bmesh.new(); bm.from_mesh(hull.data)
for v in bm.verts:
    if v.co.y > 0.6:
        v.co.x *= 0.78
        if v.co.z > 0.50: v.co.z -= 0.18
bm.to_mesh(hull.data); bm.free()
apply_uv_bevel(hull, 0.05, 1.2); hull.data.materials.append(mat_hull)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.78, 0.78))
deck = bpy.context.active_object; deck.name = "CobraMk2_Engine"
deck.scale = (1.15, 0.75, 0.22); bpy.ops.object.transform_apply(scale=True)
apply_uv_bevel(deck, 0.03, 1.4); deck.data.materials.append(mat_trim)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0.12, 0.78))
sock = bpy.context.active_object; sock.name = "Socket_Turret"
export_objs("chassis_cobra_mk2.glb", [hull, deck, sock])
# 2. HOVER MK2 PROPULSION
clear()
mat_skirt = make_armor_mat("Hover_Skirt", (0.22, 0.24, 0.26, 1.0), 0.2, 0.75)
mat_pod = make_armor_mat("Hover_Pod", (0.85, 0.92, 0.95, 1.0), 0.6, 0.35)
mat_glow = bpy.data.materials.new(name="Hover_Glow")
mat_glow.use_nodes = True
bsdf_g = mat_glow.node_tree.nodes.get("Principled BSDF")
bsdf_g.inputs["Base Color"].default_value = (0.15, 0.85, 1.0, 1.0)
bsdf_g.inputs["Emission Color"].default_value = (0.15, 0.85, 1.0, 1.0)
bsdf_g.inputs["Emission Strength"].default_value = 3.5

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.22))
skirt = bpy.context.active_object; skirt.name = "Hover_Skirt"
skirt.scale = (1.52, 2.35, 0.24); bpy.ops.object.transform_apply(scale=True)
bm = bmesh.new(); bm.from_mesh(skirt.data)
for v in bm.verts:
    if v.co.z < 0.22:
        v.co.x *= 1.12; v.co.y *= 1.08
bm.to_mesh(skirt.data); bm.free()
apply_uv_bevel(skirt, 0.04, 1.3); skirt.data.materials.append(mat_skirt)

hover_objs = [skirt]
for side, x_p in [("L", -0.78), ("R", 0.78)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.22, depth=0.65, location=(x_p, -0.75, 0.38), rotation=(math.radians(90), 0, 0))
    pod = bpy.context.active_object; pod.name = f"Thruster_{side}"
    apply_uv_bevel(pod, 0.02, 1.5); pod.data.materials.append(mat_pod); hover_objs.append(pod)

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.16, depth=0.06, location=(x_p, -1.09, 0.38), rotation=(math.radians(90), 0, 0))
    nozzle = bpy.context.active_object; nozzle.name = f"ThrusterGlow_{side}"
    nozzle.data.materials.append(mat_glow); hover_objs.append(nozzle)

export_objs("prop_hover_mk2.glb", hover_objs)

# 3. TWIN MACHINEGUN MK2 TURRET
clear()
mat_tur = make_armor_mat("MG_Turret", (0.95, 1.0, 0.9, 1.0), 0.5, 0.4)
mat_barrel = make_armor_mat("MG_Steel", (0.32, 0.35, 0.38, 1.0), 0.85, 0.28)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.16))
mg_head = bpy.context.active_object; mg_head.name = "Turret_Head"
mg_head.scale = (0.74, 0.72, 0.28); bpy.ops.object.transform_apply(scale=True)
apply_uv_bevel(mg_head, 0.03, 1.5); mg_head.data.materials.append(mat_tur)

mg_objs = [mg_head]
for side, x_b in [("L", -0.18), ("R", 0.18)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.042, depth=0.95, location=(x_b, 0.68, 0.16), rotation=(math.radians(90), 0, 0))
    b = bpy.context.active_object; b.name = f"Barrel_{side}"
    b.data.materials.append(mat_barrel); mg_objs.append(b)

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(x_b, 1.18, 0.16))
    mz = bpy.context.active_object; mz.name = f"Socket_Muzzle_{side}"; mg_objs.append(mz)

export_objs("turret_twin_mg_mk2.glb", mg_objs)

# 4. MINI-ROCKET POD MK2 TURRET
clear()
mat_pod_body = make_armor_mat("Rocket_Pod", (0.85, 0.88, 0.82, 1.0), 0.45, 0.45)
mat_tubes = make_armor_mat("Rocket_Tubes", (0.25, 0.26, 0.28, 1.0), 0.8, 0.35)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.12))
pedestal = bpy.context.active_object; pedestal.name = "Turret_Pedestal"
pedestal.scale = (0.56, 0.56, 0.22); bpy.ops.object.transform_apply(scale=True)
apply_uv_bevel(pedestal, 0.02, 1.5); pedestal.data.materials.append(mat_pod_body)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.05, 0.36))
box = bpy.context.active_object; box.name = "Rocket_Box"
box.scale = (0.86, 0.92, 0.36); box.rotation_euler = (math.radians(10), 0, 0)
bpy.ops.object.transform_apply(scale=True, rotation=True)
apply_uv_bevel(box, 0.03, 1.4); box.data.materials.append(mat_pod_body)

rkt_objs = [pedestal, box]
for row_z in (0.29, 0.43):
    for col_x in (-0.25, 0.0, 0.25):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.065, depth=0.95, location=(col_x, 0.08, row_z), rotation=(math.radians(100), 0, 0))
        t = bpy.context.active_object; t.name = f"Tube_{col_x}_{row_z}"
        t.data.materials.append(mat_tubes); rkt_objs.append(t)

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0.58, 0.42))
rkt_mz = bpy.context.active_object; rkt_mz.name = "Socket_Muzzle"; rkt_objs.append(rkt_mz)

export_objs("turret_mini_rocket_mk2.glb", rkt_objs)
print("SUCCESS: Cobra Mk2, Hover Mk2, Twin MG Mk2, and Mini-Rocket Pod Mk2 exported!")
