class_name ArchipelagoMapOverlay
extends CanvasLayer

var panel: PanelContainer = null
var selected_id: String = "umnak"
var island_buttons: Dictionary = {}
var info_title: Label = null
var info_stats: Label = null
var info_log: Label = null
var deploy_btn: Button = null

func _ready() -> void:
	layer = 35
	visible = false
	_build_ui()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_M:
			visible = not visible
			if visible:
				var sd := get_node_or_null("/root/SectorDirector")
				if sd:
					sd.sync_active_sector_from_scene(get_tree())
					selected_id = sd.active_sector_id
				_refresh_ui()
			get_viewport().set_input_as_handled()

func _build_ui() -> void:
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.02, 0.05, 0.09, 0.84)
	add_child(bg)

	panel = PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(960, 580)
	panel.offset_left = -480
	panel.offset_right = 480
	panel.offset_top = -290
	panel.offset_bottom = 290
	add_child(panel)

	var root_v := VBoxContainer.new()
	root_v.add_theme_constant_override("separation", 12)
	panel.add_child(root_v)

	var header := Label.new()
	header.text = "FOX ARCHIPELAGO, ALASKA — STRATEGIC THEATER MAP [PRESS M TO CLOSE]"
	header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	header.add_theme_font_size_override("font_size", 20)
	header.add_theme_color_override("font_color", Color(0.35, 0.88, 1.0))
	root_v.add_child(header)

	var body_h := HBoxContainer.new()
	body_h.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body_h.add_theme_constant_override("separation", 16)
	root_v.add_child(body_h)

	# Left: Interactive Aleutian Archipelago Chart
	var chart := ColorRect.new()
	chart.custom_minimum_size = Vector2(580, 480)
	chart.color = Color(0.05, 0.14, 0.22, 1.0)
	body_h.add_child(chart)

	var island_defs := [
		["umnak", "1. UMNAK I.\n(Nikolski HQ)", Vector2(45, 340), Vector2(145, 78)],
		["unalaska", "2. UNALASKA I.\n(Makushin)", Vector2(195, 245), Vector2(155, 82)],
		["akutan", "3. AKUTAN & AKUN\n(Bering Strait)", Vector2(345, 165), Vector2(130, 72)],
		["unimak", "4. UNIMAK I.\n(Shishaldin / False Pass)", Vector2(420, 62), Vector2(150, 82)],
	]
	for item in island_defs:
		var sid: String = item[0]
		var btn := Button.new()
		btn.text = item[1]
		btn.position = item[2]
		btn.custom_minimum_size = item[3]
		btn.pressed.connect(func():
			selected_id = sid
			_refresh_ui()
		)
		chart.add_child(btn)
		island_buttons[sid] = btn

	# Right: Selected Island Telemetry & Deployment Controls
	var side_v := VBoxContainer.new()
	side_v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	side_v.add_theme_constant_override("separation", 10)
	body_h.add_child(side_v)

	info_title = Label.new()
	info_title.add_theme_font_size_override("font_size", 18)
	info_title.add_theme_color_override("font_color", Color(0.95, 0.98, 1.0))
	info_title.autowrap_mode = TextServer.AUTOWRAP_WORD
	side_v.add_child(info_title)

	info_stats = Label.new()
	info_stats.add_theme_font_size_override("font_size", 14)
	info_stats.autowrap_mode = TextServer.AUTOWRAP_WORD
	side_v.add_child(info_stats)

	info_log = Label.new()
	info_log.size_flags_vertical = Control.SIZE_EXPAND_FILL
	info_log.add_theme_font_size_override("font_size", 13)
	info_log.add_theme_color_override("font_color", Color(0.72, 0.84, 0.92))
	info_log.autowrap_mode = TextServer.AUTOWRAP_WORD
	side_v.add_child(info_log)

	deploy_btn = Button.new()
	deploy_btn.custom_minimum_size = Vector2(0, 48)
	deploy_btn.text = "DEPLOY COMMAND FORCE TO ISLAND"
	deploy_btn.pressed.connect(_on_deploy_pressed)
	side_v.add_child(deploy_btn)

func _refresh_ui() -> void:
	var sd := get_node_or_null("/root/SectorDirector")
	if not sd:
		return
	var sec: Dictionary = sd.get_sector(selected_id)
	if sec.is_empty():
		return

	for sid in island_buttons.keys():
		var b: Button = island_buttons[sid]
		var sdata: Dictionary = sd.get_sector(sid)
		var is_active: bool = (sid == sd.active_sector_id)
		var is_blue: bool = (str(sdata.get("owner", "")) == "blue_project")
		b.modulate = Color(0.35, 1.0, 0.55) if is_active else (Color(0.45, 0.82, 1.0) if is_blue else Color(1.0, 0.52, 0.45))

	info_title.text = "%s\n(%s)" % [sec["name"], sec["region"]]
	var faction_str := "BLUE PROJECT (FRIENDLY)" if str(sec["owner"]) == "blue_project" else "MARAUDER GARRISON (HOSTILE)"
	var garrison_cnt: int = (sec["garrison_units"] as Array).size()
	info_stats.text = "CONTROL: %s\nHYDROCARBON POWER: %d\nREFINED NANITIUM: %.1f\nCOLLECTORS: %d  |  REFINERIES: %d  |  BAYS: %d\nGARRISON UNITS: %d  |  DEFENSE: %d  |  THREAT: %d%%" % [
		faction_str,
		int(sec["power"]),
		float(sec["refined_nanitium"]),
		int(sec["collectors"]),
		int(sec["refineries"]),
		int(sec["assembly_bays"]),
		garrison_cnt,
		int(sec["defense_rating"]),
		int(sec["threat_meter"])
	]

	var logs: Array = sec["event_log"]
	info_log.text = "RECENT TELEMETRY:\n• " + "\n• ".join(logs)

	if selected_id == sd.active_sector_id:
		deploy_btn.text = "CURRENTLY DEPLOYED HERE"
		deploy_btn.disabled = true
	else:
		deploy_btn.text = "DEPLOY TO %s" % str(sec["name"]).to_upper()
		deploy_btn.disabled = false

func _on_deploy_pressed() -> void:
	var sd := get_node_or_null("/root/SectorDirector")
	if not sd:
		return
	if sd.travel_to_sector(selected_id, get_tree()):
		var terrain := get_tree().current_scene.find_child("DesertTerrain", true, false)
		if terrain and terrain.has_method("load_island_map"):
			terrain.load_island_map(selected_id)
		var huds := get_tree().get_nodes_in_group("resource_hud")
		if huds.size() > 0:
			var sec: Dictionary = sd.get_active_sector()
			huds[0].flash_message("DEPLOYED TO %s" % str(sec["name"]).to_upper())
		visible = false