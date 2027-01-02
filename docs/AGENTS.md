# Documentation

## Write the User Guide

Write the [User Guide](user_guide/index.rst) as a textbook on uplift modeling and causal
inference. Use short sentences for readers who use English as a second language. Define
terms when first needed. Skip sales claims, repeated introductions and empty overview pages.

- Start with a decision, such as who should receive a coupon. Identify the treatment, control,
  outcome and time window. Explain what assignment and overlap assumptions justify the comparison.
- Build intuition before using a formula. Define its symbols and units. For a learner, trace what
  `fit` learns and what `predict` compares for the same customer. Include only the runnable code
  needed to demonstrate the idea.
- Work through a result and its limits. Predicted purchase probabilities of 20% with a coupon and
  15% without imply **5 percentage points** of estimated uplift. We only observe one
  outcome per customer. Explain how the estimate informs the decision.
- Follow the [validation example](user_guide/metrics/validation.rst). Use pre-treatment features.
  Keep rows, assignments and outcomes aligned. Fit the entire pipeline inside each training fold.
  Choose the model and policy on validation data. Reserve test outcomes for final evaluation.

When a diagram clarifies the steps, label the groups and show which rows feed each step.
For a sequence, see the [carousel example](Readme.rst#step-by-step-examples). Check both
languages on a narrow screen and make sure the steps remain readable without JavaScript.
Recompute percentages from the original counts for the stated split. Check denominators,
units and rounding against captions, alt text and translations.

When organizing chapters, use this teaching order. Keep existing URLs and labels as you edit
the relevant toctrees. Limit reordering to the requested work.

- Introduction → Models → Metrics → Policies → Datasets → Credits. Introduce
  [customer types](user_guide/introduction/clients.rst) before [data collection](user_guide/introduction/data_collection.rst).
- In [Models](user_guide/models/index.rst), teach `SLearner`, `TLearner`, `XLearner`, `RLearner`,
  `DRLearner`, then class transformation and transformed outcome. Use `SoloModel` and `TwoModels`
  only for migration guidance and legacy API documentation.

Extend an existing chapter when it answers the same question. Give a method its own page and
toctree entry when the assumptions or interpretation warrant it. Link the API entry and a
[worked tutorial](tutorials.rst). When a capability changes, update its API entry, related
notebooks and links back to the chapter.

## Write the API reference

Let autodoc read the signature from the implementation. Document parameters, defaults, input and
output shapes, fitted attributes and exceptions in the public symbol's Google-style docstring.
Run examples through the public import. Keep exhaustive option lists in the API reference.
Use the matching autodoc directive under [api](api/), following [SLearner](api/models/SLearner.rst)
or [uplift_at_k](api/metrics/uplift_at_k.rst). Add new pages to the subpackage's `index.rst`
toctree. Inspect the rendered signature, members and links.

Near the function or class summary, link to the specific User Guide section that explains
the concept and how to interpret the result. Use a Sphinx `:ref:` with a descriptive caption.
Keep the API example short and runnable on its own. When a tutorial covers the workflow,
also link to the relevant notebook section after the example.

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
export READTHEDOCS_CANONICAL_URL="https://www.uplift-modeling.com/en/latest/"
html_dir="$(mktemp -d)"
python -m sphinx -W -b html docs "$html_dir"
python docs/tests/check_tutorial_links.py "$html_dir" "$READTHEDOCS_GIT_COMMIT_HASH"
```

Open the affected HTML and follow the links a reader would use from the guide or tutorial catalog.
Run changed Quick Start, guide and migration snippets in reader order in a fresh interpreter.
Try the advertised input types and modes. For example, check where categorical features become
numeric before a learner builds interactions. Compare outputs with the explanation and figures.

For each changed notebook, compare the downloaded file with the blob at the build SHA
(`git show "${READTHEDOCS_GIT_COMMIT_HASH}:notebooks/<filename>.ipynb"`). The tutorial checker
verifies the URL and compares the download to the working copy. Where **Open in Colab** appears,
follow it once the revision is on GitHub and check that it opens the tested notebook. For a
local-only commit, report the live Colab check as pending.

## Update Simplified Chinese

Update the English source and its reviewed translation in the same change. Use the
[English build above](#check-the-built-site) and the same shell for the steps below.
[conf.py](conf.py) sets `gettext_compact = False`, so each translated guide page has its own catalog.
For [notebook translations](../notebooks/AGENTS.md#translate-a-notebook), use the notebook
generator instead.

```sh
gettext_dir="$(mktemp -d)"
python -m sphinx -W -b gettext docs "$gettext_dir"
```

For each translated page you change, set `page` to its path under `docs/` without the extension.
This example updates the S-learner catalog in place. Skip the update when only checking a build.

```sh
page=user_guide/models/solo_model
pybabel update -l zh_CN --no-wrap --no-fuzzy-matching --init-missing \
  -i "$gettext_dir/$page.pot" -o "docs/locale/zh_CN/LC_MESSAGES/$page.po"
```

- Review the diff against the fresh template. Let Babel maintain `msgid` and source references.
  Translate headings, prose, descriptions and image alt text in `msgstr`. Preserve directive
  syntax, role targets, labels, URLs, anchors, placeholders, code, identifiers and math symbols.
  Translate the caption in a `:ref:` role and keep the target unchanged.
- Check changed and obsolete (`#~`) entries against the English source. Resolve fuzzy matches
  and empty translations by reading the new context. Copy the source only for content that
  should stay literal. Sphinx can silently fall back to English. Do not edit `.pot` or HTML
  output to fix a translation.
- Follow the [translation glossary](Readme.rst#updating-a-translation), including 干预组 for
  treatment and 对照组 for control. Shared UI text lives in [sphinx.po](locale/zh_CN/LC_MESSAGES/sphinx.po).
  Check technical terms in search and adjust [search.txt](locale/zh_CN/search.txt) if jieba splits them.
- Add a new translated page to `CHINESE_PAGES` in [conf.py](conf.py) after review. Check its
  toctree entry in both languages. English-only API references should resolve to the English
  site through the existing Sphinx hooks. Commit reviewed `.po` files. Leave generated HTML,
  `.pot` and `.mo` files to the build.

## Check internal links in both languages

Use a full checkout with release tags. Run the English build and gettext extraction above.
For a local [Makefile](Makefile) preview use Sphinx's `-D language=zh_CN`, as in the
[local build instructions](Readme.rst#simplified-chinese). For these CI checks, simulate
Read the Docs with `zh-cn`. Use separate output directories for English and Chinese.

```sh
zh_dir="$(mktemp -d)"
zh_archive="$(mktemp -d)"
(
  export READTHEDOCS=True READTHEDOCS_LANGUAGE=zh-cn READTHEDOCS_VERSION=latest
  export READTHEDOCS_CANONICAL_URL=https://www.uplift-modeling.com/zh-cn/latest/
  python -m sphinx -W -b html docs "$zh_dir"
  python -m sphinx -W -b singlehtml -d "$zh_dir/.doctrees" docs "$zh_archive"
)
python docs/tests/check_zh_cn.py "$html_dir" "$zh_dir" "$gettext_dir" --complete --archive "$zh_archive"
python docs/tests/check_internal_links.py "$html_dir" "$zh_dir"
python docs/tests/check_sitemaps.py "$html_dir" "$zh_dir"
```

`check_sitemaps.py` compares both `pages.xml` files with the sources at `HEAD` and the
rendered pages. Commit added or removed pages and translation registry changes before this check.

[check_zh_cn.py](tests/check_zh_cn.py) checks current messages for missing, empty or fuzzy
translations. It also checks search, anchors, code, math and tutorial downloads. Review the
changed pages side by side for stale wording, English fallback and incorrect numbers.
Check titles, descriptions, figures and same-language canonical URLs in the HTML.

`check_internal_links.py` compares page paths with `origin/docs-release` by default.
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

## Check mobile API layout

With Google Chrome installed, check both HTML builds for horizontal overflow at 320 and 375 px.
Playwright is only needed for this check. CI uses Chrome from the Ubuntu runner.

```sh
python -m pip install playwright==1.56.0
python docs/tests/check_api_layout.py "$html_dir" "$zh_dir"
```

## Check published URLs

A local build cannot verify Read the Docs routing. Keep published paths, section anchors and
downloads working. When a permanent redirect changes, update the [redirect list](tests/published_redirects.txt)
to match the actual hosting rule. The list tests redirects and does not configure them. Expect
one 301 to the final URL including any fragment, followed by 200. Verify the anchor in the page.

Follow the [hosting guide](Readme.rst#hosting) for the linked `zh-cn` project on `docs-release`.
Check the language menu, search, canonical URLs and any reciprocal `hreflang` links on the
[deployed site](../.github/guides/release.md#check-the-published-site). Report any live checks
that still need deployment.

## Check versioned links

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
