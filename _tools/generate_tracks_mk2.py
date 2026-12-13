import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
os.makedirs(tex_dir, exist_ok=True)
os.makedirs(mod_dir, exist_ok=True)

def height_to_normal(h_map, w, h, strength=3.5):
    norm = [0.0] * (w * h * 4)
    for y in range(h):
        for x in range(w):
            l = h_map[y * w + ((x - 1) % w)]
            r = h_map[y * w + ((x + 1) % w)]
            u = h_map[((y - 1) % h) * w + x]
            d = h_map[((y + 1) % h) * w + x]
            dx, dy, dz = (l - r) * strength, (u - d) * strength, 1.0
            inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz)
            idx = (y * w + x) * 4
            norm[idx], norm[idx+1], norm[idx+2], norm[idx+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0
    return norm

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels
    p = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = p
    img.file_format = 'PNG'
    img.save()
    return p

W = 256
h_trk = [0.4] * (W * W)
c_trk = [0.0] * (W * W * 4)
for y in range(W):
    for x in range(W):
        link = (x % 32) < 22
        guide_tooth = (114 < y < 142) and ((x % 32) < 14)
        grouser = ((x % 32) in (4, 5, 16, 17)) and (24 < y < 232)
        hv = 0.95 if (guide_tooth or grouser) else (0.65 if link else 0.15)
        h_trk[y * W + x] = hv
        shade = 0.24 if grouser else (0.16 if link else 0.06)
        idx = (y * W + x) * 4
        c_trk[idx], c_trk[idx+1], c_trk[idx+2], c_trk[idx+3] = shade, shade * 1.02, shade * 1.05, 1.0

trk_alb = save_img("track_albedo", W, W, c_trk, False)
trk_nrm = save_img("track_normal", W, W, height_to_normal(h_trk, W, W, 4.0), True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, alb, nrm, tint=(1,1,1,1), met=0.65, rough=0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met
    bsdf.inputs["Roughness"].default_value = rough
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 1.0; mix.inputs["B"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["A"]); nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.9
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

armor_alb = os.path.join(tex_dir, "armor_albedo.png")
armor_nrm = os.path.join(tex_dir, "armor_normal.png")
mat_belt = make_mat("Track_Belt_Mat", trk_alb, trk_nrm, (1,1,1,1), 0.7, 0.48)
mat_frame = make_mat("Track_Frame_Mat", armor_alb, armor_nrm, (0.85, 0.9, 0.82, 1), 0.5, 0.45)
mat_wheel = make_mat("RoadWheel_Mat", armor_alb, armor_nrm, (0.45, 0.48, 0.45, 1), 0.75, 0.35)

profile = [(0.82, 0.08), (1.05, 0.36), (0.88, 0.54), (-0.88, 0.54), (-1.05, 0.36), (-0.82, 0.08)]
dists = [0.0]
for i in range(len(profile)):
    p0, p1 = profile[i], profile[(i + 1) % len(profile)]
    dists.append(dists[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))

objs = []
for side, x_pos in [("L", -0.68), ("R", 0.68)]:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    w_half = 0.17
    verts_l = [bm.verts.new((x_pos - w_half, y, z)) for (y, z) in profile]
    verts_r = [bm.verts.new((x_pos + w_half, y, z)) for (y, z) in profile]
    n = len(profile)
    for i in range(n):
        ni = (i + 1) % n
        f = bm.faces.new((verts_l[i], verts_r[i], verts_r[ni], verts_l[ni]))
        u0, u1 = dists[i] * 1.6, dists[i + 1] * 1.6
        for loop, uv in zip(f.loops, [(u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)]):
            loop[uv_layer].uv = uv
    bm.faces.new(verts_l[::-1]); bm.faces.new(verts_r)
    mesh = bpy.data.meshes.new(f"TrackBelt_{side}_Mesh")
    bm.to_mesh(mesh); bm.free()
    belt = bpy.data.objects.new(f"TrackBelt_{side}", mesh)
    bpy.context.collection.objects.link(belt); belt.data.materials.append(mat_belt); objs.append(belt)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos, 0.0, 0.32))
    frame = bpy.context.active_object; frame.name = f"TrackFrame_{side}"
    frame.scale = (0.26, 1.55, 0.34); bpy.ops.object.transform_apply(scale=True)
    frame.data.materials.append(mat_frame); objs.append(frame)

    for idx, y_w in enumerate([0.66, 0.22, -0.22, -0.66]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.18, depth=0.30, location=(x_pos, y_w, 0.24), rotation=(0, math.radians(90), 0))
        rw = bpy.context.active_object; rw.name = f"RoadWheel_{side}{idx}"
        rw.data.materials.append(mat_wheel); objs.append(rw)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "prop_tracks_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: prop_tracks_mk2.glb exported!")
