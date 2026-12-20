# Maintaining published release documentation

This overlay fixes publication behaviour while building the documentation and
Python code from the requested Git revision. It does not move release tags,
replace archived documentation with `latest`, or change version URL identifiers.

The development branch contains the build-time canonical and tutorial hreflang
policy from [PR #305](https://github.com/maks-sh/scikit-uplift/pull/305).
[PR #306](https://github.com/maks-sh/scikit-uplift/pull/306) supplies a separate,
scoped browser fallback for missing canonical links on 55 published guide pages.
That fallback preserves existing links and does not change the raw archived HTML
or dashboard settings. The current 404 extension also fixes links when that
configuration is built. None of those source changes replaces already published
frozen files. This overlay applies the accepted policy to raw HTML when the
original tags are rebuilt; the fallback then leaves the existing canonical alone.

The legacy build environment is restricted to the exact 14 published release
commit SHAs listed in `install_overlay.py`, corresponding to v0.1.0–v0.7.1.
`HEAD` decides eligibility, not the version name: aliases such as latest/stable
receive the overlay while they point to one of these commits. New commits keep
their native build configuration and dependencies, so future releases are not
forced to use the legacy scikit-learn pin. Expanding the list requires an
explicitly reviewed change and another archive build check.

Read the Docs supports [custom Git checkout commands](https://docs.readthedocs.com/platform/stable/build-customization.html#custom-git-checkout-commands-advanced).
It executes these commands before reading the configuration from the working
tree. When custom checkout commands are configured, its normal checkout is
skipped. The overlay therefore leaves `HEAD` at the original requested commit
and copies only the publication tools from a reviewed maintenance commit.

## Publishing

Commit and push these tools before configuring Read the Docs. Replace
`MAINTENANCE_COMMIT_SHA` below with the full commit SHA containing the reviewed
files; do not use a moving branch name. In the project's **Settings → Git
checkout command**, enter one command per line:

```sh
git clone --no-checkout --filter=blob:none --depth 1 "$READTHEDOCS_GIT_CLONE_URL" .
git fetch --depth 1 origin "$READTHEDOCS_GIT_IDENTIFIER"
git checkout --detach FETCH_HEAD
git fetch --depth 1 origin MAINTENANCE_COMMIT_SHA
git archive FETCH_HEAD docs/maintenance | tar -x
python3 docs/maintenance/install_overlay.py
```

Keep the project's **Build configuration file** empty (automatic discovery) or
set it to `.readthedocs.yml`. For eligible release commits the installer writes
that one file, refusing an additional root `.readthedocs.yaml` that would make
configuration discovery ambiguous. Other commits keep their native YAML.
The installer refuses to apply to another RTD project.

The configuration creates an isolated Python environment with modern build
dependencies and imports `sklift` from the original checkout through its
original Sphinx configuration. It does not install the current scikit-uplift
package over an old release. It builds HTML, applies `fix_html.py`, and packages
the corrected HTML as the downloadable ZIP. Both formats use the same output;
the ZIP step must not run a second, uncorrected Sphinx build.

The installer also appends an idempotent build-only exclusion for
`maintenance/**` to the checked-out `docs/conf.py`, so old Sphinx configurations
do not publish this README or the other maintenance files as documentation.
This working-tree change does not alter the original commit or its tag. The
exclusion is also applied to newer Sphinx revisions after exporting the tools,
without replacing their native build configuration.

Warnings fail the build, including failed autodoc imports that would otherwise
silently publish empty API pages. Two immutable v0.1 releases retain their
reviewed markup diagnostics: only the exact recorded paths, lines and messages
are accepted, once each, and remain visible in the build log. Readme pages are
still rendered. For v0.3.0–v0.3.2 the declared but absent, unused bibliography
is disabled; those sources contain no citation or bibliography directives. Scikit-learn is pinned before metadata routing
was introduced so it does not inject new request methods into archived classes.

The `--build-html` helper sets Sphinx's `release` and `version` from the verified
release commit, following the version-metadata principle of
[PR #273](https://github.com/maks-sh/scikit-uplift/pull/273). The uninstalled archive
can otherwise report `0+unknown` through package metadata. An RTD alias such as
`latest` is not a package release number: when it points at the v0.6.0 commit,
the page title must still say `0.6.0`. Unknown commits cannot use this legacy
helper and retain their native build and versioning configuration. No package
code is installed from a newer release to supply the metadata.

The postprocessor fixes nested 404 links and canonical URLs in the actual HTML
before upload. Tutorial hreflang URLs follow the canonical destination while
notebook downloads, Colab revisions and in-page language links retain the
original build. No browser JavaScript is needed to repair this metadata.
Early releases with no 404 page receive a small version-specific error page
linking only to pages present in that release, instead of using latest's menu.

Rebuild an isolated preview first. Verify a normal page, nested 404, raw canonical,
tutorial hreflang and ZIP contents. Then rebuild each affected published
version. Changing the checkout configuration alone does not modify already
published HTML.

Before publication, verify that shared `latest` targets exist in each language,
as required by #305. If a target is absent, publish it first or review a narrow
versioned-canonical exception for that archive; do not substitute a homepage or
apply a redirect to unrelated content.

## Validation

For each rebuilt version, check:

- RTD reports the original requested commit as the checked-out revision.
- Existing API pages and documentation retain that release's content.
- Raw HTML follows the existing canonical policy: shared guide/tutorial pages
  of frozen tags and pages on `stable` point to `latest`; version-specific API,
  installation and release-note pages on tags keep their own version. Error
  and search pages remain tied to the requested version.
- Menu, search and asset URLs on an arbitrarily nested 404 resolve from the
  version root instead of accumulating path segments.
- The downloadable ZIP contains the corrected pages and original assets.

Do not add redirects for every missing document introduced after an old release.
Those addresses can correctly return 404.

## Existing PDF and EPUB downloads

Read the Docs removes a published offline format when it is omitted from the
new build configuration. The installer therefore selects verified originals by
the original commit and adds only those formats and copy jobs. It does not
regenerate PDF or EPUB, invent missing formats, or fetch mutable downloads at
build time. The same commit selection covers numbered tags, latest and stable.

The versioned package contains **11 original files (56,165,544 bytes)** in a
**12,232,600-byte** solid archive. The manifest records each public source URL,
size and digest. The package and selected members are verified before changing
the build configuration or copying output; missing or corrupt inputs fail the
build instead of dropping a previously available download.

| Original release | PDF bytes | EPUB bytes |
|---|---:|---:|
| v0.1.0 | 587,534 | 1,985,779 |
| v0.1.1 | 592,378 | 1,987,310 |
| v0.1.2 | 593,220 | 1,986,893 |
| v0.2.0 | 5,438,214 | 10,653,376 |
| v0.3.0 | — | 10,889,072 |
| v0.3.1 | — | 10,863,767 |
| v0.3.2 | — | 10,588,001 |

The corrected HTMLZIP is rebuilt from the corrected HTML. The preserved PDF
and EPUB files remain byte-identical to their recorded originals.

## Rollback

Restore the previous **Git checkout command** setting (empty before this
maintenance change), then rebuild any version that needs its original published
output restored. The original tags and commits remain available. Restoring the
setting does not by itself undo files that have already been uploaded.
