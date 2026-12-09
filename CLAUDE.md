# Project Ukiyo — Master Plan & Working Guide

> Single source of truth. Claude Code: read this whole file first. Follow the layer order.
> Ask Roger before deleting anything. `legacy/` is the reference and is read-only.

> **Status (2026-12-08):** Roger reset the project to a much simpler design (below).
> The earlier profile/engine/app build (Phases 0–7) is **not deleted from history**:
> `git checkout full-app-backup` brings it back, and pieces are copied from it where noted.
> All layers (0-11) built. Roger has played Tsushima with it and most things work; he chose to skip the remaining
> live tests. **Release prep (2026-12-09):** public name "Project Ukiyo" (the app window says "Ukiyo"), by Roger E,
> contact email only in COMMERCIAL.md and SECURITY.md (Roger's call). Licence decided: GPL-3.0-only + paid commercial licence (dual licensing), with
> section-7 permissions/terms in `NOTICE.md` (game scripts any licence, examples copyable, programs that only talk to
> Ukiyo are separate; keep the credit, mark changes, no rights to the names), `CLA.md` for contributors, Godot plugin
> MIT. Legal/docs: README, NOTICE, COMMERCIAL, TRADEMARKS, CLA, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, PRIVACY,
> DISCLAIMER, CHANGELOG, docs/ (INSTALL, HOW-IT-IS-BUILT, LICENSING-FAQ, FAQ, RELEASING). Public repos planned:
> `project-ukiyo` (fresh history, no `legacy/`) + `ukiyo-community`; the private repo stays untouched. Pending:
> creating those repos on github.com/Alta-04 (Roger's OK; `DEFAULT_COMMUNITY_URL` already points at
> Alta-04/ukiyo-community).

---

## 1. What Ukiyo is

A webcam full-body game controller for developers who are also gamers and like to experiment.
OpenCV + MediaPipe track the body and hands; moves (walk, sprint, jump, crouch, dodge, lean,
head turn, swings, hand gestures…) become game input: keyboard/mouse, a virtual Xbox pad, or
network messages to Godot. It supplements a controller, it does not replace it.

**The app's one job:** open Ukiyo -> click a game card -> play with your body.

Each game is **one short Python script** on top of a shared core. Players write their own scripts
with an AI's help (Ukiyo gives them an "AI kit"), add them with a **+**, and share them.

Owner: Roger (solo dev, works with Claude). Windows is the game platform.

## 2. Folder layout

```
Project-Ukiyo/
  legacy/          Roger's original scripts: THE REFERENCE. Read-only.
  ukiyo_core.py    the shared engine (camera, tracking, common moves, hands, toolbox, outputs, overlay)
  launcher.py      the app window (game cards, +, Play/Stop, gestures, AI kit, community, developers)
  ui/              the window's page: index.html, app.js, style.css, overlay.html, bundled OFL fonts
  games/           minecraft.py, tsushima.py, runner.py + anything the player adds (the packaged app shows only
                   Tsushima and Minecraft: the runner is a developer demo, kept in the source and the AI kit)
  gestures/        recorded custom hand poses (.json, hand-shape numbers only, never images)
  ai_kit/          PROMPT.md, REFERENCE.md (the script API), recipes/ -> kit built by launcher.py
                   (+ ukiyo_core.py and the three games as examples/), as a .zip or a folder
  dev_kit/         Developers (beta) download: README (the layers), examples/ (use_the_layers.py, listen.py),
                   requirements.txt; launcher.py adds ukiyo_core.py, the starter and the Godot folder (no runner)
  community_template/  starter files for the public community repo: README (rules + disclaimer), index.json,
                   tools/build_index.py (writes/checks the list), .github/workflows/check.yml
  godot/           Godot plugin addons/ukiyo (UDP JSON on 127.0.0.1:5005 -> signals, values, Input Map actions),
                   godot_starter.py (the script that sends every move), demo.tscn, runner/ (the 3D runner)
  packaging/       build.py + ukiyo.spec -> dist/Ukiyo-<version>-windows.zip (a folder: Ukiyo.exe + _internal,
                   PyInstaller), pinned build requirements, release/README.txt, icon, notices tool
  models/          downloaded MediaPipe models (gitignored)
  recordings/      landmark recordings (gitignored)
  user/            local settings (gitignored)
```

## 3. The three pieces

**`ukiyo_core.py` — only what every game shares** (legacy layers 1, 2a, 2b, 4)
- Camera + tracking: webcam on its own thread, 60 fps MJPG, MediaPipe Tasks (body + hands).
- Common moves: walk, sprint, jump, crouch, dodge left/right, lean, head turn and tilt.
- Hands: built-in gestures, custom gestures, finger count, pointing, two-hand hold (calibrate/quit).
- Toolbox for writing new moves: `body.speed/above/distance/angle(...)`, `Held`, `Cooldown`, `Rising`.
- Outputs: keyboard/mouse, Xbox pad, network (UDP JSON to 127.0.0.1:5005).
- Overlay: camera feed, active moves, current gesture + match %, FPS.
- Safety: release every key/button on stop or crash.

**Game scripts — one game's playstyle.** Rules connecting moves to inputs
(`game.on`, `game.while_`, `game.on_gesture`, sticks), that game's own moves written with the
toolbox (Tsushima swings/block/hearing/stance wheel), its calibrate/quit gestures,
`game.needs_gestures(...)`. Example:

```python
from ukiyo_core import Ukiyo, press, hold
game = Ukiyo(name="Ghost of Tsushima", output="controller")
game.calibrate_gesture("ILoveYou"); game.quit_gesture("Thumb_Down")
game.ignore_jumps_while_running()
game.on("jump", press("A")); game.on("dodge", press("B"))
game.while_("block", hold("LB"))
game.left_stick(x="lean", y="walking"); game.right_stick(x="head_turn", y="head_pitch")
game.run()
```

**AI kit** — everything an AI needs to write a script: the core + the three games as worked
examples, recipes per game type (melee, fighting, shooter, racing, bow, flying), and
`PROMPT.md` (rules: use the core, keep scripts short, list your gestures) with a fill-in section
for the player's game and controls.

**Custom gestures** work exactly like built-ins: `game.on_gesture("Right", "claw", press("Y"))`.
Recorded in the launcher (hold a pose ~3 s, ~60 snapshots, normalised so position/size don't
matter, Strict/Loose slider, live match %). Checked before built-ins. Poses only, not motions.
Everyone records their own copy; scripts declare `needs_gestures("claw")` and the launcher
offers to record missing ones. Reuse the recorder from `git show full-app-backup:ukiyo/...`.

## 4. App sections

Games (cards + **+ card** that imports a `.py`; a card can be renamed: `names` in user settings, the script
is untouched) · Gestures · Make your own (AI kit) · Community (scripts from a public GitHub repo, disclaimer on
top) · Developers (**beta**, Roger's call: "just give them the Ukiyo code": save Ukiyo's code with a layer guide to build
a game in any engine, plus the starter game that sends every move over UDP; Godot plugin inside the download) ·
Settings.

**While playing (Roger's call):** the small always-on-top overlay shows your camera with the skeleton; its Camera
button hides/shows it (`overlay_camera`, remembered). The game sends a 384 px JPEG ~12x a second through its stdout
pipe (`@ukiyo` `feed` event, `UKIYO_FEED`, `feed on/off` command); it never leaves the PC. The big OpenCV camera
window is off by default (`camera_window` in Settings).

**Warnings (Roger's decision: developers get full power + a disclaimer):**
- Community: "Scripts are made by other people and can contain malicious code. Review them
  yourself or with an AI. Use at your own risk."
- First run of any imported script: same message + "online games with anti-cheat may flag
  virtual input", with a "don't show again" box.
- Licence: GPL-3.0-only + commercial (see `NOTICE.md`); keep the docs' legal claims true to the code (what goes
  online is listed in `PRIVACY.md`: update it if the app ever contacts anything new).

**Card artwork (Roger's decision):** your own picture (`games/<id>.png|jpg|webp` or picked in the app) >
a cover looked up by the game's title (Steam store search, no key; or SteamGridDB with the player's OWN key)
> ink art drawn from the title. Looked-up covers live only in `user/covers/` on the player's PC: never ship
them, put them in the repo or community scripts, or use them in Ukiyo's branding. Only the title is sent.
Setting to turn lookups off. A spin-off match ("Minecraft Dungeons" for "Minecraft") is rejected on purpose.
Credit line: "Game names and artwork belong to their respective owners."

## 5. Ground rules

- **Core commands are frozen once released.** Add new ones; never change existing ones.
  Scripts declare the core version they need; the launcher warns if too old.
- Scripts run as a **separate process**: a crash can't take the launcher down. One game at a time
  (one webcam). Launcher can force-stop.
- Frames never leave the device. Gesture files hold numbers only.
- Never bundle MediaPipe `.task` models (download on first run, with Roger's OK) or a driver
  installer. Don't use the "ViGEm" name in the app's UI or branding (the docs may name it factually). The app may
  link the driver's official release page only (`LINKS["driver"]`, github.com/nefarius; never a third-party
  download site). Gamepad output stays swappable and a missing driver gives a clear message, never a crash.
- Don't copy detectors into game scripts; improve them once in the core.
- Detector behaviour changes get their own commit labelled "DETECTOR CHANGE".
- `ai_kit/REFERENCE.md` is the public script API: keep it in step with the core (every `game.` call it
  names must exist). Test any script without a game: `ukiyo_core.py --check FILE` (made-up moves, no
  camera, nothing sent) and `--try FILE` (camera, but only prints what it would press). `--scan FILE` reads it
  without running it and lists what's worth a look (`scan_script`, a heuristic: never call a script "safe").
- Community (Roger's call: it runs itself, he won't moderate): players Share from the app (copies the script, opens
  the repo's issue form); `tools/robot.py` in the community repo lists it under `scripts/<github name>/` (id
  `<name>_by_<github name>`), and 3 reports hide one. The job that runs a shared script never has write access.
  The list is `index.json` (schema 1) with a sha256 per script; the launcher refuses a download that
  doesn't match, asks before installing a flagged script, keeps the old copy on update (user/removed_games), and
  installs as imported + untrusted (first-play warning). List addresses: https, http only on this PC, or a local
  folder. Never run a community script to inspect it.
- Publishing: nothing is pushed or made public without Roger's OK. `legacy/` (hand photos) never goes public.

## 6. Hard-won learnings (do not regress)

- mediapipe >= 1.0.1 removed `mp.solutions` — use the **Tasks API** only.
- `opencv-python` and `opencv-contrib-python` must not both be installed.
- pydirectinput needs `PAUSE = 0`; taps must be held ~60–70 ms on a background thread.
- Jump detection uses the **raw per-frame knee delta** — smoothing makes fast jumps miss.
- **Sprint = knees taking turns** (alternation), works on toes — this is the Tsushima v4 mechanism
  Roger confirmed works. **Ignore jumps while walking/running** (Tsushima, shooters).
- Sprint arm-swing threshold works best at the hip-to-shoulder midpoint.
- Direction/camera freeze and block/hearing/throw are suppressed while an arm is mid-swing.
- Calibrate/quit are hands-free two-hand held gestures (keys can't reach the OpenCV window once a
  game has focus). Per-game gestures: Runner/Minecraft calibrate Open_Palm, quit Closed_Fist;
  Tsushima calibrate ILoveYou, quit Thumb_Down (Open_Palm/Closed_Fist are gameplay there).
- Camera: ask for 60 fps MJPG and read frames on their own thread.
- MediaPipe sometimes labels both hands "Right": the tracker relabels a same-side pair by position (mirrored image:
  further right = player's right). Show a recorded-gesture match per hand (`Hands.recorded_match`), not per side.
- A recorded gesture must match the outline AND each finger's 3D bend (`finger_bends`): a claw curls towards the camera,
  so from the front it can have an open hand's outline (claw ~155 degrees, open palm ~15).
- Godot/Jolt: crouch by resizing CapsuleShape3D height, never by scaling the node.
- Godot: connect the Ukiyo autoload's signals to methods, not lambdas: a lambda outlives a reloaded scene and
  fires twice. Network fields are true/false, numbers (`value=`) or gesture text (`gesture=`); the plugin
  presses an Input Map action named like a true/false field.
- Stability over polish near deadlines. Build and validate each move separately, then integrate.

### Tsushima control scheme (preserve exactly)
```
A Jump (symmetric knee rise)      B Dash/Dodge (lateral hip snap)
X Quick attack (fast one-wrist swing)   Y Heavy attack (both wrists within ~150 ms)
LB Block (either wrist above head)      RB Quickfire (right Closed_Fist tap)
RT hold Fire/aim (right Open_Palm)      LT hold Aim (left Closed_Fist)
RT+stick Stance wheel (left hand 1–5 fingers -> hold RT, point stick at wedge)
L3 Sprint   R3 Crouch (hip+knee drop)   Back Focused hearing (wrist near same-side ear)
Start Menu (Victory)   D-pad Up=Standoff Left=Horse Down=Heal Right=Gestures (point direction)
Left stick: X = shoulder lean vs hip centre, Y = forward when walking/sprinting
Right stick: X = head turn (nose vs shoulder centre), Y = head pitch (nose vs ear centre)
```
CAVEAT: stance-wheel wedge order (`STANCE_ANGLES`/`RANGED_ANGLES`) is a guess; needs Roger's eyes
on the real in-game menu.

### Which legacy files are the source of truth
| Game | File |
|---|---|
| Minecraft | `legacy/ukiyo_minecraft.py`, `legacy/mapping_profiles/minecraft.json`, `legacy/ukiyo_layer4_output.py` |
| Tsushima (pure gamepad) | `legacy/ukiyo_tsushima_bridge_v3.py` + `legacy/ukiyo_layer4_gamepad.py`; sprint idea from `legacy/Ukiyo Tsushima/ukiyo_tsushima_bridge_v4.py` (no keyboard hybrid) |
| Godot runner | `legacy/ukiyo_runner_bridge_ver_2.py` + `legacy/ukiyo-runner-3d (16).zip` |
| pygame runner demo | `legacy/demo1_runner.py` |
| HUD reference | `legacy/ukiyo_hud_full (1).py` |
| Layer 2a pieces | `legacy/ukiyo_layer2a_*.py` (final walk/sprint versions) |
| Layer 2b gestures | `legacy/Ukiyo_layer2b_*.py` |
Not used: Tsushima controller+keyboard hybrids, `ukiyo_tsushima_keyboard.py`, `godot_bridge.py`.

## 7. Build order

Each layer ends with something runnable. 📷 = needs Roger's camera, 🎮 = needs a game —
say so clearly before each, and give Roger one command to run. Small commits per layer.

| Layer | Build | Done when |
|---|---|---|
| **0** | Tag old code (`full-app-backup`), delete it, rewrite this file | DONE |
| **1** | Camera + tracking in `ukiyo_core.py` | One command shows the skeleton 📷 (built; selftest + demo-video check pass, camera check pending) |
| **2** | Common moves (2a) | Test prints each move as Roger does it 📷 (built; matches old detectors on all recordings, live check pending) |
| **3** | Hands: built-in + custom gestures (2b) | A recorded gesture is recognised with a match % 📷 (built; matches old gesture code on all recordings, live check pending) |
| **4** | Toolbox | A small example move built with it works 📷 (built; melee recipe matches old swing/block/hearing on all recordings, live check pending) |
| **5** | Outputs: keyboard/mouse, pad, network | A test presses a key and a pad button (built; fake-backend selftest passes, real test pending) |
| **6** | `minecraft.py`, `tsushima.py`, `runner.py` | Each feels like legacy 📷🎮 (built; all three produce the same output as the old profiles on every recording, live check pending) |
| **7** | Launcher: cards, +, Play/Stop, overlay, gesture recorder, warnings | A game added with + plays 📷🎮 (built; backend tests + mocked UI pass, live check pending) |
| **8** | AI kit | An AI-written script imports and plays 📷🎮 (built; recipes tested on made-up poses + recordings, an AI-style script passes --check, live check pending) |
| **9** | Community list from a GitHub repo | A shared script installs in one click (built; tested against a local list: install, update, tamper refusal, flagged-script confirm; the public repo waits for Roger) |
| **10** | Developers: Godot plugin + docs | A fresh Godot project reacts to a jump (built; tested in headless Godot 4.7 with real UDP from godot_starter.py and runner.py, live check pending) |
| **11** | Packaging: single exe + licence | Runs on a PC without Python (exe built and tested without Python; licence deferred by Roger) |

Reusable from the old build (copy from `full-app-backup`, don't keep as-is): overlay + camera
feed, gesture recorder, 60 fps camera, pad driver check, Godot plugin, installer script.

## 8. How we work

- Claude writes code, keeps a changelog, commits after each layer.
- Roger runs anything needing the camera/game, play-tests, reports how it feels.
- Use `.venv\Scripts\python.exe` (the `python` on PATH has no mediapipe).
- Packaged build (Roger's call: a portable FOLDER, not one file): `.venv\Scripts\python.exe packaging\build.py`
  -> `dist\Ukiyo-<APP_VERSION>-windows.zip` (+ `.sha256`) and `dist\Ukiyo\` to try it (a rebuild swaps only
  Ukiyo's own files there, like a player updating). Build deps are pinned in `packaging\requirements-build.txt`.
  The exe is also the game runner (`Ukiyo.exe --run-game script.py`) and the script tools
  (`--check/--try/--scan/--selftest`). Shipped files live in `_internal` (`ukiyo_core.APP_DIR`), listed in
  `_internal\ukiyo-files.txt` (left-over/missing file check, and what Uninstall removes). ALL the player's data
  lives next to Ukiyo.exe (`DATA_DIR`, Roger's call), or `%LOCALAPPDATA%\Ukiyo` only if that folder can't be
  written; `UKIYO_HOME` overrides. A first start copies an older version's `%LOCALAPPDATA%\Ukiyo` over (never
  deletes it). Log: `user\logs\ukiyo.log` (text only). Settings has backup (.zip) and Uninstall (removes only named
  items, never a whole folder; the driver is left alone). Built-in games
  and the Godot folder are copied out on start, updating only files the player hasn't changed; a file an older
  exe shipped and this one doesn't moves to `user/removed_games` if unchanged (never deleted). The exe's game
  cards are Tsushima and Minecraft only; all three games still ship as AI-kit examples (`kit_examples`). A module a
  script may import must be in the spec's hidden imports.
- Commit messages end with the Co-Authored-By line given by the session.
- Nothing is deleted without asking Roger.
