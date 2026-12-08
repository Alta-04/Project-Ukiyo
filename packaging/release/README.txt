Project Ukiyo (the Ukiyo app): play games with your body, using your webcam.
==============================================================================
Version 1.0.0. Copyright (C) 2026 Roger E. Free software under the GNU GPL version 3 (see LICENSE.txt and
NOTICE.txt). Website, downloads and the complete source code of every version:
https://github.com/Alta-04/project-ukiyo

START
  Double-click Ukiyo.exe (installed with the setup? use the Start menu). Nothing else to install.
  The first time, Ukiyo asks to download two tracking models from Google (about 15 MB, once).
  Windows may say "Windows protected your PC" because Ukiyo is new and not signed by a big company:
  click "More info", then "Run anyway".

WHAT IS IN THIS FOLDER
  Ukiyo.exe       the app (also runs each game script)
  _internal\      Ukiyo's own files: Python, the tracking libraries, the app's pages. Don't change these.
  README.txt      this file
  LICENSE.txt     the GNU GPL version 3, Ukiyo's licence
  NOTICE.txt      copyright, and the extra permissions and terms (game scripts may use any licence)
  COMMERCIAL.txt  the paid licence for companies that can't follow the GPL
  DISCLAIMER.txt  no warranty, safety, anti-cheat, not affiliated: please read
  PRIVACY.txt     what Ukiyo does (and doesn't do) with your camera and data
  THIRD-PARTY-NOTICES.txt, THIRD-PARTY-LICENSES.txt   the other software inside Ukiyo, and its licences

  Made by Ukiyo the first time it runs, all yours:
  games\          your game scripts (one .py file per game)
  gestures\       the hand poses you record (numbers only, never pictures)
  models\         the downloaded tracking models
  user\           your settings, artwork, backups of removed games, and logs\ (text only)
  godot\          the Godot plugin and starter, for developers

  Everything Ukiyo saves stays in this folder. If Windows doesn't let Ukiyo save here (for example in
  Program Files), it saves in %LOCALAPPDATA%\Ukiyo instead and says so in Settings.

UPDATE
  Close Ukiyo. Delete Ukiyo.exe and the _internal folder. Unzip the new version and copy its Ukiyo.exe,
  _internal and text files into this folder. Your games, gestures and settings stay as they are.

MOVE OR BACK UP
  Move or copy the whole folder. Settings > "Save a backup (.zip)" saves just your games, gestures and settings.

UNINSTALL
  Settings > Uninstall. It can save your things to a .zip first, then removes Ukiyo and everything it saved.
  Or just delete this folder. Ukiyo writes nothing else to your PC (no registry, no other folders),
  except %LOCALAPPDATA%\Ukiyo in the case above.

GAMEPAD GAMES
  Games played with a controller (like Ghost of Tsushima) need a free virtual gamepad driver, made by
  Nefarius Software Solutions (not by Ukiyo). Its maker no longer updates it, but its last version works.
  Get it only from its official page (Settings has a button that opens it):
    https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0
  If you search for it instead, search "ViGEmBus Nefarius GitHub" and only download from an address that
  starts with github.com/nefarius/. Other download sites may change the file.
  Keyboard and mouse games need nothing extra.

PRIVACY
  Your camera is read and tracked on this PC only. Camera pictures are never saved or sent anywhere.
  Ukiyo goes online only to download the tracking models, to look up game artwork by the game's name (you
  can turn this off in Settings), and for the Community page when you open it.

BE CAREFUL (full text: DISCLAIMER.txt)
  Clear the space around you before you play: you will swing your arms and jump. Stop if anything hurts.
  Children should play with an adult's permission and supervision. Ukiyo is not a fitness or medical device.
  Online games with anti-cheat may flag virtual input, and some games forbid input tools: your account is
  your responsibility. Game scripts made by other people can contain harmful code: read them first (or ask
  an AI to). Ukiyo is provided as is, with no warranty.

LICENCE, IN SHORT (not legal advice; LICENSE.txt and NOTICE.txt decide)
  Use Ukiyo for anything, free. Game scripts you write may be under any licence. If you share a changed
  Ukiyo, share its source under the GPL, keep "Based on Project Ukiyo by Roger E" and mark it as changed.
  Closed-source use of Ukiyo's code needs a commercial licence. Game names belong to their owners; Ukiyo is
  not affiliated with any game maker.

CONTACT
  rogerworksofficial@gmail.com    Problems: https://github.com/Alta-04/project-ukiyo/issues
