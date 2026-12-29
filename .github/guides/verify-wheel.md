# Verify a wheel

For a local candidate, start at the repository root with a clean `dist/` directory.
Run `python -m build` and `python -m twine check --strict dist/*`. Inspect both archives for
shipped tests and data files, and check that repository instructions are excluded.

For a local build, check both archives before switching directories.
Keep `.coveragerc` because `pytest.ini` uses it when running tests from the source archive.

```sh
set -e
python - <<'PY'
import tarfile
import zipfile
from pathlib import Path

sdist, = Path("dist").glob("*.tar.gz")
wheel, = Path("dist").glob("*.whl")
with tarfile.open(sdist) as archive, zipfile.ZipFile(wheel) as package:
    files = {item.name.partition("/")[2]: item for item in archive if item.isfile()}
    for name in ("LICENSE", "NOTICE"):
        expected = Path(name).read_bytes()
        if name not in files or archive.extractfile(files[name]).read() != expected:
            raise SystemExit(f"Missing or mismatched {name} in {sdist}")
        entries = [p for p in package.namelist() if p.endswith(f".dist-info/licenses/{name}")]
        if len(entries) != 1 or package.read(entries[0]) != expected:
            raise SystemExit(f"Missing or mismatched {name} in {wheel}")

required = {
    "CITATION.cff", "CITATION.bib", "requirements.txt", "test_requirements.txt",
    "pytest.ini", ".coveragerc", "README.md", "sklift/datasets/release_checksums.json",
}
excluded = {".git_archival.txt", ".gitattributes", ".gitignore", ".coderabbit.yaml", ".readthedocs.yml"}
if missing := required - files.keys():
    raise SystemExit(f"Missing files in {sdist}: {sorted(missing)}")
if extra := excluded & files.keys():
    raise SystemExit(f"Unexpected files in {sdist}: {sorted(extra)}")
PY
```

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
  [weekly workflow](../workflows/weekly-pypi.yml). Check the destination again on each redirect.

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
