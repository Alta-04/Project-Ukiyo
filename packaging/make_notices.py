# Project Ukiyo. Copyright (C) 2026 Roger E. SPDX-License-Identifier: GPL-3.0-only, with the additional permissions and terms in NOTICE.md
"""Write THIRD-PARTY-NOTICES.txt (what's bundled, under which licence) and THIRD-PARTY-LICENSES.txt (their full
licence texts) from the packages actually installed: Ukiyo's runtime dependencies, recursively, without the ones
the build leaves out (ukiyo.spec's excludes)."""
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = ["opencv-contrib-python", "mediapipe", "numpy", "pydirectinput", "vgamepad", "pywebview"]
LEFT_OUT = {"matplotlib", "sounddevice"}         # excluded in ukiyo.spec: not walked, so their own deps drop out too
LICENSE_NAME = re.compile(r"(^|/)(licen[cs]e|copying|notice|authors)[^/]*$", re.I)


def norm(n):
    return re.sub(r"[-_.]+", "-", n).lower()


def collect():
    seen, order, stack = {}, [], list(TOP)
    while stack:
        name = stack.pop(0)
        if norm(name) in seen or norm(name) in LEFT_OUT:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        seen[norm(name)] = dist
        order.append(dist)
        for req in dist.requires or []:
            if "extra ==" in req:
                continue
            stack.append(re.split(r"[ ;<>=!~\[(]", req, maxsplit=1)[0])
    return sorted(order, key=lambda d: norm(d.metadata["Name"]))


def license_of(dist):
    m = dist.metadata
    lic = (m.get("License-Expression") or "").strip()
    if not lic:
        lic = (m.get("License") or "").strip()
        if len(lic) > 80 or "\n" in lic:
            lic = ""
    if not lic:
        lic = "; ".join(c.split("::")[-1].strip() for c in m.get_all("Classifier") or [] if c.startswith("License ::")) or "see package"
    if lic.upper() in ("UNKNOWN", "SEE PACKAGE"):          # undeclared: read it from the package's licence file
        text = " ".join(t for _, t in license_files(dist))[:300]
        lic = "MIT" if "MIT License" in text else "Apache-2.0" if "Apache License" in text else lic
    return lic


def license_files(dist):
    """The licence/notice files a package ships (in its .dist-info, and e.g. cv2/LICENSE-3RD-PARTY.txt)."""
    out = []
    for f in dist.files or []:
        p = str(f).replace("\\", "/")
        if LICENSE_NAME.search(p) and not p.endswith((".py", ".pyc", ".pyi")) and "/tests/" not in p:
            path = Path(dist.locate_file(f))
            if path.is_file() and path.stat().st_size < 400_000:
                out.append((p, path))
    seen, unique = set(), []
    for p, path in out:                                  # the same text is often in two places: keep one
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        if text not in seen:
            seen.add(text)
            unique.append((p, text))
    return unique


def python_license():
    for cand in (Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE"):
        if cand.is_file():
            return cand.read_text(encoding="utf-8", errors="replace").strip()
    return "See https://docs.python.org/3/license.html"


def main():
    dists = collect()
    py = sys.version.split()[0]
    notices = ["THIRD-PARTY NOTICES", "",
               "Project Ukiyo (the Ukiyo app) is Copyright (C) 2026 Roger E, under the GNU GPL version 3 with additional",
               "permissions and terms (LICENSE.txt, NOTICE.txt). The packaged app also contains the third-party software",
               "below. Each part is the work of its own authors and stays under its own licence, shown here; the full",
               "licence texts are in THIRD-PARTY-LICENSES.txt. Roger E does not own these parts and grants no rights in",
               "them beyond what their own licences give.", "",
               f"Python {py} - Python Software Foundation License (PSF-2.0)  (https://www.python.org)"]
    for d in dists:
        home = d.metadata.get("Home-page") or next((u.split(",")[-1].strip() for u in d.metadata.get_all("Project-URL") or []), "")
        notices.append(f"{d.metadata['Name']} {d.version} - {license_of(d)}" + (f"  ({home})" if home else ""))
    notices += [
        "ViGEmClient.dll (inside vgamepad: the library that talks to the gamepad driver, not the driver itself) -",
        "  MIT, Copyright Nefarius Software Solutions e.U. and contributors  (https://github.com/nefarius/ViGEmClient)",
        "PyInstaller bootloader (the starter inside Ukiyo.exe) - GPL-2.0-or-later with the PyInstaller bootloader",
        "  exception, which allows it in programs under any licence  (https://pyinstaller.org)",
        "Microsoft Visual C++ runtime (VCRUNTIME140.dll, VCRUNTIME140_1.dll) - redistributed with Python under",
        "  Microsoft's terms for these runtime files",
        "", "Fonts bundled in the app (ui/fonts), both under the SIL Open Font License 1.1:",
        "Sen - Copyright 2015 The Sen Project Authors (https://github.com/philatype/Sen/)",
        "Shippori Mincho (subset: the glyphs of the Ukiyo wordmark only) - Copyright 2021 The Shippori Mincho Project",
        "Authors (https://github.com/fontdasu/ShipporiMincho)",
        "", "Not included in Ukiyo:",
        "- OpenCV's FFmpeg video-file plugin (opencv_videoio_ffmpeg) is left out of the build; Ukiyo only reads webcams.",
        "- MediaPipe model files (pose_landmarker_lite, gesture_recognizer) are downloaded on first run from Google's",
        "  official URLs and are provided by Google under their own terms (Apache 2.0, see Google's model cards).",
        "- The ViGEmBus gamepad driver (Nefarius Software Solutions) is not included and is not part of Ukiyo. Players",
        "  who want the Xbox-pad output install it themselves; Ukiyo only checks whether it is present. The vgamepad",
        "  package's bundled driver installer is removed from the build.", ""]

    texts = ["THIRD-PARTY LICENCES", "",
             "The full licence texts of the third-party software in the packaged Ukiyo app (see THIRD-PARTY-NOTICES.txt).",
             "", "=" * 100, f"Python {py}", "=" * 100, "", python_license(), ""]
    for d in dists:
        files = license_files(d)
        texts += ["=" * 100, f"{d.metadata['Name']} {d.version} - {license_of(d)}", "=" * 100, ""]
        if not files:
            same = " (The Apache License 2.0 text is above, under absl-py.)" if "apache" in license_of(d).lower() else ""
            texts += ["(This package ships no licence file. Its declared licence is shown above; see its home page.)" + same, ""]
        for name, text in files:
            texts += [f"--- {name} ---", "", text, ""]
    for font in sorted((ROOT / "ui" / "fonts").glob("*OFL*.txt")):
        texts += ["=" * 100, f"Font licence: {font.name}", "=" * 100, "",
                  font.read_text(encoding="utf-8", errors="replace").strip(), ""]

    (ROOT / "THIRD-PARTY-NOTICES.txt").write_text("\n".join(notices), encoding="utf-8")
    (ROOT / "THIRD-PARTY-LICENSES.txt").write_text("\n".join(texts), encoding="utf-8")
    print(f"wrote THIRD-PARTY-NOTICES.txt ({len(dists) + 1} components) and THIRD-PARTY-LICENSES.txt")


if __name__ == "__main__":
    sys.exit(main())
