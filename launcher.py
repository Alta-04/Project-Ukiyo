# Project Ukiyo. Copyright (C) 2026 Roger E. SPDX-License-Identifier: GPL-3.0-only, with the additional permissions and terms in NOTICE.md
"""Ukiyo launcher: the app window. Open it, click a game card, play with your body.

    .venv\\Scripts\\python.exe launcher.py

A pywebview window (HTML/CSS/JS in ui/) over this file. The page can only call the methods of `Api`; it never
touches the camera, the inputs or the disk itself. Each game runs as its own process (games/<name>.py), so a
crashing script can't take the launcher down, and only one plays at a time (one webcam).
"""
from __future__ import annotations

import base64
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

import ukiyo_core as core

ROOT = core.DATA_DIR                  # the player's things: games, user settings, covers (see ukiyo_core.DATA_DIR)
APP = core.APP_DIR                    # what ships with Ukiyo: the page, the AI kit, the built-in games
GAMES_DIR = ROOT / "games"
UI_DIR = APP / "ui"
USER_DIR = ROOT / "user"
COVERS_DIR = USER_DIR / "covers"
REMOVED_DIR = USER_DIR / "removed_games"
SHIPPED_GAMES = APP / ("builtin_games" if core.FROZEN else "games")
KIT_EXAMPLES_DIR = APP / ("kit_examples" if core.FROZEN else "games")
GODOT_DIR = ROOT / "godot"            # copied out of the exe on start, so the player can open it
GODOT_PLUGIN = GODOT_DIR / "addons" / "ukiyo"
GODOT_STARTER = GODOT_DIR / "godot_starter.py"
SETTINGS_FILE = USER_DIR / "settings.json"
# shipped with Ukiyo (no first-run warning, can't be removed). The runner is a demo for developers: it stays in the
# source code and the AI kit, but the packaged app doesn't show it as a game.
BUILT_IN = ("tsushima", "minecraft") if core.FROZEN else ("tsushima", "minecraft", "runner")
KIT_EXAMPLES = ("tsushima", "minecraft", "runner")      # the worked examples in the AI kit
IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".webp")
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}

IMPORT_WARNING = ("Scripts are made by other people and can contain malicious code. Review them yourself or with an "
                  "AI. Use at your own risk. Online games with anti-cheat may flag virtual input.")

DEFAULT_SETTINGS = {
    "theme": None,                  # "light" | "dark" | None = follow Windows
    "show_overlay": True,           # small always-on-top status window while playing
    "overlay_camera": True,         # your camera (with the skeleton) inside that window; its Camera button switches it
    "camera_window": False,         # also the game's own big camera window (skeleton + move list)
    "camera": 0,
    "online_covers": True,          # look up card artwork by the game's title
    "steamgriddb_key": "",          # the player's own key; Ukiyo never ships one
    "skip_import_warning": False,
    "trusted": [],                  # imported scripts whose warning was accepted
    "imported": [],                 # scripts added with the + card
    "community_url": "",            # another community list ("" = Ukiyo's own)
    "community": {},                # game id -> {id, version, sha256, list, installed}: scripts installed from a list
    "names": {},                    # game id -> the name the player gave its card (the script keeps its own)
    "moved_from": "",               # the folder an older Ukiyo kept your things in, copied from on first start
}


# =====================================================================================================
# Settings
# =====================================================================================================

class Settings:
    def __init__(self, path: Path = SETTINGS_FILE):
        self.path = path
        self._lock = threading.Lock()
        self.data = dict(DEFAULT_SETTINGS)
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                self.data.update({k: v for k, v in saved.items() if k in DEFAULT_SETTINGS
                                  and (DEFAULT_SETTINGS[k] is None or isinstance(v, type(DEFAULT_SETTINGS[k])))})
        except (OSError, ValueError):
            pass

    def get(self, key):
        return self.data.get(key, DEFAULT_SETTINGS.get(key))

    def update(self, changes: dict) -> dict:
        clean = {}
        for k, v in changes.items():
            if k not in DEFAULT_SETTINGS:
                raise ValueError(f"unknown setting {k!r}")
            if k == "theme" and v not in ("light", "dark", None):
                raise ValueError("theme is light or dark")
            if k == "camera":
                v = int(v)
                if not 0 <= v <= 9:
                    raise ValueError("camera is a number from 0 to 9")
            if k in ("show_overlay", "overlay_camera", "camera_window", "online_covers", "skip_import_warning"):
                v = bool(v)
            if k == "steamgriddb_key":
                v = str(v).strip()
            if k == "community_url":
                v = check_list_url(str(v or ""))
            if k in ("community", "names") and not isinstance(v, dict):
                raise ValueError(f"{k} is a dict")
            clean[k] = v
        if not clean:
            return self.public()
        with self._lock:
            self.data.update(clean)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
        return self.public()

    def public(self) -> dict:
        """Settings for the page (the key is only reported as set or not)."""
        d = {k: v for k, v in self.data.items() if k not in ("trusted", "imported", "steamgriddb_key", "community", "names")}
        d["steamgriddb_key_set"] = bool(self.data.get("steamgriddb_key"))
        return d


# =====================================================================================================
# Game scripts: read without running them
# =====================================================================================================

def read_script(path: Path) -> dict:
    """Name, output, help text, gestures and needed core API of a game script, read from its source (never run)."""
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        info = core.script_info("", path.name)
        info["error"] = f"can't read the file ({e})"
        return info
    return core.script_info(source, path.name)


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    s = re.sub(r"^[^a-z]+", "", s)[:40]
    return s or "game"


# =====================================================================================================
# Cover art: your own picture > a looked-up cover > (none: the page draws ink art from the title)
# =====================================================================================================

EDITION_WORDS = {"director", "directors", "s", "cut", "edition", "definitive", "remastered", "remaster", "goty",
                 "game", "of", "the", "year", "complete", "deluxe", "ultimate", "enhanced", "special",
                 "anniversary", "hd", "standard", "legacy", "collection", "java", "bedrock", "pc", "for", "windows"}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower().replace("™", "").replace("®", "")).strip()


def title_matches(wanted: str, found: str) -> bool:
    """Same game? Exact, nearly exact, or the same title plus edition words ("... Director's Cut"). Spin-offs
    ("Minecraft Dungeons") don't count: a wrong picture is worse than none."""
    a, b = _norm(wanted), _norm(found)
    if not a or not b:
        return False
    if a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9:
        return True
    for short, long in ((a, b), (b, a)):
        if long.startswith(short + " ") and set(long[len(short):].split()) <= EDITION_WORDS:
            return True
    return False


class Covers:
    USER_AGENT = "Ukiyo-launcher"
    MAX_BYTES = 5 * 1024 * 1024

    def __init__(self, settings: Settings, push, folder: Path = COVERS_DIR, games_dir: Path = GAMES_DIR):
        self.settings, self.push, self.folder, self.games_dir = settings, push, folder, games_dir
        self.index_path = folder / "index.json"
        self._lock = threading.Lock()
        self._busy: set = set()
        self.fetch = self._fetch                        # tests swap this

    # --- what a card shows
    def image(self, gid: str) -> Optional[dict]:
        for base in (self.games_dir / gid, self.folder / f"{gid}.custom"):
            for ext in IMAGE_TYPES:
                p = base.with_suffix(base.suffix + ext) if base.suffix else base.with_suffix(ext)
                if p.is_file():
                    return {"src": self._data_uri(p), "source": "yours"}
        p = self.folder / f"{gid}.jpg"
        if p.is_file():
            entry = self._index().get(gid, {})
            return {"src": self._data_uri(p), "source": entry.get("source", "online")}
        return None

    @staticmethod
    def _data_uri(p: Path) -> str:
        return f"data:{MIME.get(p.suffix.lower(), 'image/jpeg')};base64," + base64.b64encode(p.read_bytes()).decode()

    def _index(self) -> dict:
        try:
            d = json.loads(self.index_path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _set_index(self, gid, entry):
        with self._lock:
            d = self._index()
            if entry is None:
                d.pop(gid, None)
            else:
                d[gid] = entry
            self.folder.mkdir(parents=True, exist_ok=True)
            self.index_path.write_text(json.dumps(d, indent=1), encoding="utf-8")

    # --- your own picture
    def set_custom(self, gid: str, src: Path):
        if src.suffix.lower() not in IMAGE_TYPES:
            raise ValueError("pick a .png, .jpg or .webp picture")
        if src.stat().st_size > self.MAX_BYTES:
            raise ValueError("that picture is over 5 MB")
        self.clear_custom(gid)
        self.folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, self.folder / f"{gid}.custom{src.suffix.lower()}")

    def clear_custom(self, gid: str):
        for ext in IMAGE_TYPES:
            (self.folder / f"{gid}.custom{ext}").unlink(missing_ok=True)

    # --- looked up online, in the background, once per title
    def lookup(self, gid: str, title: str, force: bool = False):
        if not self.settings.get("online_covers"):
            return
        entry = self._index().get(gid)
        if not force and entry and entry.get("title") == title:
            return                                          # already looked (found or not)
        with self._lock:
            if gid in self._busy:
                return
            self._busy.add(gid)
        threading.Thread(target=self._lookup, args=(gid, title), daemon=True).start()

    def _lookup(self, gid, title):
        try:
            found = None
            key = self.settings.get("steamgriddb_key")
            sources = [("steamgriddb", lambda: self._steamgriddb(title, key))] if key else []
            sources.append(("steam", lambda: self._steam(title)))
            for source, finder in sources:
                try:
                    url = finder()
                except Exception as e:                      # one source failing never stops the other
                    print(f"[covers] {source} lookup for {title!r} failed: {e}")
                    url = None
                if url:
                    data = self.fetch(url, image=True)
                    if data:
                        found = source
                        self.folder.mkdir(parents=True, exist_ok=True)
                        (self.folder / f"{gid}.jpg").write_bytes(data)
                        break
            if not found:
                (self.folder / f"{gid}.jpg").unlink(missing_ok=True)
            self._set_index(gid, {"title": title, "source": found or "none", "checked": time.strftime("%Y-%m-%d")})
            self.push({"event": "cover", "id": gid, "cover": self.image(gid)})
        finally:
            with self._lock:
                self._busy.discard(gid)

    def forget(self, gid: str):
        (self.folder / f"{gid}.jpg").unlink(missing_ok=True)
        self._set_index(gid, None)

    def _fetch(self, url: str, image: bool = False, headers: Optional[dict] = None) -> Optional[bytes]:
        req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT, **(headers or {})})
        with urllib.request.urlopen(req, timeout=8) as r:
            ctype = r.headers.get("Content-Type", "")
            if image and not ctype.startswith("image/"):
                return None
            data = r.read(self.MAX_BYTES + 1)
            return None if len(data) > self.MAX_BYTES else data

    def _json(self, url, headers=None):
        data = self.fetch(url, headers=headers) if headers else self.fetch(url)
        return json.loads(data.decode("utf-8")) if data else None

    def _steam(self, title: str) -> Optional[str]:
        """Steam's public store search (no key). The wide 'header' picture of the best-matching game."""
        q = urllib.parse.quote(title)
        d = self._json(f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=US") or {}
        for item in d.get("items", []):
            if item.get("type") == "app" and title_matches(title, item.get("name", "")):
                tiny = item.get("tiny_image") or ""
                if "capsule_231x87" in tiny:
                    return tiny.split("?")[0].replace("capsule_231x87.jpg", "header.jpg")
                return f"https://cdn.akamai.steamstatic.com/steam/apps/{int(item['id'])}/header.jpg"
        return None

    def _steamgriddb(self, title: str, key: str) -> Optional[str]:
        """SteamGridDB (the player's own API key): community artwork for any game, wide format."""
        h = {"Authorization": f"Bearer {key}"}
        base = "https://www.steamgriddb.com/api/v2"
        d = self._json(f"{base}/search/autocomplete/{urllib.parse.quote(title)}", headers=h) or {}
        game = next((g for g in d.get("data", []) if title_matches(title, g.get("name", ""))), None)
        if not game:
            return None
        g = self._json(f"{base}/grids/game/{int(game['id'])}?dimensions=460x215,920x430", headers=h) or {}
        grids = g.get("data") or []
        return grids[0].get("url") if grids else None


# =====================================================================================================
# Community: game scripts other players share, listed in an index.json in a public GitHub repo
# =====================================================================================================

# The list Ukiyo opens by default. Empty until the public community repo exists; it will look like
# "https://raw.githubusercontent.com/<owner>/<repo>/main/index.json". Players can point Settings at another list.
DEFAULT_COMMUNITY_URL = "https://raw.githubusercontent.com/Alta-04/ukiyo-community/main/index.json"
COMMUNITY_SCHEMA = 1
ENTRY_ID = re.compile(r"[a-z][a-z0-9_]{0,99}")      # "elden_ring", or "elden_ring_by_<github name>" when shared
MAX_SHARE = 60 * 1024                                 # what a GitHub issue (the upload form) can hold
ENTRY_FILE = re.compile(r"[A-Za-z0-9_\-]+(/[A-Za-z0-9_\-]+)*\.py")
SHA256 = re.compile(r"[0-9a-f]{64}")


def check_list_url(url: str) -> str:
    """A community list address Ukiyo will open: https anywhere, http only on this PC (testing), or a local
    folder / file. Returns it cleaned up (a folder or a path becomes a file:// address)."""
    url = (url or "").strip()
    if not url:
        return ""
    if not re.match(r"^[a-z][a-z0-9+.\-]*://", url, re.I):                # a path on this PC
        p = Path(url).expanduser()
        if p.is_dir():
            p = p / "index.json"
        if not p.is_file():
            raise ValueError("that isn't a web address (https://...) or an index.json on this PC")
        return p.resolve().as_uri()
    u = urllib.parse.urlsplit(url)
    scheme, host = u.scheme.lower(), (u.hostname or "").lower()
    if scheme == "https" and host:
        return url
    if scheme == "http" and host in ("127.0.0.1", "localhost", "::1"):
        return url
    if scheme == "file":
        return url
    raise ValueError("the community list must be an https:// address (plain http only works for this PC)")


def script_url(index_url: str, file: str) -> str:
    """Where a listed script lives: next to (or below) the index, never anywhere else."""
    if not isinstance(file, str) or not ENTRY_FILE.fullmatch(file):
        raise ValueError(f"bad script path {file!r} in the list")
    url = urllib.parse.urljoin(index_url, file)
    base, got = urllib.parse.urlsplit(index_url), urllib.parse.urlsplit(url)
    folder = base.path.rsplit("/", 1)[0] + "/"
    if (got.scheme, got.netloc) != (base.scheme, base.netloc) or not got.path.startswith(folder):
        raise ValueError(f"script {file!r} points outside the list's folder")
    return url


def list_repo(index_url: str) -> Optional[str]:
    """The GitHub repository a community list lives in (where its upload and report forms are), from the list's
    raw.githubusercontent.com address; None for a list anywhere else."""
    u = urllib.parse.urlsplit(index_url or "")
    parts = u.path.strip("/").split("/")
    if u.scheme == "https" and (u.hostname or "").lower() == "raw.githubusercontent.com" and len(parts) >= 3 and \
            all(re.fullmatch(r"[A-Za-z0-9_.\-]{1,100}", x) for x in parts[:2]):
        return f"https://github.com/{parts[0]}/{parts[1]}"
    return None


def clean_entry(e) -> Optional[dict]:
    """One listed script, checked and trimmed; None if it's unusable."""
    if not isinstance(e, dict):
        return None

    def text(key, n, default=""):
        v = e.get(key, default)
        return " ".join(str(v).split())[:n] if isinstance(v, (str, int, float)) else default

    gid = e.get("id")
    sha = str(e.get("sha256", "")).lower()
    if not isinstance(gid, str) or not ENTRY_ID.fullmatch(gid) or not SHA256.fullmatch(sha):
        return None
    if not isinstance(e.get("file"), str) or not ENTRY_FILE.fullmatch(e["file"]):
        return None
    needs = e.get("needs_gestures", [])
    needs = [str(n)[:24] for n in needs if isinstance(n, str)][:12] if isinstance(needs, list) else []
    requires = e.get("requires", 1)
    return {"id": gid, "file": e["file"], "sha256": sha, "name": text("name", 80) or gid, "author": text("author", 60),
            "game": text("game", 80), "about": text("about", 240), "version": text("version", 20) or "1",
            "updated": text("updated", 20), "needs_gestures": needs,
            "output": e.get("output") if e.get("output") in ("keyboard", "controller", "network") else "keyboard",
            "requires": requires if isinstance(requires, int) else 1}


class Community:
    MAX_INDEX = 1024 * 1024
    MAX_SCRIPT = 256 * 1024
    USER_AGENT = "Ukiyo-launcher"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.url = ""
        self.entries: dict = {}                # id -> entry, from the last list fetched
        self.fetched = 0.0
        self.skipped = 0
        self._scripts: dict = {}               # sha256 -> verified source text
        self.fetch = self._fetch               # tests swap this

    def list_url(self) -> str:
        return self.settings.get("community_url") or DEFAULT_COMMUNITY_URL

    def _fetch(self, url: str, limit: int) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT, "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f"{url} is bigger than {limit // 1024} KB")
        return data

    def load(self, refresh: bool = False) -> dict:
        """Fetch the list (or reuse the one fetched in the last 5 minutes)."""
        url = self.list_url()
        if not url:
            return {"ok": False, "no_url": True}
        url = check_list_url(url)
        if refresh or url != self.url or time.time() - self.fetched > 300:
            try:
                data = json.loads(self.fetch(url, self.MAX_INDEX).decode("utf-8"))
            except (OSError, ValueError) as e:                 # URLError and JSON errors are both in here
                reason = getattr(e, "reason", None) or e
                return {"ok": False, "error": f"couldn't get the community list ({reason})", "url": url}
            if not isinstance(data, dict) or data.get("schema") != COMMUNITY_SCHEMA or \
                    not isinstance(data.get("scripts"), list):
                return {"ok": False, "url": url,
                        "error": "that address isn't a Ukiyo community list (or it needs a newer Ukiyo)"}
            entries, skipped = {}, 0
            for raw in data["scripts"][:1000]:
                e = clean_entry(raw)
                if e is None or e["id"] in entries:
                    skipped += 1
                    continue
                entries[e["id"]] = e
            self.url, self.entries, self.fetched, self.skipped = url, entries, time.time(), skipped
        return {"ok": True, "url": self.url, "skipped": self.skipped}

    def source(self, cid: str) -> str:
        """A listed script's text, downloaded and checked against the list's fingerprint (sha256)."""
        e = self.entries.get(cid)
        if e is None:
            raise ValueError("that script isn't on the community list any more: refresh the list")
        if e["sha256"] in self._scripts:
            return self._scripts[e["sha256"]]
        import hashlib
        data = self.fetch(script_url(self.url, e["file"]), self.MAX_SCRIPT)
        if hashlib.sha256(data).hexdigest() != e["sha256"]:
            raise ValueError(f"{e['name']}: the download doesn't match the list (it changed or was tampered "
                             f"with), so Ukiyo won't use it. Refresh the list and try again.")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError(f"{e['name']}: the script isn't readable text")
        self._scripts[e["sha256"]] = text
        return text


# =====================================================================================================
# A running game (its own process)
# =====================================================================================================

NOISE = re.compile(r"^(INFO: |WARNING: All log messages|W0000|I0000|E0000|WARNING: Logging before|\s*$)")


class Session:
    def __init__(self, push, settings: Settings):
        self.push, self.settings = push, settings
        self.proc: Optional[subprocess.Popen] = None
        self.game: Optional[dict] = None
        self.tail: list = []
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, game: dict, path: Path, python: str = sys.executable):
        """The game runs as its own process: `python -u script.py`, or `Ukiyo.exe --run-game script.py` when
        packaged (the exe carries its own Python)."""
        with self._lock:
            if self.running:
                raise RuntimeError(f"{self.game['name']} is still running: stop it first")
            env = dict(os.environ, UKIYO_LAUNCHER="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", UKIYO_HOME=str(ROOT),
                       UKIYO_CAMERA=str(self.settings.get("camera")),
                       UKIYO_WINDOW="1" if self.settings.get("camera_window") else "0",
                       UKIYO_FEED="1" if self.settings.get("show_overlay") and self.settings.get("overlay_camera") else "0")
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self.game, self.tail = game, []
            cmd = [python, "--run-game", str(path)] if core.FROZEN else [python, "-u", str(path)]
            self.proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         encoding="utf-8", errors="replace", creationflags=flags)
            self.push({"event": "state", "state": "starting", "game": game["name"], "id": game["id"]})
            threading.Thread(target=self._read, args=(self.proc, game), daemon=True).start()

    def _read(self, proc, game):
        stopped_cleanly = False
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line.startswith("@ukiyo "):
                try:
                    event = json.loads(line[7:])
                except ValueError:
                    continue
                if event.get("event") == "state" and event.get("state") == "stopped":
                    stopped_cleanly = True
                    continue                                # reported once below, with the exit code
                event.setdefault("id", game["id"])
                self.push(event)
            elif not NOISE.match(line):
                self.tail = (self.tail + [line])[-60:]
                self.push({"event": "output", "line": line})
        code = proc.wait()
        if code == 0 or stopped_cleanly:
            self.push({"event": "state", "state": "stopped", "game": game["name"], "id": game["id"]})
        else:
            last = next((l for l in reversed(self.tail) if l.strip()), "")
            self.push({"event": "state", "state": "error", "game": game["name"], "id": game["id"],
                       "error": f"the script stopped with an error (exit code {code}). {last}".strip()})

    def send(self, cmd: str) -> bool:
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return False
        try:
            proc.stdin.write(cmd + "\n")
            proc.stdin.flush()
            return True
        except OSError:
            return False

    def stop(self, wait: float = 4.0, block: bool = False):
        """Ask the script to stop (it lets go of every key and button), force it after `wait` seconds."""
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return
        self.send("stop")
        try:
            proc.stdin.close()                              # stdin closing also means stop
        except OSError:
            pass

        def force():
            try:
                proc.wait(wait)
            except subprocess.TimeoutExpired:
                proc.kill()
                self.push({"event": "warning", "message": "The game didn't stop by itself, so Ukiyo closed it. "
                                                          "If a key seems stuck, press it once."})
        if block:
            force()
        else:
            threading.Thread(target=force, daemon=True).start()


# =====================================================================================================
# Gesture studio: the camera runs in the launcher (only while no game is playing)
# =====================================================================================================

class Studio:
    COUNTDOWN, RECORD = 3.0, 4.0

    def __init__(self, push, settings: Settings, store: Optional[core.GestureStore] = None):
        self.push, self.settings = push, settings
        self.store = store or core.GestureStore()
        self._thread = None
        self._stop = threading.Event()
        self._rec = None                    # {"name", "hand", "append", "start", "feats"}
        self._reload = True

    @property
    def open(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.open:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        t = self._thread
        if t is not None:
            t.join(3)
        self._thread, self._rec = None, None

    def record(self, name: str, hand: str, append: bool):
        if not self.open:
            raise RuntimeError("open the camera first")
        if self._rec:
            raise RuntimeError("already recording")
        core.check_gesture_name(name)
        if not append and self.store.path(name).is_file():
            raise ValueError(f"you already have a gesture called {name}: use Add snapshots on it, or pick another name")
        if hand not in ("any", "Left", "Right"):
            raise ValueError("hand is any, Left or Right")
        self._rec = {"name": name, "hand": hand, "append": append, "start": time.perf_counter(), "feats": [],
                     "seen": []}

    def reload(self):
        self._reload = True

    def _custom(self) -> dict:
        found = {}
        for n in self.store.names():
            try:
                found[n] = self.store.load(n)
            except core.GestureError:
                pass
        return found

    def _loop(self):
        cam = tracker = None
        try:
            cam = core.Camera(int(self.settings.get("camera")))
            if not cam.opened:
                self.push({"event": "studio_state", "state": "stopped", "error": "no camera found"})
                return
            tracker = core.Tracker()
            hands = core.Hands()
            self.push({"event": "studio_state", "state": "running"})
            next_push = 0.0
            while not self._stop.is_set():
                if self._reload:
                    hands.custom, self._reload = self._custom(), False
                image = cam.read()
                if image is None:
                    self.push({"event": "studio_state", "state": "stopped", "error": "the camera stopped sending frames"})
                    return
                frame = tracker.process(image)
                hands.update(frame)
                ev = {"event": "studio", "hands": [], "phase": "idle"}
                rec = self._rec
                if rec:
                    t = time.perf_counter() - rec["start"]
                    if t < self.COUNTDOWN:
                        ev.update(phase="countdown", countdown=self.COUNTDOWN - t)
                    else:
                        for h in frame.hands:
                            if rec["hand"] in ("any", h.label):
                                rec["feats"].append(core.hand_features(h.landmarks, h.label))
                                rec["seen"].append(h.gesture if (h.gesture_score or 0) >= hands.min_confidence else None)
                                break
                        ev.update(phase="recording", progress=min(1.0, (t - self.COUNTDOWN) / self.RECORD),
                                  collected=sum(f is not None for f in rec["feats"]))
                        if t >= self.COUNTDOWN + self.RECORD:
                            self._finish(rec)
                now = time.perf_counter()
                if now >= next_push:
                    next_push = now + 1 / 15
                    for h in frame.hands:
                        m = hands.recorded_match(h)                 # this hand's own match, not just its side's
                        ev["hands"].append({"hand": h.label, "points": [[round(l.x, 4), round(l.y, 4)] for l in h.landmarks],
                                            "builtin": h.gesture if h.gesture_score >= hands.min_confidence else None,
                                            "custom": m[0] if m else None, "match": round(m[1]) if m else None})
                    self.push(ev)
        except Exception as e:                              # a camera/tracker failure closes the studio, not the app
            self.push({"event": "studio_state", "state": "stopped", "error": str(e)})
        finally:
            if cam is not None:
                cam.release()
            if tracker is not None:
                tracker.close()
            self._rec = None

    def _finish(self, rec):
        self._rec = None
        try:
            existing = self.store.load(rec["name"]) if rec["append"] else None
            g = core.build_gesture(rec["name"], rec["feats"], "normal", existing, seen=rec["seen"])
            self.store.save(g)
            self._reload = True
            self.push({"event": "studio_saved", "name": g.name, "samples": len(g.samples), "looks_like": g.looks_like})
        except core.GestureError as e:
            self.push({"event": "studio_failed", "error": str(e)})


# =====================================================================================================
# The AI kit: everything an AI needs to write a game script
# =====================================================================================================

AI_KIT_DIR = APP / "ai_kit"
KIT_README = """Ukiyo AI kit (core {core}, script API {api})

1. Open PROMPT.md, fill in the part about your game at the bottom.
2. Start a chat with an AI (Claude, ChatGPT, Gemini...), attach the files in this kit, and paste PROMPT.md.
3. Save the script it writes as a .py file and add it in Ukiyo with the + card on the Games page.
4. Press Play. If something goes wrong, copy what Ukiyo says back to the AI.

REFERENCE.md   the API (the AI should read this first)
examples/      the three games that come with Ukiyo
recipes/       ready-made moves: melee, fighting, shooter, racing, bow, flying
ukiyo_core.py  the engine (for reference: scripts use it, nobody edits it)

Licence: Project Ukiyo, Copyright (C) 2026 Roger E, GPL-3.0 with additional permissions (LICENSE.txt,
NOTICE.md). The script you make with this kit is yours: it may be under any licence (permission A), and you
may copy from the examples and recipes freely (permission B).
"""
# The licence travels with every copy of Ukiyo's code that the app hands out (the kits).
LEGAL_FILES = {"LICENSE.txt": APP / "LICENSE", "NOTICE.md": APP / "NOTICE.md", "COMMERCIAL.md": APP / "COMMERCIAL.md"}


def ai_kit_files() -> dict:
    """{name inside the kit: Path or text}"""
    files = {"README.txt": KIT_README.format(core=core.CORE_VERSION, api=core.API_VERSION),
             "PROMPT.md": AI_KIT_DIR / "PROMPT.md", "REFERENCE.md": AI_KIT_DIR / "REFERENCE.md",
             "ukiyo_core.py": APP / "ukiyo_core.py", **LEGAL_FILES}
    for p in sorted((AI_KIT_DIR / "recipes").glob("*.py")):
        files[f"recipes/{p.name}"] = p
    for gid in KIT_EXAMPLES:
        files[f"examples/{gid}.py"] = KIT_EXAMPLES_DIR / f"{gid}.py"
    return files


def make_ai_kit(dest: Path) -> Path:
    """The kit as a .zip (dest ends in .zip) or as a folder."""
    return _write_kit(ai_kit_files(), Path(dest), "ukiyo_ai_kit")


# Developers (beta): Ukiyo's own code, its layers, to build a game on in any engine
DEV_KIT_DIR = APP / "dev_kit"


def dev_kit_files() -> dict:
    """{name inside the download: Path}: the core, the layer guide, examples, and the Godot folder (plugin + demo)."""
    files = {"README.md": DEV_KIT_DIR / "README.md", "requirements.txt": DEV_KIT_DIR / "requirements.txt",
             "ukiyo_core.py": APP / "ukiyo_core.py",
             "examples/send_every_move.py": APP / "godot" / "godot_starter.py", **LEGAL_FILES}
    for p in sorted((DEV_KIT_DIR / "examples").glob("*.py")):
        files[f"examples/{p.name}"] = p
    godot = APP / "godot"
    for p in sorted(godot.rglob("*")):
        rel = p.relative_to(godot)
        if p.is_file() and rel.parts[0] not in (".godot", "runner") and p.suffix != ".import":
            files[f"godot/{rel.as_posix()}"] = p
    return files


def make_dev_kit(dest: Path) -> Path:
    """Ukiyo's code for developers, as a .zip (dest ends in .zip) or as a folder."""
    return _write_kit(dev_kit_files(), Path(dest), "ukiyo_code")


def _write_kit(files: dict, dest: Path, top: str) -> Path:
    import zipfile
    if dest.suffix.lower() == ".zip":
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".zip.tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for name, src in files.items():
                arc = f"{top}/{name}"
                z.writestr(arc, src) if isinstance(src, str) else z.write(src, arc)
        os.replace(tmp, dest)
        return dest
    if dest.exists():
        shutil.rmtree(dest)
    for name, src in files.items():
        out = dest / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(src, encoding="utf-8") if isinstance(src, str) else shutil.copyfile(src, out)
    return dest


def copy_to_clipboard(text: str):
    """Windows clipboard (clip.exe takes UTF-16 with a BOM, so any language works)."""
    subprocess.run(["clip"], input=text.encode("utf-16"), check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


# =====================================================================================================
# Backend: everything the page can ask for
# =====================================================================================================

class Backend:
    def __init__(self, push, games_dir: Path = GAMES_DIR, settings: Optional[Settings] = None):
        self.push = push
        self.games_dir = games_dir
        self.settings = settings or Settings()
        self.covers = Covers(self.settings, push, games_dir=games_dir)
        self.session = Session(push, self.settings)
        self.studio = Studio(push, self.settings)
        self.community = Community(self.settings)
        self._outputs = None

    # --- setup / this PC
    def setup_status(self) -> dict:
        models = all((core.MODELS_DIR / n).is_file() or (core.LEGACY_MODELS_DIR / n).is_file()
                     for n in core.MODEL_URLS)
        if self._outputs is None:
            self._outputs = core.check_outputs()
        kb, pad = self._outputs["keyboard"], self._outputs["gamepad"]
        return {"ready": models, "models": models, "keyboard": {"ok": kb[0], "message": kb[1]},
                "gamepad": {"ok": pad[0], "message": pad[1]}, "core": core.CORE_VERSION, "api": core.API_VERSION,
                "version": core.APP_VERSION, "folder": str(core.EXE_DIR), "data": str(ROOT),
                "notes": folder_notes(self.settings)}

    def run_setup(self) -> dict:
        try:
            core.ensure_models(log=lambda m: self.push({"event": "setup_log", "message": m}))
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": f"couldn't get the tracking models: {e}"}

    # --- games
    def _paths(self) -> list:
        return sorted(self.games_dir.glob("*.py"), key=lambda p: (p.stem not in BUILT_IN,
                      BUILT_IN.index(p.stem) if p.stem in BUILT_IN else 0, p.stem))

    def game(self, gid: str) -> dict:
        path = self.games_dir / f"{gid}.py"
        if not re.fullmatch(r"[A-Za-z0-9_\-]+", gid or "") or not path.is_file():
            raise ValueError("that game isn't in the games folder any more")
        return self._describe(path)

    def _describe(self, path: Path) -> dict:
        g = read_script(path)
        g["script_name"] = g["name"]
        own = self.settings.get("names").get(path.stem)
        if own:
            g["name"] = own
        have = set(self.studio.store.names())
        g["missing"] = [n for n in g["needs"] if n not in have]
        g["optional_missing"] = [n for n in g["optional"] if n not in have]
        g["built_in"] = path.stem in BUILT_IN
        g["imported"] = path.stem in self.settings.get("imported")
        g["cover"] = self.covers.image(path.stem)
        return g

    def games(self) -> list:
        out = [self._describe(p) for p in self._paths()]
        for g in out:
            if not g["cover"] and not g["error"]:
                self.covers.lookup(g["id"], g["name"])
        return out

    def import_script(self, src: str, overwrite: bool = False) -> dict:
        src = Path(src)
        if src.suffix.lower() != ".py" or not src.is_file():
            return {"ok": False, "error": "pick a Python game script (.py)"}
        info = read_script(src)
        if info["error"] and "newer Ukiyo" not in info["error"]:
            return {"ok": False, "error": f"{src.name}: {info['error']}"}
        gid = slug(src.stem)
        dest = self.games_dir / f"{gid}.py"
        if gid in BUILT_IN:
            gid = slug(src.stem + "_mine")
            dest = self.games_dir / f"{gid}.py"
        if dest.exists() and not overwrite:
            if dest.read_bytes() == src.read_bytes():
                return {"ok": True, "id": gid, "same": True}
            return {"ok": False, "conflict": True, "id": gid,
                    "error": f"There's already a game script called {dest.name}. Replace it?"}
        self.games_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        imported = list(self.settings.get("imported"))
        trusted = [t for t in self.settings.get("trusted") if t != gid]      # a replaced script is warned about again
        if gid not in imported:
            imported.append(gid)
        self.settings.update({"imported": imported, "trusted": trusted,
                              "community": {k: v for k, v in self.settings.get("community").items() if k != gid}})
        self.covers.forget(gid)
        return {"ok": True, "id": gid, "name": info["name"], "flags": self._flags(dest)}

    @staticmethod
    def _flags(path: Path) -> list:
        try:
            return core.scan_script(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            return []

    # --- community
    def _community_gid(self, cid: str) -> Optional[str]:
        """The game id a community script was installed as (if it's still in the games folder)."""
        for gid, rec in self.settings.get("community").items():
            if rec.get("id") == cid and (self.games_dir / f"{gid}.py").is_file():
                return gid
        return None

    def community_list(self, refresh: bool = False) -> dict:
        r = self.community.load(refresh)
        if not r["ok"]:
            return r
        import hashlib
        records = self.settings.get("community")
        out = []
        for e in sorted(self.community.entries.values(), key=lambda e: e["name"].lower()):
            item = dict(e)
            gid = self._community_gid(e["id"])
            item["installed_as"] = gid
            if gid is None:
                item["status"] = "available"
            else:
                rec = records[gid]
                item["installed_version"] = rec.get("version", "")
                item["status"] = "installed" if rec.get("sha256") == e["sha256"] else "update"
                try:
                    local = hashlib.sha256((self.games_dir / f"{gid}.py").read_bytes()).hexdigest()
                    item["edited"] = local != rec.get("sha256")
                except OSError:
                    item["edited"] = False
            item["too_new"] = e["requires"] > core.API_VERSION
            out.append(item)
        return {"ok": True, "url": r["url"], "skipped": r["skipped"], "scripts": out,
                "api": core.API_VERSION, "can_report": bool(list_repo(r["url"]))}

    def _list_repo(self) -> str:
        repo = list_repo(check_list_url(self.community.list_url()))
        if not repo:
            raise ValueError("your Community list isn't on GitHub, so Ukiyo can't open its forms")
        return repo

    def share_game(self, gid: str, opener=os.startfile if os.name == "nt" else None) -> dict:
        """Share a game on the community list: copy its script and open the list's upload form on GitHub, where
        the player pastes it and submits. Ukiyo itself sends nothing."""
        g = self.game(gid)
        if gid in BUILT_IN:
            raise ValueError("this game comes with Ukiyo: everyone has it already")
        source = (self.games_dir / f"{gid}.py").read_text(encoding="utf-8")
        if len(source.encode("utf-8")) > MAX_SHARE:
            raise ValueError(f"the script is over {MAX_SHARE // 1024} KB, more than the upload form holds")
        if g.get("error"):
            raise ValueError(f"fix the script first: {g['error']}")
        repo = self._list_repo()
        name = re.sub(r"_+", "_", re.sub(r"[^a-z0-9_]", "_", gid.lower())).strip("_")
        name = re.sub(r"^[^a-z]+", "", name)[:40].rstrip("_") or "my_game"
        copy_to_clipboard(source)
        url = f"{repo}/issues/new?" + urllib.parse.urlencode(
            {"template": "share.yml", "title": f"Share: {g['name']}", "file-name": name})
        opener(url)
        return {"ok": True, "file": name, "url": url}

    def report_script(self, cid: str, opener=os.startfile if os.name == "nt" else None) -> dict:
        """Open the list's report form on GitHub with this script's id filled in."""
        if not isinstance(cid, str) or not ENTRY_ID.fullmatch(cid):
            raise ValueError("that isn't a script on the list")
        repo = self._list_repo()
        url = f"{repo}/issues/new?" + urllib.parse.urlencode(
            {"template": "report.yml", "title": f"Report: {cid}", "script-id": cid})
        opener(url)
        return {"ok": True, "url": url}

    def community_code(self, cid: str) -> dict:
        source = self.community.source(cid)
        e = self.community.entries[cid]
        info = core.script_info(source, f"{cid}.py")
        return {"ok": True, "id": cid, "name": e["name"], "code": source, "flags": core.scan_script(source),
                "problem": info["error"]}

    def community_install(self, cid: str, accepted: bool = False) -> dict:
        import hashlib
        source = self.community.source(cid)
        e = self.community.entries[cid]
        info = core.script_info(source, f"{cid}.py")
        if info["error"]:
            return {"ok": False, "error": f"{e['name']}: {info['error']}"}
        flags = core.scan_script(source)
        if flags and not accepted:
            return {"ok": False, "confirm": True, "id": cid, "name": e["name"], "flags": flags}
        gid = self._community_gid(cid)
        updating = gid is not None
        if gid is None:                                     # a free name in the games folder
            base = cid if cid not in BUILT_IN else f"{cid}_shared"
            gid, n = base, 2
            while (self.games_dir / f"{gid}.py").exists():
                gid, n = f"{base}_{n}", n + 1
        if self.session.running and self.session.game and self.session.game["id"] == gid:
            return {"ok": False, "error": "stop the game first"}
        dest = self.games_dir / f"{gid}.py"
        kept = None
        if updating:                                        # the old copy is kept, not deleted
            REMOVED_DIR.mkdir(parents=True, exist_ok=True)
            backup = REMOVED_DIR / f"{gid}-{time.strftime('%Y%m%d-%H%M%S')}.py"
            shutil.copyfile(dest, backup)
            kept = str(backup.relative_to(ROOT) if backup.is_relative_to(ROOT) else backup)
        self.games_dir.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".py.tmp")
        tmp.write_bytes(source.encode("utf-8"))
        os.replace(tmp, dest)
        records = dict(self.settings.get("community"))
        records[gid] = {"id": cid, "version": e["version"], "sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
                        "list": self.community.url, "installed": time.strftime("%Y-%m-%d")}
        imported = list(self.settings.get("imported"))
        if gid not in imported:
            imported.append(gid)
        self.settings.update({"community": records, "imported": imported,
                              "trusted": [t for t in self.settings.get("trusted") if t != gid]})
        self.covers.forget(gid)
        return {"ok": True, "id": gid, "name": info["name"], "updated": updating, "kept": kept}

    def rename_game(self, gid: str, name: str) -> dict:
        """The name on a game's card (and on the Playing page). Empty = back to the name in the script."""
        g = self.game(gid)
        name = " ".join(str(name or "").split())[:60]
        names = dict(self.settings.get("names"))
        if name and name != g["script_name"]:
            names[gid] = name
        else:
            names.pop(gid, None)
        self.settings.update({"names": names})
        return {"ok": True, "id": gid, "name": names.get(gid, g["script_name"]), "reset": gid not in names}

    # --- developers
    def add_godot_starter(self) -> dict:
        """The Godot starter script (ships with Ukiyo) as a game card, trusted like the built-in games."""
        r = self.import_script(str(GODOT_STARTER))
        if r.get("conflict"):
            return {"ok": False, "error": f"you already have a different script called {r['id']}.py: rename or "
                                          f"remove it first"}
        if r.get("ok"):
            self.settings.update({"trusted": sorted(set(self.settings.get("trusted")) | {r["id"]})})
            r["name"] = r.get("name") or read_script(GODOT_STARTER)["name"]
        return r

    @staticmethod
    def install_godot_plugin(project: str) -> dict:
        """Copy addons/ukiyo into a Godot project. An older copy there is kept next to it, not deleted."""
        project = Path(project)
        if not (project / "project.godot").is_file():
            return {"ok": False, "error": "that folder isn't a Godot project (it has no project.godot)"}
        dest = project / "addons" / "ukiyo"
        kept = None
        if dest.exists():
            old = dest.with_name(f"ukiyo.old-{time.strftime('%Y%m%d-%H%M%S')}")
            shutil.move(str(dest), old)
            kept = str(old)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(GODOT_PLUGIN, dest, ignore=shutil.ignore_patterns("*.uid", "*.import"))
        return {"ok": True, "path": str(dest), "kept": kept, "project": project.name}

    def remove_game(self, gid: str) -> dict:
        g = self.game(gid)
        if g["built_in"]:
            return {"ok": False, "error": "the games that come with Ukiyo can't be removed"}
        if self.session.running and self.session.game and self.session.game["id"] == gid:
            return {"ok": False, "error": "stop the game first"}
        REMOVED_DIR.mkdir(parents=True, exist_ok=True)
        dest = REMOVED_DIR / f"{gid}-{time.strftime('%Y%m%d-%H%M%S')}.py"
        shutil.move(str(self.games_dir / f"{gid}.py"), dest)               # kept, not deleted
        self.settings.update({"imported": [x for x in self.settings.get("imported") if x != gid],
                              "trusted": [x for x in self.settings.get("trusted") if x != gid],
                              "community": {k: v for k, v in self.settings.get("community").items() if k != gid},
                              "names": {k: v for k, v in self.settings.get("names").items() if k != gid}})
        self.covers.clear_custom(gid)
        self.covers.forget(gid)
        kept = dest.relative_to(ROOT) if dest.is_relative_to(ROOT) else dest
        return {"ok": True, "kept": str(kept)}

    # --- play
    def play(self, gid: str, accepted: bool = False, dont_ask: bool = False) -> dict:
        g = self.game(gid)
        if g["error"]:
            return {"ok": False, "error": g["error"]}
        if g["missing"]:
            return {"ok": False, "missing": g["missing"], "name": g["name"]}
        warn = (not g["built_in"] and gid not in self.settings.get("trusted")
                and not self.settings.get("skip_import_warning"))
        if warn and not accepted:
            return {"ok": False, "warn": IMPORT_WARNING, "name": g["name"],
                    "flags": self._flags(self.games_dir / f"{gid}.py")}
        if accepted:
            changes = {"trusted": sorted(set(self.settings.get("trusted")) | {gid})}
            if dont_ask:
                changes["skip_import_warning"] = True
            self.settings.update(changes)
        if self.session.running:
            return {"ok": False, "error": f"{self.session.game['name']} is still running: stop it first"}
        if self.studio.open:
            self.studio.stop()
            self.push({"event": "studio_state", "state": "stopped"})
        try:
            self.session.start(g, self.games_dir / f"{gid}.py")
        except (OSError, RuntimeError) as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True, "game": g["name"], "id": gid}

    def control(self, cmd: str) -> dict:
        if cmd == "stop":
            self.session.stop()
            return {"ok": True}
        if cmd in ("calibrate", "pause", "resume"):
            return {"ok": self.session.send(cmd)}
        return {"ok": False, "error": f"unknown command {cmd!r}"}

    # --- gestures
    def gestures(self) -> dict:
        used: dict = {}
        for p in self._paths():
            g = read_script(p)
            for n in g["needs"]:
                used.setdefault(n, []).append(g["name"])
            for n in g["optional"]:
                used.setdefault(n, []).append(g["name"] + " (optional)")
        mine = []
        for n in self.studio.store.names():
            try:
                cg = self.studio.store.load(n)
                created = json.loads(self.studio.store.path(n).read_text(encoding="utf-8")).get("created", "")
                mine.append({"name": n, "samples": len(cg.samples), "tolerance": cg.tolerance, "created": created,
                             "used_by": used.get(n, [])})
            except (core.GestureError, OSError, ValueError) as e:
                mine.append({"name": n, "error": str(e), "used_by": used.get(n, [])})
        wanted = sorted(n for n in used if n not in {g["name"] for g in mine})
        return {"ok": True, "gestures": mine, "builtin": list(core.GESTURES),
                "wanted": [{"name": n, "used_by": used[n]} for n in wanted]}

    def set_gesture_tolerance(self, name: str, tolerance: str) -> dict:
        if tolerance not in core.TOLERANCE:
            return {"ok": False, "error": "tolerance is strict, normal or loose"}
        try:
            g = self.studio.store.load(name)
        except core.GestureError as e:
            return {"ok": False, "error": str(e)}
        g.tolerance = tolerance
        self.studio.store.save(g)
        self.studio.reload()
        return {"ok": True}

    def delete_gesture(self, name: str) -> dict:
        try:
            ok = self.studio.store.delete(name)
        except core.GestureError as e:
            return {"ok": False, "error": str(e)}
        self.studio.reload()
        return {"ok": ok}

    def studio_start(self) -> dict:
        if self.session.running:
            return {"ok": False, "error": "a game is using the camera: stop it first"}
        self.studio.start()
        return {"ok": True}

    def studio_record(self, name, hand, append=False) -> dict:
        try:
            self.studio.record(name, hand, bool(append))
            return {"ok": True}
        except (ValueError, RuntimeError) as e:
            return {"ok": False, "error": str(e)}

    # --- uninstall
    def uninstall_info(self) -> dict:
        return {"ok": True, "can": core.FROZEN, "remove": [str(p) for p in uninstall_targets()],
                "installed": (core.EXE_DIR / "unins000.exe").is_file()}

    def uninstall(self) -> dict:
        if not core.FROZEN:
            raise RuntimeError("this is Ukiyo's source code, not an installed Ukiyo: there's nothing to uninstall")
        self.shutdown()
        start_removal(uninstall_targets())
        return {"ok": True}

    def shutdown(self):
        self.studio.stop()
        self.session.stop(wait=4.0, block=True)


# =====================================================================================================
# The window
# =====================================================================================================

def _ok(fn):
    """Run a page request; any problem comes back as {ok: False, error} instead of an exception in the page."""
    try:
        r = fn()
        return r if isinstance(r, (dict, list)) else {"ok": True}
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as e:
        return {"ok": False, "error": str(e)}


class Api:
    """The only things the page can ask for."""

    def __init__(self, backend: Backend):
        self._b = backend
        self._window = None

    def setup_status(self):
        return _ok(self._b.setup_status)

    def run_setup(self):
        return _ok(self._b.run_setup)

    def games(self):
        return _ok(self._b.games)

    def add_game(self, overwrite_path=None):
        """The + card: pick a .py file (or replace the one picked before)."""
        if overwrite_path:
            return _ok(lambda: self._b.import_script(overwrite_path, overwrite=True))
        import webview
        picked = self._window.create_file_dialog(webview.OPEN_DIALOG, file_types=("Python game scripts (*.py)",))
        if not picked:
            return {"ok": False, "cancelled": True}
        path = picked[0]
        r = _ok(lambda: self._b.import_script(path))
        if r.get("conflict"):
            r["path"] = path
        return r

    def remove_game(self, gid):
        return _ok(lambda: self._b.remove_game(gid))

    def play(self, gid, accepted=False, dont_ask=False):
        return _ok(lambda: self._b.play(gid, bool(accepted), bool(dont_ask)))

    def rename_game(self, gid, name):
        return _ok(lambda: self._b.rename_game(str(gid), name))

    def control(self, cmd):
        return _ok(lambda: self._b.control(cmd))

    def choose_cover(self, gid):
        import webview
        self._b.game(gid)
        picked = self._window.create_file_dialog(webview.OPEN_DIALOG,
                                                 file_types=("Pictures (*.png;*.jpg;*.jpeg;*.webp)",))
        if not picked:
            return {"ok": False, "cancelled": True}

        def go():
            self._b.covers.set_custom(gid, Path(picked[0]))
            return {"ok": True, "cover": self._b.covers.image(gid)}
        return _ok(go)

    def reset_cover(self, gid):
        """Back to automatic: drop your picture and look the cover up again."""
        def go():
            g = self._b.game(gid)
            self._b.covers.clear_custom(gid)
            self._b.covers.forget(gid)
            self._b.covers.lookup(gid, g["name"], force=True)
            return {"ok": True, "cover": self._b.covers.image(gid), "online": bool(self._b.settings.get("online_covers"))}
        return _ok(go)

    def open_script(self, gid):
        def go():
            self._b.game(gid)
            os.startfile(str(self._b.games_dir / f"{gid}.py"))            # the player's own editor
            return {"ok": True}
        return _ok(go)

    def open_folder(self, which):
        def go():
            folder = {"games": self._b.games_dir, "gestures": core.GESTURES_DIR, "godot": GODOT_DIR, "ukiyo": ROOT,
                      "logs": LOG_DIR, "old": Path(self._b.settings.get("moved_from") or ROOT)}[which]
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
            return {"ok": True}
        return _ok(go)

    def add_godot_starter(self):
        return _ok(self._b.add_godot_starter)

    def install_godot_plugin(self):
        import webview
        picked = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not picked:
            return {"ok": False, "cancelled": True}
        folder = picked if isinstance(picked, str) else picked[0]
        return _ok(lambda: self._b.install_godot_plugin(folder))

    def save_ai_kit(self):
        import webview
        picked = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="ukiyo_ai_kit.zip",
                                                 file_types=("Zip files (*.zip)",))
        if not picked:
            return {"ok": False, "cancelled": True}
        path = Path(picked if isinstance(picked, str) else picked[0])
        if path.suffix.lower() != ".zip":
            path = path.with_suffix(".zip")
        return _ok(lambda: {"ok": True, "path": str(make_ai_kit(path))})

    def save_dev_kit(self):
        import webview
        picked = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="ukiyo_code.zip",
                                                 file_types=("Zip files (*.zip)",))
        if not picked:
            return {"ok": False, "cancelled": True}
        path = Path(picked if isinstance(picked, str) else picked[0])
        if path.suffix.lower() != ".zip":
            path = path.with_suffix(".zip")
        return _ok(lambda: {"ok": True, "path": str(make_dev_kit(path))})

    def open_dev_kit_folder(self):
        def go():
            folder = make_dev_kit(USER_DIR / "ukiyo_code")
            os.startfile(str(folder))
            return {"ok": True, "path": str(folder)}
        return _ok(go)

    def open_ai_kit_folder(self):
        def go():
            folder = make_ai_kit(USER_DIR / "ai_kit")
            os.startfile(str(folder))
            return {"ok": True, "path": str(folder)}
        return _ok(go)

    def copy_prompt(self):
        def go():
            copy_to_clipboard((AI_KIT_DIR / "PROMPT.md").read_text(encoding="utf-8"))
            return {"ok": True}
        return _ok(go)

    def gestures(self):
        return _ok(self._b.gestures)

    def delete_gesture(self, name):
        return _ok(lambda: self._b.delete_gesture(name))

    def set_gesture_tolerance(self, name, tolerance):
        return _ok(lambda: self._b.set_gesture_tolerance(name, tolerance))

    def studio_start(self):
        return _ok(self._b.studio_start)

    def studio_record(self, name, hand, append=False):
        return _ok(lambda: self._b.studio_record(name, hand, append))

    def studio_stop(self):
        return _ok(lambda: self._b.studio.stop())

    def community_list(self, refresh=False):
        return _ok(lambda: self._b.community_list(bool(refresh)))

    def community_code(self, cid):
        return _ok(lambda: self._b.community_code(str(cid)))

    def community_install(self, cid, accepted=False):
        return _ok(lambda: self._b.community_install(str(cid), bool(accepted)))

    def share_game(self, gid):
        return _ok(lambda: self._b.share_game(str(gid)))

    def report_script(self, cid):
        return _ok(lambda: self._b.report_script(str(cid)))

    def open_link(self, name):
        """Open one of Ukiyo's known pages (LINKS) in the browser. The page names it; it can't pass an address."""
        def go():
            if name not in LINKS:
                raise ValueError("Ukiyo doesn't know that page")
            os.startfile(LINKS[name])
            return {"ok": True}
        return _ok(go)

    def open_doc(self, name):
        """Open one of Ukiyo's legal texts (DOCS) in the player's text viewer."""
        def go():
            if name not in DOCS:
                raise ValueError("Ukiyo doesn't know that document")
            packaged, source = DOCS[name]
            path = core.EXE_DIR / packaged if core.FROZEN else APP / source
            if not path.is_file():
                raise ValueError(f"{path.name} is missing from Ukiyo's folder: it comes with every Ukiyo download")
            os.startfile(str(path))
            return {"ok": True}
        return _ok(go)

    def uninstall_info(self):
        return _ok(self._b.uninstall_info)

    def save_backup(self):
        import webview
        picked = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename=time.strftime("Ukiyo backup %Y-%m-%d.zip"),
                                                 file_types=("Zip files (*.zip)",))
        if not picked:
            return {"ok": False, "cancelled": True}
        path = Path(picked if isinstance(picked, str) else picked[0])
        if path.suffix.lower() != ".zip":
            path = path.with_suffix(".zip")
        return _ok(lambda: {"ok": True, "path": str(make_backup(path))})

    def uninstall(self):
        def go():
            r = self._b.uninstall()
            window = self._window
            threading.Timer(1.5, lambda: window and window.destroy()).start()   # let the page say goodbye first
            return r
        return _ok(go)

    def settings(self):
        return self._b.settings.public()

    def set_settings(self, changes):
        def go():
            if not isinstance(changes, dict):
                raise ValueError("nothing to change")
            allowed = {k: v for k, v in changes.items() if k in ("theme", "show_overlay", "overlay_camera", "camera_window",
                       "camera", "online_covers", "steamgriddb_key", "skip_import_warning", "community_url")}
            saved = self._b.settings.update(allowed)
            if "theme" in allowed:
                self._b.push({"event": "theme", "theme": saved["theme"]})
            return {"ok": True, **saved}
        return _ok(go)


class _OverlayApi:
    """What the overlay page may call: only its Camera button."""

    def __init__(self, overlay):
        self._ov = overlay

    def camera(self):
        return self._ov.camera_on()

    def toggle_camera(self):
        return self._ov.toggle_camera()


class Overlay:
    """The small always-on-top status window shown while a game plays, with your camera in it (the game sends a small
    picture through its pipe; the Camera button hides it and tells the game to stop sending). It never takes focus,
    so the game keeps the keyboard."""
    W, H, CAM_H = 300, 140, 225                     # the camera box is 4:3

    def __init__(self, webview, settings: Settings, send=None):
        self._webview, self.settings, self._send = webview, settings, send or (lambda cmd: False)
        self.window = None
        self._lock = threading.Lock()
        self._picture, self._wake = None, threading.Event()
        threading.Thread(target=self._feeder, daemon=True).start()

    def camera_on(self) -> bool:
        return bool(self.settings.get("overlay_camera"))

    def _height(self) -> int:
        return self.H + (self.CAM_H if self.camera_on() else 0)

    def toggle_camera(self) -> bool:
        on = not self.camera_on()
        self.settings.update({"overlay_camera": on})
        self._send("feed on" if on else "feed off")
        if not on:
            self._picture = None
        win = self.window
        if win is not None:
            try:
                win.resize(self.W, self._height())
            except Exception:
                pass
        return on

    def _feeder(self):
        """Hands the newest camera picture to the page; if the page is slower than the camera, older ones are
        skipped (evaluate_js waits for the page)."""
        while True:
            self._wake.wait()
            self._wake.clear()
            pic, win = self._picture, self.window
            if pic and win is not None and self.camera_on():
                try:
                    win.evaluate_js(f'window.ukiyoFeed && window.ukiyoFeed("{pic}")')
                except Exception:
                    pass

    def on_event(self, event):
        if event.get("event") == "feed":
            jpg = event.get("jpg")
            if self.window is not None and isinstance(jpg, str) and re.fullmatch(r"[A-Za-z0-9+/=]*", jpg):
                self._picture = jpg
                self._wake.set()
            return
        if event.get("event") == "state":
            if event["state"] in ("starting", "running", "paused"):
                self._open()
            elif event["state"] in ("stopped", "error"):
                self.close()
        win = self.window
        if win is not None:
            try:
                win.evaluate_js(f"window.ukiyoEvent && window.ukiyoEvent({json.dumps(event)})")
            except Exception:
                pass

    def _open(self):
        with self._lock:
            if self.window is not None or not self.settings.get("show_overlay"):
                return
            x = y = None
            try:
                screen = self._webview.screens[0]
                x, y = screen.width - self.W - 24, 24
            except Exception:
                pass
            self.window = self._webview.create_window(
                "Ukiyo overlay", (UI_DIR / "overlay.html").as_uri(), js_api=_OverlayApi(self), width=self.W,
                height=self._height(), x=x, y=y, resizable=False, frameless=True, easy_drag=True, on_top=True,
                focus=False, shadow=True)

    def close(self):
        with self._lock:
            win, self.window, self._picture = self.window, None, None
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass


def main() -> int:
    if not webview2_ok():
        log.line("Microsoft Edge WebView2 isn't on this PC")
        if message_box("Ukiyo needs Microsoft Edge WebView2 to draw its window. It comes with Windows 11 and most "
                       "Windows 10 PCs, but it isn't on this one.\n\nOpen Microsoft's download page now? Install the "
                       "\"Evergreen\" runtime, then start Ukiyo again.", yes_no=True):
            os.startfile(LINKS["webview2"])
        return 1
    import webview

    window = overlay = None
    logged = ("state", "warning", "output", "setup_log", "studio_failed")

    def push(event):
        if event.get("event") in logged:
            log.line(f"[{event['event']}] " + (event.get("line") or event.get("message") or event.get("error")
                                               or " ".join(str(event.get(k, "")) for k in ("state", "game"))))
        if overlay is not None and event.get("event") in ("state", "status", "calibrated", "theme", "feed"):
            overlay.on_event(event)
        if window is not None and event.get("event") != "feed":       # the camera picture is for the overlay only
            try:
                window.evaluate_js(f"window.ukiyoEvent && window.ukiyoEvent({json.dumps(event)})")
            except Exception:
                pass

    backend = Backend(push)
    overlay = Overlay(webview, backend.settings, send=backend.session.send)
    api = Api(backend)
    window = webview.create_window("Ukiyo", (UI_DIR / "index.html").as_uri(), js_api=api,
                                   width=1120, height=760, min_size=(860, 580))
    api._window = window
    window.events.closed += overlay.close
    try:
        webview.start()
    finally:
        backend.shutdown()
    return 0


# =====================================================================================================
# Ukiyo's folder: the log, start-up checks, moving an older version's things, backup and uninstall
# =====================================================================================================

LOG_DIR = USER_DIR / "logs"
# The only pages the app opens (the page asks for one by name; it can't pass an address).
LINKS = {
    "driver": "https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0",    # the gamepad driver's official release
    "webview2": "https://developer.microsoft.com/microsoft-edge/webview2/",
    "repo": "https://github.com/Alta-04/project-ukiyo",                     # Ukiyo's project page (Settings > About)
}
# Ukiyo's legal texts, for Settings' About buttons: next to Ukiyo.exe when packaged, in the project when from source.
DOCS = {"licence": ("LICENSE.txt", "LICENSE"), "notice": ("NOTICE.txt", "NOTICE.md"),
        "third_party": ("THIRD-PARTY-NOTICES.txt", "THIRD-PARTY-NOTICES.txt"),
        "disclaimer": ("DISCLAIMER.txt", "DISCLAIMER.md"), "privacy": ("PRIVACY.txt", "PRIVACY.md"),
        "commercial": ("COMMERCIAL.txt", "COMMERCIAL.md")}
FILE_LIST = "ukiyo-files.txt"       # written into _internal by packaging/build.py: every file this version ships
DATA_FOLDERS = ("games", "gestures", "models", "user", "godot", "recordings")   # the player's side of the folder
WEBVIEW2_IDS = ("{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}", "{2CD8A007-E189-409D-A2C8-9AF4EF3C72AA}",
                "{0D50BFEC-CD6A-4F9A-964C-C7416E3ACB10}", "{65C35B14-6C1D-4122-AC46-7148CC9D6497}")


class Log:
    """user/logs/ukiyo.log: what happened while Ukiyo was open (the last three runs are kept: ukiyo.1.log is the
    run before). Text only, never camera pictures, and it stays on this PC: a player can attach it to a bug report.
    Also stands in for the missing console of the packaged exe (print and errors land here)."""
    MAX = 2_000_000                     # stop writing past ~2 MB (a script printing every frame shouldn't fill the disk)

    def __init__(self, folder: Path = LOG_DIR):
        self.path = folder / "ukiyo.log"
        self._lock = threading.Lock()
        self._size = 0
        self._f = None
        try:
            folder.mkdir(parents=True, exist_ok=True)
            for i in (2, 1):
                newer = folder / ("ukiyo.log" if i == 1 else f"ukiyo.{i - 1}.log")
                if newer.exists():
                    os.replace(newer, folder / f"ukiyo.{i}.log")
            self._f = open(self.path, "w", encoding="utf-8", errors="replace")
        except OSError:
            self._f = None              # another Ukiyo has it open, or the folder is read-only: no log this time

    def write(self, text: str):
        if self._f is None or not text:
            return
        with self._lock:
            if self._size > self.MAX:
                return
            self._size += len(text)
            try:
                self._f.write(text if self._size <= self.MAX else text + "\n[the log is full: nothing more this run]\n")
                self._f.flush()
            except (OSError, ValueError):
                pass

    def flush(self):
        pass

    def line(self, message: str):
        self.write(time.strftime("%H:%M:%S ") + str(message).rstrip("\n") + "\n")


log = Log.__new__(Log)                  # a closed log until start_log() opens the real one
log._f, log._lock, log._size = None, threading.Lock(), 0


def start_log():
    """Open the log for this run and send stray output and crashes into it."""
    global log
    import platform
    import traceback
    log = Log()
    log.line(f"Ukiyo {core.APP_VERSION} (core {core.CORE_VERSION}, script API {core.API_VERSION}), "
             f"Windows {platform.version()}, {'packaged' if core.FROZEN else 'from source'}")
    log.line(f"Ukiyo's folder: {core.EXE_DIR}   your things: {ROOT}")
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log

    def crashed(kind, value, tb):
        log.write("".join(traceback.format_exception(kind, value, tb)))
    sys.excepthook = crashed
    threading.excepthook = lambda a: crashed(a.exc_type, a.exc_value, a.exc_traceback)


def _inside(path: Path, folder: str) -> bool:
    p, f = os.path.normcase(str(path)), os.path.normcase(folder.rstrip("\\/"))
    return p == f or p.startswith(f + os.sep)


_file_check = None


def _check_files() -> tuple:
    """(left over, missing): files in _internal this version didn't ship, and files it shipped that are gone.
    Only the packaged app has the list (build.py writes it)."""
    global _file_check
    if _file_check is None:
        _file_check = ((), ())
        listed = APP / FILE_LIST
        if core.FROZEN and listed.is_file():
            ship = {l.strip() for l in listed.read_text(encoding="utf-8").splitlines()
                    if l.strip().startswith("_internal/")}
            have = {"_internal/" + f.relative_to(APP).as_posix() for f in APP.rglob("*") if f.is_file()}
            have.discard("_internal/" + FILE_LIST)
            _file_check = (sorted(have - ship), sorted(ship - have))
    return _file_check


def folder_notes(settings: Settings) -> list:
    """Things worth knowing about where Ukiyo lives, for the Settings page: [{text, open?}]."""
    notes = []
    if core.FROZEN and not os.environ.get("UKIYO_HOME") and ROOT == core.FALLBACK_DATA_DIR:
        notes.append({"text": f"Ukiyo can't save into its own folder ({core.EXE_DIR}), so your games, gestures and "
                              f"settings are in {ROOT} instead. To keep everything in one folder, move Ukiyo somewhere "
                              f"you can save files, like C:\\Games\\Ukiyo.", "open": "ukiyo"})
    temp = os.environ.get("TEMP") or os.environ.get("TMP")
    if core.FROZEN and temp and _inside(core.EXE_DIR, temp):
        notes.append({"text": "Ukiyo is running from a temporary folder, probably straight from inside the zip. "
                              "Windows may delete that folder, with your games and settings. Close Ukiyo, extract the "
                              "zip (right-click it, Extract All), and start Ukiyo.exe from the extracted folder."})
    clouds = [os.environ.get(v) for v in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")]
    if any(c and _inside(ROOT, c) for c in clouds):
        notes.append({"text": "Ukiyo's folder is inside OneDrive. OneDrive may upload Ukiyo's files or lock them for a "
                              "moment while it syncs, which can slow Ukiyo down or stop a setting saving. If that "
                              "happens, move the Ukiyo folder out of OneDrive, for example to C:\\Games\\Ukiyo."})
    extra, missing = _check_files()
    if extra:
        notes.append({"text": f"Ukiyo's _internal folder has {len(extra)} file(s) an older version left behind. If "
                              "anything misbehaves: close Ukiyo, delete Ukiyo.exe and the _internal folder, then unzip "
                              "this version again. Your games, gestures and settings are in other folders and stay as "
                              "they are.", "open": "ukiyo"})
    if missing:
        notes.append({"text": f"{len(missing)} of Ukiyo's own files are missing from its _internal folder (an "
                              "antivirus may have taken one away). If anything misbehaves, unzip Ukiyo again into "
                              "this folder.", "open": "ukiyo"})
    old = settings.get("moved_from")
    if old and Path(old).is_dir() and Path(old) != ROOT:
        notes.append({"text": f"Ukiyo copied your games, gestures and settings from the folder an older version used "
                              f"({old}). This version doesn't use that folder: delete it whenever you like.",
                      "open": "old"})
    return notes


def move_old_data():
    """Older Ukiyo kept the player's things in %LOCALAPPDATA%\\Ukiyo. Now they live next to Ukiyo.exe: on this
    version's first start, copy them over. The old folder is left exactly as it was (nothing is deleted)."""
    old = core.FALLBACK_DATA_DIR
    if (not core.FROZEN or os.environ.get("UKIYO_HOME") or ROOT == old or SETTINGS_FILE.exists()
            or not (old / "user" / "settings.json").is_file()):
        return
    try:
        for name in DATA_FOLDERS:
            if (old / name).is_dir():
                shutil.copytree(old / name, ROOT / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("logs"))
        Settings(SETTINGS_FILE).update({"moved_from": str(old)})
        log.line(f"copied your things from {old}")
    except OSError as e:
        log.line(f"couldn't copy your things from {old}: {e}")


def webview2_ok() -> bool:
    """Is Microsoft Edge WebView2 (what draws Ukiyo's window) on this PC? Looked up where Microsoft registers it."""
    if sys.platform != "win32":
        return True
    import winreg
    places = ((winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\EdgeUpdate\Clients"),
              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients"),
              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\EdgeUpdate\Clients"))
    for hive, base in places:
        for wid in WEBVIEW2_IDS:
            try:
                with winreg.OpenKey(hive, base + "\\" + wid) as key:
                    version = str(winreg.QueryValueEx(key, "pv")[0])
                if int(version.split(".")[0]) >= 86:
                    return True
            except (OSError, ValueError):
                continue
    return False


def message_box(text: str, yes_no: bool = False) -> bool:
    """A plain Windows message box (for when Ukiyo's own window can't open). True if the player chose Yes/OK."""
    try:
        import ctypes
        flags = (0x04 if yes_no else 0x00) | 0x30                   # Yes/No or OK, warning icon
        return ctypes.windll.user32.MessageBoxW(None, text, "Ukiyo", flags) in (1, 6)
    except (OSError, AttributeError):
        print(text, file=sys.stderr)
        return False


def make_backup(dest: Path) -> Path:
    """Your games, gestures and settings in one .zip (not the tracking models: those download again; not looked-up
    artwork or logs). Unzip it next to a new Ukiyo.exe to get them back."""
    import zipfile
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("HOW TO RESTORE.txt",
                   "Your Ukiyo games, gestures and settings, saved " + time.strftime("%Y-%m-%d") + ".\r\n\r\n"
                   "To get them back: unzip this into your Ukiyo folder (the one with Ukiyo.exe in it) and let it\r\n"
                   "replace files, then start Ukiyo.\r\n")
        for name in ("games", "gestures", "user"):
            folder = ROOT / name
            for f in sorted(folder.rglob("*")) if folder.is_dir() else ():
                rel = f.relative_to(ROOT)
                if not f.is_file() or rel.parts[:2] in (("user", "logs"), ("user", "ai_kit"), ("user", "ukiyo_code")):
                    continue
                if rel.parts[:2] == ("user", "covers") and ".custom." not in f.name:
                    continue                                        # looked-up artwork stays out (it isn't yours)
                z.write(f, rel.as_posix())
    return dest


def uninstall_targets() -> list:
    """Everything uninstalling removes: Ukiyo's own files (the ones build.py listed) and the player's folders.
    Named one by one, never a whole folder, so Ukiyo unzipped straight into Downloads can't take Downloads with it."""
    if not core.FROZEN:
        return []
    listed = APP / FILE_LIST
    top = {"Ukiyo.exe", "_internal"}
    if listed.is_file():
        top |= {l.strip() for l in listed.read_text(encoding="utf-8").splitlines()
                if l.strip() and "/" not in l.strip()}
    out = [core.EXE_DIR / n for n in sorted(top)]
    out += [ROOT / n for n in DATA_FOLDERS]
    return [p for p in dict.fromkeys(out) if p.exists()]


def start_removal(targets: list):
    """Remove Ukiyo once it has closed: a hidden PowerShell waits for this process to end, runs the installer's
    uninstaller if Ukiyo was installed (so it leaves Windows' app list too), deletes each target, then the folders
    if that left them empty. The gamepad driver is a separate program and is left alone."""
    q = lambda p: "'" + str(p).replace("'", "''") + "'"
    folders = list(dict.fromkeys([core.EXE_DIR, ROOT]))
    unins = core.EXE_DIR / "unins000.exe"
    script = "\n".join([
        "$ErrorActionPreference = 'SilentlyContinue'",
        f"Wait-Process -Id {os.getpid()} -Timeout 120",
        "Start-Sleep -Milliseconds 800",
        f"if (Test-Path -LiteralPath {q(unins)}) {{ Start-Process -FilePath {q(unins)} "
        "-ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait }",
        *[f"Remove-Item -LiteralPath {q(t)} -Recurse -Force" for t in targets],
        *[f"if ((Test-Path -LiteralPath {q(d)}) -and -not (Get-ChildItem -LiteralPath {q(d)} -Force)) "
          f"{{ Remove-Item -LiteralPath {q(d)} -Force }}" for d in folders],
    ])
    log.line("uninstalling: removing " + ", ".join(str(t) for t in targets))
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
                      "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
                     creationflags=0x08000000 | 0x00000200,      # CREATE_NO_WINDOW, new process group (a fully
                     # detached PowerShell, with no console at all, quits before it starts)
                     close_fds=True, cwd=os.environ.get("TEMP") or None)


# =====================================================================================================
# Packaged Ukiyo.exe: one program that is also the game runner and the script tools
# =====================================================================================================

def sync_shipped(src: Path, dst: Path, key: str):
    """Copy files that ship inside the exe out to the player's folder: new files, and newer versions of files the
    player hasn't changed (a file they edited is left alone). What was copied is remembered in user/shipped.json.
    A file an older Ukiyo shipped that this one doesn't is moved to user/removed_games if the player never changed
    it (never deleted); a changed one stays where it is and becomes the player's own."""
    import hashlib
    record_path = USER_DIR / "shipped.json"
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = {}
    mine = record.setdefault(key, {})
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    changed = False
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        rel = f.relative_to(src).as_posix()
        out = dst / rel
        new = sha(f)
        if out.is_file():
            have = sha(out)
            if have == new or have != mine.get(rel):        # up to date, or the player changed it
                if have == new and mine.get(rel) != new:
                    mine[rel], changed = new, True
                continue
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, out)
        mine[rel], changed = new, True
    shipped_now = {f.relative_to(src).as_posix() for f in src.rglob("*") if f.is_file()}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for rel in sorted(set(mine) - shipped_now):
        out = dst / rel
        if out.is_file() and sha(out) == mine[rel]:
            name = Path(rel)
            keep = (REMOVED_DIR / f"{name.stem}-{stamp}{name.suffix}" if len(name.parts) == 1
                    else REMOVED_DIR / f"{key}-{stamp}" / name)
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(out), keep)
            for folder in out.parents:                       # tidy folders this left empty, up to dst
                if folder == dst or dst not in folder.parents or any(folder.iterdir()):
                    break
                folder.rmdir()
        del mine[rel]
        changed = True
    if changed:
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps(record, indent=1), encoding="utf-8")


def prepare_data_folder():
    """Packaged: put the built-in games and the Godot folder where the player can see and use them."""
    if not core.FROZEN:
        return
    try:
        sync_shipped(SHIPPED_GAMES, GAMES_DIR, "games")
        sync_shipped(APP / "godot", GODOT_DIR, "godot")
    except OSError as e:
        log.line(f"couldn't copy Ukiyo's files to {ROOT}: {e}")


def run_game(path: str) -> int:
    """Ukiyo.exe --run-game script.py: run a game script with the Python inside the exe (what `python -u` does)."""
    import runpy
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            try:
                stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
            except (AttributeError, ValueError):
                pass
    script = Path(path).resolve()
    sys.argv = [str(script)]
    sys.path.insert(0, str(script.parent))
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except Exception:
        import traceback
        traceback.print_exc()
        return 1
    return 0


def _attach_console():
    """Ukiyo.exe is a window app: started from a terminal with --check etc., print into that terminal."""
    if not core.FROZEN or sys.stdout is not None:
        return
    try:
        import ctypes
        if ctypes.windll.kernel32.AttachConsole(-1):                # the terminal that started us
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace", buffering=1)
            sys.stderr = sys.stdout
            print()
    except (OSError, AttributeError):
        pass


def entry(argv=None) -> int:
    """The program's front door, from source (python launcher.py) and as Ukiyo.exe."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "--run-game":
        return run_game(argv[1])
    if len(argv) == 2 and argv[0] == "--ai-kit":                   # build the kit without opening the app
        print(make_ai_kit(Path(argv[1])))
        return 0
    if len(argv) == 2 and argv[0] == "--dev-kit":                  # Ukiyo's code for developers, likewise
        print(make_dev_kit(Path(argv[1])))
        return 0
    if argv and argv[0] in ("--check", "--try", "--scan", "--selftest", "--camera-test", "--test-output",
                            "--list-gestures", "-h", "--help"):
        _attach_console()
        return core.main(argv)
    start_log()
    move_old_data()
    prepare_data_folder()
    try:
        return main()
    except Exception:
        import traceback
        log.write(traceback.format_exc())
        message_box(f"Ukiyo stopped because of an error. What happened is in its log:\n{log.path}")
        return 1


if __name__ == "__main__":
    sys.exit(entry())
