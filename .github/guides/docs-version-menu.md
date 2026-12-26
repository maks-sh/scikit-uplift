# Documentation version menu

The version menu opens the selected version's homepage. It does not append the
current filename: a tutorial added recently may not exist in an older release,
and old API indexes use different paths. The destination is explicit before a
reader follows, copies or opens a link in another tab.

The menu uses the documented Read the Docs Addons data. It keeps same-origin
language homepages supplied by the linked translation projects, and HTML, PDF
and EPUB downloads actually offered for the current version. It does not add
unavailable download formats or infer translation paths from the current page.
The code is scoped to the main `scikit-uplift` RTD project; translated RTD
projects keep their existing menus and settings.

Native `details`, `summary` and anchor elements provide keyboard operation.
Repeated Addons events do not replace focused elements when the data is
unchanged. Missing or invalid Addons data leaves the documentation intact.
Local/offline builds without RTD data do not show a host-dependent menu.

## Independent installation

`docs/_static/js/version-menu.js` is a standalone, self-installing script. It has
no dependency on an archive rebuild overlay, HTML postprocessor or other PR.

New Sphinx builds include it as a deferred asset. The template requests Addons
API version 1. Before publication, review the generated menu in a preview and
check the languages and download formats configured for the project.

For already published versions, RTD's supported
[Custom Script addon](https://docs.readthedocs.com/platform/stable/custom-script.html)
can load the same file at serve time without rebuilding those versions. This is
an optional later activation step, not something performed by opening or merging
this PR:

1. Publish a reviewed copy of the script, then verify that
   `https://www.uplift-modeling.com/en/latest/_static/js/version-menu.js` serves
   that copy. For a pinned asset, use its published version URL instead.
2. Record the current **Addons → Custom Script** URL and **Flyout** setting.
   If a custom script already exists, integrate the installers in a reviewed
   entry point rather than replacing an unrelated script.
3. With explicit approval for the RTD change, set **Custom Script** to the
   verified public script URL. The standalone installer reads cached Addons
   data because serve-time scripts load after the initial data event. It also
   subscribes to future data-ready events. On frozen pages without an API meta
   tag, the installer adds the documented API 1 tag before reading cached data.
   The currently published RTD client uses API 1 by default; its public `data()`
   accessor still requires this tag. The archive regression fixture includes
   that check. New builds declare the API version before Addons starts.
4. Verify a current tutorial and an old flat API page. Follow a version link,
   switch language, download an available archive, and use the menu on a narrow
   screen with the keyboard.
5. Only after those checks, disable the standard RTD flyout for the main project
   so its filename-preserving version links are not exposed alongside the new
   menu. Other Addons and translation-project settings remain independent.

The public script URL must exist before activation. A URL under `latest` follows
future published updates; a versioned asset URL fixes the installed copy until
the setting is changed. Loading the script both from Sphinx and Custom Script
creates one menu and one data listener.

## Rollback

If Flyout is disabled and the Custom Script or Addons data fails to load, no
replacement menu appears on that page. Restore Flyout first to make the standard
navigation available while investigating the failure.

Restore the recorded Flyout setting first, then restore the recorded Custom
Script URL. This removes the serve-time installation from frozen versions.
It does not remove a script already included in a newly built page: revert its
Sphinx asset/template integration and republish that build if necessary.

No RTD setting, public build, release or merge is required to review this change.

## Why the menu does not probe the current filename

A runtime HEAD probe still requests a possibly nonexistent URL, so it would
create the wrong requests we are trying to avoid. A 200 response alone is also
insufficient: redirects can change the selected version and an error page can
use 200. An async click interceptor would leave a different URL available to
copy-link and middle-click actions.

Preserving a page across versions would require a verified list of published
pages for every target version, including explicit mappings between old and
new API layouts. Until that exists, the labelled version homepage is a small,
predictable fallback that preserves the reader's chosen release.

## Local checks

```sh
node --test .github/tests/*.test.cjs docs/tests/*.test.cjs
```

Follow `docs/AGENTS.md` for the Sphinx build and tutorial checks. For a browser
review using that HTML, start the local-only fixture server:

```sh
python docs/tests/serve_version_menu_fixture.py --html-root /tmp/docs-html \
  --archive-html-root v0.1.2=/tmp/docs-v0.1.2 \
  --request-log /tmp/version-menu-requests.jsonl
```

Open the printed local tutorial URL. `?data=event` exercises data arriving after
the script, `?api=missing` removes the original API meta declaration to exercise
the standalone archive installer, and `?data=missing` exercises unavailable
Addons data. `/__fixture/mobile?data=event` wraps the real documentation in an
iframe whose own viewport is 375px wide; `?page=archive&api=missing` uses the
configured old flat API page in that frame. The fixture
uses real Sphinx page markup and local assets, but supplies controlled RTD data
with version homepages, a linked Chinese homepage and three download formats.
The Chinese homepage may use the English layout as a navigation fixture; it is
not a translation-content check. Pass `--zh-html-root` to use a Chinese build.

The server records requests and statuses, so the reviewer can confirm that
version selection requests only the selected homepage. It does not contact RTD
or mutate published documentation. An optional old-version HTML root lets the
reviewer also start from a real old flat API page.

