"""Starter game: every body move Ukiyo knows, sent to your own game (any engine; Godot has a ready plugin).

Sends one message a frame to 127.0.0.1:5005 (what the plugin listens to):
  jump, dodge_left, dodge_right   true for a moment when you do it
  crouch, walking, sprinting       true while you do it
  lean, head_turn, head_pitch      -1..1 (lean and turn: + = right; pitch: + = looking up)
  left_hand, right_hand            the gesture each hand shows ("Open_Palm", "Victory", ... or "")
  calibrated                       true once you've calibrated
Add your own fields with game.field(...): see the Ukiyo AI kit's REFERENCE.md.
Calibrate: hold BOTH hands as an open palm for 1.5 s.  Quit: both hands as a fist for 2 s.
"""
__author__ = "Ukiyo"
__version__ = "1"

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so `ukiyo_core` is found from this folder

from ukiyo_core import Ukiyo

game = Ukiyo("Starter game", output="network", requires=1)       # port=5005 unless you change it here
game.calibrate_gesture("Open_Palm", 1.5)
game.quit_gesture("Closed_Fist", 2.0)
game.ignore_jumps_while_running(False)          # jumping while running counts; set True if steps trigger jumps

game.field("jump", event="jump", latch=0.3)     # latch: stays true 0.3 s so a lost message can't eat a jump
game.field("dodge_left", event="dodge_left", latch=0.3)
game.field("dodge_right", event="dodge_right", latch=0.3)
game.field("crouch", when="crouching")
game.field("walking", when="walking")
game.field("sprinting", when="sprinting")
game.field("lean", value="lean")
game.field("head_turn", value="head_turn")
game.field("head_pitch", value="head_pitch")
game.field("left_hand", gesture="Left", needs="none")       # hands work even before you calibrate
game.field("right_hand", gesture="Right", needs="none")
game.field("calibrated", when="calibrated", needs="none")

if __name__ == "__main__":
    sys.exit(game.run())
