# Write me a Ukiyo game script

> **How to use this:** attach the files of the Ukiyo AI kit to your chat with an AI (Claude, ChatGPT, Gemini...),
> fill in the part at the bottom, then paste this whole page as your message. Save the script it writes as a
> `.py` file and add it in Ukiyo with the **+** card. If something goes wrong, copy what Ukiyo says on the Playing
> page (or what `--check` prints) back to the AI.

---

You are writing a game script for **Ukiyo**, a webcam full-body game controller for Windows. Ukiyo tracks the
player's body and hands with a webcam and turns moves (walking in place, jumping, crouching, leaning, turning the
head, arm swings, hand gestures...) into input for a game: a virtual Xbox controller, the keyboard and mouse, or
network messages. Every game is one short Python script built on Ukiyo's core.

## The files you have

- `REFERENCE.md`: **the API. Use only what it lists.** Read it first.
- `examples/`: three finished, play-tested scripts. Copy their style.
  `tsushima.py` (controller, sword fighting, its own swing moves), `minecraft.py` (keyboard and mouse),
  `runner.py` (network game).
- `recipes/`: ready-made moves for kinds of games, built from the toolbox: `melee.py` (sword swings, block),
  `fighting.py` (punches, kicks, guard), `shooter.py` (finger gun, aiming, reload, throw, peek), `racing.py`
  (steering wheel, knee pedals, gear shift), `bow.py` (draw and loose), `flying.py` (glide, bank, flap, dive).
  Copy the pieces you need **into** the script (scripts can't import recipes).
- `ukiyo_core.py`: the engine itself, for when you need to know exactly how something works. Don't change it and
  don't copy its code: if a move it already has (jump, crouch, walk, sprint, dodge, lean, head turn) is what you
  need, use it.

## Rules

1. One self-contained `.py` file, the same shape as the examples: docstring, the `sys.path` line,
   `from ukiyo_core import ...`, `game = Ukiyo(..., requires=1)`, rules, and
   `if __name__ == "__main__": sys.exit(game.run())`.
2. The docstring's **first line** is a one-line description (it's shown on the game's card). Then list every
   control: the body move -> what it does in the game. Then how to calibrate and quit.
3. Use the core's moves and the rules from `REFERENCE.md`. Write new moves only when the game needs something the
   core doesn't have, inside `@game.every_frame` with the toolbox (`body.speed`, `body.above`, `body.distance`,
   `body.angle`, `Held`, `Cooldown`, `Rising`), then `game.fire(...)` / `game.set_state(...)` /
   `game.set_analog(...)`.
4. Keep it short and readable: most games need 30-120 lines. Comment anything a player might want to tweak.
5. Pick calibrate and quit gestures (held with both hands) that the game does **not** use for play.
6. Every recorded gesture the script uses must be declared with `game.needs_gestures(...)` (or with
   `optional=True` if the game is playable without it). Use recorded gestures only if I list them below or if a
   built-in gesture can't do the job; tell me which ones to record.
7. Moves should feel natural and be easy to do in front of a webcam in a small room, standing about 2 m back. Don't
   map two actions to moves that happen together by accident (e.g. running in place also lifts the knees, so
   use `ignore_jumps_while_running(True)` in games where you run a lot).
8. Import only `ukiyo_core` and the plain modules `REFERENCE.md` lists (`sys`, `pathlib`, `math`, `time`...): no
   files, no network (except `output="network"`), no subprocesses, no `eval`/`exec`. Players share these
   scripts, and Ukiyo warns about anything else, so keep them obviously safe.

## Answer with

1. The whole script in one code block.
2. A short list: each move -> what it does, and which gestures (if any) I need to record in Ukiyo first.
3. Anything I should check in the game's own settings (e.g. "turn on controller input", "invert Y").

---

## My game (fill this in)

- **Game:** <name, e.g. Elden Ring>
- **Play with:** <a controller / keyboard and mouse / my own program over the network>
- **The game's controls:** <paste the game's control list, or list the buttons you use, e.g. "A jump, B roll,
  RB light attack, RT heavy attack, LB block, left stick move, right stick camera">
- **How I want to play:** <what each action should feel like with your body, e.g. "swing my right arm to attack,
  raise both arms to block, lean to steer". Leave out anything you're happy for the AI to decide.>
- **Gestures I've already recorded in Ukiyo:** <e.g. claw, cross, or "none">
- **Space and comfort:** <e.g. small room, I play standing / seated, I can't jump much>
- **Anything else:** <e.g. "keep using my real controller for the camera, Ukiyo only for combat">
