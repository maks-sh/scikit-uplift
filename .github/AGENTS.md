# CI, packages and releases

Use [CONTRIBUTING.md](CONTRIBUTING.md) and the workflow YAML for current procedures,
job conditions, Python versions and schedules.

## Which check to use

- [Package CI](workflows/ci-test.yml) runs pytest on the checkout, workflow tests and the
  Sphinx/tutorial checks. For workflow changes run `node --test .github/tests/*.test.cjs`.
  The [coverage comment](workflows/coverage-comment.yml) reports a snapshot of the tested PR
  revisions. Use the required checks on the current revision for merge readiness.
- [Distribution checks](workflows/PyPi_upload.yml) build the wheel and sdist on PRs. The
  [build backend](../pyproject.toml) derives the version from Git tags. [setup.py](../setup.py)
  defines package metadata, runtime requirements and the test extra.
- For a local candidate, start with a clean output directory. Run `python -m build` and
  `python -m twine check --strict dist/*`. Inspect both archives for shipped tests and
  data files, and check that repository instructions are excluded.
- [Weekly compatibility](workflows/weekly-pypi.yml) selects the latest stable PyPI version
  with a non-yanked file. Each matrix job downloads a compatible wheel for that version,
  rechecks its yank status and SHA-256, installs those bytes with the test extra, runs
  `pip check` and executes the full shipped suite outside the repository.

## Check an installed wheel

Run the following blocks in order in a fresh shell. For a local candidate, first set `wheel`
to the absolute path of the built wheel. For a published release, set `version` to the exact
PyPI version under review (without the tag's leading `v`).

Start outside the checkout so pytest cannot discover the repository's configuration or fixtures:

```sh
set -e
cd "$(mktemp -d)"
python -m venv venv
. venv/bin/activate
```

For a **published release only**, download the pinned wheel and verify its filename, yank status
and SHA-256 against that version's PyPI metadata before installing it:

```sh
python -m pip download --index-url https://pypi.org/simple --no-deps --only-binary=:all: \
    --dest wheelhouse "scikit-uplift==${version:?set the exact release version}"
wheel=$(python -I - "$version" <<'PY'
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

wheel, = Path("wheelhouse").glob("*.whl")
url = f"https://pypi.org/pypi/scikit-uplift/{quote(sys.argv[1], safe='')}/json"
with urlopen(url, timeout=30) as response:
    files = json.load(response)["urls"]
asset, = (f for f in files if f["filename"] == wheel.name and f["packagetype"] == "bdist_wheel")
if asset["yanked"] is not False or hashlib.sha256(wheel.read_bytes()).hexdigest() != asset["digests"]["sha256"]:
    raise SystemExit("Wheel was yanked or its SHA-256 differs from PyPI")
print(wheel.resolve())
PY
)
```

For **either wheel**, use the same install and test commands. Choose the dataset policy first:

- Offline: set `dataset_source` to the absolute path of a directory containing the verified
  release archives for this wheel's integration tests. The tests use a temporary `data_home`
  fixture. Seed it from that directory and block all dataset HTTP requests.
- Online: set `dataset_source=github` to allow HTTPS only to the two dataset hosts in the
  [weekly workflow](workflows/weekly-pypi.yml). Check the destination again on each redirect.

```sh
python -m pip install "${wheel:?set the absolute wheel path}[test]"
python -m pip check
PYTEST_ADDOPTS= MPLBACKEND=Agg python -I - "${dataset_source:?choose a cache directory or github}" <<'PY'
import shutil
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import pytest
import requests

source = sys.argv[1]
hosts = {"github.com", "release-assets.githubusercontent.com"} if source == "github" else set()
plugins = []
if source != "github":
    cache = Path(source)
    if not cache.is_absolute() or not cache.is_dir():
        raise SystemExit("Expected an absolute path to the verified dataset cache")

    class SeedCache:
        @pytest.hookimpl(hookwrapper=True)
        def pytest_fixture_setup(self, fixturedef):
            outcome = yield
            if fixturedef.argname == "data_home":
                target = outcome.get_result()
                for archive in cache.iterdir():
                    if archive.is_file():
                        shutil.copyfile(archive, target / archive.name)

    plugins.append(SeedCache())

send = requests.Session.send

def guarded_send(session, request, **kwargs):
    url = urlsplit(request.url)
    if url.scheme != "https" or url.hostname not in hosts:
        raise RuntimeError(f"Dataset request blocked: {url.hostname}")
    return send(session, request, **kwargs)

with patch.object(requests.Session, "send", guarded_send):
    raise SystemExit(pytest.main(["--pyargs", "sklift.tests", "-ra"], plugins=plugins))
PY
```

Report the tested filename, dataset source, failures and skips.

## Release sequence

1. Collect release changes and the [changelog entry](../docs/changelog.md) on `dev`.
   Open a PR from `dev`, or a release branch confirmed for this release, into `master`.
2. After merge, fetch `origin/master`, match its SHA to the merged PR and wait for CI to pass
   on that exact commit.
3. With explicit authorization, create and push the `vMAJOR.MINOR.PATCH` tag on that SHA.
   Pushing the tag starts publication. Merging into `master` alone does not publish.
4. Actions checks that the tagged commit is on the history of `master`, rebuilds the wheel and
   sdist from the tag, runs package CI and publishes the checked artifacts to PyPI via OIDC.
   Verify the exact published version with the [installed wheel check](#check-an-installed-wheel).
5. After publication, Actions advances `docs-release` for Read the Docs only if the new version
   is higher and its commit descends from the release tag currently at the tip of `docs-release`.
   If histories diverge, reconcile them on `master` and publish a new release.
