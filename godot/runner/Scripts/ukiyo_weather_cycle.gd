extends Node3D

# Ukiyo Runner - Weather Cycle
#
# Randomly picks a new weather state every `state_duration` seconds
# (default 60s = 1 minute) from: Clear, Overcast, Rain, Storm (with
# lightning), Snow, Fog, Sandstorm, Meteor Shower, Tsunami (surging
# waves + heavy spray), and Sandslide (tumbling debris) - so the scene
# keeps feeling fresh and unpredictable on longer runs, rather than
# looping through the same fixed order every time. Each change fades in
# smoothly over a few seconds rather than snapping, and drives:
#   - Fog density/color (on top of whatever DayNightCycle is doing to
#     sky colors - this script only touches fog + exposure, so the two
#     scripts don't fight over the same properties)
#   - A screen-wide brightness/desaturation dip for stormy/foggy weather
#   - Rain, snow, and blowing-sand particle layers that follow the camera
#   - Streaking meteors falling across the sky during a Meteor Shower,
#     with occasional bright bursts
#   - Random lightning flashes + a brief light-source flash during storms
#   - A subtle camera sway during rain/storms/sandstorms for a "wind" feel
#
# SETUP:
#   1. Add an empty Node3D to your scene, rename it "WeatherCycle".
#   2. Attach this script to it.
#   3. In the Inspector, set:
#        World Environment Path -> ../WorldEnvironment
#        Camera Path            -> ../Player/CameraRig/Camera3D
#        Camera Rig Path        -> ../Player/CameraRig   (for wind sway)

@export var world_environment_path: NodePath
@export var camera_path: NodePath
@export var camera_rig_path: NodePath

@export_category("Timing")
@export var state_duration: float = 60.0   # seconds per weather state (1 minute)
@export var transition_time: float = 4.0   # seconds to fade into the new weather

const STATES := ["Clear", "Overcast", "Rain", "Storm", "Snow", "Fog", "Sandstorm", "MeteorShower", "Tsunami", "Sandslide"]

# Per-state target settings. fog_density/fog_color layer on top of
# DayNightCycle's sky colors; brightness dims the whole scene a touch
# for moodier weather; rain/snow/sand/meteor/tsunami/sandslide are 0..1
# particle intensities for their respective layers.
const WEATHER_SETTINGS := {
	"Clear":        {"fog_density": 0.006, "fog_color": Color(0.55, 0.62, 0.60), "brightness": 1.0,  "rain": 0.0, "snow": 0.0, "sand": 0.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.0},
	"Overcast":     {"fog_density": 0.014, "fog_color": Color(0.50, 0.52, 0.55), "brightness": 0.85, "rain": 0.0, "snow": 0.0, "sand": 0.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.15},
	"Rain":         {"fog_density": 0.022, "fog_color": Color(0.40, 0.44, 0.48), "brightness": 0.72, "rain": 1.0, "snow": 0.0, "sand": 0.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.4},
	"Storm":        {"fog_density": 0.032, "fog_color": Color(0.28, 0.30, 0.34), "brightness": 0.55, "rain": 1.0, "snow": 0.0, "sand": 0.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.85},
	"Snow":         {"fog_density": 0.018, "fog_color": Color(0.75, 0.78, 0.82), "brightness": 0.88, "rain": 0.0, "snow": 1.0, "sand": 0.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.25},
	"Fog":          {"fog_density": 0.055, "fog_color": Color(0.62, 0.64, 0.65), "brightness": 0.78, "rain": 0.0, "snow": 0.0, "sand": 0.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.05},
	"Sandstorm":    {"fog_density": 0.038, "fog_color": Color(0.62, 0.45, 0.25), "brightness": 0.68, "rain": 0.0, "snow": 0.0, "sand": 1.0, "meteor": 0.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.9},
	"MeteorShower": {"fog_density": 0.010, "fog_color": Color(0.20, 0.18, 0.30), "brightness": 0.80, "rain": 0.0, "snow": 0.0, "sand": 0.0, "meteor": 1.0, "tsunami": 0.0, "sandslide": 0.0, "wind": 0.1},
	"Tsunami":      {"fog_density": 0.045, "fog_color": Color(0.16, 0.28, 0.32), "brightness": 0.50, "rain": 0.7, "snow": 0.0, "sand": 0.0, "meteor": 0.0, "tsunami": 1.0, "sandslide": 0.0, "wind": 0.95},
	"Sandslide":    {"fog_density": 0.042, "fog_color": Color(0.55, 0.38, 0.22), "brightness": 0.60, "rain": 0.0, "snow": 0.0, "sand": 0.6, "meteor": 0.0, "tsunami": 0.0, "sandslide": 1.0, "wind": 0.7},
}

var _world_environment: WorldEnvironment
var _camera_rig: Node3D

var _state_index: int = 0
var _elapsed: float = 0.0

var _from := WEATHER_SETTINGS["Clear"].duplicate()
var _to := WEATHER_SETTINGS["Clear"].duplicate()
var _transition_t: float = 1.0
var _current := WEATHER_SETTINGS["Clear"].duplicate()

var _rng := RandomNumberGenerator.new()

var _rain_particles: GPUParticles3D
var _snow_particles: GPUParticles3D
var _sand_particles: GPUParticles3D
var _meteor_particles: GPUParticles3D
var _debris_particles: GPUParticles3D
var _rain_material: StandardMaterial3D
var _snow_material: StandardMaterial3D
var _sand_material: StandardMaterial3D
var _meteor_material: StandardMaterial3D
var _debris_material: StandardMaterial3D

var _lightning_light: OmniLight3D
var _flash_screen: ColorRect
var _next_lightning_time: float = 0.0
var _next_meteor_burst_time: float = 0.0
var _next_wave_time: float = 0.0

var _wind_time: float = 0.0
var _shake_time: float = 0.0
var _camera_rig_base_position: Vector3 = Vector3.ZERO


func _ready() -> void:
	if world_environment_path != NodePath():
		_world_environment = get_node(world_environment_path)
	if camera_rig_path != NodePath():
		_camera_rig = get_node(camera_rig_path)

	if _world_environment == null:
		push_error("WeatherCycle: assign World Environment Path in the Inspector.")
		set_process(false)
		return

	_rng.randomize()

	_world_environment.environment.fog_enabled = true
	_world_environment.environment.adjustment_enabled = true
	if _world_environment.environment.adjustment_saturation == 0.0:
		_world_environment.environment.adjustment_saturation = 1.0
	if _world_environment.environment.adjustment_contrast == 0.0:
		_world_environment.environment.adjustment_contrast = 1.0

	_create_precipitation()
	_create_flash_effects()
	_schedule_next_lightning()
	_schedule_next_meteor_burst()
	_schedule_next_wave()

	if _camera_rig != null:
		_camera_rig_base_position = _camera_rig.position

	_state_index = STATES.find("Clear")
	_current = WEATHER_SETTINGS[STATES[_state_index]].duplicate()
	_from = _current.duplicate()
	_to = _current.duplicate()
	_transition_t = 1.0
	_apply_settings(_current)
	print("Ukiyo Weather: starting with ", STATES[_state_index])


func _process(delta: float) -> void:
	if _world_environment == null:
		return

	_elapsed += delta
	if _elapsed >= state_duration:
		_elapsed = 0.0
		_advance_state()

	if _transition_t < 1.0:
		_transition_t = min(_transition_t + delta / transition_time, 1.0)
		for key in _to.keys():
			if key == "fog_color":
				_current[key] = _from[key].lerp(_to[key], _transition_t)
			else:
				_current[key] = lerpf(_from[key], _to[key], _transition_t)
		_apply_settings(_current)

	_update_wind(delta)
	_update_lightning(delta)
	_update_meteor_shower(delta)
	_update_tsunami(delta)


func _advance_state() -> void:
	# Pick a random weather that ISN'T the one we're already in, so it
	# always feels like a genuine change rather than occasionally
	# re-rolling the same state back-to-back.
	var current_name: String = STATES[_state_index]
	var next_name: String = current_name
	while next_name == current_name:
		_state_index = _rng.randi_range(0, STATES.size() - 1)
		next_name = STATES[_state_index]

	_from = _current.duplicate()
	_to = WEATHER_SETTINGS[next_name].duplicate()
	_transition_t = 0.0
	print("Ukiyo Weather: changing to ", next_name)


func _apply_settings(settings: Dictionary) -> void:
	var env := _world_environment.environment
	env.fog_density = settings["fog_density"]
	env.fog_light_color = settings["fog_color"]
	env.adjustment_brightness = settings["brightness"]
	env.adjustment_saturation = lerpf(0.75, 1.0, settings["brightness"])

	# Tsunami leans on the rain layer for driving spray, sandslide leans
	# on the sand layer for airborne dust - each on top of its own
	# dedicated effect (wave flashes / tumbling debris).
	var rain_amount: float = maxf(settings["rain"], settings["tsunami"] * 0.85)
	var sand_amount: float = maxf(settings["sand"], settings["sandslide"] * 0.8)

	if _rain_material:
		_rain_material.albedo_color.a = rain_amount
	if _snow_material:
		_snow_material.albedo_color.a = settings["snow"]
	if _sand_material:
		_sand_material.albedo_color.a = sand_amount * 0.85
	if _meteor_material:
		_meteor_material.albedo_color.a = settings["meteor"]
	if _debris_material:
		_debris_material.albedo_color.a = settings["sandslide"]

	if _rain_particles:
		_rain_particles.emitting = rain_amount > 0.02
	if _snow_particles:
		_snow_particles.emitting = settings["snow"] > 0.02
	if _sand_particles:
		_sand_particles.emitting = sand_amount > 0.02
	if _meteor_particles:
		_meteor_particles.emitting = settings["meteor"] > 0.02
	if _debris_particles:
		_debris_particles.emitting = settings["sandslide"] > 0.02


# ---------------------------------------------------------------------
# Rain / snow / sand / meteors - GPU particle layers that follow the
# camera so they always surround the player no matter how far the run
# goes.
# ---------------------------------------------------------------------

func _create_precipitation() -> void:
	var parent: Node3D = self
	if camera_rig_path != NodePath():
		parent = get_node(camera_rig_path)

	# --- Rain: fast, near-vertical streaks ---
	_rain_material = _make_unshaded_material(Color(0.7, 0.8, 0.9, 0.0))
	_rain_particles = GPUParticles3D.new()
	_rain_particles.name = "RainParticles"
	parent.add_child(_rain_particles)
	_rain_particles.amount = 260
	_rain_particles.lifetime = 1.1
	_rain_particles.emitting = false
	var rain_mesh := QuadMesh.new()
	rain_mesh.size = Vector2(0.02, 0.35)
	rain_mesh.material = _rain_material
	_rain_particles.draw_pass_1 = rain_mesh
	var rain_process := ParticleProcessMaterial.new()
	rain_process.direction = Vector3(0, -1, 0)
	rain_process.spread = 4.0
	rain_process.initial_velocity_min = 13.0
	rain_process.initial_velocity_max = 16.0
	rain_process.gravity = Vector3(0, -1.0, 0)
	rain_process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	rain_process.emission_box_extents = Vector3(9.0, 0.3, 9.0)
	_rain_particles.process_material = rain_process
	_rain_particles.position = Vector3(0, 8.0, -4.0)

	# --- Snow: slow, drifting flakes ---
	_snow_material = _make_unshaded_material(Color(1.0, 1.0, 1.0, 0.0))
	_snow_particles = GPUParticles3D.new()
	_snow_particles.name = "SnowParticles"
	parent.add_child(_snow_particles)
	_snow_particles.amount = 180
	_snow_particles.lifetime = 3.5
	_snow_particles.emitting = false
	var snow_mesh := QuadMesh.new()
	snow_mesh.size = Vector2(0.06, 0.06)
	snow_mesh.material = _snow_material
	_snow_particles.draw_pass_1 = snow_mesh
	var snow_process := ParticleProcessMaterial.new()
	snow_process.direction = Vector3(0, -1, 0)
	snow_process.spread = 25.0
	snow_process.initial_velocity_min = 1.0
	snow_process.initial_velocity_max = 2.0
	snow_process.gravity = Vector3(0, -0.5, 0)
	snow_process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	snow_process.emission_box_extents = Vector3(9.0, 0.3, 9.0)
	_snow_particles.process_material = snow_process
	_snow_particles.position = Vector3(0, 8.0, -4.0)

	# --- Sandstorm: dense, fast, mostly-horizontal grit ---
	_sand_material = _make_unshaded_material(Color(0.75, 0.55, 0.3, 0.0))
	_sand_particles = GPUParticles3D.new()
	_sand_particles.name = "SandParticles"
	parent.add_child(_sand_particles)
	_sand_particles.amount = 320
	_sand_particles.lifetime = 1.6
	_sand_particles.emitting = false
	var sand_mesh := QuadMesh.new()
	sand_mesh.size = Vector2(0.05, 0.05)
	sand_mesh.material = _sand_material
	_sand_particles.draw_pass_1 = sand_mesh
	var sand_process := ParticleProcessMaterial.new()
	sand_process.direction = Vector3(1, -0.1, 0.3)
	sand_process.spread = 18.0
	sand_process.initial_velocity_min = 9.0
	sand_process.initial_velocity_max = 15.0
	sand_process.gravity = Vector3(0, -0.15, 0)
	sand_process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	sand_process.emission_box_extents = Vector3(6.0, 4.0, 9.0)
	_sand_particles.process_material = sand_process
	_sand_particles.position = Vector3(-4.0, 3.5, -4.0)

	# --- Meteor shower: bright streaks falling diagonally across the
	# sky, stretched along their velocity so they read as trails. ---
	_meteor_material = _make_unshaded_material(Color(1.0, 0.85, 0.55, 0.0))
	_meteor_material.emission_enabled = true
	_meteor_material.emission = Color(1.0, 0.7, 0.35)
	_meteor_material.emission_energy_multiplier = 2.5
	_meteor_particles = GPUParticles3D.new()
	_meteor_particles.name = "MeteorParticles"
	parent.add_child(_meteor_particles)
	_meteor_particles.amount = 40
	_meteor_particles.lifetime = 1.4
	_meteor_particles.emitting = false
	var meteor_mesh := QuadMesh.new()
	meteor_mesh.size = Vector2(0.05, 1.6)   # long thin streak, stretched along its own Y
	meteor_mesh.material = _meteor_material
	_meteor_particles.draw_pass_1 = meteor_mesh
	var meteor_process := ParticleProcessMaterial.new()
	meteor_process.direction = Vector3(-0.5, -1.0, 0.25)
	meteor_process.spread = 6.0
	meteor_process.initial_velocity_min = 30.0
	meteor_process.initial_velocity_max = 45.0
	meteor_process.gravity = Vector3.ZERO
	meteor_process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	meteor_process.emission_box_extents = Vector3(20.0, 2.0, 20.0)
	meteor_process.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_ALIGN_Y_TO_VELOCITY, true)
	_meteor_particles.process_material = meteor_process
	_meteor_particles.position = Vector3(6.0, 26.0, -10.0)

	# --- Sandslide: chunky tumbling debris (rocks/rubble) cascading
	# down from the slope beside the road, distinct from the finer
	# blowing sand of a Sandstorm. ---
	_debris_material = _make_unshaded_material(Color(0.42, 0.32, 0.2, 0.0))
	_debris_particles = GPUParticles3D.new()
	_debris_particles.name = "DebrisParticles"
	parent.add_child(_debris_particles)
	_debris_particles.amount = 90
	_debris_particles.lifetime = 1.8
	_debris_particles.emitting = false
	var debris_mesh := BoxMesh.new()
	debris_mesh.size = Vector3(0.12, 0.12, 0.12)
	debris_mesh.material = _debris_material
	_debris_particles.draw_pass_1 = debris_mesh
	var debris_process := ParticleProcessMaterial.new()
	debris_process.direction = Vector3(0.3, -1.0, 0.1)
	debris_process.spread = 20.0
	debris_process.initial_velocity_min = 5.0
	debris_process.initial_velocity_max = 10.0
	debris_process.gravity = Vector3(0, -14.0, 0)
	debris_process.angular_velocity_min = -360.0
	debris_process.angular_velocity_max = 360.0
	debris_process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	debris_process.emission_box_extents = Vector3(7.0, 1.0, 9.0)
	_debris_particles.process_material = debris_process
	_debris_particles.position = Vector3(-5.0, 6.0, -3.0)


func _make_unshaded_material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	return material


# ---------------------------------------------------------------------
# Storm wind / sandstorm gusts - a light camera sway, purely cosmetic
# (doesn't affect lanes/collision), so blustery weather feels a bit
# rougher without hurting playability.
# ---------------------------------------------------------------------

func _update_wind(delta: float) -> void:
	if _camera_rig == null:
		return
	var wind: float = _current.get("wind", 0.0)
	_wind_time += delta * (1.5 + wind * 2.0)
	var sway := sin(_wind_time) * wind * 0.9
	_camera_rig.rotation_degrees.z = sway

	# Extra jittery shake for the two "ground is literally moving" events
	# - a tsunami surge or a sandslide - on top of the gentler wind sway.
	var shake_amount: float = maxf(_current.get("tsunami", 0.0), _current.get("sandslide", 0.0))
	if shake_amount > 0.01:
		_shake_time += delta * 18.0
		var offset := Vector3(
			sin(_shake_time * 1.3) * 0.05,
			cos(_shake_time * 1.7) * 0.04,
			0.0
		) * shake_amount
		_camera_rig.position = _camera_rig_base_position + offset
	else:
		_camera_rig.position = _camera_rig_base_position


# ---------------------------------------------------------------------
# Lightning (Storm) / meteor bursts (MeteorShower) - random bright
# flashes: a light-source pulse plus a brief near-white full-screen
# overlay.
# ---------------------------------------------------------------------

func _create_flash_effects() -> void:
	_lightning_light = OmniLight3D.new()
	_lightning_light.light_color = Color(0.85, 0.9, 1.0)
	_lightning_light.omni_range = 60.0
	_lightning_light.light_energy = 0.0
	_lightning_light.position = Vector3(0, 20.0, -20.0)
	add_child(_lightning_light)

	var canvas := CanvasLayer.new()
	add_child(canvas)
	_flash_screen = ColorRect.new()
	_flash_screen.color = Color(1, 1, 1, 0.0)
	_flash_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash_screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(_flash_screen)


func _schedule_next_lightning() -> void:
	_next_lightning_time = _elapsed + randf_range(4.0, 9.0)


func _schedule_next_meteor_burst() -> void:
	_next_meteor_burst_time = _elapsed + randf_range(5.0, 12.0)


func _schedule_next_wave() -> void:
	_next_wave_time = _elapsed + randf_range(6.0, 11.0)


func _update_lightning(delta: float) -> void:
	var is_storm: bool = STATES[_state_index] == "Storm" and _transition_t >= 1.0
	if is_storm and _elapsed >= _next_lightning_time:
		_flash(Color(0.85, 0.9, 1.0), 6.0, 0.18)
		_next_lightning_time = _elapsed + randf_range(4.0, 9.0)

	_decay_flash(delta)


func _update_meteor_shower(_delta: float) -> void:
	var is_shower: bool = STATES[_state_index] == "MeteorShower" and _transition_t >= 1.0
	if is_shower and _elapsed >= _next_meteor_burst_time:
		_flash(Color(1.0, 0.75, 0.45), 4.0, 0.12)
		_next_meteor_burst_time = _elapsed + randf_range(5.0, 12.0)


func _update_tsunami(_delta: float) -> void:
	# A big surge crashing/receding every several seconds - a darker,
	# cooler flash than lightning, paired with the extra camera shake
	# already applied in _update_wind while Tsunami is active.
	var is_tsunami: bool = STATES[_state_index] == "Tsunami" and _transition_t >= 1.0
	if is_tsunami and _elapsed >= _next_wave_time:
		_flash(Color(0.55, 0.75, 0.8), 3.5, 0.14)
		_next_wave_time = _elapsed + randf_range(6.0, 11.0)


func _decay_flash(delta: float) -> void:
	# Quick decay so each flash reads as a snap, not a fade.
	_lightning_light.light_energy = maxf(_lightning_light.light_energy - delta * 8.0, 0.0)
	_flash_screen.color.a = maxf(_flash_screen.color.a - delta * 6.0, 0.0)


func _flash(color: Color, energy: float, screen_alpha: float) -> void:
	_lightning_light.light_color = color
	_lightning_light.light_energy = energy
	_flash_screen.color = color
	_flash_screen.color.a = screen_alpha
