# Privacy

Short version: **Ukiyo collects nothing about you.** Your camera is read and tracked on your own PC, camera
pictures are never saved or sent anywhere, and the maker of Ukiyo (Roger E) receives no data from the app: no
accounts, no analytics, no tracking, no ads.

This page describes Project Ukiyo version 1.0.0 as published by Roger E. A modified version made by someone else
may behave differently.

## Your camera

- Ukiyo reads your webcam only while a game is playing, while the Gestures page's camera is open, or while you
  run one of its camera tools. Your webcam's light (if it has one) and Windows' camera indicator show when it's in use.
- Each camera picture is processed in memory by Google's MediaPipe software, running on your PC, to find body
  and hand positions (points such as "left wrist"). The picture is then thrown away.
- Camera pictures are shown on your own screen (the small overlay, and the camera window if you turn it on).
  The overlay gets them from the game through a direct link between the two programs; they never leave your PC.
- Ukiyo never saves camera pictures or videos. Recorded gestures are saved as numbers that describe a hand's
  shape (`gestures\*.json`), not as pictures.

## What Ukiyo saves on your PC

All of it in Ukiyo's own folder (next to `Ukiyo.exe`), or in `%LOCALAPPDATA%\Ukiyo` if that folder can't be
written: your settings, game scripts, recorded gestures, game artwork Ukiyo looked up, the tracking models, and a
text log of what happened in the last three runs (`user\logs`). The log contains folder paths, which may include
your Windows user name, and what game scripts printed. Nothing is sent anywhere. Delete any of it whenever you
like, or uninstall (Settings) to remove all of it.

## When Ukiyo goes online

Ukiyo connects to the internet only for these, and sends only what's listed:

| When | Where | What is sent |
| --- | --- | --- |
| First run, when you click "Download the models" | Google's model storage (storage.googleapis.com) | A normal download request |
| Game artwork, if "Find artwork online" is on (default on, can be turned off in Settings) | Steam's store search (store.steampowered.com) and image server (cdn.akamai.steamstatic.com) | The game's name |
| Game artwork, only if you add your own SteamGridDB key | SteamGridDB (steamgriddb.com) | The game's name and your key |
| The Community page, when you open or refresh it, and when you install a script | The community list's address (GitHub by default, or the one you set) | A normal download request |
| **Share with the community** (a game's More menu) | Nothing is sent by Ukiyo: it copies the script to your clipboard and opens the list's upload form on GitHub in your browser. If you paste and submit it there, **the script becomes public, with your GitHub name**, on github.com | Only what you submit on GitHub, under GitHub's terms |
| **Report** (a Community card) | Ukiyo opens the list's report form on GitHub with the script's id filled in. Reports are public | Only what you submit on GitHub |
| Buttons that open a web page (the gamepad driver, Microsoft WebView2, Ukiyo's project page on GitHub) | Your web browser opens the page | Whatever your browser normally sends |

Every web request, like any internet connection, shows the server your IP address and that the request came
from Ukiyo. Those services handle that under their own privacy policies (Google, Valve/Steam, SteamGridDB,
GitHub, Microsoft). Ukiyo doesn't send your name, your files, your camera, or anything about your body to any of
them.

## Game scripts and network output

A game set to `output="network"` sends body-move data (true/false values and numbers such as "jump: true",
"lean: -0.4") over UDP to `127.0.0.1`, which is your own PC, for a game running on it to read. It does not go to
the internet. A game script, however, is a program: a script made by someone else could do things Ukiyo doesn't,
including going online. Read scripts before running them (see `SECURITY.md`).

## Children

Ukiyo doesn't collect any data from anyone, including children. Children should use it with an adult's
permission and supervision, because of the camera and because of the space needed to move safely
(`DISCLAIMER.md`).

## Contact

Questions: https://github.com/Alta-04/Project-Ukiyo/issues
