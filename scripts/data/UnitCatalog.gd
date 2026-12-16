class_name UnitCatalog
extends RefCounted

const CHASSIS = {
    "viper": {
        "name": "Viper Mk2",
        "scene": preload("res://assets/models/units/chassis_viper_mk2.glb"),
        "hp": 100, "speed_mult": 1.15, "turn_mult": 1.15, "prop_scale": Vector3(0.95, 0.96, 0.94), "cost": 95, "exotic_cost": 0
    },
    "cobra": {
        "name": "Cobra Mk2",
        "scene": preload("res://assets/models/units/chassis_cobra_mk2.glb"),
        "hp": 190, "speed_mult": 0.88, "turn_mult": 0.85, "prop_scale": Vector3(1.12, 1.08, 1.18), "cost": 180
    }
}

const PROPULSION = {
    "wheels": {
        "name": "Wheels Mk2",
        "scene": preload("res://assets/models/units/prop_wheels_mk2.glb"),
        "base_speed": 8.5, "base_turn": 4.6, "wheel_radius": 0.32, "mode": "wheels", "cost": 45, "exotic_cost": 5
    },
    "tracks": {
        "name": "Tracks Mk2",
        "scene": preload("res://assets/models/units/prop_tracks_mk2.glb"),
        "base_speed": 6.4, "base_turn": 3.6, "wheel_radius": 0.18, "mode": "tracks", "cost": 75, "exotic_cost": 0
    },
    "hover": {
        "name": "Hover Mk2",
        "scene": preload("res://assets/models/units/prop_hover_mk2.glb"),
        "base_speed": 10.5, "base_turn": 5.2, "wheel_radius": 0.30, "mode": "hover", "cost": 150, "exotic_cost": 4
    }
}

const TURRETS = {
    "truck": {
"name": "Constructor Truck",
"scene": preload("res://assets/models/units/turret_truck_mk2.glb"),
"proj_type": "none", "damage": 0.0, "interval": 0.5, "range": 6.5, "burst": 1, "cost": 40, "exotic_cost": 0
},
	"cannon": {
        "name": "Light Cannon",
        "scene": preload("res://assets/models/units/turret_light_cannon_mk2.glb"),
        "damage": 35.0, "interval": 1.15, "range": 16.5, "proj_type": "cannon", "burst": 1, "cost": 50, "exotic_cost": 0
    },
    "twin_mg": {
        "name": "Dual HMG Mk2",
        "scene": preload("res://assets/models/units/turret_twin_mg_mk2.glb"),
        "damage": 14.0, "interval": 0.22, "range": 15.5, "proj_type": "mg", "burst": 1, "cost": 45, "exotic_cost": 0
    },
    "rocket": {
        "name": "Mini-Pod Rocket Turret",
        "scene": preload("res://assets/models/units/turret_mini_rocket_mk2.glb"),
        "damage": 24.0, "interval": 2.1, "range": 19.0, "proj_type": "rocket", "burst": 3, "cost": 85, "exotic_cost": 0
    }
}