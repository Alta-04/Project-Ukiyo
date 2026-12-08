"""Recipe: sword / melee moves built only from the Ukiyo toolbox.  Copy what you need into a game script.

    swing  = Swing()                      # one wrist swung fast = light attack, both wrists together = heavy attack
    events = swing.update(body)           # call once per frame; returns ["light_attack"] / ["heavy_attack"] / []
    swing.arm_active                      # True while an arm is moving fast (use it to hold off block / head look)

    blocking(body)                        # either wrist above the nose
    ear_cupped(body)                      # either wrist next to its own ear ("focused hearing")

These are the Ghost of Tsushima moves, numbers unchanged. Change the speeds to make them easier or harder.
"""
try:
    from ukiyo_core import Body
except ImportError:                       # run straight from ai_kit/recipes: look next to the project root
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from ukiyo_core import Body


class Swing:
    def __init__(self, fast=9.0, reset=3.0, window=0.15, simul=0.15, active_ratio=0.4):
        self.fast = fast            # torso lengths per second that counts as a swing
        self.reset = reset          # the wrist must slow below this before it can swing again
        self.window = window        # speed is measured over this many seconds
        self.simul = simul          # the other wrist within this long = one heavy attack, not two light ones
        self.active_ratio = active_ratio
        self.armed = {"Left": True, "Right": True}
        self.pending = None         # (hand, time) of a swing waiting to see if the other hand follows
        self.speed = {"Left": 0.0, "Right": 0.0}
        self.arm_active = False
        self.last_hand = None       # which hand made the last light attack

    def update(self, body: Body) -> list:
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
            self.last_hand = self.pending[0]
            events.append("light_attack")
            self.pending = None
        return events


def blocking(body: Body) -> bool:
    return body.above("left_wrist", "nose") or body.above("right_wrist", "nose")


def ear_cupped(body: Body, closeness=0.15) -> bool:
    return (body.distance("left_wrist", "left_ear") < closeness
            or body.distance("right_wrist", "right_ear") < closeness)


# ---------------------------------------------------------------------------------------------------
# Try it live:   .venv\Scripts\python.exe ai_kit\recipes\melee.py
# Calibrates by itself (stand still, whole body in view; press c to redo), then swing an arm, swing both arms
# together, raise a wrist above your nose, cup a hand to your ear.
# ---------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    import time
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import cv2
    import ukiyo_core as core

    cam = core.Camera(fast=True)
    if not cam.opened:
        sys.exit(core.NO_CAMERA_HELP)
    tracker = core.Tracker(async_gestures=True)
    moves, body, swing = core.Moves(), core.Body(), Swing()
    log, ready_since, announced, hold = [], None, False, {"block": False, "ear": False}
    print("Stand still, whole body in view. It calibrates after ~4 s (c = again). q or Esc quits.")
    try:
        while True:
            image = cam.read()
            if image is None:
                sys.exit("The camera stopped sending frames.")
            frame = tracker.process(image)
            now = time.perf_counter()
            key = cv2.waitKey(1) & 0xFF
            core.draw_frame(image, frame)
            note = ""
            if frame.pose:
                moves.update(frame)
                if not moves.calibrated:
                    if core._full_body(frame.pose):
                        ready_since = ready_since or now
                        note = f"Stand still - calibrating in {max(4.0 - (now - ready_since), 0):.0f}"
                        if now - ready_since >= 4.0:
                            moves.calibrate()
                    else:
                        ready_since, note = None, "Step back: hips and knees must be visible"
                if key == ord("c"):
                    moves.calibrate()
                if moves.calibrated:
                    if not announced or key == ord("c"):
                        body.calibrate(moves.b)
                        announced = True
                        log.append((now, "-- calibrated --"))
                    body.update(frame)
                    for e in swing.update(body):
                        log.append((now, e + (f" ({swing.last_hand})" if e == "light_attack" else "")))
                        print(f"{frame.t:7.2f}s  {log[-1][1]}")
                    for name, on in (("block", blocking(body)), ("ear", ear_cupped(body))):
                        if on != hold[name]:
                            hold[name] = on
                            log.append((now, f"{name} {'on' if on else 'off'}"))
                    h = 28
                    for text in (f"left wrist  {swing.speed['Left']:5.1f} torso/s", f"right wrist {swing.speed['Right']:5.1f} torso/s",
                                 f"arm active  {swing.arm_active}", f"block {hold['block']}   ear {hold['ear']}"):
                        cv2.putText(image, text, (10, 70 + h), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
                        h += 20
            core.draw_moves(image, moves, log, now, note)
            cv2.imshow("Ukiyo - melee recipe", image)
            if key in (ord("q"), 27):
                break
    finally:
        cam.release()
        tracker.close()
        cv2.destroyAllWindows()
