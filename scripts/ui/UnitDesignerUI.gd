extends CanvasLayer

const PreviewScript = preload("res://scripts/ui/UnitPreview3D.gd")

signal deploy_design_requested(design: Dictionary)

var modal_bg: ColorRect
var preview_box: SubViewportContainer
var name_input: LineEdit
var hp_bar: ProgressBar
var spd_bar: ProgressBar
var pwr_bar: ProgressBar
var cost_label: Label
var saved_list_box: VBoxContainer

var active_category: String = "body"
var cat_buttons: Dictionary = {}
var parts_grid: VBoxContainer

var sel_chassis: String = "viper"
var sel_prop: String = "wheels"
var sel_turret: String = "cannon"
var saved_designs: Array[Dictionary] = [
    {"name": "Viper Light Scout", "chassis": "viper", "prop": "wheels", "turret": "twin_mg"},
    {"name": "Cobra Heavy Tank", "chassis": "cobra", "prop": "tracks", "turret": "cannon"},
    {"name": "Viper Hover Striker", "chassis": "viper", "prop": "hover", "turret": "rocket"}
]

func make_solid_style(bg: Color, border: Color, border_w: int = 2, pad: int = 8, radius: int = 4) -> StyleBoxFlat:
    var s = StyleBoxFlat.new()
    s.bg_color = bg
    s.border_color = border
    s.set_border_width_all(border_w)
    s.set_content_margin_all(pad)
    s.set_corner_radius_all(radius)
    return s

func style_button(btn: Button, active: bool = false, accent: bool = false) -> void:
    var normal_bg = Color(0.14, 0.34, 0.20) if accent else (Color(0.16, 0.30, 0.22) if active else Color(0.11, 0.15, 0.13))
    var border_col = Color(0.30, 0.98, 0.48) if (active or accent) else Color(0.22, 0.36, 0.28)
    btn.add_theme_stylebox_override("normal", make_solid_style(normal_bg, border_col, 2 if (active or accent) else 1, 8, 4))
    btn.add_theme_stylebox_override("hover", make_solid_style(normal_bg.lightened(0.12), Color(0.45, 1.0, 0.6), 2, 8, 4))
    btn.add_theme_stylebox_override("pressed", make_solid_style(normal_bg.darkened(0.15), Color(0.35, 1.0, 0.5), 2, 8, 4))
    btn.add_theme_color_override("font_color", Color(0.92, 1.0, 0.94) if (active or accent) else Color(0.78, 0.86, 0.80))

func _ready() -> void:
    build_interface()
    select_category("body")
    sync_preview_and_stats(true)

func toggle_menu() -> void:
    modal_bg.visible = !modal_bg.visible

func build_interface() -> void:
    var open_btn = Button.new()
    open_btn.text = " [F2 / B] DESIGN UNIT "
    open_btn.position = Vector2(16, 16)
    open_btn.custom_minimum_size = Vector2(200, 40)
    style_button(open_btn, false, true)
    open_btn.pressed.connect(toggle_menu)
    add_child(open_btn)

    modal_bg = ColorRect.new()
    modal_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
    modal_bg.color = Color(0.02, 0.04, 0.03, 0.88)
    modal_bg.visible = false
    add_child(modal_bg)

    var center = CenterContainer.new()
    center.set_anchors_preset(Control.PRESET_FULL_RECT)
    modal_bg.add_child(center)

    var frame = PanelContainer.new()
    frame.custom_minimum_size = Vector2(1020, 580)
    frame.add_theme_stylebox_override("panel", make_solid_style(Color(0.06, 0.09, 0.08, 0.99), Color(0.25, 0.90, 0.42), 2, 18, 6))
    center.add_child(frame)

    var root_vbox = VBoxContainer.new()
    root_vbox.add_theme_constant_override("separation", 14)
    frame.add_child(root_vbox)

    # Top Title Banner
    var header_panel = PanelContainer.new()
    header_panel.add_theme_stylebox_override("panel", make_solid_style(Color(0.09, 0.14, 0.11), Color(0.20, 0.45, 0.30), 1, 10, 4))
    root_vbox.add_child(header_panel)

    var header = HBoxContainer.new()
    header_panel.add_child(header)
    var title = Label.new()
    title.text = "  BLUE PROJECT FORCE DESIGN"
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    title.add_theme_color_override("font_color", Color(0.35, 0.98, 0.48))
    header.add_child(title)

    var close_btn = Button.new()
    close_btn.text = " CLOSE [ESC / X] "
    style_button(close_btn, false, false)
    close_btn.pressed.connect(toggle_menu)
    header.add_child(close_btn)

    var cols = HBoxContainer.new()
    cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
    cols.add_theme_constant_override("separation", 16)
    root_vbox.add_child(cols)

    build_left_category_column(cols)
    build_center_3d_column(cols)
    build_right_saved_column(cols)
func build_left_category_column(parent: HBoxContainer) -> void:
    var card = PanelContainer.new()
    card.custom_minimum_size = Vector2(280, 0)
    card.add_theme_stylebox_override("panel", make_solid_style(Color(0.08, 0.11, 0.10), Color(0.18, 0.34, 0.24), 1, 12, 5))
    parent.add_child(card)

    var left = VBoxContainer.new()
    left.add_theme_constant_override("separation", 10)
    card.add_child(left)

    var lbl = Label.new(); lbl.text = "1. SELECT SUBSYSTEM"
    lbl.add_theme_color_override("font_color", Color(0.45, 0.95, 0.55))
    left.add_child(lbl)

    var tabs = HBoxContainer.new()
    tabs.add_theme_constant_override("separation", 6)
    left.add_child(tabs)

    for cat in [["body", "BODY"], ["prop", "PROPULSION"], ["turret", "TURRET"]]:
        var btn = Button.new()
        btn.text = cat[1]
        btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        var c_key = cat[0]
        btn.pressed.connect(func(): select_category(c_key))
        tabs.add_child(btn)
        cat_buttons[c_key] = btn

    parts_grid = VBoxContainer.new()
    parts_grid.add_theme_constant_override("separation", 8)
    parts_grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
    left.add_child(parts_grid)

func select_category(cat: String) -> void:
    active_category = cat
    for k in cat_buttons:
        style_button(cat_buttons[k], k == cat, false)

    for child in parts_grid.get_children(): child.queue_free()

    var dict = UnitCatalog.CHASSIS if cat == "body" else (UnitCatalog.PROPULSION if cat == "prop" else UnitCatalog.TURRETS)
    var current_id = sel_chassis if cat == "body" else (sel_prop if cat == "prop" else sel_turret)

    for id in dict.keys():
        var item = dict[id]
        var btn = Button.new()
        btn.custom_minimum_size = Vector2(0, 48)
        btn.text = "%s\nCOST: %d PWR" % [item["name"].to_upper(), item["cost"]]
        style_button(btn, id == current_id, false)
        var picked_id = id
        btn.pressed.connect(func():
            if cat == "body": sel_chassis = picked_id
            elif cat == "prop": sel_prop = picked_id
            else: sel_turret = picked_id
            select_category(cat)
            sync_preview_and_stats(true)
        )
        parts_grid.add_child(btn)

func make_stat_row(parent: VBoxContainer, label_txt: String, max_val: float, bar_color: Color) -> ProgressBar:
    var row = HBoxContainer.new()
    parent.add_child(row)
    var l = Label.new(); l.text = label_txt; l.custom_minimum_size = Vector2(95, 0)
    l.add_theme_color_override("font_color", Color(0.75, 0.85, 0.78))
    row.add_child(l)
    var bar = ProgressBar.new()
    bar.max_value = max_val; bar.show_percentage = false
    bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    bar.custom_minimum_size = Vector2(0, 14)
    bar.add_theme_stylebox_override("background", make_solid_style(Color(0.05, 0.08, 0.07), Color(0.18, 0.28, 0.22), 1, 0, 3))
    bar.add_theme_stylebox_override("fill", make_solid_style(bar_color, bar_color.lightened(0.2), 0, 0, 3))
    row.add_child(bar)
    return bar

func build_center_3d_column(parent: HBoxContainer) -> void:
    var card = PanelContainer.new()
    card.custom_minimum_size = Vector2(400, 0)
    card.add_theme_stylebox_override("panel", make_solid_style(Color(0.08, 0.11, 0.10), Color(0.22, 0.55, 0.35), 1, 12, 5))
    parent.add_child(card)

    var center = VBoxContainer.new()
    center.add_theme_constant_override("separation", 8)
    card.add_child(center)

    var vp_frame = PanelContainer.new()
    vp_frame.add_theme_stylebox_override("panel", make_solid_style(Color(0.02, 0.04, 0.03), Color(0.25, 0.85, 0.42), 2, 2, 4))
    center.add_child(vp_frame)

    preview_box = SubViewportContainer.new()
    preview_box.set_script(PreviewScript)
    vp_frame.add_child(preview_box)

    var hint = Label.new()
    hint.text = "DRAG TO ROTATE  •  SCROLL WHEEL TO ZOOM"
    hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    hint.add_theme_color_override("font_color", Color(0.45, 0.65, 0.52))
    center.add_child(hint)

    var name_row = HBoxContainer.new()
    center.add_child(name_row)
    var n_lbl = Label.new(); n_lbl.text = "DESIGNATION: "
    n_lbl.add_theme_color_override("font_color", Color(0.75, 0.88, 0.78))
    name_row.add_child(n_lbl)
    name_input = LineEdit.new()
    name_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    name_input.add_theme_stylebox_override("normal", make_solid_style(Color(0.04, 0.07, 0.06), Color(0.25, 0.65, 0.38), 1, 6, 3))
    name_row.add_child(name_input)

    hp_bar = make_stat_row(center, "ARMOR HP", 220.0, Color(0.25, 0.85, 0.45))
    spd_bar = make_stat_row(center, "MOBILITY", 14.0, Color(0.20, 0.75, 0.95))
    pwr_bar = make_stat_row(center, "FIREPOWER", 80.0, Color(0.95, 0.55, 0.18))

    cost_label = Label.new()
    cost_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    cost_label.add_theme_color_override("font_color", Color(0.95, 0.85, 0.35))
    center.add_child(cost_label)

    var action_row = HBoxContainer.new()
    action_row.add_theme_constant_override("separation", 10)
    center.add_child(action_row)

    var save_btn = Button.new()
    save_btn.text = "SAVE BLUEPRINT"
    save_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    save_btn.custom_minimum_size = Vector2(0, 40)
    style_button(save_btn, false, false)
    save_btn.pressed.connect(on_save_design)
    action_row.add_child(save_btn)

    var build_btn = Button.new()
    build_btn.text = "BUILD & DEPLOY"
    build_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    build_btn.custom_minimum_size = Vector2(0, 40)
    style_button(build_btn, false, true)
    build_btn.pressed.connect(func():
        deploy_design_requested.emit(get_current_design_dict())
        toggle_menu()
    )
    action_row.add_child(build_btn)
func build_right_saved_column(parent: HBoxContainer) -> void:
    var card = PanelContainer.new()
    card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    card.add_theme_stylebox_override("panel", make_solid_style(Color(0.08, 0.11, 0.10), Color(0.18, 0.34, 0.24), 1, 12, 5))
    parent.add_child(card)

    var right = VBoxContainer.new()
    right.add_theme_constant_override("separation", 8)
    card.add_child(right)

    var lbl = Label.new(); lbl.text = "2. SAVED BLUEPRINTS"
    lbl.add_theme_color_override("font_color", Color(0.45, 0.95, 0.55))
    right.add_child(lbl)

    var scroll = ScrollContainer.new()
    scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    right.add_child(scroll)

    saved_list_box = VBoxContainer.new()
    saved_list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    saved_list_box.add_theme_constant_override("separation", 6)
    scroll.add_child(saved_list_box)
    refresh_saved_list()

func get_current_design_dict() -> Dictionary:
    var d_name = name_input.text.strip_edges()
    if d_name.is_empty():
        d_name = "%s %s" % [UnitCatalog.CHASSIS[sel_chassis]["name"], UnitCatalog.TURRETS[sel_turret]["name"]]
    return {"name": d_name, "chassis": sel_chassis, "prop": sel_prop, "turret": sel_turret}

func on_save_design() -> void:
    var d = get_current_design_dict()
    for i in range(saved_designs.size()):
        if saved_designs[i]["name"] == d["name"]:
            saved_designs[i] = d
            refresh_saved_list()
            return
    saved_designs.append(d)
    refresh_saved_list()

func refresh_saved_list() -> void:
    for c in saved_list_box.get_children(): c.queue_free()
    for d in saved_designs:
        var row = HBoxContainer.new()
        row.add_theme_constant_override("separation", 6)

        var load_btn = Button.new()
        load_btn.text = d["name"]
        load_btn.clip_text = true
        load_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        style_button(load_btn, false, false)
        load_btn.pressed.connect(func():
            sel_chassis = d["chassis"]; sel_prop = d["prop"]; sel_turret = d["turret"]
            name_input.text = d["name"]
            select_category(active_category)
            sync_preview_and_stats(false)
        )
        row.add_child(load_btn)

        var quick_build = Button.new()
        quick_build.text = "DEPLOY"
        quick_build.custom_minimum_size = Vector2(76, 0)
        style_button(quick_build, false, true)
        quick_build.pressed.connect(func():
            deploy_design_requested.emit(d)
            toggle_menu()
        )
        row.add_child(quick_build)
        saved_list_box.add_child(row)

func sync_preview_and_stats(auto_name: bool) -> void:
    if preview_box: preview_box.update_preview(sel_chassis, sel_prop, sel_turret)
    var c = UnitCatalog.CHASSIS[sel_chassis]; var p = UnitCatalog.PROPULSION[sel_prop]; var t = UnitCatalog.TURRETS[sel_turret]
    if auto_name and name_input:
        name_input.text = "%s %s %s" % [c["name"].replace(" Mk2", ""), p["name"].replace(" Mk2", ""), t["name"].replace(" Mk2", "")]
    hp_bar.value = c["hp"]
    spd_bar.value = p["base_speed"] * c["speed_mult"]
    pwr_bar.value = t["damage"] * t["burst"]
    var cost = c["cost"] + p["cost"] + t["cost"]
    cost_label.text = "PRODUCTION COST: %d POWER" % cost