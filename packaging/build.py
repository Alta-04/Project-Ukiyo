# Project Ukiyo. Copyright (C) 2026 Roger E. SPDX-License-Identifier: GPL-3.0-only, with the additional permissions and terms in NOTICE.md
r"""Build Ukiyo for Windows as a folder and a zip:  .venv\Scripts\python.exe packaging\build.py

Needs the exact versions Ukiyo is tested with:  .venv\Scripts\python.exe -m pip install -r packaging\requirements-build.txt

Writes:
  dist/Ukiyo-<version>-windows.zip          the release: one "Ukiyo" folder (Ukiyo.exe, _internal, README, licences)
  dist/Ukiyo-<version>-windows.zip.sha256   its checksum, for the release page
  dist/Ukiyo-<version>-setup.exe (+ .sha256) the installer (packaging/installer.iss), only if Inno Setup 6 is installed
  dist/Ukiyo/                               the same folder to try it here. Built again, only Ukiyo's own files are
                                            swapped (Ukiyo.exe, _internal...): games, gestures and settings you made
                                            while trying it stay, exactly like a player updating.
Nothing here downloads tracking models or a gamepad driver: Ukiyo fetches the models on first run (with the
player's OK on the setup page), and players install a driver themselves.
"""
import hashlib
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
WORK = ROOT / "build"
FILE_LIST = "ukiyo-files.txt"           # every file this version ships (launcher.py checks it and uninstalls by it)
# Files that sit next to Ukiyo.exe in the release (the ones that exist are copied).
BESIDE_EXE = {"README.txt": ROOT / "packaging" / "release" / "README.txt",
              "LICENSE.txt": ROOT / "LICENSE",
              "NOTICE.txt": ROOT / "NOTICE.md",
              "COMMERCIAL.txt": ROOT / "COMMERCIAL.md",
              "DISCLAIMER.txt": ROOT / "DISCLAIMER.md",
              "PRIVACY.txt": ROOT / "PRIVACY.md",
              "THIRD-PARTY-NOTICES.txt": ROOT / "THIRD-PARTY-NOTICES.txt",
              "THIRD-PARTY-LICENSES.txt": ROOT / "THIRD-PARTY-LICENSES.txt"}


def version() -> str:
    text = (ROOT / "ukiyo_core.py").read_text(encoding="utf-8")
    return re.search(r'^APP_VERSION = "([0-9.]+)"', text, re.M).group(1)


def in_use(exe: Path) -> bool:
    if not exe.exists():
        return False
    try:
        open(exe, "r+b").close()                      # fails while that Ukiyo.exe is running
        return False
    except PermissionError:
        return True


def checksum(path: Path) -> str:
    """Write <file>.sha256 next to the file (the format Get-FileHash and sha256sum users compare against)."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (path.parent / f"{path.name}.sha256").write_text(f"{digest} *{path.name}\n", encoding="ascii")
    return digest


def find_iscc():
    """Inno Setup's compiler, wherever its installer usually puts it (or on PATH)."""
    local = Path.home() / "AppData" / "Local" / "Programs"
    for base in (Path(r"C:\Program Files (x86)"), Path(r"C:\Program Files"), local):
        if (base / "Inno Setup 6" / "ISCC.exe").is_file():
            return base / "Inno Setup 6" / "ISCC.exe"
    return shutil.which("ISCC")


def shipped(folder: Path) -> list:
    return sorted(f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file())


def main() -> int:
    t = time.time()
    ver = version()
    trial = DIST / "Ukiyo"
    if in_use(trial / "Ukiyo.exe"):
        print(f"Ukiyo is still open ({trial / 'Ukiyo.exe'} is in use). Close it, then build again.")
        return 1

    subprocess.check_call([sys.executable, str(ROOT / "packaging" / "make_notices.py")])
    out = WORK / "pyinstaller_dist"
    subprocess.check_call([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
                           "--distpath", str(out), "--workpath", str(WORK / "pyinstaller"),
                           str(ROOT / "packaging" / "ukiyo.spec")], cwd=str(ROOT / "packaging"))
    app = out / "Ukiyo"
    for name, src in BESIDE_EXE.items():
        if src.is_file():
            shutil.copy2(src, app / name)
    files = shipped(app)
    (app / "_internal" / FILE_LIST).write_text("\n".join(files) + "\n", encoding="utf-8")

    # The release zip: a single "Ukiyo" folder, so unzipping never spills files into Downloads.
    DIST.mkdir(exist_ok=True)
    zpath = DIST / f"Ukiyo-{ver}-windows.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in shipped(app):
            z.write(app / rel, f"Ukiyo/{rel}")
    digest = checksum(zpath)

    # The installer: the same folder, made with Inno Setup if it's on this PC (it's optional for building).
    iscc = find_iscc()
    setup = DIST / f"Ukiyo-{ver}-setup.exe"
    if iscc:
        subprocess.check_call([str(iscc), "/Q", f"/DAppVersion={ver}", f"/DSourceDir={app}", f"/O{DIST}",
                               str(ROOT / "packaging" / "installer.iss")])
        checksum(setup)
    else:
        print("Inno Setup 6 isn't installed, so no installer this time (the zip is complete without it).")

    # The folder to try it here: swap Ukiyo's own files only (what the previous build listed, and the new ones).
    old_list = trial / "_internal" / FILE_LIST
    old = [l for l in old_list.read_text(encoding="utf-8").splitlines() if l] if old_list.is_file() else []
    for top in sorted({rel.split("/")[0] for rel in old + files} | {"Ukiyo.exe", "_internal"}):
        target = trial / top
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
    trial.mkdir(parents=True, exist_ok=True)
    for rel in files + [f"_internal/{FILE_LIST}"]:
        (trial / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(app / rel, trial / rel)

    size = sum((app / rel).stat().st_size for rel in files) / 1e6
    print(f"built Ukiyo {ver}: {trial} ({size:.0f} MB, {len(files)} files)")
    print(f"      {zpath} ({zpath.stat().st_size / 1e6:.0f} MB), sha256 {digest}")
    if iscc:
        print(f"      {setup} ({setup.stat().st_size / 1e6:.0f} MB), sha256 {checksum(setup)}")
    print(f"      in {time.time() - t:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
