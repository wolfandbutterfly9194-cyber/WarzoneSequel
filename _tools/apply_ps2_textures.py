import bpy, bmesh, math, os, random

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
os.makedirs(tex_dir, exist_ok=True)

def height_to_normal(h_map, w, h, strength=2.5):
    norm = [0.0] * (w * h * 4)
    for y in range(h):
        for x in range(w):
            l = h_map[y * w + ((x - 1) % w)]
            r = h_map[y * w + ((x + 1) % w)]
            u = h_map[((y - 1) % h) * w + x]
            d = h_map[((y + 1) % h) * w + x]
            dx, dy, dz = (l - r) * strength, (u - d) * strength, 1.0
            inv_len = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz)
            idx = (y * w + x) * 4
            norm[idx] = (dx * inv_len) * 0.5 + 0.5
            norm[idx+1] = (dy * inv_len) * 0.5 + 0.5
            norm[idx+2] = (dz * inv_len) * 0.5 + 0.5
            norm[idx+3] = 1.0
    return norm

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels
    path = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return path

# 1. Generate PS2 Armor Plating Albedo + Normal Map
W = 512
random.seed(42)
h_armor = [0.5] * (W * W)
c_armor = [0.0] * (W * W * 4)

for y in range(W):
    for x in range(W):
        grain = (random.random() - 0.5) * 0.04
        # Panel grid seams every 128px
        gx, gy = x % 128, y % 128
        seam = (gx < 3 or gy < 3)
        bevel_hi = (gx == 3 or gy == 3)
        # Rivets near panel corners
        rivet = False
        for rx in (12, 116):
            for ry in (12, 116):
                if (gx - rx)**2 + (gy - ry)**2 < 12:
                    rivet = True
        h_val = 0.15 if seam else (0.75 if rivet else (0.62 if bevel_hi else 0.5 + grain))
        h_armor[y * W + x] = h_val
        shade = 0.45 if seam else (1.18 if (rivet or bevel_hi) else 1.0 + grain * 1.5)
        idx = (y * W + x) * 4
        c_armor[idx] = min(1.0, 0.29 * shade)
        c_armor[idx+1] = min(1.0, 0.33 * shade)
        c_armor[idx+2] = min(1.0, 0.26 * shade)
        c_armor[idx+3] = 1.0

armor_alb = save_img("armor_albedo", W, W, c_armor, False)
armor_nrm = save_img("armor_normal", W, W, height_to_normal(h_armor, W, W, 3.0), True)

# 2. Generate Off-Road Tire Tread Albedo + Normal Map
T = 256
h_tire = [0.4] * (T * T)
c_tire = [0.0] * (T * T * 4)
for y in range(T):
    for x in range(T):
        lug = ((y // 16) % 2 == 0) and (20 < x < 236) and not (122 < x < 134)
        h_val = 0.85 if lug else 0.2
        h_tire[y * T + x] = h_val
        base = 0.11 if lug else 0.05
        idx = (y * T + x) * 4
        c_tire[idx], c_tire[idx+1], c_tire[idx+2], c_tire[idx+3] = base, base, base * 1.05, 1.0

tire_alb = save_img("tire_albedo", T, T, c_tire, False)
tire_nrm = save_img("tire_normal", T, T, height_to_normal(h_tire, T, T, 4.0), True)
print("TEXTURES GENERATED!")
def build_textured_mat(name, alb_path, nrm_path, tint=(1,1,1,1), metallic=0.45, roughness=0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = bpy.data.images.load(alb_path)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = tint
    nt.links.new(tex_alb.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    tex_nrm.image = bpy.data.images.load(nrm_path)
    tex_nrm.image.colorspace_settings.name = 'Non-Color'
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 0.85
    nt.links.new(tex_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def apply_box_uv(obj, scale=1.2):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co * scale
            if az >= ax and az >= ay: loop[uv_layer].uv = (co.x, co.y)
            elif ax >= ay: loop[uv_layer].uv = (co.y, co.z)
            else: loop[uv_layer].uv = (co.x, co.z)
    bm.to_mesh(obj.data)
    bm.free()

def retexture_glb(filename, rules):
    path = os.path.join(mod_dir, filename)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            apply_box_uv(obj, 1.4)
            obj.data.materials.clear()
            for prefix, mat_fn in rules:
                if obj.name.startswith(prefix):
                    obj.data.materials.append(mat_fn())
                    break
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True)

retexture_glb("chassis_viper_mk2.glb", [
    ("ViperMk2_Hull", lambda: build_textured_mat("Hull_Mat", armor_alb, armor_nrm, (1.0, 1.0, 1.0, 1), 0.4, 0.45)),
    ("ViperMk2_Engine", lambda: build_textured_mat("Eng_Mat", armor_alb, armor_nrm, (0.45, 0.48, 0.5, 1), 0.65, 0.38))
])
retexture_glb("prop_wheels_mk2.glb", [
    ("Wheel_", lambda: build_textured_mat("Tire_Mat", tire_alb, tire_nrm, (1.0, 1.0, 1.0, 1), 0.05, 0.82)),
    ("Axle_", lambda: build_textured_mat("Axle_Mat", armor_alb, armor_nrm, (0.5, 0.52, 0.55, 1), 0.75, 0.35))
])
retexture_glb("turret_light_cannon_mk2.glb", [
    ("Turret_Head", lambda: build_textured_mat("Turret_Mat", armor_alb, armor_nrm, (1.08, 1.1, 1.05, 1), 0.45, 0.42)),
    ("Turret_Barrel", lambda: build_textured_mat("Gun_Mat", armor_alb, armor_nrm, (0.4, 0.42, 0.45, 1), 0.85, 0.28))
])
print("SUCCESS: All Viper Mk2 GLBs updated with PS2 textures & normal maps!")
