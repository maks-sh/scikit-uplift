# Documentation

Choose the page by the reader's question.

- **How do I call it?** Add or update the page under [api](api/) for the public symbol. Use
  the existing autodoc directive and include new pages in the corresponding index's toctree.
- **When should I use it?** Update the relevant [User Guide](user_guide/index.rst) chapter for a
  new capability or change in interpretation. Extend a section when it answers the same question.
  Give a new method its own page and toctree entry when its assumptions or interpretation need
  a separate explanation. Show the inputs and explain what the result means for the user's
  decision. Link the API entry and the worked notebook from the guide.
  See the [model chapters](user_guide/models/index.rst) and the [metric selection guide](user_guide/metrics/index.rst).
- **How do I use it end to end?** Link to a worked [tutorial](tutorials.rst). For changes to a
  notebook or its rendered page, also read the [notebook guide](../notebooks/AGENTS.md).

Preserve published page paths, section anchors and download links when editing the navigation.
For release changes, describe the user-visible effect in [the changelog](changelog.md).
Keep repository instructions out of Sphinx's published pages and search index.

## Check the built site

With Pandoc on PATH, run these commands from the repository root. Use the same build revision
and canonical URL for Sphinx and the tutorial checker, as in [CI](../.github/workflows/ci-test.yml).
For notebook review, use a clean worktree at the tested commit so that new notebooks and edited
outputs are in that revision. A build with uncommitted changes is useful for a local preview.

```sh
python -m pip install . -r docs/requirements.txt
export READTHEDOCS_GIT_COMMIT_HASH="$(git rev-parse HEAD)"
export READTHEDOCS_CANONICAL_URL="https://docs.example.org/en/test-version/"
html_dir="$(mktemp -d)"
python -m sphinx -W -b html docs "$html_dir"
python docs/tests/check_tutorial_links.py "$html_dir" "$READTHEDOCS_GIT_COMMIT_HASH"
```

Open the affected HTML and follow the links a reader would use from the guide or tutorial catalog.

For each changed notebook, compare the downloaded file with the blob at the build SHA
(`git show "${READTHEDOCS_GIT_COMMIT_HASH}:notebooks/<filename>.ipynb"`). Once that revision is
available on GitHub, follow **Open in Colab** from the rendered page and check that it opens the
tested notebook. For a local-only commit, report the live Colab check as pending. The tutorial
checker verifies the URL and compares the download to the working copy.

## Check internal links in both languages

Use a full checkout with release tags. After building the English HTML above, run:

```sh
zh_dir="$(mktemp -d)"
READTHEDOCS=True READTHEDOCS_LANGUAGE=zh-cn READTHEDOCS_VERSION=test-version \
  READTHEDOCS_CANONICAL_URL=https://docs.example.org/zh-cn/test-version/ \
  python -m sphinx -W -b html docs "$zh_dir"
python docs/tests/check_internal_links.py "$html_dir" "$zh_dir"
```

In a fork, fetch the upstream release branch and tags and pass
`--published upstream/docs-release`. The check protects source-backed page paths
from the common ancestor with the published branch. Keep the old page or [declare a direct redirect](tests/published_redirects.txt) and configure it on Read the Docs.

For tags older than or equal to the deployed release,
the check lists links to `latest` and `stable` for [manual verification](../.github/guides/release.md#tag-the-verified-master-commit).
All branch and PR builds check these links against the candidate site.

The checker reads URLs in the rendered HTML, including links to stylesheets.
It does not parse URLs inside CSS or JavaScript. Use root-relative or absolute
paths for 404 navigation so it works at any depth. Link directly to the final page
even when Read the Docs redirects an old URL.

The offline check looks up numbered release pages in Git tags. For a generated file
or section in a frozen release, add the exact path (including any fragment) to
`docs/tests/archive_targets.txt`. Use `{version}` only for files present in every
[reviewed release](maintenance/README.md). The archive workflow verifies each
file and fragment against the rebuilt HTML. Prefer a direct page link when the
release has a dedicated API page.

For newer releases, use the exact tag and language in the path. CI reconstructs
the HTML from that tag using the [archive dependencies](maintenance/requirements.txt)
without applying the maintenance overlay. Read the Docs installs the tagged package
and its own documentation requirements, so generated pages and anchors can differ.
Open the versioned URL on the published site and confirm the file or section before
adding it to the inventory.
