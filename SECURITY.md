# Security

## Reporting a problem

If you find a security problem in Project Ukiyo (for example a way for a community script, a community list,
a downloaded file or a web page to do something it shouldn't), please email **rogerworksofficial@gmail.com**
with "Ukiyo security" in the subject. Don't open a public issue until it's fixed.

Include what you found, how to reproduce it, and which version (Settings shows it). Ukiyo is looked after
occasionally by one person, so a reply can take weeks or a few months. Please keep the problem private until
then. You'll be credited in the release notes if you want to be.

## What Ukiyo protects, and what it can't

- **Game scripts are programs.** A game script is Python code and runs with your Windows user's permissions,
  like any program you start. Ukiyo can't make a harmful script safe. It shows a warning before the first run of
  any script you add, the Community page shows each script before installing it, and Ukiyo points out things
  worth a closer look (`--scan`), but these are hints, not a guarantee. Only run scripts you have read or trust.
- **Community downloads** are checked against the list's sha256 checksum, so a script changed after it was listed
  is refused. But the list itself is **not moderated**: anyone with a GitHub account can add a script, and a robot
  lists it after an automatic test. Reports from three people hide a script. You can point Ukiyo at another list.
- **The community robot** (in the `ukiyo-community` repository) runs shared scripts only in a job with read-only
  access and no token, and never pastes issue text into a command. A way around either is a security problem:
  please report it as above.
- **Camera pictures** stay on your PC (see `PRIVACY.md`).
- **The page inside Ukiyo's window** can only ask the app for a fixed set of actions (play a game from your
  games folder, open one of Ukiyo's folders, open one of a few known web pages...); it can't choose its own web
  addresses or start other programs.
- **Downloads of the app**: only get Ukiyo from its GitHub releases page:
  https://github.com/Alta-04/project-ukiyo/releases . Each release lists the SHA-256 checksum of its files.
  Ukiyo's exe is not code-signed, so Windows SmartScreen may warn you the first time.

## Supported versions

Only the latest release gets security fixes.
