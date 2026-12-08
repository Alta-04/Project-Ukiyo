"""Recipe: fighting-game moves (Tekken, Street Fighter, Mortal Kombat...) built only from the Ukiyo toolbox.
Copy what you need into a game script.

    fists = Punches()                     # a fast, straightening arm = a punch with that hand
    events = fists.update(body)           # once per frame: ["left_punch"] / ["right_punch"] / []
    feet = Kicks()                        # an ankle snapping up above the other knee = a kick with that leg
    events = feet.update(body)            # ["left_kick"] / ["right_kick"] / []
    guarding(body)                        # both wrists up in front of the face
    fireball(body)                        # both hands pushed out together at chest height (a "special")

Example (controller):

    fists, feet, special, guard = Punches(), Kicks(), Rising(), Held(0.2)

    @game.every_frame
    def fight(body):
        for e in fists.update(body) + feet.update(body):
            game.fire(e)
        game.set_state("guard", guard.update(guarding(body), body.t))   # held 0.2 s: pumping arms don't block
        if special.update(fireball(body)):
            game.fire("fireball")

    game.on("left_punch", press("X"));  game.on("right_punch", press("Y"))
    game.on("left_kick", press("A"));   game.on("right_kick", press("B"))
    game.on("fireball", press("RB"));   game.while_("guard", hold("LB"))
    game.left_stick(x="lean")            # lean to walk forward / back

Script imports for this example: from ukiyo_core import Ukiyo, press, hold, Held, Rising
Speeds are in torso lengths per second (body.speed). Raise `fast` if moves fire by accident, lower it if they miss.
Facing the camera, "left" is your own left hand / leg.
"""
try:
    from ukiyo_core import Body, Cooldown
except ImportError:                       # run straight from ai_kit/recipes: look next to the project root
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from ukiyo_core import Body, Cooldown


class Punches:
    def __init__(self, fast=7.0, straight=140, cooldown=0.25, window=0.12):
        self.fast = fast            # wrist speed that counts as a punch
        self.straight = straight    # elbow angle (degrees) the arm must reach: 180 = fully straight
        self.window = window        # speed measured over this many seconds
        self.cd = {"left": Cooldown(cooldown), "right": Cooldown(cooldown)}

    def update(self, body: Body) -> list:
        events = []
        for side in ("left", "right"):
            fast = body.speed(f"{side}_wrist", self.window) > self.fast
            straight = body.angle(f"{side}_shoulder", f"{side}_elbow", f"{side}_wrist") > self.straight
            if fast and straight and self.cd[side].fire(body.t):
                events.append(f"{side}_punch")
        return events


class Kicks:
    def __init__(self, fast=5.0, cooldown=0.4, window=0.15):
        self.fast, self.window = fast, window
        self.cd = {"left": Cooldown(cooldown), "right": Cooldown(cooldown)}

    def update(self, body: Body) -> list:
        events = []
        for side, other in (("left", "right"), ("right", "left")):
            up = body.above(f"{side}_ankle", f"{other}_knee")
            if up and body.speed(f"{side}_ankle", self.window) > self.fast and self.cd[side].fire(body.t):
                events.append(f"{side}_kick")
        return events


def guarding(body: Body, closeness=0.6) -> bool:
    """Both wrists near the face."""
    return body.distance("left_wrist", "nose") < closeness and body.distance("right_wrist", "nose") < closeness


def fireball(body: Body) -> bool:
    """Both arms straight out, hands together, between shoulder and hip height."""
    together = body.distance("left_wrist", "right_wrist") < 0.35
    straight = (body.angle("left_shoulder", "left_elbow", "left_wrist") > 140
                and body.angle("right_shoulder", "right_elbow", "right_wrist") > 140)
    chest = body.below("wrists", "shoulders") and body.above("wrists", "hips")
    return together and straight and chest
