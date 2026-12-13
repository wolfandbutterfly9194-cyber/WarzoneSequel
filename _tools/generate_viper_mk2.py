import bpy
import bmesh
import math
import os

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def create_ps2_material(name, base_color, metallic=0.4, roughness=0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

def add_bevel(obj, width=0.03, segments=2):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Bevel")

def export_glb(filepath, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        use_selection=True,
        export_format='GLB',
        export_apply=True
    )

# --- 1. VIPER MK2 CHASSIS ---
def build_viper_chassis(out_path):
    clear_scene()
    mat_armor = create_ps2_material("Viper_Armor", (0.28, 0.31, 0.25, 1.0), metallic=0.35, roughness=0.5)
    mat_trim = create_ps2_material("Viper_Trim", (0.12, 0.13, 0.14, 1.0), metallic=0.6, roughness=0.4)

    # Main sloped hull
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.45))
    hull = bpy.context.active_object
    hull.name = "ViperMk2_Hull"
    hull.scale = (1.15, 2.1, 0.42)
    bpy.ops.object.transform_apply(scale=True)

    # Taper front nose (PS2 sleek wedge profile)
    bm = bmesh.new()
    bm.from_mesh(hull.data)
    for v in bm.verts:
        if v.co.y > 0.5: # Front vertices
            v.co.x *= 0.72
            if v.co.z > 0.45:
                v.co.z -= 0.16
    bm.to_mesh(hull.data)
    bm.free()
    add_bevel(hull, 0.04, 2)
    hull.data.materials.append(mat_armor)

    # Rear engine deck
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.65, 0.68))
    engine = bpy.context.active_object
    engine.name = "ViperMk2_Engine"
    engine.scale = (0.85, 0.65, 0.18)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(engine, 0.02, 1)
    engine.data.materials.append(mat_trim)

    # Turret Socket Empty (Godot imports Empties as Marker3D / Node3D!)
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0.05, 0.68))
    socket_turret = bpy.context.active_object
    socket_turret.name = "Socket_Turret"

    export_glb(out_path, [hull, engine, socket_turret])

# --- 2. WHEELS MK2 PROPULSION (Separate wheel meshes for spinning!) ---
def build_wheels_propulsion(out_path):
    clear_scene()
    mat_tire = create_ps2_material("Tire_Rubber", (0.07, 0.07, 0.08, 1.0), metallic=0.05, roughness=0.8)
    mat_rim = create_ps2_material("Wheel_Rim", (0.35, 0.37, 0.35, 1.0), metallic=0.7, roughness=0.35)

    objs = []
    wheel_positions = [
        ("Wheel_FL", (-0.68,  0.65, 0.32)),
        ("Wheel_FR", ( 0.68,  0.65, 0.32)),
        ("Wheel_RL", (-0.68, -0.65, 0.32)),
        ("Wheel_RR", ( 0.68, -0.65, 0.32)),
    ]

    for name, pos in wheel_positions:
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.32, depth=0.24, location=pos, rotation=(0, math.radians(90), 0))
        wheel = bpy.context.active_object
        wheel.name = name
        add_bevel(wheel, 0.03, 2)
        wheel.data.materials.append(mat_tire)
        objs.append(wheel)

    # Axle struts
    for idx, y_pos in enumerate([0.65, -0.65]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=1.25, location=(0, y_pos, 0.32), rotation=(0, math.radians(90), 0))
        axle = bpy.context.active_object
        axle.name = f"Axle_{idx}"
        axle.data.materials.append(mat_rim)
        objs.append(axle)

    export_glb(out_path, objs)

# --- 3. LIGHT CANNON MK2 TURRET (Separate barrel for recoil & muzzle socket) ---
def build_light_cannon(out_path):
    clear_scene()
    mat_turret = create_ps2_material("Turret_Armor", (0.32, 0.35, 0.29, 1.0), metallic=0.4, roughness=0.45)
    mat_gun = create_ps2_material("Gun_Steel", (0.15, 0.16, 0.18, 1.0), metallic=0.8, roughness=0.3)

    # Turret housing
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.18))
    head = bpy.context.active_object
    head.name = "Turret_Head"
    head.scale = (0.68, 0.85, 0.34)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(head, 0.04, 2)
    head.data.materials.append(mat_turret)

    # Cannon Barrel (origin at pivot so it can recoil cleanly along Y)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=1.1, location=(0, 0.75, 0.18), rotation=(math.radians(90), 0, 0))
    barrel = bpy.context.active_object
    barrel.name = "Turret_Barrel"
    barrel.data.materials.append(mat_gun)

    # Muzzle Flash Socket
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 1.32, 0.18))
    muzzle = bpy.context.active_object
    muzzle.name = "Socket_Muzzle"

    export_glb(out_path, [head, barrel, muzzle])

out_dir = os.path.abspath("WarzoneSequel/assets/models/units")
build_viper_chassis(os.path.join(out_dir, "chassis_viper_mk2.glb"))
build_wheels_propulsion(os.path.join(out_dir, "prop_wheels_mk2.glb"))
build_light_cannon(os.path.join(out_dir, "turret_light_cannon_mk2.glb"))
print("SUCCESS: Viper Mk2 modular GLBs exported!")
