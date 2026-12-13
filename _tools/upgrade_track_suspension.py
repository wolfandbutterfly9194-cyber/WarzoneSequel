import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
cob_alb = os.path.join(tex_dir, "armor_albedo.png")
cob_nrm = os.path.join(tex_dir, "armor_normal.png")
trk_alb = os.path.join(tex_dir, "track_albedo.png")
trk_nrm = os.path.join(tex_dir, "track_normal.png")

def make_mat(name, alb, nrm, tint=(1,1,1,1), met=0.50, rough=0.38):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.25
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.018, uv_s=1.6):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uvl].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

bpy.ops.wm.read_factory_settings(use_empty=True)
mat_belt = make_mat("Track_Belt_Mat", trk_alb, trk_nrm, (1.0, 1.0, 1.0, 1.0), 0.55, 0.42)
mat_skirt = make_mat("TrackSkirt_BlueMat", cob_alb, cob_nrm, (1.05, 1.08, 1.12, 1.0), 0.45, 0.38)
mat_housing = make_mat("Torsion_DarkHousing", cob_alb, cob_nrm, (0.24, 0.26, 0.29, 1.0), 0.82, 0.34)
mat_torsion = make_mat("Torsion_SteelShaft", cob_alb, cob_nrm, (1.15, 1.20, 1.25, 1.0), 0.88, 0.26)
mat_bronze = make_mat("SwingArm_BronzeAcc", cob_alb, cob_nrm, (1.28, 0.96, 0.46, 1.0), 0.78, 0.30)
mat_wheel = make_mat("TrackWheel_Silver", cob_alb, cob_nrm, (1.65, 1.70, 1.78, 1.0), 0.62, 0.28)
profile = [(0.86, 0.06), (1.12, 0.32), (0.94, 0.52), (-0.94, 0.52), (-1.12, 0.32), (-0.86, 0.06)]
dists = [0.0]
for i in range(len(profile)):
    p0, p1 = profile[i], profile[(i + 1) % len(profile)]
    dists.append(dists[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))

objs = []

# 1. HEAVY CROSS-CHASSIS TORSION TUBE HOUSINGS & RIBBED STEEL TORSION BARS
for idx, y_ax in enumerate([0.78, 0.38, -0.02, -0.42, -0.82]):
    # Outer dark gunmetal torsion housing sleeve
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.072, depth=1.18, location=(0.0, y_ax, 0.27), rotation=(0, math.radians(90), 0))
    sleeve = bpy.context.active_object; sleeve.name = f"TorsionHousing_{idx}"
    finish_part(sleeve, 0.008, 2.2); sleeve.data.materials.append(mat_housing); objs.append(sleeve)

    # Inner bright steel torsion bar shaft extending to the bogies
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.044, depth=1.64, location=(0.0, y_ax, 0.27), rotation=(0, math.radians(90), 0))
    shaft = bpy.context.active_object; shaft.name = f"TorsionShaft_{idx}"
    shaft.data.materials.append(mat_torsion); objs.append(shaft)

    # Bronze/brass ribbed locking collars where torsion bars meet the hull & bogies
    for cx in (-0.60, -0.34, 0.34, 0.60):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.082, depth=0.055, location=(cx, y_ax, 0.27), rotation=(0, math.radians(90), 0))
        collar = bpy.context.active_object; collar.name = f"TorsionCollar_{idx}_{cx}"
        finish_part(collar, 0.006, 2.5); collar.data.materials.append(mat_bronze); objs.append(collar)

for side, sign in [("L", -1.0), ("R", 1.0)]:
    x_pos = sign * 0.88

    # 2. TRACK BELT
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

    # 3. STEPPED ARMORED INNER BOGIE SPINE
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos - sign * 0.09, 0.0, 0.29))
    spine = bpy.context.active_object; spine.name = f"TrackFrame_{side}"
    spine.scale = (0.14, 1.72, 0.20); bpy.ops.object.transform_apply(scale=True)
    finish_part(spine, 0.015, 1.6); spine.data.materials.append(mat_housing); objs.append(spine)

    # 4. 5 ROAD WHEELS + ANGLED BRONZE SUSPENSION SWING-ARMS
    wheel_specs = [(0.92, 0.34, 0.16, 0.78), (0.55, 0.21, 0.16, 0.38), (0.0, 0.21, 0.16, -0.02), (-0.55, 0.21, 0.16, -0.42), (-0.92, 0.34, 0.16, -0.82)]
    for idx, (yw, zw, rad, y_tor) in enumerate(wheel_specs):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=rad, depth=0.30, location=(x_pos, yw, zw), rotation=(0, math.radians(90), 0))
        rw = bpy.context.active_object; rw.name = f"RoadWheel_{side}{idx}"
        finish_part(rw, 0.015, 1.8); rw.data.materials.append(mat_wheel); objs.append(rw)

        # Angled hydraulic suspension swing-arm linking torsion shaft to wheel axle
        mid_y = (yw + y_tor) * 0.5
        mid_z = (zw + 0.27) * 0.5
        arm_len = max(0.14, math.hypot(yw - y_tor, zw - 0.27) + 0.06)
        arm_ang = math.atan2(zw - 0.27, yw - y_tor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos - sign * 0.14, mid_y, mid_z))
        arm = bpy.context.active_object; arm.name = f"SwingArm_{side}{idx}"
        arm.scale = (0.06, arm_len, 0.065)
        arm.rotation_euler = (arm_ang, 0, 0)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        finish_part(arm, 0.008, 2.0); arm.data.materials.append(mat_bronze); objs.append(arm)

    # 5. PROJECT BLUE SLANTED ARMORED TRACK SKIRT
    bm_s = bmesh.new()
    s_secs = [
        (-1.22, 0.56, 0.96, 1.15, 0.34, 0.46, 0.34), # Rear angled mudguard lip
        (-0.92, 0.56, 0.98, 1.18, 0.55, 0.72, 0.54), # Rear sprocket crown
        ( 0.92, 0.56, 0.98, 1.18, 0.55, 0.72, 0.54), # Front sprocket crown
        ( 1.22, 0.56, 0.96, 1.15, 0.34, 0.46, 0.34), # Front angled glacis fender lip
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
    finish_part(skirt, 0.022, 1.4); skirt.data.materials.append(mat_skirt); objs.append(skirt)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "prop_tracks_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: High-contrast Torsion Bars, Bronze Swing Arms & Armored Tracks exported!")
