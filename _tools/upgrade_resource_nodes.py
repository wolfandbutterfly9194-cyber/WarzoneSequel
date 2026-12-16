import bpy, bmesh, math, os, random

res_dir = os.path.abspath("assets/models/resources")
os.makedirs(res_dir, exist_ok=True)

def export_glb(filename, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(res_dir, filename), use_selection=True, export_format='GLB', export_apply=True)

# 1. IRREGULAR PITCH-BLACK HYDROCARBON OIL POOL (Organic multi-lobed crater + deep black crude)
bpy.ops.wm.read_factory_settings(use_empty=True)

mat_berm = bpy.data.materials.new("Oil_EarthBerm"); mat_berm.use_nodes = True
bb = mat_berm.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.14, 0.10, 0.07, 1.0)
bb.inputs["Roughness"].default_value = 0.92

mat_black_oil = bpy.data.materials.new("PitchBlack_Oil"); mat_black_oil.use_nodes = True
bo = mat_black_oil.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (0.004, 0.005, 0.007, 1.0)
bo.inputs["Metallic"].default_value = 0.25
bo.inputs["Roughness"].default_value = 0.04
if "Specular IOR Level" in bo.inputs: bo.inputs["Specular IOR Level"].default_value = 0.95

# Sculpt irregular organic berm & matching non-circular black oil surface
bm_berm = bmesh.new()
bm_oil = bmesh.new()
segs = 32
v_in_bot, v_in_top, v_out_top, v_out_bot = [], [], [], []
v_oil_ring = []

for s in range(segs):
    ang = (s / float(segs)) * math.tau
    # Organic multi-lobe radius modulation (non-uniform natural seep shape!)
    wobble = 1.0 + 0.22 * math.sin(ang * 3.0 + 0.4) + 0.14 * math.cos(ang * 5.0 - 0.8) + 0.08 * math.sin(ang * 7.0)
    r_in = 1.38 * wobble
    r_out = 1.88 * wobble
    cx, cy = math.cos(ang), math.sin(ang)
    v_in_bot.append(bm_berm.verts.new((cx * (r_in - 0.12), cy * (r_in - 0.12), 0.0)))
    v_in_top.append(bm_berm.verts.new((cx * (r_in + 0.06), cy * (r_in + 0.06), 0.15)))
    v_out_top.append(bm_berm.verts.new((cx * (r_out - 0.14), cy * (r_out - 0.14), 0.13)))
    v_out_bot.append(bm_berm.verts.new((cx * (r_out + 0.16), cy * (r_out + 0.16), 0.0)))
    v_oil_ring.append(bm_oil.verts.new((cx * (r_in + 0.04), cy * (r_in + 0.04), 0.07)))

for s in range(segs):
    ns = (s + 1) % segs
    bm_berm.faces.new((v_in_bot[s], v_in_top[s], v_in_top[ns], v_in_bot[ns]))
    bm_berm.faces.new((v_in_top[s], v_out_top[s], v_out_top[ns], v_in_top[ns]))
    bm_berm.faces.new((v_out_top[s], v_out_bot[s], v_out_bot[ns], v_out_top[ns]))

bm_oil.faces.new(v_oil_ring)
berm_mesh = bpy.data.meshes.new("OilBerm_Mesh"); bm_berm.to_mesh(berm_mesh); bm_berm.free()
for p in berm_mesh.polygons: p.use_smooth = True
berm_obj = bpy.data.objects.new("Oil_IrregularBerm", berm_mesh); bpy.context.collection.objects.link(berm_obj)
berm_obj.data.materials.append(mat_berm)

oil_mesh = bpy.data.meshes.new("OilSurface_Mesh"); bm_oil.to_mesh(oil_mesh); bm_oil.free()
oil_obj = bpy.data.objects.new("Oil_PitchBlackSurface", oil_mesh); bpy.context.collection.objects.link(oil_obj)
oil_obj.data.materials.append(mat_black_oil)

oil_objs = [berm_obj, oil_obj]
# Add subtle glossy crude oil bubbles on the surface
for bx, by, br in [(0.35, 0.25, 0.16), (-0.48, -0.32, 0.21), (0.12, -0.58, 0.14), (-0.25, 0.52, 0.18)]:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=br, location=(bx, by, 0.06))
    bub = bpy.context.active_object; bub.scale = (1.0, 1.0, 0.38); bpy.ops.object.transform_apply(scale=True)
    bub.data.materials.append(mat_black_oil); oil_objs.append(bub)

export_glb("oil_pool.glb", oil_objs)

# 2. LARGE EXOTIC EARTHS PATCH + CENTRAL CRYSTALLINE REGENERATION TREE
bpy.ops.wm.read_factory_settings(use_empty=True)

mat_tree_bark = bpy.data.materials.new("Exotic_CrystalBark"); mat_tree_bark.use_nodes = True
bt = mat_tree_bark.node_tree.nodes["Principled BSDF"]
bt.inputs["Base Color"].default_value = (0.08, 0.22, 0.36, 1.0)
bt.inputs["Metallic"].default_value = 0.65; bt.inputs["Roughness"].default_value = 0.22
bt.inputs["Emission Color"].default_value = (0.08, 0.45, 0.85, 1.0); bt.inputs["Emission Strength"].default_value = 1.4

mat_blue_crys = bpy.data.materials.new("Exotic_BlueCrystal"); mat_blue_crys.use_nodes = True
bc = mat_blue_crys.node_tree.nodes["Principled BSDF"]
bc.inputs["Base Color"].default_value = (0.12, 0.68, 1.0, 1.0); bc.inputs["Roughness"].default_value = 0.14
bc.inputs["Emission Color"].default_value = (0.10, 0.62, 1.0, 1.0); bc.inputs["Emission Strength"].default_value = 2.6

mat_gold_crys = bpy.data.materials.new("Exotic_GoldCrystal"); mat_gold_crys.use_nodes = True
bg = mat_gold_crys.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (1.0, 0.80, 0.16, 1.0); bg.inputs["Metallic"].default_value = 0.60; bg.inputs["Roughness"].default_value = 0.16
bg.inputs["Emission Color"].default_value = (1.0, 0.74, 0.12, 1.0); bg.inputs["Emission Strength"].default_value = 2.4

e_objs = []

# Central Crystalline Blossom Tree (Tiberium-inspired crystalline trunk, branches & glowing pods)
bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.58, radius2=0.22, depth=2.6, location=(0, 0, 1.25))
trunk = bpy.context.active_object; trunk.name = "Exotic_CrystalTrunk"
trunk.data.materials.append(mat_tree_bark); e_objs.append(trunk)

# 6 Outward Crystalline Limbs + Glowing Blue & Gold Blossom Pods
for b_idx in range(6):
    ang = (b_idx / 6.0) * math.tau + 0.25
    tilt = math.radians(42.0 + (b_idx % 2) * 10.0)
    z_base = 1.45 + (b_idx % 3) * 0.28
    bx = math.cos(ang) * 0.52; by = math.sin(ang) * 0.52
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.18, radius2=0.05, depth=1.35, location=(bx, by, z_base + 0.35))
    limb = bpy.context.active_object; limb.name = f"Exotic_TreeBranch_{b_idx}"
    limb.rotation_euler = (-math.sin(ang) * tilt, math.cos(ang) * tilt, 0.0)
    limb.data.materials.append(mat_tree_bark); e_objs.append(limb)

    # Crystalline blossom cluster at branch tip
    tip_x = math.cos(ang) * 0.96; tip_y = math.sin(ang) * 0.96; tip_z = z_base + 0.78
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.24, location=(tip_x, tip_y, tip_z))
    pod = bpy.context.active_object; pod.name = f"Exotic_TreePod_{b_idx}"
    pod.data.materials.append(mat_blue_crys if b_idx % 2 == 0 else mat_gold_crys)
    e_objs.append(pod)

# Crown Spire at the apex of the Crystalline Tree
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.26, radius2=0.02, depth=1.1, location=(0, 0, 2.85))
crown = bpy.context.active_object; crown.name = "Exotic_TreeCrown"
crown.data.materials.append(mat_gold_crys); e_objs.append(crown)

# Large Patch of 44 Blue & Gold Crystal Clusters radiating across ~11m diameter around the tree
random.seed(2100)
for i in range(44):
    ang = random.uniform(0.0, math.tau)
    dist = random.uniform(0.85, 5.4)
    falloff = 1.0 - (dist / 6.2)
    h = random.uniform(0.45, 1.15) * (0.55 + falloff * 0.65)
    r = random.uniform(0.11, 0.22) * (0.65 + falloff * 0.45)
    cx = math.cos(ang) * dist; cy = math.sin(ang) * dist
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0.02, depth=h, location=(cx, cy, h * 0.44))
    cr = bpy.context.active_object; cr.name = f"ExoticPatchCrystal_{i}"
    cr.rotation_euler = (random.uniform(-0.38, 0.38), random.uniform(-0.38, 0.38), random.uniform(0, math.tau))
    cr.data.materials.append(mat_blue_crys if (i % 3 != 0) else mat_gold_crys)
    e_objs.append(cr)

export_glb("exotic_earth_node.glb", e_objs)
print("SUCCESS: Irregular pitch-black Oil Pool & Large Exotic Earth Crystal Tree patch exported!")