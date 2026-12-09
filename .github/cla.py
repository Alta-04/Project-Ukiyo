# SPDX-License-Identifier: GPL-3.0-only
"""The CLA bot (run by .github/workflows/cla.yml). Never runs or reads code from a pull request.

Every pull request opens with a note (.github/pull_request_template.md): comment "I have read CLA.md and I agree".
When the pull request's author does, the bot records it the first time in .github/cla-signatures.json (who, when,
which pull request, a link to the comment), replies, and puts the label "CLA signed" on the pull request. Later pull
requests: the same comment just adds the label. The maintainer merges only pull requests with that label.

It only reacts to comments (GitHub blocks pull_request_target by default since December 2026). It uses no other
actions and no git: what it knows comes from GitHub's event file, and it reads and writes through GitHub's API
with the gh command (always on this repository's default branch).
"""
import base64
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PHRASE = "I have read CLA.md and I agree"
CLA_VERSION = "1.0"
SIGNATURES = ".github/cla-signatures.json"
LABEL = "CLA signed"
MARKER = "<!-- ukiyo-cla-bot -->"


class Failed(Exception):
    pass


def gh(*args: str, data: dict | None = None) -> str:
    """Call the GitHub API through gh (GH_TOKEN and GH_REPO come from the workflow)."""
    cmd = ["gh", "api", *args]
    if data is not None:
        cmd += ["--input", "-"]
    run = subprocess.run(cmd, input=json.dumps(data) if data is not None else None, capture_output=True, text=True)
    if run.returncode != 0:
        raise Failed(f"gh api {args[-1] if args else ''}: {run.stderr.strip() or run.stdout.strip()}")
    return run.stdout


class GitHub:
    def __init__(self, repo: str, branch: str):
        self.repo, self.branch = repo, branch

    def pull(self, number: int) -> dict:
        return json.loads(gh(f"repos/{self.repo}/pulls/{number}"))

    def comment(self, number: int, body: str) -> None:
        gh("-X", "POST", f"repos/{self.repo}/issues/{number}/comments", data={"body": body})

    def label(self, number: int) -> None:
        gh("-X", "POST", f"repos/{self.repo}/issues/{number}/labels", data={"labels": [LABEL]})

    def load(self) -> tuple[list, str | None]:
        """The signatures and the file's version (None if there is no file yet)."""
        try:
            f = json.loads(gh(f"repos/{self.repo}/contents/{SIGNATURES}?ref={self.branch}"))
        except Failed as e:
            if "404" in str(e) or "Not Found" in str(e):
                return [], None
            raise
        return json.loads(base64.b64decode(f["content"]).decode("utf-8")), f["sha"]

    def save(self, signatures: list, version: str | None, message: str) -> None:
        data = {"message": message, "branch": self.branch,
                "content": base64.b64encode((json.dumps(signatures, indent=2) + "\n").encode()).decode()}
        if version:
            data["sha"] = version
        gh("-X", "PUT", f"repos/{self.repo}/contents/{SIGNATURES}", data=data)


def signed(signatures: list, user_id: int) -> bool:
    return any(s.get("id") == user_id for s in signatures)


def agreed(body: str) -> bool:
    return PHRASE.lower() in " ".join((body or "").split()).lower()


def record(api: GitHub, entry: dict) -> None:
    """Add a signature, retrying if someone else saved at the same moment."""
    last = None
    for _ in range(4):
        signatures, version = api.load()
        if signed(signatures, entry["id"]):
            return
        signatures.append(entry)
        try:
            api.save(signatures, version, f"CLA {entry['cla_version']} agreed by {entry['login']} "
                                          f"(pull request #{entry['pull_request']})")
            return
        except Failed as e:
            last = e
    raise last


def main(event_path: str) -> int:
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    api = GitHub(os.environ["GH_REPO"], event["repository"]["default_branch"])
    issue, comment = event.get("issue") or {}, event.get("comment") or {}
    if "pull_request" not in issue or not agreed(comment.get("body")):
        print("not an agreement on a pull request")
        return 0
    pr = api.pull(issue["number"])
    who = comment["user"]
    if who["id"] != pr["user"]["id"]:
        print("only the pull request's author can agree for it")       # others agree on their own pull requests
        return 0
    if signed(api.load()[0], who["id"]):
        reply = (f"@{who['login']}, you've already agreed to the CLA: this pull request is marked "
                 f"**{LABEL}**.")
    else:
        record(api, {"login": who["login"], "id": who["id"], "cla_version": CLA_VERSION,
                     "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "pull_request": pr["number"], "comment": comment.get("html_url", "")})
        reply = (f"Thanks, @{who['login']}: your agreement to the CLA is recorded, and this pull request is marked "
                 f"**{LABEL}**. On your future pull requests, the same comment just adds the label.")
    api.label(pr["number"])
    api.comment(pr["number"], f"{MARKER}\n{reply}")
    print("signed:", who["login"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
