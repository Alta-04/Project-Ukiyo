extends CharacterBody3D

# Ukiyo Runner - Player Controller (Step 2)
# Receives motion from the Ukiyo SDK plugin (the `Ukiyo` autoload) and drives
# an auto-forward lane runner: constant forward speed, dodge switches
# lanes, jump clears obstacles, crouch slides under them, sprint boosts
# speed, boost gives temporary invincibility (shield).
#
# SETUP:
#   1. Attach this script to a CharacterBody3D named "Player".
#   2. Player needs: CollisionShape3D (CapsuleShape3D assigned). The
#      old placeholder MeshInstance3D (capsule) is now hidden at
#      runtime - a full procedural humanoid (head/torso/arms/legs) is
#      built automatically as a child of this node, so nothing else to
#      set up for the visuals.
#   3. Set collision_shape_path and mesh_path in the Inspector (drag
#      the child nodes in) so crouch can resize them directly - do NOT
#      scale the Player node itself (breaks Jolt physics on capsules).
#   4. Add a long ground StaticBody3D (with collision) for the player
#      to run along, oriented so -Z is "forward".
#   5. For a third-person view: add a Camera3D as a child of a Node3D
#      positioned behind and above the player (e.g. offset (0, 2, 5)),
#      angled slightly down. A SpringArm3D works well here too if you
#      want camera collision, but a plain offset is fine to start.
#   6. Run ukiyo_runner_bridge.py (Python) before or after Play - order
#      doesn't matter, UDP just starts delivering once both are up.

@export var base_speed: float = 6.0
@export var sprint_speed: float = 13.0
@export var speed_accel: float = 9.0   # how fast we ramp toward the target speed (units/sec^2 feel)
@export var lane_width: float = 2.5
@export var lane_change_speed: float = 10.0   # how fast the player slides between lanes
@export var gravity: float = 9.0
@export var standing_capsule_height: float = 2.0
@export var crouch_capsule_height: float = 1.0
@export var boost_duration: float = 2.0

@export_category("Jump feel & reliability")
# Jump velocity/gravity are tuned so the apex clears a "jump" obstacle
# (1.0m tall) with a comfortable margin even if the input arrives a
# little early or late - see coyote time / jump buffer below for the
# timing-forgiveness half of that fix.
@export var jump_velocity: float = 7.2
@export var coyote_time: float = 0.14     # can still jump this long after walking off a ledge
@export var jump_buffer_time: float = 0.22  # a jump pressed slightly early still fires on landing

@export var collision_shape_path: NodePath
@export var mesh_path: NodePath
@export var camera_path: NodePath   # optional - enables an FOV "speed kick" while sprinting

# --- Humanoid proportions (procedural, no external model needed) ---
@export_category("Humanoid model")
@export var skin_color: Color = Color(0.85, 0.68, 0.55)
@export var shirt_color: Color = Color(0.75, 0.22, 0.22)
@export var pants_color: Color = Color(0.20, 0.24, 0.32)
@export var hip_height: float = 1.0          # standing hip pivot height
@export var torso_height: float = 0.62
@export var torso_radius: float = 0.22
@export var head_radius: float = 0.16
@export var leg_length: float = 0.95
@export var leg_radius: float = 0.12
@export var leg_spacing: float = 0.20
@export var arm_length: float = 0.72
@export var arm_radius: float = 0.085
@export var shoulder_spacing: float = 0.34
@export var limb_swing_amplitude_deg: float = 38.0
@export var arm_swing_ratio: float = 0.85     # arms swing slightly less wide than legs
@export var limb_swing_speed: float = 9.0     # radians/sec at base_speed; scales with actual speed
@export var bob_amplitude: float = 0.05
@export var sprint_lean_deg: float = 14.0

var _collision_shape: CollisionShape3D
var _mesh: MeshInstance3D
var _camera: Camera3D
var _camera_base_fov: float = 75.0
var _dust_particles: GPUParticles3D
var _dust_material: StandardMaterial3D

# --- Humanoid rig nodes ---
var _rig_root: Node3D
var _hips_pivot: Node3D
var _torso_pivot: Node3D
var _head_mesh: MeshInstance3D
var _left_leg_pivot: Node3D
var _right_leg_pivot: Node3D
var _left_arm_pivot: Node3D
var _right_arm_pivot: Node3D
var _body_meshes: Array = []   # every visible MeshInstance3D on the rig, for boost tinting
var _limb_swing_phase: float = 0.0

# Toggled by the ✌️ Victory-sign gesture from the Python bridge. Uses the
# engine's own pause system (get_tree().paused) so pausing genuinely
# freezes gameplay (movement, obstacles, day/night cycle, etc.) - this
# script keeps running through the pause (process_mode = ALWAYS below)
# purely so it can keep listening to Ukiyo and catch the un-pause gesture.
var _prev_pause_toggle: bool = false

# Lane state: -1 = left, 0 = center, 1 = right
var current_lane: int = 0
var _target_x: float = 0.0

var _boost_until: float = 0.0
var is_boosting: bool = false
var _current_speed: float = 0.0   # smoothed forward speed, so sprint ramps up/down instead of snapping

# Latest state received from Python
var state := {
	"jump": false,
	"crouch": false,
	"dodge_left": false,
	"dodge_right": false,
	"sprint": false,
	"boost": false,
	"pause_toggle": false,
	"restart": false,
}

# Set by TrackManager when the run ends. The Player keeps reading UDP
# and processing gestures even after game over (see _physics_process)
# specifically so the 👍 restart gesture still gets through - if we let
# TrackManager fully disable physics_process like before, UDP packets
# would stop being read the moment you crash, and a hands-free restart
# would be impossible.
var is_game_over: bool = false

# Edge-detection for one-shot actions (dodge/jump/boost pulse True for
# ~0.4s from Python - we only want to ACT once per pulse, not every
# physics frame it happens to still read True)
var _prev_dodge_left: bool = false
var _prev_dodge_right: bool = false
var _prev_boost: bool = false
var _prev_jump: bool = false
var _prev_restart: bool = false

# --- Jump reliability state: coyote time + input buffering ---
# Without these, a jump gesture that lands a few frames before/after the
# player is exactly "on floor" gets silently dropped - which is exactly
# what made jumps feel unreliable and obstacles get clipped even when
# the player clearly jumped. Buffering + coyote time fix that without
# needing perfectly-timed input.
var _left_floor_time: float = -999.0
var _was_on_floor: bool = true
var _jump_buffered_until: float = -999.0


func _ready() -> void:
	# Motion comes from the Ukiyo plugin: games/runner.py sends these fields (one-shot moves already stay true
	# for 0.4 s, gestures too), so the state dictionary simply mirrors them.
	# Methods, not lambdas: Godot drops a method's connection when the run reloads and this node is freed.
	Ukiyo.field_changed.connect(_on_ukiyo_field)
	Ukiyo.ukiyo_disconnected.connect(_on_ukiyo_stopped)
	Ukiyo.ukiyo_connected.connect(_on_ukiyo_connected)
	for field in state:                    # a reloaded run picks up whatever Ukiyo is sending right now
		state[field] = Ukiyo.is_on(field)
	print("Ukiyo Runner: waiting for Ukiyo (in the Ukiyo app, play Ukiyo Runner)")

	if collision_shape_path != NodePath():
		_collision_shape = get_node(collision_shape_path)
	if mesh_path != NodePath():
		_mesh = get_node(mesh_path)
		# The old placeholder capsule is replaced by the procedural
		# humanoid below - keep the node (in case something else
		# references it) but make it invisible.
		_mesh.visible = false

	_setup_humanoid()
	_current_speed = base_speed

	if camera_path != NodePath():
		_camera = get_node(camera_path)
		if _camera:
			_camera_base_fov = _camera.fov

	_setup_dust_trail()

	# Keep this node (and therefore UDP reading + the pause gesture)
	# running even while the SceneTree is paused. Everything else in the
	# scene uses the default PROCESS_MODE_INHERIT, so it freezes normally.
	process_mode = Node.PROCESS_MODE_ALWAYS


func _physics_process(delta: float) -> void:
	_handle_pause_toggle()
	_handle_restart_gesture()

	if is_game_over:
		# Run has ended - freeze gameplay but KEEP listening to Ukiyo (above)
		# so the 👍 restart gesture can still reach us.
		return

	if get_tree().paused:
		# Still update the pose so it holds a frozen mid-stride
		# position instead of snapping to rest while paused.
		return

	_apply_gravity(delta)
	_apply_lane_switch()
	_apply_forward_movement()
	_track_floor_state()
	_apply_jump()
	_apply_crouch_shape(delta)
	_apply_boost()
	_apply_humanoid_animation(delta)
	_apply_sprint_feedback(delta)

	move_and_slide()


func _handle_pause_toggle() -> void:
	# ✌️ Victory sign from the Python bridge arrives as a short pulse
	# (like boost/dodge) - only toggle on the rising edge, so holding
	# the sign up doesn't repeatedly flip pause/play.
	var pause_pulse: bool = state.get("pause_toggle", false)
	if pause_pulse and not _prev_pause_toggle:
		get_tree().paused = not get_tree().paused
		print("Ukiyo: game PAUSED" if get_tree().paused else "Ukiyo: game RESUMED")
	_prev_pause_toggle = pause_pulse


func _handle_restart_gesture() -> void:
	# 👍 Thumb_Up from the Python bridge - only acted on while the run
	# is over (mid-run, the same gesture is already used for boost, so
	# this is a deliberate no-op then). Rising edge only, same pattern
	# as the pause toggle above.
	var restart_pulse: bool = state.get("restart", false)
	if is_game_over and restart_pulse and not _prev_restart:
		print("Ukiyo: restart gesture (👍) - reloading run")
		get_tree().paused = false
		get_tree().reload_current_scene()
	_prev_restart = restart_pulse


func _on_ukiyo_connected() -> void:
	print("Ukiyo Runner: Ukiyo connected")


func _on_ukiyo_stopped() -> void:
	print("Ukiyo Runner: Ukiyo stopped")


func _on_ukiyo_field(field: String, value: Variant) -> void:
	if state.has(field):
		state[field] = value == true


func _apply_gravity(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta
	elif velocity.y < 0:
		velocity.y = 0.0


func _apply_lane_switch() -> void:
	# Rising-edge only - a dodge pulse should shift ONE lane, not repeatedly
	# shift for the whole ~0.4s the pulse stays True.
	var dodge_left: bool = state.get("dodge_left", false)
	var dodge_right: bool = state.get("dodge_right", false)

	if dodge_left and not _prev_dodge_left:
		current_lane = max(current_lane - 1, -1)
	if dodge_right and not _prev_dodge_right:
		current_lane = min(current_lane + 1, 1)

	_prev_dodge_left = dodge_left
	_prev_dodge_right = dodge_right

	_target_x = current_lane * lane_width


func _apply_forward_movement() -> void:
	# Smoothly slide toward the target lane's X position
	var new_x = move_toward(position.x, _target_x, lane_change_speed * get_physics_process_delta_time())
	position.x = new_x

	# Sprint (👟 gesture / cadence detection from the Python bridge)
	# noticeably increases forward speed - ramped smoothly via
	# speed_accel rather than snapping instantly, so it reads as a real
	# burst of speed rather than a jump-cut.
	var target_speed = sprint_speed if state.get("sprint", false) else base_speed
	if state.get("crouch", false):
		target_speed *= 0.6  # sliding is a bit slower, feels more like a controlled slide

	_current_speed = move_toward(_current_speed, target_speed, speed_accel * get_physics_process_delta_time())

	# Forward is -Z
	velocity.z = -_current_speed


func _track_floor_state() -> void:
	# Start the coyote-time window the instant the player leaves solid
	# ground (whether that's from jumping or walking off an edge).
	if _was_on_floor and not is_on_floor():
		_left_floor_time = Time.get_ticks_msec() / 1000.0
	_was_on_floor = is_on_floor()


func _apply_jump() -> void:
	var jump_pulse: bool = state.get("jump", false)
	var now: float = Time.get_ticks_msec() / 1000.0

	# Only arm the buffer on the RISING edge of the pulse, otherwise a
	# single ~0.4s-long jump gesture would keep re-arming itself every
	# physics frame it stays true.
	if jump_pulse and not _prev_jump:
		_jump_buffered_until = now + jump_buffer_time
	_prev_jump = jump_pulse

	var can_jump: bool = is_on_floor() or (now - _left_floor_time) < coyote_time
	var wants_jump: bool = now < _jump_buffered_until

	if can_jump and wants_jump:
		velocity.y = jump_velocity
		_jump_buffered_until = -999.0  # consume the buffered jump so it can't double-fire


func _apply_crouch_shape(delta: float) -> void:
	# Resize the CapsuleShape3D height directly (NOT node scale) - Jolt
	# physics doesn't support non-uniform scale on capsule shapes.
	if _collision_shape == null or not (_collision_shape.shape is CapsuleShape3D):
		return

	var target_height = crouch_capsule_height if state.get("crouch", false) else standing_capsule_height
	var capsule: CapsuleShape3D = _collision_shape.shape
	capsule.height = lerp(capsule.height, target_height, delta * 10.0)

	# Keep the collision shape's vertical center aligned with a fixed
	# feet position as it shrinks (capsule shrinks from the center by
	# default, which would let the player clip into the floor otherwise).
	_collision_shape.position.y = capsule.height / 2.0
	if _mesh:
		_mesh.position.y = capsule.height / 2.0
		if _mesh.mesh is CapsuleMesh:
			_mesh.mesh.height = capsule.height

	# The humanoid rig follows the same shrink so a crouch/slide visibly
	# lowers the whole body instead of just resizing an invisible capsule.
	if _rig_root:
		var height_ratio: float = capsule.height / standing_capsule_height
		_rig_root.position.y = 0.0
		_rig_root.scale.y = lerp(_rig_root.scale.y, height_ratio, delta * 10.0)


func _apply_boost() -> void:
	var boost_pulse: bool = state.get("boost", false)

	if boost_pulse and not _prev_boost:
		_boost_until = Time.get_ticks_msec() / 1000.0 + boost_duration
		print("Ukiyo: boost/shield activated")

	_prev_boost = boost_pulse

	is_boosting = (Time.get_ticks_msec() / 1000.0) < _boost_until

	var boosted_material := _get_boost_material() if is_boosting else null
	for mesh_instance in _body_meshes:
		if is_instance_valid(mesh_instance):
			mesh_instance.material_override = boosted_material
	if _mesh:
		_mesh.material_override = boosted_material


var _boost_material: StandardMaterial3D = null

func _get_boost_material() -> StandardMaterial3D:
	if _boost_material == null:
		_boost_material = StandardMaterial3D.new()
		_boost_material.albedo_color = Color(0.3, 0.8, 1.0)
		_boost_material.emission_enabled = true
		_boost_material.emission = Color(0.3, 0.8, 1.0)
	return _boost_material


func _exit_tree() -> void:
	pass


# ---------------------------------------------------------------------
# Sprint feedback - since the humanoid gait already speeds up with
# _current_speed (see _apply_humanoid_animation), this adds two more
# unmistakable cues so sprinting never feels like "nothing changed":
# a camera FOV kick (classic speed-lines feel) and a dust trail
# kicked up from the feet, both scaled by how close to full sprint
# speed the smoothed _current_speed actually is.
# ---------------------------------------------------------------------

func _setup_dust_trail() -> void:
	_dust_material = StandardMaterial3D.new()
	_dust_material.albedo_color = Color(0.75, 0.65, 0.45, 0.0)
	_dust_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_dust_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_dust_material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES

	_dust_particles = GPUParticles3D.new()
	_dust_particles.name = "SprintDust"
	add_child(_dust_particles)
	_dust_particles.amount = 40
	_dust_particles.lifetime = 0.5
	_dust_particles.emitting = false
	_dust_particles.position = Vector3(0, 0.15, 0.6)  # just behind the feet

	var dust_mesh := QuadMesh.new()
	dust_mesh.size = Vector2(0.22, 0.22)
	dust_mesh.material = _dust_material
	_dust_particles.draw_pass_1 = dust_mesh

	var process := ParticleProcessMaterial.new()
	process.direction = Vector3(0, 0.3, 1.0)  # kicks up and slightly backward, away from travel
	process.spread = 30.0
	process.initial_velocity_min = 1.0
	process.initial_velocity_max = 2.5
	process.gravity = Vector3(0, -2.0, 0)
	process.scale_min = 0.6
	process.scale_max = 1.4
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	process.emission_box_extents = Vector3(0.5, 0.05, 0.2)
	_dust_particles.process_material = process


func _apply_sprint_feedback(delta: float) -> void:
	var speed_t: float = clampf((_current_speed - base_speed) / maxf(sprint_speed - base_speed, 0.01), 0.0, 1.0)

	if _camera:
		var target_fov: float = lerpf(_camera_base_fov, _camera_base_fov + 14.0, speed_t)
		_camera.fov = lerp(_camera.fov, target_fov, delta * 5.0)

	if _dust_particles:
		var sprinting_hard: bool = speed_t > 0.5 and is_on_floor() and not state.get("crouch", false)
		_dust_particles.emitting = sprinting_hard
		if _dust_material:
			_dust_material.albedo_color.a = lerpf(0.0, 0.55, speed_t)


# ---------------------------------------------------------------------
# Procedural humanoid - head, torso, two arms, two legs, all built at
# runtime from primitive meshes so no external model/rig is needed.
# Replaces the old plain capsule so the runner looks (and moves) like
# an actual person instead of a sphere/pill shape.
# ---------------------------------------------------------------------

func _setup_humanoid() -> void:
	_rig_root = Node3D.new()
	_rig_root.name = "HumanoidRig"
	add_child(_rig_root)

	_hips_pivot = Node3D.new()
	_hips_pivot.name = "Hips"
	_rig_root.add_child(_hips_pivot)
	_hips_pivot.position = Vector3(0.0, hip_height, 0.0)

	# A small pelvis block ties the legs to the torso visually.
	_make_box_mesh(_hips_pivot, Vector3(0.30, 0.16, 0.20), Vector3.ZERO, pants_color)

	_left_leg_pivot = _make_limb_pivot(_hips_pivot, -leg_spacing / 2.0, 0.0, leg_length, leg_radius, pants_color)
	_right_leg_pivot = _make_limb_pivot(_hips_pivot, leg_spacing / 2.0, 0.0, leg_length, leg_radius, pants_color)

	_torso_pivot = Node3D.new()
	_torso_pivot.name = "Torso"
	_hips_pivot.add_child(_torso_pivot)
	_torso_pivot.position = Vector3.ZERO  # rotates/leans from the hips

	var torso_mesh := _make_capsule_mesh(
		_torso_pivot, torso_radius, torso_height,
		Vector3(0.0, torso_height * 0.5 + torso_radius * 0.4, 0.0),
		shirt_color
	)
	torso_mesh.rotation_degrees = Vector3(0, 0, 0)

	var neck_y: float = torso_height + torso_radius * 0.4
	_head_mesh = _make_sphere_mesh(_torso_pivot, head_radius, Vector3(0.0, neck_y + head_radius * 0.9, 0.0), skin_color)

	var shoulder_y: float = torso_height * 0.82 + torso_radius * 0.4
	_left_arm_pivot = _make_limb_pivot(_torso_pivot, -(torso_radius + shoulder_spacing / 2.0), shoulder_y, arm_length, arm_radius, skin_color)
	_right_arm_pivot = _make_limb_pivot(_torso_pivot, torso_radius + shoulder_spacing / 2.0, shoulder_y, arm_length, arm_radius, skin_color)


func _make_limb_pivot(parent: Node3D, x_offset: float, y_offset: float, length: float, radius: float, color: Color) -> Node3D:
	# A pivot Node3D at the joint (hip/shoulder), with the visible limb
	# mesh hanging BELOW it, so rotating the pivot swings the whole limb
	# fore/aft like a hinge - same trick used for legs, reused for arms.
	var pivot := Node3D.new()
	pivot.name = "LimbPivot"
	parent.add_child(pivot)
	pivot.position = Vector3(x_offset, y_offset, 0.0)

	_make_capsule_mesh(pivot, radius, length, Vector3(0.0, -length / 2.0, 0.0), color)

	return pivot


func _make_capsule_mesh(parent: Node3D, radius: float, height: float, local_position: Vector3, color: Color) -> MeshInstance3D:
	var mesh_instance := MeshInstance3D.new()
	var capsule := CapsuleMesh.new()
	capsule.radius = radius
	capsule.height = max(height, radius * 2.0)
	mesh_instance.mesh = capsule
	mesh_instance.position = local_position
	_apply_body_material(mesh_instance, color)
	parent.add_child(mesh_instance)
	_body_meshes.append(mesh_instance)
	return mesh_instance


func _make_sphere_mesh(parent: Node3D, radius: float, local_position: Vector3, color: Color) -> MeshInstance3D:
	var mesh_instance := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = radius
	sphere.height = radius * 2.0
	mesh_instance.mesh = sphere
	mesh_instance.position = local_position
	_apply_body_material(mesh_instance, color)
	parent.add_child(mesh_instance)
	_body_meshes.append(mesh_instance)
	return mesh_instance


func _make_box_mesh(parent: Node3D, size: Vector3, local_position: Vector3, color: Color) -> MeshInstance3D:
	var mesh_instance := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mesh_instance.mesh = box
	mesh_instance.position = local_position
	_apply_body_material(mesh_instance, color)
	parent.add_child(mesh_instance)
	_body_meshes.append(mesh_instance)
	return mesh_instance


func _apply_body_material(mesh_instance: MeshInstance3D, color: Color) -> void:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.7
	mesh_instance.material_override = material


func _apply_humanoid_animation(delta: float) -> void:
	if _hips_pivot == null:
		return

	var crouching: bool = state.get("crouch", false)
	var airborne: bool = not is_on_floor()

	# Sliding - tuck everything down and out of the way; the shrinking
	# capsule (see _apply_crouch_shape) already lowers the whole rig.
	_left_leg_pivot.visible = not crouching
	_right_leg_pivot.visible = not crouching
	_left_arm_pivot.visible = not crouching
	_right_arm_pivot.visible = not crouching
	if crouching:
		_torso_pivot.rotation.x = deg_to_rad(35.0)  # hunch forward into the slide
		return

	var speed_ratio: float = maxf(_current_speed, 0.5) / base_speed

	if airborne:
		# Tuck the knees up and throw the arms up a little for balance
		# while in the air, instead of continuing the running stride.
		var tuck := deg_to_rad(55.0)
		_left_leg_pivot.rotation.x = lerp_angle(_left_leg_pivot.rotation.x, tuck, delta * 12.0)
		_right_leg_pivot.rotation.x = lerp_angle(_right_leg_pivot.rotation.x, tuck, delta * 12.0)
		_left_arm_pivot.rotation.x = lerp_angle(_left_arm_pivot.rotation.x, deg_to_rad(-40.0), delta * 12.0)
		_right_arm_pivot.rotation.x = lerp_angle(_right_arm_pivot.rotation.x, deg_to_rad(-40.0), delta * 12.0)
		_torso_pivot.rotation.x = lerp(_torso_pivot.rotation.x, deg_to_rad(-8.0), delta * 12.0)
		return

	# Grounded running gait: legs and arms swing in a natural
	# contralateral pattern (right arm forward with left leg, and vice
	# versa), sped up with actual movement speed, plus a light torso
	# bob and a forward lean that deepens with sprinting.
	_limb_swing_phase += delta * limb_swing_speed * speed_ratio
	var leg_swing := deg_to_rad(limb_swing_amplitude_deg)
	var arm_swing := leg_swing * arm_swing_ratio
	var angle := sin(_limb_swing_phase) * leg_swing
	var arm_angle := sin(_limb_swing_phase) * arm_swing

	_left_leg_pivot.rotation.x = angle
	_right_leg_pivot.rotation.x = -angle
	_left_arm_pivot.rotation.x = -arm_angle
	_right_arm_pivot.rotation.x = arm_angle

	var bob := absf(sin(_limb_swing_phase)) * bob_amplitude * speed_ratio
	_hips_pivot.position.y = hip_height + bob

	var sprinting: bool = state.get("sprint", false)
	var lean_target := deg_to_rad(sprint_lean_deg) if sprinting else deg_to_rad(4.0)
	_torso_pivot.rotation.x = lerp_angle(_torso_pivot.rotation.x, lean_target, delta * 6.0)
