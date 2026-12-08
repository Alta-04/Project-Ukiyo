extends Node3D

# Ukiyo Runner - Track Manager (Step 3: endless obstacles + scoring)
#
# Spawns obstacles procedurally ahead of the player and despawns them
# once well behind, creating an endless-feeling run without needing to
# regenerate ground geometry. Obstacles are built entirely in code (no
# separate scene files needed) - two types:
#   "jump"  - a low box sitting on the ground, must be jumped over
#   "slide" - a bar suspended at chest height, must be crouched under
#
# Two kinds of spawn rows:
#   - Normal rows: obstacles scattered across lanes, but at least one
#     lane is always left clear, so dodging alone can get you through.
#   - Forced rows ("you MUST jump" / "you MUST crouch"): every lane
#     gets the SAME obstacle type, so there's no dodge-only escape -
#     the player is required to actually jump (or actually crouch) to
#     survive, not just pick a clear lane. These are spaced out with
#     min_rows_between_forced normal rows in between so the run doesn't
#     turn into constant forced actions.
#
# SETUP:
#   1. Add an empty Node3D to your scene, rename it "TrackManager".
#   2. Attach this script to it.
#   3. In the Inspector, set "Player Path" to your Player node.
#   4. Make sure your Ground StaticBody3D's collision + mesh extend far
#      enough along -Z to cover a long run (e.g. size.z = 4000,
#      positioned so it spans from z=0 to roughly z=-4000).
#   5. Press R at any time to restart after a game over.

@export var player_path: NodePath
@export var lane_width: float = 2.5
@export var segment_spacing: float = 12.0       # distance between obstacle spawn points
@export var spawn_ahead_distance: float = 120.0  # keep obstacles spawned this far ahead of the player
@export var despawn_behind_distance: float = 15.0
@export var obstacle_chance: float = 0.75        # chance a given lane gets an obstacle at each spawn point (normal rows)
@export var forced_row_chance: float = 0.3       # chance a spawn point is a "you MUST jump/crouch" row instead
@export var min_rows_between_forced: int = 2      # don't stack forced rows back to back - breathing room in between

@export_category("Stars")
@export var star_chance: float = 0.55            # chance a given row also spawns a collectible star
@export var star_points: int = 15                # points awarded per star, on top of distance score

var _player: CharacterBody3D
var _next_spawn_z: float = -20.0  # start spawning a bit ahead of the player's starting position
var _active_obstacles: Array = []
var _active_stars: Array = []
var _star_mesh: ArrayMesh
var _star_material: StandardMaterial3D
var _star_time: float = 0.0
var _rng := RandomNumberGenerator.new()
var _rows_since_forced: int = 999

var _distance_score: float = 0.0
var _star_score: int = 0
var _stars_collected: int = 0
var _game_over: bool = false

var _score_label: Label
var _game_over_label: Label


func _ready() -> void:
	_rng.randomize()
	if player_path != NodePath():
		_player = get_node(player_path)
	else:
		push_error("Ukiyo TrackManager: Player Path is not set in the Inspector.")

	_build_ui()
	_build_star_assets()


func _build_star_assets() -> void:
	_star_mesh = _make_star_mesh(0.35, 0.15, 5, 0.12)
	_star_material = StandardMaterial3D.new()
	_star_material.albedo_color = Color(1.0, 0.85, 0.25)
	_star_material.emission_enabled = true
	_star_material.emission = Color(1.0, 0.8, 0.2)
	_star_material.emission_energy_multiplier = 1.6


func _build_ui() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)

	_score_label = Label.new()
	_score_label.position = Vector2(20, 20)
	_score_label.add_theme_font_size_override("font_size", 28)
	canvas.add_child(_score_label)

	_game_over_label = Label.new()
	_game_over_label.position = Vector2(20, 60)
	_game_over_label.add_theme_font_size_override("font_size", 24)
	_game_over_label.visible = false
	canvas.add_child(_game_over_label)


func _process(delta: float) -> void:
	if _player == null:
		return

	_star_time += delta
	_animate_stars(delta)

	if not _game_over:
		# Score = distance traveled + bonus points from collected stars.
		_distance_score = max(_distance_score, -_player.position.z)
		_score_label.text = "Score: %d   \u2b50 x%d" % [int(_distance_score) + _star_score, _stars_collected]

	if Input.is_key_pressed(KEY_R) and _game_over:
		get_tree().reload_current_scene()


func _physics_process(_delta: float) -> void:
	if _player == null or _game_over:
		return

	_spawn_ahead_of_player()
	_despawn_behind_player()


func _spawn_ahead_of_player() -> void:
	while _next_spawn_z > _player.position.z - spawn_ahead_distance:
		_spawn_obstacle_row(_next_spawn_z)
		_next_spawn_z -= segment_spacing


func _despawn_behind_player() -> void:
	for i in range(_active_obstacles.size() - 1, -1, -1):
		var obstacle = _active_obstacles[i]
		if not is_instance_valid(obstacle):
			_active_obstacles.remove_at(i)
			continue
		if obstacle.position.z > _player.position.z + despawn_behind_distance:
			obstacle.queue_free()
			_active_obstacles.remove_at(i)

	for i in range(_active_stars.size() - 1, -1, -1):
		var star = _active_stars[i]
		if not is_instance_valid(star):
			_active_stars.remove_at(i)
			continue
		if star.position.z > _player.position.z + despawn_behind_distance:
			star.queue_free()
			_active_stars.remove_at(i)


func _spawn_obstacle_row(z: float) -> void:
	_rows_since_forced += 1

	if forced_row_chance > 0.0 and _rows_since_forced > min_rows_between_forced and _rng.randf() < forced_row_chance:
		_spawn_forced_row(z)
		return

	var lanes = [-1, 0, 1]
	lanes.shuffle()

	# Guarantee at least one lane stays clear - never block all 3.
	var safe_lane = lanes[0]

	for lane in [-1, 0, 1]:
		if lane == safe_lane:
			continue
		if _rng.randf() > obstacle_chance:
			continue

		var obstacle_type = "jump" if _rng.randf() < 0.5 else "slide"
		var x = lane * lane_width
		_create_obstacle(obstacle_type, x, z)

	# A star in the always-clear lane, at easy standing height - a
	# steady trickle of "free" points for just staying in the safe lane.
	if _rng.randf() < star_chance:
		_spawn_star(safe_lane * lane_width, 1.1, z)


func _spawn_forced_row(z: float) -> void:
	# Same obstacle type in EVERY lane - dodging left/right can't save
	# you here, only actually jumping (or actually crouching) can.
	_rows_since_forced = 0
	var obstacle_type = "jump" if _rng.randf() < 0.5 else "slide"
	for lane in [-1, 0, 1]:
		var x = lane * lane_width
		_create_obstacle(obstacle_type, x, z, true)

	# Reward the correct action directly: for a forced-jump row the star
	# sits up near the jump's apex (only reachable by actually jumping);
	# for a forced-slide row it sits low, right in the path you take
	# while sliding under the bar - so successfully clearing the row
	# also nets you the star, Temple-Run style.
	var star_y = 1.9 if obstacle_type == "jump" else 0.35
	if _rng.randf() < star_chance:
		_spawn_star(0.0, star_y, z)


func _create_obstacle(type: String, x: float, z: float, forced: bool = false) -> void:
	var area := Area3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	var mesh_instance := MeshInstance3D.new()
	var box_mesh := BoxMesh.new()

	var y: float
	var color: Color
	var visual_size: Vector3

	if type == "jump":
		visual_size = Vector3(1.4, 1.0, 1.0)
		y = 0.5
		color = Color(0.9, 0.3, 0.2)  # red-ish - low obstacle, jump over
	else:  # "slide"
		visual_size = Vector3(1.4, 0.7, 1.0)
		y = 1.5
		color = Color(0.2, 0.5, 0.9)  # blue-ish - high bar, slide under

	# The COLLISION box is intentionally a little smaller than what's
	# drawn (a standard "hitbox forgiveness" trick). Previously the
	# collision box exactly matched the visual mesh, so a jump/crouch
	# that visually cleared the obstacle could still clip it by a few
	# centimeters and count as a hit. Shrinking the hitbox (especially
	# on height/depth, the axes that matter for clearing it) gives the
	# player's jump/slide arc real margin to actually succeed.
	var hitbox_size := Vector3(
		visual_size.x * 0.85,
		visual_size.y * 0.75,
		visual_size.z * 0.75
	)

	box.size = hitbox_size
	box_mesh.size = visual_size
	shape.shape = box
	mesh_instance.mesh = box_mesh

	var material := StandardMaterial3D.new()
	material.albedo_color = color
	if forced:
		# Visual tell so the player learns to recognize "this whole row
		# is the same obstacle, dodging won't help" at a glance.
		material.emission_enabled = true
		material.emission = color
		material.emission_energy_multiplier = 1.4
	mesh_instance.material_override = material

	area.add_child(shape)
	area.add_child(mesh_instance)
	area.position = Vector3(x, y, z)
	area.set_meta("obstacle_type", type)

	area.body_entered.connect(_on_obstacle_body_entered.bind(area))

	add_child(area)
	_active_obstacles.append(area)


func _on_obstacle_body_entered(body: Node3D, obstacle: Area3D) -> void:
	if body != _player:
		return

	if _player.has_method("get") and _player.is_boosting:
		# Shield active - obstacle is absorbed, no penalty
		print("Ukiyo: obstacle absorbed by boost/shield")
	else:
		_trigger_game_over()

	if is_instance_valid(obstacle):
		obstacle.queue_free()
		_active_obstacles.erase(obstacle)


func _trigger_game_over() -> void:
	if _game_over:
		return
	_game_over = true
	# NOTE: we deliberately do NOT call _player.set_physics_process(false)
	# here anymore - the Player script needs to keep running so it can
	# keep reading UDP packets and catch the 👍 "restart" gesture. Instead
	# we just tell it the run is over (is_game_over) and it freezes its
	# own movement while still listening for that one gesture.
	_player.is_game_over = true
	_player.velocity = Vector3.ZERO

	var total: int = int(_distance_score) + _star_score
	_game_over_label.text = (
		"GAME OVER - Score: %d  (Distance %d + \u2b50 %d x %d)\nPress R or show \ud83d\udc4d to restart"
		% [total, int(_distance_score), _stars_collected, star_points]
	)
	_game_over_label.visible = true
	print("Ukiyo: game over, final score ", total, " (", _stars_collected, " stars)")


# ---------------------------------------------------------------------
# Collectible stars - a procedural 5-point star prism (no external
# model needed), spinning and bobbing in place. Picked up on touch,
# same Area3D + body_entered pattern as obstacles, just rewarding
# instead of punishing.
# ---------------------------------------------------------------------

func _spawn_star(x: float, y: float, z: float) -> void:
	var area := Area3D.new()
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.6   # generous pickup radius, coin-collecting should feel forgiving
	shape.shape = sphere
	area.add_child(shape)

	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = _star_mesh
	mesh_instance.material_override = _star_material
	mesh_instance.rotation_degrees.x = 90.0  # face the star flat-on toward the player
	area.add_child(mesh_instance)
	area.set_meta("mesh", mesh_instance)
	area.set_meta("base_y", y)

	area.position = Vector3(x, y, z)
	area.body_entered.connect(_on_star_body_entered.bind(area))

	add_child(area)
	_active_stars.append(area)


func _animate_stars(delta: float) -> void:
	for star in _active_stars:
		if not is_instance_valid(star):
			continue
		var mesh_instance: MeshInstance3D = star.get_meta("mesh")
		mesh_instance.rotation.y += delta * 2.6
		var base_y: float = star.get_meta("base_y")
		star.position.y = base_y + sin(_star_time * 3.0 + star.position.x) * 0.12


func _on_star_body_entered(body: Node3D, star: Area3D) -> void:
	if body != _player:
		return

	_stars_collected += 1
	_star_score += star_points

	if is_instance_valid(star):
		star.queue_free()
		_active_stars.erase(star)


func _make_star_mesh(outer_radius: float, inner_radius: float, points: int, thickness: float) -> ArrayMesh:
	# Builds a flat 5-point star, extruded slightly for thickness, as an
	# ArrayMesh via SurfaceTool - so the "coin" is an actual star shape
	# with no external art asset required.
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)

	var ring: Array[Vector2] = []
	for i in range(points * 2):
		var angle: float = i * PI / points - PI / 2.0
		var radius: float = outer_radius if i % 2 == 0 else inner_radius
		ring.append(Vector2(cos(angle) * radius, sin(angle) * radius))

	var half_thick := thickness * 0.5

	# Front face (fan from center)
	for i in range(ring.size()):
		var a: Vector2 = ring[i]
		var b: Vector2 = ring[(i + 1) % ring.size()]
		surface.set_normal(Vector3(0, 0, 1))
		surface.add_vertex(Vector3(0, 0, half_thick))
		surface.add_vertex(Vector3(a.x, a.y, half_thick))
		surface.add_vertex(Vector3(b.x, b.y, half_thick))

	# Back face (fan from center, reversed winding)
	for i in range(ring.size()):
		var a: Vector2 = ring[i]
		var b: Vector2 = ring[(i + 1) % ring.size()]
		surface.set_normal(Vector3(0, 0, -1))
		surface.add_vertex(Vector3(0, 0, -half_thick))
		surface.add_vertex(Vector3(b.x, b.y, -half_thick))
		surface.add_vertex(Vector3(a.x, a.y, -half_thick))

	# Side walls connecting the front and back rims
	for i in range(ring.size()):
		var a: Vector2 = ring[i]
		var b: Vector2 = ring[(i + 1) % ring.size()]
		var normal := Vector3(a.x, a.y, 0).normalized()
		surface.set_normal(normal)
		surface.add_vertex(Vector3(a.x, a.y, half_thick))
		surface.add_vertex(Vector3(a.x, a.y, -half_thick))
		surface.add_vertex(Vector3(b.x, b.y, half_thick))

		surface.add_vertex(Vector3(b.x, b.y, half_thick))
		surface.add_vertex(Vector3(a.x, a.y, -half_thick))
		surface.add_vertex(Vector3(b.x, b.y, -half_thick))

	return surface.commit()
