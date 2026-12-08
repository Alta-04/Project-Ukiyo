extends Node3D

# Ukiyo Runner - Day/Night Cycle
#
# Drives a full sunrise -> day -> sunset -> night -> sunrise loop every
# `cycle_duration` seconds (default 60s = 1 minute), including:
#   - The existing DirectionalLight3D "sun" sweeping across the sky
#   - A second DirectionalLight3D "moon" that takes over at night
#   - Sky/ground/ambient colors fading between day and night palettes
#   - A procedural star field that fades in at night
#   - A small flock of birds that flap and circle overhead during the day
#
# SETUP:
#   1. Add an empty Node3D to your scene, rename it "DayNightCycle".
#   2. Attach this script to it.
#   3. In the Inspector, set:
#        Sun Path              -> ../DirectionalLight3D
#        World Environment Path -> ../WorldEnvironment
#        Player Path           -> ../Player   (birds fly relative to the player)
#        Camera Path           -> ../Player/CameraRig/Camera3D  (stars follow camera)

@export var sun_path: NodePath
@export var world_environment_path: NodePath
@export var player_path: NodePath
@export var camera_path: NodePath

@export_category("Cycle")
@export var cycle_duration: float = 60.0   # seconds for one full day/night loop
@export var start_time_fraction: float = 0.25  # 0=dawn, 0.25=noon, 0.5=dusk, 0.75=midnight

@export_category("Birds")
@export var bird_count: int = 5

const DAY_SKY_TOP := Color(0.45, 0.55, 0.78)
const DAY_SKY_HORIZON := Color(0.92, 0.72, 0.52)
const DAY_GROUND_HORIZON := Color(0.62, 0.52, 0.38)
const DAY_GROUND_BOTTOM := Color(0.28, 0.22, 0.16)
const DAY_AMBIENT := Color(0.92, 0.82, 0.68)

const NIGHT_SKY_TOP := Color(0.16, 0.17, 0.30)
const NIGHT_SKY_HORIZON := Color(0.32, 0.26, 0.36)
const NIGHT_GROUND_HORIZON := Color(0.24, 0.21, 0.26)
const NIGHT_GROUND_BOTTOM := Color(0.12, 0.11, 0.14)
const NIGHT_AMBIENT := Color(0.78, 0.78, 0.92)

var _sun: DirectionalLight3D
var _moon: DirectionalLight3D
var _headlight: SpotLight3D
var _world_environment: WorldEnvironment
var _sky_material: ProceduralSkyMaterial
var _star_dome: MeshInstance3D
var _star_material: ShaderMaterial
var _player: Node3D
var _birds: Array = []

var _elapsed: float = 0.0


func _ready() -> void:
	if sun_path != NodePath():
		_sun = get_node(sun_path)
	if world_environment_path != NodePath():
		_world_environment = get_node(world_environment_path)
	if player_path != NodePath():
		_player = get_node(player_path)

	if _sun == null or _world_environment == null:
		push_error("DayNightCycle: assign Sun Path and World Environment Path in the Inspector.")
		set_process(false)
		return

	_sky_material = _world_environment.environment.sky.sky_material as ProceduralSkyMaterial
	_sun.shadow_enabled = true
	_sun.light_color = Color(1.0, 0.95, 0.85)

	_create_moon()
	_create_star_dome()
	_create_birds()
	_create_player_headlight()

	_elapsed = cycle_duration * start_time_fraction
	_update_cycle(0.0)


func _process(delta: float) -> void:
	_elapsed = fmod(_elapsed + delta, cycle_duration)
	_update_cycle(delta)


func _update_cycle(bird_delta: float) -> void:
	var t := _elapsed / cycle_duration  # 0..1 across the whole day
	var angle := t * TAU               # full circle

	# Sun sweeps a full circle; "up" (bright) around t=0.25, "down" (dark) around t=0.75.
	_sun.rotation.x = angle - (PI * 0.5)
	_sun.rotation.y = deg_to_rad(-25.0)

	var day_factor: float = clampf(sin(angle), 0.0, 1.0)     # 1 at noon, 0 at night
	var night_factor: float = clampf(-sin(angle), 0.0, 1.0)  # 1 at midnight, 0 at day
	# Soft glow band right at sunrise/sunset for warm colors.
	var horizon_factor: float = 1.0 - clampf(absf(sin(angle)) / 0.35, 0.0, 1.0)

	_sun.light_energy = day_factor * 1.3
	_sun.visible = day_factor > 0.01

	_moon.rotation.x = _sun.rotation.x + PI
	_moon.rotation.y = deg_to_rad(20.0)
	_moon.light_energy = lerpf(1.7, 2.2, night_factor)  # brighter than a realistic moon - keeps the road visible
	_moon.visible = night_factor > 0.01

	if _headlight != null:
		_headlight.light_energy = night_factor * 2.6

	if _sky_material != null:
		_sky_material.sky_top_color = NIGHT_SKY_TOP.lerp(DAY_SKY_TOP, day_factor)
		_sky_material.sky_horizon_color = NIGHT_SKY_HORIZON.lerp(DAY_SKY_HORIZON, day_factor).lerp(Color(0.95, 0.65, 0.45), horizon_factor * 0.6)
		_sky_material.ground_horizon_color = NIGHT_GROUND_HORIZON.lerp(DAY_GROUND_HORIZON, day_factor)
		_sky_material.ground_bottom_color = NIGHT_GROUND_BOTTOM.lerp(DAY_GROUND_BOTTOM, day_factor)

	_world_environment.environment.ambient_light_color = NIGHT_AMBIENT.lerp(DAY_AMBIENT, day_factor)
	# Night is deliberately kept nearly as bright as day (rather than
	# realistically dark) so the road stays readable - a runner needs to
	# actually see obstacles coming, atmosphere is secondary to that.
	_world_environment.environment.ambient_light_energy = lerpf(1.35, 1.15, day_factor)
	_world_environment.environment.background_color = NIGHT_SKY_TOP.lerp(DAY_SKY_TOP, day_factor)

	if _star_material != null:
		_star_material.set_shader_parameter("night_factor", night_factor)

	_update_street_lights(night_factor)
	_update_birds(bird_delta, day_factor)


func _create_player_headlight() -> void:
	if _player == null:
		return
	_headlight = SpotLight3D.new()
	_headlight.position = Vector3(0, 3.0, -1.0)
	_headlight.rotation_degrees = Vector3(-15, 0, 0)  # tilt down slightly, points along parent's forward (-Z)
	_headlight.spot_range = 34.0
	_headlight.spot_angle = 52.0
	_headlight.light_color = Color(1.0, 0.97, 0.9)
	_headlight.light_energy = 0.0  # turned up at night in _update_cycle
	_player.add_child(_headlight)


func _create_moon() -> void:
	_moon = DirectionalLight3D.new()
	# Deferred: the scene tree can still be mid-setup here (Main is
	# still adding its own children when DayNightCycle's _ready() runs),
	# so an immediate add_child() on a sibling's parent can fail with
	# "Parent node is busy setting up children." Deferring it runs the
	# add_child once the current setup pass finishes.
	_sun.get_parent().call_deferred("add_child", _moon)
	_moon.light_color = Color(0.75, 0.8, 1.0)
	_moon.shadow_enabled = false
	_moon.light_energy = 0.0


func _create_star_dome() -> void:
	var target_parent: Node3D = _player
	if camera_path != NodePath():
		var cam := get_node(camera_path)
		if cam != null:
			target_parent = cam
	if target_parent == null:
		target_parent = self

	_star_dome = MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 300.0
	sphere.height = 600.0
	sphere.radial_segments = 24
	sphere.rings = 16
	sphere.flip_faces = true
	_star_dome.mesh = sphere
	_star_dome.extra_cull_margin = 16.0
	target_parent.add_child(_star_dome)

	var shader := Shader.new()
	shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled;

uniform float night_factor : hint_range(0.0, 1.0) = 0.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

void fragment() {
	vec2 uv = UV * 260.0;
	vec2 id = floor(uv);
	float h = hash(id);
	float star = step(0.9935, h);
	float twinkle = 0.5 + 0.5 * sin(TIME * 3.0 + h * 60.0);
	ALBEDO = vec3(1.0, 0.98, 0.9) * twinkle;
	ALPHA = star * night_factor;
}
"""
	_star_material = ShaderMaterial.new()
	_star_material.shader = shader
	_star_material.set_shader_parameter("night_factor", 0.0)
	_star_dome.material_override = _star_material


func _create_birds() -> void:
	if _player == null:
		return

	for i in range(bird_count):
		var bird := Node3D.new()
		bird.name = "Bird_%d" % i
		_player.add_child(bird)

		var body := MeshInstance3D.new()
		var body_mesh := BoxMesh.new()
		body_mesh.size = Vector3(0.12, 0.08, 0.35)
		body.mesh = body_mesh
		var body_material := StandardMaterial3D.new()
		body_material.albedo_color = Color(0.15, 0.15, 0.18)
		body.material_override = body_material
		bird.add_child(body)

		var wings := Node3D.new()
		wings.name = "Wings"
		body.add_child(wings)

		for side in [-1.0, 1.0]:
			var wing := MeshInstance3D.new()
			var wing_mesh := BoxMesh.new()
			wing_mesh.size = Vector3(0.5, 0.02, 0.16)
			wing.mesh = wing_mesh
			wing.material_override = body_material
			wing.position = Vector3(side * 0.28, 0, 0)
			wing.set_meta("side", side)
			wings.add_child(wing)

		bird.set_meta("radius", 6.0 + randf() * 5.0)
		bird.set_meta("height", 9.0 + randf() * 4.0)
		bird.set_meta("speed", 0.3 + randf() * 0.25)
		bird.set_meta("phase", randf() * TAU)
		bird.set_meta("forward_offset", -20.0 - randf() * 25.0)
		bird.set_meta("wings", wings)

		_birds.append(bird)


func _update_street_lights(night_factor: float) -> void:
	# Lamps are spawned dynamically by ukiyo_environment.gd as new track
	# segments generate, so we look them up by group each frame rather
	# than caching a fixed list.
	var glow: float = clampf((night_factor - 0.15) / 0.85, 0.0, 1.0)  # turn on a bit after dusk starts
	for light in get_tree().get_nodes_in_group("ukiyo_street_lights"):
		light.light_energy = glow * 2.2
		var bulb_material: StandardMaterial3D = light.get_meta("bulb_material", null)
		if bulb_material != null:
			bulb_material.emission_energy_multiplier = glow * 3.0


func _update_birds(_delta: float, day_factor: float) -> void:
	for bird in _birds:
		var radius: float = bird.get_meta("radius")
		var height: float = bird.get_meta("height")
		var speed: float = bird.get_meta("speed")
		var phase: float = bird.get_meta("phase")
		var forward_offset: float = bird.get_meta("forward_offset")

		var angle: float = _elapsed * speed + phase
		bird.position = Vector3(
			sin(angle) * radius,
			height + sin(angle * 2.0) * 0.6,
			forward_offset + cos(angle) * radius
		)
		bird.look_at(bird.global_position + Vector3(cos(angle), 0, -sin(angle)), Vector3.UP)

		var wings: Node3D = bird.get_meta("wings")
		var flap := sin(_elapsed * 14.0 + phase) * 0.9
		for wing in wings.get_children():
			var side: float = wing.get_meta("side")
			wing.rotation.z = flap * side

		bird.visible = day_factor > 0.12
