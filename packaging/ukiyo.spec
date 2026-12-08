# PyInstaller spec: Ukiyo as a FOLDER, Ukiyo/Ukiyo.exe + Ukiyo/_internal.   Build with:  .venv\Scripts\python.exe packaging\build.py
#
# The exe is the app, the game runner (Ukiyo.exe --run-game script.py) and the script tools (--check/--try/--scan).
# Everything that ships with Ukiyo is in _internal (Python, the libraries, the page, the AI kit, built-in games) and is
# read straight from there: nothing is unpacked at start. The player's own things (games, gestures, settings, models,
# logs) are saved next to Ukiyo.exe (see ukiyo_core.DATA_DIR).
import os
import re
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                 VarFileInfo, VarStruct, VSVersionInfo)

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).parent
datas, binaries, hidden = [], [], []

for pkg in ("mediapipe", "webview", "pydirectinput", "vgamepad", "cv2", "clr_loader", "pythonnet"):
    try:
        # pywebview's Android part can't load on Windows (and isn't needed): skip it instead of warning
        d, b, h = collect_all(pkg, filter_submodules=lambda name: not name.startswith("webview.platforms.android"))
    except Exception:
        continue
    datas += d
    binaries += b
    hidden += h


def _shipped(entry):
    path = str(entry[0]).replace("\\", "/").lower()
    # Never ship a gamepad DRIVER installer (the vgamepad wheel carries one): players install a driver themselves,
    # Ukiyo only checks for it. Never ship MediaPipe model files: they are downloaded on first run.
    if "/install/" in path and path.endswith((".exe", ".msi")):
        return False
    # OpenCV's FFmpeg plugin only reads video FILES; Ukiyo only reads webcams (DirectShow / Media Foundation), so the
    # FFmpeg library (LGPL, with its own obligations) is left out.
    if "opencv_videoio_ffmpeg" in path or "_sounddevice_data" in path:
        return False
    return not path.endswith(".task")


datas = [d for d in datas if _shipped(d)]
binaries = [b for b in binaries if _shipped(b)]

# What ships with Ukiyo, as files in _internal (the player's own copies of games and godot live next to the exe).
datas += [
    (str(ROOT / "ui"), "ui"),
    (str(ROOT / "ai_kit" / "PROMPT.md"), "ai_kit"),
    (str(ROOT / "ai_kit" / "REFERENCE.md"), "ai_kit"),
    (str(ROOT / "ai_kit" / "recipes" / "*.py"), "ai_kit/recipes"),
    (str(ROOT / "dev_kit" / "README.md"), "dev_kit"),
    (str(ROOT / "dev_kit" / "requirements.txt"), "dev_kit"),
    (str(ROOT / "dev_kit" / "examples" / "*.py"), "dev_kit/examples"),
    (str(ROOT / "ukiyo_core.py"), "."),                        # its source goes into the AI kit
    (str(ROOT / "THIRD-PARTY-NOTICES.txt"), "."),
    (str(ROOT / "LICENSE"), "."),                              # the licence goes with every kit the app hands out
    (str(ROOT / "NOTICE.md"), "."),
    (str(ROOT / "COMMERCIAL.md"), "."),
]
# The app's game cards: Tsushima and Minecraft. The runner is a developer demo: it ships only as an AI-kit example,
# and its Godot project (godot/runner) stays in the source code.
for gid in ("tsushima", "minecraft"):
    datas.append((str(ROOT / "games" / f"{gid}.py"), "builtin_games"))
for gid in ("tsushima", "minecraft", "runner"):
    datas.append((str(ROOT / "games" / f"{gid}.py"), "kit_examples"))
godot = ROOT / "godot"
for f in godot.rglob("*"):
    rel = f.relative_to(godot)
    if f.is_file() and rel.parts[0] not in (".godot", "runner") and f.suffix != ".import":
        datas.append((str(f), str(Path("godot") / rel.parent)))

# Game scripts run on the exe's own Python, so the plain modules a script may import must be inside it
# (ukiyo_core.SAFE_IMPORTS, plus a few more people reach for).
hidden += ["ukiyo_core", "math", "time", "random", "collections", "dataclasses", "typing", "enum", "itertools",
           "functools", "statistics", "json", "re", "string", "copy", "heapq", "bisect", "operator", "datetime",
           "fractions", "decimal", "colorsys", "runpy"]

a = Analysis([str(ROOT / "launcher.py")], pathex=[str(ROOT)], binaries=binaries, datas=datas, hiddenimports=hidden,
             # sounddevice (+ its PortAudio DLLs) is only for MediaPipe's audio tasks, which Ukiyo never uses
             excludes=["tkinter", "matplotlib", "sounddevice", "_sounddevice_data", "pytest", "IPython", "jupyter", "notebook", "PyInstaller",
                       "pandas", "scipy", "sklearn", "PIL.ImageQt", "PyQt5", "PyQt6", "PySide2", "PySide6"],
             # matplotlib is left out, but MediaPipe's drawing helpers import it: a stand-in answers (see the hook)
             runtime_hooks=[os.path.join(SPECPATH, "rthook_no_matplotlib.py")],
             hookspath=[os.path.join(SPECPATH, "hooks")])    # our own hooks win over PyInstaller's (see hooks/)
# OpenCV's own hook adds its FFmpeg plugin at analysis time, so it is taken out here too (see _shipped).
a.binaries = [b for b in a.binaries if _shipped((b[1] or b[0],))]
a.datas = [d for d in a.datas if _shipped((d[1] or d[0],))]

# The version Windows shows in the exe's Properties, from ukiyo_core.APP_VERSION.
VERSION = re.search(r'^APP_VERSION = "([0-9.]+)"', (ROOT / "ukiyo_core.py").read_text(encoding="utf-8"), re.M).group(1)
nums = tuple(int(n) for n in (VERSION.split(".") + ["0"] * 4)[:4])
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=nums, prodvers=nums),
    kids=[StringFileInfo([StringTable("040904B0", [
              StringStruct("ProductName", "Project Ukiyo"), StringStruct("FileDescription", "Ukiyo"),
              StringStruct("FileVersion", VERSION), StringStruct("ProductVersion", VERSION),
              StringStruct("InternalName", "Ukiyo"), StringStruct("OriginalFilename", "Ukiyo.exe")])]),
          VarFileInfo([VarStruct("Translation", [0x0409, 1200])])])

pyz = PYZ(a.pure, a.zipped_data)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Ukiyo", console=False, upx=False,
          icon=os.path.join(SPECPATH, "ukiyo.ico"), version=version_info)
coll = COLLECT(exe, a.binaries, a.datas, name="Ukiyo", upx=False)    # -> Ukiyo/Ukiyo.exe + Ukiyo/_internal
