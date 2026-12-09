# Contributing to Project Ukiyo

Thanks for wanting to help. Ukiyo is a small project made by one person, Roger E, and it is **looked after
occasionally**, not actively: issues and pull requests may wait a long time, or get no reply. That's why it's open
source: you don't need anyone's permission to fork it, fix it, or make your own version (follow the licence:
keep the credit, mark your changes, keep it GPL).

## Before you start

- **Game scripts** go to the community repository, not here: Ukiyo's **Share** button puts them there (see its README). They can be under any licence you
  like (permission A in `NOTICE.md`).
- **Bugs**: open an issue with what you did, what happened and what you expected, your Windows version, and the
  log: Settings, "Open the log", `ukiyo.log`. The log is text only, but read it before posting: it shows your
  folder paths, which may contain your Windows user name.
- **Security problems**: don't open a public issue. See `SECURITY.md`.
- **Bigger changes**: open an issue first to talk about it, so your time isn't wasted.

## The contributor licence agreement

Project Ukiyo is offered under the GPL-3.0 and also under paid commercial licences (`COMMERCIAL.md`). For that to
work, every contribution must be licensed to the maintainer under `CLA.md`. You keep your copyright. To agree,
comment `I have read CLA.md and I agree` on your pull request (its description reminds you). The first time,
the CLA bot records it; it covers all your future pull requests, where the same comment just marks them.
Pull requests are only merged once the bot has labelled them **CLA signed**.

Only submit work you wrote yourself, or work you have the right to submit and whose licence you name. Don't
paste code from other projects, Stack Overflow answers or AI tools without saying so: say which tool or source
helped, so its licence can be checked.

## Working on the code

- Read [Rules and lessons](docs/HOW-IT-IS-BUILT.md#rules-and-lessons-for-working-on-the-code) first: frozen core
  commands, what never goes in a script, and the lessons that keep the move detection working.
- Windows, Python 3.14: `python -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -r requirements-windows.txt`.
- Run the app: `.venv\Scripts\python.exe launcher.py`.
- Check before sending: `.venv\Scripts\python.exe ukiyo_core.py --selftest`, and `--check` on any game script you
  touched.
- Detector behaviour changes get their own commit, labelled "DETECTOR CHANGE".
- Core commands are frozen once released: add new ones, never change existing ones.
- Keep `ai_kit/REFERENCE.md` in step with the core.
- Never add camera pictures, recordings of people, game artwork, MediaPipe model files or driver installers to
  the repository.

## Conduct

Be kind. See `CODE_OF_CONDUCT.md`.
