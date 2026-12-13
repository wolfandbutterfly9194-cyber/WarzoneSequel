import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
armor_alb = os.path.join(tex_dir, "armor_albedo.png")
armor_nrm = os.path.join(tex_dir, "armor_normal.png")

def height_to_normal(h_map, w, h, strength=4.5):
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
    return p

# High-Contrast Steel Tank Tread Texture (bright grousers + dark pin gaps so UV scrolling pops!)
W = 256
h_trk = [0.3] * (W * W); c_trk = [0.0] * (W * W * 4)
for y in range(W):
    for x in range(W):
        phase = x % 32
        gap = phase >= 26
        grouser = (phase in (3, 4, 5, 16, 17, 18)) and (16 < y < 240)
        center_rib = (112 < y < 144) and not gap
        hv = 0.08 if gap else (0.98 if (grouser or center_rib) else 0.55)
        h_trk[y * W + x] = hv
        shade = 0.09 if gap else (0.68 if grouser else (0.52 if center_rib else 0.30))
        idx = (y * W + x) * 4
        c_trk[idx], c_trk[idx+1], c_trk[idx+2], c_trk[idx+3] = shade, shade * 1.02, shade * 1.05, 1.0

trk_alb = save_img("track_albedo", W, W, c_trk, False)
trk_nrm = save_img("track_normal", W, W, height_to_normal(h_trk, W, W, 4.5), True)

def make_mat(name, alb, nrm, tint=(1,1,1,1), met=0.45, rough=0.40, emit=(0,0,0,1), emit_str=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_str
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.1
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.022):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * 1.5
            l[uvl].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()
# 1. REBUILD TRACKS MK2 (Open Track Loop + Bright Steel Links + Road Wheels + Project Blue Armored Skirt)
bpy.ops.wm.read_factory_settings(use_empty=True)
mat_belt = make_mat("Track_Belt_Mat", trk_alb, trk_nrm, (1.0, 1.0, 1.0, 1.0), 0.55, 0.42)
mat_skirt = make_mat("TrackSkirt_BlueMat", armor_alb, armor_nrm, (0.52, 0.72, 0.44, 1.0), 0.45, 0.38)
mat_bogie = make_mat("TrackBogie_Dark", armor_alb, armor_nrm, (0.35, 0.38, 0.42, 1.0), 0.75, 0.35)
mat_wheel = make_mat("TrackWheel_Silver", armor_alb, armor_nrm, (1.65, 1.70, 1.78, 1.0), 0.60, 0.30)

profile = [(0.86, 0.06), (1.12, 0.32), (0.94, 0.52), (-0.94, 0.52), (-1.12, 0.32), (-0.86, 0.06)]
dists = [0.0]
for i in range(len(profile)):
    p0, p1 = profile[i], profile[(i + 1) % len(profile)]
    dists.append(dists[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))

objs = []
for y_ax in (0.65, -0.65):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_ax, 0.30))
    ax = bpy.context.active_object; ax.name = f"TrackCrossBeam_{y_ax}"
    ax.scale = (1.72, 0.24, 0.18); bpy.ops.object.transform_apply(scale=True)
    finish_part(ax, 0.02); ax.data.materials.append(mat_bogie); objs.append(ax)

for side, sign in [("L", -1.0), ("R", 1.0)]:
    x_pos = sign * 0.88
    # Open-sided Track Belt (so road wheels are visible inside the loop!)
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.verify()
    w_half = 0.18
    vl = [bm.verts.new((x_pos - w_half, y, z)) for (y, z) in profile]
    vr = [bm.verts.new((x_pos + w_half, y, z)) for (y, z) in profile]
    n = len(profile)
    for i in range(n):
        ni = (i + 1) % n
        f = bm.faces.new((vl[i], vr[i], vr[ni], vl[ni]))
        u0, u1 = dists[i] * 1.8, dists[i + 1] * 1.8
        for loop, uv in zip(f.loops, [(u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)]):
            loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(f"TrackBelt_{side}_Mesh"); bm.to_mesh(mesh); bm.free()
    belt = bpy.data.objects.new(f"TrackBelt_{side}", mesh); bpy.context.collection.objects.link(belt)
    belt.data.materials.append(mat_belt); objs.append(belt)

    # Inner Suspension Spine (recessed behind road wheels)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos - sign * 0.06, 0.0, 0.30))
    spine = bpy.context.active_object; spine.name = f"TrackFrame_{side}"
    spine.scale = (0.14, 1.65, 0.24); bpy.ops.object.transform_apply(scale=True)
    spine.data.materials.append(mat_bogie); objs.append(spine)

    # 5 Exposed Silver-Rimmed Road Wheels + Drive Sprockets inside the track loop
    wheel_specs = [(0.92, 0.34, 0.16), (0.55, 0.21, 0.16), (0.0, 0.21, 0.16), (-0.55, 0.21, 0.16), (-0.92, 0.34, 0.16)]
    for idx, (yw, zw, rad) in enumerate(wheel_specs):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=rad, depth=0.30, location=(x_pos, yw, zw), rotation=(0, math.radians(90), 0))
        rw = bpy.context.active_object; rw.name = f"RoadWheel_{side}{idx}"
        finish_part(rw, 0.015); rw.data.materials.append(mat_wheel); objs.append(rw)

    # Slanted Armored Side Skirt covering the upper half of the tracks (like Wheels Mk2)
    bm_s = bmesh.new()
    s_secs = [
        (-1.16, 0.56, 0.94, 1.12, 0.38, 0.64, 0.42),
        ( 0.00, 0.56, 0.94, 1.12, 0.38, 0.64, 0.42),
        ( 1.16, 0.56, 0.94, 1.12, 0.38, 0.64, 0.42),
    ]
    sr = [[bm_s.verts.new((sign*xi, y, zb)), bm_s.verts.new((sign*xi, y, zt)), bm_s.verts.new((sign*xm, y, zt)), bm_s.verts.new((sign*xo, y, zl)), bm_s.verts.new((sign*(xo-0.05), y, zb))] for (y, xi, xm, xo, zb, zt, zl) in s_secs]
    for i in range(len(sr) - 1):
        r0, r1 = sr[i], sr[i + 1]
        for j in range(5):
            nj = (j + 1) % 5
            bm_s.faces.new((r0[j], r0[nj], r1[nj], r1[j]) if sign > 0 else (r0[nj], r0[j], r1[j], r1[nj]))
    bm_s.faces.new(sr[0][::-1] if sign > 0 else sr[0]); bm_s.faces.new(sr[-1] if sign > 0 else sr[-1][::-1])
    sm = bpy.data.meshes.new(f"TrackSkirt_{side}_Mesh"); bm_s.to_mesh(sm); bm_s.free()
    skirt = bpy.data.objects.new(f"TrackSkirt_{side}", sm); bpy.context.collection.objects.link(skirt)
    finish_part(skirt, 0.022); skirt.data.materials.append(mat_skirt); objs.append(skirt)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "prop_tracks_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)

# 2. REBUILD HOVER MK2 (4 Electro-Gravitic Reversal Pads + Twin Rear Drive Thrusters)
bpy.ops.wm.read_factory_settings(use_empty=True)
mat_pod = make_mat("HoverPad_Armor", armor_alb, armor_nrm, (0.52, 0.72, 0.44, 1.0), 0.48, 0.36)
mat_strut = make_mat("HoverStrut_Metal", armor_alb, armor_nrm, (0.36, 0.40, 0.44, 1.0), 0.80, 0.30)
mat_grav = make_mat("ElectroGrav_Field", armor_alb, armor_nrm, (0.20, 0.90, 1.0, 1.0), 0.2, 0.2, (0.15, 0.85, 1.0, 1.0), 4.2)
mat_jet = make_mat("Thruster_Jet", armor_alb, armor_nrm, (0.35, 0.85, 1.0, 1.0), 0.2, 0.2, (0.25, 0.80, 1.0, 1.0), 4.8)

h_objs = []

# Central Underslung Gravitic Capacitor Core (connects hull cleanly to outriggers)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.28))
core = bpy.context.active_object; core.name = "GraviticCore"
core.scale = (0.76, 1.65, 0.14); bpy.ops.object.transform_apply(scale=True)
finish_part(core, 0.02); core.data.materials.append(mat_strut); h_objs.append(core)

# 4 Large Electro-Gravitic Reversal Pads (FL, FR, RL, RR) with Outrigger Struts & Glowing Underside Emitters
pad_coords = [("FL", -0.82, 0.72), ("FR", 0.82, 0.72), ("RL", -0.82, -0.68), ("RR", 0.82, -0.68)]
for tag, px, py in pad_coords:
    # Heavy Outrigger Strut connecting hull to hover pad
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px * 0.62, py, 0.34))
    arm = bpy.context.active_object; arm.name = f"GravArm_{tag}"
    arm.scale = (0.58, 0.22, 0.12); bpy.ops.object.transform_apply(scale=True)
    finish_part(arm, 0.015); arm.data.materials.append(mat_strut); h_objs.append(arm)

    # Armored Octagonal Electro-Gravitic Pad Housing
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.40, depth=0.16, location=(px, py, 0.30), rotation=(0, 0, math.radians(22.5)))
    pad = bpy.context.active_object; pad.name = f"HoverPad_{tag}"
    finish_part(pad, 0.025); pad.data.materials.append(mat_pod); h_objs.append(pad)

    # Glowing Electro-Gravitic Field Emitter Ring Underneath Pad
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.31, depth=0.05, location=(px, py, 0.20))
    em = bpy.context.active_object; em.name = f"GravEmitter_{tag}"
    em.data.materials.append(mat_grav); h_objs.append(em)

# Twin Rear Vector Drive Propulsion Thrusters
for side, sign in [("L", -1.0), ("R", 1.0)]:
    tx = sign * 0.44
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.18, depth=0.58, location=(tx, -1.02, 0.46), rotation=(math.radians(90), 0, 0))
    thr = bpy.context.active_object; thr.name = f"Thruster_{side}"
    finish_part(thr, 0.02); thr.data.materials.append(mat_pod); h_objs.append(thr)

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.13, depth=0.06, location=(tx, -1.32, 0.46), rotation=(math.radians(90), 0, 0))
    noz = bpy.context.active_object; noz.name = f"ThrusterGlow_{side}"
    noz.data.materials.append(mat_jet); h_objs.append(noz)

bpy.ops.object.select_all(action='DESELECT')
for o in h_objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "prop_hover_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Armored Tracks Mk2 & 4-Pad Electro-Gravitic Hover Mk2 exported!")
