"""Check maintainer reviews and packaging CI on open PRs into dev or master."""

import argparse
import json
import os
import subprocess
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import cache
from urllib.parse import quote


STATUS = "PR review policy"
TARGETS = {"dev", "master"}
# Exact PR path filters in PyPi_upload.yml. The policy tests check parity.
PACKAGE_PATHS = {
    ".github/workflows/PyPi_upload.yml", ".git_archival.txt", ".gitattributes",
    "pyproject.toml", "setup.py", "MANIFEST.in", "requirements.txt", "Readme.rst",
    "sklift/__init__.py",
}
GITHUB_ACTIONS_APP_ID = 15368


def api(endpoint, *, paginate=False, fields=None):
    args = ["gh", "api", endpoint]
    if paginate:
        args.extend(["--paginate", "--slurp"])
    for key, value in (fields or {}).items():
        args.extend(["-f", f"{key}={value}"])
    raw = subprocess.check_output(args, text=True)
    data = json.loads(raw)
    if paginate:
        return [item for page in data for item in page]
    return data


def review_decision(repo, pull, can_write):
    author = pull["user"]
    owner = pull["base"]["repo"]["owner"]
    if owner["type"] == author["type"] == "User" and owner["id"] == author["id"]:
        return "success", "PR authored by the repository owner"

    reviews = api(f"repos/{repo}/pulls/{pull['number']}/reviews?per_page=100", paginate=True)
    opinions = {}
    for review in sorted(reviews, key=lambda item: (item.get("submitted_at") or "", item["id"])):
        if review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"} and review["user"]:
            opinions[review["user"]["id"]] = review
    approvals = [
        review["user"] for review in opinions.values()
        if review["state"] == "APPROVED" and review["commit_id"] == pull["head"]["sha"]
    ]

    if any(user["type"] == "User" and user["id"] != author["id"] and can_write(user["login"])
           for user in approvals):
        return "success", "Approved by a maintainer"
    return "pending", "Waiting for a maintainer to approve this revision"


def package_decision(repo, pull):
    files = api(f"repos/{repo}/pulls/{pull['number']}/files?per_page=100", paginate=True)
    if len(files) == pull["changed_files"] and not any(
        file.get(key) in PACKAGE_PATHS for file in files for key in ("filename", "previous_filename")
    ):
        return None
    name = "Build and check distributions"
    checks = api(f"repos/{repo}/commits/{pull['head']['sha']}/check-runs"
                 f"?check_name={quote(name)}&app_id={GITHUB_ACTIONS_APP_ID}&per_page=100")
    latest = max((run for run in checks["check_runs"] if run["app"]["id"] == GITHUB_ACTIONS_APP_ID
                  and run["name"] == name), key=lambda run: run["id"], default=None)
    if not latest or latest["status"] != "completed":
        return "pending", "Waiting for the package build"
    if latest["conclusion"] != "success":
        return "failure", "Package build did not pass"
    return None


def publish_status(repo, sha, state, description, target_url, *, withdraw_only=False):
    page = 1
    while True:
        current = api(f"repos/{repo}/commits/{sha}/status?per_page=100&page={page}")
        statuses = current["statuses"]
        previous = next((item for item in statuses if item["context"] == STATUS), None)
        if previous or len(statuses) < 100:
            break
        page += 1
    if withdraw_only and (not previous or previous["state"] != "success"):
        return
    if previous and (previous["state"], previous["description"], previous["target_url"]) == (
        state, description, target_url
    ):
        return
    api(f"repos/{repo}/statuses/{sha}", fields={
        "context": STATUS, "state": state, "description": description, "target_url": target_url,
    })


def recently_closed_heads(repo):
    # Also revoke passes when a PR closes. The schedule retries missed events.
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    page = 1
    while True:
        pulls = api(f"repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        for pull in pulls:
            if pull["updated_at"] < cutoff:
                return
            if pull["base"]["ref"] in TARGETS:
                yield pull["head"]["sha"], pull["html_url"]
        if len(pulls) < 100:
            return
        page += 1


def reconcile(repo, publish):
    @cache
    def can_write(login):
        info = api(f"repos/{repo}/collaborators/{quote(login, safe='')}/permission")
        return info["permission"] in {"admin", "maintain", "write"}

    heads = defaultdict(list)
    errors = []
    pulls = api(f"repos/{repo}/pulls?state=open&per_page=100", paginate=True)
    for pull in pulls:
        if pull["base"]["ref"] not in TARGETS:
            continue
        number = pull["number"]
        try:
            pull = api(f"repos/{repo}/pulls/{number}")
            if pull["state"] != "open" or pull["base"]["ref"] not in TARGETS:
                continue
            state, detail = review_decision(repo, pull, can_write)
            if state == "success":
                state, detail = package_decision(repo, pull) or (state, detail)
        except (subprocess.CalledProcessError, KeyError, ValueError) as error:
            errors.append(f"PR #{number}: {error}")
            state, detail = "error", "Could not verify maintainer review or package CI"
        print(f"PR #{number} into {pull['base']['ref']}: {state} — {detail}", flush=True)
        # A squash can replace GitHub's temporary merge SHA during the merge.
        # The PR head is stable. Every open PR sharing it must qualify.
        heads[pull["head"]["sha"]].append((state, f"#{number}: {detail}", pull["html_url"]))

    if publish:
        priority = {"error": 0, "failure": 1, "pending": 2, "success": 3}
        for sha, decisions in heads.items():
            verdict = min(decisions, key=lambda decision: priority[decision[0]])
            try:
                publish_status(repo, sha, *verdict)
            except subprocess.CalledProcessError as error:
                errors.append(f"{sha}: {error}")
        for sha, url in dict(recently_closed_heads(repo)).items():
            if sha not in heads:
                publish_status(repo, sha, "pending", "No open PR into a protected branch", url, withdraw_only=True)
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    reconcile(os.environ["GITHUB_REPOSITORY"], parser.parse_args().publish)
