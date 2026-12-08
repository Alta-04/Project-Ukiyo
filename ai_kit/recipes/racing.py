"""Recipe: driving moves (Forza, Mario Kart, Need for Speed, Euro Truck...) built only from the Ukiyo toolbox.
Copy what you need into a game script.

    steering(body)                        # hold an imaginary wheel: -1 (full left) .. 1 (full right) by its tilt
    hands_on_wheel(body)                  # both hands up in front of you, a wheel's width apart
    knee_pedal(body, "right")             # 0..1: how high that knee is lifted above the other one
    gear = Shifter("right")               # a fast push of one hand forward/back past the hip: ["shift_up"] / ["shift_down"]

Example (controller):

    gear = Shifter("right")

    @game.every_frame
    def drive(body):
        on = hands_on_wheel(body)
        game.set_analog("steer", steering(body) if on else 0.0)
        game.set_state("gas", knee_pedal(body, "right") > 0.4)
        game.set_state("brake", knee_pedal(body, "left") > 0.4)
        for e in gear.update(body):
            game.fire(e)

    game.left_stick(x="steer")
    game.while_("gas", hold("RT"));   game.while_("brake", hold("LT"))
    game.on("shift_up", press("B"));  game.on("shift_down", press("X"))
    game.on_gesture("Either", "Thumb_Up", press("A"))        # nitro / boost

Pedals by knee work standing up (march to drive). Prefer hands? Use gestures instead:
    game.while_gesture("Right", "Closed_Fist", hold("RT"))     # grip = gas
For a keyboard game, turn the steering into keys:  game.set_state("left", steer < -0.3) ... hold("a").
"""
import math

try:
    from ukiyo_core import Body, Cooldown
except ImportError:                       # run straight from ai_kit/recipes: look next to the project root
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from ukiyo_core import Body, Cooldown


def steering(body: Body, full_turn=45.0, deadzone=4.0) -> float:
    """The tilt of the line between your wrists, like a wheel: right hand lower = turn right. -1..1."""
    if not body.visible:
        return 0.0
    dx, dy = body.offset("right_wrist", "left_wrist")
    if abs(dx) < 1e-6:
        return 0.0
    deg = math.degrees(math.atan2(dy, abs(dx)))           # > 0: right wrist lower (clockwise)
    if abs(deg) < deadzone:
        return 0.0
    return max(-1.0, min(1.0, (deg - math.copysign(deadzone, deg)) / (full_turn - deadzone)))


def hands_on_wheel(body: Body, above_hips=0.25) -> bool:
    """Both wrists held up between chest and head height (clearly above the hips, so arms hanging at rest don't
    count), roughly a wheel's width apart."""
    if not body.visible:
        return False
    apart = 0.3 < body.distance("left_wrist", "right_wrist") < 2.0
    height = all(body.below(f"{s}_wrist", "nose") and body.above(f"{s}_wrist", "hips", margin=above_hips)
                 for s in ("left", "right"))
    return apart and height


def knee_pedal(body: Body, side="right", full=0.3) -> float:
    """0..1: that knee lifted above the other knee; `full` torso lengths = pedal to the floor."""
    other = "left" if side == "right" else "right"
    lift = -body.offset(f"{side}_knee", f"{other}_knee")[1]
    return max(0.0, min(1.0, lift / full))


class Shifter:
    """One hand snapping forward (up in the image) or back (down) fast = gear up / gear down."""

    def __init__(self, side="right", fast=5.0, cooldown=0.5):
        self.side, self.fast, self.cd = side, fast, Cooldown(cooldown)
        self._prev_y = None

    def update(self, body: Body) -> list:
        if not body.visible:
            return []
        y = body.offset(f"{self.side}_wrist", "hips")[1]
        moved, self._prev_y = (y - self._prev_y) if self._prev_y is not None else 0.0, y
        if body.speed(f"{self.side}_wrist", 0.12) > self.fast and self.cd.fire(body.t):
            return ["shift_up"] if moved < 0 else ["shift_down"]
        return []
