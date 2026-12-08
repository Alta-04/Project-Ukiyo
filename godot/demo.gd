extends Control
## The smallest Ukiyo game: a block that jumps when you jump, ducks when you crouch and leans when you lean.
## Run it (F5), then in the Ukiyo app play "My Godot game" (godot_starter.py). Space jumps too: the "jump" input
## action comes from the keyboard OR from Ukiyo, and this script doesn't care which.

const GROUND := 0.72          # where the block stands, as a share of the window height
const JUMP_SPEED := 900.0
const GRAVITY := 2600.0

var _block := ColorRect.new()
var _status := Label.new()
var _fields := Label.new()
var _log := RichTextLabel.new()
var _y := 0.0                 # height above the ground, pixels
var _vy := 0.0


func _ready() -> void:
	var font_size := 18
	_status.position = Vector2(24, 20)
	_status.add_theme_font_size_override("font_size", font_size)
	add_child(_status)
	_fields.position = Vector2(24, 52)
	add_child(_fields)
	_log.position = Vector2(24, 220)
	_log.size = Vector2(360, 260)
	_log.scroll_following = true
	add_child(_log)
	_block.color = Color(0.17, 0.30, 0.49)
	_block.size = Vector2(80, 120)
	add_child(_block)

	# Connect methods (not lambdas): Godot drops them by itself when this scene is freed or reloaded.
	Ukiyo.ukiyo_connected.connect(_on_connected)
	Ukiyo.ukiyo_disconnected.connect(_on_stopped)
	Ukiyo.field_on.connect(_on_field_on)
	Ukiyo.field_off.connect(_on_field_off)


func _on_connected() -> void:
	_say("Ukiyo connected")


func _on_stopped() -> void:
	_say("Ukiyo stopped")


func _on_field_on(field: String) -> void:
	_say("on   " + field)


func _on_field_off(field: String) -> void:
	_say("off  " + field)


func _process(delta: float) -> void:
	# Jump: the same line works for the space bar and for a real jump in front of the webcam.
	if Input.is_action_just_pressed("jump") and _y <= 0.0:
		_vy = JUMP_SPEED
	_vy -= GRAVITY * delta
	_y = max(0.0, _y + _vy * delta)
	if _y <= 0.0:
		_vy = 0.0

	var crouching := Ukiyo.is_on("crouch") or Input.is_action_pressed("crouch")
	var height := 60.0 if crouching else 120.0
	var lean := Ukiyo.get_value("lean")                     # -1 (left) .. 1 (right)
	_block.size = Vector2(80, height)
	var ground := size.y * GROUND
	_block.position = Vector2(size.x * 0.5 - 40 + lean * size.x * 0.3, ground - height - _y)
	_block.rotation = Ukiyo.get_value("head_turn") * 0.35

	if not Ukiyo.is_receiving():
		_status.text = "Waiting for Ukiyo: in the Ukiyo app, play \"My Godot game\". (Space jumps, C crouches.)"
	elif not Ukiyo.is_on("calibrated"):
		_status.text = "Ukiyo is here. Stand back and hold both hands open (palms) to calibrate."
	else:
		_status.text = "Jump, crouch, lean, turn your head. Hands: %s / %s" % [
			_or_none(Ukiyo.get_text("left_hand")), _or_none(Ukiyo.get_text("right_hand"))]
	var lines := PackedStringArray()
	for f in Ukiyo.values:
		lines.append("%s: %s" % [f, str(Ukiyo.values[f])])
	_fields.text = "\n".join(lines)


func _or_none(gesture: String) -> String:
	return gesture if gesture != "" else "-"


func _say(text: String) -> void:
	_log.append_text(text + "\n")
