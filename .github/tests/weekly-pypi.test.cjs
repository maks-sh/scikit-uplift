const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const workflow = fs.readFileSync(path.join(__dirname, '../workflows/weekly-pypi.yml'), 'utf8');
const shellBlock = workflow.split("          python - <<'CHECK_WHEEL'\n")[1].split('\n          CHECK_WHEEL')[0];
const guard = shellBlock.split('\n').map(line => line.slice(10)).join('\n');

const harness = String.raw`
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

source = sys.stdin.read()
scenario = os.environ["SCENARIO"]
filename = "scikit_uplift-0.7.1-py3-none-any.whl"
content = b"a wheel downloaded without being executed"
record = {"filename": filename, "packagetype": "bdist_wheel", "yanked": False,
          "digests": {"sha256": hashlib.sha256(content).hexdigest()}}
files = [record]
if scenario == "withdrawn":
    record["yanked"] = True
elif scenario == "withdrawn_with_other_eligible_files":
    record["yanked"] = True
    files += [{**record, "filename": "scikit_uplift-0.7.1.tar.gz", "packagetype": "sdist", "yanked": False},
              {**record, "filename": "scikit_uplift-0.7.1-cp315-cp315-win_amd64.whl", "yanked": False}]
elif scenario == "unavailable":
    files = []
elif scenario == "ambiguous_metadata":
    files = [record, dict(record)]
elif scenario == "hash_mismatch":
    record["digests"]["sha256"] = "0" * 64
elif scenario == "missing_hash":
    del record["digests"]
elif scenario == "missing_yank_status":
    del record["yanked"]
elif scenario == "wrong_file_type":
    record["packagetype"] = "sdist"

requests = []
installs = []
def urlopen(request, timeout):
    requests.append((request.full_url, timeout, dict(request.header_items())))
    if scenario == "metadata_unreachable":
        raise HTTPError(request.full_url, 503, "Unavailable", {}, None)
    if scenario == "invalid_json":
        return io.BytesIO(b"{")
    return io.BytesIO(json.dumps({"urls": files}).encode())

def install(args, check):
    assert check is True
    assert args[:4] == [sys.executable, "-m", "pip", "install"]
    assert args[4] == str((Path("wheelhouse") / filename).resolve()) + "[test]"
    installs.append(args)

with tempfile.TemporaryDirectory(prefix="sklift-weekly-guard-") as temporary:
    os.chdir(temporary)
    Path("wheelhouse").mkdir()
    if scenario != "missing_wheel":
        (Path("wheelhouse") / filename).write_bytes(content)
    if scenario == "multiple_wheels":
        (Path("wheelhouse") / "another.whl").write_bytes(content)
    error = None
    with patch.dict(os.environ, {"SKLIFT_VERSION": "0.7.1"}), \
         patch("urllib.request.urlopen", urlopen), patch("subprocess.run", install):
        try:
            exec(compile(source, "weekly-pypi-guard", "exec"), {"__name__": "__main__"})
        except (SystemExit, HTTPError, ValueError, KeyError) as caught:
            error = str(caught)
    if scenario == "eligible":
        assert error is None, error
        assert len(installs) == 1
    else:
        assert error is not None, scenario
        assert not installs, (scenario, installs)
    if requests:
        assert requests[0][0] == "https://pypi.org/pypi/scikit-uplift/0.7.1/json"
        assert requests[0][1] == 30
        assert requests[0][2]["Cache-control"] == "no-cache"
`;

for (const scenario of [
  'eligible', 'withdrawn', 'withdrawn_with_other_eligible_files', 'unavailable',
  'ambiguous_metadata', 'hash_mismatch', 'missing_hash', 'missing_yank_status',
  'wrong_file_type', 'metadata_unreachable', 'invalid_json', 'missing_wheel', 'multiple_wheels',
]) {
  test(`weekly install gate: ${scenario}`, () => {
    execFileSync(process.env.PYTHON || 'python3', ['-c', harness], {
      input: guard, env: { ...process.env, SCENARIO: scenario },
    });
  });
}

test('downloads only the selected wheel before the eligibility gate without installing it', () => {
  const download = 'python -m pip download --no-deps --only-binary=:all: --dest wheelhouse "scikit-uplift==$SKLIFT_VERSION"';
  assert(workflow.includes(download));
  assert(workflow.indexOf(download) < workflow.indexOf("python - <<'CHECK_WHEEL'"));
  assert(!workflow.includes('pip install --only-binary=scikit-uplift'));
  assert(!workflow.includes('actions/checkout@'));
});
