"""Ukiyo's layers used directly, without a game script.

Stand back so your whole body is in view. It calibrates after 3 seconds (stand still), then prints every move and
hand gesture, and sends the moves as JSON to 127.0.0.1:5005 (what an engine would listen to). Ctrl+C stops it.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # ukiyo_core.py is one folder up

import ukiyo_core as u

camera = u.Camera(0, fast=True)            # layer 1: the webcam, 60 fps MJPG on its own thread
tracker = u.Tracker()                      # layer 1: MediaPipe body + hands -> a Frame per image
moves = u.Moves()                          # layer 2: walk, sprint, jump, crouch, dodge, lean, head turn/tilt
hands = u.Hands(custom=u.load_gestures(u.GestureStore().names()))   # layer 3: built-in + your recorded gestures
body = u.Body(moves, hands)                # layer 4: building blocks for your own moves
both_up = u.Held(0.3)                      # layer 4: true once both wrists have been above the nose for 0.3 s
network = u.Network()                      # layer 5: UDP JSON to 127.0.0.1:5005

start = time.time()
try:
    while True:
        image = camera.read()
        if image is None:
            print("the camera stopped")
            break
        frame = tracker.process(image)
        body.update(frame)
        if not moves.calibrated and time.time() - start > 3 and moves.calibrate():
            body.calibrate(moves.b)
            print("calibrated")
        for event in moves.update(frame) + hands.update(frame):
            print(event)                                   # jump, crouch_start, Right.Open_Palm, Left.fingers:3 ...
        hands_up = body.visible and body.above("left_wrist", "nose") and body.above("right_wrist", "nose")
        if both_up.update(hands_up, body.t):
            print("both hands up")                         # a move of your own, made with the toolbox
        network.send({**moves.values(), "hands_up": bool(hands_up),
                      "left_hand": hands.gesture["Left"] or "", "right_hand": hands.gesture["Right"] or ""})
except KeyboardInterrupt:
    pass
finally:
    network.release_all()
    network.close()
    tracker.close()
    camera.release()
