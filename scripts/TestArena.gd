extends Node3D

const TargetScript = preload("res://scripts/entities/ScavengerTarget.gd")
const UnitScript = preload("res://scripts/units/ModularUnit.gd")
const DesignerScript = preload("res://scripts/ui/UnitDesignerUI.gd")

@onready var cam_rig: Node3D = $CameraRig
@onready var camera: Camera3D = $CameraRig/Camera3D
@onready var template_unit: CharacterBody3D = $ViperMk2
@onready var move_marker: MeshInstance3D = $MoveMarker

var cam_speed: float = 18.0
var zoom_level: float = 19.0
var is_dragging: bool = false
var drag_start: Vector2
var drag_end: Vector2
var sel_box_ui: Panel
var designer_ui: CanvasLayer
var deploy_count: int = 0

func _ready() -> void:
    setup_selection_box_ui()
    setup_designer_ui()
    spawn_squad_and_enemies()

func setup_selection_box_ui() -> void:
    var canvas = CanvasLayer.new(); add_child(canvas)
    sel_box_ui = Panel.new()
    var style = StyleBoxFlat.new()
    style.bg_color = Color(0.15, 0.85, 0.25, 0.18); style.border_color = Color(0.2, 0.95, 0.35, 0.9)
    style.set_border_width_all(2); sel_box_ui.add_theme_stylebox_override("panel", style)
    sel_box_ui.visible = false; canvas.add_child(sel_box_ui)

func setup_designer_ui() -> void:
    designer_ui = CanvasLayer.new(); designer_ui.set_script(DesignerScript); add_child(designer_ui)
    designer_ui.deploy_design_requested.connect(on_deploy_design_requested)

func on_deploy_design_requested(design: Dictionary) -> void:
    var offset = Vector3(-4.5 + (deploy_count % 4) * 3.0, 0.0, 5.5 + int(deploy_count / 4.0) * 2.8)
    deploy_count += 1
    var u = spawn_unit(offset, design["chassis"], design["prop"], design["turret"])
    u.name = design["name"].validate_node_name()
    u.set_move_target(offset + Vector3(0, 0, -2.5))

func spawn_unit(pos: Vector3, c_id: String, p_id: String, t_id: String) -> CharacterBody3D:
    var u = CharacterBody3D.new(); u.set_script(UnitScript)
    u.chassis_id = c_id; u.propulsion_id = p_id; u.turret_id = t_id
    var col = CollisionShape3D.new(); var box = BoxShape3D.new(); box.size = Vector3(1.5, 1.0, 2.2)
    col.shape = box; col.position = Vector3(0, 0.5, 0); u.add_child(col)
    add_child(u); u.global_position = pos; u.set_selected(true)
    return u

func spawn_squad_and_enemies() -> void:
    template_unit.global_position = Vector3(-3.0, 0.0, -2.0)
    template_unit.set_selected(true)
    spawn_unit(Vector3(3.0, 0.0, -2.0), "viper", "wheels", "twin_mg")
    spawn_unit(Vector3(-3.0, 0.0, 2.5), "cobra", "tracks", "cannon")
    spawn_unit(Vector3(3.0, 0.0, 2.5), "viper", "hover", "rocket")

    for b_pos in [Vector3(-12, 0, -16), Vector3(0, 0, -22), Vector3(13, 0, -15)]:
        var bunker = StaticBody3D.new(); bunker.set_script(TargetScript)
        add_child(bunker); bunker.global_position = b_pos

func _process(delta: float) -> void:
    if designer_ui and designer_ui.modal_bg.visible: return
    var input_dir = Vector2.ZERO
    if Input.is_key_pressed(KEY_A): input_dir.x -= 1
    if Input.is_key_pressed(KEY_D): input_dir.x += 1
    if Input.is_key_pressed(KEY_W): input_dir.y -= 1
    if Input.is_key_pressed(KEY_S): input_dir.y += 1
    var move = (cam_rig.global_transform.basis.x * input_dir.x + cam_rig.global_transform.basis.z * input_dir.y).normalized()
    cam_rig.global_position += move * cam_speed * delta
    if Input.is_key_pressed(KEY_Q): cam_rig.rotate_y(1.8 * delta)
    if Input.is_key_pressed(KEY_E): cam_rig.rotate_y(-1.8 * delta)
    camera.position.z = lerp(camera.position.z, zoom_level, 8.0 * delta)
    camera.position.y = lerp(camera.position.y, zoom_level * 0.85, 8.0 * delta)

func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and (event.keycode == KEY_F2 or event.keycode == KEY_B):
        if not (designer_ui and designer_ui.modal_bg.visible and designer_ui.name_input.has_focus()):
            designer_ui.toggle_menu()
            return
    if designer_ui and designer_ui.modal_bg.visible: return

    if event is InputEventMouseButton:
        if event.button_index == MOUSE_BUTTON_WHEEL_UP: zoom_level = clamp(zoom_level - 1.5, 6.0, 40.0)
        elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN: zoom_level = clamp(zoom_level + 1.5, 6.0, 40.0)
        elif event.button_index == MOUSE_BUTTON_LEFT:
            if event.pressed:
                is_dragging = true; drag_start = event.position; drag_end = event.position
                sel_box_ui.position = drag_start; sel_box_ui.size = Vector2.ZERO; sel_box_ui.visible = true
            elif is_dragging:
                is_dragging = false; sel_box_ui.visible = false
                apply_drag_selection()
        elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
            issue_right_click_order()

    elif event is InputEventMouseMotion and is_dragging:
        drag_end = event.position
        var rect = Rect2(drag_start, drag_end - drag_start).abs()
        sel_box_ui.position = rect.position; sel_box_ui.size = rect.size

    elif event is InputEventKey and event.pressed:
        for u in get_selected_units():
            if event.keycode == KEY_SPACE: u.fire_weapon()
            elif event.keycode == KEY_T: u.cycle_propulsion()

func apply_drag_selection() -> void:
    var rect = Rect2(drag_start, drag_end - drag_start).abs()
    var is_click = rect.size.length() < 8.0
    for u in get_tree().get_nodes_in_group("player_units"):
        var screen_pos = camera.unproject_position(u.global_position)
        if is_click: u.set_selected(screen_pos.distance_to(drag_start) < 36.0)
        else: u.set_selected(rect.has_point(screen_pos))

func issue_right_click_order() -> void:
    var selected = get_selected_units()
    if selected.is_empty(): return
    var ground_pos = get_mouse_ground_pos()
    if ground_pos == Vector3.INF: return

    var clicked_enemy: Node3D = null
    for enemy in get_tree().get_nodes_in_group("enemies"):
        if is_instance_valid(enemy) and enemy.global_position.distance_to(ground_pos) < 2.2:
            clicked_enemy = enemy; break

    if clicked_enemy:
        for u in selected: u.set_attack_target(clicked_enemy)
    else:
        var cols = ceil(sqrt(selected.size()))
        for i in range(selected.size()):
            var row = int(i / cols); var col = i % int(cols)
            var offset = Vector3((col - (cols - 1) * 0.5) * 2.8, 0, row * 2.8)
            selected[i].set_move_target(ground_pos + offset)
        move_marker.global_position = ground_pos + Vector3(0, 0.05, 0)
        move_marker.visible = true

func get_selected_units() -> Array:
    var list = []
    for u in get_tree().get_nodes_in_group("player_units"):
        if u.is_selected: list.append(u)
    return list

func get_mouse_ground_pos() -> Vector3:
    var mouse_pos = get_viewport().get_mouse_position()
    var hit = Plane(Vector3.UP, 0.0).intersects_ray(camera.project_ray_origin(mouse_pos), camera.project_ray_normal(mouse_pos))
    return hit if hit != null else Vector3.INF