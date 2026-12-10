"""Install RTD documentation with the published version of its package sources."""

import json
import os
import re
import subprocess
import sys
from urllib.request import Request, urlopen


VERSION_TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
PYPI_URL = "https://pypi.org/pypi/scikit-uplift/json"
PRETEND_VERSION = "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_SCIKIT_UPLIFT"
DOCS_FILES = {
    "Readme.rst", "CITATION.bib", "CITATION.cff", ".readthedocs.yml", ".github/CONTRIBUTING.md",
    ".github/workflows/PyPi_upload.yml", ".github/workflows/ci-test.yml",
    ".github/scripts/install_docs.py", ".github/scripts/test_install_docs.py",
}


class DocumentationError(RuntimeError):
    pass


class Git:
    def __init__(self, directory="."):
        self.directory = directory

    def run(self, *args):
        result = subprocess.run(["git", *args], cwd=self.directory, capture_output=True, text=True)
        if result.returncode:
            # Remote error output may contain credential-bearing configuration.
            raise DocumentationError(f"git {args[0]} failed (exit {result.returncode})")
        return result.stdout.rstrip("\n")


def published_releases():
    try:
        request = Request(PYPI_URL, headers={"Cache-Control": "no-cache",
                                           "User-Agent": "scikit-uplift-docs-install"})
        with urlopen(request, timeout=30) as response:
            content = response.read(5_000_001)
        if len(content) > 5_000_000:
            raise ValueError("Response too large")
        return json.loads(content)["releases"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise DocumentationError("Could not read published package versions from PyPI; retry the RTD build") from error


def released_version(git):
    releases = published_releases()
    tags = git.run("tag", "--merged", "HEAD", "--sort=-version:refname").splitlines()
    for tag in tags:
        if not VERSION_TAG.fullmatch(tag):
            continue
        version = tag[1:]
        if not any(not item.get("yanked", False) for item in releases.get(version, [])):
            continue
        names = git.run("diff", "--name-only", "--no-renames", "-z", tag, "HEAD").split("\0")
        blocked = [name for name in names if name and name not in DOCS_FILES
                   and not name.startswith(("docs/", "notebooks/"))]
        if blocked:
            raise DocumentationError("Unreleased package changes require a package release: "
                                     + ", ".join(map(repr, blocked)))
        return version
    raise DocumentationError("docs-release has no published stable package tag in its history")


def install_docs(git):
    env = os.environ.copy()
    if env.get("READTHEDOCS_GIT_IDENTIFIER") == "docs-release":
        if git.run("rev-parse", "--is-shallow-repository") == "true":
            git.run("fetch", "--unshallow", "--tags", "origin")
        else:
            git.run("fetch", "--tags", "origin")
        version = released_version(git)
        env[PRETEND_VERSION] = version
        print(f"Building documentation for released package {version}", flush=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "docs/requirements.txt", "."],
                   cwd=git.directory, env=env, check=True)


if __name__ == "__main__":
    try:
        install_docs(Git())
    except (DocumentationError, subprocess.CalledProcessError) as error:
        print(f"Documentation installation failed: {error}", file=sys.stderr)
        sys.exit(1)
