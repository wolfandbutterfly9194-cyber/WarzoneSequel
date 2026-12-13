import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
armor_alb = os.path.join(tex_dir, "armor_albedo.png")
armor_nrm = os.path.join(tex_dir, "armor_normal.png")

def make_mat(name, tint=(1,1,1,1), met=0.50, rough=0.38, emit=(0,0,0,1), emit_str=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    if emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_str
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(armor_alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(armor_nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.25
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.014, uv_s=1.6):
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
mat_team = make_mat("HoverPad_TeamArmor", (1.05, 1.08, 1.12, 1.0), 0.48, 0.36)
mat_dark = make_mat("Hover_DarkMetal", (0.24, 0.27, 0.30, 1.0), 0.82, 0.32)
mat_chrome = make_mat("Hover_TexturedChrome", (1.35, 1.40, 1.46, 1.0), 0.90, 0.22)
mat_coil = make_mat("Hover_CopperCoil", (1.35, 0.82, 0.38, 1.0), 0.88, 0.26)
mat_grav = make_mat("ElectroGrav_Field", (0.25, 0.92, 1.0, 1.0), 0.15, 0.15, (0.20, 0.88, 1.0, 1.0), 4.8)

objs = []

# Central Gravitic Core
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.28))
core = bpy.context.active_object; core.name = "GraviticCore"
core.scale = (0.76, 1.72, 0.14); bpy.ops.object.transform_apply(scale=True)
finish_part(core, 0.02); core.data.materials.append(mat_dark); objs.append(core)

# Four Corner Hover Nacelles with Segmented Two-Tone Sloped Top Plates (Project Blue + Dark Textured Metal)
pad_coords = [("FL", -0.92, 0.74), ("FR", 0.92, 0.74), ("RL", -0.92, -0.70), ("RR", 0.92, -0.70)]
for tag, px, py in pad_coords:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px * 0.60, py, 0.34))
    arm = bpy.context.active_object; arm.name = f"GravArm_{tag}"
    arm.scale = (0.68, 0.24, 0.12); bpy.ops.object.transform_apply(scale=True)
    finish_part(arm, 0.015); arm.data.materials.append(mat_dark); objs.append(arm)

    # Dark Textured-Metal Center Cap Hub on Top
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.22, depth=0.05, location=(px, py, 0.415), rotation=(0, 0, math.radians(22.5)))
    hub = bpy.context.active_object; hub.name = f"HoverTopHub_{tag}"
    finish_part(hub, 0.01); hub.data.materials.append(mat_dark); objs.append(hub)

    # 8 Individual Sloped Armor Segment Plates around the pad (alternating Team Color & Dark Textured Metal!)
    for s_idx in range(8):
        a0 = math.radians(s_idx * 45.0 - 19.5)
        a1 = math.radians(s_idx * 45.0 + 19.5)
        r_in, r_out = 0.21, 0.43
        z_in_t, z_in_b = 0.425, 0.365
        z_out_t, z_out_b = 0.325, 0.285

        bm_s = bmesh.new()
        v0 = bm_s.verts.new((px + math.cos(a0)*r_in,  py + math.sin(a0)*r_in,  z_in_b))
        v1 = bm_s.verts.new((px + math.cos(a1)*r_in,  py + math.sin(a1)*r_in,  z_in_b))
        v2 = bm_s.verts.new((px + math.cos(a1)*r_out, py + math.sin(a1)*r_out, z_out_b))
        v3 = bm_s.verts.new((px + math.cos(a0)*r_out, py + math.sin(a0)*r_out, z_out_b))
        v4 = bm_s.verts.new((px + math.cos(a0)*r_in,  py + math.sin(a0)*r_in,  z_in_t))
        v5 = bm_s.verts.new((px + math.cos(a1)*r_in,  py + math.sin(a1)*r_in,  z_in_t))
        v6 = bm_s.verts.new((px + math.cos(a1)*r_out, py + math.sin(a1)*r_out, z_out_t))
        v7 = bm_s.verts.new((px + math.cos(a0)*r_out, py + math.sin(a0)*r_out, z_out_t))
        for face_v in [(v0,v3,v2,v1), (v4,v5,v6,v7), (v0,v1,v5,v4), (v2,v3,v7,v6), (v1,v2,v6,v5), (v3,v0,v4,v7)]:
            bm_s.faces.new(face_v)
        sm = bpy.data.meshes.new(f"HoverSeg_{tag}_{s_idx}_Mesh"); bm_s.to_mesh(sm); bm_s.free()
        is_team = (s_idx % 2 == 0)
        seg_name = f"HoverPad_Seg_{tag}_{s_idx}" if is_team else f"HoverDark_Seg_{tag}_{s_idx}"
        seg = bpy.data.objects.new(seg_name, sm)
        bpy.context.collection.objects.link(seg)
        finish_part(seg, 0.008, 1.8)
        seg.data.materials.append(mat_team if is_team else mat_dark)
        objs.append(seg)

    # Copper Induction Coil & Dark Textured-Grey Lower Skirting Housing + Emitter Core
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.35, depth=0.05, location=(px, py, 0.265))
    coil = bpy.context.active_object; coil.name = f"HoverCoil_{tag}"
    finish_part(coil, 0.008); coil.data.materials.append(mat_coil); objs.append(coil)

    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.36, radius2=0.39, depth=0.08, location=(px, py, 0.21), rotation=(0, 0, math.radians(22.5)))
    rim = bpy.context.active_object; rim.name = f"HoverLower_Rim_{tag}"
    finish_part(rim, 0.014); rim.data.materials.append(mat_dark); objs.append(rim)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.29, depth=0.04, location=(px, py, 0.165))
    em = bpy.context.active_object; em.name = f"GravEmitter_{tag}"
    em.data.materials.append(mat_grav); objs.append(em)
# Twin Rear Booster Tubes with Textured Chrome Mounting Brackets (No Funnels)
mat_exhaust_port = bpy.data.materials.new(name="Thruster_DarkPort"); mat_exhaust_port.use_nodes = True
bsdf_ep = mat_exhaust_port.node_tree.nodes.get("Principled BSDF")
bsdf_ep.inputs["Base Color"].default_value = (0.012, 0.018, 0.028, 1.0)
bsdf_ep.inputs["Metallic"].default_value = 0.15
bsdf_ep.inputs["Roughness"].default_value = 0.92

for side, sign in [("L", -1.0), ("R", 1.0)]:
    tx = sign * 0.44
    # Straight Project Blue Booster Tube with Deep Recessed Concave Exhaust Ingress (no flared funnel)
    bm_t = bmesh.new(); segs = 20
    # Profile along Y: front cap (-0.72) -> straight outer wall -> rear rim (-1.36) -> deep inward concave cavity (-1.20)
    t_prof = [
        (-0.72, 0.000, 0),
        (-0.72, 0.165, 0),
        (-0.75, 0.180, 0),
        (-1.34, 0.180, 0),
        (-1.36, 0.165, 0), # Rear outer rim
        (-1.36, 0.138, 1), # Inner exhaust lip
        (-1.26, 0.095, 1), # Concave inward ingress slope
        (-1.20, 0.045, 2), # Deep ion core throat
        (-1.20, 0.000, 2),
    ]
    t_rings = [[bm_t.verts.new((tx + math.cos(2*math.pi*s/segs)*pr, py, 0.46 + math.sin(2*math.pi*s/segs)*pr)) for s in range(segs)] for py, pr, _ in t_prof]
    for i in range(len(t_rings) - 1):
        r0, r1 = t_rings[i], t_rings[i + 1]
        m_idx = t_prof[i+1][2]
        for s in range(segs):
            ns = (s + 1) % segs
            face = bm_t.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            face.material_index = m_idx
    t_mesh = bpy.data.meshes.new(f"Thruster_{side}_Mesh"); bm_t.to_mesh(t_mesh); bm_t.free()
    for p in t_mesh.polygons: p.use_smooth = True
    thr = bpy.data.objects.new(f"Thruster_{side}", t_mesh)
    bpy.context.collection.objects.link(thr)
    thr.data.materials.append(mat_team)
    thr.data.materials.append(mat_dark)
    thr.data.materials.append(mat_exhaust_port)
    objs.append(thr)

    # Two Textured Chrome Clamping Brackets & Struts anchoring each booster tube to the hull
    for b_idx, by in enumerate([-0.86, -1.18]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.205, depth=0.065, location=(tx, by, 0.46), rotation=(math.radians(90), 0, 0))
        clamp = bpy.context.active_object; clamp.name = f"ThrusterBracketRing_{side}_{b_idx}"
        finish_part(clamp, 0.008, 2.0); clamp.data.materials.append(mat_chrome); objs.append(clamp)

        # Chrome Mounting Strut bridging from inner hull side into the booster bracket
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sign * 0.30, by, 0.46))
        brace = bpy.context.active_object; brace.name = f"ThrusterBracketArm_{side}_{b_idx}"
        brace.scale = (0.28, 0.075, 0.14); bpy.ops.object.transform_apply(scale=True)
        finish_part(brace, 0.008, 2.0); brace.data.materials.append(mat_chrome); objs.append(brace)

    # Thruster Plume Socket at rear nozzle
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(tx, -1.38, 0.46))
    sock = bpy.context.active_object; sock.name = f"Socket_Thruster_{side}"; objs.append(sock)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "prop_hover_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Segmented two-tone Hover Mk2 & chrome-bracketed booster tubes exported!")
