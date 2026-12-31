# Maintainer release guide

Maintainers prepare the changelog on `dev` using the [changelog rules](../CONTRIBUTING.md#writing-a-changelog-entry).
Open a PR into `master` from `dev` or from the release branch agreed for this version.
Use the canonical project, `maks-sh/scikit-uplift`, for release operations. In a fork checkout, `origin` belongs to the fork.

## Review the release candidate

Use a clean worktree at the release PR's final **head SHA**. Match `git rev-parse HEAD` to the head
shown by GitHub. Complete both checks before merging. If the head changes, repeat them on the new SHA.

1. Follow the [local candidate wheel checks](verify-wheel.md). Build wheel and sdist into an empty
   `dist/`, run Twine, and install that exact wheel with its test extra in a fresh environment outside
   the checkout. Run `pip check` and the full shipped `pytest --pyargs sklift.tests` suite with the
   guide's dataset policy. Record the candidate SHA, wheel filename, test results and skips on the PR.
2. [Build HTML locally](../../docs/AGENTS.md#check-the-built-site) at the same SHA with Sphinx `-W`
   and run the tutorial link checker. Give the reviewer a preview or an archive of the complete HTML
   directory with `index.html` as its entry point. List the changelog and affected Guide, API and
   tutorial pages. Ask the reviewer to follow the changed navigation and inspect figures, formulas,
   tables and notebook downloads as applicable. For changed tutorials, confirm the
   [reader's setup cell](../../notebooks/AGENTS.md#setup-and-package-verification) upgrades the
   unconstrained `scikit-uplift` requirement with `%pip install --upgrade scikit-uplift`.
   In each language, replace temporary wheel instructions with the required package version.
   Record what was reviewed and resolve findings before merge.

### Remove weighted average uplift in 1.0.0

After the 0.9.0 deprecation cycle, check off these changes for 1.0.0.

- [ ] Remove `weighted_average_uplift` and its warning from `sklift/metrics/metrics.py`.
- [ ] Remove its import and `__all__` entry in `sklift/metrics/__init__.py`.
- [ ] Remove its `make_uplift_scorer` option and the special case in `_score_uplift`.
- [ ] Check callers and remove unused `_weighted_average_uplift` and `_weighted_uplift` helpers.
- [ ] Retire the API page and toctree entry. Preserve published links with a redirect to the
      migration guide, update both languages and record removal in the changelog.
- [ ] Replace legacy API and warning tests with checks for the removed name and scorer option.
      Keep the percentile plot tests and rerun the suite and both documentation builds.

### Check the crawl policy

Immediately before pushing the tag, [check the hidden versions](dev-docs.md#review-the-crawl-policy)
in both Read the Docs projects. Stop on any mismatch. Coordinate with RTD operators
to keep visibility and activation rules unchanged through the live check. The tag
workflow advances `docs-release` automatically and does not query RTD.
After deployment, repeat the check with `--live` before changing any settings.
The [development documentation rollout](dev-docs.md#activate-dev) requires separate approval.

### Configure the model guide redirects

Before releasing 0.8.0, configure two [Exact redirects](https://docs.readthedocs.com/platform/stable/user-defined-redirects.html#exact-redirects)
in the English Read the Docs project, using HTTP 301 for both.

| From | To |
| --- | --- |
| `/en/latest/user_guide/models/classification.html` | `/en/latest/user_guide/models/index.html` |
| `/en/stable/user_guide/models/classification.html` | `/en/stable/user_guide/models/index.html` |

Leave numbered releases unchanged. Adding the entries to the [redirect list](../../docs/tests/published_redirects.txt)
does not configure Read the Docs. The [published site check](#check-the-published-site) starts
requiring these two redirects when the commit on `docs-release` no longer contains
`docs/user_guide/models/classification.rst`.

### Check Simplified Chinese hosting

If this release introduces Chinese documentation, confirm that the English Read the Docs
project has a [linked Simplified Chinese project](../../docs/Readme.rst#hosting) using
`zh-cn` and the same `docs-release` branch. Adding the Chinese tutorial registry makes
the publication check expect these pages. It does not create the translation project.

## Tag the verified master commit

After merge, take the full **resulting commit SHA** from the merged PR. Wait for the
[push CI on `master`](../workflows/ci-test.yml) to pass on that exact SHA. If the merge changed
the candidate's tree, repeat the wheel and HTML checks on the resulting tree before tagging.
A merge into `master` leaves publication pending until a version tag is pushed.

For a backport that will not advance `docs-release`, check the candidate's shared pages
against the current `latest` site in each language before pushing the tag.
Run the [internal link check](../../docs/AGENTS.md#check-internal-links-in-both-languages)
with `GITHUB_REF_TYPE=tag` and `GITHUB_REF_NAME` set to the proposed tag. Open the
`latest` and `stable` links listed by the internal link check on the public site.
Confirm each fragment scrolls to the intended section. The backport build cannot
verify anchors on those deployed versions. Read the Docs
can build the tag independently of package CI. If a canonical target is missing, keep
that page's versioned canonical or publish the target on `latest` first.

PR [#305](https://github.com/maks-sh/scikit-uplift/pull/305) applies canonical and
translated-tutorial metadata when documentation is built.
[#306](https://github.com/maks-sh/scikit-uplift/pull/306) supplies a scoped browser
fallback for missing archive canonicals; it preserves existing links. Neither
change replaces previously published raw HTML for frozen tags. For those archives, use the reviewed
[publication maintenance overlay](../../docs/maintenance/README.md), preserving
the original revision, page content, notebook downloads and available offline
formats. Verify raw canonical and hreflang links after rebuilding; do not use
browser scripts or redirects as a substitute for rewriting the published HTML.
The backport fallback above still applies when a shared `latest` target is absent.
Before activating archive maintenance, capture the existing RTD settings,
version/download inventory and published artifacts. Tools must be exported to
the isolated `.rtd-maintenance` directory, leaving future releases' tracked files
clean for native version detection. Removing the hook only affects future
builds; it does not restore published artifacts. Follow the overlay's rollback
procedure using a verified maintenance pin and all retained formats, rather than
assuming that rebuilding an old tag with native dependencies reproduces them.

Only with explicit authorization, set `merged_sha` to that verified full SHA and `release_tag` to
the approved `vMAJOR.MINOR.PATCH`. Run this block in the same shell. The first line selects
HTTPS for the fetch and push. To use SSH, replace that line with
`project_url=git@github.com:maks-sh/scikit-uplift.git` before running the block.

```sh
project_url=https://github.com/maks-sh/scikit-uplift.git
git fetch --no-tags "$project_url" refs/heads/master &&
    test "$(git rev-parse FETCH_HEAD)" = "${merged_sha:?set the merged PR SHA}" &&
    printf '%s\n' "${release_tag:?set the authorized tag}" | grep -Eq '^v[0-9]+\.[0-9]+\.[0-9]+$' &&
    git tag -a "$release_tag" "$merged_sha" -m "Release ${release_tag#v}" &&
    tag_object=$(git rev-parse "refs/tags/$release_tag") &&
    test "$(git rev-parse "${tag_object}^{commit}")" = "$merged_sha" &&
    git push "$project_url" "${tag_object}:refs/tags/${release_tag}"
```

Stop on failure. If `master` has moved, reconcile the intended release with the maintainer.
If the tag already exists, inspect its target and the existing release run before taking further action.

## Verify publication and documentation

The [tag workflow](../workflows/PyPi_upload.yml) checks that the commit belongs to the history of
`master`, runs package CI, and rebuilds wheel and sdist from the tagged source. The tag supplies the
version for both distributions and `sklift.__version__`. Actions publishes the checked artifacts via
OIDC. The [PyPI Trusted Publisher](https://pypi.org/manage/project/scikit-uplift/settings/publishing/)
must name owner `maks-sh`, repository `scikit-uplift`, workflow `PyPi_upload.yml` and environment `pypi`.

After upload, follow the [published-wheel checks](verify-wheel.md) for that exact PyPI version.
The [weekly matrix](../workflows/weekly-pypi.yml) independently selects the latest stable version
with a non-yanked file. If a selected wheel is withdrawn, cancel any active runs that must stop.

After a successful upload, Actions advances `docs-release` for [Read the Docs](https://www.uplift-modeling.com/en/latest/)
only when its tip carries a release tag, the new version is higher and the new commit descends
from that tip. Older or equal versions leave the site on its current release. If another release
moves the branch during the push, rerun the failed documentation job. If the histories diverge,
reconcile them on `master` and publish a new release from that history.

### Check the published site

The [Published documentation workflow](../workflows/published-docs.yml) runs after a
successful tag workflow and every Friday at 07:17 UTC. For a manual check, select
**Actions → Published documentation → Run workflow** on `master`. The workflow
reports separate results for `release` and `dev`. Use **Check published release
documentation** to verify the release. A delayed dev build can turn the workflow
red while the release check passes. Neither job changes the package on PyPI.

The checker reads the release tag at `origin/docs-release`, including after a backport.
It first checks the commit in the metrics tutorial's Colab link and compares the public
notebook download to the file at that commit. It then samples the guide, API, translated
tutorials, archive canonicals and nested 404 navigation. It expects Chinese pages when
the deployed commit includes the Chinese tutorial registry. Each active entry in the
[redirect list](../../docs/tests/published_redirects.txt) must send one HTTP 301 to the
exact destination, including any fragment, followed by HTTP 200.

Once the translation project is linked and both builds are live, open the same guide
and tutorial in English and Simplified Chinese on the public domain. Confirm HTTP 200
and a canonical URL in the page's own language. Check that any `hreflang` links are
reciprocal and point to the matching published pages.

For tags containing `docs/_extra/robots.txt`, the checker verifies both public
copies against that tag and rechecks the active hidden versions in both projects.
It accepts prefixes reserved by the tag for inactive versions. The separate
[`dev` job](dev-docs.md#verify-both-editions) checks the active development
builds against their own branch. Investigate dev failures before sharing
development URLs or changing visibility.

For releases with page sitemaps, the checker compares both maps and their language
links with the sources at the deployed tag. Wait for both release builds to finish
and the release check to pass before submitting these URLs once in Google Search Console.

* [English pages and Russian tutorials](https://www.uplift-modeling.com/en/latest/pages.xml)
* [Simplified Chinese pages](https://www.uplift-modeling.com/zh-cn/latest/pages.xml)

Keep the Read the Docs version sitemap at `/sitemap.xml`. Later releases refresh the
two page sitemaps at the same URLs.

Before reporting success, the checker verifies the public notebook again and reads
the current `docs-release` commit from the remote. If either check cannot confirm
the original revision, the job fails with an inconclusive result. Rerun the full
check after the new deployment finishes.

After a release the checker retries failed checks for up to 15 minutes. Scheduled and
manual runs use a two-minute retry window. If the job fails, compare the reported
commit with the Read the Docs build, check the failing URLs, then rerun this check.
Update the redirect list when changing permanent rules in Read the Docs.

To run the same checks locally, use a full checkout with release tags, the project as
`origin` and the [documentation dependencies](../../docs/requirements.txt) installed.

```sh
git fetch origin docs-release --tags
python docs/tests/check_published_docs.py --target release
```

## Publish the GitHub Release

The tag workflow uploads to PyPI and advances `docs-release`; it does not create a GitHub Release.
Publishing that release page is a separate step. Use the maintainer's explicit authorization
already given in the task. If GitHub Release publication is not authorized, report this step as
pending instead of declaring the release complete.

After verifying publication, inspect the canonical repository's release for the approved tag.
If it already exists, check its tag, notes and publication state before taking any action; do not
recreate it or move the tag. Prepare `release_notes_file` from that version's `docs/changelog.md`
entry at the published tag, covering all included changes. Use absolute links in the notes and
include the install command, PyPI package and comparison with the previous published tag.

For a missing release, set `release_tag` to the existing approved tag and `release_notes_file`
to the prepared notes file. Set `release_latest=true` for the newest stable version, or
`release_latest=false` for an older version. With explicit publication authorization, run:

```sh
gh release create "${release_tag:?set the authorized tag}" \
    --repo maks-sh/scikit-uplift \
    --verify-tag \
    --latest="${release_latest:?set true for newest stable, false for older versions}" \
    --title "Version ${release_tag#v}" \
    --notes-file "${release_notes_file:?set the prepared release notes file}" &&
    gh release view "$release_tag" --repo maks-sh/scikit-uplift \
        --json tagName,name,isDraft,isPrerelease,url,body
```

Confirm the release targets the intended tag, is published (`isDraft` is false), has the
intended release notes and is not a prerelease for a stable version. For the newest stable
version, also verify that GitHub marks it as **Latest**; do not promote an older release over
a newer one. Record the public GitHub Release URL in the completion report.

## Sync master back into dev

After successful PyPI publication, open a PR with **base `dev` and head `master`**, even if the
release came from a release branch. Wait for the required checks. Choose **Create a merge commit**
to retain the published commit in `dev`. The current linear-history protection on `dev` requires
the owner or an administrator exempt from that protection to complete this merge. The required CI
checks still apply. If the merge method is unavailable to you, hand the PR to the owner.

After the PR merges, set `release_tag` to the exact published tag. Fetch both references from the
canonical project and check that the tagged commit is an ancestor of the fetched `dev` tip.
The first line selects HTTPS. To use SSH for both fetches, replace that line with
`project_url=git@github.com:maks-sh/scikit-uplift.git` before running the block.

```sh
project_url=https://github.com/maks-sh/scikit-uplift.git
git fetch --no-tags "$project_url" "refs/tags/${release_tag:?set the published tag}:refs/tags/${release_tag}" &&
    git fetch --no-tags "$project_url" refs/heads/dev &&
    git merge-base --is-ancestor "refs/tags/${release_tag}^{commit}" FETCH_HEAD
```

A successful block exits with status 0. If the ancestry check returns 1, inspect the PR's base,
head and merge method before marking the release complete. The GitHub Release must also be
published with release notes; a missing or draft release page leaves that step pending.
