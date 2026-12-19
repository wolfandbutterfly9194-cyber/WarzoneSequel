extends CanvasLayer

signal build_structure_requested(struct_id: String)
signal production_menu_requested()
signal design_menu_requested()
signal deploy_saved_unit_requested(design: Dictionary)
signal synapse_link_requested()

const CollectorPreviewScene = preload("res://assets/models/resources/matter_collector.glb")
const RefineryPreviewScene = preload("res://assets/models/buildings/exotic_refinery.glb")
const AssemblyBayPreviewScene = preload("res://assets/models/buildings/unit_assembly_bay.glb")
const UnitCatalogRef = preload("res://scripts/data/UnitCatalog.gd")

var hex_control: Control
var build_drawer: PanelContainer
var prod_drawer: PanelContainer
var prod_cards_row: HBoxContainer
var hammer_hovered: bool = false
var cog_hovered: bool = false
var tank_hovered: bool = false
var synapse_hovered: bool = false
var cog_angle: float = 0.0
var build_menu_open: bool = false
var prod_menu_open: bool = false
var turntables: Array[Node3D] = []

const CENTER_POS := Vector2(126, 126)
const CENTER_R := 42.0
const RING_DIST := 80.0
const OUTER_R := 29.0
var outer_centers: Array[Vector2] = []

func _ready() -> void:
	for i in range(8):
		var ang := deg_to_rad(-67.5 + i * 45.0)
		outer_centers.append(CENTER_POS + Vector2(cos(ang), sin(ang)) * RING_DIST)

	var anchor := Control.new()
	anchor.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	anchor.offset_left = 14; anchor.offset_top = -274; anchor.offset_right = 860; anchor.offset_bottom = -6
	anchor.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(anchor)

	hex_control = Control.new()
	hex_control.custom_minimum_size = Vector2(268, 268); hex_control.size = Vector2(268, 268)
	hex_control.mouse_filter = Control.MOUSE_FILTER_STOP
	hex_control.draw.connect(_on_hex_draw)
	hex_control.gui_input.connect(_on_hex_input)
	anchor.add_child(hex_control)

	build_drawer = PanelContainer.new()
	build_drawer.position = Vector2(264, 18); build_drawer.custom_minimum_size = Vector2(548, 226)
	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.05, 0.09, 0.13, 0.96); st.border_color = Color(0.28, 0.78, 1.0, 0.95)
	st.set_border_width_all(2); st.set_content_margin_all(10); st.set_corner_radius_all(6)
	build_drawer.add_theme_stylebox_override("panel", st); build_drawer.visible = false
	anchor.add_child(build_drawer)

	var vbox := VBoxContainer.new(); vbox.add_theme_constant_override("separation", 8); build_drawer.add_child(vbox)
	var hdr := Label.new(); hdr.text = "BLUE PROJECT CONSTRUCTION BAY"
	hdr.add_theme_color_override("font_color", Color(0.40, 0.88, 1.0)); vbox.add_child(hdr)

	var cards_row := HBoxContainer.new(); cards_row.add_theme_constant_override("separation", 10); vbox.add_child(cards_row)
	cards_row.add_child(make_building_card("matter_collector", "MATTER COLLECTOR", "75 PWR", CollectorPreviewScene, 2.8, 0.75))
	cards_row.add_child(make_building_card("exotic_refinery", "EXOTIC REFINERY", "200 PWR", RefineryPreviewScene, 13.8, 3.3))
	cards_row.add_child(make_building_card("unit_assembly_bay", "UNIT ASSEMBLY BAY", "180 PWR", AssemblyBayPreviewScene, 15.5, 3.0))

	var sub := Label.new(); sub.text = "Click a card -> Place hologram -> Truck builds"
	sub.add_theme_color_override("font_color", Color(0.70, 0.84, 0.92)); vbox.add_child(sub)

	prod_drawer = PanelContainer.new()
	prod_drawer.position = Vector2(264, 18); prod_drawer.custom_minimum_size = Vector2(560, 226)
	prod_drawer.add_theme_stylebox_override("panel", st); prod_drawer.visible = false
	anchor.add_child(prod_drawer)

	var pvbox := VBoxContainer.new(); pvbox.add_theme_constant_override("separation", 8); prod_drawer.add_child(pvbox)
	var phdr := Label.new(); phdr.text = "UNIT ASSEMBLY PRODUCTION — SAVED BLUEPRINTS"
	phdr.add_theme_color_override("font_color", Color(0.40, 0.88, 1.0)); pvbox.add_child(phdr)

	prod_cards_row = HBoxContainer.new(); prod_cards_row.add_theme_constant_override("separation", 10); pvbox.add_child(prod_cards_row)
	var psub := Label.new(); psub.text = "Click a blueprint to assemble & roll out from Unit Assembly Bay"
	psub.add_theme_color_override("font_color", Color(0.70, 0.84, 0.92)); pvbox.add_child(psub)
func make_building_card(struct_id: String, title: String, cost_str: String, model_scene: PackedScene, cam_dist: float, focus_y: float) -> PanelContainer:
	var card := PanelContainer.new()
	card.custom_minimum_size = Vector2(168, 156)
	var norm_st := StyleBoxFlat.new()
	norm_st.bg_color = Color(0.08, 0.14, 0.21, 0.96); norm_st.border_color = Color(0.25, 0.65, 0.92, 0.85)
	norm_st.set_border_width_all(2); norm_st.set_content_margin_all(6); norm_st.set_corner_radius_all(5)

	var hov_st := norm_st.duplicate()
	hov_st.bg_color = Color(0.12, 0.24, 0.38, 0.98); hov_st.border_color = Color(0.50, 0.95, 1.0, 1.0)
	card.add_theme_stylebox_override("panel", norm_st)

	var vbox := VBoxContainer.new(); vbox.add_theme_constant_override("separation", 4); vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE; card.add_child(vbox)

	# Isolated 3D SubViewport with slowly rotating structure preview
	var vpc := SubViewportContainer.new()
	vpc.custom_minimum_size = Vector2(152, 96); vpc.stretch = true; vpc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(vpc)

	var svp := SubViewport.new()
	svp.size = Vector2i(152, 96); svp.own_world_3d = true; svp.transparent_bg = true; svp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vpc.add_child(svp)

	var env := Environment.new(); env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.32, 0.42, 0.55); env.ambient_light_energy = 1.15
	var we := WorldEnvironment.new(); we.environment = env; svp.add_child(we)

	var key_l := DirectionalLight3D.new(); key_l.rotation_degrees = Vector3(-42, 35, 0); key_l.light_energy = 1.6; svp.add_child(key_l)
	var rim_l := DirectionalLight3D.new(); rim_l.rotation_degrees = Vector3(-20, -145, 0); rim_l.light_color = Color(0.3, 0.8, 1.0); rim_l.light_energy = 1.1; svp.add_child(rim_l)

	var pivot := Node3D.new(); svp.add_child(pivot); turntables.append(pivot)
	var inst := model_scene.instantiate(); pivot.add_child(inst)

	var cam := Camera3D.new()
	cam.look_at_from_position(Vector3(0, focus_y + cam_dist * 0.55, cam_dist), Vector3(0, focus_y, 0), Vector3.UP)
	svp.add_child(cam)

	var lbl_t := Label.new(); lbl_t.text = title; lbl_t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_t.add_theme_font_size_override("font_size", 11); lbl_t.add_theme_color_override("font_color", Color(0.90, 0.96, 1.0))
	vbox.add_child(lbl_t)

	var lbl_c := Label.new(); lbl_c.text = cost_str; lbl_c.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_c.add_theme_font_size_override("font_size", 11); lbl_c.add_theme_color_override("font_color", Color(0.35, 0.92, 1.0))
	vbox.add_child(lbl_c)

	card.mouse_entered.connect(func(): card.add_theme_stylebox_override("panel", hov_st))
	card.mouse_exited.connect(func(): card.add_theme_stylebox_override("panel", norm_st))
	card.gui_input.connect(func(ev: InputEvent):
		if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT and ev.pressed:
			build_structure_requested.emit(struct_id)
			card.accept_event()
	)
	return card

func _process(delta: float) -> void:
	if cog_hovered:
		cog_angle += 1.8 * delta
		hex_control.queue_redraw()
	if not build_menu_open: return
	for piv in turntables:
		if is_instance_valid(piv):
			piv.rotate_y(0.85 * delta)

func hex_poly(c: Vector2, r: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for k in range(6):
		var a := deg_to_rad(30.0 + k * 60.0)
		pts.append(c + Vector2(cos(a), sin(a)) * r)
	return pts

func refresh_production_cards(designs: Array) -> void:
	for child in prod_cards_row.get_children():
		child.queue_free()
	for d in designs:
		var c_data: Dictionary = UnitCatalogRef.CHASSIS.get(d["chassis"], {})
		var p_data: Dictionary = UnitCatalogRef.PROPULSION.get(d["prop"], {})
		var t_data: Dictionary = UnitCatalogRef.TURRETS.get(d["turret"], {})
		var pwr_cost: int = int(c_data.get("cost", 0) + p_data.get("cost", 0) + t_data.get("cost", 0))
		var nan_cost: int = int(p_data.get("exotic_cost", 0) + t_data.get("exotic_cost", 0))
		var hp_val: int = int(c_data.get("hp", 100) + p_data.get("hp", 0))
		var spd_val: float = float(p_data.get("speed", 6.0))
		var dmg_val: int = int(t_data.get("damage", 0) * t_data.get("burst", 1))

		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(174, 156)
		var norm_st := StyleBoxFlat.new()
		norm_st.bg_color = Color(0.08, 0.14, 0.21, 0.96); norm_st.border_color = Color(0.25, 0.65, 0.92, 0.85)
		norm_st.set_border_width_all(2); norm_st.set_content_margin_all(8); norm_st.set_corner_radius_all(5)
		var hov_st := norm_st.duplicate()
		hov_st.bg_color = Color(0.12, 0.24, 0.38, 0.98); hov_st.border_color = Color(0.50, 0.95, 1.0, 1.0)
		card.add_theme_stylebox_override("panel", norm_st)

		var cv := VBoxContainer.new(); cv.add_theme_constant_override("separation", 4); cv.mouse_filter = Control.MOUSE_FILTER_IGNORE; card.add_child(cv)
		var title_l := Label.new(); title_l.text = str(d["name"]).to_upper()
		title_l.add_theme_font_size_override("font_size", 11); title_l.add_theme_color_override("font_color", Color(0.92, 0.97, 1.0)); cv.add_child(title_l)

		var parts_l := Label.new(); parts_l.text = "%s / %s" % [str(p_data.get("name", "")), str(t_data.get("name", ""))]
		parts_l.add_theme_font_size_override("font_size", 10); parts_l.add_theme_color_override("font_color", Color(0.62, 0.80, 0.92)); cv.add_child(parts_l)

		var stats_l := Label.new(); stats_l.text = "HP: %d  |  SPD: %.1f\nFIREPOWER: %d" % [hp_val, spd_val, dmg_val]
		stats_l.add_theme_font_size_override("font_size", 10); stats_l.add_theme_color_override("font_color", Color(0.45, 0.92, 0.68)); cv.add_child(stats_l)

		var cost_txt := ("%d PWR + %d NANITIUM" % [pwr_cost, nan_cost]) if nan_cost > 0 else ("%d PWR" % pwr_cost)
		var cost_l := Label.new(); cost_l.text = cost_txt
		cost_l.add_theme_font_size_override("font_size", 11); cost_l.add_theme_color_override("font_color", Color(0.96, 0.84, 0.32)); cv.add_child(cost_l)

		var design_copy: Dictionary = d.duplicate()
		card.mouse_entered.connect(func(): card.add_theme_stylebox_override("panel", hov_st))
		card.mouse_exited.connect(func(): card.add_theme_stylebox_override("panel", norm_st))
		card.gui_input.connect(func(ev: InputEvent):
			if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT and ev.pressed:
				deploy_saved_unit_requested.emit(design_copy)
				card.accept_event()
		)
		prod_cards_row.add_child(card)

func _on_hex_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var was_h := hammer_hovered; var was_c := cog_hovered; var was_t := tank_hovered; var was_s := synapse_hovered
		hammer_hovered = event.position.distance_to(outer_centers[0]) <= OUTER_R
		cog_hovered = event.position.distance_to(outer_centers[1]) <= OUTER_R
		tank_hovered = event.position.distance_to(outer_centers[2]) <= OUTER_R
		synapse_hovered = event.position.distance_to(outer_centers[3]) <= OUTER_R
		if was_h != hammer_hovered or was_c != cog_hovered or was_t != tank_hovered or was_s != synapse_hovered: hex_control.queue_redraw()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		if event.position.distance_to(outer_centers[0]) <= OUTER_R:
			build_menu_open = !build_menu_open
			if build_menu_open: prod_menu_open = false
			build_drawer.visible = build_menu_open; prod_drawer.visible = prod_menu_open
			hex_control.queue_redraw(); hex_control.accept_event()
		elif event.position.distance_to(outer_centers[1]) <= OUTER_R:
			prod_menu_open = !prod_menu_open
			if prod_menu_open:
				build_menu_open = false
				production_menu_requested.emit()
			build_drawer.visible = build_menu_open; prod_drawer.visible = prod_menu_open
			hex_control.queue_redraw(); hex_control.accept_event()
		elif event.position.distance_to(outer_centers[2]) <= OUTER_R:
			build_menu_open = false; prod_menu_open = false
			build_drawer.visible = false; prod_drawer.visible = false
			design_menu_requested.emit()
			hex_control.queue_redraw(); hex_control.accept_event()
		elif event.position.distance_to(outer_centers[3]) <= OUTER_R:
			build_menu_open = false; prod_menu_open = false
			build_drawer.visible = false; prod_drawer.visible = false
			synapse_link_requested.emit()
			hex_control.queue_redraw(); hex_control.accept_event()
		elif event.position.distance_to(CENTER_POS) <= 118.0:
			hex_control.accept_event()
func _on_hex_draw() -> void:
	hex_control.draw_circle(CENTER_POS, 118.0, Color(0.04, 0.06, 0.08, 0.88))
	hex_control.draw_arc(CENTER_POS, 118.0, 0, TAU, 48, Color(0.24, 0.62, 0.88, 0.70), 2.0, true)

	for i in range(8):
		var c := outer_centers[i]
		var is_hammer := (i == 0)
		var is_cog := (i == 1)
		var is_tank := (i == 2)
		var is_synapse := (i == 3)
		var active_btn := (is_hammer and (build_menu_open or hammer_hovered)) or (is_cog and (prod_menu_open or cog_hovered)) or (is_tank and tank_hovered) or (is_synapse and synapse_hovered)
		var is_bound := is_hammer or is_cog or is_tank or is_synapse
		var fill := Color(0.08, 0.12, 0.15, 0.96)
		var edge := Color(0.22, 0.36, 0.46, 0.80)
		if is_bound:
			fill = Color(0.14, 0.36, 0.62, 0.98) if active_btn else Color(0.10, 0.24, 0.42, 0.96)
			edge = Color(0.45, 0.90, 1.0, 1.0)
		var pts := hex_poly(c, OUTER_R)
		hex_control.draw_colored_polygon(pts, fill)
		var ring := pts.duplicate(); ring.append(pts[0])
		hex_control.draw_polyline(ring, edge, 2.2 if is_bound else 1.4, true)
		if is_hammer:
			hex_control.draw_line(c + Vector2(-7, 8), c + Vector2(5, -4), Color(0.88, 0.68, 0.30), 3.4, true)
			var head := PackedVector2Array([c + Vector2(-1, -10), c + Vector2(10, 1), c + Vector2(6, 5), c + Vector2(-5, -6)])
			hex_control.draw_colored_polygon(head, Color(0.90, 0.96, 1.0))
		elif is_cog:
			for ti in range(8):
				var ta := cog_angle + (float(ti) / 8.0) * TAU
				var p1 := c + Vector2(cos(ta), sin(ta)) * 7.5
				var p2 := c + Vector2(cos(ta), sin(ta)) * 12.2
				hex_control.draw_line(p1, p2, Color(0.88, 0.95, 1.0), 3.2, true)
			hex_control.draw_arc(c, 8.2, 0, TAU, 24, Color(0.88, 0.95, 1.0), 3.2, true)
			hex_control.draw_circle(c, 3.6, Color(0.10, 0.24, 0.42, 1.0))
		elif is_tank:
			hex_control.draw_rect(Rect2(c + Vector2(-11, 2), Vector2(22, 6)), Color(0.62, 0.72, 0.82))
			hex_control.draw_rect(Rect2(c + Vector2(-9, -3), Vector2(18, 6)), Color(0.88, 0.95, 1.0))
			hex_control.draw_rect(Rect2(c + Vector2(-5, -8), Vector2(10, 5)), Color(0.45, 0.90, 1.0))
			hex_control.draw_line(c + Vector2(5, -5.5), c + Vector2(13, -5.5), Color(0.95, 0.98, 1.0), 2.4, true)
		elif is_synapse:
			# Cybernetic Blue-Project Brain Icon (Glowing Cyan Cortex + Circuit Nodes + Silver Neural Stem)
			var top_lobe := PackedVector2Array([
				c + Vector2(-12, 1), c + Vector2(-13, -4), c + Vector2(-9, -9), c + Vector2(-2, -12),
				c + Vector2(6, -11), c + Vector2(12, -7), c + Vector2(13, -1), c + Vector2(9, 3),
				c + Vector2(2, 2), c + Vector2(-4, 4), c + Vector2(-10, 4)
			])
			hex_control.draw_colored_polygon(top_lobe, Color(0.10, 0.42, 0.78, 0.88))
			var tring := top_lobe.duplicate(); tring.append(top_lobe[0])
			hex_control.draw_polyline(tring, Color(0.45, 0.94, 1.0), 1.9, true)
			# Cybernetic Cerebellum & Chrome Neural Stem
			hex_control.draw_circle(c + Vector2(6, 6), 4.2, Color(0.14, 0.52, 0.88, 0.92))
			hex_control.draw_arc(c + Vector2(6, 6), 4.2, 0.0, PI * 1.3, 12, Color(0.45, 0.94, 1.0), 1.7, true)
			hex_control.draw_line(c + Vector2(-1, 4), c + Vector2(-2, 12), Color(0.75, 0.88, 0.98), 2.8, true)
			# Glowing Cyan Circuit Traces & Neural Nodes
			hex_control.draw_polyline(PackedVector2Array([c + Vector2(-8, -4), c + Vector2(-4, -7), c + Vector2(1, -4), c + Vector2(6, -7)]), Color(0.55, 0.98, 1.0), 1.6, true)
			hex_control.draw_polyline(PackedVector2Array([c + Vector2(-6, 0), c + Vector2(-1, -1), c + Vector2(5, 0)]), Color(0.55, 0.98, 1.0), 1.5, true)
			for np in [c + Vector2(-4, -7), c + Vector2(6, -7), c + Vector2(-1, -1)]:
				hex_control.draw_circle(np, 2.0, Color(0.85, 1.0, 1.0))

	var c_pts := hex_poly(CENTER_POS, CENTER_R)
	hex_control.draw_colored_polygon(c_pts, Color(0.04, 0.11, 0.20, 0.98))
	var c_ring := c_pts.duplicate(); c_ring.append(c_pts[0])
	hex_control.draw_polyline(c_ring, Color(0.32, 0.82, 1.0, 1.0), 2.5, true)

	for rot_deg in [0.0, 60.0, -60.0]:
		var rad := deg_to_rad(rot_deg)
		var orb := PackedVector2Array()
		for s in range(33):
			var t := (float(s) / 32.0) * TAU
			var lx := cos(t) * 25.0; var ly := sin(t) * 9.0
			orb.append(CENTER_POS + Vector2(lx * cos(rad) - ly * sin(rad), lx * sin(rad) + ly * cos(rad)))
		hex_control.draw_polyline(orb, Color(0.20, 0.72, 1.0, 0.35), 4.2, true)
		hex_control.draw_polyline(orb, Color(0.50, 0.94, 1.0, 1.0), 1.6, true)
	hex_control.draw_circle(CENTER_POS, 7.5, Color(0.20, 0.75, 1.0, 0.40))
	hex_control.draw_circle(CENTER_POS, 4.4, Color(0.55, 0.96, 1.0, 1.0))
