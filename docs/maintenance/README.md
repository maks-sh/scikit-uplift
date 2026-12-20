# Maintaining published release documentation

This overlay fixes publication behaviour while building the documentation and
Python code from the requested Git revision. It does not move release tags,
replace archived documentation with `latest`, or change version URL identifiers.

The development branch already contains the canonical policy from
[PR #305](https://github.com/maks-sh/scikit-uplift/pull/305) and the missing
canonical fix from [PR #306](https://github.com/maks-sh/scikit-uplift/pull/306).
The current 404 extension also fixes links when that configuration is built.
Those source changes do not update previously published frozen release HTML.
This overlay applies the same policy during publication of the original tags;
it does not introduce a second canonical policy in Sphinx's current `conf.py`.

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
git archive FETCH_HEAD docs/maintenance docs/_static/js/version-menu.js | tar -x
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
silently publish empty API pages. Scikit-learn is pinned before metadata routing
was introduced so it does not inject new request methods into archived classes.

The postprocessor fixes nested 404 links and canonical URLs in the actual HTML
before upload, and publishes the version-menu script. It does not depend on
browser JavaScript to repair the canonical element. RTD's serve-time Addons
metadata remains the authority for the currently requested version.
Early releases with no 404 page receive a small version-specific error page
linking only to pages present in that release, instead of using latest's menu.

Rebuild an isolated preview first. Verify a normal page, nested 404, version
menu, raw canonical, and ZIP contents. Then rebuild each affected published
version. Changing the checkout configuration alone does not modify already
published HTML.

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
- Version-menu destinations exist, or are explicitly labelled links to the
  selected version's homepage when the current document is unavailable.
- The downloadable ZIP contains the corrected pages and version-menu asset.

Do not add redirects for every missing document introduced after an old release.
Those addresses can correctly return 404.

## Rollback

Restore the previous **Git checkout command** setting (empty before this
maintenance change), then rebuild any version that needs its original published
output restored. The original tags and commits remain available. Restoring the
setting does not by itself undo files that have already been uploaded.
