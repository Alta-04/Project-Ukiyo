# Ukiyo's code, for developers (beta)

Everything Ukiyo's games run on is in one file, `ukiyo_core.py`, built in layers. Each layer only reads the one
before it, so you can stop at whichever layer your game needs and do the rest your own way: in Python, or in any
engine (Godot, Unity, Unreal, a web page…) by sending the moves over the network.

This is a beta: the layers are stable inside Ukiyo, but names here may still change between versions.

## The layers

1. **Camera and tracking** (`Camera`, `Tracker`, `Frame`). The webcam on its own thread (60 fps MJPG when asked),
   MediaPipe body and hand tracking, and one plain `Frame` per image: 33 body points and up to two hands with 21
   points and a built-in gesture each. Camera frames never leave this PC.
2. **Common moves** (`Moves`). Walk, sprint (knees taking turns), jump, crouch, dodge left/right, lean, head turn and
   tilt. Feed it every frame; call `calibrate()` once while the player stands still.
3. **Hands** (`Hands`, `CustomGesture`, `load_gestures`). Built-in gestures, gestures the player recorded in the
   Ukiyo app, finger count, pointing direction, and a two-hand hold (`HoldBoth`) for hands-free calibrate/quit.
4. **Toolbox** (`Body`, `Held`, `Cooldown`, `Rising`). Building blocks for your own moves: how fast a point moves,
   whether one point is above another, distances and angles in torso lengths, "held for 0.3 s", "not again for 1 s",
   "just became true".
5. **Outputs** (`KeyboardMouse`, `Gamepad`, `Network`). Press keys and the mouse, drive a virtual Xbox pad, or send
   one JSON message a frame over UDP. Each has `release_all()`, so nothing stays pressed when you stop.
6. **Engine** (`Ukiyo`). Ties the layers together for short game scripts (`game.on("jump", press("space"))`). The
   Ukiyo app runs these; see `examples/send_every_move.py`.

The file's own docstrings say more about each class. Try it without a camera: `python ukiyo_core.py --selftest`.
See the skeleton: `python ukiyo_core.py`. Try the moves live: `python ukiyo_core.py --moves`.

## Set up

Python 3.10 or newer, then:

    python -m pip install -r requirements.txt

The first run downloads MediaPipe's tracking models from Google into `models/` next to `ukiyo_core.py`.
Recorded gestures are read from `gestures/` next to it (copy them from the `gestures` folder next to your
Ukiyo.exe).

## Two ways to use it

**In Python** (layers 1 to 5 directly): `examples/use_the_layers.py` reads the camera, prints moves and hand
gestures, and sends them over the network. Start from it.

**From any engine** (through the network output): run `examples/send_every_move.py` (or add it to the Ukiyo app
with the + card and press Play). It sends one JSON object a frame over UDP to `127.0.0.1:5005`:

    {"jump": false, "dodge_left": false, "dodge_right": false, "crouch": true,
     "walking": false, "sprinting": false, "lean": -0.42, "head_turn": 0.1,
     "head_pitch": 0.0, "left_hand": "", "right_hand": "Victory", "calibrated": true}

Your game listens on that port and reads the fields. `examples/listen.py` shows it in Python; every engine has a
UDP socket that does the same. For Godot there is a ready plugin in `godot/addons/ukiyo` (see `godot/README.md`):
fields named like your Input Map actions press them.

Messages stay on this PC and hold body moves only, never camera frames.

## Licence: what you may do with this code

`ukiyo_core.py` is part of Project Ukiyo, Copyright (C) 2026 Roger E, under the GNU GPL version 3 with the
additional permissions and terms in Ukiyo's `NOTICE.md` (in the app's folder: `NOTICE.txt`). In short (not
legal advice; `NOTICE.md` decides):

- **Your game only talks to Ukiyo** (it listens for the UDP messages, like `examples/listen.py`, or uses the Godot
  plugin): your game can be under any licence, open or closed. The Godot plugin is MIT.
- **Your game imports or includes `ukiyo_core.py`** (layers 1 to 6 in your own Python program, like
  `examples/use_the_layers.py`): your program is based on Ukiyo, so if you share it, share it under the GPL with
  its source code, keep the credit "Based on Project Ukiyo by Roger E (https://github.com/Alta-04/project-ukiyo)",
  and mark your changes. For a closed-source product, buy a commercial licence: email
  rogerworksofficial@gmail.com (see `COMMERCIAL.md`).
- **The examples here** (`examples/`) may be copied into your own work under any terms (permission B).
- Using it privately, without sharing it, has no conditions.
