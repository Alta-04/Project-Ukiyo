"""Recipe: flying and gliding (Zelda paraglider, flight sims, Spider-Man swinging, bird games...) built only from the
Ukiyo toolbox. Copy what you need into a game script.

    wings_out(body)                       # both arms spread wide at about shoulder height
    bank(body)                            # -1..1: tilt of your spread arms (right arm lower = bank right)
    flaps = Flap()                        # both arms swept down fast together: events ["flap"]
    diving(body)                          # hands together pointing down, below the hips (dive)

Example (controller):

    flaps = Flap()

    @game.every_frame
    def fly(body):
        game.set_state("glide", wings_out(body))
        game.set_state("dive", diving(body))
        game.set_analog("bank", bank(body) if wings_out(body) else 0.0)
        for e in flaps.update(body):
            game.fire(e)

    game.left_stick(x="bank", y="-head_pitch")           # nod down to pitch the nose down
    game.while_("glide", hold("A"))
    game.on("flap", press("A"))
    game.while_("dive", hold("B"))
"""
import math

try:
    from ukiyo_core import Body, Cooldown
except ImportError:                       # run straight from ai_kit/recipes: look next to the project root
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from ukiyo_core import Body, Cooldown


def wings_out(body: Body, width=1.6, height=0.45) -> bool:
    """Wrists far apart (in torso lengths) and both near shoulder height."""
    if not body.visible:
        return False
    wide = body.distance("left_wrist", "right_wrist") > width
    level = all(abs(body.offset(f"{s}_wrist", f"{s}_shoulder")[1]) < height for s in ("left", "right"))
    return wide and level


def bank(body: Body, full=35.0) -> float:
    """Tilt of the line between your wrists: right wrist lower = bank right. -1..1."""
    if not body.visible:
        return 0.0
    dx, dy = body.offset("right_wrist", "left_wrist")
    if abs(dx) < 1e-6:
        return 0.0
    return max(-1.0, min(1.0, math.degrees(math.atan2(dy, abs(dx))) / full))


class Flap:
    """Both wrists moving fast at the same time, ending lower than they started = one flap."""

    def __init__(self, fast=4.0, cooldown=0.4):
        self.fast, self.cd = fast, Cooldown(cooldown)
        self._prev = None

    def update(self, body: Body) -> list:
        if not body.visible:
            self._prev = None
            return []
        y = (body.offset("left_wrist", "shoulders")[1] + body.offset("right_wrist", "shoulders")[1]) / 2
        down = self._prev is not None and y > self._prev
        self._prev = y
        both_fast = body.speed("left_wrist") > self.fast and body.speed("right_wrist") > self.fast
        if both_fast and down and self.cd.fire(body.t):
            return ["flap"]
        return []


def diving(body: Body, together=0.4) -> bool:
    """Hands pressed together, pointing down below the hips (a diver's pose). Arms simply hanging don't count:
    resting hands are further apart."""
    return (body.below("left_wrist", "hips") and body.below("right_wrist", "hips")
            and body.distance("left_wrist", "right_wrist") < together)
