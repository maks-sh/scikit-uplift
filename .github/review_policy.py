"""Report the approvals required to merge each open PR into dev or master."""

import argparse
import json
import os
import subprocess
from collections import defaultdict
from functools import cache
from urllib.parse import quote


STATUS = "PR approvals / CodeRabbit and maintainer"
TARGETS = {"dev", "master"}
# The GitHub bot user ID on a submitted review (different from the GitHub App ID).
CODERABBIT_BOT_ID = 136622811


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


def missing_approvals(pull, reviews, can_write):
    opinions = {}
    for review in sorted(reviews, key=lambda item: (item.get("submitted_at") or "", item["id"])):
        if review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"} and review["user"]:
            opinions[review["user"]["id"]] = review
    approvals = [
        review["user"] for review in opinions.values()
        if review["state"] == "APPROVED" and review["commit_id"] == pull["head"]["sha"]
    ]

    missing = []
    if not any(user["id"] == CODERABBIT_BOT_ID and user["type"] == "Bot" for user in approvals):
        missing.append("CodeRabbit")

    author = pull["user"]
    owner = pull["base"]["repo"]["owner"]
    if owner["type"] == author["type"] == "User" and owner["id"] == author["id"]:
        return missing
    if not any(user["type"] == "User" and user["id"] != author["id"] and can_write(user["login"])
               for user in approvals):
        missing.append("a maintainer")
    return missing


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


def reconcile(repo, publish):
    @cache
    def can_write(login):
        info = api(f"repos/{repo}/collaborators/{quote(login, safe='')}/permission")
        return info["permission"] in {"admin", "maintain", "write"}

    commits = defaultdict(list)
    heads = {}
    errors = []
    pulls = api(f"repos/{repo}/pulls?state=open&per_page=100", paginate=True)
    for pull in pulls:
        if pull["base"]["ref"] not in TARGETS:
            continue
        number = pull["number"]
        listed_merge = pull["merge_commit_sha"]
        try:
            # The individual PR endpoint also asks GitHub to compute its test merge.
            pull = api(f"repos/{repo}/pulls/{number}")
            if pull["state"] != "open" or pull["base"]["ref"] not in TARGETS:
                continue
            reviews = api(f"repos/{repo}/pulls/{number}/reviews?per_page=100", paginate=True)
            missing = missing_approvals(pull, reviews, can_write)
            state = "pending" if missing else "success"
            detail = "Waiting for " + " and ".join(missing) if missing else "Required approvals present"
        except (subprocess.CalledProcessError, KeyError, ValueError) as error:
            errors.append(f"PR #{number}: {error}")
            state, detail = "error", "Could not verify reviews or reviewer access"
        print(f"PR #{number} into {pull['base']['ref']}: {state} — {detail}", flush=True)
        # GitHub checks the test merge commit first, falling back to the head
        # if there is no merge status. A head can be reused by a different PR.
        head = pull["head"]["sha"]
        heads[head] = pull["html_url"]
        merge = pull["merge_commit_sha"]
        verdict = (state, f"#{number}: {detail}", pull["html_url"])
        waiting = ("pending", f"#{number}: Waiting for GitHub to confirm the test merge", pull["html_url"])
        if listed_merge and listed_merge != merge and listed_merge != head:
            commits[listed_merge].append(waiting)
        if merge and merge != head:
            verified = pull.get("mergeable") is True
            commits[merge].append(waiting if state == "success" and not verified else verdict)

    if publish:
        priority = {"error": 0, "pending": 1, "success": 2}
        # An open head may be a former PR's test merge. Revoke any inherited
        # pass, but leave ordinary heads without the duplicate required status.
        head_only = heads.keys() - commits.keys()
        for head in head_only:
            commits[head].append(("pending", "Approval must be verified on this PR's test merge", heads[head]))
        for sha, decisions in commits.items():
            verdict = min(decisions, key=lambda decision: priority[decision[0]])
            if sha in heads and verdict[0] == "success":
                verdict = ("pending", "This test merge is also an open PR head", verdict[2])
            try:
                publish_status(repo, sha, *verdict, withdraw_only=sha in head_only)
            except subprocess.CalledProcessError as error:
                errors.append(f"{sha}: {error}")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    reconcile(os.environ["GITHUB_REPOSITORY"], parser.parse_args().publish)
