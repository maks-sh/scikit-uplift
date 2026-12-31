# Illustrated User Guide checkpoint

This directory preserves the English and Simplified Chinese guide drafts for Introduction, Uplift models and Uplift metrics. The editable HTML sections contain the text, TeX, slide order, cross-references and anchor IDs. Each language has its own chapter indexes. The images directory contains the original artwork and editable SVG diagrams. Shared files appear once. The CSV contains the 100 illustrative customer records used in the metrics chapter.

These are review sources for migration into the Sphinx pages and translation catalogs. They do not replace the published guide. API and tutorial links assume the documentation site layout. Use the carousel styles and script in docs/_static and the documentation MathJax settings when rendering these sections.

The checkpoint excludes the separate Hillstrom spending, QINI versus AUTOC and coupon walkthrough proposals. Preserve the hand-drawn Qini diagram and the original percentile chart when integrating the chapters.

## Pending removal

- [ ] Remove **Comparing rankings on Hillstrom** (`user_guide/metrics/hillstrom.html`) from the English and Simplified Chinese builds after final review. The chapter menus and previous/next links already skip it. Keep the direct preview URL available until removal. The proposed continuous-outcome tutorial notebook is deferred.

## Chapter navigation

Use the page order in each chapter index for the sidebar and previous/next links. The guide index lists all 23 pages across the three chapters. Use “Uplift models” (增量模型) in the menu and breadcrumbs. In Uplift metrics, link Uplift by percentile directly to Uplift curve and AUUC. Redirect the former weighted_average_uplift.html guide URL to uplift-by-percentile.html. Link calibration directly to the metric selection guide.

When rendering introduction/index.html, load MathJax and the carousel assets even if the original page template had no math. The three steps in #notation contain 3, 4 and 8 inline expressions respectively. Check all three after MathJax finishes.

Use docs/_ext/guide_metadata.json for titles and descriptions in the review shell. Each entry contains the title without the project suffix followed by the description. Preserve the original H1 and append the project suffix once.
