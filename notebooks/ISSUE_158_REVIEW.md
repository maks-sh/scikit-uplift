# Local review of issue 158

Issue: https://github.com/maks-sh/scikit-uplift/issues/158

Branch: `docs/issue-158-notebook-gaps`.
Base: `afa58a012420f813b414512aade477126eaded23` (freshly fetched `origin/dev`).
No push, PR, issue changes, tags or publication. The old #168 was not modified.
The original one-line setup fix remains its own commit (`febd3a1`).

## Notebook structure

18 sources map one-to-one to 18 `.nblink` pages: 9 EDA and 9 tutorials.
The editing patterns are in [STYLE.md](STYLE.md). Navigation links name the exact
notebook; rendered Colab, GitHub and nbviewer links use the build revision.
Language pairs remain RetailHero, pipeline and SHAP (English/Russian).
RetailHero's repeated method derivations now link to User Guide. Existing section
headings are retained; no new general method chapter was copied into the EDA.

## EDA execution

| Notebook | New question/check | Evidence from this review |
| --- | --- | --- |
| Gym | Baseline age/attendance, missingness, visit quartiles and range by experiment/arm | Full notebook executed: experiments 1 and 2, 196/94 participants, 45 shared |
| Hillstrom | Three-arm visit denominators and baseline means before pooling offers | New diagnostic executed on all 64,000 customers; old modeling sections not rerun |
| Orange | Missing principal components and largest baseline component gaps | Full notebook executed on all 11,896 customers; refined diagnostic rerun |
| Lazada | Feature availability in targeted and randomized splits | Full notebook executed on both released splits; refined diagnostic rerun; all 83 features checked |
| X5 | Unique customer keys before joining and purchase-rate denominators | New diagnostic executed on full clients/campaign tables; purchase-history aggregation and model not rerun |
| Criteo | Assignment shares, website-visit rates and baseline feature gaps | New diagnostic executed on the loader's verified 10% release, 1,397,960 customers; no full-data output saved |
| Lenta | Visit denominators and missing age by group | Static check only; new diagnostic unexecuted |
| MegaFon | Synthetic conversion denominators and largest feature gaps | Static check only; new diagnostic unexecuted |
| Criteo UVET | Missing covariates/outcomes and negative outcomes during each existing part load | Static check only; diagnostic not rerun on validation/test part 5 |

All executed files passed the existing loader checksums. Cached Hillstrom/Gym and
Criteo sample were reused. Orange (16.5 MB), Lazada (101.6 MB) and X5's two small
customer/campaign files (8.8 MB total) came from GitHub releases. No old S3 or
611 MB X5 purchase history was downloaded. No UVET split was downloaded.

Three EDA notebooks were executed end to end; two more new diagnostics ran on
full released tables, and one on a documented sample. This is **not** full runtime
coverage of nine EDA. The saved diagnostic outputs cover five EDA.

Both pipeline tutorials executed on the complete Hillstrom source, using the
women's-email/no-email subset prescribed by the example. The English run printed
`uplift@30%: 0.0657`. The other seven tutorials were checked statically, not rerun.
Execution used a dedicated Python 3.11/IPython environment. Setup cells were
transformed and compiled; runtime checks used dependencies installed in that
isolated environment and skipped notebook installers. They were not run in Colab.
Source loader defaults, seeds, model parameters and holdout fractions were kept.

## HTML accessibility and SEO

Clean `Sphinx -E -a -W` passed. The existing tutorial-link checker passed, as did
`check_notebook_accessibility.py` against baseline HTML built from the base commit.

- 18 validated notebooks, 18 HTML pages, one H1 each and unique titles/descriptions.
- 67 content images have descriptive HTML alt text: 61 saved figures and 6 diagrams.
- The checker requires each saved figure's actual description to occur in HTML;
  a filename fallback does not pass. The existing hook now handles SVG suffixes.
- All 133 baseline section anchors and all 61 saved-figure URLs remain. Downloaded notebooks match source bytes.
- Internal links, image files, canonical URLs and the three reciprocal language
  pairs passed. Generated pages contain no `noindex` meta directive.
- All 225 original saved outputs retain their contents; only descriptive figure
  metadata was added. All 61 original figure payloads are unchanged.

The preview uses the base revision for external source-link checks because these
local commits are unpublished. Its downloadable notebooks contain the local edits.
The site's canonical strategy was not changed. These checks do not promise
indexing or ranking. Image guidance consulted:
https://developers.google.com/search/docs/appearance/google-images/

## External links

For all 18 notebook URLs at the base revision: GitHub returned HTTP 200 (18/18),
Colab returned HTTP 200 (18/18), and nbviewer returned HTTP 503 (18/18) from this
environment. HTTP 200 is not proof that a Colab kernel executed successfully.
The nbviewer paths resolve to existing Git objects, but live preview availability
remains unconfirmed. Live robots.txt could not be read with the browser tool.
The published Lazada page inspected earlier still showed content preceding #278;
that lag was not addressed by making another competing content rewrite.

## Remaining work

Run the three unexecuted EDA diagnostics on their stated real datasets. Run the
full X5 history/model section, full Criteo and the remaining tutorials where data
and dependencies permit. Review the new content in the HTML before publication.
Recheck nbviewer and live robots when the endpoints are accessible. No publication
or external change is authorized by this local review.

## Inventory

Published destinations below identify the established routes; local HTML uses the
same filenames under `/private/tmp/issue158-html/tutorials/`.

| Source | Type / language | `.nblink` / published page |
| --- | --- | --- |
| `EDA_Criteo_UVET_dataset.ipynb` | eda / en | [criteo-uvet-data-analysis.nblink](../docs/tutorials/criteo-uvet-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/criteo-uvet-data-analysis.html) |
| `EDA_Criteo_dataset.ipynb` | eda / en | [criteo-uplift-data-analysis.nblink](../docs/tutorials/criteo-uplift-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/criteo-uplift-data-analysis.html) |
| `EDA_Gym_dataset.ipynb` | eda / en | [gym-incentives-data-analysis.nblink](../docs/tutorials/gym-incentives-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/gym-incentives-data-analysis.html) |
| `EDA_Hillstrom_dataset.ipynb` | eda / en | [hillstrom-email-data-analysis.nblink](../docs/tutorials/hillstrom-email-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/hillstrom-email-data-analysis.html) |
| `EDA_Lazada_dataset.ipynb` | eda / en | [lazada-vouchers-data-analysis.nblink](../docs/tutorials/lazada-vouchers-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/lazada-vouchers-data-analysis.html) |
| `EDA_Lenta_dataset.ipynb` | eda / en | [lenta-uplift-data-analysis.nblink](../docs/tutorials/lenta-uplift-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/lenta-uplift-data-analysis.html) |
| `EDA_Megafon_dataset.ipynb` | eda / en | [megafon-uplift-data-analysis.nblink](../docs/tutorials/megafon-uplift-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/megafon-uplift-data-analysis.html) |
| `EDA_Orange_dataset.ipynb` | eda / en | [orange-churn-data-analysis.nblink](../docs/tutorials/orange-churn-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/orange-churn-data-analysis.html) |
| `EDA_X5_dataset.ipynb` | eda / en | [x5-retailhero-data-analysis.nblink](../docs/tutorials/x5-retailhero-data-analysis.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/x5-retailhero-data-analysis.html) |
| `RetailHero.ipynb` | tutorial / ru | [retailhero-uplift-models-ru.nblink](../docs/tutorials/retailhero-uplift-models-ru.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models-ru.html) |
| `RetailHero_EN.ipynb` | tutorial / en | [retailhero-uplift-models.nblink](../docs/tutorials/retailhero-uplift-models.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models.html) |
| `pipeline_usage_EN.ipynb` | tutorial / en | [scikit-learn-uplift-pipeline.nblink](../docs/tutorials/scikit-learn-uplift-pipeline.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/scikit-learn-uplift-pipeline.html) |
| `pipeline_usage_RU.ipynb` | tutorial / ru | [scikit-learn-uplift-pipeline-ru.nblink](../docs/tutorials/scikit-learn-uplift-pipeline-ru.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/scikit-learn-uplift-pipeline-ru.html) |
| `uplift_metrics_tutorial.ipynb` | tutorial / en | [uplift-metrics.nblink](../docs/tutorials/uplift-metrics.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/uplift-metrics.html) |
| `uplift_metrics_tutorial_advanced.ipynb` | tutorial / en | [compare-uplift-models-with-qini.nblink](../docs/tutorials/compare-uplift-models-with-qini.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/compare-uplift-models-with-qini.html) |
| `uplift_model_selection_tutorial.ipynb` | tutorial / en | [uplift-model-cross-validation.nblink](../docs/tutorials/uplift-model-cross-validation.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-cross-validation.html) |
| `uplift_shap_EN.ipynb` | tutorial / en | [uplift-model-shap-values.nblink](../docs/tutorials/uplift-model-shap-values.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-shap-values.html) |
| `uplift_shap_RU.ipynb` | tutorial / ru | [uplift-model-shap-values-ru.nblink](../docs/tutorials/uplift-model-shap-values-ru.nblink) · [HTML](https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-shap-values-ru.html) |
