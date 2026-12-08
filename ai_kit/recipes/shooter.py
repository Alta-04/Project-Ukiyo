"""Recipe: shooter moves (Halo, Doom, Call of Duty, Fortnite...) built only from the Ukiyo toolbox.
Copy what you need into a game script.

    gun = FingerGun("Right")              # a finger gun: index finger out = aiming, curl it (fist) = shoot
    events = gun.update(body)             # once per frame: ["shoot"] when the finger curls while aiming
    gun.aiming                            # True while the finger gun is held out
    arm_aiming(body, "right")             # the arm held straight out at shoulder height (aim down sights)
    reloading(body)                       # a hand on the opposite shoulder
    throw = Throw()                       # an overhead throw (grenade): events ["throw"]
    peek(body)                            # lean past a threshold: -1 = left, 0, 1 = right (Q / E)

Example (keyboard and mouse):

    gun, throw, reload_hand = FingerGun("Right"), Throw(), Rising()

    @game.every_frame
    def shooter(body):
        for e in gun.update(body) + throw.update(body):
            game.fire(e)
        if reload_hand.update(reloading(body)):          # the moment a hand reaches the other shoulder
            game.fire("reload")
        game.set_state("aim", arm_aiming(body, "right") or gun.aiming)
        game.set_state("peek_left", peek(body) < 0)
        game.set_state("peek_right", peek(body) > 0)

    game.on("shoot", press("mouse_left"));    game.while_("aim", hold("mouse_right"))
    game.on("reload", press("r"));            game.on("throw", press("g"))
    game.while_("peek_left", hold("q"));      game.while_("peek_right", hold("e"))
    game.while_("walking", hold("w"));        game.while_("sprinting", hold("w", "shift"))
    game.mouse(x="head_turn", y="-head_pitch", sensitivity=40)

game.on(...) listens for EVENTS (game.fire), game.while_(...) for STATES (game.set_state). Rising() turns a state
into the one moment it starts, as for reload above.
"""
try:
    from ukiyo_core import Body, Cooldown, Rising
except ImportError:                       # run straight from ai_kit/recipes: look next to the project root
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from ukiyo_core import Body, Cooldown, Rising


class FingerGun:
    """Index finger out (1 finger) = aiming. Curling it to a fist while aiming = one shot."""

    def __init__(self, hand="Right", cooldown=0.15):
        self.hand, self.cd = hand, Cooldown(cooldown)
        self.aiming = False
        self._was_aiming_at = float("-inf")

    def update(self, body: Body) -> list:
        fingers = body.hands.fingers[self.hand] if body.hands else None
        self.aiming = fingers == 1
        if self.aiming:
            self._was_aiming_at = body.t
        curled = fingers == 0 and body.t - self._was_aiming_at < 0.3      # was aiming a moment ago
        if curled and self.cd.fire(body.t):
            self._was_aiming_at = float("-inf")                          # one shot per curl
            return ["shoot"]
        return []


def arm_aiming(body: Body, side="right", straight=150, height=0.35) -> bool:
    """That arm straight, wrist within `height` torso lengths of shoulder height."""
    s = side.lower()
    level = abs(body.offset(f"{s}_wrist", f"{s}_shoulder")[1]) < height
    return body.visible and level and body.angle(f"{s}_shoulder", f"{s}_elbow", f"{s}_wrist") > straight


def reloading(body: Body, closeness=0.35) -> bool:
    """A hand on the OPPOSITE shoulder (reaching for ammo across the chest). A hand at your own hip is how arms
    rest, so that would fire all the time."""
    return (body.distance("left_wrist", "right_shoulder") < closeness
            or body.distance("right_wrist", "left_shoulder") < closeness)


class Throw:
    """A wrist moving fast while above the head = a throw."""

    def __init__(self, fast=6.0, cooldown=0.8):
        self.fast, self.cd = fast, Cooldown(cooldown)

    def update(self, body: Body) -> list:
        for s in ("left", "right"):
            if body.above(f"{s}_wrist", "nose", margin=0.2) and body.speed(f"{s}_wrist") > self.fast and self.cd.fire(body.t):
                return ["throw"]
        return []


def peek(body: Body, threshold=0.5) -> int:
    """Lean (the core's -1..1 shoulder lean) past `threshold`: -1 left, 1 right, else 0."""
    lean = body.moves.lean if body.moves else 0.0
    return -1 if lean < -threshold else (1 if lean > threshold else 0)
