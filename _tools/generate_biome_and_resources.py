import bpy, bmesh, math, os, random

tex_dir = os.path.abspath("assets/textures")
res_dir = os.path.abspath("assets/models/resources")

def height_to_normal(h_map, w, h, strength=3.5):
    norm = [0.0] * (w * h * 4)
    for y in range(h):
        for x in range(w):
            l = h_map[y * w + ((x - 1) % w)]; r = h_map[y * w + ((x + 1) % w)]
            u = h_map[((y - 1) % h) * w + x]; d = h_map[((y + 1) % h) * w + x]
            dx, dy, dz = (l - r) * strength, (u - d) * strength, 1.0
            inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz)
            idx = (y * w + x) * 4
            norm[idx], norm[idx+1], norm[idx+2], norm[idx+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0
    return norm

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels; p = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()

W = 256
random.seed(4201)
h_des = [0.5] * (W * W); c_sand = [0.0] * (W * W * 4); c_cliff = [0.0] * (W * W * 4)
for y in range(W):
    for x in range(W):
        ripple = math.sin(x * 0.14 + math.sin(y * 0.08) * 2.0) * 0.12
        grit = (random.random() - 0.5) * 0.14
        strata = math.sin(y * 0.28 + math.sin(x * 0.05) * 1.5) * 0.18
        h_des[y * W + x] = 0.5 + ripple + grit
        idx = (y * W + x) * 4
        s_shade = 0.88 + ripple * 0.4 + grit * 0.5
        c_sand[idx], c_sand[idx+1], c_sand[idx+2], c_sand[idx+3] = min(1.0, 0.76 * s_shade), min(1.0, 0.56 * s_shade), min(1.0, 0.36 * s_shade), 1.0
        r_shade = 0.82 + strata * 0.55 + grit * 0.4
        c_cliff[idx], c_cliff[idx+1], c_cliff[idx+2], c_cliff[idx+3] = min(1.0, 0.56 * r_shade), min(1.0, 0.34 * r_shade), min(1.0, 0.22 * r_shade), 1.0

save_img("desert_sand_albedo", W, W, c_sand, False)
save_img("desert_cliff_albedo", W, W, c_cliff, False)
save_img("desert_normal", W, W, height_to_normal(h_des, W, W, 3.0), True)

def export_glb(filename, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(res_dir, filename), use_selection=True, export_format='GLB', export_apply=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
mat_rim = bpy.data.materials.new("Oil_CraterRim"); mat_rim.use_nodes = True
mat_rim.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.28, 0.19, 0.12, 1.0)
mat_rim.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88

mat_oil = bpy.data.materials.new("Hydrocarbon_Oil"); mat_oil.use_nodes = True
bsdf_o = mat_oil.node_tree.nodes["Principled BSDF"]
bsdf_o.inputs["Base Color"].default_value = (0.015, 0.02, 0.03, 1.0); bsdf_o.inputs["Metallic"].default_value = 0.45; bsdf_o.inputs["Roughness"].default_value = 0.08
bsdf_o.inputs["Emission Color"].default_value = (0.04, 0.16, 0.22, 1.0); bsdf_o.inputs["Emission Strength"].default_value = 0.35

bpy.ops.mesh.primitive_torus_add(major_radius=1.45, minor_radius=0.22, major_segments=20, minor_segments=8, location=(0, 0, 0.06))
rim = bpy.context.active_object; rim.name = "Oil_Rim"; rim.scale = (1.0, 1.0, 0.45); bpy.ops.object.transform_apply(scale=True); rim.data.materials.append(mat_rim)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.35, depth=0.06, location=(0, 0, 0.05))
pool = bpy.context.active_object; pool.name = "Oil_Surface"; pool.data.materials.append(mat_oil)
export_glb("oil_pool.glb", [rim, pool])
bpy.ops.wm.read_factory_settings(use_empty=True)
mat_blue = bpy.data.materials.new("Collector_ProjectBlue"); mat_blue.use_nodes = True
mat_blue.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.48, 0.88, 1.0)
mat_blue.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.55; mat_blue.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35

mat_steel = bpy.data.materials.new("Collector_Steel"); mat_steel.use_nodes = True
mat_steel.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.35, 0.38, 1.0)
mat_steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.80; mat_steel.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.30

mat_core = bpy.data.materials.new("Transmuter_Core"); mat_core.use_nodes = True
bsdf_c = mat_core.node_tree.nodes["Principled BSDF"]
bsdf_c.inputs["Base Color"].default_value = (0.25, 0.85, 1.0, 1.0); bsdf_c.inputs["Emission Color"].default_value = (0.20, 0.80, 1.0, 1.0); bsdf_c.inputs["Emission Strength"].default_value = 4.5

c_objs = []
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.45, depth=0.28, location=(0, 0, 0.14))
base = bpy.context.active_object; base.name = "Collector_Base"; base.data.materials.append(mat_steel); c_objs.append(base)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.10, depth=0.55, location=(0, 0, 0.52))
body = bpy.context.active_object; body.name = "Collector_Housing"; body.data.materials.append(mat_blue); c_objs.append(body)
for z_ring in (0.95, 1.35, 1.75):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.52, minor_radius=0.07, major_segments=16, minor_segments=8, location=(0, 0, z_ring))
    coil = bpy.context.active_object; coil.name = f"Transmuter_Ring_{z_ring}"; coil.data.materials.append(mat_blue); c_objs.append(coil)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.28, depth=1.55, location=(0, 0, 1.25))
spire = bpy.context.active_object; spire.name = "Transmuter_Beam"; spire.data.materials.append(mat_core); c_objs.append(spire)
export_glb("matter_collector.glb", c_objs)

bpy.ops.wm.read_factory_settings(use_empty=True)
mat_blue_crys = bpy.data.materials.new("Exotic_BlueCrystal"); mat_blue_crys.use_nodes = True
bb = mat_blue_crys.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.12, 0.62, 1.0, 1.0); bb.inputs["Roughness"].default_value = 0.15
bb.inputs["Emission Color"].default_value = (0.10, 0.55, 1.0, 1.0); bb.inputs["Emission Strength"].default_value = 2.2

mat_gold_crys = bpy.data.materials.new("Exotic_GoldCrystal"); mat_gold_crys.use_nodes = True
bg = mat_gold_crys.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (1.0, 0.78, 0.14, 1.0); bg.inputs["Metallic"].default_value = 0.65; bg.inputs["Roughness"].default_value = 0.18
bg.inputs["Emission Color"].default_value = (1.0, 0.72, 0.10, 1.0); bg.inputs["Emission Strength"].default_value = 2.0

random.seed(777)
e_objs = []
for i in range(11):
    ang = (i / 11.0) * math.tau + random.uniform(-0.2, 0.2)
    dist = random.uniform(0.15, 1.15)
    h = random.uniform(0.65, 1.45) if dist < 0.6 else random.uniform(0.35, 0.85)
    r = random.uniform(0.14, 0.26)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0.02, depth=h, location=(math.cos(ang)*dist, math.sin(ang)*dist, h*0.45))
    cr = bpy.context.active_object; cr.name = f"ExoticCrystal_{i}"
    cr.rotation_euler = (random.uniform(-0.35, 0.35), random.uniform(-0.35, 0.35), random.uniform(0, 3.14))
    cr.data.materials.append(mat_blue_crys if i % 2 == 0 else mat_gold_crys)
    e_objs.append(cr)
export_glb("exotic_earth_node.glb", e_objs)
print("SUCCESS: Matter Collector & Exotic Earths exported!")