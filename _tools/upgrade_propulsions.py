import bpy, bmesh, math, os

tex_dir = os.path.abspath("assets/textures")
mod_dir = os.path.abspath("assets/models/units")
armor_alb = os.path.join(tex_dir, "armor_albedo.png")
armor_nrm = os.path.join(tex_dir, "armor_normal.png")
tire_alb = os.path.join(tex_dir, "tire_albedo.png")
tire_nrm = os.path.join(tex_dir, "tire_normal.png")

def make_mat(name, alb, nrm, base_tint=(1,1,1,1), met=0.45, rough=0.40):
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = met; bsdf.inputs["Roughness"].default_value = rough
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(alb)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 1.0; mix.inputs["Color2"].default_value = base_tint
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nrm); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def build_wheel_with_core(name, loc, radius, width, side_sign, mat_tire, mat_core):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    segs = 28
    s = side_sign
    # Thick rubber tire outer profile + recessed machined steel core
    prof = [
        (-s*width*0.44, 0.0),
        (-s*width*0.44, radius*0.54),
        (-s*width*0.54, radius*0.78),
        (-s*width*0.50, radius*0.95),
        (-s*width*0.36, radius*1.00),
        ( s*width*0.36, radius*1.00),
        ( s*width*0.50, radius*0.95),
        ( s*width*0.54, radius*0.78),
        ( s*width*0.44, radius*0.56),
        ( s*width*0.34, radius*0.52),
        ( s*width*0.34, radius*0.24),
        ( s*width*0.42, radius*0.18),
        ( s*width*0.42, 0.0)
    ]
    rings = []
    for px, pr in prof:
        ring = []
        for k in range(segs):
            ang = (2.0 * math.pi * k) / segs
            ring.append(bm.verts.new((px, math.cos(ang) * pr, math.sin(ang) * pr)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        is_core = (i == 0 or i >= 8)
        for k in range(segs):
            nk = (k + 1) % segs
            verts = (r0[k], r0[nk], r1[nk], r1[k]) if s > 0 else (r0[nk], r0[k], r1[k], r1[nk])
            f = bm.faces.new(verts)
            f.material_index = 1 if is_core else 0
            u0, u1 = float(k) / segs, float(k + 1) / segs
            for loop, uv in zip(f.loops, [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh); bm.free()
    for poly in mesh.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_tire)
    obj.data.materials.append(mat_core)
    return obj

def finish_part(obj, bev=0.025):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL'); mod.width = bev; mod.segments = 2
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier="Bevel")
    bm = bmesh.new(); bm.from_mesh(obj.data); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            co = l.vert.co * 1.5
            l[uvl].uv = (co.x, co.y) if (az >= ax and az >= ay) else ((co.y, co.z) if ax >= ay else (co.x, co.z))
    bm.to_mesh(obj.data); bm.free()

bpy.ops.wm.read_factory_settings(use_empty=True)
mat_tire = make_mat("AllRubber_Tire", tire_alb, tire_nrm, (1.0, 1.0, 1.0, 1.0), 0.05, 0.85)
mat_core = make_mat("Wheel_MetalCore", armor_alb, armor_nrm, (1.85, 1.90, 1.98, 1.0), 0.55, 0.28)
mat_green = make_mat("Skirt_OliveGreen", armor_alb, armor_nrm, (0.50, 0.72, 0.42, 1.0), 0.45, 0.40)
mat_strut = make_mat("Chassis_Strut", armor_alb, armor_nrm, (0.35, 0.38, 0.40, 1.0), 0.80, 0.32)

objs = []
for tag, y_pos, z_pos, w_x in [("F", 0.76, 0.30, 1.74), ("M", 0.0, 0.40, 1.66), ("R", -0.68, 0.38, 1.74)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_pos, z_pos))
    beam = bpy.context.active_object; beam.name = f"ChassisMount_{tag}"
    beam.scale = (w_x, 0.24, 0.18); bpy.ops.object.transform_apply(scale=True)
    finish_part(beam, 0.02); beam.data.materials.append(mat_strut); objs.append(beam)

for side, sign in [("L", -1.0), ("R", 1.0)]:
    x_w = sign * 0.88
    wf = build_wheel_with_core(f"Wheel_F{side}", (x_w,  0.76, 0.25), 0.25, 0.26, sign, mat_tire, mat_core)
    wr = build_wheel_with_core(f"Wheel_R{side}", (x_w, -0.68, 0.35), 0.35, 0.30, sign, mat_tire, mat_core)
    objs.extend([wf, wr])

    bm = bmesh.new()
    skirt_secs = [
        (-1.24, 0.56, 1.00, 1.18, 0.44, 0.56, 0.42), # Rear slanted mudguard apron
        (-0.96, 0.56, 1.02, 1.22, 0.70, 0.85, 0.64), # Rear wheel arch crown
        (-0.26, 0.56, 1.02, 1.22, 0.70, 0.85, 0.64), # Mid-rear deck
        ( 0.36, 0.56, 1.00, 1.19, 0.55, 0.71, 0.53), # Mid-front slope
        ( 0.94, 0.52, 0.98, 1.16, 0.52, 0.64, 0.48), # Front wheel arch crown
        ( 1.20, 0.52, 0.96, 1.13, 0.30, 0.42, 0.29), # Front slanted fender apron
    ]
    s_rings = []
    for (y, xi, xm, xo, zb, zt, zl) in skirt_secs:
        v0 = bm.verts.new((sign*xi, y, zb))
        v1 = bm.verts.new((sign*xi, y, zt))
        v2 = bm.verts.new((sign*xm, y, zt))
        v3 = bm.verts.new((sign*xo, y, zl))
        v4 = bm.verts.new((sign*(xo-0.05), y, zl - 0.05))
        v5 = bm.verts.new((sign*xm, y, zb + 0.05))
        s_rings.append((v0, v1, v2, v3, v4, v5))

    for i in range(len(s_rings) - 1):
        r0, r1 = s_rings[i], s_rings[i + 1]
        for j in range(6):
            nj = (j + 1) % 6
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]) if sign > 0 else (r0[nj], r0[j], r1[j], r1[nj]))
    bm.faces.new(s_rings[0][::-1] if sign > 0 else s_rings[0])
    bm.faces.new(s_rings[-1] if sign > 0 else s_rings[-1][::-1])

    s_mesh = bpy.data.meshes.new(f"ArmoredSkirt_{side}_Mesh")
    bm.to_mesh(s_mesh); bm.free()
    skirt = bpy.data.objects.new(f"ArmoredSkirt_{side}", s_mesh)
    bpy.context.collection.objects.link(skirt)
    finish_part(skirt, 0.025)
    skirt.data.materials.append(mat_green)
    objs.append(skirt)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(mod_dir, "prop_wheels_mk2.glb"), use_selection=True, export_format='GLB', export_apply=True)
print("SUCCESS: Wheels with machined metal cores & widened Project Blue armor skirts exported!")