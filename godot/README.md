# Ukiyo for Godot

Play your Godot game with your body. Ukiyo (the webcam body controller) runs a small Python game script; with
`output="network"` that script sends one JSON message a frame over UDP to `127.0.0.1:5005`:

```json
{"jump": false, "crouch": true, "lean": -0.42, "right_hand": "Victory", "calibrated": true}
```

This plugin receives it. Godot 4.4 or newer.

## Five minutes to a jump

1. Copy `addons/ukiyo/` into your project's `addons/` folder, then turn it on: *Project > Project Settings >
   Plugins > Ukiyo > Enable*. That adds the `Ukiyo` autoload.
2. Give your project an Input Map action called `jump` (*Project Settings > Input Map*), if it hasn't got one.
3. In the Ukiyo app, open **Developers** and add the **Godot starter** script (or add `godot_starter.py` from
   this folder with the **+** card), then press Play. Stand back so your whole body is in view and hold both
   hands open for 1.5 s to calibrate.
4. Run your game and jump. The `jump` action is pressed for you, so code you already have works unchanged:

```gdscript
func _physics_process(delta):
    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = JUMP_VELOCITY
```

## Everything the plugin gives you

| | |
|---|---|
| `Ukiyo.is_on("crouch")` | a true/false field is on right now |
| `Ukiyo.just_on("jump")` / `just_off(...)` | it turned on / off this frame (in `_process` and `_physics_process`) |
| `Ukiyo.get_value("lean")` | a number field, -1..1 (a true/false one reads 1.0 / 0.0) |
| `Ukiyo.get_text("right_hand")` | a text field: the gesture a hand shows, or `""` |
| `Ukiyo.values` | every field's last value |
| `Ukiyo.is_receiving()` | messages are arriving (Ukiyo is running a network script) |
| signal `field_on(field)` / `field_off(field)` | a true/false field turned on / off |
| signal `field_changed(field, value)` | any field changed |
| signal `ukiyo_connected` / `ukiyo_disconnected` | messages started / stopped (no message for `timeout` s: everything switches off) |
| signal `message_received(values)` | every message as it came |

Inspector settings on the autoload (or in code, e.g. `Ukiyo.port = 5006; Ukiyo.listen(5006)`):
`port` (5005), `timeout` (1 s), `drive_input_actions` (on: a true/false field presses the Input Map action
with the same name), `action_for_field` (e.g. `{"jump": "ui_accept"}` to press another action).

Connect signals to **methods**, not lambdas: Godot disconnects a method by itself when its node is freed (a scene
reload), but keeps calling a lambda.

## What the starter script sends

| Field | |
|---|---|
| `jump`, `dodge_left`, `dodge_right` | true for 0.3 s when you do it |
| `crouch`, `walking`, `sprinting` | true while you do it |
| `lean`, `head_turn`, `head_pitch` | -1..1 (lean and turn: + = right; pitch: + = looking up) |
| `left_hand`, `right_hand` | the gesture each hand shows: `Open_Palm`, `Closed_Fist`, `Pointing_Up`, `Thumb_Up`, `Thumb_Down`, `Victory`, `ILoveYou`, a gesture you recorded in Ukiyo, or `""` |
| `calibrated` | true once the player has calibrated |

Make your own script for your game (copy the starter, or ask an AI with Ukiyo's AI kit): each
`game.field(...)` line is one field.

```python
game.field("attack", event="swing", latch=0.3)    # an event of your own (game.fire("swing")) -> true for 0.3 s
game.field("block", when="Right.Closed_Fist")     # true while the right hand makes a fist
game.field("steer", value="lean")                 # a number, -1..1
game.field("aim_hand", gesture="Right")           # the right hand's gesture, as text
```

## In this folder

- `addons/ukiyo/`: the plugin (copy this).
- `godot_starter.py`: the Ukiyo script that sends every move.
- `demo.tscn`: a block that jumps, ducks and leans with you (this folder is a Godot project: open it, press F5).
  Space and C work too.
- `runner/` (in Ukiyo's source code, not in the app): the 3D runner. Open `runner/Scenes/main.tscn`, press F6, then run `games/runner.py` from the source code.

Messages stay on this PC (127.0.0.1). Ukiyo sends body moves only: never camera frames.
