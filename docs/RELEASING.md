# Releasing Ukiyo (maintainer guide)

For Roger: how GitHub fits together, how the repositories are set up, and the checklist for each release.

## GitHub in five ideas

1. A **repository** ("repo") is a project folder on GitHub with its full history. It can be **private** (only
   you) or **public** (everyone can see and download it).
2. **Git** keeps the history: every **commit** is a saved snapshot with a message. You work in a folder on your
   PC (a "local copy"), commit there, then **push** the commits up to GitHub.
3. **Releases** are not files in the repo. A release is a page on the repo (Releases tab) tied to a version tag
   like `v1.0.0`, where you **attach** finished downloads: the zip, the installer, the checksums. Players download
   from there. This is the right place for big built files: GitHub repos refuse files over 100 MB and grow slow
   with every built version (the zip is about 90 MB, the installer about 65 MB), while release attachments can be
   up to 2 GB each.
4. Other people **fork** (copy) a public repo, change their copy, and send you a **pull request** ("please take
   my change"). You review it and merge it, or not. Nobody can change your repo without your permission.
5. **Issues** are the public bug reports and requests.

## The repositories

| Repo | Visibility | What's in it |
| --- | --- | --- |
| your existing `ukiyo` repo | private, untouched | your history, `legacy\` with your old scripts and hand photos, everything as it was |
| `project-ukiyo` | public | the code and docs (everything in this folder except the private things below), and the **Releases** with the zip and installer |
| `ukiyo-community` | public | community game scripts and `index.json` (from `community_template\`) |

No separate repo is needed for "the build": the built zip and installer go on `project-ukiyo`'s Releases page,
and anyone can rebuild them from the code with `packaging\build.py`.

**Never put in a public repo:** `legacy\` (it contains photos of your hands in `legacy\dataset\` and old
experiments), `recordings\`, `models\`, `user\`, `dist\`, `build\`, `.venv\`, `.claude\`, `CLAUDE.md` (the private working notes), any `.env` file, and
the private repo's history. The public repo starts with a **fresh history** (one first commit), because anything
that was ever committed stays visible in history even after it's deleted.

## One-time setup

1. **Names to check first.** Search the trademark registers for "Ukiyo" in classes 9 and 42 (software, games):
   India (ipindia.gov.in), USA (USPTO), WIPO Global Brand Database. A game named "UKIYO" by Seaknot Studios /
   Shueisha Games exists. If in doubt, ask a trademark agent before publishing. Renaming before launch is cheap.
2. **Create the two public repos** on github.com (New repository): `project-ukiyo` and `ukiyo-community`, both
   public, **without** a README, licence or .gitignore (they come from here).
3. **Make the public copy** of this project (fresh history, without the private folders) and push it. Claude can
   do this with your OK; the first push opens a GitHub sign-in in your browser.
4. **Community repo**: push the contents of `community_template\` to `ukiyo-community`. Put a copy of
   `ukiyo_core.py` in its `tools\` folder (the README explains). The app already reads the list from
   `DEFAULT_COMMUNITY_URL` in `launcher.py`: `https://raw.githubusercontent.com/Alta-04/ukiyo-community/main/index.json`.
   On `ukiyo-community`, Settings: keep **Issues** on (sharing and reporting are issue forms), and under
   Actions > General allow GitHub Actions. The robot then runs by itself (see that repo's README).
5. **Settings on `project-ukiyo`** (Settings tab):
   - Features: Issues on. Discussions optional.
   - Security: turn on **Private vulnerability reporting**, so security reports can come in privately.
   - Branch protection for `main` (optional): require pull requests, so nothing lands by accident.
6. **Contributor licence agreement**: nothing to install. Every pull request opens with a note
   (`.github/pull_request_template.md`) asking the contributor to comment `I have read CLA.md and I agree`. The
   repo's own CLA bot (`.github/workflows/cla.yml` and `.github/cla.py`) then records it the first time in
   `.github/cla-signatures.json` and labels the pull request **CLA signed**. **Only merge pull requests with that
   label.** It reacts to comments only: GitHub blocks `pull_request_target` by default since December 2026, so
   the bot can't greet new pull requests itself. If `CLA.md` ever changes, raise its version and `CLA_VERSION` in
   `cla.py`.
   **The bot writes `.github/cla-signatures.json` straight to the public repo:** it isn't in your private
   copy, so when you copy a new version into the public repo, never delete or overwrite that file.
7. **A lawyer, once** (recommended before the first company deal): have `COMMERCIAL.md`, `CLA.md` and a
   commercial licence agreement template reviewed by an Indian lawyer familiar with software licensing.
8. **Taxes**: money from commercial licences is income. Talk to a chartered accountant before the first payment.

## Each release

1. Update `APP_VERSION` in `ukiyo_core.py` and add the changes to `CHANGELOG.md`.
2. Run the checks: `.venv\Scripts\python.exe ukiyo_core.py --selftest`, and `--check` on each game.
3. Build: `.venv\Scripts\python.exe packaging\build.py`. You get, in `dist\`:
   `Ukiyo-<version>-windows.zip`, `Ukiyo-<version>-setup.exe`, and a `.sha256` file for each.
4. Try them on your PC: start `dist\Ukiyo\Ukiyo.exe`, play a game, and install with the setup.exe once.
   Ideally also on a second PC without Python.
5. Commit and push the code (the public repo).
6. On GitHub: Releases > Draft a new release > tag `v<version>` > title "Ukiyo <version>". Paste the changelog
   section, then the checksums (the contents of the two `.sha256` files), and this note:
   > Windows may warn that Ukiyo is unrecognised (it isn't code-signed). Check the checksum, then More info >
   > Run anyway. Controller games need the free ViGEmBus driver from its official page (see README).
   > Use at your own risk; see DISCLAIMER.md.
   Attach the zip, the setup.exe and both `.sha256` files. Publish.
7. Check the release page downloads and the checksum matches (`Get-FileHash`).

## If something goes wrong

- **A broken release**: edit the release and mark it "pre-release" or delete its files, publish a fixed version
  with a higher number. Never replace a file under the same version: people's checksums would stop matching.
- **A harmful community script**: open a *Report a script* issue on `ukiyo-community` yourself: the owner's
  report hides it at once (it moves to `hidden/`). To stop someone sharing, add their GitHub name to
  `tools/blocked.txt`. Players who installed it keep their copy, so tell them in an issue.
- **A security report**: reply, fix privately, release, then credit the reporter (if they want).
