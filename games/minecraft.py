"""Minecraft (Java or Bedrock on Windows): keyboard and mouse.

  walk in place = W        run in place = Ctrl+W        crouch = Shift        jump = Space
  turn your head = look left/right        nod = look up/down
  Either hand:  fist = left click (hold)   open palm = right click (hold)   thumb up = E (inventory)
                victory = Q (drop)         pointing up = F (swap hands)
  Recorded gestures (optional):  claw = fly (double-tap Space, Creative)   cross = scroll the hotbar
Calibrate: hold BOTH hands as I-love-you for 1.5 s (or press c).  Quit: both hands thumbs down for 2 s (or q).
Click into the Minecraft window after calibrating; the mouse and keys go to whatever window has focus.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so `ukiyo_core` is found from this folder

from ukiyo_core import Ukiyo, press, hold

game = Ukiyo("Minecraft", output="keyboard", preset="minecraft")
game.calibrate_gesture("ILoveYou", 1.5)         # the old Minecraft script only had the c / q keys
game.quit_gesture("Thumb_Down", 2.0)
game.ignore_jumps_while_running(False)          # jumping while you walk forward is normal here
game.debounce_gestures()                        # steadier gestures: a fist holds a mouse button
game.needs_gestures("claw", "cross", optional=True)

# movement
game.while_("walking", hold("w"), needs="calibrated")
game.while_("sprinting", hold("w", "ctrl"), needs="calibrated")
game.while_("crouching", hold("shift"), needs="calibrated")
game.on("jump", press("space"), latch=0.4, needs="calibrated")

# look around with your head: turn = mouse left/right, nod = mouse up/down
game.mouse(x="head_turn", y="-head_pitch", sensitivity=60)

# hands: the same on either hand
for hand in ("Left", "Right"):
    game.while_gesture(hand, "Closed_Fist", hold("mouse_left"), needs="calibrated")
    game.while_gesture(hand, "Open_Palm", hold("mouse_right"), needs="calibrated")
    game.on_gesture(hand, "Thumb_Up", press("e"), needs="calibrated")
    game.on_gesture(hand, "Victory", press("q"), needs="calibrated")
    game.on_gesture(hand, "Pointing_Up", press("f"), needs="calibrated")

# your own recorded gestures
game.on_gesture("Either", "claw", press("space", double=True), needs="calibrated")      # fly (Creative)
game.while_gesture("Either", "cross", hold("wheel_up", repeat=0.18), needs="calibrated")  # hotbar

if __name__ == "__main__":
    sys.exit(game.run())
