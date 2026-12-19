# WarzoneSequel (Blue Project Force) — Technical & Artistic Design Document

## 1. Executive Vision & Aesthetic Direction
**WarzoneSequel** is a 3D real-time tactics, base-building, and modular vehicle warfare game built in **Godot 4**, conceived as a spiritual sequel to *Warzone 2100*. It establishes an **"Early-PS2 / Next-Gen Tactical Sequel"** aesthetic:
* **Silhouettes:** Iconic *Warzone 2100* silhouettes (faceted central wedge hulls, heavy armored wheel/track shrouds, electro-gravitic hover nacelles, and modular weapon turrets) elevated with beveled armor plates, recessed concave glass canopies, hollow gun barrels, and multi-material contrast.
* **Procedural PBR Surface Synthesis:** All surface textures (`albedo` and tangent-space `normal` maps) are generated deterministically via headless Python/Blender pipelines (`_tools/*.py`)—combining splinter-camouflage hull plating, beveled panel seams, micro-rivets, directional rubber tire treads, high-contrast steel tank links, weathered concrete aprons, and diagonal hazard strips.
* **Faction Identity System:** Vehicle chassis hulls retain neutral tactical steel-grey splinter camouflage, while **Propulsion** and **Turret** armor housings dynamically inherit **Team Colors** (`Project Blue` by default) at runtime.

---

## 2. Project Directory & Code Architecture

    WarzoneSequel/
    ├── _tools/                         # Headless Blender Python asset & texture generators
    │   ├── rebuild_viper_mk2.py        # Viper Mk2 light chassis generator
    │   ├── rebuild_cobra_mk2.py        # Cobra Mk2 medium chassis + splinter-camo texture generator
    │   ├── upgrade_propulsions.py      # Wheels Mk2 (asymmetric 4x4 + sloped armor skirts) generator
    │   ├── upgrade_track_suspension.py # Tracks Mk2 (torsion bars, bronze swing-arms, UV treads) generator
    │   ├── upgrade_hover_mk2.py        # Electro-Gravitic Hover Mk2 (segmented pads + chrome boosters)
    │   ├── rebuild_dual_hmg.py         # Dual HMG Mk2 hollow-barrel turret generator
    │   ├── rebuild_light_cannon.py     # Light Cannon hollow-bore turret generator
    │   ├── rebuild_minipod_rocket.py   # Mini-Pod Rocket Turret (Boolean-carved 6-tube drum) generator
    │   ├── build_concept_refinery.py   # Exotic Refinery 3D structure, hexagonal pit & gantry lasers
    │   ├── fix_refinery_contrast.py    # 1024x1024 weathered steel/pewter/concrete refinery PBR pass
    │   └── build_unit_assembly_bay.py  # 3-Wing Unit Assembly Bay Complex (Drone Annex + 500-Bar Vault + Rotunda)
    ├── assets/
    │   ├── textures/                   # Synthesized PNG Albedo & Normal maps
    │   └── models/
    │       ├── units/                  # Exported binary .glb modular vehicle & drone components
    │       ├── buildings/              # Exported binary .glb industrial buildings (exotic_refinery, unit_assembly_bay)
    │       └── resources/              # Matter Collector & resource node meshes
    ├── scripts/
    │   ├── data/
    │   │   └── UnitCatalog.gd          # Central registry of chassis, propulsion, and turret stats/costs
    │   ├── units/
    │   │   ├── ModularUnit.gd          # Runtime unit assembler, movement kinematics, constructor AI & bay rollout
    │   │   ├── ExoticHarvester.gd      # Electro-gravitic resource harvester, laser mining & refinery docking
    │   │   ├── NanitiumCargoDrone.gd   # Dual-rotor aerial transport delivering 10-bar ingot crates
    │   │   └── PowerSuitUnit.gd        # Powered infantry / exosuit unit controller
    │   ├── world/
    │   │   ├── DesertTerrain.gd        # Procedural heightmap terrain + dynamic building pad flattening
    │   │   ├── ResourceNode.gd         # Hydrocarbon oil pools & Exotic Earth crystalline deposits
    │   │   ├── ExoticRefinery.gd       # Hexagonal liquid pit reservoir, gantry smelting lasers & 3 reactor tanks
    │   │   └── UnitAssemblyBay.gd      # 3-wing assembly complex, 500-bar MultiMesh vault & rotunda ring fabrication
    │   ├── vfx/
    │   │   ├── Projectile.gd           # Unified ballistics (Cannon shells, MG tracers, homing Mini-Rockets)
    │   │   ├── ExplosionVFX.gd         # Multi-layered fire, smoke, and dynamic point-light explosions
    │   │   └── GravArcVFX.gd           # Real-time ImmediateMesh electro-gravitic lightning arc generator
    │   ├── entities/
    │   │   └── ScavengerTarget.gd      # Destructible enemy structures with 3D health bars & hit flash
    │   ├── ui/
    │   │   ├── HexCommandUI.gd         # Separated Hammer (Build), Cog (Production), Tank (Design) & Synapse HUD
    │   │   ├── ResourceHUD.gd          # Live Hydrocarbon Power & Refined Nanitium ingot counter + status ticker
    │   │   ├── UnitPreview3D.gd        # Isolated SubViewport 3D turntable with drag-orbit & wheel zoom
    │   │   └── UnitDesignerUI.gd       # "Blue Project Force Design" tactical blueprint & deployment terminal
    │   └── TestArena.gd                # RTS camera rig, drag-box selection, construction placement & bay rollout
    └── scenes/
        └── TestArena.tscn              # Main battlefield scene

---

## 3. Modular 3D Hardware Catalog (`UnitCatalog.gd`)

Every unit is dynamically assembled at runtime from three independent `.glb` sockets (**Chassis + Propulsion + Turret**), enabling `2 × 3 × 4 = 24` distinct tactical and utility vehicle configurations.

### 3.1 Chassis Bodies (Neutral Splinter-Camo Hulls)

| ID | Name | Armor HP | Speed Mult | Turn Mult | Propulsion Scale | Key Visual & Structural Features |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `viper` | **Viper Mk2** | `100` | `1.15x` | `1.15x` | `(0.95, 0.96, 0.94)` | Sleek faceted central wedge fuselage, recessed concave obsidian-glass visor slit, rear engine deck, flush `Socket_Turret`. |
| `cobra` | **Cobra Mk2** | `190` | `0.88x` | `0.85x` | `(1.12, 1.08, 1.18)` | Heavy elongated medium hull, broad sloped front glacis with cheek plates, concave glass visor slit, twin dark-cyan rear coolant cylinders. |

### 3.2 Propulsion Modules (Team-Colored Armor + Dynamic Chassis Morphing)
* **Wheels Mk2 (`wheels`):** Base Speed `8.5`, Turn Rate `4.6`, Cost `45 PWR + 5 Nanitium`. Asymmetric 4x4 stance (`r = 0.25` front steerable wheels, `r = 0.35` rear drive wheels) with sculpted rubber treads, machined silver cores, cross-chassis beams, and slanted **Project Blue** fender shrouds.
* **Tracks Mk2 (`tracks`):** Base Speed `6.4`, Turn Rate `3.6`, Cost `75 PWR`. Continuous loop track belts (`TrackBelt_L/R`) with differential UV scrolling (`uv1_offset.x`), 5 silver road wheels per side, torsion tube housings, bronze locking collars, and sloped **Project Blue** track skirts.
* **Hover Mk2 (`hover`):** Base Speed `10.5`, Turn Rate `5.2`, Cost `150 PWR + 4 Nanitium`. Four corner electro-gravitic nacelles with segmented sloped top plates, copper induction coils, glowing cyan emitters, twin rear booster tubes, `GravArcVFX` lightning arcs, and dynamic banking/plumes.

### 3.3 Weapon & Utility Turrets
* **Constructor Truck (`truck`):** `0.0 DMG` | `6.5m` combat / `20.5m` multi-wing weld reach | `40 PWR`. Hydraulic welding crane boom that drives to placed building blueprints and fires a cyan plasma welding beam.
* **Light Cannon (`cannon`):** `35.0 DMG` | `1.15s` reload | `16.5m` range | `50 PWR`. Angled wedge housing, steel mantlet, thermal-sleeved smoothbore barrel with recoil (`Turret_Barrel`), and hollow muzzle brake.
* **Dual HMG Mk2 (`twin_mg`):** `14.0 DMG` | `0.22s` reload | `15.5m` range | `45 PWR`. Heavy wedge turret with perforated cooling shrouds and alternating twin hollow rifled barrels (`Socket_Muzzle_L/R`).
* **Mini-Pod Rocket Turret (`rocket`):** `24.0 DMG × 3-round salvo` | `2.1s` reload | `19.0m` range | `85 PWR`. U-cradle launcher drum with 6 Boolean-carved hollow launch tubes firing guided micro-missiles.
---

## 4. End-to-End Nanitium Resource & Industrial Production Pipeline

### 4.1 Exotic Earth Extraction & Exotic Harvester (`ExoticHarvester.gd`)
* **Deposit & Group Discovery:** Automatically scans `"exotic_nodes"`, `"exotic_fields"`, `"exotic_deposits"`, and `"resource_nodes"` (with scene-child fallback) to locate the central Exotic Earth fissure patch, while resolving refineries across both `"exotic_refineries"` and `"refineries"` groups.
* **Electro-Gravitic Mining:** Uses 6 recessed gravitic thruster pods and dual cyan mining lasers (`Socket_Laser_L/R`) to liquefy Exotic Earth into **Root Nanitium** (`MAX_CARGO = 300.0`), filling the harvester's top glass tank via a custom `fbm_swirl` obsidian/violet/cyan/amber spatial shader.
* **Automated Dock & Discharge:** Navigates to `Socket_Approach`, reverses onto `Socket_Dock`, tips its dump bed (`tip_angle -> 0.62 rad`) with rear hatch articulation, and pours a continuous glowing liquid stream into the refinery's intake pit.

### 4.2 Exotic Refinery (`ExoticRefinery.gd` & `exotic_refinery.glb`)
* **Twin Hexagonal Blast Doors (`HexDoor_L` / `HexDoor_R`):** Swing open outward (`108°`) whenever a Harvester docks or gantry smelting is active.
* **Flat Wall-to-Wall Liquid Pit Reservoir:** Raw liquefied Root Nanitium renders as a 6-sided tapered hexagonal prism (`CylinderMesh`, `top_radius = 2.42`, `bottom_radius = 1.98`, `height = 1.65`, rotated `30°` at `(0.0, y, 3.225)`) rising along the pit walls from `y = -2.55` (empty) to `y = -1.05` (full) as `stored_raw_ore` fills (`0` to `300`).
* **Dynamic Gantry Smelting Lasers:** Dual overhead gantry lasers (`Socket_RefLaser_L/R`) sweep across the rising/falling liquid surface (`pit_ore_pile.global_position.y + 0.825`), spawning plasma hotspots, sparks, and vapor plumes while draining the pit and filling three sequential `Processed Nanitium` reactor tanks (`300` capacity each).
* **Clamshell Dome & Aerial Cargo Drone Launch (`NanitiumCargoDrone.gd`):** Once all 3 reactor tanks reach capacity, they press and drain over `8.0s`, opening the rooftop clamshell dome (`Ref_DomeHinge_L/R`) to launch a twin-ducted-rotor **Nanitium Cargo Drone** carrying a 10-bar beveled iridescent Nanitium ingot crate (`+10` Refined Nanitium per delivery).

### 4.3 Three-Wing Unit Assembly Bay Complex (`UnitAssemblyBay.gd` & `unit_assembly_bay.glb`)
Constructed by a Constructor Truck (`180 PWR`), the Unit Assembly Bay sits on a unified **staggered heavy concrete & diagonal-hazard perimeter base plate** (zero coplanar Z-fighting) and divides industrial logistics into three connected structures:
1. **Right-Side Drone Cargo Drop-Off Annex (`x = +9.8`):** Features an animated rooftop clamshell hatch (`Uab_RoofHatch_L/R` at `Socket_RoofDrop`) receiving Cargo Drone ingot drops and feeding them through an **enclosed illuminated transfer corridor** (`x = +6.45`) into the central vault.
2. **Central Glass-Roofed 500-Bar Nanitium Vault (`x = 0.0`):** Sealed on all four sides with solid gunmetal armor walls and vertical pilasters (no exterior doors), topped by a **large transparent cyan-tinted glass skylight (`Uab_MainVaultGlassRoof`)**. Inside, a `MultiMeshInstance3D` (`MAX_INGOT_BARS = 500`, arranged in a `5 × 10 × 10` palletized stack on `Uab_VaultDisplayDeck`) displays the live count of beveled pearlescent-iridescent **Refined Nanitium ingots** (`ResourceHUD.exotic_earths`).
3. **Left-Side Cylindrical Glass & Metal Fabrication Rotunda (`x = -10.8`):**
   * Connected to the central vault via a second enclosed transfer corridor (`x = -6.05`), this `6.2m`-tall cylindrical bay (`radius = 4.65m`) features **12 alternating vertical gunmetal armor ribs and curved transparent glass wall segments** (`Uab_FabGlassSeg_*`) beneath a glass dome cap.
   * **Counter-Rotating Vertical Constructor Rings (`Uab_FabRing_0..2`):** Three concentric segmented steel rings with glowing cyan laser emitters counter-rotate around Y while oscillating vertically (`y = 0.95m` to `5.45m`).
   * **Ground-Up Standing Fabrication (`reveal_y` Shader):** Clicking any saved blueprint in the **Cog Production Drawer** deducts Power & Nanitium ingots, updates the 500-bar glass vault display, and instantiates the real multi-part 3D vehicle standing stationary on the central turntable facing forward (`rotation.y = PI`). A world-space `reveal_y` clip shader materializes the vehicle **from the ground up** with a glowing cyan weld band as 6 laser beams from the rising rings weld each layer.
   * **Integrated Exit Corridor & Rollout Gate:** At `72%` fabrication progress, the motorized rollout doors (`Uab_FabDoor_L/R`) at the mouth of the unobstructed front exit tunnel (`y = -8.42`) swing open to `95°`. Upon completion, `ModularUnit.start_bay_rollout()` drives the finished vehicle smoothly from the central turntable down the illuminated exit corridor, through the open doors, and onto the desert rally lane.

---

## 5. Hex Command UI & Controls (`HexCommandUI.gd`)
* **Hammer Hex (Structure Construction):** Places blueprints for `Matter Collector` (`75 PWR`), `Exotic Refinery` (`200 PWR`), and `Unit Assembly Bay` (`180 PWR`), dispatching a Constructor Truck.
* **Cog Hex (Unit Assembly Production):** Lists saved blueprints from `UnitDesignerUI.saved_designs` with subsystem stats (`HP`, `SPD`, `FIREPOWER`) and resource costs; clicking any card queues fabrication inside the Cylindrical Rotunda.
* **Tank Hex (Blue Project Force Design Terminal):** Opens the full-screen 3D vehicle designer (`F2` or `B`) with 360° orbit/zoom `UnitPreview3D` turntable and custom blueprint saving.
* **Synapse Hex:** Toggles tactical telemetry and neural link overlays.

| Input | Action |
| :--- | :--- |
| **Left-Click / Drag-Box** | Select single unit or drag-select squad |
| **Right-Click Ground / Node** | Move squad in formation, or order Harvester to mine/dock |
| **Right-Click Enemy** | Assign focus-fire attack target |
| **`W A S D` / `Q E` / Mouse Wheel** | Pan camera, rotate camera yaw, and zoom |
| **`F2` or `B`** | Open / Close **Blue Project Force Design** terminal |
| **`T`** | Cycle propulsion live (`Wheels` → `Tracks` → `Hover`) on selected units |
| **`Space`** | Manual test-fire selected units' weapons |