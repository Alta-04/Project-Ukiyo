# Questions and problems

## Starting

**Windows says "Windows protected your PC".** Ukiyo isn't code-signed yet. Click More info, then Run anyway, but
only for a file from the official Releases page (see [INSTALL.md](INSTALL.md) for checking the checksum).

**"Ukiyo needs Microsoft Edge WebView2".** WebView2 draws Ukiyo's window. Windows 11 has it, and so do almost all
Windows 10 PCs. If yours doesn't, Ukiyo offers to open Microsoft's download page: install the "Evergreen
Runtime", then start Ukiyo again.

**Nothing happens when I start Ukiyo, or it closes at once.** Look in `user\logs\ukiyo.log` in Ukiyo's folder.
If your antivirus removed a file, Settings says files are missing: unzip Ukiyo again and allow its folder in your
antivirus.

**The model download fails.** Check your internet connection and any firewall or proxy. The models come from
`storage.googleapis.com` (Google). Try again from the "Before you play" page.

## Camera and tracking

**"No camera" or a black picture.** Close other apps that use the camera (video calls, OBS, the Camera app).
Check Windows Settings > Privacy & security > Camera: camera access and "Let desktop apps access your camera"
must be on. With more than one camera, pick it in Ukiyo's Settings.

**Moves aren't detected well.** Stand 2 to 3 metres back so you're visible at least from head to knees. Light
from the front, not behind you. A plain background helps. Calibrate (the game's calibrate gesture, or the
Calibrate button) while standing still and straight.

**It's slow.** Ukiyo asks the camera for 60 frames a second; many webcams give 30, which still works. Close
heavy programs. The overlay's camera picture costs a little: hide it with its Camera button.

**My recorded gesture is confused with another one.** Record it again from a few angles, and use the Strict
setting on the Gestures page.

## Games

**A controller game doesn't react.** It needs the gamepad driver (ViGEmBus by Nefarius Software Solutions):
Settings > "Open the driver's official page", install it, restart the game in Ukiyo. Some games only accept a
controller when you press a button on it first, or have a setting to choose the input device.

**A keyboard game doesn't react.** Click into the game window so it's in front. Some games ignore simulated
keys, especially games run as administrator: run them normally, or try Ukiyo as administrator.

**A key seems stuck.** Stop the game in Ukiyo; it releases every key and button. If one still seems stuck, press
it once on your keyboard.

**Will I get banned?** Single-player games don't care. Online games with anti-cheat may flag virtual input, and
some forbid input tools in their rules. Check the game's rules; your account is your responsibility
([DISCLAIMER.md](../DISCLAIMER.md)).

## Scripts

**Is a community script safe?** Not necessarily: a script is a program, and **nobody checks the community list**:
players upload scripts and a robot adds them automatically. Read a script (the Community page shows it before
installing), or ask an AI to review it. Ukiyo points out things worth a look, but that is a hint, not a guarantee.
If something is wrong with one, press its **Report** button: three reports from different people hide it.

**How do I share my script?** On its game card: **More**, **Share with the community**, **Copy and open GitHub**.
In the form that opens, click in *The script*, press Ctrl+V, tick the boxes and press *Create*. You need a free
GitHub account. It's on the Community page a few minutes later, under your GitHub name. Share it again to update
it; report it yourself to take it down.

**How do I make a script for my game?** The "Make your own" page: save the AI kit, copy the prompt, give both to
an AI, describe your game and controls, and add the script it writes with the + card. Test it with
`Ukiyo.exe --check yourgame.py` (run from a terminal in Ukiyo's folder).

## Privacy

**Does Ukiyo record me or send my camera anywhere?** No. Pictures are processed in memory on your PC and thrown
away; nothing is saved or sent. See [PRIVACY.md](../PRIVACY.md).

**What's in the log?** Text only: versions, folder paths (which may include your Windows user name), what games
printed and any errors. It stays on your PC. Read it before attaching it to a bug report.

## Reporting a problem

Open an issue on <https://github.com/Alta-04/project-ukiyo/issues> with what you did, what happened, your
Windows version, Ukiyo's version (Settings, bottom) and the log. Security problems: [SECURITY.md](../SECURITY.md).
