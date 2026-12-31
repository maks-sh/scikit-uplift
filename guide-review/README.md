# Illustrated User Guide checkpoint

This directory preserves the English and Simplified Chinese guide drafts for Introduction, Uplift models, Uplift metrics and Treatment policies. The editable HTML sections contain the text, TeX, slide order, cross-references and anchor IDs. Each language has its own chapter indexes. The images directory contains the original artwork and editable SVG diagrams. Shared files appear once. The CSV contains the 100 illustrative customer records used in the metrics chapter.

These are review sources for migration into the Sphinx pages and translation catalogs. They do not replace the published guide. API and tutorial links assume the documentation site layout. Use the carousel styles and script in docs/_static and the documentation MathJax settings when rendering these sections.

The cumulative gain chapter includes the Hillstrom spending example. The RATE and metric selection pages cover QINI and AUTOC. Preserve the hand-drawn Qini diagram and the original percentile chart during integration.

## Chapter navigation

Use the page order in each chapter index for the sidebar and previous/next links. The guide index lists 29 chapter pages across four chapters. Use “Uplift models” (增量模型) in the menu and breadcrumbs. In Uplift metrics, link Uplift by percentile directly to Uplift curve and AUUC. Redirect the former weighted_average_uplift.html guide URL to uplift-by-percentile.html. Link calibration directly to the metric selection guide.

When rendering introduction/index.html, load MathJax and the carousel assets even if the original page template had no math. The three steps in #notation contain 3, 4 and 8 inline expressions respectively. Check all three after MathJax finishes.

Use docs/_ext/guide_metadata.json for titles and descriptions in the review shell. Each entry contains the title without the project suffix followed by the description. Preserve the original H1 and append the project suffix once.

## Migration baseline

The source checkpoint is `7102233`. The [SEO handoff](new-pages-seo.csv) lists proposed paths, page headings, complete browser titles and descriptions for English and Simplified Chinese. The [review inventory](review-inventory.csv) counts elements in the HTML fragments before Sphinx processing. Datasets remains in Sphinx.

The public 0.8.0 search indexes and guide links identified 21 pages per language. The [anchor manifest](../docs/tests/published_guide.json) records each main article’s IDs and named anchors, excluding navigation and search controls. All 20 proposed new URLs returned 404 on the published site. Preserve the published paths even when moving a lesson in the sidebar.

After building both languages, run `python docs/tests/check_guide_anchors.py EN_HTML ZH_HTML`. The checker protects the current Sphinx pages. When splitting Metrics, keep the old fragments on the index as working links to the new content, including with JavaScript disabled. Update the semantic checks in the same change. Never remove a published fragment from the manifest to silence a failure.

### Planned destinations for the old Metrics index

Keep `uplift-metrics`, `uplift-metrics-guide` and `references` on the index. The other 17 fragments have these destinations, relative to `metrics/`.

| Published fragments | Destination |
| --- | --- |
| `uplift-k`, `uplift-at-k` | uplift-at-k.html#uplift-k |
| `uplift-by-percentile`, `id1`, `weighted-average-uplift`, `id2` | uplift-by-percentile.html#uplift-by-percentile |
| `id4` | uplift-by-percentile.html#id4 |
| `plotting-uplift-calibration`, `uplift-calibration-plot` | uplift-calibration.html#plotting-uplift-calibration |
| `uplift-calibration-bands` | uplift-calibration.html#uplift-calibration-bands |
| `area-under-uplift-curve`, `uplift-auc` | uplift-curve.html#area-under-the-uplift-curve |
| `area-under-qini-curve`, `qini-auc` | qini-curve.html#what-does-the-coefficient-mean |
| `id5` | qini-curve.html#qini-sketch |
| `id3` | choosing-an-uplift-metric.html#cheat-sheet |
| `worked-example` | choosing-an-uplift-metric.html#worked-example |

Also retain `policies/index.html#id1` as a link to the policy comparison in `metrics/policy.html#id1`.

### Sphinx components

Use the existing `.. carousel::` directive for ordered steps, with `:local:` to omit individual headings from the sidebar. Supply 16:9 slide artwork using `.. image::` and translated alt text. Keep equations in math nodes. The following pattern exposes the summary to gettext, renders native disclosures without JavaScript and stacks the two formulas on narrow screens.

```rst
.. container:: guide-details

   Compare the two formulas

   .. container:: guide-pair

      .. math::

         U(k) = k (p_T - p_C)

      .. math::

         Q(k) = N_T (p_T - p_C)
```
