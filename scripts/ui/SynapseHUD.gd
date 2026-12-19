extends CanvasLayer

var root_ctrl: Control
var weapon_lbl: Label
var mode_lbl: Label
var is_aiming_ui: bool = false

func _ready() -> void:
    visible = false
    root_ctrl = Control.new()
    root_ctrl.set_anchors_preset(Control.PRESET_FULL_RECT)
    root_ctrl.mouse_filter = Control.MOUSE_FILTER_IGNORE
    root_ctrl.draw.connect(_on_draw_reticle)
    add_child(root_ctrl)

    var top_bar := PanelContainer.new()
    top_bar.set_anchors_preset(Control.PRESET_CENTER_TOP)
    top_bar.offset_left = -210; top_bar.offset_right = 210; top_bar.offset_top = 58; top_bar.offset_bottom = 112
    var st := StyleBoxFlat.new(); st.bg_color = Color(0.04, 0.09, 0.16, 0.88); st.border_color = Color(0.30, 0.88, 1.0, 0.95)
    st.set_border_width_all(2); st.set_corner_radius_all(6); st.set_content_margin_all(8)
    top_bar.add_theme_stylebox_override("panel", st); add_child(top_bar)

    var vb := VBoxContainer.new(); top_bar.add_child(vb)
    mode_lbl = Label.new(); mode_lbl.text = "SYNAPSE LINK ACTIVE  —  [RMB] AIM  |  [LMB] FIRE  |  [F] MELEE  |  [TAB] RTS VIEW"
    mode_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    mode_lbl.add_theme_font_size_override("font_size", 11); mode_lbl.add_theme_color_override("font_color", Color(0.45, 0.92, 1.0)); vb.add_child(mode_lbl)

    weapon_lbl = Label.new(); weapon_lbl.text = "MK-IV PULSE RIFLE"
    weapon_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    weapon_lbl.add_theme_font_size_override("font_size", 13); weapon_lbl.add_theme_color_override("font_color", Color(0.98, 0.86, 0.35)); vb.add_child(weapon_lbl)

func update_status(w_name: String, aiming: bool) -> void:
    if weapon_lbl: weapon_lbl.text = "ARMAMENT: " + w_name + "  ([1/2/3] OR WHEEL)"
    if is_aiming_ui != aiming:
        is_aiming_ui = aiming; root_ctrl.queue_redraw()

func _on_draw_reticle() -> void:
    var c := root_ctrl.get_viewport_rect().size * 0.5
    var spread := 8.0 if is_aiming_ui else 18.0
    var col := Color(1.0, 0.22, 0.18, 0.95) if is_aiming_ui else Color(0.35, 0.92, 1.0, 0.80)
    root_ctrl.draw_circle(c, 2.5, col)
    root_ctrl.draw_line(c + Vector2(-spread - 7, 0), c + Vector2(-spread, 0), col, 2.0, true)
    root_ctrl.draw_line(c + Vector2(spread, 0), c + Vector2(spread + 7, 0), col, 2.0, true)
    root_ctrl.draw_line(c + Vector2(0, -spread - 7), c + Vector2(0, -spread), col, 2.0, true)
    root_ctrl.draw_line(c + Vector2(0, spread), c + Vector2(0, spread + 7), col, 2.0, true)