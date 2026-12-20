extends Node

signal sector_changed(new_sector_id: String)
signal sector_alert(sector_id: String, message: String, is_critical: bool)
signal background_tick_completed(sector_id: String)

const SIM_INTERVAL: float = 1.0

var active_sector_id: String = "umnak"
var campaign_time_sec: float = 0.0
var _tick_accum: float = 0.0

var sectors: Dictionary = {
	"umnak": {
		"id": "umnak",
		"name": "Umnak Island — Nikolski Mother Base",
		"region": "Map 1 • Starting Sector (Mount Vsevidof)",
		"chart_pos": Vector2(0.18, 0.76),
		"owner": "blue_project",
		"discovered": true,
		"power": 1200.0,
		"refined_nanitium": 0.0,
		"raw_exotic_ore": 0.0,
		"collectors": 1,
		"refineries": 0,
		"assembly_bays": 0,
		"defense_rating": 40.0,
		"enemy_strength": 0.0,
		"threat_meter": 0.0,
		"production_queue": [],
		"garrison_units": [
			{"chassis": "viper", "propulsion": "wheels", "turret": "truck", "hp_ratio": 1.0},
			{"chassis": "viper", "propulsion": "tracks", "turret": "cannon", "hp_ratio": 1.0},
			{"chassis": "viper", "propulsion": "wheels", "turret": "twin_mg", "hp_ratio": 1.0},
		],
		"event_log": ["Mother Base beachhead established at Nikolski Cove, Umnak I."]
	},
	"unalaska": {
		"id": "unalaska",
		"name": "Unalaska Island — Makushin & Dutch Harbor",
		"region": "Map 2 • Opening Mission Objective",
		"chart_pos": Vector2(0.45, 0.56),
		"owner": "marauders",
		"discovered": true,
		"power": 450.0,
		"refined_nanitium": 0.0,
		"raw_exotic_ore": 0.0,
		"collectors": 2,
		"refineries": 0,
		"assembly_bays": 0,
		"defense_rating": 15.0,
		"enemy_strength": 80.0,
		"threat_meter": 18.0,
		"production_queue": [],
		"garrison_units": [],
		"event_log": ["Marauder fuel depot & fjord outposts spotted near Makushin Volcano."]
	},
	"akutan": {
		"id": "akutan",
		"name": "Akutan & Akun Islands — Bering Strait",
		"region": "Map 3 • Opening Mission Objective",
		"chart_pos": Vector2(0.66, 0.42),
		"owner": "marauders",
		"discovered": true,
		"power": 350.0,
		"refined_nanitium": 0.0,
		"raw_exotic_ore": 0.0,
		"collectors": 1,
		"refineries": 0,
		"assembly_bays": 0,
		"defense_rating": 20.0,
		"enemy_strength": 105.0,
		"threat_meter": 28.0,
		"production_queue": [],
		"garrison_units": [],
		"event_log": ["Twin-island radar relay jamming Blue Project comms across Akutan Pass."]
	},
	"unimak": {
		"id": "unimak",
		"name": "Unimak Island — Mount Shishaldin & False Pass",
		"region": "Map 4 • Opening Mission Climax",
		"chart_pos": Vector2(0.84, 0.24),
		"owner": "marauders",
		"discovered": true,
		"power": 600.0,
		"refined_nanitium": 0.0,
		"raw_exotic_ore": 0.0,
		"collectors": 3,
		"refineries": 0,
		"assembly_bays": 0,
		"defense_rating": 25.0,
		"enemy_strength": 145.0,
		"threat_meter": 40.0,
		"production_queue": [],
		"garrison_units": [],
		"event_log": ["Heavy Marauder command citadel fortified beneath Mount Shishaldin."]
	}
}

func _process(delta: float) -> void:
	campaign_time_sec += delta
	_tick_accum += delta
	if _tick_accum >= SIM_INTERVAL:
		var steps := int(_tick_accum / SIM_INTERVAL)
		_tick_accum -= float(steps) * SIM_INTERVAL
		for _s in range(steps):
			_simulate_all_offscreen_sectors(SIM_INTERVAL)

func get_active_sector() -> Dictionary:
	return sectors.get(active_sector_id, {})

func get_sector(sector_id: String) -> Dictionary:
	return sectors.get(sector_id, {})

func get_all_sectors() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for k in sectors.keys():
		out.append(sectors[k])
	return out

func queue_offscreen_unit(sector_id: String, design: Dictionary, power_cost: float, nanitium_cost: float, build_time: float = 12.0) -> bool:
	if not sectors.has(sector_id):
		return false
	var sec: Dictionary = sectors[sector_id]
	if float(sec["power"]) < power_cost or float(sec["refined_nanitium"]) < nanitium_cost:
		return false
	sec["power"] = float(sec["power"]) - power_cost
	sec["refined_nanitium"] = float(sec["refined_nanitium"]) - nanitium_cost
	var q: Array = sec["production_queue"]
	q.append({
		"design": design.duplicate(true),
		"remaining": build_time,
		"total": build_time
	})
	return true

func sync_active_sector_from_scene(tree: SceneTree) -> void:
	if not tree or not sectors.has(active_sector_id):
		return
	var sec: Dictionary = sectors[active_sector_id]
	var huds := tree.get_nodes_in_group("resource_hud")
	if huds.size() > 0:
		var hud = huds[0]
		if "power" in hud:
			sec["power"] = float(hud.power)
		if "exotic_earths" in hud:
			sec["refined_nanitium"] = float(hud.exotic_earths)

	var col_count := 0
	for c in tree.get_nodes_in_group("matter_collectors"):
		if is_instance_valid(c) and (not c.has_method("is_built") or c.is_built()):
			col_count += 1
	sec["collectors"] = maxi(1, col_count)

	var ref_count := 0
	var raw_sum := 0.0
	for r in tree.get_nodes_in_group("exotic_refineries"):
		if is_instance_valid(r) and (not r.has_method("is_built") or r.is_built()):
			ref_count += 1
			if "stored_raw_ore" in r:
				raw_sum += float(r.stored_raw_ore)
	sec["refineries"] = ref_count
	sec["raw_exotic_ore"] = raw_sum

	var bay_count := 0
	for b in tree.get_nodes_in_group("unit_assembly_bays"):
		if is_instance_valid(b) and (not b.has_method("is_built") or b.is_built()):
			bay_count += 1
	sec["assembly_bays"] = bay_count

	var roster: Array = []
	var def_score := 15.0 + float(bay_count) * 10.0
	for u in tree.get_nodes_in_group("player_units"):
		if is_instance_valid(u):
			var hp_r := 1.0
			if "hp" in u and "max_hp" in u and float(u.max_hp) > 0.0:
				hp_r = clampf(float(u.hp) / float(u.max_hp), 0.05, 1.0)
			roster.append({
				"chassis": str(u.chassis_id) if "chassis_id" in u else "viper",
				"propulsion": str(u.propulsion_id) if "propulsion_id" in u else "wheels",
				"turret": str(u.turret_id) if "turret_id" in u else "cannon",
				"hp_ratio": hp_r
			})
			def_score += 18.0 * hp_r
	sec["garrison_units"] = roster
	sec["defense_rating"] = def_score

func travel_to_sector(target_sector_id: String, tree: SceneTree) -> bool:
	if not sectors.has(target_sector_id) or target_sector_id == active_sector_id:
		return false
	sync_active_sector_from_scene(tree)
	active_sector_id = target_sector_id
	var sec: Dictionary = sectors[target_sector_id]
	sec["discovered"] = true
	_append_log(sec, "Blue Project command force deployed to %s." % sec["name"])
	sector_changed.emit(target_sector_id)
	return true

func _simulate_all_offscreen_sectors(dt: float) -> void:
	for sector_id in sectors.keys():
		if sector_id == active_sector_id:
			continue
		var sec: Dictionary = sectors[sector_id]
		if str(sec["owner"]) == "blue_project":
			_tick_friendly_offscreen_sector(sec, dt)
		else:
			_tick_enemy_offscreen_sector(sec, dt)
		background_tick_completed.emit(sector_id)

func _tick_friendly_offscreen_sector(sec: Dictionary, dt: float) -> void:
	# 1. Background Hydrocarbon Power & Nanitium Refining
	var pwr_gain := float(sec["collectors"]) * 12.0 * dt
	sec["power"] = float(sec["power"]) + pwr_gain

	var refs := int(sec["refineries"])
	if refs > 0:
		# Automated harvester + refinery throughput (~1.25 Refined Nanitium/sec per active refinery)
		sec["refined_nanitium"] = float(sec["refined_nanitium"]) + float(refs) * 1.25 * dt

	# 2. Background Unit Assembly Bay Production Queue
	var q: Array = sec["production_queue"]
	if q.size() > 0:
		var bays := maxi(1, int(sec["assembly_bays"]))
		var job: Dictionary = q[0]
		job["remaining"] = float(job["remaining"]) - dt * float(bays)
		if float(job["remaining"]) <= 0.0:
			q.pop_front()
			var d: Dictionary = job["design"]
			var roster: Array = sec["garrison_units"]
			roster.append({
				"chassis": d.get("chassis", "viper"),
				"propulsion": d.get("propulsion", "tracks"),
				"turret": d.get("turret", "cannon"),
				"hp_ratio": 1.0
			})
			sec["defense_rating"] = float(sec["defense_rating"]) + 18.0
			var msg := "%s: Assembly Bay finished %s unit." % [sec["name"], str(d.get("name", "Combat Vehicle"))]
			_append_log(sec, msg)
			sector_alert.emit(sec["id"], msg, false)

	# 3. Off-Screen Raid Threat & Auto-Defense Resolution
	var threat := float(sec["threat_meter"]) + 0.55 * dt
	if threat >= 100.0:
		sec["threat_meter"] = 0.0
		_resolve_offscreen_raid(sec)
	else:
		sec["threat_meter"] = threat

func _tick_enemy_offscreen_sector(sec: Dictionary, dt: float) -> void:
	# Enemy islands slowly fortify & stockpile salvage while uncontested
	sec["power"] = float(sec["power"]) + float(sec["collectors"]) * 8.0 * dt
	sec["enemy_strength"] = minf(240.0, float(sec["enemy_strength"]) + 0.15 * dt)

func _resolve_offscreen_raid(sec: Dictionary) -> void:
	var raid_power := randf_range(45.0, 95.0)
	var def_power := float(sec["defense_rating"])
	var roster: Array = sec["garrison_units"]
	if def_power >= raid_power:
		# Garrison repels the raid with minor attrition
		for u in roster:
			u["hp_ratio"] = maxf(0.35, float(u["hp_ratio"]) - randf_range(0.04, 0.12))
		var msg := "ALERT — %s repelled an off-screen Marauder raid!" % sec["name"]
		_append_log(sec, msg)
		sector_alert.emit(sec["id"], msg, false)
	else:
		# Raid breaches defenses: damages stockpiles and knocks out a unit
		sec["power"] = maxf(0.0, float(sec["power"]) - 180.0)
		if roster.size() > 1:
			roster.pop_back()
		sec["defense_rating"] = maxf(10.0, def_power * 0.75)
		var crit_msg := "CRITICAL — %s under heavy attack! Garrison took losses!" % sec["name"]
		_append_log(sec, crit_msg)
		sector_alert.emit(sec["id"], crit_msg, true)

func _append_log(sec: Dictionary, entry: String) -> void:
	var log_arr: Array = sec["event_log"]
	log_arr.append(entry)
	if log_arr.size() > 12:
		log_arr.pop_front()