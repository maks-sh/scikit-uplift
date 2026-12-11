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
- Follow the [wheel verification guide](guides/verify-wheel.md) when packaging or installed
  resources change and when testing a release candidate.
- [Weekly compatibility](workflows/weekly-pypi.yml) selects the latest stable PyPI version
  with a non-yanked file. Each matrix job downloads a compatible wheel for that version,
  rechecks its yank status and SHA-256, installs those bytes with the test extra, runs
  `pip check` and executes the full shipped suite outside the repository.

## Release sequence

1. Collect release changes and the [changelog entry](../docs/changelog.md) on `dev`.
   Open a PR from `dev`, or a release branch confirmed for this release, into `master`.
2. After merge, fetch `origin/master`, match its SHA to the merged PR and wait for CI to pass
   on that exact commit.
3. With explicit authorization, create and push the `vMAJOR.MINOR.PATCH` tag on that SHA.
   Pushing the tag starts publication. Merging into `master` alone does not publish.
4. Actions checks that the tagged commit is on the history of `master`, rebuilds the wheel and
   sdist from the tag, runs package CI and publishes the checked artifacts to PyPI via OIDC.
   Verify the exact published version with the [wheel verification guide](guides/verify-wheel.md).
5. After publication, Actions advances `docs-release` for Read the Docs only if the new version
   is higher and its commit descends from the release tag currently at the tip of `docs-release`.
   If histories diverge, reconcile them on `master` and publish a new release.
6. After PyPI publication, open a PR from `master` into `dev` and choose **Create a merge commit**
   to preserve the tagged commit in the history of `dev`. After merge, fetch `origin/dev` and
   [verify that it contains the release tag](CONTRIBUTING.md#sync-master-back-into-dev).
