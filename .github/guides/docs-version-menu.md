# Documentation version menu

Both the English and Chinese sites show language and version selectors above search.
On narrow screens the language selector is also in the top bar.
Choose **English → 简体中文** to open the matching Chinese page and
**简体中文 → English** to return to its English edition. An untranslated page
such as `api/models/index.html` opens the Chinese homepage. English tutorials
with a Russian edition also offer **Русский** in that list.

Both builds bundle the same reviewed paths as the Chinese sitemap in
`_static/js/version-menu.js`. The menu recognizes directory indexes and the
`-ru.html` tutorials. Read the Docs can return the current version in a
translation URL even if that language has no such build. Switching between
English and Chinese from `stable` or an archive therefore opens the matching
`latest` page, or its language homepage if the path is missing. The menu
never probes the server. On `dev`, it opens the other language's `dev` homepage
because the two development builds can finish at different times.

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

1. Before publishing, record the current **Addons → Custom Script** URL and
   **Flyout** setting. If the URL points to `latest`, publishing a new release
   also changes the script on archives. Keep a verified, versioned URL for
   the previous script if you need to restore it. If the script includes
   other features, keep them in the new entry point and preserve the original.
2. Publish a reviewed copy of the script, then verify that
   `https://www.uplift-modeling.com/en/latest/_static/js/version-menu.js` serves
   that copy. For a pinned asset, use its published version URL instead.
   Check that both languages are live and the paths in the served script
   match `/zh-cn/latest/pages.xml` before enabling it on archives.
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
   single menu above search, switch languages in both directions, follow a version
   link, download an archive and test the narrow layout with the keyboard.
5. Only after those checks, disable the standard RTD flyout for the main project
   so its filename-preserving version links are not exposed alongside the new
   menu. Other Addons and translation-project settings remain independent.

Use the script under `latest` to keep the embedded translation list current.
A pinned script must be updated when the translated paths change. The new
script replaces the visible v0.8.0 menu. Subsequent loads refresh the list
without adding another menu or registering duplicate event handlers.

## Rollback

Enable Flyout first so readers can navigate while you restore the previous menu.

If Custom Script was empty, clear it. If the recorded URL still serves the
previous file, restore that URL.
Reusing a `latest` URL after publication keeps the new script. In that case,
use the verified versioned URL or clear **Custom Script** if it only provided
the menu. For a shared script, restore the entry point with the other features
intact. Reload a frozen page. Only disable Flyout again if it was previously
disabled and you have verified that the replacement menu works.

Changing Custom Script leaves any menu bundled with the page in place.
To roll back a bundled menu, revert its Sphinx asset or template and republish
the affected build.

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

Install Pandoc and the [documentation dependencies](../../docs/AGENTS.md#check-the-built-site).
From the repository root, build both languages and start the local server in
the same shell. Use `-a` to refresh the static assets after editing menu templates.

```sh
preview_dir="$(mktemp -d)"
export READTHEDOCS_GIT_COMMIT_HASH="$(git rev-parse HEAD)"
export READTHEDOCS_CANONICAL_URL=https://www.uplift-modeling.com/en/latest/
python -m sphinx -W -a -b html docs "$preview_dir/en"
(
  export READTHEDOCS=True READTHEDOCS_LANGUAGE=zh-cn READTHEDOCS_VERSION=latest
  export READTHEDOCS_CANONICAL_URL=https://www.uplift-modeling.com/zh-cn/latest/
  python -m sphinx -W -a -b html docs "$preview_dir/zh-cn"
)
python docs/tests/serve_version_menu_fixture.py \
  --html-root "$preview_dir/en" --zh-html-root "$preview_dir/zh-cn" \
  --request-log "$preview_dir/requests.jsonl"
```

Open the printed local tutorial URL. `?data=event` exercises data arriving after
the script, `?api=missing` removes the original API meta declaration to exercise
the standalone archive installer, and `?data=missing` exercises unavailable
Addons data. `/__fixture/mobile?data=event` wraps the real documentation in an
iframe with a 375px viewport. Use `/__fixture/mobile?page=zh-cn` to start in
Chinese. The fixture loads each language's own script with controlled RTD data.
Switch between `latest`, `stable` and `v0.8.0` in the Chinese version menu.
Each link should open the selected Chinese homepage and mark that version as current.
Try `/en/stable/user_guide/introduction/comparison.html` and the same path
under `/en/v0.8.0/`. Both should open the Chinese chapter under `/zh-cn/latest/`.
The fixture also simulates both hidden `dev` routes using the local HTML.

To test an archive, add `--archive-html-root VERSION=PATH` to the server command.
Use the directory containing that release's built `index.html`. With `v0.1.2`,
open `/__fixture/mobile?page=archive&api=missing` to check the old flat API page
and three download formats. Use `v0.8.0` to test upgrading its menu in place.

The server records requests and statuses in `$preview_dir/requests.jsonl`.
Check that selecting a version requests only its homepage. The server does
not contact RTD or change published documentation.

