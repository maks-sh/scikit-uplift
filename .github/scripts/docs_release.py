"""Publish docs independently while keeping them tied to a released package."""

import argparse
from dataclasses import dataclass
import json
import os
import re
import subprocess
import sys
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen


REPOSITORY = "maks-sh/scikit-uplift"
DOCS_BRANCH = "docs-release"
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
SHA = re.compile(r"[0-9a-f]{40}")
PYPI_URL = "https://pypi.org/pypi/scikit-uplift/json"
API_URL = "https://api.github.com"
RTD_PROJECT = "scikit-uplift"
RTD_WEBHOOK_URL = re.compile(r"https://app[.]readthedocs[.]org/api/v2/webhook/scikit-uplift/[1-9][0-9]*/")
PRETEND_VERSION = "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_SCIKIT_UPLIFT"
DOCS_FILES = {
    "Readme.rst", "CITATION.cff", ".readthedocs.yml", ".github/CONTRIBUTING.md",
    ".github/workflows/publish-docs.yml", ".github/workflows/PyPi_upload.yml",
    ".github/workflows/ci-test.yml", ".github/scripts/docs_release.py",
    ".github/scripts/test_docs_release.py",
}


class PublicationError(RuntimeError):
    pass


class Git:
    def __init__(self, directory="."):
        self.directory = directory

    def run(self, *args):
        result = subprocess.run(["git", *args], cwd=self.directory, capture_output=True, text=True)
        if result.returncode:
            # Do not include remote responses or credential-bearing configuration.
            raise PublicationError(f"git {args[0]} failed (exit {result.returncode})")
        return result.stdout.rstrip("\n")

    def resolve(self, ref):
        commit = self.run("rev-parse", "--verify", f"{ref}^{{commit}}")
        if not SHA.fullmatch(commit):
            raise PublicationError("Expected a full Git commit SHA")
        return commit

    def ancestor(self, earlier, later):
        result = subprocess.run(["git", "merge-base", "--is-ancestor", earlier, later],
                                cwd=self.directory, capture_output=True)
        if result.returncode not in (0, 1):
            raise PublicationError("Could not check Git ancestry")
        return result.returncode == 0

    def fetch(self):
        self.run("fetch", "--tags", "origin",
                 "+refs/heads/master:refs/remotes/origin/master",
                 "+refs/heads/docs-release:refs/remotes/origin/docs-release")


def read_json(url, token=None):
    headers = {"Accept": "application/json", "User-Agent": "scikit-uplift-docs-publication",
               "Cache-Control": "no-cache"}
    if token:
        if not url.startswith(API_URL + "/"):
            raise PublicationError("GitHub authentication is restricted to the GitHub API")
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
    try:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            content = response.read(5_000_001)
        if len(content) > 5_000_000:
            raise ValueError("Response too large")
        return json.loads(content)
    except (OSError, ValueError) as exc:
        raise PublicationError("Could not read publication metadata; retry the workflow") from exc


def published_versions():
    versions = {
        tuple(map(int, match.groups()))
        for name, files in read_json(PYPI_URL)["releases"].items()
        if (match := VERSION.fullmatch(name)) and any(not file.get("yanked", False) for file in files)
    }
    if not versions:
        raise PublicationError("No published stable package versions were found")
    return versions


def version_text(version):
    return ".".join(map(str, version))


@dataclass(frozen=True)
class Release:
    version: tuple
    commit: str

    @property
    def tag(self):
        return "v" + version_text(self.version)


def release_at(git, version):
    return Release(version, git.resolve("refs/tags/v" + version_text(version)))


def released_ancestor(git, commit, versions):
    tags = set(git.run("tag", "--list", "v*").splitlines())
    for version in sorted(versions, reverse=True):
        if "v" + version_text(version) not in tags:
            continue
        release = release_at(git, version)
        if git.ancestor(release.commit, commit):
            return release
    raise PublicationError("Documentation has no published release in its history")


def require_docs_only(git, released_commit, target):
    names = git.run("diff", "--name-only", "--no-renames", "-z", released_commit, target).split("\0")
    blocked = [name for name in names if name and name not in DOCS_FILES
               and not name.startswith(("docs/", "notebooks/"))]
    if blocked:
        raise PublicationError("Unreleased package changes require a package release: "
                               + ", ".join(map(repr, blocked)))


@dataclass(frozen=True)
class Publication:
    current: str
    target: str
    release: Release
    update: bool
    rebuild: bool = False


def forward_publication(git, current, target, release):
    if git.ancestor(target, current):
        return Publication(current, target, release, False)
    if not git.ancestor(current, target):
        raise PublicationError("docs-release and the target have diverged; reconcile their history on master")
    return Publication(current, target, release, True)


def plan_docs(git, target, current, master, versions):
    if target != master:
        raise PublicationError("master moved after this run was started; run the workflow again")
    release = release_at(git, max(versions))
    if not git.ancestor(release.commit, target):
        raise PublicationError("master does not contain the latest published package tag")
    released_ancestor(git, current, versions)
    require_docs_only(git, release.commit, target)
    return forward_publication(git, current, target, release)


def plan_release(git, target, current, master, tag, versions):
    match = VERSION.fullmatch(tag.removeprefix("v")) if tag.startswith("v") else None
    if not match:
        raise PublicationError("Expected a vMAJOR.MINOR.PATCH release tag")
    version = tuple(map(int, match.groups()))
    if version not in versions:
        raise PublicationError("The release must be available on PyPI before updating documentation")
    release = release_at(git, version)
    if target != release.commit or not git.ancestor(target, master):
        raise PublicationError("The release commit must match its tag and belong to master")
    previous = released_ancestor(git, current, versions)
    if version < previous.version:
        return Publication(current, target, previous, False)
    if version == previous.version:
        # A new tag may point to documentation already built under an older
        # package version. Without a branch push, RTD needs an explicit rebuild.
        return Publication(current, target, previous, False, rebuild=True)
    return forward_publication(git, current, target, release)


def require_successful_ci(target):
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise PublicationError("GitHub Actions authentication is required to verify CI")
    query = urlencode({"branch": "master", "event": "push", "head_sha": target, "per_page": 100})
    data = read_json(f"{API_URL}/repos/{REPOSITORY}/actions/workflows/ci-test.yml/runs?{query}", token)
    if data["total_count"] > len(data["workflow_runs"]):
        raise PublicationError("CI history was truncated; cannot verify the latest run")
    runs = [run for run in data["workflow_runs"] if run["head_sha"] == target
            and run["head_branch"] == "master" and run["event"] == "push"]
    if not runs:
        raise PublicationError("No push CI run exists for this master commit")
    latest = max(runs, key=lambda run: run["id"])
    if latest["status"] != "completed" or latest["conclusion"] != "success":
        raise PublicationError("The latest push CI run for this commit has not succeeded; retry after CI passes")
    data = read_json(f"{API_URL}/repos/{REPOSITORY}/actions/runs/{latest['id']}/jobs?per_page=100", token)
    required = {"Run pytest", "Build documentation"}
    if data["total_count"] > len(data["jobs"]):
        raise PublicationError("CI jobs were truncated; cannot verify the required checks")
    jobs = [job for job in data["jobs"] if job["name"] in required]
    if {job["name"] for job in jobs} != required or any(
        job["status"] != "completed" or job["conclusion"] != "success" for job in jobs
    ):
        raise PublicationError("Both tests and the documentation build must pass on this commit")


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward the integration token to a redirected endpoint.
        return None


def rebuild_latest():
    url = os.environ.get("READTHEDOCS_WEBHOOK_URL", "")
    if not RTD_WEBHOOK_URL.fullmatch(url):
        raise PublicationError("Set the READTHEDOCS_WEBHOOK_URL Actions variable to "
                               "https://app.readthedocs.org/api/v2/webhook/scikit-uplift/<id>/")
    token = os.environ.get("READTHEDOCS_WEBHOOK_TOKEN")
    if not token:
        raise PublicationError("Set the READTHEDOCS_WEBHOOK_TOKEN Actions secret to the "
                               "scikit-uplift Generic API integration token")
    request = Request(url, data=urlencode({"branches": DOCS_BRANCH, "token": token}).encode(),
                      method="POST", headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "User-Agent": "scikit-uplift-docs-publication",
    })
    try:
        with build_opener(NoRedirects()).open(request, timeout=30) as response:
            if response.status != 200:
                raise PublicationError("Read the Docs did not accept the /en/latest/ rebuild")
            content = response.read(65_537)
        if len(content) > 65_536:
            raise ValueError("Response too large")
        result = json.loads(content)
    except (OSError, ValueError) as exc:
        # Never log a request, token, or remote error response.
        raise PublicationError("Could not request the /en/latest/ rebuild; check the Read the Docs "
                               "integration settings and retry the documentation job") from exc
    if (not isinstance(result, dict) or result.get("project") != RTD_PROJECT
            or result.get("build_triggered") is not True
            or not isinstance(result.get("versions"), list) or "latest" not in result["versions"]):
        raise PublicationError("Read the Docs did not trigger /en/latest/; check that latest is active "
                               "and tracks docs-release, then retry the documentation job")


def publish(publication, git, dry_run=False):
    if publication.update:
        action = "Would update" if dry_run else "Update"
        message = f"{action} docs-release: {publication.current} -> {publication.target}"
    else:
        message = f"Keep docs-release at {publication.current}"
    message += f"; package version {version_text(publication.release.version)}"
    print(message)
    if publication.update and not dry_run:
        git.run("push", f"--force-with-lease=refs/heads/docs-release:{publication.current}",
                "origin", f"{publication.target}:refs/heads/docs-release")
    if publication.rebuild:
        if not dry_run:
            rebuild_latest()
        action = "Would request" if dry_run else "Requested"
        rebuild_message = f"{action} /en/latest/ rebuild to refresh the released package version"
        print(rebuild_message)
        message += "\n" + rebuild_message
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(message + "\n")


def install_docs(git):
    env = os.environ.copy()
    if env.get("READTHEDOCS_GIT_IDENTIFIER") == DOCS_BRANCH:
        if git.run("rev-parse", "--is-shallow-repository") == "true":
            git.run("fetch", "--unshallow", "--tags", "origin")
        else:
            git.run("fetch", "--tags", "origin")
        target = git.resolve("HEAD")
        release = released_ancestor(git, target, published_versions())
        require_docs_only(git, release.commit, target)
        env[PRETEND_VERSION] = version_text(release.version)
        print(f"Building documentation for released package {version_text(release.version)}", flush=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "docs/requirements.txt", "."],
                   cwd=git.directory, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["publish-docs", "publish-release", "install-docs"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    git = Git()
    if args.command == "install-docs":
        install_docs(git)
        return
    if os.environ.get("GITHUB_REPOSITORY") != REPOSITORY:
        raise PublicationError("Publishing is restricted to the scikit-uplift repository")
    target = os.environ.get("GITHUB_SHA", "")
    if not SHA.fullmatch(target) or target != git.resolve("HEAD"):
        raise PublicationError("The checkout must match the triggering commit")
    if args.command == "publish-docs":
        if os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch" or os.environ.get("GITHUB_REF") != "refs/heads/master":
            raise PublicationError("Run Publish documentation manually with Branch: master")
        require_successful_ci(target)
    elif os.environ.get("GITHUB_EVENT_NAME") != "push" or os.environ.get("GITHUB_REF_TYPE") != "tag":
        raise PublicationError("Release documentation can only follow a pushed release tag")
    git.fetch()
    current = git.resolve("refs/remotes/origin/docs-release")
    master = git.resolve("refs/remotes/origin/master")
    versions = published_versions()
    if args.command == "publish-docs":
        publication = plan_docs(git, target, current, master, versions)
    else:
        publication = plan_release(git, target, current, master, os.environ["GITHUB_REF_NAME"], versions)
    publish(publication, git, args.dry_run)


if __name__ == "__main__":
    try:
        main()
    except (PublicationError, subprocess.CalledProcessError) as error:
        print(f"Documentation publication failed: {error}", file=sys.stderr)
        sys.exit(1)
