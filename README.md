# Project Ukiyo

![Project Ukiyo: play games with your body, using just your webcam](docs/images/ukiyo-banner.png)

**Play games with your body, using just your webcam.** Walk, sprint, jump, crouch, dodge, lean, turn your head,
swing your arms and make hand gestures, and Ukiyo turns them into game input: keyboard and mouse, a virtual Xbox
controller, or messages to your own game. It works alongside a normal controller; it doesn't have to replace it.

The app is called **Ukiyo**. Each game is one short Python script, and you can make your own with an AI's help.

> Windows 10 or 11 (64-bit) and a webcam. Free and open source (GPL-3.0). By Roger E.

![Ukiyo's Games page: a card for each game, with Play, Controls and More](docs/images/games.png)

---

## What makes Ukiyo different

Many webcam motion-control projects turn a few body moves into keyboard presses for one game. Ukiyo goes further:

- **A real virtual Xbox controller, not just keys.** A key is only on or off; a controller's sticks and triggers
  have every step in between. So with Ukiyo, leaning a little steers a little and leaning more steers more,
  turning your head moves the camera smoothly instead of in jerks, and holding a pose holds a trigger.
  Moves feel closer to your real body, games built for a controller (like Ghost of Tsushima) work, and games usually
  show their controller button prompts. It plays alongside your real controller instead of replacing
  it. Keyboard and mouse output is there too, for games that need it.
- **Your whole body and your hands, together.** Walk, sprint, jump, crouch, dodge, lean, head turn and arm swings,
  plus hand gestures, finger counts and pointing, all at the same time.
- **Your own hand poses.** Record any pose (a claw, crossed fingers…) in a few seconds and use it in any game, just
  like the built-in gestures.
- **One app for any game.** Each game is one short script on a shared core. The AI kit lets an AI write a script
  for a game you choose, so you don't need to program.
- **A community list built into the app** (see [The community list](#the-community-list) below): find, install,
  update and share game scripts without leaving Ukiyo.
- **Test a script before you trust it.** Try any script on made-up moves without a game (`--check`), see what it
  would press without pressing anything (`--try`), or have Ukiyo point out anything worth a closer look (`--scan`).
- **Hands-free.** Calibrate and quit with held two-hand gestures, so you never need the keyboard mid-game.
- **Safe to stop.** Each game runs on its own, so a broken script can't crash the app, and every key and button
  is let go when a game stops or fails.
- **For developers too.** Every move is also sent over the network to your own game, with a ready-made Godot
  plugin.
- **Private.** Everything runs on your PC; your camera picture never leaves it.
- **A real Windows app.** An installer or a portable folder; no Python or setup needed. Free and open source.

## The community list

Players share their game scripts in a separate public repository,
**[Ukiyo-Community](https://github.com/Alta-04/Ukiyo-Community)**, and Ukiyo's **Community** page shows that list:

- **Install in one click.** A script joins your games like any other. Each download is checked against the
  list's checksum before it's saved, so a file changed after it was listed is refused, and Ukiyo shows you the
  code first.
- **Share in one click.** On a game's card: **More**, **Share with the community**. A robot tests it and lists it,
  usually within minutes, under your GitHub name, so you get the credit.
- **Updates.** When an author shares a new version, the Community page offers the update, and your old copy is
  kept.
- **The community looks after it.** Anyone can report a script; three reports hide it. The list runs itself.

Community scripts are made by other people and **nobody checks them**: read the list's
[terms of use](https://github.com/Alta-04/Ukiyo-Community#terms-of-use) before installing one.

## Download and start

1. Go to the [Releases page](https://github.com/Alta-04/project-ukiyo/releases) and download either:
   - **`Ukiyo-<version>-windows.zip`** (portable: no install), or
   - **`Ukiyo-<version>-setup.exe`** (installer: adds Ukiyo to the Start menu and to Windows' app list).
2. Portable: right-click the zip, **Extract All**, open the `Ukiyo` folder, double-click **`Ukiyo.exe`**.
   Installer: run it and follow the steps (no administrator rights needed).
3. The first time, Ukiyo asks to download two tracking models from Google (about 15 MB, once).
4. Pick a game card and press **Play**.

Windows may say **"Windows protected your PC"**, because Ukiyo is new and its exe isn't signed by a big company.
Click **More info**, then **Run anyway**. Only do this for Ukiyo downloaded from the Releases page above. You can
check the download against the SHA-256 checksum listed with each release.

More: [Install, update, move and uninstall](docs/INSTALL.md) · [FAQ and problems](docs/FAQ.md)

## What you need

- Windows 10 or 11, 64-bit. Microsoft Edge WebView2 (already part of Windows 11 and almost every Windows 10;
  Ukiyo tells you if it's missing).
- A webcam, and room to move: you should be visible from head to knees, ideally to your feet.
- For games played with a controller (like Ghost of Tsushima): a free virtual gamepad driver,
  **ViGEmBus by Nefarius Software Solutions**, installed by you. It isn't part of Ukiyo. Get it only from its
  official release page: <https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0> (Ukiyo's Settings has a
  button for it). Its maker has stopped developing it, but this last version works on Windows 10 and 11.
  If you search for it instead, search "ViGEmBus Nefarius GitHub" and only download from an address that starts
  with `github.com/nefarius/`; other download sites may change the file.
- Keyboard and mouse games need nothing extra.

## Using Ukiyo

| Record your own hand poses | Make a game script with an AI |
| --- | --- |
| ![The Gestures page: recorded poses and the built-in ones](docs/images/gestures.png) | ![The Make your own page: the AI kit in four steps](docs/images/make.png) |

![The Community page: scripts shared by players, each with Install, View code and Report (example list)](docs/images/community.png)

<sub>Screenshots use example scripts. Game names belong to their respective owners.</sub>

- **Games**: one card per game script. Press Play, stand back so your whole body is in view, and calibrate with
  the game's calibrate gesture (shown under Controls). A small window over the game shows your camera and what
  Ukiyo sees; its Camera button hides or shows the picture.
- **Gestures**: record your own hand poses (a claw, crossed fingers...). Saved as numbers, never as pictures.
- **Make your own**: get the AI kit, give it to an AI with the prompt, and add the script it writes with the
  **+** card.
- **Community**: scripts shared by other players, and **Share** to put yours there (More menu on a game card).
  Nobody checks them: **read them before you run them**, because scripts are programs. Report bad ones.
- **Developers (beta)**: Ukiyo's code with a guide to its layers, to build your own game in any engine. A Godot
  plugin is included.
- **Settings**: the overlay, camera, artwork lookups, the gamepad driver link, Ukiyo's folder, the log, backups
  and Uninstall.

## Everything stays in one folder

Ukiyo saves everything (your games, gestures, settings, the models, logs) in its own folder, next to
`Ukiyo.exe`. Move it, copy it to a USB stick or back it up as a whole. Nothing goes in the registry or other
folders, except `%LOCALAPPDATA%\Ukiyo` if Ukiyo is in a folder it isn't allowed to write to. See
[Install, update, move and uninstall](docs/INSTALL.md) and [How Ukiyo is built](docs/HOW-IT-IS-BUILT.md).

## Privacy and safety, in short

- Your camera is processed on your PC only. Pictures are never saved or sent anywhere. Ukiyo collects no data
  and has no analytics. Details: [PRIVACY.md](PRIVACY.md).
- **Clear the space around you before playing**, stop if anything hurts, and supervise children.
- **Online games with anti-cheat may flag virtual input**, and some games' rules forbid input tools: your account
  is your responsibility.
- Game scripts made by other people can contain harmful code.
- Ukiyo is provided as is, with no warranty. Read the full [DISCLAIMER.md](DISCLAIMER.md).

## Licence

Project Ukiyo is free and open source software, Copyright (C) 2026 Roger E, under the
**GNU General Public License version 3** ([LICENSE](LICENSE)) with additional permissions and terms
([NOTICE.md](NOTICE.md)). In plain words ([full explanation](docs/LICENSING-FAQ.md)):

- Use it for anything, free, including streaming and making money with it.
- **Game scripts** you write for Ukiyo can be under any licence you like, even though they run on Ukiyo.
- **Programs that only receive Ukiyo's messages** (for example your own game) can be under any licence.
- Change Ukiyo and share it: allowed, but your version must stay GPL with its source code, keep the credit
  "Based on Project Ukiyo by Roger E", and be clearly marked as changed.
- Want to put Ukiyo's code in a closed-source product? A paid commercial licence is available:
  [COMMERCIAL.md](COMMERCIAL.md).
- The names "Project Ukiyo" and "Ukiyo" and the logo aren't licensed for your own products: [TRADEMARKS.md](TRADEMARKS.md).
- The Godot plugin (`godot/addons/ukiyo`) is under the MIT licence.
- Bundled third-party software keeps its own licences: `THIRD-PARTY-NOTICES.txt` and `THIRD-PARTY-LICENSES.txt`
  (in the app's folder; regenerated by the build).

Game names and artwork belong to their respective owners. Project Ukiyo is not affiliated with any game maker,
Microsoft, Google, Valve or Nefarius ([DISCLAIMER.md](DISCLAIMER.md)).

## For developers

Run from source (Windows, Python 3.14):

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.venv\Scripts\python.exe launcher.py
```

Test a game script without a game: `.venv\Scripts\python.exe ukiyo_core.py --check games\minecraft.py`.
Build the app: see [How Ukiyo is built](docs/HOW-IT-IS-BUILT.md). The rules and lessons for working on the code are
[there too](docs/HOW-IT-IS-BUILT.md#rules-and-lessons-for-working-on-the-code); contributing (with the contributor licence agreement) in [CONTRIBUTING.md](CONTRIBUTING.md).

## Status

Ukiyo 1.0 is complete and works. It is **looked after occasionally** (sometimes months apart), so issues and pull
requests may wait a long time. You're welcome to fork it and carry it on yourself, under the licence above: keep
the credit "Based on Project Ukiyo by Roger E" and mark your changes ([NOTICE.md](NOTICE.md)).

Official downloads come only from this repository's [Releases page](https://github.com/Alta-04/project-ukiyo/releases).
A copy offered anywhere else isn't from Roger E.

Security problems: [SECURITY.md](SECURITY.md) · Conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
