extends Node
## Ukiyo for Godot: play your game with your body.
##
## Ukiyo (the webcam body controller) runs a game script with output="network". Every frame it sends one small
## JSON message to this PC over UDP (127.0.0.1:5005), for example {"jump": false, "crouch": true, "lean": -0.42}.
## This node (the "Ukiyo" autoload, added when you enable the plugin) receives it and gives you:
##
##   * signals:       field_on("jump"), field_off("crouch"), field_changed("lean", -0.42) ...
##   * polling:       Ukiyo.is_on("crouch"), Ukiyo.just_on("jump"), Ukiyo.get_value("lean")
##   * input actions: a true/false field named like an action in your Input Map ("jump") presses that action,
##                    so code that already uses Input.is_action_just_pressed("jump") works with no changes.
##
## Field names are whatever the Ukiyo script sends: see godot_starter.py next to this plugin's README.

## A message arrived after none for `timeout` seconds (Ukiyo started, or came back).
signal ukiyo_connected
## No message for `timeout` seconds (Ukiyo stopped). Every true/false field is switched off first.
signal ukiyo_disconnected
## A true/false field turned on (jump, crouch...).
signal field_on(field: String)
## A true/false field turned off.
signal field_off(field: String)
## Any field changed: true/false, a number (-1..1) or a text (a gesture name, or "").
signal field_changed(field: String, value: Variant)
## Every message, as received (about 30-60 a second while Ukiyo runs).
signal message_received(values: Dictionary)

## The UDP port Ukiyo sends to (Ukiyo(..., port=...) in the script; 5005 unless you changed it).
@export var port: int = 5005
## Switch everything off when no message has come for this long (Ukiyo stopped or crashed).
@export var timeout: float = 1.0
## Press Input Map actions named like true/false fields ("jump" field -> "jump" action).
@export var drive_input_actions: bool = true
## Extra field -> action names, e.g. {"jump": "ui_accept"}. Used before same-name matching.
@export var action_for_field: Dictionary = {}

## The last value of every field.
var values: Dictionary = {}

var _udp := PacketPeerUDP.new()
var _listening := false
var _receiving := false
var _last_message := -1.0e9
var _on_frame: Dictionary = {}      # field -> [process frame, physics frame] it turned on
var _off_frame: Dictionary = {}
var _pressed_actions: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS      # keep listening while the game is paused (to un-pause)
	listen(port)


## Start listening (again) on a port. Returns OK, or an error if another program already uses the port.
func listen(new_port: int = 5005) -> Error:
	_udp.close()
	port = new_port
	var err := _udp.bind(port, "127.0.0.1")
	_listening = err == OK
	if not _listening:
		push_warning("Ukiyo: can't listen on UDP port %d (is another game or Ukiyo plugin using it?)" % port)
	return err


## True while messages are arriving.
func is_receiving() -> bool:
	return _receiving


## True while a true/false field is on.
func is_on(field: String) -> bool:
	return values.get(field, false) == true


## True only in the frame a field turned on (works in _process and _physics_process).
func just_on(field: String) -> bool:
	return _in_this_frame(_on_frame.get(field))


## True only in the frame a field turned off.
func just_off(field: String) -> bool:
	return _in_this_frame(_off_frame.get(field))


## A number field (-1..1), or `default` if Ukiyo doesn't send it. A true/false field reads as 1.0 / 0.0.
func get_value(field: String, default: float = 0.0) -> float:
	var v = values.get(field, null)
	if typeof(v) == TYPE_FLOAT or typeof(v) == TYPE_INT:
		return float(v)
	if typeof(v) == TYPE_BOOL:
		return 1.0 if v else 0.0
	return default


## A text field, such as the gesture a hand shows ("Open_Palm", "Victory", a recorded one...), or "".
func get_text(field: String) -> String:
	var v = values.get(field, "")
	return v if typeof(v) == TYPE_STRING else ""


func _in_this_frame(frames) -> bool:
	if frames == null:
		return false
	if Engine.is_in_physics_frame():
		return frames[1] == Engine.get_physics_frames()
	return frames[0] == Engine.get_process_frames()


func _process(_delta: float) -> void:
	_poll()


func _physics_process(_delta: float) -> void:
	_poll()


func _poll() -> void:
	if not _listening:
		return
	var now := Time.get_ticks_msec() / 1000.0
	while _udp.get_available_packet_count() > 0:
		var text := _udp.get_packet().get_string_from_utf8()
		var parsed = JSON.parse_string(text)
		if typeof(parsed) != TYPE_DICTIONARY:
			continue
		_last_message = now
		if not _receiving:
			_receiving = true
			ukiyo_connected.emit()
		_apply(parsed)
		message_received.emit(parsed)
	if _receiving and now - _last_message > timeout:
		_receiving = false
		var off := {}
		for k in values:
			off[k] = false if typeof(values[k]) == TYPE_BOOL else (0.0 if typeof(values[k]) == TYPE_FLOAT else "")
		_apply(off)
		ukiyo_disconnected.emit()


func _apply(message: Dictionary) -> void:
	for key in message:
		var field := String(key)
		var v = message[key]
		if typeof(v) == TYPE_INT:
			v = float(v)
		var was = values.get(field, null)
		if was != null and typeof(was) == typeof(v) and was == v:
			continue
		values[field] = v
		if typeof(v) == TYPE_BOOL:
			var frames := [Engine.get_process_frames(), Engine.get_physics_frames()]
			if v:
				_on_frame[field] = frames
				field_on.emit(field)
				_drive_action(field, true)
			elif was == true:                     # a field first seen as false didn't "turn off"
				_off_frame[field] = frames
				field_off.emit(field)
				_drive_action(field, false)
		field_changed.emit(field, v)


func _drive_action(field: String, on: bool) -> void:
	if not drive_input_actions:
		return
	var action := String(action_for_field.get(field, field))
	if not InputMap.has_action(action):
		return
	if on:
		Input.action_press(action)
		_pressed_actions[action] = true
	elif _pressed_actions.has(action):
		Input.action_release(action)
		_pressed_actions.erase(action)


func _exit_tree() -> void:
	for action in _pressed_actions:
		Input.action_release(action)
	_pressed_actions.clear()
	_udp.close()
