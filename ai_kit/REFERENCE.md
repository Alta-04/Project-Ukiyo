# Ukiyo script reference (core API 1)

Everything a game script may use. If something is not on this page, it is not part of the API: do not use
other names from `ukiyo_core.py` (they can change), and never edit `ukiyo_core.py` itself.

## The shape of every script

```python
"""One line that describes the game and how it's played (shown on the game's card in Ukiyo).

  Controls, one per line: what you do with your body -> what it presses in the game.
Calibrate: hold BOTH hands as <gesture> for 1.5 s.  Quit: both hands <gesture> for 2 s.
"""
__author__ = "your name"      # optional: shown when the script is shared on the Community page
__version__ = "1"             # optional: raise it each time you change a shared script

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so `ukiyo_core` is found from this folder

from ukiyo_core import Ukiyo, press, hold          # + Held, Cooldown, Rising if the script uses them

game = Ukiyo("Game name", output="controller", requires=1)
game.calibrate_gesture("ILoveYou", 1.5)
game.quit_gesture("Thumb_Down", 2.0)

# ... rules ...

if __name__ == "__main__":
    sys.exit(game.run())
```

Scripts live in Ukiyo's `games/` folder. Only `ukiyo_core` and a few plain Python modules are available next to
them, so a script must be **one self-contained file**: copy recipe code into it, don't import recipes. Import only
`ukiyo_core`, `sys`, `pathlib`, `math`, `time`, `random`, `collections`, `dataclasses`, `typing`, `enum`,
`itertools`, `functools` and `statistics`; anything else (and files, the internet, programs, `eval`/`exec`) is
pointed out to the player as worth a look before the script runs.

## Ukiyo(name, output="keyboard", preset="tsushima", requires=1)

- `output`: `"controller"` (a virtual Xbox controller), `"keyboard"` (keys + mouse), or `"network"` (true/false
  fields sent to your own program over UDP 127.0.0.1:5005, see *Network games*).
- `preset`: starting thresholds for the common moves: `"tsushima"` (default), `"minecraft"`, `"runner"`.
- `requires`: the core API the script needs. Always `1` for now.

## Setup

| Call | What it does |
|---|---|
| `game.calibrate_gesture(label, seconds=1.5)` | Holding this gesture with BOTH hands calibrates (measures your standing pose). |
| `game.quit_gesture(label, seconds=2.0)` | Holding this with BOTH hands stops the game. |
| `game.ignore_jumps_while_running(on=True)` | Running in place lifts both knees and can look like a jump: on = ignore jumps while walking/running. Use True for games where you run a lot and rarely jump while running; False for platformers and runners. |
| `game.debounce_gestures(on=True)` | Steadier gestures (a gesture must be seen 3 frames to start and missing 3 to end). Good when a gesture HOLDS something, like a mouse button. |
| `game.needs_gestures("claw", ..., optional=False)` | Recorded gestures the script uses. Missing ones stop the game with a message (or, with `optional=True`, rules using them just never fire). |
| `game.tune(name=value, ...)` | Change a threshold of the common moves (see *Tuning*). |

Calibrate and quit gestures must not be gestures the game also uses for play.

## Body moves the core already detects

**Events** (happen once): `jump`, `crouch_start`, `crouch_end`, `dodge_left`, `dodge_right`, `walk_start`, `walk_stop`,
`sprint_start`, `sprint_stop`, `turn_left_start`, `turn_right_start`.

**States** (true while it lasts): `walking`, `sprinting`, `moving` (walking or sprinting), `crouching`,
`calibrated` (the player has calibrated).

**Analog values** (-1..1): `lean` (shoulders leaning left/right over the hips), `head_turn` (left/right),
`head_pitch` (+ = looking up).

Walking = marching in place; sprinting = marching fast or swinging your arms. Left/right are the player's own.

## Hands

Built-in gestures: `Closed_Fist`, `Open_Palm`, `Pointing_Up`, `Thumb_Down`, `Thumb_Up`, `Victory`, `ILoveYou`.
Recorded gestures (the player teaches Ukiyo a pose in the app) have lower-case names like `claw` and work exactly
like built-in ones. Declare them with `game.needs_gestures(...)`.

Hand names: `"Left"`, `"Right"`, `"Either"`. As a string: `"Right.Closed_Fist"`, `"Either.claw"`.
Hand events: `"Left.fingers:3"` (a hand starts showing 3 fingers), `"Right.point:up"` (pointing up/down/left/right).

## Actions

- `press("A")` taps once. `press("space", double=True)` taps twice quickly.
- `hold("w")` holds while the rule is true. `hold("w", "ctrl")` holds several. `hold("wheel_up", repeat=0.18)` turns
  the mouse wheel again every 0.18 s while held.

Controller targets: `A B X Y LB RB LT RT L3 R3 BACK START DPAD_UP DPAD_DOWN DPAD_LEFT DPAD_RIGHT`.
Keyboard targets: `a`-`z`, `0`-`9`, `space enter esc tab shift ctrl alt backspace up down left right f1`-`f12`
(and the other pydirectinput key names), `mouse_left mouse_right mouse_middle`, `wheel_up wheel_down`.

## Rules

Every rule takes `needs=`: `"pose"` (default: only while a body is in view), `"calibrated"` (only after
calibrating), or `"none"` (always, even before calibrating: menus, pause).

| Rule | Meaning |
|---|---|
| `game.on(trigger, press(...), latch=None)` | Tap when `trigger` happens. Trigger: an event name, a list of them, a gesture string like `"Right.Victory"`, or a function `lambda: ...` (fires when it turns true). `latch=0.4`: can't fire again within 0.4 s. |
| `game.on(trigger, hold(...))` | Hold for the length of the trigger. |
| `game.while_(state, hold(...))` | Hold while a state is true: a state name, a list (any of them), a gesture string, or a function. |
| `game.on_gesture(hand, gesture, press(...))` | Tap when that hand starts showing the gesture. |
| `game.while_gesture(hand, gesture, hold(...))` | Hold while the hand shows it. |
| `game.point(up=press(...), down=..., left=..., right=..., hands=("Left","Right"), cooldown=0.6)` | Point a finger in a direction to tap. |
| `game.finger_wheel(hand, trigger="right", stick="right", angles={1: 0, 2: 72, ...}, hold_seconds=0.25)` | Radial menu (controller): showing N fingers pulls the trigger and points the stick at `angles[N]` degrees (0 = up, clockwise). |
| `game.left_stick(x=..., y=..., freeze_while=None, grace=0.0)` / `game.right_stick(...)` | Controller sticks. `x`/`y`: an analog name, a state name (full push while true), a function returning -1..1, or `"-name"` to flip. `freeze_while="arm_active"` holds the value still while that state is true (and `grace` s after). Several rules on one stick add up. |
| `game.mouse(x=..., y=..., sensitivity=15, freeze_while=None, grace=0.0)` | Keyboard games: analog value -> mouse movement (pixels per frame at full push). |

## The game's own moves: `every_frame` + the toolbox

```python
from ukiyo_core import Ukiyo, press, hold, Cooldown

punch_cd = Cooldown(0.3)

@game.every_frame
def own_moves(body):                       # runs every frame after calibration, with a body in view
    if body.speed("right_wrist") > 7 and punch_cd.fire(body.t):
        game.fire("punch")                 # an EVENT for game.on("punch", ...)
    game.set_state("guard", body.above("left_wrist", "nose"))   # a STATE for game.while_("guard", ...)
    game.set_analog("steer", 0.5)          # an ANALOG value (-1..1) for sticks / mouse

game.on("punch", press("X"))
game.while_("guard", hold("LB"))
```

`@game.every_frame(always=True)` also runs with no body in view.

**Body** (the `body` argument). Distances are in torso lengths, so they don't depend on how far the player stands.

| Use | Gives |
|---|---|
| `body.t` | Time of this frame in seconds. |
| `body.visible` | A body is in view. |
| `body.above(a, b, margin=0)` / `body.below(a, b, margin=0)` | Point a higher / lower than b (by more than `margin`). |
| `body.offset(a, b)` | (dx, dy) of a from b. dx > 0: a is to the right on screen; dy > 0: a is lower. |
| `body.distance(a, b)` | Distance between two points. |
| `body.angle(a, b, c)` | Angle at b in degrees (straight arm = 180). |
| `body.speed(point, window=0.15)` | How fast a point moves (torso lengths per second). A fast punch is about 7-9. |
| `body.xy(point)` | Raw (x, y), 0..1 across the image. |
| `body.moves` | The core's moves: `.walking .sprinting .crouching .lean .head_turn .head_pitch`. |
| `body.hands` | `.gesture["Left"]` (label or None), `.fingers["Right"]` (0-5 or None), `.pointing["Left"]` ("up"/... or None), `.custom_match["Right"]` ((name, percent) or None). |

Points: `nose left_eye right_eye left_ear right_ear mouth_left mouth_right left_shoulder right_shoulder left_elbow
right_elbow left_wrist right_wrist left_pinky right_pinky left_index right_index left_thumb right_thumb left_hip
right_hip left_knee right_knee left_ankle right_ankle left_heel right_heel left_foot_index right_foot_index`, and
midpoints `shoulders hips ears eyes elbows wrists knees ankles`.

**Helpers**: `Held(seconds)`: `.update(condition, body.t)` is true once the condition has held that long.
`Cooldown(seconds)`: `.fire(body.t)` is true at most once per `seconds`. `Rising()`: `.update(condition)` is true
only on the frame the condition becomes true.

**Also on `game`**: `game.fire(event)`, `game.set_state(name, bool)`, `game.set_analog(name, value)`,
`game.radial(trigger, stick, angle, hold_seconds=0.25)` (pick a radial-menu wedge from your own code), `game.body`.

## Network games (`output="network"`)

```python
game = Ukiyo("My game", output="network")
game.field("jump", event="jump", latch=0.4)              # true for 0.4 s after a jump
game.field("crouch", when="crouching")                   # true while crouching
game.field("boost", edge=["Left.Thumb_Up", "Right.Thumb_Up"], latch=0.4, needs="none")
game.field("lean", value="lean")                         # a number, -1..1 ("-head_pitch" flips it; a function works too)
game.field("right_hand", gesture="Right", needs="none")  # text: the gesture that hand shows, or ""
game.field("calibrated", when="calibrated", needs="none")  # true once the player has calibrated
```

Every frame the program receives one JSON object with every field, e.g.
`{"jump": false, "crouch": true, "lean": -0.42, "right_hand": "Victory"}`, by UDP on 127.0.0.1:5005
(`Ukiyo(..., port=5006)` to change it). `press`/`hold`/sticks don't exist for network games. Godot games read it
with Ukiyo's Godot plugin (`godot/README.md`), where a true/false field named like an Input Map action presses it.

## Tuning (`game.tune(...)`)

Vertical distances are in torso lengths, sideways ones in shoulder widths.
`knee_threshold=0.1` (jump: how far both knees must rise), `crouch_threshold=0.1`, `crouch_onset_delay=0.15`,
`dodge_threshold=0.35` (sideways hip snap), `dodge_window=0.25`, `dodge_cooldown=0.6`, `alt_threshold=0.06`
(how far the knees must alternate to count a step), `step_confirm_count=2`, `max_step_interval=1.0` (no step this
long = stopped), `sprint_max_interval=0.38` (steps this close = sprint), `lean_max=0.3`, `turn_max=0.35`,
`pitch_max=0.1` (how far you lean / turn / nod for a full -1..1), `turn_deadzone=0.08`.

## Test a script

- `python ukiyo_core.py --check games\my_game.py`: loads the script and plays made-up moves through it. No camera,
  nothing is pressed. Fix every PROBLEM it reports.
- `python ukiyo_core.py --try games\my_game.py`: real camera, but it only PRINTS what it would press.
- In the Ukiyo app: add it with the **+** card and press Play. "What the script says" on the Playing page shows
  errors.
- `python ukiyo_core.py --scan games\my_game.py`: reads the script without running it and lists anything a player
  would be warned about. A shared script should come back with nothing.

## Sharing a script

Shared scripts are listed on the Community page of Ukiyo. Before sharing one: it passes `--check`, `--scan` finds
nothing, the docstring's first line describes it, and `__author__` / `__version__` are set at the top (raise the
version with every change, so players are offered the update).

## Common mistakes

- `game.on("guard", ...)` when `guard` is a STATE: `on` listens for events (`game.fire`). Use `while_` for states,
  or turn a state into a moment with `Rising()` and `game.fire(...)`.
- Rules need `hold(...)` with `while_`; `press(...)` is for `on`.
- A recorded gesture used but not declared with `game.needs_gestures(...)`.
- Calibrate/quit gesture that the game also uses for an action.
- Importing recipe files: copy the code into the script instead.
- Forgetting `if __name__ == "__main__": sys.exit(game.run())`.
