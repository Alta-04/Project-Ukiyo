"""Ghost of Tsushima on a virtual Xbox controller (pure gamepad: no keyboard mixed in).

  A  jump (both knees up)          B  dodge (snap your hips sideways)       L3 sprint (run in place fast)
  X  light attack (swing one arm)  Y  heavy attack (swing both arms)        R3 crouch
  LB block (a wrist above your nose)                                         BACK focused hearing (hand to your ear)
  RB quickfire (right fist)        RT aim/fire (right open palm, held)       LT ready (left fist, held)
  START menu (victory, either hand)
  Stance wheel: show 1-5 fingers on your LEFT hand (RT + right stick).  Ranged wheel: 1-5 on your RIGHT hand (LT).
  D-pad: point up = standoff, left = horse, down = heal, right = gestures.
  Left stick: lean your shoulders = left/right, walk in place = forward.  Right stick: turn / nod your head.
Calibrate: hold BOTH hands as I-love-you for 1.5 s (or press c).  Quit: both hands thumbs down for 2 s (or q).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so `ukiyo_core` is found from this folder

from ukiyo_core import Ukiyo, press, hold

game = Ukiyo("Ghost of Tsushima", output="controller", preset="tsushima")
game.calibrate_gesture("ILoveYou", 1.5)         # Open_Palm / Closed_Fist are gameplay here, so not those
game.quit_gesture("Thumb_Down", 2.0)
game.ignore_jumps_while_running(True)           # running in place must not read as jumping


# ---- this game's own moves, built from the toolbox (swings, block, ear) ---------------------------------
class Swing:
    """One wrist swung fast = light attack; both wrists within 150 ms = heavy attack. Speeds are in torso lengths/s."""

    def __init__(self, fast=9.0, reset=3.0, window=0.15, simul=0.15, active_ratio=0.4):
        self.fast, self.reset, self.window, self.simul, self.active_ratio = fast, reset, window, simul, active_ratio
        self.armed = {"Left": True, "Right": True}
        self.pending = None                     # (hand, time) of a swing waiting to see if the other hand follows
        self.speed = {"Left": 0.0, "Right": 0.0}
        self.arm_active = False                 # an arm is moving fast: hold off the sticks meanwhile

    def update(self, body):
        now, events = body.t, []
        self.speed = {"Left": body.speed("left_wrist", self.window), "Right": body.speed("right_wrist", self.window)}
        self.arm_active = max(self.speed.values()) > self.fast * self.active_ratio
        for hand in self.armed:
            if not self.armed[hand] and self.speed[hand] < self.reset:
                self.armed[hand] = True
        fired = {hand: self.armed[hand] and self.speed[hand] > self.fast for hand in self.armed}
        for hand in fired:
            if fired[hand]:
                self.armed[hand] = False
        if fired["Left"] and fired["Right"]:
            events.append("heavy_attack")
            self.pending = None
        elif fired["Left"] or fired["Right"]:
            hand = "Left" if fired["Left"] else "Right"
            if self.pending and self.pending[0] != hand and now - self.pending[1] < self.simul:
                events.append("heavy_attack")
                self.pending = None
            else:
                self.pending = (hand, now)
        if self.pending and now - self.pending[1] >= self.simul:
            events.append("light_attack")
            self.pending = None
        return events


swing = Swing()


@game.every_frame
def own_moves(body):
    for event in swing.update(body):
        game.fire(event)                                                         # light_attack / heavy_attack
    game.set_state("arm_active", swing.arm_active)
    game.set_state("block", body.above("left_wrist", "nose") or body.above("right_wrist", "nose"))
    game.set_state("focused_hearing", body.distance("left_wrist", "left_ear") < 0.15
                   or body.distance("right_wrist", "right_ear") < 0.15)


# ---- controller ----------------------------------------------------------------------------------------
game.on_gesture("Either", "Victory", press("START"), needs="none")             # works before calibration

# sticks. The look/lean values freeze while an arm is mid-swing (a swing shakes your shoulders and head)
game.left_stick(x="lean", y="moving", freeze_while="arm_active", grace=0.25)
game.right_stick(x="head_turn", y="head_pitch", freeze_while="arm_active", grace=0.25)

game.while_("sprinting", hold("L3"))
game.while_("crouching", hold("R3"))
game.while_("block", hold("LB"))
game.while_("focused_hearing", hold("BACK"))

game.on("jump", press("A"))
game.on(["dodge_left", "dodge_right"], press("B"))
game.on("light_attack", press("X"))
game.on("heavy_attack", press("Y"))

game.on_gesture("Right", "Closed_Fist", press("RB"))                          # quickfire
game.while_gesture("Right", "Open_Palm", hold("RT"))                          # fire / aim
game.while_gesture("Left", "Closed_Fist", hold("LT"))                         # aim / ready

# radial menus: fingers -> RT/LT + right stick at a wedge. NOTE: the wedge order is a guess, check it in the game.
WEDGES = {1: 0, 2: 72, 3: 144, 4: 216, 5: 288}
game.finger_wheel("Left", trigger="right", stick="right", angles=WEDGES, hold_seconds=0.25)    # stance wheel
game.finger_wheel("Right", trigger="left", stick="right", angles=WEDGES, hold_seconds=0.25)    # ranged wheel

game.point(up=press("DPAD_UP"), left=press("DPAD_LEFT"), down=press("DPAD_DOWN"), right=press("DPAD_RIGHT"))

if __name__ == "__main__":
    sys.exit(game.run())
