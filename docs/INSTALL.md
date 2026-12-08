# Install, update, move and uninstall Ukiyo

Ukiyo comes two ways. Both are the same app, with the same files; pick whichever you like.

| | Portable zip | Installer |
| --- | --- | --- |
| File | `Ukiyo-<version>-windows.zip` | `Ukiyo-<version>-setup.exe` |
| Where it goes | Wherever you unzip it | `%LOCALAPPDATA%\Programs\Ukiyo` (your own user folder) |
| Administrator rights | No | No |
| Start menu, desktop icon | No (pin `Ukiyo.exe` yourself if you like) | Yes (desktop icon optional) |
| In Windows' "Installed apps" | No | Yes |
| Where your things are saved | Next to `Ukiyo.exe` | Next to `Ukiyo.exe` (in the install folder) |
| Update | Replace two items (below) | Run the new installer |
| Uninstall | Settings > Uninstall, or delete the folder | Settings > Uninstall, or Windows' "Installed apps" |

Download only from <https://github.com/Alta-04/project-ukiyo/releases>.

## Portable zip

1. Download `Ukiyo-<version>-windows.zip`.
2. Right-click it, **Extract All**, and choose where: for example `C:\Games` or your Documents. Avoid:
   - **Program Files**: Windows doesn't let normal programs save there, so Ukiyo would have to keep your things
     in `%LOCALAPPDATA%\Ukiyo` instead (it tells you in Settings).
   - **OneDrive folders** (Desktop and Documents are often inside OneDrive): syncing can slow Ukiyo down or lock
     files for a moment (Ukiyo tells you in Settings).
   - Running it from inside the zip without extracting: Windows unpacks it to a temporary folder that is deleted.
3. Open the `Ukiyo` folder and double-click `Ukiyo.exe`.

The zip holds one folder, `Ukiyo`, so nothing spills into your Downloads.

## Installer

1. Download `Ukiyo-<version>-setup.exe` and run it.
2. Windows SmartScreen may warn you (see below). The installer asks no administrator questions: it installs for
   your Windows user only, into `%LOCALAPPDATA%\Programs\Ukiyo`.
3. Choose whether you want a desktop icon, then finish. Ukiyo is in the Start menu.

## "Windows protected your PC" and antivirus warnings

Ukiyo's exe isn't code-signed (signing certificates are expensive), and it's new, so Windows SmartScreen doesn't
recognise it yet. Click **More info**, then **Run anyway**. Do this only for a file from the official Releases
page. To be sure the file is the real one, compare its checksum with the one on the release page: open
PowerShell in the download folder and run

```
Get-FileHash .\Ukiyo-1.0.0-windows.zip -Algorithm SHA256
```

The long number it prints must match the release's `.sha256` file exactly.

Some antivirus programs distrust apps made with PyInstaller (the tool that packs Python apps), and Ukiyo presses
keys for you, which looks unusual. If your antivirus quarantines a file, Ukiyo may say files are missing from its
`_internal` folder. You can ask your antivirus to allow the Ukiyo folder, or report the false alarm to your
antivirus maker. Never turn your antivirus off.

## First start

1. Ukiyo shows "Before you play" and asks to download two tracking models from Google (once, about 15 MB).
2. It checks keyboard output and the gamepad driver. Without the driver, keyboard games work and controller games
   don't: install it (link in Settings) and press Play again.
3. If an older Ukiyo kept your things in `%LOCALAPPDATA%\Ukiyo`, this version copies them into its folder on its
   first start, and leaves the old folder untouched. Settings tells you, and you can delete the old folder
   whenever you like.

## Update

**Your games, gestures and settings stay** in both cases, because an update only replaces Ukiyo's own files.

- **Installer**: close Ukiyo, run the new `setup.exe`. It replaces Ukiyo's files and keeps yours.
- **Portable**: close Ukiyo. In your Ukiyo folder, delete `Ukiyo.exe` and the `_internal` folder. From the new
  zip's `Ukiyo` folder, copy `Ukiyo.exe`, `_internal` and the text files into your Ukiyo folder (let them
  replace the old text files). Start Ukiyo.

  Why delete `_internal` first: copying a new version over an old one leaves old files behind, which can confuse
  Ukiyo. If you forgot, Settings tells you ("files an older version left behind"); just do the steps again.

  Simpler alternative: extract the new zip to a new folder, start it once, close it, then copy your old folder's
  `games`, `gestures` and `user` folders into the new one, replacing files.

Built-in games (Tsushima, Minecraft) and the Godot folder update themselves on start, but only files you never
changed: if you edited one, your version is kept.

## Move, copy, back up

- Move or copy the whole Ukiyo folder anywhere (another drive, a USB stick, another PC). Everything travels with
  it. On another PC, controller games need the gamepad driver installed there too.
- **Settings > Save a backup (.zip)** saves your games, gestures and settings (not the models, which download
  again, and not looked-up artwork or logs). To restore: unzip the backup into a Ukiyo folder (next to
  `Ukiyo.exe`) and let it replace files.

## Uninstall

**Settings > Uninstall Ukiyo…**
1. Ukiyo offers to save your games, gestures and settings to a .zip first (on by default).
2. It shows exactly what will be deleted, and asks you to confirm. This can't be undone.
3. Ukiyo closes, then removes: `Ukiyo.exe`, `_internal`, its text files, and the folders `games`, `gestures`,
   `models`, `user`, `godot` and `recordings` in its folder (and in `%LOCALAPPDATA%\Ukiyo` if it used that). It
   removes only those named items, so if you unzipped Ukiyo into a folder with other files, those stay. The
   folder itself is removed only if that leaves it empty. If you installed with the installer, Ukiyo also runs
   the uninstaller, so it disappears from Windows' app list.

Other ways:
- **Installer version**: Windows Settings > Apps > Installed apps > Ukiyo > Uninstall. It removes Ukiyo's
  program files and asks whether to delete your games, gestures and settings too.
- **Portable**: close Ukiyo and delete its folder. That's all: Ukiyo writes nothing to the registry or anywhere
  else (except `%LOCALAPPDATA%\Ukiyo`, only if it couldn't write to its own folder).

**The gamepad driver is not removed** by any of these: it's a separate program. If you no longer need it,
remove "ViGEm Bus Driver" in Windows Settings > Apps > Installed apps (other programs, such as DS4Windows or
streaming tools, may use it too).

## Where things are

```
Ukiyo\
  Ukiyo.exe                 the app (it also runs each game, as its own process)
  _internal\                Ukiyo's own files: Python, libraries, the app's pages, the AI kit (don't edit)
  README.txt                quick start
  LICENSE.txt, NOTICE.txt, COMMERCIAL.txt, THIRD-PARTY-NOTICES.txt, THIRD-PARTY-LICENSES.txt
  games\                    your game scripts, one .py per game (plus card pictures you add)
  gestures\                 your recorded hand poses (.json numbers)
  models\                   the tracking models downloaded from Google
  godot\                    the Godot plugin, starter game and demo, for developers
  user\
    settings.json           your settings
    covers\                 artwork looked up online, and pictures you picked
    removed_games\          games you removed (kept, never deleted)
    logs\ukiyo.log          what happened in the last run (ukiyo.1.log, ukiyo.2.log: the runs before)
    shipped.json            which built-in files Ukiyo copied out (so it never overwrites your edits)
  unins000.exe, unins000.dat    only with the installer: Windows' uninstaller for Ukiyo
```

Everything except `Ukiyo.exe`, `_internal` and the text files is yours: you can open, edit or back up any of it.
