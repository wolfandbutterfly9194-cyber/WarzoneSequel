# WarzoneSequel (Blue Project Force) — Technical & Artistic Design Document

## 1. Executive Vision & Aesthetic Direction
**WarzoneSequel** is a 3D real-time tactics and modular vehicle warfare game built in **Godot 4**, conceived as a spiritual sequel to *Warzone 2100*. Rather than targeting hyper-realistic modern military visuals or flat low-poly retro graphics, the project establishes a distinct **"Early-PS2 / Next-Gen Tactical Sequel"** aesthetic:
*   **Silhouettes:** Iconic *Warzone 2100* silhouettes (faceted central wedge hulls, heavy armored wheel/track shrouds, electro-gravitic hover nacelles, and modular weapon turrets) elevated with beveled armor plates, recessed concave glass canopies, hollow gun barrels, and multi-material contrast.
*   **Procedural PBR Surface Synthesis:** All surface textures (`albedo` and tangent-space `normal` maps) are generated deterministically via headless Python/Blender pipelines (`_tools/*.py`)—combining splinter-camouflage hull plating, beveled panel seams, micro-rivets, directional rubber tire treads, and high-contrast steel tank links.
*   **Faction Identity System:** Vehicle chassis hulls retain a neutral tactical steel-grey splinter camouflage, while **Propulsion** and **Turret** armor housings dynamically inherit **Team Colors** (`Project Blue` by default) at runtime across every surface.

---

## 2. Project Directory & Code Architecture

    WarzoneSequel/
    ├── _tools/                         # Headless Blender Python asset & texture generators
    │   ├── rebuild_viper_mk2.py        # Viper Mk2 light chassis generator
    │   ├── rebuild_cobra_mk2.py        # Cobra Mk2 medium chassis + splinter-camo texture generator
    │   ├── upgrade_propulsions.py      # Wheels Mk2 (asymmetric 4x4 + sloped armor skirts) generator
    │   ├── upgrade_track_suspension.py # Tracks Mk2 (torsion bars, bronze swing-arms, UV treads) generator
    │   ├── upgrade_hover_mk2.py        # Electro-Gravitic Hover Mk2 (segmented pads + chrome-bracketed boosters)
    │   ├── rebuild_dual_hmg.py         # Dual HMG Mk2 hollow-barrel turret generator
    │   ├── rebuild_light_cannon.py     # Light Cannon hollow-bore turret generator
    │   └── rebuild_minipod_rocket.py   # Mini-Pod Rocket Turret (Boolean-carved 6-tube drum) generator
    ├── assets/
    │   ├── textures/                   # Synthesized 256x256 & 512x512 PNG Albedo & Normal maps
    │   └── models/units/               # Exported binary .glb modular components with attachment sockets
    ├── scripts/
    │   ├── data/
    │   │   └── UnitCatalog.gd          # Central registry of chassis, propulsion, and turret stats/costs
    │   ├── units/
    │   │   └── ModularUnit.gd          # Runtime unit assembler, movement kinematics, combat AI & VFX
    │   ├── vfx/
    │   │   ├── Projectile.gd           # Unified ballistics (Cannon shells, MG tracers, homing Mini-Rockets)
    │   │   ├── ExplosionVFX.gd         # Multi-layered fire, smoke, and dynamic point-light explosions
    │   │   └── GravArcVFX.gd           # Real-time ImmediateMesh electro-gravitic lightning arc generator
    │   ├── entities/
    │   │   └── ScavengerTarget.gd      # Destructible enemy structures with 3D health bars & hit flash
    │   ├── ui/
    │   │   ├── UnitPreview3D.gd        # Isolated SubViewport 3D turntable with drag-orbit & wheel zoom
    │   │   └── UnitDesignerUI.gd       # "Blue Project Force Design" tactical blueprint & deployment UI
    │   └── TestArena.gd                # RTS camera rig, drag-box selection, formation orders & spawning
    └── scenes/
        └── TestArena.tscn              # Main battlefield scene

---

## 3. Modular 3D Hardware Catalog (`UnitCatalog.gd`)

Every unit is dynamically assembled at runtime from three independent `.glb` sockets (**Chassis + Propulsion + Turret**), enabling `2 × 3 × 3 = 18` distinct tactical vehicle combinations.

### 3.1 Chassis Bodies (Neutral Splinter-Camo Hulls)

| ID | Name | Armor HP | Speed Mult | Turn Mult | Propulsion Scale | Key Visual & Structural Features |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `viper` | **Viper Mk2** | `100` | `1.15x` | `1.15x` | `(0.95, 0.96, 0.94)` | Sleek faceted central wedge fuselage, recessed concave obsidian-glass visor slit, rear engine deck, flush `Socket_Turret`. |
| `cobra` | **Cobra Mk2** | `190` | `0.88x` | `0.85x` | `(1.12, 1.08, 1.18)` | Heavy elongated medium hull, broad sloped front glacis with cheek plates, concave glass visor slit, twin dark-cyan rear coolant cylinders. |

### 3.2 Propulsion Modules (Team-Colored Armor + Dynamic Chassis Morphing)
Propulsion assemblies automatically scale via `c_data["prop_scale"]` to fit light vs. medium chassis proportions without clipping:
*   **Wheels Mk2 (`wheels`):**
    *   *Stats:* Base Speed `8.5`, Turn Rate `4.6`, Cost `30 PWR`.
    *   *Geometry & Kinematics:* Asymmetric 4x4 stance featuring smaller steerable front wheels (`r = 0.25`) and larger rear drive wheels (`r = 0.35`) with thick sculpted rubber treads, bright silver machined wheel cores, heavy cross-chassis mounting beams, and slanted **Project Blue** armored fender shrouds. Front wheels steer into turns (`lerp_angle`) while all wheels spin proportionally to ground velocity and individual wheel radius.
*   **Tracks Mk2 (`tracks`):**
    *   *Stats:* Base Speed `6.4`, Turn Rate `3.6`, Cost `60 PWR`.
    *   *Geometry & Kinematics:* Continuous loop track belts (`TrackBelt_L/R`) driven by differential UV scrolling (`uv1_offset.x`) that responds to both forward velocity and tank-turn differential. Features 5 exposed silver road wheels per side, dark gunmetal torsion tube housings, bright steel torsion shafts, bronze locking collars, angled hydraulic swing-arms, and sloped **Project Blue** track skirts.
*   **Hover Mk2 (`hover`):**
    *   *Stats:* Base Speed `10.5`, Turn Rate `5.2`, Cost `80 PWR`.
    *   *Geometry & Kinematics:* Achieved via **Electro-Gravitic Reversal**. Features four corner outrigger nacelles with two-tone segmented sloped top plates (alternating **Project Blue** armor and dark textured metal), copper induction coils, glowing cyan gravitic emitters, and twin rear booster tubes clamped in textured chrome brackets with deep void-black concave exhaust cavities. Dynamically bobs when idling, banks into turns, crackles with `GravArcVFX` lightning arcs, and ignites twin blue plasma thruster plumes when accelerating.

### 3.3 Weapon Turrets (Team-Colored Housings + Hollow Barrels)
*   **Light Cannon (`cannon`):** `35.0 DMG` | `1.15s` reload | `16.5m` range | `50 PWR`. Angled Project Blue wedge housing, armored steel mantlet, thermal-sleeved smoothbore barrel with recoil animation (`Turret_Barrel`), and a hollow cyan-steel muzzle brake.
*   **Dual HMG Mk2 (`twin_mg`):** `14.0 DMG` | `0.22s` reload | `15.5m` range | `45 PWR`. Heavy wedge turret with side cooling vents, steel mantlet, perforated cooling shrouds, and twin hollow rifled barrels (`Socket_Muzzle_L/R`) that alternate high-velocity tracer fire.
*   **Mini-Pod Rocket Turret (`rocket`):** `24.0 DMG × 3-round salvo` | `2.1s` reload | `19.0m` range | `85 PWR`. Project Blue U-cradle housing an elevated launcher drum with two dark-red structural brace bands, a top-rear louvered exhaust vent panel, and 6 Boolean-carved hollow launch tubes firing guided micro-missiles.
---

## 4. Blue Project Force Design Terminal (`UnitDesignerUI.gd` & `UnitPreview3D.gd`)
Inspired by *Warzone 2100*'s iconic Design menu, pressing **`F2`** or **`B`** (or clicking **`[F2 / B] DESIGN UNIT`**) opens a full-screen tactical blueprint overlay:
*   **Column 1 — Subsystem Selectors:** Category tabs (`BODY`, `PROPULSION`, `TURRET`) displaying all available components, power costs, and active selection highlights.
*   **Column 2 — Interactive 3D Assembly Bay (`UnitPreview3D.gd`):**
    *   Isolated `SubViewport` with dedicated directional key + cyan rim lighting, holographic pedestal ring, and real-time assembly preview.
    *   Supports **Left-Click Drag** to orbit 360° around the prototype and **Mouse Wheel Scroll** (`2.0m – 6.5m`) to inspect fine details like hollow gun bores, concave glass canopies, and torsion-bar suspension.
    *   Includes a **Designation (`LineEdit`)** field to name custom designs, live **Armor HP / Mobility / Firepower** progress bars, **`SAVE BLUEPRINT`**, and **`BUILD & DEPLOY`**.
*   **Column 3 — Saved Blueprints Roster:** Pre-populated with starter templates (*Viper Light Scout*, *Cobra Heavy Tank*, *Viper Hover Striker*) plus any user-saved custom blueprints—allowing instant reloading into the 3D bay or one-click **`DEPLOY`** onto the battlefield.

---

## 5. Combat, Ballistics & RTS Command Systems

### 5.1 Multi-Weapon Ballistics (`Projectile.gd`)
*   **Cannon Shells (`cannon`):** High-energy projectiles subject to gravitational drop (`5.5 m/s²`), trailing volumetric smoke cubes and detonating on impact with dynamic `OmniLight3D` flashes and expanding fire/smoke plumes (`ExplosionVFX.gd`).
*   **Dual HMG Tracers (`mg`):** Ultra-fast (`54 m/s`) alternating left/right luminous yellow-gold rounds designed for sustained suppression.
*   **Mini-Pod Rockets (`rocket`):** 3-round staggered salvos (`0.12s` interval) that steer dynamically toward their locked target (`lerp` guidance) with dense smoke trails.

### 5.2 RTS Squad AI & Controls (`TestArena.gd` & `ModularUnit.gd`)
*   **Selection & Formations:** Left-click individual units or drag a green selection rectangle to group-select squads; units display glowing green ground selection rings and apply soft separation steering (`2.4m` radius) so squads never stack on a single point.
*   **Automated Target Acquisition:** Units continuously scan the `"enemies"` group within their turret's `attack_range`, smoothly slewing turrets toward targets and opening fire once yaw alignment is within `0.15 rad`.

### 5.3 Keyboard & Mouse Controls

| Input | Action |
| :--- | :--- |
| **Left-Click / Drag-Box** | Select single unit or drag-select squad |
| **Right-Click Ground** | Move selected squad in grid formation |
| **Right-Click Enemy** | Assign focus-fire attack target |
| **`W A S D` / `Q E` / Mouse Wheel** | Pan camera, rotate camera yaw, and zoom |
| **`F2` or `B`** | Open / Close **Blue Project Force Design** terminal |
| **`T`** | Cycle propulsion live (`Wheels` → `Tracks` → `Hover`) on selected units |
| **`Space`** | Manual test-fire selected units' weapons |

---

## 6. Planned Next Milestones
1.  **Power Economy, Oil Derricks & Factory Queue:** Capturable Oil Derricks generating Power over time, real resource deduction when deploying blueprints, and a bottom-screen Factory production bar.
2.  **Scavenger Counter-Attacks & Player Unit Health:** Armed Scavenger bunkers and Raider buggies that return fire, floating 3D health bars on player units, and wreck explosions.
3.  **Base Construction & Constructor Trucks:** A Constructor/Truck turret capable of driving to placed blueprints to erect Power Generators, Factories, and Defensive Hardpoints.

## Recent Milestone Updates — Nanitium Supply Chain, Unit Assembly Bay & Hex Command UI
* **Exotic Earth & Root Nanitium Extraction:**
  * Single central Exotic Earth deposit featuring ground fissures, crystalline tree & crack-sprouting roots, and turbulent swirling nanite/miasma particle flows.
  * Enclosed armored Exotic Harvester with top glass viewport showing real-time liquefied Root Nanitium fill and symmetrical rear discharge into the Exotic Refinery's hexagonal steel-grate smelting pit.
* **Exotic Refinery & Aerial Nanitium Ingot Logistics:**
  * High-contrast `1024x1024` weathered steel/pewter industrial refinery with right-flank annex wing, overhead welded transfer pipes, concave recessed red-scanning AI optic, and muted-blue vapor/nanite exhaust stacks.
  * Three sequential `Processed Nanitium` reactor tanks (`300` capacity each, synced 1:1 with Harvester loads) that drain once full, opening the rooftop clamshell dome to launch a **Dual-Rotor Aerial Cargo Drone** carrying **10 beveled pearlescent rainbow Refined Nanitium ingots** (`+10` ingots per run; players start with `0` Refined Nanitium).
* **Unit Assembly Bay & Rebalanced Economy:**
  * Drive-through **Unit Assembly Bay** (`180 PWR`) with animated front/rear hazard-chevron bay doors, hydraulic rams, cyan plasma conduits, and a rooftop cargo hatch receiving aerial ingot drops.
  * Basic units (Viper chassis, Wheels, Tracks, Twin MG, Light Cannon, Mini-Pod Rocket, Constructor Truck) require only Hydrocarbon Power, while advanced subsystems (Cobra Heavy Chassis, Electro-Gravitic Hover) require `4-5` Refined Nanitium ingots.
* **Hex Command UI Separation:**
  * **Hammer Hex:** Structure Construction Bay (`Matter Collector`, `Exotic Refinery`, `Unit Assembly Bay`).
  * **Cog Hex:** Dedicated Unit Assembly Production drawer listing saved blueprints, stats (`HP`, `SPD`, `FIREPOWER`), and build costs.
  * **Tank Hex:** Opens the Blue Project Force Design screen for customizing and saving new unit blueprints.