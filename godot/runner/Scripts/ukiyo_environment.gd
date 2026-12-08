extends Node3D

# Ukiyo Runner - Environment (abandoned desert highway)
#
# Generates the endless-feeling FLOOR, roadside barriers, dead
# trees/poles, and a distant layered mountain-range backdrop around the
# player as they run - a cracked, abandoned two-lane desert highway
# with a mountain skyline on the horizon, dusk-lit by DayNightCycle.
# This is scenery + ground collision ONLY - obstacles, stars, and
# scoring are handled by TrackManager (ukiyo_track_manager.gd).
#
# SETUP:
#   1. Add an empty Node3D to your scene, rename it "Environment".
#   2. Attach this script to it.
#   3. In the Inspector, set "Player Path" to your Player node.
#   4. Delete (or disable) the old flat "Ground" StaticBody3D in
#      main.tscn - this script generates its own floor with
#      collision, so the two would otherwise overlap.
#   5. Leave "Add Lighting" and "Create Camera If Missing" OFF if your
#      scene already has a WorldEnvironment/DirectionalLight/Camera3D
#      (main.tscn already does - Player/CameraRig/Camera3D).

@export var player_path: NodePath

@export_category("Track")
@export var lane_width: float = 2.5          # keep in sync with Player/TrackManager lane_width
@export var segment_length: float = 36.0
@export var segments_ahead: int = 5

@export_category("Presentation")
@export var add_lighting: bool = false        # main.tscn already has WorldEnvironment + DirectionalLight3D
@export var create_camera_if_missing: bool = false  # main.tscn already has Player/CameraRig/Camera3D

# Cracked asphalt + sun-bleached desert palette (see reference photo:
# dark road, faded dashed centerline, dusty ground, hazy blue-purple
# mountains on the horizon under a warm sky).
const ROAD := Color("#232320")
const ROAD_CRACK := Color("#191916")
const CENTERLINE := Color("#c9b064")
const SHOULDER := Color("#7a6a4e")
const BARRIER := Color("#6b665c")
const POLE := Color("#4a4136")
const DEAD_WOOD := Color("#5c4a34")

var _player: Node3D
var _segments: Dictionary = {}
var _materials: Dictionary = {}
var _next_segment: int = 0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	if player_path != NodePath():
		_player = get_node(player_path)
	if _player == null:
		push_error("Ukiyo Environment: Player Path is not set in the Inspector.")
		set_process(false)
		return

	segment_length = maxf(segment_length, 30.0)
	segments_ahead = maxi(segments_ahead, 3)
	_rng.randomize()

	if add_lighting:
		_create_lighting()

	if create_camera_if_missing and get_viewport().get_camera_3d() == null:
		var camera := Camera3D.new()
		add_child(camera)
		camera.current = true
		camera.fov = 75.0

	_build_mountain_backdrop()

	# Pre-build the first stretch of track so it's there on frame 1.
	while _next_segment <= segments_ahead:
		_spawn_segment(_next_segment)
		_next_segment += 1


func _process(_delta: float) -> void:
	if _player == null:
		return

	var current_segment := int(
		floor(maxf(0.0, -_player.global_position.z) / segment_length)
	)

	while _next_segment <= current_segment + segments_ahead:
		_spawn_segment(_next_segment)
		_next_segment += 1

	for segment_id in _segments.keys():
		if int(segment_id) < current_segment - 2:
			var old_segment: Node3D = _segments[segment_id]
			old_segment.queue_free()
			_segments.erase(segment_id)


func _spawn_segment(index: int) -> void:
	var segment := Node3D.new()
	segment.name = "RoadSegment_%d" % index
	add_child(segment)
	segment.position.z = -float(index) * segment_length
	_segments[index] = segment

	var track_width := lane_width * 3.0 + 0.6

	# Road surface, slightly uneven tone per segment (patchy re-tarring /
	# sun damage) instead of one flat uniform color.
	var road_color: Color = ROAD.lerp(ROAD_CRACK, _rng.randf_range(0.0, 0.5))
	_box(
		segment,
		Vector3(track_width, 0.5, segment_length),
		Vector3(0, -0.25, -segment_length * 0.5),
		road_color,
		true
	)

	# Wide, dusty shoulders on either side of the paved lanes.
	for side in [-1.0, 1.0]:
		var shoulder_x: float = side * (track_width * 0.5 + 3.0)
		_box(
			segment,
			Vector3(6.0, 0.35, segment_length),
			Vector3(shoulder_x, -0.3, -segment_length * 0.5),
			SHOULDER
		)

	# Faded dashed centerline (broken, sun-bleached, not solid gold).
	var dash_length := 2.4
	var dash_gap := 2.4
	var dash_z := 0.0
	while dash_z < segment_length:
		_box(
			segment,
			Vector3(0.14, 0.02, dash_length),
			Vector3(0.0, 0.011, -dash_z - dash_length * 0.5),
			CENTERLINE
		)
		dash_z += dash_length + dash_gap

	# Low, cracked concrete roadside barriers.
	for side in [-1.0, 1.0]:
		var edge_x: float = side * (track_width * 0.5 + 0.18)
		_box(
			segment,
			Vector3(0.3, 0.6, segment_length),
			Vector3(edge_x, 0.3, -segment_length * 0.5),
			BARRIER,
			true
		)

		# Sparse dead trees / leaning utility poles instead of temple
		# pillars - an abandoned road, not a shrine.
		for feature_z in [-4.0, -segment_length * 0.55]:
			var feature_x: float = side * (track_width * 0.5 + 2.2 + _rng.randf_range(0.0, 1.5))
			if _rng.randf() < 0.55:
				_dead_tree(segment, Vector3(feature_x, 0.0, feature_z))
			else:
				_utility_pole(segment, Vector3(feature_x, 0.0, feature_z))


func _dead_tree(parent: Node3D, base_position: Vector3) -> void:
	var lean_x := _rng.randf_range(-6.0, 6.0)
	var trunk_height := _rng.randf_range(2.2, 3.6)

	var trunk := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.05
	mesh.bottom_radius = 0.14
	mesh.height = trunk_height
	trunk.mesh = mesh
	trunk.material_override = _material(DEAD_WOOD)
	trunk.position = base_position + Vector3(0, trunk_height * 0.5, 0)
	trunk.rotation_degrees.z = lean_x
	parent.add_child(trunk)

	# A couple of bare branch stubs for silhouette interest.
	for i in range(2):
		var branch := MeshInstance3D.new()
		var branch_mesh := CylinderMesh.new()
		branch_mesh.top_radius = 0.02
		branch_mesh.bottom_radius = 0.045
		branch_mesh.height = 0.9
		branch.mesh = branch_mesh
		branch.material_override = _material(DEAD_WOOD)
		branch.position = base_position + Vector3(0, trunk_height * (0.6 + i * 0.2), 0)
		branch.rotation_degrees = Vector3(0, 0, 60 if i == 0 else -50)
		parent.add_child(branch)


func _utility_pole(parent: Node3D, base_position: Vector3) -> void:
	var pole_height := 4.6
	var pole := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.08
	mesh.bottom_radius = 0.1
	mesh.height = pole_height
	pole.mesh = mesh
	pole.material_override = _material(POLE)
	pole.position = base_position + Vector3(0, pole_height * 0.5, 0)
	parent.add_child(pole)

	var crossbar := MeshInstance3D.new()
	var bar_mesh := BoxMesh.new()
	bar_mesh.size = Vector3(1.1, 0.08, 0.08)
	crossbar.mesh = bar_mesh
	crossbar.material_override = _material(POLE)
	crossbar.position = base_position + Vector3(0, pole_height * 0.92, 0)
	parent.add_child(crossbar)

	_street_lamp(parent, base_position + Vector3(0, pole_height * 0.98, 0))


func _street_lamp(parent: Node3D, position_value: Vector3) -> void:
	# Bare bulb (always visible) + an actual light source that the
	# DayNightCycle script switches on at night via the
	# "ukiyo_street_lights" group.
	var bulb := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 0.14
	sphere.height = 0.28
	bulb.mesh = sphere
	bulb.position = position_value

	var bulb_material := StandardMaterial3D.new()
	bulb_material.albedo_color = Color(1.0, 0.85, 0.55)
	bulb_material.emission_enabled = true
	bulb_material.emission = Color(1.0, 0.75, 0.4)
	bulb_material.emission_energy_multiplier = 0.0  # DayNightCycle turns this up at night
	bulb.material_override = bulb_material
	parent.add_child(bulb)

	var light := OmniLight3D.new()
	light.position = position_value
	light.light_color = Color(1.0, 0.8, 0.5)
	light.omni_range = 8.0
	light.light_energy = 0.0  # DayNightCycle turns this up at night
	light.add_to_group("ukiyo_street_lights")
	light.set_meta("bulb_material", bulb_material)
	parent.add_child(light)


func _box(
	parent: Node3D,
	size: Vector3,
	position_value: Vector3,
	color: Color,
	solid: bool = false
) -> void:
	var mesh_instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh_instance.mesh = mesh
	mesh_instance.material_override = _material(color)
	parent.add_child(mesh_instance)
	mesh_instance.position = position_value

	if solid:
		var body := StaticBody3D.new()
		body.collision_layer = 1
		mesh_instance.add_child(body)

		var collision := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		collision.shape = shape
		body.add_child(collision)


func _material(color: Color) -> StandardMaterial3D:
	if _materials.has(color):
		return _materials[color]

	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	_materials[color] = material
	return material


# ---------------------------------------------------------------------
# Distant mountain range - two layered jagged silhouette ridges (like
# the reference photo), parented directly to the Player so they always
# sit a fixed distance away no matter how far the run goes, giving a
# consistent "infinite horizon" without regenerating huge geometry.
# ---------------------------------------------------------------------

func _build_mountain_backdrop() -> void:
	if _player == null:
		return

	# Far layer: hazier, lower-contrast, slightly bluer (more atmosphere
	# between it and the camera).
	var far_ridge := _make_mountain_ridge(700.0, 55.0, 24, Color("#5a5a78"), 47)
	far_ridge.position = Vector3(0, -2.0, -420.0)
	_player.add_child(far_ridge)

	# Near layer: darker, taller peaks, closer - reads as the main
	# skyline, like the mountain silhouette in the reference photo.
	var near_ridge := _make_mountain_ridge(600.0, 80.0, 20, Color("#332f3d"), 91)
	near_ridge.position = Vector3(0, -2.0, -260.0)
	_player.add_child(near_ridge)


func _make_mountain_ridge(width: float, peak_height: float, segments: int, color: Color, seed_value: int) -> MeshInstance3D:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value

	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_normal(Vector3(0, 0, 1))

	var step: float = width / float(segments)
	var prev_x: float = -width * 0.5
	var prev_top: float = rng.randf_range(peak_height * 0.35, peak_height)
	var bottom_y: float = -10.0  # sink well below ground so there's never a visible gap

	for i in range(1, segments + 1):
		var x: float = -width * 0.5 + step * i
		var top: float = rng.randf_range(peak_height * 0.35, peak_height)

		# Two triangles per segment: a jagged quad from bottom to the
		# ridge line.
		surface.add_vertex(Vector3(prev_x, bottom_y, 0))
		surface.add_vertex(Vector3(prev_x, prev_top, 0))
		surface.add_vertex(Vector3(x, top, 0))

		surface.add_vertex(Vector3(prev_x, bottom_y, 0))
		surface.add_vertex(Vector3(x, top, 0))
		surface.add_vertex(Vector3(x, bottom_y, 0))

		prev_x = x
		prev_top = top

	var mesh: ArrayMesh = surface.commit()

	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = mesh

	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED  # reads as a flat silhouette, like a hazy horizon
	mesh_instance.material_override = material

	return mesh_instance


func _create_lighting() -> void:
	var world_environment := WorldEnvironment.new()
	var environment := Environment.new()

	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#c97a3d")  # warm dusk-desert sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#d9b98a")
	environment.ambient_light_energy = 0.7
	environment.fog_enabled = true
	environment.fog_light_color = Color("#b98a5a")
	environment.fog_density = 0.006

	world_environment.environment = environment
	add_child(world_environment)

	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-25, -30, 0)
	sun.light_color = Color("#ffb066")
	sun.light_energy = 1.3
	sun.shadow_enabled = true
