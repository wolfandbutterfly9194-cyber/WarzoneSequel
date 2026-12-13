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

# Team-tintable main turret housing + metallic steel barrel + signature cyan-steel muzzle brake
mat_team = make_mat("LightCannon_TeamArmor", (1.05, 1.08, 1.12, 1.0), 0.45, 0.38)
mat_mantlet = make_mat("LightCannon_Mantlet", (0.48, 0.52, 0.56, 1.0), 0.78, 0.30)
mat_dark = make_mat("LightCannon_DarkMetal", (0.24, 0.26, 0.28, 1.0), 0.85, 0.28)
mat_barrel = make_mat("LightCannon_BarrelSteel", (0.85, 0.88, 0.92, 1.0), 0.82, 0.26)
mat_brake = make_mat("LightCannon_CyanBrake", (0.22, 0.72, 0.85, 1.0), 0.65, 0.30)
mat_bore = make_mat("LightCannon_Bore", (0.03, 0.03, 0.035, 1.0), 0.10, 0.90)

objs = []

# 1. TURRET RING COLLAR
bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.35, depth=0.07, location=(0, 0, 0.035))
ring = bpy.context.active_object; ring.name = "LightCannon_Ring"
ring.data.materials.append(mat_dark); objs.append(ring)

# 2. SCULPTED WEDGE TURRET HOUSING (Named Turret_Head so Project Blue team color applies automatically!)
bm = bmesh.new()
secs = [
    (-0.52, 0.36, 0.28, 0.06, 0.25), # Rear ammo bustle
    (-0.16, 0.41, 0.32, 0.06, 0.38), # High rear roof
    ( 0.24, 0.38, 0.30, 0.06, 0.34), # Sloped front roof
    ( 0.44, 0.34, 0.26, 0.06, 0.22), # Front glacis collar
]
r_list = [[bm.verts.new((-bw, y, zb)), bm.verts.new((bw, y, zb)), bm.verts.new((tw, y, zt)), bm.verts.new((-tw, y, zt))] for (y, bw, tw, zb, zt) in secs]
for i in range(len(r_list) - 1):
    r0, r1 = r_list[i], r_list[i + 1]
    for j in range(4):
        nj = (j + 1) % 4; bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
bm.faces.new(r_list[0][::-1]); bm.faces.new(r_list[-1])
h_mesh = bpy.data.meshes.new("Turret_HeadMesh"); bm.to_mesh(h_mesh); bm.free()
head = bpy.data.objects.new("Turret_Head", h_mesh); bpy.context.collection.objects.link(head)
finish_mesh(head, 0.025, 1.2); head.data.materials.append(mat_team); objs.append(head)

# 3. TOP COMMANDER HATCH & SIDE RECOIL/VENT HOUSINGS
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.06, 0.38))
hatch = bpy.context.active_object; hatch.name = "LightCannon_Hatch"
hatch.scale = (0.30, 0.26, 0.05); bpy.ops.object.transform_apply(scale=True)
finish_mesh(hatch, 0.01, 1.6); hatch.data.materials.append(mat_dark); objs.append(hatch)

for side, s in [("L", -1.0), ("R", 1.0)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 0.39, -0.22, 0.21))
    vent = bpy.context.active_object; vent.name = f"LightCannon_SidePod_{side}"
    vent.scale = (0.08, 0.36, 0.15); bpy.ops.object.transform_apply(scale=True)
    finish_mesh(vent, 0.01, 1.8); vent.data.materials.append(mat_dark); objs.append(vent)

# 4. HEAVY ARMORED GUN MANTLET
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.46, 0.19))
mantlet = bpy.context.active_object; mantlet.name = "LightCannon_Mantlet"
mantlet.scale = (0.34, 0.18, 0.19); bpy.ops.object.transform_apply(scale=True)
finish_mesh(mantlet, 0.02, 1.5); mantlet.data.materials.append(mat_mantlet); objs.append(mantlet)

# 5. REVOLVED HOLLOW CANNON BARREL + THERMAL SLEEVE + CYAN-STEEL MUZZLE BRAKE (Named Turret_Barrel for recoil!)
bm_b = bmesh.new()
segs = 20
# (y_pos, radius, mat_idx): 0 = steel barrel, 1 = cyan-steel muzzle brake, 2 = dark hollow bore
prof = [
    (0.42, 0.000, 0),
    (0.42, 0.095, 0), # Thick breech collar
    (0.76, 0.092, 0), # Thermal sleeve section
    (0.78, 0.072, 0), # Taper step
    (1.24, 0.068, 0), # Main smoothbore barrel
    (1.25, 0.084, 1), # Heavy slotted muzzle brake rear lip
    (1.44, 0.084, 1), # Muzzle brake body (signature OG cyan tip)
    (1.44, 0.048, 2), # Hollow bore lip
    (1.16, 0.048, 2), # Deep dark cannon bore
    (1.16, 0.000, 2)
]
b_rings = []
for py, pr, m_idx in prof:
    ring = []
    for s in range(segs):
        ang = (2.0 * math.pi * s) / segs
        ring.append(bm_b.verts.new((math.cos(ang) * pr, py, math.sin(ang) * pr)))
    b_rings.append((ring, m_idx))

for i in range(len(b_rings) - 1):
    r0, m0 = b_rings[i]; r1, m1 = b_rings[i + 1]
    mat_use = m1 if m1 > 0 else m0
    for s in range(segs):
        ns = (s + 1) % segs
        f = bm_b.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
        f.material_index = mat_use

b_mesh = bpy.data.meshes.new("Turret_BarrelMesh"); bm_b.to_mesh(b_mesh); bm_b.free()
for p in b_mesh.polygons: p.use_smooth = True
barrel = bpy.data.objects.new("Turret_Barrel", b_mesh)
barrel.location = (0, 0, 0.19)
bpy.context.collection.objects.link(barrel)
barrel.data.materials.append(mat_barrel)
barrel.data.materials.append(mat_brake)
barrel.data.materials.append(mat_bore)
objs.append(barrel)

# 6. MUZZLE SOCKET AT BARREL TIP
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 1.46, 0.19))
mz = bpy.context.active_object; mz.name = "Socket_Muzzle"; objs.append(mz)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "turret_light_cannon_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: High-detail Light Cannon turret exported!")