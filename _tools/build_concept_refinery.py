import bpy, bmesh, math, os

bpy.ops.wm.read_factory_settings(use_empty=True)
tex_dir = os.path.abspath("assets/textures")
bld_dir = os.path.abspath("assets/models/buildings")
os.makedirs(tex_dir, exist_ok=True); os.makedirs(bld_dir, exist_ok=True)

def save_img(name, w, h, pixels, is_data=False):
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
    img.pixels = pixels; p = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()
    return p

W = 512
h_steel = [0.5]*(W*W); c_steel = [0.0]*(W*W*4); r_steel = [0.0]*(W*W*4)
h_conc  = [0.5]*(W*W); c_conc  = [0.0]*(W*W*4)
c_haz   = [0.0]*(W*W*4)

for y in range(W):
    for x in range(W):
        idx = (y * W + x) * 4
        n1 = (((x * 1664525 + y * 1013904223) >> 16) & 255) / 255.0
        n2 = math.sin(x * 0.06) * math.cos(y * 0.06) * 0.5 + 0.5
        grime = n1 * 0.12 + n2 * 0.10
        gx = x % 128; gy = y % 128
        seam = 1.0 if (gx < 4 or gy < 4) else 0.0
        grate = 1.0 if ((20 < gx < 108) and (20 < gy < 108) and (gx % 8 < 3) and (gy % 16 < 10)) else 0.0
        rivet = 1.0 if ((gx in (11, 117)) and (gy in (11, 64, 117))) else 0.0
        h_steel[y*W+x] = 0.52 - seam * 0.48 - grate * 0.32 + rivet * 0.28 + grime
        sb = max(0.08, min(0.88, 0.34 - seam * 0.22 - grate * 0.18 + rivet * 0.16 + grime * 0.45))
        c_steel[idx], c_steel[idx+1], c_steel[idx+2], c_steel[idx+3] = sb * 0.96, sb * 0.98, sb * 1.04, 1.0
        rv = max(0.24, min(0.92, 0.45 + seam * 0.40 + grate * 0.30 + n1 * 0.20))
        r_steel[idx], r_steel[idx+1], r_steel[idx+2], r_steel[idx+3] = rv, rv, rv, 1.0

        # Weathered Light Concrete Slab Texture (for Hexagonal Pit Doors & Top Concrete Deck)
        cseam = 1.0 if (gx < 3 or gy < 3) else 0.0
        h_conc[y*W+x] = 0.52 - cseam * 0.42 + grime * 0.85
        cb = max(0.22, min(0.86, 0.62 - cseam * 0.26 + (n1 - 0.5) * 0.14 - n2 * 0.08))
        c_conc[idx], c_conc[idx+1], c_conc[idx+2], c_conc[idx+3] = cb * 1.02, cb * 1.00, cb * 0.96, 1.0

        # Diagonal Yellow & Charcoal Hazard Warning Stripes
        stripe = ((x + y) // 24) % 2 == 0
        if stripe:
            c_haz[idx], c_haz[idx+1], c_haz[idx+2], c_haz[idx+3] = 0.78 * (0.85 + grime*0.3), 0.56 * (0.85 + grime*0.3), 0.10, 1.0
        else:
            c_haz[idx], c_haz[idx+1], c_haz[idx+2], c_haz[idx+3] = 0.14, 0.15, 0.17, 1.0

def to_nrm(hmap, s=5.5):
    out = [0.0]*(W*W*4)
    for y in range(W):
        for x in range(W):
            l = hmap[y*W+((x-1)%W)]; r = hmap[y*W+((x+1)%W)]
            u = hmap[((y-1)%W)*W+x]; d = hmap[((y+1)%W)*W+x]
            dx, dy, dz = (l - r) * s, (u - d) * s, 1.0
            inv = 1.0 / math.sqrt(dx*dx + dy*dy + dz*dz); i = (y*W+x)*4
            out[i], out[i+1], out[i+2], out[i+3] = dx*inv*0.5+0.5, dy*inv*0.5+0.5, dz*inv*0.5+0.5, 1.0
    return out

st_alb = save_img("ref_gunmetal_albedo", W, W, c_steel, False)
st_nrm = save_img("ref_gunmetal_normal", W, W, to_nrm(h_steel, 6.0), True)
st_rgh = save_img("ref_gunmetal_rough", W, W, r_steel, True)
cn_alb = save_img("ref_concrete_albedo", W, W, c_conc, False)
cn_nrm = save_img("ref_concrete_normal", W, W, to_nrm(h_conc, 4.5), True)
hz_alb = save_img("ref_hazard_albedo", W, W, c_haz, False)
def make_mat(name, alb, nrm, met=0.75, rgh=0.38, rgh_map=None, emit=(0,0,0,1), emit_s=0.0):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met
    if rgh_map:
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = bpy.data.images.load(rgh_map); tr.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rgh
    if emit_s > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit; bsdf.inputs["Emission Strength"].default_value = emit_s
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.4
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def finish_part(obj, bev=0.025, uv_s=0.28):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * uv_s
            l[uv].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

mat_gun   = make_mat("Ref_Gunmetal", st_alb, st_nrm, 0.82, 0.36, st_rgh)
mat_conc  = make_mat("Ref_Concrete", cn_alb, cn_nrm, 0.12, 0.68)
mat_haz   = make_mat("Ref_Hazard",   hz_alb, st_nrm, 0.45, 0.42)
mat_glow  = make_mat("Ref_CyanGlow", st_alb, st_nrm, 0.15, 0.12, None, (0.14, 0.78, 1.0, 1.0), 2.2)
mat_ore   = make_mat("Ref_OreMound", cn_alb, cn_nrm, 0.35, 0.25, None, (0.18, 0.72, 1.0, 1.0), 1.9)
robjs = []

S = 1.5; pit_y = -2.15 * S; hex_r = 1.72 * S; outer_hex_r = 2.12 * S

# Extended Foundation Grating Pad with Forward Hexagonal Cut-Out & Perimeter Tie-Down Lugs
bm_pad = bmesh.new(); uv_p = bm_pad.loops.layers.uv.verify()
rect_pts = [(-3.75 * S, -4.25 * S), (3.75 * S, -4.25 * S), (3.75 * S, 4.45 * S), (-3.75 * S, 4.45 * S)]
hex_pts = [(math.cos(math.radians(k * 60.0)) * outer_hex_r, pit_y + math.sin(math.radians(k * 60.0)) * outer_hex_r) for k in range(6)]
deck_top_r = [bm_pad.verts.new((px, py, 0.22)) for px, py in rect_pts]
deck_bot_r = [bm_pad.verts.new((px, py, -0.35)) for px, py in rect_pts]
deck_top_h = [bm_pad.verts.new((px, py, 0.22)) for px, py in hex_pts]
for i in range(4):
    ni = (i + 1) % 4; bm_pad.faces.new((deck_bot_r[i], deck_bot_r[ni], deck_top_r[ni], deck_top_r[i]))
for fv in [
    (deck_top_r[0], deck_top_r[1], deck_top_h[5], deck_top_h[4]), (deck_top_r[1], deck_top_h[0], deck_top_h[5]),
    (deck_top_r[1], deck_top_r[2], deck_top_h[1], deck_top_h[0]), (deck_top_r[2], deck_top_r[3], deck_top_h[2], deck_top_h[1]),
    (deck_top_r[3], deck_top_h[3], deck_top_h[2]), (deck_top_r[3], deck_top_r[0], deck_top_h[4], deck_top_h[3]),
]:
    f = bm_pad.faces.new(fv)
    for l in f.loops: l[uv_p].uv = (l.vert.co.x * 0.28 + 0.5, l.vert.co.y * 0.28 + 0.5)
pad_m = bpy.data.meshes.new("Refinery_DeckMesh"); bm_pad.to_mesh(pad_m); bm_pad.free()
pad = bpy.data.objects.new("Refinery_Pad", pad_m); bpy.context.collection.objects.link(pad); pad.data.materials.append(mat_gun); robjs.append(pad)

# Front Ramp Step + Perimeter Foundation Tie-Down Lugs
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -4.45 * S, 0.10))
step = bpy.context.active_object; step.name = "Refinery_EntryStep"; step.scale = (2.1 * S, 0.55 * S, 0.22); bpy.ops.object.transform_apply(scale=True)
finish_part(step, 0.02); step.data.materials.append(mat_gun); robjs.append(step)

for lx in (-2.4 * S, 2.4 * S):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, -4.34 * S, 0.16))
    lug = bpy.context.active_object; lug.name = f"Ref_TieLugF_{lx}"; lug.scale = (0.36, 0.28, 0.28); bpy.ops.object.transform_apply(scale=True)
    lug.data.materials.append(mat_gun); robjs.append(lug)

# Deep 2.1m Hexagonal Pit with Diagonal Hazard Collar + Concrete Hexagonal Blast Doors
bm_pit = bmesh.new(); uv_pit = bm_pit.loops.layers.uv.verify()
v_rim_out = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*outer_hex_r, pit_y + math.sin(math.radians(k*60.0))*outer_hex_r, 0.30)) for k in range(6)]
v_rim_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*hex_r, pit_y + math.sin(math.radians(k*60.0))*hex_r, 0.30)) for k in range(6)]
v_bot_in  = [bm_pit.verts.new((math.cos(math.radians(k*60.0))*(hex_r*0.78), pit_y + math.sin(math.radians(k*60.0))*(hex_r*0.78), -2.10)) for k in range(6)]
for k in range(6):
    nk = (k + 1) % 6
    fc = bm_pit.faces.new((v_rim_out[k], v_rim_out[nk], v_rim_in[nk], v_rim_in[k])); fc.material_index = 0
    for l in fc.loops: l[uv_pit].uv = (l.vert.co.x * 0.55, l.vert.co.y * 0.55)
    fw = bm_pit.faces.new((v_rim_in[k], v_rim_in[nk], v_bot_in[nk], v_bot_in[k])); fw.material_index = 1
    for l in fw.loops: l[uv_pit].uv = (l.vert.co.x * 0.3, l.vert.co.z * 0.5)
bm_pit.faces.new(v_bot_in).material_index = 2
pit_m = bpy.data.meshes.new("Refinery_3DPitMesh"); bm_pit.to_mesh(pit_m); bm_pit.free()
pit_obj = bpy.data.objects.new("Refinery_3DHexPit", pit_m); bpy.context.collection.objects.link(pit_obj)
pit_obj.data.materials.append(mat_haz); pit_obj.data.materials.append(mat_gun); pit_obj.data.materials.append(mat_glow); robjs.append(pit_obj)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.55, location=(0, pit_y, -1.75))
pit_ore = bpy.context.active_object; pit_ore.name = "Pit_OrePile"; pit_ore.scale = (1.15, 1.15, 0.95); bpy.ops.object.transform_apply(scale=True)
pit_ore.data.materials.append(mat_ore); robjs.append(pit_ore)
for side, sign in [("L", -1.0), ("R", 1.0)]:
    hinge_x = sign * hex_r
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(hinge_x, pit_y, 0.33))
    hinge = bpy.context.active_object; hinge.name = f"HexDoor_{side}"; robjs.append(hinge)
    bm_d = bmesh.new(); uv_d = bm_d.loops.layers.uv.verify()
    ang_top = math.radians(60.0) if sign > 0 else math.radians(120.0)
    ang_bot = math.radians(-60.0) if sign > 0 else math.radians(-120.0)
    pts_2d = [(0.0, 0.0), (math.cos(ang_top)*hex_r - hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_top)*hex_r), (-hinge_x, math.sin(ang_bot)*hex_r), (math.cos(ang_bot)*hex_r - hinge_x, math.sin(ang_bot)*hex_r)]
    bot_v = [bm_d.verts.new((px, py, -0.05)) for px, py in pts_2d]; top_v = [bm_d.verts.new((px, py, 0.05)) for px, py in pts_2d]
    bm_d.faces.new(bot_v[::-1]); ft = bm_d.faces.new(top_v)
    for l in ft.loops: l[uv_d].uv = (l.vert.co.x * 0.25 + 0.5, l.vert.co.y * 0.25 + 0.5)
    for i in range(len(pts_2d)):
        ni = (i + 1) % len(pts_2d); bm_d.faces.new((bot_v[i], bot_v[ni], top_v[ni], top_v[i]))
    dm = bpy.data.meshes.new(f"HexDoorMesh_{side}"); bm_d.to_mesh(dm); bm_d.free()
    leaf = bpy.data.objects.new(f"HexDoorLeaf_{side}", dm); bpy.context.collection.objects.link(leaf)
    leaf.data.materials.append(mat_conc); leaf.parent = hinge; robjs.append(leaf)

    # Open-Truss Lattice Gantry Towers + Laser Emitter Pods
    gx = sign * 2.38 * S
    for dy in (-0.22, 0.22):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, pit_y + dy, 1.45 * S))
        leg = bpy.context.active_object; leg.name = f"Ref_GantryLeg_{side}_{dy}"; leg.scale = (0.14, 0.14, 2.85 * S); bpy.ops.object.transform_apply(scale=True)
        leg.data.materials.append(mat_gun); robjs.append(leg)
    for dz in (0.6 * S, 1.45 * S, 2.3 * S):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, pit_y, dz))
        brace = bpy.context.active_object; brace.name = f"Ref_GantryBrace_{side}_{dz}"; brace.scale = (0.12, 0.52, 0.12); brace.rotation_euler = (math.radians(38), 0, 0)
        bpy.ops.object.transform_apply(scale=True, rotation=True); brace.data.materials.append(mat_gun); robjs.append(brace)

    tip_x = sign * 0.85 * S
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.26, depth=0.62, location=(tip_x, pit_y, 2.45 * S))
    lpod = bpy.context.active_object; lpod.name = f"Ref_LaserPod_{side}"; lpod.data.materials.append(mat_gun); robjs.append(lpod)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.18, location=(tip_x, pit_y, 2.15 * S))
    llens = bpy.context.active_object; llens.name = f"Ref_LaserLens_{side}"; llens.data.materials.append(mat_glow); robjs.append(llens)
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(tip_x, pit_y, 2.12 * S))
    lsock = bpy.context.active_object; lsock.name = f"Socket_RefLaser_{side}"; robjs.append(lsock)

for bz in (2.62 * S, 2.92 * S):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, pit_y, bz))
    beam = bpy.context.active_object; beam.name = f"Ref_TrussChord_{bz}"; beam.scale = (5.0 * S, 0.44, 0.12); bpy.ops.object.transform_apply(scale=True)
    beam.data.materials.append(mat_gun); robjs.append(beam)
for ti in range(-5, 6):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ti * 0.42 * S, pit_y, 2.77 * S))
    diag = bpy.context.active_object; diag.name = f"Ref_TrussDiag_{ti}"; diag.scale = (0.10, 0.36, 0.48); diag.rotation_euler = (0, math.radians(42 if ti % 2 == 0 else -42), 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True); diag.data.materials.append(mat_gun); robjs.append(diag)

# Main Hall + X-Braced Trusses + 4 Detailed Intake Bulkhead Doors + Facade Ladders
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.75 * S, 1.45 * S))
hall = bpy.context.active_object; hall.name = "Refinery_MainHall"; hall.scale = (5.0 * S, 3.5 * S, 2.7 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(hall, 0.04); hall.data.materials.append(mat_gun); robjs.append(hall)

for xi in (-1.6 * S, 0.0, 1.6 * S):
    for ang_y in (42, -42):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(xi, -0.02 * S, 1.45 * S))
        xb = bpy.context.active_object; xb.name = f"Ref_XBrace_{xi}_{ang_y}"; xb.scale = (0.14, 0.14, 3.1 * S); xb.rotation_euler = (0, math.radians(ang_y), 0)
        bpy.ops.object.transform_apply(scale=True, rotation=True); xb.data.materials.append(mat_gun); robjs.append(xb)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.05 * S, 1.05 * S))
hood = bpy.context.active_object; hood.name = "Refinery_IntakeTunnel"; hood.scale = (3.2 * S, 1.15 * S, 1.85 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(hood, 0.03); hood.data.materials.append(mat_gun); robjs.append(hood)

for b_i, bx in enumerate([-1.12 * S, -0.38 * S, 0.38 * S, 1.12 * S]):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, -0.64 * S, 1.02 * S))
    bay = bpy.context.active_object; bay.name = f"Ref_BulkheadDoor_{b_i}"; bay.scale = (0.66 * S, 0.10, 1.55 * S); bpy.ops.object.transform_apply(scale=True)
    finish_part(bay, 0.015); bay.data.materials.append(mat_gun); robjs.append(bay)

# Front Facade Maintenance Ladder on Right Side of Intake
for l_off in (-0.18, 0.18):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.028, depth=2.75 * S, location=(1.88 * S + l_off, -0.08 * S, 1.45 * S))
    rl = bpy.context.active_object; rl.name = f"Ref_FacadeRail_{l_off}"; rl.data.materials.append(mat_gun); robjs.append(rl)
for r_i in range(9):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.02, depth=0.36, location=(1.88 * S, -0.08 * S, (0.25 + r_i * 0.32) * S), rotation=(0, math.radians(90), 0))
    rg = bpy.context.active_object; rg.name = f"Ref_FacadeRung_{r_i}"; rg.data.materials.append(mat_gun); robjs.append(rg)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.75 * S, 2.94 * S))
roof = bpy.context.active_object; roof.name = "Refinery_ArmorRoof"; roof.scale = (5.35 * S, 3.85 * S, 0.34 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(roof, 0.04); roof.data.materials.append(mat_gun); robjs.append(roof)

# Rooftop Control Bridge + Telemetry Console + Armored Hatches
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.85 * S, 0.55 * S, 3.45 * S))
bridge = bpy.context.active_object; bridge.name = "Refinery_ControlBridge"; bridge.scale = (2.4 * S, 1.5 * S, 0.85 * S); bpy.ops.object.transform_apply(scale=True)
finish_part(bridge, 0.03); bridge.data.materials.append(mat_gun); robjs.append(bridge)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.85 * S, -0.22 * S, 3.48 * S))
b_win = bpy.context.active_object; b_win.name = "Refinery_BridgeWindow"; b_win.scale = (1.95 * S, 0.14, 0.34 * S); bpy.ops.object.transform_apply(scale=True)
b_win.data.materials.append(mat_glow); robjs.append(b_win)

for hx in (-1.35 * S, -0.35 * S):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx, 0.55 * S, 3.92 * S))
    hatch = bpy.context.active_object; hatch.name = f"Ref_RoofHatch_{hx}"; hatch.scale = (0.72 * S, 0.95 * S, 0.12); bpy.ops.object.transform_apply(scale=True)
    finish_part(hatch, 0.015); hatch.data.materials.append(mat_gun); robjs.append(hatch)

# Ribbed Gunmetal Spherical Reactor Dome
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.18 * S, location=(-1.45 * S, 2.55 * S, 3.85 * S))
sphere = bpy.context.active_object; sphere.name = "Refinery_ReactorSphere"; sphere.data.materials.append(mat_gun); robjs.append(sphere)
for rot_r in [(0, 0, 0), (0, math.radians(90), 0), (math.radians(90), 0, 0)]:
    bpy.ops.mesh.primitive_torus_add(major_segments=24, minor_segments=8, major_radius=1.21 * S, minor_radius=0.055 * S, location=(-1.45 * S, 2.55 * S, 3.85 * S), rotation=rot_r)
    srib = bpy.context.active_object; srib.name = f"Ref_SphereRib_{rot_r}"; srib.data.materials.append(mat_gun); robjs.append(srib)

# Triple Caged Plasma-Cracking Vessels
for idx_c, cy in enumerate([0.55 * S, 1.75 * S, 2.95 * S]):
    tx = -2.95 * S
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.40 * S, depth=2.15 * S, location=(tx, cy, 1.32 * S))
    tank = bpy.context.active_object; tank.name = f"Refinery_PlasmaTank_{idx_c}"; tank.data.materials.append(mat_glow); robjs.append(tank)
    for cap_z in (0.28 * S, 2.36 * S):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.48 * S, depth=0.22 * S, location=(tx, cy, cap_z))
        cap = bpy.context.active_object; cap.name = f"Ref_TankCap_{idx_c}_{cap_z}"; cap.data.materials.append(mat_gun); robjs.append(cap)
    for rib_i in range(4):
        ra = math.radians(rib_i * 90.0 + 45.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.045 * S, depth=2.25 * S, location=(tx + math.cos(ra)*0.45*S, cy + math.sin(ra)*0.45*S, 1.32 * S))
        cage = bpy.context.active_object; cage.name = f"Ref_TankCage_{idx_c}_{rib_i}"; cage.data.materials.append(mat_gun); robjs.append(cage)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.12 * S, depth=1.35 * S, location=(-2.35 * S, cy, 2.62 * S), rotation=(0, math.radians(90), 0))
    pipe = bpy.context.active_object; pipe.name = f"Refinery_CryoPipe_{idx_c}"; pipe.data.materials.append(mat_gun); robjs.append(pipe)

# Open-Bore Pipe Chimney + Vertical Riser Pipes + Solid Catwalk Deck & Stanchion Guardrails
bm_pipe = bmesh.new(); uv_pp = bm_pipe.loops.layers.uv.verify()
p_segs = 28; r_out = 0.72 * S; r_in = 0.56 * S; z_bot = 2.85 * S; z_top = 7.35 * S; cx_p = 1.35 * S; cy_p = 2.15 * S
v_bo = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_bot)) for s in range(p_segs)]
v_to = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_out, cy_p + math.sin(s*math.tau/p_segs)*r_out, z_top)) for s in range(p_segs)]
v_ti = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_top)) for s in range(p_segs)]
v_bi = [bm_pipe.verts.new((cx_p + math.cos(s*math.tau/p_segs)*r_in,  cy_p + math.sin(s*math.tau/p_segs)*r_in,  z_bot + 0.6)) for s in range(p_segs)]
for s in range(p_segs):
    ns = (s + 1) % p_segs
    fo = bm_pipe.faces.new((v_bo[s], v_bo[ns], v_to[ns], v_to[s])); fo.material_index = 0
    for l in fo.loops: l[uv_pp].uv = (s / float(p_segs) * 2.0, l.vert.co.z * 0.25)
    bm_pipe.faces.new((v_to[s], v_to[ns], v_ti[ns], v_ti[s])).material_index = 1
    bm_pipe.faces.new((v_ti[s], v_ti[ns], v_bi[ns], v_bi[s])).material_index = 1
pipe_m = bpy.data.meshes.new("HollowChimneyPipeMesh"); bm_pipe.to_mesh(pipe_m); bm_pipe.free()
chimney = bpy.data.objects.new("Refinery_LargeChimney", pipe_m); bpy.context.collection.objects.link(chimney)
chimney.data.materials.append(mat_gun); chimney.data.materials.append(mat_gun); robjs.append(chimney)

for rp_i in range(4):
    ra = math.radians(rp_i * 90.0 + 35.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.07 * S, depth=4.2 * S, location=(cx_p + math.cos(ra)*(r_out+0.10), cy_p + math.sin(ra)*(r_out+0.10), 5.05 * S))
    riser = bpy.context.active_object; riser.name = f"Ref_ChimneyRiser_{rp_i}"; riser.data.materials.append(mat_gun); robjs.append(riser)

bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=6, major_radius=1.08 * S, minor_radius=0.10 * S, location=(cx_p, cy_p, 6.35 * S))
walk = bpy.context.active_object; walk.name = "Ref_ChimneyCatwalk"; walk.data.materials.append(mat_gun); robjs.append(walk)
bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=6, major_radius=1.12 * S, minor_radius=0.03 * S, location=(cx_p, cy_p, 6.85 * S))
rail_top = bpy.context.active_object; rail_top.name = "Ref_ChimneyGuardrail"; rail_top.data.materials.append(mat_gun); robjs.append(rail_top)
for st_i in range(12):
    sa = (st_i / 12.0) * math.tau
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.022, depth=0.52 * S, location=(cx_p + math.cos(sa)*1.10*S, cy_p + math.sin(sa)*1.10*S, 6.60 * S))
    post = bpy.context.active_object; post.name = f"Ref_CatwalkPost_{st_i}"; post.data.materials.append(mat_gun); robjs.append(post)

for sname, sloc in [("Socket_Chimney", (cx_p, cy_p, 6.95 * S)), ("Socket_Dock", (0, -4.15 * S, 0.22)), ("Socket_Approach", (0, -7.8 * S, 0.22))]:
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=sloc)
    so = bpy.context.active_object; so.name = sname; robjs.append(so)

bpy.ops.object.select_all(action='DESELECT')
for o in robjs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(bld_dir, "exotic_refinery.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Concept-art Exotic Refinery with forward pit & extra facade details exported!")