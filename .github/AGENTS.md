# CI, packages and releases

Use the [contributor guide](CONTRIBUTING.md) for PRs into `dev`. The workflow YAML defines job conditions,
Python versions and schedules.

## Which check to use

- [Package CI](workflows/ci-test.yml) runs pytest on the checkout, workflow tests and the
  Sphinx/tutorial checks. For workflow changes run `node --test .github/tests/*.test.cjs`.
  The [coverage comment](workflows/coverage-comment.yml) reports a snapshot of the tested PR
  revisions. Use the required checks on the current revision for merge readiness.
- [Distribution checks](workflows/PyPi_upload.yml) build the wheel and sdist on PRs. The
  [build backend](../pyproject.toml) derives the version from Git tags. [setup.py](../setup.py)
  defines package metadata, runtime requirements and the test extra.
- Follow the [wheel verification guide](guides/verify-wheel.md) when packaging or installed
  resources change and when testing a release candidate.
- [Published documentation](workflows/published-docs.yml) checks the public site after a release
  and weekly. See the [release guide](guides/release.md#check-the-published-site) for local checks.
- [Weekly compatibility](workflows/weekly-pypi.yml) selects the latest stable PyPI version
  with a non-yanked file. Each matrix job downloads a compatible wheel for that version,
  rechecks its yank status and SHA-256, installs those bytes with the test extra, runs
  `pip check` and executes the full shipped suite outside the repository.

## Release sequence

Use the [maintainer release guide](guides/release.md) for the candidate wheel and HTML review,
tagging the verified `master` commit, checking the published package,
[publishing the GitHub Release](guides/release.md#publish-the-github-release) and syncing `master` into `dev`.
A pushed tag and a PyPI upload do not complete the GitHub Release step. Confirm that its public
release page contains the intended release notes before reporting the release complete.

## Coverage reports

Keep the report parser read-only. The publisher rechecks GitHub's run-to-PR association, PR
revision and bounded numeric summary before updating the same comment. It must never run PR code
or download the reports. The revision can change during or after the write. A missing or rejected
report leaves the previous snapshot in place. The comment workflow runs from the default branch.
