extends Node3D

var arc_mesh: ImmediateMesh
var arc_inst: MeshInstance3D
var arc_mat: StandardMaterial3D
var arc_timer: float = 0.0
var move_intensity: float = 0.0

const PAD_OFFSETS = [
	Vector3(-0.92, 0.16, -0.74),
	Vector3( 0.92, 0.16, -0.74),
	Vector3(-0.92, 0.16,  0.70),
	Vector3( 0.92, 0.16,  0.70)
]

func _ready() -> void:
	arc_mesh = ImmediateMesh.new()
	arc_inst = MeshInstance3D.new()
	arc_inst.mesh = arc_mesh

	arc_mat = StandardMaterial3D.new()
	arc_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	arc_mat.albedo_color = Color(0.45, 0.95, 1.0, 0.9)
	arc_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	arc_inst.material_override = arc_mat
	add_child(arc_inst)

func _process(delta: float) -> void:
	arc_timer -= delta
	if arc_timer <= 0.0:
		arc_timer = lerp(0.11, 0.035, move_intensity)
		rebuild_arcs()

func rebuild_arcs() -> void:
	arc_mesh.clear_surfaces()
	arc_mesh.surface_begin(Mesh.PRIMITIVE_LINES, arc_mat)

	var pad_count := 4 if move_intensity > 0.25 else 2
	for i in range(pad_count):
		var pad: Vector3 = PAD_OFFSETS[(randi() + i) % 4]
		var start_pt := Vector3(pad.x, 0.16, pad.z)
		var angle := randf() * TAU
		var reach: float = lerpf(0.24, 0.42, move_intensity)
		var end_pt := Vector3(pad.x + cos(angle) * reach, 0.02, pad.z + sin(angle) * reach)
		draw_jagged_bolt(start_pt, end_pt, 4, 0.045)

	if move_intensity > 0.15 or randf() < 0.45:
		var pairs := [[0, 1], [2, 3], [0, 2], [1, 3]]
		var pair: Array = pairs[randi() % pairs.size()]
		draw_jagged_bolt(PAD_OFFSETS[pair[0]], PAD_OFFSETS[pair[1]], 6, lerp(0.03, 0.07, move_intensity))

	arc_mesh.surface_end()

func draw_jagged_bolt(a: Vector3, b: Vector3, segments: int, jitter: float) -> void:
	var prev := a
	for s in range(1, segments + 1):
		var t := float(s) / float(segments)
		var pt := a.lerp(b, t)
		if s < segments:
			pt += Vector3(randf_range(-jitter, jitter), randf_range(-jitter * 0.6, jitter * 0.6), randf_range(-jitter, jitter))
		arc_mesh.surface_add_vertex(prev)
		arc_mesh.surface_add_vertex(pt)
		prev = pt
