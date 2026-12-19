extends CanvasLayer

var power: float = 450.0
var exotic_earths: float = 0.0
var power_label: Label
var exotic_label: Label
var hint_label: Label
var msg_timer: float = 0.0

func _ready() -> void:
    layer = 12
    var bar := PanelContainer.new(); bar.position = Vector2(230, 16)
    var style := StyleBoxFlat.new()
    style.bg_color = Color(0.06, 0.09, 0.08, 0.92); style.border_color = Color(0.25, 0.85, 0.45, 0.85)
    style.set_border_width_all(2); style.set_content_margin_all(8); style.set_corner_radius_all(4)
    bar.add_theme_stylebox_override("panel", style); add_child(bar)

    var hbox := HBoxContainer.new(); hbox.add_theme_constant_override("separation", 18); bar.add_child(hbox)
    power_label = Label.new(); power_label.add_theme_color_override("font_color", Color(0.35, 0.95, 1.0)); hbox.add_child(power_label)
    exotic_label = Label.new(); exotic_label.add_theme_color_override("font_color", Color(1.0, 0.82, 0.25)); hbox.add_child(exotic_label)
    hint_label = Label.new(); hint_label.text = "  Use Bottom-Left Hammer Menu -> Truck Builds Collectors"
    hint_label.add_theme_color_override("font_color", Color(0.75, 0.88, 0.78)); hbox.add_child(hint_label)

func _process(delta: float) -> void:
    var collectors := get_tree().get_nodes_in_group("matter_collectors").size()
    power += collectors * 12.0 * delta
    power_label.text = "HYDROCARBON POWER: %d (+%d/s)" % [int(power), collectors * 12]
    exotic_label.text = "REFINED NANITIUM: %d" % int(exotic_earths)
    if msg_timer > 0.0:
        msg_timer -= delta
        if msg_timer <= 0.0:
            hint_label.text = "  Use Bottom-Left Hammer Menu -> Truck Builds Collectors"

func flash_message(txt: String) -> void:
    hint_label.text = "  >> " + txt
    msg_timer = 3.0