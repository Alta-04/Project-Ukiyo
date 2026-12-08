"""Recipe: archery (Skyrim, Horizon, Tomb Raider, Hunt...) built only from the Ukiyo toolbox.
Copy what you need into a game script.

    bow = Bow()                           # one arm held out straight (the bow), the other hand pulled back to the face
    events = bow.update(body)             # once per frame: ["draw"] when the draw starts, ["loose"] when you let go
    bow.drawing                           # True while the string is pulled
    bow.held                              # seconds the string has been held (charged shots)
    bow.aim                               # (x, y) -1..1: where the bow arm points, for fine aiming with a stick

Example (controller; aim with LT, fire with RT):

    bow = Bow()

    @game.every_frame
    def archery(body):
        for e in bow.update(body):
            game.fire(e)
        game.set_state("drawing", bow.drawing)
        game.set_analog("bow_x", bow.aim[0] * 0.4)
        game.set_analog("bow_y", bow.aim[1] * 0.4)

    game.while_("drawing", hold("LT", "RT"))             # aim + pull while drawn; letting go fires
    game.right_stick(x="bow_x", y="bow_y")

Many games fire when the button is RELEASED, which is exactly what holding while "drawing" gives you.
For a keyboard game use hold("mouse_right", "mouse_left") instead.
Either arm can be the bow arm (left-handed archers too).
"""
try:
    from ukiyo_core import Body, Held
except ImportError:                       # run straight from ai_kit/recipes: look next to the project root
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from ukiyo_core import Body, Held


class Bow:
    def __init__(self, straight=150, anchor=0.45, settle=0.15):
        self.straight = straight    # bow arm elbow angle (180 = fully straight)
        self.anchor = anchor        # draw hand within this many torso lengths of the face = string pulled
        self._ready = Held(settle)  # the pose must hold this long, so a passing arm doesn't count
        self.drawing, self.bow_side, self.held, self._since = False, None, 0.0, None
        self.aim = (0.0, 0.0)

    def _pose(self, body: Body):
        for bow_side, hand in (("left", "right"), ("right", "left")):
            straight = body.angle(f"{bow_side}_shoulder", f"{bow_side}_elbow", f"{bow_side}_wrist") > self.straight
            pulled = body.distance(f"{hand}_wrist", "nose") < self.anchor
            if body.visible and straight and pulled:
                return bow_side
        return None

    def update(self, body: Body) -> list:
        side = self._pose(body)
        ready = self._ready.update(side is not None, body.t)
        events = []
        if ready and not self.drawing:
            self.drawing, self.bow_side, self._since = True, side, body.t
            events.append("draw")
        elif not ready and self.drawing:
            self.drawing = False
            events.append("loose")
        self.held = body.t - self._since if self.drawing else 0.0
        if self.drawing and body.visible:
            dx, dy = body.offset(f"{self.bow_side}_wrist", f"{self.bow_side}_shoulder")
            reach = max(abs(dx), 1e-6)
            self.aim = (0.0, max(-1.0, min(1.0, -dy / reach)))       # up / down from the arm's tilt
        else:
            self.aim = (0.0, 0.0)
        return events
