# SPDX-License-Identifier: GPL-3.0-only
"""The CLA bot (run by .github/workflows/cla.yml). Never runs or reads code from a pull request.

A pull request opens -> if its author hasn't agreed to CLA.md yet, the bot comments once and the "CLA" check fails.
The author comments "I have read CLA.md and I agree" -> the bot records it in .github/cla-signatures.json (who, when,
which pull request, a link to the comment) and the check turns green. One agreement covers all their future pull
requests. The repository owner and bots don't need to sign.

Everything it knows comes from GitHub's event file; it talks to GitHub with the gh command.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PHRASE = "I have read CLA.md and I agree"
CLA_VERSION = "1.0"
SIGNATURES = Path(__file__).resolve().parent / "cla-signatures.json"
MARKER = "<!-- ukiyo-cla-bot -->"
CONTEXT = "CLA"


def gh(*args: str, data: dict | None = None) -> str:
    """Call the GitHub API through gh (GH_TOKEN and GH_REPO come from the workflow)."""
    cmd = ["gh", "api", *args]
    if data is not None:
        cmd += ["--input", "-"]
    run = subprocess.run(cmd, input=json.dumps(data) if data is not None else None, capture_output=True,
                         text=True, check=True)
    return run.stdout


class GitHub:
    def __init__(self, repo: str):
        self.repo = repo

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

    def save(self, message: str) -> None:
        """Commit cla-signatures.json to the default branch (the workflow checked it out)."""
        git = ["git", "-C", str(SIGNATURES.parent)]
        subprocess.run([*git, "config", "user.name", "github-actions[bot]"], check=True)
        subprocess.run([*git, "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
                       check=True)
        subprocess.run([*git, "add", str(SIGNATURES)], check=True)
        subprocess.run([*git, "commit", "-q", "-m", message], check=True)
        for _ in range(3):
            if subprocess.run([*git, "pull", "-q", "--rebase"]).returncode == 0 and \
                    subprocess.run([*git, "push", "-q"]).returncode == 0:
                return
        raise RuntimeError("couldn't save the signature")


def load() -> list:
    if SIGNATURES.exists():
        return json.loads(SIGNATURES.read_text(encoding="utf-8"))
    return []


def signed(signatures: list, user_id: int) -> bool:
    return any(s.get("id") == user_id for s in signatures)


def exempt(user: dict, owner: str) -> bool:
    return user.get("type") == "Bot" or user.get("login", "").lower() == owner.lower()


def ask_text(login: str, repo: str) -> str:
    return (f"{MARKER}\nThanks for your pull request, @{login}! Before it can be merged, please read the "
            f"[contributor licence agreement](https://github.com/{repo}/blob/HEAD/CLA.md). You keep the copyright to your work; it lets "
            f"Project Ukiyo use it under the GPL and its commercial licence.\n\n"
            f"To agree, reply with exactly this comment:\n\n```\n{PHRASE}\n```\n\n"
            f"You only do this once: it covers all your future pull requests.\n\n"
            f"---\n*I'm the CLA bot. Agreements are listed in `.github/cla-signatures.json`.*")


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


def main(event_path: str) -> int:
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    repo = os.environ["GH_REPO"]
    owner = repo.split("/")[0]
    api = GitHub(repo)
    signatures = load()

    if "pull_request" in event and "comment" not in event:       # pull_request_target: opened / new commits
        print("check:", check(api, event["pull_request"], owner, signatures))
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
    if not signed(signatures, who["id"]) and not exempt(who, owner):
        signatures.append({"login": who["login"], "id": who["id"], "cla_version": CLA_VERSION,
                           "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "pull_request": pr["number"], "comment": comment.get("html_url", "")})
        SIGNATURES.write_text(json.dumps(signatures, indent=2) + "\n", encoding="utf-8")
        api.save(f"CLA {CLA_VERSION} agreed by {who['login']} (pull request #{pr['number']})")
        api.comment(pr["number"], f"{MARKER}\nThanks, @{who['login']}: your agreement is recorded. "
                                  f"It covers all your future pull requests too.")
    print("check:", check(api, pr, owner, signatures))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
