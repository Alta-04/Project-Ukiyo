# How Ukiyo is built and packed

This explains, in plain words, what's inside Ukiyo, why it's packed this way, and how to build it yourself.

## The three pieces

1. **`ukiyo_core.py`, the engine.** Opens the webcam, runs Google's MediaPipe to find your body and hands, turns
   positions into moves (walk, jump, dodge, gestures...), and sends input (keys and mouse, a virtual Xbox pad, or
   network messages). It's one Python file, built in layers.
2. **Game scripts, `games\*.py`.** One short file per game: "when the player jumps, press A". They use the
   engine and nothing else.
3. **The app, `launcher.py` + `ui\`.** The window you click in. It's a small web page (HTML, CSS, JavaScript)
   shown by Microsoft Edge WebView2 through the pywebview library, with Python behind it. The page can only ask
   Python for a fixed list of things (play this game, open that folder...).

When you press Play, the app starts the game script as **its own process** (`Ukiyo.exe --run-game
games\tsushima.py`). If a script crashes, the app keeps running. The game and the app talk through a pipe: the
game reports what it sees, the app sends "stop", "calibrate" and so on. Only one game plays at a time (one
webcam).

## Why a folder and not one exe

Python programs need Python itself plus their libraries (OpenCV, MediaPipe, NumPy...), about 270 MB here. A tool
called **PyInstaller** packs all of that next to a small starter program, `Ukiyo.exe`, so Ukiyo runs on a PC
without Python.

PyInstaller can make a single exe, but that exe has to unpack all 270 MB to a temporary folder **every time it
starts**, and again for every game. As a folder, nothing is unpacked: Ukiyo starts faster (a game starts in under
half a second), antivirus programs are calmer, and you can see what's there. So Ukiyo ships as:

```
Ukiyo\Ukiyo.exe       the starter: runs the app, games and tools with the Python inside _internal
Ukiyo\_internal\      Python, the libraries, the app's page, the AI kit, the built-in games (522 files)
```

`_internal\ukiyo-files.txt` lists every file a version ships. Ukiyo uses it to notice files an old version left
behind or files that went missing, and Uninstall uses it to remove exactly Ukiyo's own files.

## What is NOT inside

- **The tracking models.** Google's MediaPipe model files are downloaded from Google on first run, with your OK,
  into `models\`. They're not ours to bundle.
- **The gamepad driver.** Installed by you from its official page. Ukiyo only checks whether it's there.
- **FFmpeg.** OpenCV normally brings a video library (FFmpeg) for reading video files. Ukiyo only reads webcams,
  so the build leaves it out.
- **Game artwork, your camera pictures, anything personal.**

## Where your things go, and why

Everything you make or Ukiyo downloads is saved **next to `Ukiyo.exe`**, so one folder is all of Ukiyo: easy to
find, change, move, back up or delete. If Windows doesn't allow writing there (for example in Program Files),
Ukiyo uses `%LOCALAPPDATA%\Ukiyo` instead and says so. A developer can point Ukiyo somewhere else with the
`UKIYO_HOME` environment variable.

On start, Ukiyo copies the built-in games and the Godot folder out of `_internal` into your folder, so you can
open and edit them. It remembers what it copied (`user\shipped.json`): on later versions it updates only files
you never changed, and a built-in file that a newer version no longer ships is moved to `user\removed_games`
instead of being deleted.

## The installer

The installer (made with Inno Setup, a free installer tool) contains the very same folder. It copies it to
`%LOCALAPPDATA%\Programs\Ukiyo`, adds Start menu (and optionally desktop) shortcuts and an entry in Windows'
"Installed apps", and needs no administrator rights. Updating with a newer installer first removes the old
`_internal`, so nothing old is left behind. Its uninstaller removes Ukiyo's files and asks before deleting
yours.

## Build it yourself

You need Windows, Python 3.14 (64-bit) and, for the installer, Inno Setup 6.

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r packaging\requirements-build.txt
.venv\Scripts\python.exe packaging\build.py
```

`packaging\requirements-build.txt` pins the exact version of every library, so a build today and a build next
year contain the same things. `build.py`:
1. writes `THIRD-PARTY-NOTICES.txt` and `THIRD-PARTY-LICENSES.txt` from the installed libraries;
2. runs PyInstaller with `packaging\ukiyo.spec` (what goes in, what stays out, the version and icon);
3. adds the text files (README, licences) next to `Ukiyo.exe` and writes `_internal\ukiyo-files.txt`;
4. makes `dist\Ukiyo-<version>-windows.zip` and its `.sha256` checksum;
5. if Inno Setup is installed, makes `dist\Ukiyo-<version>-setup.exe` (from `packaging\installer.iss`) and its
   checksum;
6. refreshes `dist\Ukiyo\` to try it, swapping only Ukiyo's own files, so what you made while testing stays.

The version number is `APP_VERSION` in `ukiyo_core.py`. Change it there for a new release.

The exe also has tools for script writers: `Ukiyo.exe --check script.py` (runs a script on made-up moves, no
camera, nothing pressed), `--try script.py` (camera, but only prints what it would press), `--scan script.py`
(reads it without running it and lists what's worth a look), and `--selftest`.
