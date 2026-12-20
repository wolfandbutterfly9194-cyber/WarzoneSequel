extends Node3D
const MarauderScript := preload("res://scripts/enemies/MarauderMeleeUnit.gd")

const TargetScript = preload("res://scripts/entities/ScavengerTarget.gd")
const UnitScript = preload("res://scripts/units/ModularUnit.gd")
const DesignerScript = preload("res://scripts/ui/UnitDesignerUI.gd")
const TerrainScript = preload("res://scripts/world/FoxArchipelagoTerrain.gd")
const MapOverlayScript = preload("res://scripts/ui/ArchipelagoMapOverlay.gd")
const ResNodeScript = preload("res://scripts/world/ResourceNode.gd")
const ResHudScript = preload("res://scripts/ui/ResourceHUD.gd")
const HexUiScript = preload("res://scripts/ui/HexCommandUI.gd")
const CollectorHoloScene = preload("res://assets/models/resources/matter_collector.glb")
const RefineryHoloScene = preload("res://assets/models/buildings/exotic_refinery.glb")
const RefineryScript = preload("res://scripts/world/ExoticRefinery.gd")
const AssemblyBayHoloScene = preload("res://assets/models/buildings/unit_assembly_bay.glb")
const AssemblyBayScript = preload("res://scripts/world/UnitAssemblyBay.gd")
# const PowerSuitScript = preload("res://scripts/units/PowerSuitUnit.gd")
const SynapseHudScript = preload("res://scripts/ui/SynapseHUD.gd")
const HarvesterScript = preload("res://scripts/units/ExoticHarvester.gd")

@onready var cam_rig: Node3D = $CameraRig
@onready var camera: Camera3D = $CameraRig/Camera3D
@onready var template_unit: CharacterBody3D = $ViperMk2
@onready var move_marker: MeshInstance3D = $MoveMarker

var terrain: Node3D
var res_hud: CanvasLayer
var hex_ui: CanvasLayer
var pending_build: String = ""
var build_ghost: Node3D = null
var build_ghost_mat: StandardMaterial3D = null
var build_ghost_valid: bool = false
var snapped_oil_pool: Node3D = null
var cam_speed: float = 28.0
var zoom_level: float = 24.0
var is_dragging: bool = false
var drag_start: Vector2
var drag_end: Vector2
var sel_box_ui: Panel
var designer_ui: CanvasLayer
var deploy_count: int = 0
var commander_suit: CharacterBody3D = null
var synapse_hud: CanvasLayer = null
var synapse_mode: bool = false

func _ready() -> void:
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MAXIMIZED)
	var old_ground = get_node_or_null("Ground")
	if old_ground:
		old_ground.visible = false
	terrain = TerrainScript.new()
	terrain.name = "DesertTerrain"
	add_child(terrain)
	res_hud = CanvasLayer.new()
	res_hud.name = "ResourceHUD"
	res_hud.set_script(ResHudScript)
	add_child(res_hud)
	setup_selection_box_ui()
	setup_designer_ui()
	hex_ui = CanvasLayer.new()
	hex_ui.set_script(HexUiScript)
	add_child(hex_ui)
	hex_ui.build_structure_requested.connect(on_build_structure_requested)
	hex_ui.production_menu_requested.connect(func(): if designer_ui: hex_ui.refresh_production_cards(designer_ui.saved_designs))
	hex_ui.design_menu_requested.connect(func(): if designer_ui: designer_ui.modal_bg.visible = !designer_ui.modal_bg.visible)
	hex_ui.deploy_saved_unit_requested.connect(on_deploy_design_requested)
	hex_ui.synapse_link_requested.connect(toggle_synapse_link)
	spawn_sector_entities()

func on_build_structure_requested(sid: String) -> void:
	var req_pwr := 200.0 if sid == "exotic_refinery" else (180.0 if sid == "unit_assembly_bay" else 75.0)
	if res_hud.power < req_pwr:
		res_hud.flash_message("NEED %d HYDROCARBON POWER" % int(req_pwr))
		return
	start_build_placement(sid)

func start_build_placement(sid: String) -> void:
	clear_build_ghost()
	pending_build = sid
	build_ghost = Node3D.new()
	var inst := CollectorHoloScene.instantiate() if sid == "matter_collector" else (AssemblyBayHoloScene.instantiate() if sid == "unit_assembly_bay" else RefineryHoloScene.instantiate())
	if sid == "exotic_refinery": inst.scale = Vector3(1.22, 1.22, 1.22)

	build_ghost.add_child(inst)
	build_ghost_mat = StandardMaterial3D.new()
	build_ghost_mat.albedo_color = Color(0.20, 0.90, 1.0, 0.16)
	build_ghost_mat.emission_enabled = true
	build_ghost_mat.emission = Color(0.18, 0.85, 1.0)
	build_ghost_mat.emission_energy_multiplier = 1.25
	build_ghost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for m in inst.find_children("*", "MeshInstance3D", true, false):
		(m as MeshInstance3D).material_override = build_ghost_mat
	add_child(build_ghost)
	res_hud.flash_message("MOVE CURSOR TO POSITION HOLOGRAM — LEFT-CLICK TO PLACE (RIGHT-CLICK CANCEL)")

func clear_build_ghost() -> void:
	pending_build = ""
	snapped_oil_pool = null
	if is_instance_valid(build_ghost):
		build_ghost.queue_free()
	build_ghost = null
func setup_selection_box_ui() -> void:
	var canvas = CanvasLayer.new()
	add_child(canvas)
	sel_box_ui = Panel.new()
	var style = StyleBoxFlat.new()
	style.bg_color = Color(0.15, 0.85, 0.25, 0.18)
	style.border_color = Color(0.2, 0.95, 0.35, 0.9)
	style.set_border_width_all(2)
	sel_box_ui.add_theme_stylebox_override("panel", style)
	sel_box_ui.visible = false
	canvas.add_child(sel_box_ui)

func setup_designer_ui() -> void:
	designer_ui = CanvasLayer.new()
	designer_ui.set_script(DesignerScript)
	add_child(designer_ui)
	designer_ui.deploy_design_requested.connect(on_deploy_design_requested)

func on_deploy_design_requested(design: Dictionary) -> void:
	var built_bay: Node3D = null
	for b in get_tree().get_nodes_in_group("unit_assembly_bays"):
		if is_instance_valid(b) and b.has_method("is_built") and b.is_built():
			built_bay = b
			break
	if not built_bay:
		res_hud.flash_message("BUILD A UNIT ASSEMBLY BAY FIRST (HAMMER ICON)")
		return
	var c = UnitCatalog.CHASSIS[design["chassis"]]
	var p = UnitCatalog.PROPULSION[design["prop"]]
	var t = UnitCatalog.TURRETS[design["turret"]]
	var cost: float = c["cost"] + p["cost"] + t["cost"]
	var ex_cost: float = p.get("exotic_cost", 0) + t.get("exotic_cost", 0)
	if res_hud.power < cost or res_hud.exotic_earths < ex_cost:
		res_hud.flash_message("INSUFFICIENT RESOURCES (%d PWR / %d NANITIUM)" % [int(cost), int(ex_cost)])
		return
	res_hud.power -= cost
	res_hud.exotic_earths -= ex_cost
	if built_bay.has_method("sync_ingot_stock_display"):
		built_bay.sync_ingot_stock_display()
	if not built_bay.unit_fabricated.is_connected(on_unit_fabricated_from_bay):
		built_bay.unit_fabricated.connect(on_unit_fabricated_from_bay)
	built_bay.queue_unit_production(design)
	res_hud.flash_message("FABRICATING %s IN CYLINDRICAL ROTUNDA..." % design["name"].to_upper())

func on_unit_fabricated_from_bay(design: Dictionary, spawn_pos: Vector3, exit_pos: Vector3) -> void:
	var lane_off := Vector3(-2.4 + (deploy_count % 3) * 2.4, 0.0, 3.2 + int(deploy_count / 3.0) * 2.6)
	deploy_count += 1
	var u = spawn_unit(spawn_pos, design["chassis"], design["prop"], design["turret"])
	u.name = design["name"].validate_node_name()
	if u.has_method("start_bay_rollout"):
		u.start_bay_rollout(exit_pos, exit_pos + lane_off)
	res_hud.flash_message("%s FABRICATION COMPLETE — ROLLING OUT!" % design["name"].to_upper())
func spawn_unit(pos: Vector3, c_id: String, p_id: String, t_id: String) -> CharacterBody3D:
	var u = CharacterBody3D.new()
	u.set_script(UnitScript)
	u.chassis_id = c_id
	u.propulsion_id = p_id
	u.turret_id = t_id
	var col = CollisionShape3D.new()
	var box = BoxShape3D.new()
	box.size = Vector3(1.5, 1.0, 2.2)
	col.shape = box
	col.position = Vector3(0, 0.5, 0)
	u.add_child(col)
	add_child(u)
	var gy: float = terrain.get_height_at(pos.x, pos.z) if terrain else 0.0
	u.global_position = Vector3(pos.x, gy, pos.z)
	u.set_selected(true)
	return u

func spawn_resource(pos: Vector3, r_type: String, prebuilt_collector: bool = false) -> Node3D:
	var rn = StaticBody3D.new()
	rn.set_script(ResNodeScript)
	rn.resource_type = r_type
	add_child(rn)
	rn.global_position = Vector3(pos.x, terrain.get_height_at(pos.x, pos.z), pos.z)
	if prebuilt_collector:
		rn.build_matter_collector()
	return rn

func spawn_sector_entities() -> void:
	# Deploy Marauder Cyborg Abomination Warbands guarding outer Oil Pools & Exotic Earth Deposit
	var marauder_coords := [
		Vector2(28.0, -24.0), Vector2(32.5, -21.0),
		Vector2(-30.0, -34.0), Vector2(-34.0, -30.5),
		Vector2(38.0, 28.0), Vector2(42.0, 31.5), Vector2(35.5, 33.0)
	]
	for mc in marauder_coords:
		var m_unit := CharacterBody3D.new()
		m_unit.set_script(MarauderScript)
		var my: float = float(terrain.get_height_at(mc.x, mc.y)) if (terrain and terrain.has_method("get_height_at")) else 0.0
		m_unit.position = Vector3(mc.x, my, mc.y)
		add_child(m_unit)
	for r in get_tree().get_nodes_in_group("exotic_refineries"):
		r.queue_free()
	for h in get_tree().get_nodes_in_group("harvesters"):
		h.queue_free()
	var base_y: float = terrain.get_height_at(0.0, 26.0)
	cam_rig.global_position = Vector3(0.0, base_y, 26.0)
	if res_hud: res_hud.flash_message("UMNAK ISLAND, ALASKA — NIKOLSKI MOTHER BASE ONLINE [PRESS M FOR ARCHIPELAGO MAP]")
	add_child(MapOverlayScript.new())
	var sd := get_node_or_null("/root/SectorDirector")
	if sd:
		sd.sector_alert.connect(func(_sid: String, msg: String, _crit: bool): if res_hud: res_hud.flash_message(msg))
		var sync_timer := Timer.new()
		sync_timer.wait_time = 2.0
		sync_timer.autostart = true
		add_child(sync_timer)
		sync_timer.timeout.connect(func(): sd.sync_active_sector_from_scene(get_tree()))
	template_unit.global_position = Vector3(-3.5, terrain.get_height_at(-3.5, 24.0), 24.0)
	template_unit.set_selected(true)
	spawn_unit(Vector3(3.5, 0.0, 24.0), "viper", "wheels", "twin_mg")
	spawn_unit(Vector3(-3.5, 0.0, 28.5), "cobra", "tracks", "cannon")
	spawn_unit(Vector3(3.5, 0.0, 28.5), "viper", "hover", "rocket")
	spawn_unit(Vector3(6.8, 0.0, 25.5), "viper", "wheels", "truck")
	if is_instance_valid(commander_suit): commander_suit.queue_free()
# 	commander_suit = CharacterBody3D.new(); commander_suit.set_script(PowerSuitScript); add_child(commander_suit)
	# commander_suit.global_position = Vector3(0.0, terrain.get_height_at(0.0, 22.0) + 0.1, 22.0)
	if not is_instance_valid(synapse_hud):
		synapse_hud = CanvasLayer.new(); synapse_hud.set_script(SynapseHudScript); add_child(synapse_hud)

	spawn_resource(Vector3(-14.0, 0, 26.0), "oil", true)
	spawn_resource(Vector3(-28.0, 0, 12.0), "oil", false)
	spawn_resource(Vector3(-34.0, 0, -24.0), "oil", false)
	spawn_resource(Vector3(36.0, 0, -26.0), "oil", false)
	spawn_resource(Vector3(18.0, 0, 32.0), "exotic")
	for b_pos in [Vector3(-16, 0, -28), Vector3(0, 0, -36), Vector3(18, 0, -26)]:
		var bunker = StaticBody3D.new()
		bunker.set_script(TargetScript)
		add_child(bunker)
		bunker.global_position = Vector3(b_pos.x, terrain.get_height_at(b_pos.x, b_pos.z), b_pos.z)
func toggle_synapse_link() -> void:
	if not is_instance_valid(commander_suit):
		res_hud.flash_message("COMMANDER SUIT OFFLINE")
		return
	synapse_mode = !synapse_mode
	# commander_suit.set_synapse_active(synapse_mode)
	hex_ui.visible = !synapse_mode
	if synapse_hud: synapse_hud.visible = synapse_mode
	if not synapse_mode and camera:
		camera.make_current()
		res_hud.flash_message("DISCONNECTED SYNAPSE LINK — RTS COMMAND ACTIVE")
	else:
		res_hud.flash_message("SYNAPSE LINK ENGAGED — [RMB] RE4 AIM | [LMB] FIRE/MELEE | [TAB] EXIT")

func _process(delta: float) -> void:
	if Input.is_action_just_pressed("ui_focus_next"):
		toggle_synapse_link()
	if synapse_mode:
		if is_instance_valid(commander_suit) and is_instance_valid(synapse_hud):
			synapse_hud.update_status(commander_suit.WEAPON_NAMES[commander_suit.weapon_idx], commander_suit.is_aiming)
		return
	if designer_ui and designer_ui.modal_bg.visible:
		return
	var input_dir = Vector2.ZERO
	if Input.is_key_pressed(KEY_A): input_dir.x -= 1
	if Input.is_key_pressed(KEY_D): input_dir.x += 1
	if Input.is_key_pressed(KEY_W): input_dir.y -= 1
	if Input.is_key_pressed(KEY_S): input_dir.y += 1
	var move = (cam_rig.global_transform.basis.x * input_dir.x + cam_rig.global_transform.basis.z * input_dir.y).normalized()
	cam_rig.global_position += move * cam_speed * delta
	cam_rig.global_position.x = clampf(cam_rig.global_position.x, -110.0, 110.0)
	cam_rig.global_position.z = clampf(cam_rig.global_position.z, -110.0, 110.0)
	if Input.is_key_pressed(KEY_Q): cam_rig.rotate_y(1.8 * delta)
	if Input.is_key_pressed(KEY_E): cam_rig.rotate_y(-1.8 * delta)
	camera.position.z = lerp(camera.position.z, zoom_level, 8.0 * delta)
	camera.position.y = lerp(camera.position.y, zoom_level * 0.85, 8.0 * delta)
	update_build_ghost()

func update_build_ghost() -> void:
	if pending_build == "" or not is_instance_valid(build_ghost):
		return
	var gpos := get_mouse_ground_pos()
	if gpos == Vector3.INF:
		build_ghost.visible = false
		build_ghost_valid = false
		return
	build_ghost.visible = true
	if pending_build == "matter_collector":
		snapped_oil_pool = null
		var best_d: float = 7.5
		for pool in get_tree().get_nodes_in_group("oil_pools"):
			if not pool.has_collector and not pool.blueprint_placed:
				var d: float = (pool as Node3D).global_position.distance_to(gpos)
				if d < best_d:
					best_d = d
					snapped_oil_pool = pool
		if snapped_oil_pool:
			build_ghost.global_position = snapped_oil_pool.global_position
			build_ghost_valid = true
		else:
			build_ghost.global_position = gpos
			build_ghost_valid = false
	else:
		build_ghost.global_position = gpos
		build_ghost_valid = true
		for r in get_tree().get_nodes_in_group("exotic_refineries"):
			if (r as Node3D).global_position.distance_to(gpos) < 12.5:
				build_ghost_valid = false
				break
	var col := Color(0.20, 0.95, 0.55, 0.18) if build_ghost_valid else Color(0.98, 0.22, 0.22, 0.22)
	var em := Color(0.15, 0.90, 0.45) if build_ghost_valid else Color(0.95, 0.15, 0.15)
	build_ghost_mat.albedo_color = col
	build_ghost_mat.emission = em

func _unhandled_input(event: InputEvent) -> void:
	if synapse_mode: return
	if event is InputEventKey and event.pressed and (event.keycode == KEY_F2 or event.keycode == KEY_B):
		if not (designer_ui and designer_ui.modal_bg.visible and designer_ui.name_input.has_focus()):
			designer_ui.toggle_menu()
			return
	if designer_ui and designer_ui.modal_bg.visible:
		return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom_level = clamp(zoom_level - 2.0, 8.0, 58.0)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom_level = clamp(zoom_level + 2.0, 8.0, 58.0)
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed:
				if pending_build != "":
					confirm_build_placement()
					return
				is_dragging = true
				drag_start = event.position
				drag_end = event.position
				sel_box_ui.position = drag_start
				sel_box_ui.size = Vector2.ZERO
				sel_box_ui.visible = true
			elif is_dragging:
				is_dragging = false
				sel_box_ui.visible = false
				apply_drag_selection()
		elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
			if pending_build != "":
				clear_build_ghost()
				res_hud.flash_message("CONSTRUCTION CANCELLED")
				return
			issue_right_click_order()
	elif event is InputEventMouseMotion and is_dragging:
		drag_end = event.position
		var rect = Rect2(drag_start, drag_end - drag_start).abs()
		sel_box_ui.position = rect.position
		sel_box_ui.size = rect.size
	elif event is InputEventKey and event.pressed:
		for u in get_selected_units():
			if event.keycode == KEY_SPACE and u.has_method("fire_weapon"):
				u.fire_weapon()
			elif event.keycode == KEY_T and u.has_method("cycle_propulsion"):
				u.cycle_propulsion()
func find_nearest_truck(pos: Vector3) -> CharacterBody3D:
	var best_truck: CharacterBody3D = null
	var best_d: float = 99999.0
	for u in get_selected_units():
		if u.has_method("is_constructor") and u.is_constructor():
			var d: float = (u as Node3D).global_position.distance_to(pos)
			if d < best_d:
				best_d = d
				best_truck = u
	if best_truck:
		return best_truck
	for u in get_tree().get_nodes_in_group("player_units"):
		if u.has_method("is_constructor") and u.is_constructor():
			var d: float = (u as Node3D).global_position.distance_to(pos)
			if d < best_d:
				best_d = d
				best_truck = u
	return best_truck

func confirm_build_placement() -> void:
	if not build_ghost_valid or not is_instance_valid(build_ghost):
		res_hud.flash_message("INVALID PLACEMENT SITE")
		return
	var place_pos := build_ghost.global_position
	var truck := find_nearest_truck(place_pos)
	if not truck:
		res_hud.flash_message("NO CONSTRUCTOR TRUCK — BUILD ONE IN [F2 / B]")
		clear_build_ghost()
		return
	if pending_build == "matter_collector" and is_instance_valid(snapped_oil_pool):
		if res_hud.power < 75.0:
			res_hud.flash_message("NEED 75 HYDROCARBON POWER"); clear_build_ghost(); return
		res_hud.power -= 75.0
		snapped_oil_pool.place_collector_blueprint()
		truck.set_build_target(snapped_oil_pool)
		res_hud.flash_message("TRUCK DISPATCHED TO CONSTRUCT MATTER COLLECTOR")
	elif pending_build == "unit_assembly_bay":
		if res_hud.power < 180.0:
			res_hud.flash_message("NEED 180 HYDROCARBON POWER"); clear_build_ghost(); return
		res_hud.power -= 180.0
		var bay := StaticBody3D.new()
		bay.set_script(AssemblyBayScript)
		bay.start_as_blueprint()
		add_child(bay)
		bay.global_position = place_pos
		bay.construction_completed.connect(func(_b: Node3D): res_hud.flash_message("UNIT ASSEMBLY BAY ONLINE — READY FOR PRODUCTION!"))
		truck.set_build_target(bay)
		res_hud.flash_message("TRUCK DISPATCHED TO CONSTRUCT UNIT ASSEMBLY BAY")
	elif pending_build == "exotic_refinery":
		if res_hud.power < 200.0:
			res_hud.flash_message("NEED 200 HYDROCARBON POWER"); clear_build_ghost(); return
		res_hud.power -= 200.0
		var ref := StaticBody3D.new()
		ref.set_script(RefineryScript)
		ref.start_as_blueprint()
		add_child(ref)
		ref.global_position = place_pos
		ref.construction_completed.connect(func(completed_ref: Node3D):
			spawn_harvester_for_refinery(completed_ref.get_approach_world_pos())
			res_hud.flash_message("REFINERY COMPLETE — EXOTIC HARVESTER DEPLOYED!")
		)
		truck.set_build_target(ref)
		res_hud.flash_message("TRUCK DISPATCHED TO CONSTRUCT EXOTIC REFINERY")
	clear_build_ghost()

func spawn_refinery_with_harvester(pos: Vector3) -> void:
	var gy: float = terrain.get_height_at(pos.x, pos.z) if terrain else 0.0
	var ref := StaticBody3D.new()
	ref.set_script(RefineryScript)
	add_child(ref)
	ref.global_position = Vector3(pos.x, gy, pos.z)
	spawn_harvester_for_refinery(ref.global_position)

func spawn_harvester_for_refinery(pos: Vector3) -> void:
	var harv := CharacterBody3D.new()
	harv.set_script(HarvesterScript)
	var col := CollisionShape3D.new(); var box := BoxShape3D.new(); box.size = Vector3(1.8, 1.3, 3.2)
	col.shape = box; col.position = Vector3(0, 0.65, 0); harv.add_child(col)
	add_child(harv)
	var hpos := pos + Vector3(0.0, 0.0, 5.2)
	harv.global_position = Vector3(hpos.x, terrain.get_height_at(hpos.x, hpos.z), hpos.z)

func apply_drag_selection() -> void:
	var rect = Rect2(drag_start, drag_end - drag_start).abs()
	var is_click = rect.size.length() < 8.0
	for u in get_tree().get_nodes_in_group("player_units"):
		var screen_pos = camera.unproject_position(u.global_position)
		if is_click:
			u.set_selected(screen_pos.distance_to(drag_start) < 36.0)
		else:
			u.set_selected(rect.has_point(screen_pos))

func issue_right_click_order() -> void:
	var selected = get_selected_units()
	if selected.is_empty(): return
	var ground_pos = get_mouse_ground_pos()
	if ground_pos == Vector3.INF: return
	var clicked_enemy: Node3D = null
	for enemy in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(enemy) and enemy.global_position.distance_to(ground_pos) < 2.6:
			clicked_enemy = enemy; break
	if clicked_enemy:
		for u in selected:
			if u.has_method("set_attack_target"): u.set_attack_target(clicked_enemy)
	else:
		var clicked_exotic: Node3D = null
		for f in get_tree().get_nodes_in_group("exotic_nodes"):
			if is_instance_valid(f) and f.global_position.distance_to(ground_pos) < 10.5:
				clicked_exotic = f; break
		var clicked_ref: Node3D = null
		for r in get_tree().get_nodes_in_group("exotic_refineries"):
			if is_instance_valid(r) and r.global_position.distance_to(ground_pos) < 8.0:
				clicked_ref = r; break
		if clicked_exotic or clicked_ref:
			var handled := false
			for u in selected:
				if u.is_in_group("harvesters"):
					if clicked_exotic: u.order_harvest_field(clicked_exotic)
					elif clicked_ref: u.order_return_to_refinery(clicked_ref)
					handled = true
			if handled: return
		var cols = ceil(sqrt(selected.size()))
		for i in range(selected.size()):
			var row = int(i / cols); var col = i % int(cols)
			var offset = Vector3((col - (cols - 1) * 0.5) * 2.8, 0, row * 2.8)
			selected[i].set_move_target(ground_pos + offset)
		var gy: float = terrain.get_height_at(ground_pos.x, ground_pos.z)
		move_marker.global_position = Vector3(ground_pos.x, gy + 0.08, ground_pos.z); move_marker.visible = true

func get_selected_units() -> Array:
	var list := []
	for u in get_tree().get_nodes_in_group("player_units"):
		if u.is_selected: list.append(u)
	return list

func get_mouse_ground_pos() -> Vector3:
	var mouse_pos = get_viewport().get_mouse_position()
	var ray_orig := camera.project_ray_origin(mouse_pos); var ray_dir := camera.project_ray_normal(mouse_pos)
	for d in range(1, 140):
		var p := ray_orig + ray_dir * float(d)
		var h: float = terrain.get_height_at(p.x, p.z)
		if p.y <= h: return Vector3(p.x, h, p.z)
	var hit = Plane(Vector3.UP, 0.0).intersects_ray(ray_orig, ray_dir)
	return hit if hit != null else Vector3.INF
