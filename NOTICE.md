# Project Ukiyo: copyright and licence notice

Project Ukiyo (the app is called "Ukiyo"): a webcam full-body game controller.
Copyright (C) 2026 Roger E. Contact: rogerworksofficial@gmail.com

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General
Public License as published by the Free Software Foundation, version 3 of the License only ("GPL-3.0-only"),
together with the additional permissions and additional terms below, which are given under section 7 of that
License.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for
more details. You should have received a copy of the GNU General Public License along with this program, in the
file `LICENSE` (in the app's folder: `LICENSE.txt`). If not, see <https://www.gnu.org/licenses/>.

The same code is also available under a separate paid commercial licence from the copyright holder, for those
who cannot follow the GPL's terms. See `COMMERCIAL.md`. Nothing in this notice limits that.

The complete source code of every released version is published at
https://github.com/Alta-04/project-ukiyo (each release has a version tag, such as `v1.0.0`), the same place
the packaged app is downloaded from.

Parts that are under other licences:
- `godot/addons/ukiyo/` (the Godot plugin) is under the MIT licence: see `godot/addons/ukiyo/LICENSE`.
- Third-party software bundled with the packaged app keeps its own licence: see `THIRD-PARTY-NOTICES.txt` and
  `THIRD-PARTY-LICENSES.txt`.

---

## Additional permissions (GPL-3.0 section 7)

These permissions are given by the copyright holder, Roger E, in addition to the GPL. Anyone who passes on a
copy or a modified version of Project Ukiyo may remove these permissions from their own copy (as section 7
allows), but nobody may change their meaning.

### A. Game scripts

"Game Script" means a Python source file that:
1. is written to be run by Project Ukiyo, as a game in the app or with `ukiyo_core.py`'s script tools;
2. uses Project Ukiyo only through its public script interface: by importing `ukiyo_core` and using the names
   documented in `ai_kit/REFERENCE.md` for the script API version the file declares; and
3. does not contain a copy of Project Ukiyo's own code, other than the material allowed by permission B.

You may write, use, copy, modify, share and sell Game Scripts under any terms you choose, including terms that
are not the GPL, and a Game Script does not become subject to the GPL because it runs on, imports or is
loaded by Project Ukiyo. This applies to Game Scripts shared through Ukiyo's Community page too.

This permission does not cover Project Ukiyo itself (including `ukiyo_core.py`, the launcher and the app),
modified versions of it, or any file that copies its code beyond permission B. Those stay under the GPL (or a
commercial licence).

### B. Examples and recipes meant to be copied

The example game scripts (`games/*.py`, also shipped as the AI kit's `examples/`), the AI kit's recipes
(`ai_kit/recipes/`), the AI kit's `PROMPT.md` and `REFERENCE.md`, the code snippets in the documentation, and
the files in `dev_kit/examples/` are given so that people and AI assistants can copy from them. You may copy
and adapt any part of them into a Game Script, or into a program described in permission C, under any terms
you choose, without credit. (They remain under the GPL as part of Project Ukiyo itself.)

### C. Programs that only talk to Ukiyo

A program that only exchanges data with Project Ukiyo, for example a game that receives the UDP messages Ukiyo
sends (`output="network"`, the starter game, the Godot plugin's protocol), or a program that reads or writes the
files Ukiyo uses (game scripts, gesture files, settings), and that does not include Project Ukiyo's code, is a
separate work. It may be under any licence. For the avoidance of doubt, the copyright holder does not consider
such a program a work based on Project Ukiyo.

---

## Additional terms (GPL-3.0 section 7(b), 7(c) and 7(e))

These terms apply to everyone who conveys (shares, publishes or sells) Project Ukiyo or a modified version of it.

1. **Keep the credit (7(b)).** Keep this attribution, unchanged, in the README or equivalent documentation of
   your copy, and in the "about", credits or settings screen of any version with a user interface (where Ukiyo
   shows its own credit line today):

   > Based on Project Ukiyo by Roger E (https://github.com/Alta-04/project-ukiyo)

   You may add your own credits next to it.

2. **Mark your changes (7(c)).** A modified version must be marked as changed (for example in its name, its
   "about" screen and its README) in a way that does not suggest it is the original Project Ukiyo or that Roger
   E made, checked or endorses it.

3. **No rights to the names or logo (7(e)).** This licence does not grant any right to use the names "Project
   Ukiyo" or "Ukiyo", the 浮世 cartouche logo, or the app's icon as a name, brand or logo for your own product or
   version, except to say truthfully what your work is based on (as in term 1). See `TRADEMARKS.md`.

If any of these terms were found not to be enforceable, the rest of the licence still applies.
