# SPDX-License-Identifier: GPL-3.0-only
"""The CLA bot (run by .github/workflows/cla.yml). Never runs or reads code from a pull request.

A pull request opens -> if its author hasn't agreed to CLA.md yet, the bot comments once and the "CLA" check fails.
The author comments "I have read CLA.md and I agree" -> the bot records it in .github/cla-signatures.json (who, when,
which pull request, a link to the comment) and the check turns green. One agreement covers all their future pull
requests. The repository owner and bots don't need to sign.

It uses no other actions and no git: everything it knows comes from GitHub's event file, and it reads and writes
through GitHub's API with the gh command (always on this repository's default branch).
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
MARKER = "<!-- ukiyo-cla-bot -->"
CONTEXT = "CLA"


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

    def comments(self, number: int) -> list:
        pages = json.loads(gh("--paginate", "--slurp", f"repos/{self.repo}/issues/{number}/comments"))
        return [c for page in pages for c in page]

    def comment(self, number: int, body: str) -> None:
        gh("-X", "POST", f"repos/{self.repo}/issues/{number}/comments", data={"body": body})

    def status(self, sha: str, state: str, description: str) -> None:
        gh("-X", "POST", f"repos/{self.repo}/statuses/{sha}",
           data={"state": state, "context": CONTEXT, "description": description[:140]})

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


def exempt(user: dict, owner: str) -> bool:
    return user.get("type") == "Bot" or user.get("login", "").lower() == owner.lower()


def ask_text(login: str, repo: str) -> str:
    return (f"{MARKER}\nThanks for your pull request, @{login}! Before it can be merged, please read the "
            f"[contributor licence agreement](https://github.com/{repo}/blob/HEAD/CLA.md). You keep the copyright "
            f"to your work; it lets Project Ukiyo use it under the GPL and its commercial licence.\n\n"
            f"To agree, reply with exactly this comment:\n\n```\n{PHRASE}\n```\n\n"
            f"You only do this once: it covers all your future pull requests.\n\n"
            f"---\n*I'm the CLA bot. Agreements are listed in `{SIGNATURES}`.*")


def check(api: GitHub, pr: dict, owner: str, signatures: list) -> str:
    """Set the CLA check on a pull request; ask once if its author hasn't agreed. Returns the state."""
    user, sha, number = pr["user"], pr["head"]["sha"], pr["number"]
    if exempt(user, owner):
        api.status(sha, "success", "No agreement needed (maintainer or bot)")
        return "success"
    if signed(signatures, user["id"]):
        api.status(sha, "success", f"{user['login']} agreed to the CLA")
        return "success"
    api.status(sha, "failure", f'Waiting for @{user["login"]} to comment "{PHRASE}"')
    if not any(MARKER in (c.get("body") or "") for c in api.comments(number)):
        api.comment(number, ask_text(user["login"], api.repo))
    return "failure"


def agreed(body: str) -> bool:
    return PHRASE.lower() in " ".join((body or "").split()).lower()


def record(api: GitHub, entry: dict) -> list:
    """Add a signature, retrying if someone else saved at the same moment. Returns the saved list."""
    for _ in range(4):
        signatures, version = api.load()
        if signed(signatures, entry["id"]):
            return signatures
        signatures.append(entry)
        try:
            api.save(signatures, version, f"CLA {entry['cla_version']} agreed by {entry['login']} "
                                          f"(pull request #{entry['pull_request']})")
            return signatures
        except Failed as e:
            last = e
    raise last


def main(event_path: str) -> int:
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    repo = os.environ["GH_REPO"]
    owner = repo.split("/")[0]
    api = GitHub(repo, event["repository"]["default_branch"])

    if "pull_request" in event and "comment" not in event:       # pull_request_target: opened / new commits
        print("check:", check(api, event["pull_request"], owner, api.load()[0]))
        return 0

    issue, comment = event.get("issue") or {}, event.get("comment") or {}
    if "pull_request" not in issue or not agreed(comment.get("body")):
        print("not an agreement on a pull request")
        return 0
    pr = api.pull(issue["number"])
    who = comment["user"]
    if who["id"] != pr["user"]["id"]:
        print("only the pull request's author can agree for it")       # others agree on their own pull requests
        return 0
    signatures = api.load()[0]
    if not signed(signatures, who["id"]) and not exempt(who, owner):
        signatures = record(api, {"login": who["login"], "id": who["id"], "cla_version": CLA_VERSION,
                                  "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                  "pull_request": pr["number"], "comment": comment.get("html_url", "")})
        api.comment(pr["number"], f"{MARKER}\nThanks, @{who['login']}: your agreement is recorded. "
                                  f"It covers all your future pull requests too.")
    print("check:", check(api, pr, owner, signatures))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
