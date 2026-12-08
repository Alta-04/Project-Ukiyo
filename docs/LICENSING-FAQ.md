# Ukiyo's licence in plain words

This page explains the licence simply. It is **not legal advice and not the licence itself**: the binding text
is the GNU GPL version 3 in `LICENSE`, plus the additional permissions and terms in `NOTICE.md`. If this page
and those differ, they win.

**Who owns Ukiyo?** Roger E holds the copyright. Ukiyo is free and open source: everyone gets the GPL's rights.

### Can I use Ukiyo for free? Even to make money?
Yes. Play, stream, make videos, use it at a gym, an arcade, a school or an event, at home or at work. Using
Ukiyo is never restricted and never costs anything.

### I wrote a game script. Does it have to be GPL?
No. Game scripts that use Ukiyo through its script API (`ai_kit/REFERENCE.md`) can be under any licence you
like, or none, and you can share or sell them. That's permission A in `NOTICE.md`. You can copy freely from
Ukiyo's example games and AI kit recipes into your scripts (permission B).

### But my script runs on Ukiyo's engine. Isn't that Ukiyo's code?
The engine stays Ukiyo's and stays GPL. Your script is your own work that uses the engine, like a song played
on someone else's guitar. Permission A makes sure that's clear. It doesn't cover copying the engine's code into
your script, or a changed engine.

### I made my own game that reads Ukiyo's network messages. Licence?
Any you like. A program that only talks to Ukiyo (UDP messages, or the files Ukiyo reads and writes) is a
separate program (permission C). The Godot plugin is MIT, so you can put it in any game, closed or open.

### Can I change Ukiyo and share my version?
Yes, under the GPL: share it with its full source code under the same licence, keep the credit line "Based on
Project Ukiyo by Roger E (link)" in its README and in its about or settings screen, and mark it clearly as a
changed version with its own name (`NOTICE.md`, `TRADEMARKS.md`).

### Can I sell Ukiyo or my version of it?
Yes, the GPL allows selling copies, as long as buyers get the source code and the same GPL rights (they may
share it on for free).

### Can a company put Ukiyo's code in a closed-source product?
Not under the GPL. It can buy a commercial licence from Roger E instead: see `COMMERCIAL.md`. That's how Ukiyo
earns money from companies.

### Why is there a contributor agreement?
If you send code to Ukiyo, you own the copyright to it. To keep offering Ukiyo under both the GPL and commercial
licences, Roger E needs your permission to use your code both ways. `CLA.md` gives that permission; you keep
your copyright. You agree once, with a click, on your first pull request.

### Can I call my fork "Ukiyo"?
No. Use your own name, and say it's based on Project Ukiyo (`TRADEMARKS.md`).

### What about the libraries inside the app?
They keep their own licences (Apache-2.0, BSD, MIT, the Python licence, OFL for the fonts and others), listed in
`THIRD-PARTY-NOTICES.txt` with their full texts in `THIRD-PARTY-LICENSES.txt`. Those licences all allow Ukiyo
to include them. Google's tracking models and the gamepad driver are not included at all.
