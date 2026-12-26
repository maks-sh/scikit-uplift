# Documentation version menu

On English project pages the language and version selectors sit above search.
On narrow screens the language selector is also in the top bar.
Choose **English → 简体中文** to open the matching Chinese page. An untranslated
page such as `api/models/index.html` opens the Chinese homepage. Tutorials with
a Russian edition also offer **Русский** in that list. The Chinese project keeps its own navigation.

The English build bundles the same reviewed paths as the Chinese sitemap in
`_static/js/version-menu.js`. The menu recognizes directory indexes and the
`-ru.html` tutorials. It uses an exact path match within the selected release.
It never probes the server for missing pages. Only the linked Chinese
`latest` homepage gets these page links. Other languages use the homepages
provided by Read the Docs.

The version selector always opens the chosen release's homepage. The download
icon links directly to a single available file or opens a list of formats.
All destinations are same-origin links. Use Tab to move between controls,
Enter to open a list and Escape to close it.

## Independent installation

Sphinx renders [the script template](../../docs/_static/js/version-menu.js_t)
with [the menu implementation](../../docs/_templates/version-menu.js). Use the
built script for archives. It runs independently of the archive rebuild overlay.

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
4. After both languages are published, try a translated tutorial, an old flat
   API page and v0.8.0, which already embeds the earlier menu. Check for a
   single menu above search, verify the Chinese destinations, follow a version
   link, download an archive and test the narrow layout with the keyboard.
5. Only after those checks, disable the standard RTD flyout for the main project
   so its filename-preserving version links are not exposed alongside the new
   menu. Other Addons and translation-project settings remain independent.

Use the script under `latest` to keep the embedded translation list current.
A pinned script must be updated when the translated paths change. The new
script replaces the visible v0.8.0 menu. Subsequent loads refresh the list
without adding another menu or registering duplicate event handlers.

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

Follow `docs/AGENTS.md` for the Sphinx build and tutorial checks. If you edit only
the menu templates, pass `-a` to Sphinx so it refreshes the static assets.
For a browser review using that HTML, start the local fixture server.

```sh
python docs/tests/serve_version_menu_fixture.py --html-root /tmp/docs-html --zh-html-root /tmp/docs-zh \
  --archive-html-root v0.1.2=/tmp/docs-v0.1.2 \
  --request-log /tmp/version-menu-requests.jsonl
```

Open the printed local tutorial URL. `?data=event` exercises data arriving after
the script, `?api=missing` removes the original API meta declaration to exercise
the standalone archive installer, and `?data=missing` exercises unavailable
Addons data. `/__fixture/mobile?data=event` wraps the real documentation in an
iframe whose own viewport is 375px wide; `?page=archive&api=missing` uses the
configured old flat API page in that frame. The fixture
uses the built English script and controlled RTD data. Pass `--zh-html-root`
with a Chinese build to test translated content. The v0.1.2 fixture offers
three download formats. Add `--archive-html-root v0.8.0=/tmp/docs-v0.8.0`
to test upgrading the earlier menu in place.

The server records requests and statuses, so the reviewer can confirm that
version selection requests only the selected homepage. It does not contact RTD
or mutate published documentation. An optional old-version HTML root lets the
reviewer also start from a real old flat API page.

