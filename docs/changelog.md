---
myst:
  enable_extensions: [attrs_block]
---

# Release History

## Legend for changelogs

* 🔥 something big that you couldn’t do before.
* 💥 something that you couldn’t do before.
* 📝 a miscellaneous minor improvement.
* 🔨 something that previously didn’t work as documented – or according to reasonable expectations – should now work.
* ❗️ you will need to change your code to have the same effect in the future; or a feature will be removed in the future.

## Version 0.8.0

{#v0-8-0-sklift-models}
### [sklift.models](api/models/index.rst)

* 🔥 Add [`SLearner`](api/models/SLearner.rst) and [`TLearner`](api/models/TLearner.rst) for binary and multiple treatments with a shared control. Both support classification and regression estimators, sample weights, and one uplift column per active treatment. The control defaults to `0`; pass `control` explicitly for other labels. The T-learner supports a separate estimator and fit options for each arm, as well as `ddr_control` and `ddr_treatment` for binary treatment. [#294](https://github.com/maks-sh/scikit-uplift/pull/294), [#320](https://github.com/maks-sh/scikit-uplift/pull/320), [#322](https://github.com/maks-sh/scikit-uplift/pull/322), [#323](https://github.com/maks-sh/scikit-uplift/pull/323), [#327](https://github.com/maks-sh/scikit-uplift/pull/327).
* 🔥 Add [`XLearner`](api/models/XLearner.rst), [`RLearner`](api/models/RLearner.rst) and [`DRLearner`](api/models/DRLearner.rst) to estimate treatment effects relative to a shared control for binary outcomes, using known or estimated assignment probabilities. [#298](https://github.com/maks-sh/scikit-uplift/pull/298), [#308](https://github.com/maks-sh/scikit-uplift/pull/308), [#325](https://github.com/maks-sh/scikit-uplift/pull/325).
* 🔨 Fix weighted `LogisticRegression` fits in `SLearner` and `TLearner` with metadata routing enabled in scikit-learn 1.10. Pipelines ending in [`ClassTransformationReg`](api/models/ClassTransformationReg.rst) now recognize the fitted model at prediction time. [#332](https://github.com/maks-sh/scikit-uplift/pull/332), [#336](https://github.com/maks-sh/scikit-uplift/pull/336).
* 🔨 Isolate shared features in the T-, X-, R- and DR-learners when estimators modify inputs in place. Allow for rounding when checking that assignment probabilities supplied entirely as `float32` sum to one. [#337](https://github.com/maks-sh/scikit-uplift/pull/337).
* ❗️ [`SoloModel`](api/models/SoloModel.rst) and [`TwoModels`](api/models/TwoModels.rst) are deprecated, with removal planned for 1.0.0. Their first call to `fit` emits a `FutureWarning`. Use `SLearner` and `TLearner` for new models; their predictions have shape `(n_samples, n_active_treatments)`, including a single column for binary treatment. Legacy signatures and one-dimensional predictions remain available. [#326](https://github.com/maks-sh/scikit-uplift/pull/326), [#328](https://github.com/maks-sh/scikit-uplift/pull/328).
* 🔨 [`SoloModel.fit`](api/models/SoloModel.rst) raises `ValueError` if the feature DataFrame and treatment Series have different row IDs or row order. Pandas inputs now get exact checks for numeric row IDs, feature names and policy column labels that can otherwise compare equal after rounding. [#317](https://github.com/maks-sh/scikit-uplift/pull/317) by [@Egbertjing](https://github.com/Egbertjing), [#340](https://github.com/maks-sh/scikit-uplift/pull/340), [#346](https://github.com/maks-sh/scikit-uplift/pull/346).

{#v0-8-0-sklift-metrics}
### [sklift.metrics](api/metrics/index.rst)

* 🔥 Add [`recommend_treatment`](api/metrics/recommend_treatment.rst) to choose the eligible treatment with the highest positive uplift, falling back to control, and [`evaluate_policy`](api/metrics/evaluate_policy.rst) to estimate policy value and gain on a randomized holdout using inverse propensity scoring (IPS) or doubly robust (DR) estimation, with optional paired bootstrap confidence intervals. [#295](https://github.com/maks-sh/scikit-uplift/pull/295), [#297](https://github.com/maks-sh/scikit-uplift/pull/297).
* 💥 Compare two fixed targeting policies on the same holdout with `evaluate_policy(reference_policy=...)`, including paired gain and the number of customers for whom the policies disagree. [#313](https://github.com/maks-sh/scikit-uplift/pull/313) by [@davidcelekli](https://github.com/davidcelekli).
* 🔥 Add [`treatment_policy_at_budget`](api/metrics/treatment_policy_at_budget.rst) and [`multi_treatment_qini_curve`](api/metrics/multi_treatment_qini_curve.rst) to allocate a shared budget across treatments and compare policies at the same expected spend. [#296](https://github.com/maks-sh/scikit-uplift/pull/296).
* 💥 Add [`make_policy_scorer`](api/metrics/make_policy_scorer.rst) for scikit-learn cross-validation, including nested `Pipeline` estimators, and [`policy_calibration_table`](api/metrics/policy_calibration_table.rst) to compare predicted and estimated uplift in score bands for each treatment. [#297](https://github.com/maks-sh/scikit-uplift/pull/297), [#336](https://github.com/maks-sh/scikit-uplift/pull/336).
* 🔨 Fix the reference area of [`uplift_auc_score`](api/metrics/uplift_auc_score.rst), including cases where normalized AUUC exceeded 1. Results may differ from previous releases; compare models using the same version. [#293](https://github.com/maks-sh/scikit-uplift/pull/293).
* 🔨 Correct the default ranking in the [perfect Qini curve](api/metrics/perfect_qini_curve.rst) for imbalanced groups. A larger reference area can change [`qini_auc_score`](api/metrics/qini_auc_score.rst) for the same predictions. The theoretical reference for `negative_effect=False` is unchanged. [#345](https://github.com/maks-sh/scikit-uplift/pull/345).
* 🔨 Binary uplift metrics accept a single prediction column as well as a one-dimensional vector. Multi-treatment Qini no longer requires propensity columns for unused actions. [#300](https://github.com/maks-sh/scikit-uplift/pull/300), [#301](https://github.com/maks-sh/scikit-uplift/pull/301).
* 🔨 Rank control responders correctly in the perfect Qini curve and Qini AUC for unsigned binary labels. Budget allocation and multi-treatment Qini now handle ties in marginal returns consistently. [#339](https://github.com/maks-sh/scikit-uplift/pull/339).
* 🔨 Fix the standard errors in the total row of [`uplift_by_percentile`](api/metrics/uplift_by_percentile.rst). The total now uses the full sample rather than summing the errors of individual bins. [#303](https://github.com/maks-sh/scikit-uplift/pull/303) by [@davidcelekli](https://github.com/davidcelekli).

{#v0-8-0-sklift-datasets}
### [sklift.datasets](api/datasets/index.rst)

* 💥 Add [`make_uplift_classification`](api/datasets/make_uplift_classification.rst) to generate synthetic randomized experiments with binary outcomes and known treatment effects, without downloading data. [#291](https://github.com/maks-sh/scikit-uplift/pull/291).

{#v0-8-0-sklift-viz}
### [sklift.viz](api/viz/index.rst)

* 🔥 Add [`plot_multi_treatment_qini`](api/viz/plot_multi_treatment_qini.rst) to visualize the estimated gain of multiple-treatment targeting policies as campaign spend increases. [#296](https://github.com/maks-sh/scikit-uplift/pull/296).
* 🔨 Fix the weighted average in the title of [`plot_uplift_by_percentile`](api/viz/plot_uplift_by_percentile.rst). Each bin’s uplift is weighted by its number of treated observations. The average is undefined if any bin lacks either group. [#346](https://github.com/maks-sh/scikit-uplift/pull/346).

{#v0-8-0-user-guide}
### [User Guide](user_guide/index.rst)

* 🔥 Add a Simplified Chinese User Guide and runnable tutorials with localized navigation and notebook downloads. Chinese search now recognizes compound terms for uplift metrics, treatment policies, campaign budgets and multiple treatments. [#288](https://github.com/maks-sh/scikit-uplift/pull/288), [#338](https://github.com/maks-sh/scikit-uplift/pull/338).
* 📝 Make the [Quick Start](quick_start.rst) and README examples runnable from data generation through evaluation and plotting. Rework the English and Simplified Chinese [model guide](user_guide/models/index.rst) to compare all five meta-learners and both outcome transformations with worked examples. Move the S- and T-learner migration guide under the API reference. [#341](https://github.com/maks-sh/scikit-uplift/pull/341), [#343](https://github.com/maks-sh/scikit-uplift/pull/343).
* 💥 Add an illustrated [Treatment policies](user_guide/policies/index.rst) section covering treatment selection, policy evaluation, budget allocation, cross-validation, calibration and confidence intervals. Expand the guides on collecting randomized training data and [A/B testing targeting models](user_guide/policies/ab_test.rst). [#295](https://github.com/maks-sh/scikit-uplift/pull/295), [#296](https://github.com/maks-sh/scikit-uplift/pull/296), [#297](https://github.com/maks-sh/scikit-uplift/pull/297), [#311](https://github.com/maks-sh/scikit-uplift/pull/311).
* 📝 Add a visual calibration example comparing predicted uplift with IPS estimates in shared score bands. [#284](https://github.com/maks-sh/scikit-uplift/pull/284).
* 📝 Compare treatment assignment and outcomes across [all nine datasets](user_guide/datasets/index.rst) in one table, with a full Simplified Chinese translation and links to each dataset’s loader and worked example. [#266](https://github.com/maks-sh/scikit-uplift/pull/266) by [@NginxL](https://github.com/NginxL), [#289](https://github.com/maks-sh/scikit-uplift/pull/289) by [@lyn1dev](https://github.com/lyn1dev), [#318](https://github.com/maks-sh/scikit-uplift/pull/318), [#342](https://github.com/maks-sh/scikit-uplift/pull/342).

{#v0-8-0-tutorials}
### [Tutorials](tutorials.rst)

* 🔥 Add worked examples of the five meta-learners and treatment policy evaluation on Hillstrom, including budget allocation, paired comparisons with fixed campaigns and model selection, plus a synthetic example with known treatment effects. [#291](https://github.com/maks-sh/scikit-uplift/pull/291), [#294](https://github.com/maks-sh/scikit-uplift/pull/294), [#298](https://github.com/maks-sh/scikit-uplift/pull/298), [#302](https://github.com/maks-sh/scikit-uplift/pull/302), [#308](https://github.com/maks-sh/scikit-uplift/pull/308), [#325](https://github.com/maks-sh/scikit-uplift/pull/325).
* 📝 Standardize the EDA and model tutorials, refresh saved results and clarify how to interpret observed differences in visit rates. Preserve published tutorial URLs and section links. [#287](https://github.com/maks-sh/scikit-uplift/pull/287), [#318](https://github.com/maks-sh/scikit-uplift/pull/318), [#341](https://github.com/maks-sh/scikit-uplift/pull/341).
* 🔨 Fix the training and validation split in the English, Russian and Simplified Chinese RetailHero notebooks when pandas stores customer IDs as PyArrow strings. [#334](https://github.com/maks-sh/scikit-uplift/pull/334).

{#v0-8-0-miscellaneous}
### Miscellaneous

* 📝 Improve documentation navigation, archived builds, offline HTML downloads and canonical links. Keep historical release pages available and mark standalone 404 pages `noindex`. [#292](https://github.com/maks-sh/scikit-uplift/pull/292), [#305](https://github.com/maks-sh/scikit-uplift/pull/305), [#310](https://github.com/maks-sh/scikit-uplift/pull/310), [#312](https://github.com/maks-sh/scikit-uplift/pull/312), [#338](https://github.com/maks-sh/scikit-uplift/pull/338).
* 📝 Add contributor and release guides, check documentation links in CI, and verify the published documentation after releases and weekly. [#286](https://github.com/maks-sh/scikit-uplift/pull/286), [#315](https://github.com/maks-sh/scikit-uplift/pull/315), [#316](https://github.com/maks-sh/scikit-uplift/pull/316), [#319](https://github.com/maks-sh/scikit-uplift/pull/319).
* 📝 Test the built wheel with the latest compatible version of scikit-learn on Python 3.12 before publication, covering all five learners and policy scoring. Test invalid curve and AUC inputs directly so model deprecation warnings cannot mask validation failures. [#335](https://github.com/maks-sh/scikit-uplift/pull/335), [#340](https://github.com/maks-sh/scikit-uplift/pull/340).
* 📝 Add 24 research, teaching and software references to the [Hall of Fame](hall_of_fame.rst) in English and Simplified Chinese. [#333](https://github.com/maks-sh/scikit-uplift/pull/333).

## Version 0.7.1

### [sklift.metrics](api/metrics/index.rst)

* 🔨 Restore uplift and Qini metric imports and curve calculations with scikit-learn 1.10. [#275](https://github.com/maks-sh/scikit-uplift/pull/275).

### [User Guide](user_guide/index.rst)

* 📝 Add an illustrated guide to uplift@k, uplift by percentile, normalized AUUC, the Qini coefficient and weighted average uplift, with formulas, treatment/control requirements and links to the API. [#277](https://github.com/maks-sh/scikit-uplift/pull/277).

### [Tutorials](tutorials.rst)

* 💥 Add English and Russian SHAP tutorials for four uplift models, covering individual predictions, feature importance and treatment-minus-control contributions for `TwoModels`. [#279](https://github.com/maks-sh/scikit-uplift/pull/279).
* 🔨 Add missing notebook setup cells and dependencies, use `%pip` for installation, and align the Lazada, Orange Belgium, Gym and Criteo UVET EDA tutorials with the existing examples while preserving published tutorial URLs and section links. [#278](https://github.com/maks-sh/scikit-uplift/pull/278).

### Miscellaneous

* 📝 Expand the [Hall of Fame](hall_of_fame.rst) with research, courses, talks and tools that use or cite scikit-uplift. [#270](https://github.com/maks-sh/scikit-uplift/pull/270), [#274](https://github.com/maks-sh/scikit-uplift/pull/274).
* 📝 Add separate citations for the library and User Guide, with BibTeX entries on the documentation home page and in the README. [#272](https://github.com/maks-sh/scikit-uplift/pull/272), [#277](https://github.com/maks-sh/scikit-uplift/pull/277).
* 📝 Improve documentation navigation and example links, including the Overview home link, and make release-history formatting consistent. [#271](https://github.com/maks-sh/scikit-uplift/pull/271), [#277](https://github.com/maks-sh/scikit-uplift/pull/277).
* 📝 Check the latest stable PyPI wheel weekly on Python 3.11–3.15, verifying dependencies and running the full test suite shipped in the wheel in clean environments. [#276](https://github.com/maks-sh/scikit-uplift/pull/276).
* 🔨 Restore PR coverage summaries with test counts, tested revisions and links to CI reports. [#281](https://github.com/maks-sh/scikit-uplift/pull/281).

## Version 0.7.0

### [sklift.datasets](api/datasets/index.rst)

* 💥 Add [`fetch_lazada`](api/datasets/fetch_lazada.rst) for the Lazada voucher experiment, with production-targeted training and randomized test splits. [#259](https://github.com/maks-sh/scikit-uplift/pull/259).
* 💥 Add [`fetch_orange`](api/datasets/fetch_orange.rst) for the Orange Belgium retention-call experiment, with churn as the outcome. [#259](https://github.com/maks-sh/scikit-uplift/pull/259).
* 💥 Add [`fetch_gym`](api/datasets/fetch_gym.rst) for two gym attendance experiments (`experiment=1` or `experiment=2`), preserving treatment arms and visit counts. [#259](https://github.com/maks-sh/scikit-uplift/pull/259).
* 💥 Add [`fetch_criteo_uvet`](api/datasets/fetch_criteo_uvet.rst) for Criteo's bid-multiplier experiment, with train, validation and test splits, value and/or spend outcomes, and a `part` option for individual files. It preserves bid multipliers and continuous outcomes; follow the dataset protocol when comparing policies. [#259](https://github.com/maks-sh/scikit-uplift/pull/259).
* 🔨 Download datasets to temporary files to avoid incomplete cache entries. The four new loaders use versioned [scikit-uplift-data](https://github.com/maks-sh/scikit-uplift-data/releases) assets and verify SHA-256 checksums for downloaded and cached files. [#259](https://github.com/maks-sh/scikit-uplift/pull/259).

### [sklift.metrics](api/metrics/index.rst)

* ❗️ [`weighted_average_uplift`](api/metrics/weighted_average_uplift.rst) raises `ValueError` if any bin lacks treatment or control observations, for both `strategy="overall"` and `strategy="by_group"`. Use fewer bins so every bin contains both groups. [#242](https://github.com/maks-sh/scikit-uplift/pull/242).
* 🔨 [`max_prof_uplift`](api/metrics/max_prof_uplift.rst) raises `ValueError` if `pos_outcome` is not `0` or `1`. [#247](https://github.com/maks-sh/scikit-uplift/pull/247).

### [sklift.viz](api/viz/index.rst)

* 🔨 [`plot_uplift_curve`](api/viz/plot_uplift_curve.rst) and [`plot_qini_curve`](api/viz/plot_qini_curve.rst) keep every model curve on shared axes, draw identical random and perfect references only once, and retain distinct references. They respect `random` and `perfect` when adding models. [#247](https://github.com/maks-sh/scikit-uplift/pull/247).

### [User Guide](user_guide/index.rst)

* 📝 Add a [guide to all nine datasets](user_guide/datasets/index.rst) covering experiment design, treatment, outcome, size and reuse terms, with links to loaders and examples and guidance on binary uplift ranking and Qini evaluation. [#263](https://github.com/maks-sh/scikit-uplift/pull/263).
* 📝 Explain uplift metrics with a fixed campaign budget, expand the S-learner, T-learner, response-model and look-alike guides, and clarify how transformed outcomes relate to conditional average treatment effects. [#244](https://github.com/maks-sh/scikit-uplift/pull/244), [#255](https://github.com/maks-sh/scikit-uplift/pull/255), [#256](https://github.com/maks-sh/scikit-uplift/pull/256), [#264](https://github.com/maks-sh/scikit-uplift/pull/264).

### [Tutorials](tutorials.rst)

* 💥 Render 16 Jupyter tutorials with saved results, notebook downloads and Colab links at the documentation build's revision. [#243](https://github.com/maks-sh/scikit-uplift/pull/243).
* 💥 Add exploratory notebooks for Lazada, Orange Belgium, Gym and Criteo UVET, covering treatment assignment, outcomes and evaluation. [#261](https://github.com/maks-sh/scikit-uplift/pull/261).
* 📝 Expand the RetailHero campaign introduction and update the worked model comparison. [#258](https://github.com/maks-sh/scikit-uplift/pull/258).

### Miscellaneous

* 📝 Refresh the documentation home page and README, add a copyable install command, open external docs links in a new tab, fix nested 404 navigation and shrink two User Guide illustrations. [#245](https://github.com/maks-sh/scikit-uplift/pull/245), [#254](https://github.com/maks-sh/scikit-uplift/pull/254), [#260](https://github.com/maks-sh/scikit-uplift/pull/260), [#265](https://github.com/maks-sh/scikit-uplift/pull/265), [#267](https://github.com/maks-sh/scikit-uplift/pull/267).

## Version 0.6.0

### [sklift.datasets](api/datasets/index.rst)

* 🔨 Download the Hillstrom, Lenta, MegaFon, Criteo and X5 RetailHero datasets from GitHub Releases. Both the full and 10% Criteo datasets are available. [`fetch_x5`](api/datasets/fetch_x5.rst) also accepts the original cached archives for offline reuse. [#235](https://github.com/maks-sh/scikit-uplift/pull/235).

### [sklift.models](api/models/index.rst)

* 🔨 [`ClassTransformationReg.fit`](api/models/ClassTransformationReg.rst) accepts lists and tuples for the target and treatment labels. [#227](https://github.com/maks-sh/scikit-uplift/pull/227) by [@ktz03](https://github.com/ktz03).
* ❗️ [`ClassTransformationReg.fit`](api/models/ClassTransformationReg.rst) raises `ValueError` when pandas inputs have different row labels or a different row order. Align their indexes before fitting. Lists and NumPy arrays are matched by position. [#241](https://github.com/maks-sh/scikit-uplift/pull/241).
* 🔨 [`SoloModel`](api/models/SoloModel.rst) and the dependent variants of [`TwoModels`](api/models/TwoModels.rst) handle pandas DataFrames with integer column names when they add a feature. [#230](https://github.com/maks-sh/scikit-uplift/pull/230).
* 🔨 Scikit-learn pipelines recognize a fitted [`ClassTransformation`](api/models/ClassTransformation.rst) model. [#232](https://github.com/maks-sh/scikit-uplift/pull/232).
* 🔨 Fix wildcard imports from `sklift.models`. [#211](https://github.com/maks-sh/scikit-uplift/pull/211) by [@MikeMACintosh](https://github.com/MikeMACintosh).

### [sklift.metrics](api/metrics/index.rst)

* 🔨 With `strategy="overall"`, [`uplift_at_k`](api/metrics/uplift_at_k.rst) raises `ValueError` when the top-k sample contains only one group. Use a larger `k` or choose `strategy="by_group"`. [#226](https://github.com/maks-sh/scikit-uplift/pull/226) by [@RiukaRin](https://github.com/RiukaRin).
* 🔨 With `strategy="by_group"`, the error for an oversized `k` in [`uplift_at_k`](api/metrics/uplift_at_k.rst) reports the correct treatment group size. [#228](https://github.com/maks-sh/scikit-uplift/pull/228) by [@Ellie-q](https://github.com/Ellie-q).
* 🔨 [`uplift_by_percentile(..., total=True)`](api/metrics/uplift_by_percentile.rst) returns scalar values in the total row. [#232](https://github.com/maks-sh/scikit-uplift/pull/232).

### [sklift.viz](api/viz/index.rst)

* 🔨 Allow importing `sklift.viz` and using its plotting functions with scikit-learn versions that removed the private Matplotlib helper. [#214](https://github.com/maks-sh/scikit-uplift/pull/214) by [@RozeQz](https://github.com/RozeQz).

### [Tutorials](tutorials.rst)

* 📝 Update the example notebooks for newer dependencies. In the advanced metrics tutorial, the two models share one random line and one perfect curve on the Qini plot. [#236](https://github.com/maks-sh/scikit-uplift/pull/236).

### Miscellaneous

* ❗️ Require **Python 3.11 or newer**. If your project still uses an older Python version, keep scikit-uplift pinned to `0.5.1` until you upgrade Python. [#234](https://github.com/maks-sh/scikit-uplift/pull/234).
* 📝 Declare the MIT license in the package metadata. [#206](https://github.com/maks-sh/scikit-uplift/pull/206) by [@WilliamRoyNelson](https://github.com/WilliamRoyNelson).

## Version 0.5.1

### [sklift.models](https://www.uplift-modeling.com/en/v0.5.1/api/models/index.html)

* 📝 Add docs page for [ClassTransformationReg](https://www.uplift-modeling.com/en/v0.5.1/api/models/ClassTransformationReg.html) model. 

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.5.1/api/datasets/index.html)

* 🔨 Fix bug in [fetch_x5](https://www.uplift-modeling.com/en/v0.5.1/api/datasets/fetch_x5.html) func.

### [User Guide](https://www.uplift-modeling.com/en/v0.5.1/user_guide/index.html)

* 📝 Add page for [Transformed Outcome](https://www.uplift-modeling.com/en/v0.5.1/user_guide/models/transformed_outcome.html) approach. 


## Version 0.5.0

### [sklift.models](https://www.uplift-modeling.com/en/v0.5.0/api/models/index.html)

* 🔥 Add ClassTransformationReg model by [@mcullan](https://github.com/mcullan) and [@ElisovaIra](https://github.com/ElisovaIra).
* 🔨 Add the ability to process a series with different indexes in the [TwoModels](https://www.uplift-modeling.com/en/v0.5.0/api/models/TwoModels.html) by [@flashlight101](https://github.com/flashlight101).

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.5.0/api/metrics/index.html)

* 🔥 Add new metric [Maximum profit uplift measure](https://www.uplift-modeling.com/en/v0.5.0/api/metrics/max_prof_uplift.html) by [@rooti123](https://github.com/rooti123).

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.5.0/api/datasets/index.html)

* 💥 Add checker based on hash for all datasets by [@flashlight101](https://github.com/flashlight101)
* 📝 Add [scheme](https://www.uplift-modeling.com/en/v0.5.0/api/datasets/fetch_x5.html) of x5 dataframes.

### Miscellaneous
* 📝 Improve Chinese tags by [@00helloworld](https://github.com/00helloworld)

## Version 0.4.1

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.4.1/api/datasets/index.html)

* 🔨 Fix bug in dataset links.
* 📝 Add about a company section

## Version 0.4.0

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.4.0/api/metrics/index.html)

* 🔥 Add [make_uplift_scorer](https://www.uplift-modeling.com/en/v0.4.0/api/metrics/make_uplift_scorer.html) function for interacting with the module ``sklearn.model_selection``  by [@wrapper228](https://github.com/wrapper228).
* 🔥 Add new metric [average_squared_deviation](https://www.uplift-modeling.com/en/v0.4.0/api/metrics/average_squared_deviation.html) function by [@Mogby](https://github.com/Mogby).

### [sklift.viz](https://www.uplift-modeling.com/en/v0.4.0/api/viz/index.html)

* 🔥 Added the ability to draw multiple plot on the same graph of [plot_uplift_curve](https://www.uplift-modeling.com/en/v0.4.0/api/viz/plot_uplift_curve.html) function and [plot_qini_curve](https://www.uplift-modeling.com/en/v0.4.0/api/viz/plot_qini_curve.html) function by [@flashlight101](https://github.com/flashlight101).

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.4.0/api/datasets/index.html)

* 💥 Add new dataset [fetch_megafon](https://www.uplift-modeling.com/en/v0.4.0/api/datasets/fetch_megafon.html) function by [@ezhdi](https://github.com/ezhdi).
* 📝 Improve documentation of [sklift.datasets](https://www.uplift-modeling.com/en/v0.4.0/api/datasets/index.html) by [@flashlight101](https://github.com/flashlight101) and [@ezhdi](https://github.com/ezhdi).


### Miscellaneous

* 💥 Add new tutorial [Example of usage model from sklift.models in sklearn.model_selection](https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/uplift_model_selection_tutorial.ipynb) by [@wrapper228](https://github.com/wrapper228).
* 💥 Increased test coverage from 30% to 82% by [@flashlight101](https://github.com/flashlight101) and [@Ksyula](https://github.com/Ksyula)
* 📝 Add EDA of available datasets on [Tutorials](https://www.uplift-modeling.com/en/v0.4.0/tutorials.html) page by [@lyutov89](https://github.com/lyutov89), [@ezhdi](https://github.com/ezhdi), [@patpanda94](https://github.com/patpanda94) and [@Ksyula](https://github.com/Ksyula).
* 📝 Imporve ["RetailHero tutorial"](https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero_EN.ipynb) by [@Ksyula](https://github.com/Ksyula).

## Version 0.3.2

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.3.2/api/datasets/index.html)

* 🔨 Fix bug in [fetch_x5](https://www.uplift-modeling.com/en/v0.3.2/api/datasets/fetch_x5.html) function by [@Muhamob](https://github.com/Muhamob).

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.3.2/api/metrics/index.html)

* 📝 Fix docstring in [uplift_by_percentile](https://www.uplift-modeling.com/en/v0.3.2/api/metrics/uplift_by_percentile.html) function by [@ElisovaIra](https://github.com/ElisovaIra).

### [sklift.viz](https://www.uplift-modeling.com/en/v0.3.2/api/viz/index.html)

* 🔨 Fix bug in [plot_uplift_preds](https://www.uplift-modeling.com/en/v0.3.2/api/viz/plot_uplift_preds.html) function by [@bwbelljr](https://github.com/bwbelljr).

### Miscellaneous

* 📝 Change some images in ["RetailHero tutorial"](https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero_EN.ipynb).

## Version 0.3.1

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.3.1/api/datasets/index.html)

* 🔨 Fix bugs in [sklift.datasets](https://www.uplift-modeling.com/en/v0.3.1/api/datasets/index.html) 

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.3.1/api/metrics/index.html)

* 📝 Imporve [uplift_by_percentile](https://www.uplift-modeling.com/en/v0.3.1/api/metrics/uplift_by_percentile.html) function by [@ElisovaIra](https://github.com/ElisovaIra).

### Miscellaneous

* 💥 Add tutorial ["Uplift modeling metrics"](https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/uplift_metrics_tutorial.ipynb) by [@ElisovaIra](https://github.com/ElisovaIra).

## Version 0.3.0

### [sklift.datasets](https://www.uplift-modeling.com/en/v0.3.0/api/datasets/index.html)

* 🔥 Add [sklift.datasets](https://www.uplift-modeling.com/en/v0.3.0/api/datasets/index.html)  by [@ElisovaIra](https://github.com/ElisovaIra), [@RobbStarkk](https://github.com/RobbStarkk), [@acssar](https://github.com/acssar), [@tankudo](https://github.com/tankudo), [@flashlight101](https://github.com/flashlight101), [@semenova-pd](https://github.com/semenova-pd), [@timfex](https://github.com/timfex)

### [sklift.models](https://www.uplift-modeling.com/en/v0.3.0/api/models/index.html)

* 📝 Add different checkers by [@ElisovaIra](https://github.com/ElisovaIra)

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.3.0/api/metrics/index.html)

* 📝 Add different checkers by [@ElisovaIra](https://github.com/ElisovaIra)

### [sklift.viz](https://www.uplift-modeling.com/en/v0.3.0/api/viz/index.html)

* 📝 Fix conflicting and duplicating default values by [@denniskorablev](https://github.com/denniskorablev)

### [User Guide](https://www.uplift-modeling.com/en/v0.3.0/user_guide/index.html)

* 📝 Fix typos

## Version 0.2.0

### [User Guide](https://www.uplift-modeling.com/en/v0.2.0/user_guide/index.html)

* 🔥 Add [User Guide](https://www.uplift-modeling.com/en/v0.2.0/user_guide/index.html)

### [sklift.models](https://www.uplift-modeling.com/en/v0.2.0/api/models/index.html)

* 💥 Add `treatment interaction` method to [SoloModel](https://www.uplift-modeling.com/en/v0.2.0/api/models/SoloModel.html) approach by [@AdiVarma27](https://github.com/AdiVarma27).

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/index.html)

* 💥 Add [uplift_by_percentile](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/uplift_by_percentile.html) function by [@ElisovaIra](https://github.com/ElisovaIra).
* 💥 Add [weighted_average_uplift](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/weighted_average_uplift.html) function by [@ElisovaIra](https://github.com/ElisovaIra).
* 💥 Add [perfect_uplift_curve](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/perfect_uplift_curve.html) function.
* 💥 Add [perfect_qini_curve](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/perfect_qini_curve.html) function.
* 🔨 Add normalization in [uplift_auc_score](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/uplift_auc_score.html) and [qini_auc_score](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/qini_auc_score.html) functions.
* ❗ Remove metrics `auuc` and `auqc`. In exchange for them use respectively [uplift_auc_score](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/uplift_auc_score.html) and [qini_auc_score](https://www.uplift-modeling.com/en/v0.2.0/api/metrics/qini_auc_score.html)

### [sklift.viz](https://www.uplift-modeling.com/en/v0.2.0/api/viz/index.html)

* 💥 Add [plot_uplift_curve](https://www.uplift-modeling.com/en/v0.2.0/api/viz/plot_uplift_curve.html) function.
* 💥 Add [plot_qini_curve](https://www.uplift-modeling.com/en/v0.2.0/api/viz/plot_qini_curve.html) function.
* ❗ Remove `plot_uplift_qini_curves`.

### Miscellaneous

* 💥 Add contributors in main Readme and in main page of docs.
* 💥 Add [contributing guide](https://www.uplift-modeling.com/en/v0.2.0/contributing.html).
* 💥 Add [code of conduct](https://github.com/maks-sh/scikit-uplift/blob/master/.github/CODE_OF_CONDUCT.md).
* 📝 Reformat [Tutorials](https://www.uplift-modeling.com/en/v0.2.0/tutorials.html) page.
* 📝 Add github buttons in docs.
* 📝 Add logo compatibility with pypi.

## Version 0.1.2

### [sklift.models](https://www.uplift-modeling.com/en/v0.1.2/api/models.html)

* 🔨 Fix bugs in [TwoModels](https://www.uplift-modeling.com/en/v0.1.2/api/models.html#sklift.models.models.TwoModels) for regression problem.
* 📝 Minor code refactoring.

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.1.2/api/metrics.html)

* 📝 Minor code refactoring.

### [sklift.viz](https://www.uplift-modeling.com/en/v0.1.2/api/viz.html)

* 💥 Add bar plot in [plot_uplift_by_percentile](https://www.uplift-modeling.com/en/v0.1.2/api/viz.html#sklift.viz.base.plot_uplift_by_percentile) by [@ElisovaIra](https://github.com/ElisovaIra).
* 🔨 Fix bug in [plot_uplift_by_percentile](https://www.uplift-modeling.com/en/v0.1.2/api/viz.html#sklift.viz.base.plot_uplift_by_percentile).
* 📝 Minor code refactoring.

## Version 0.1.1

### [sklift.viz](https://www.uplift-modeling.com/en/v0.1.1/api/viz.html)

* 💥 Add [plot_uplift_by_percentile](https://www.uplift-modeling.com/en/v0.1.1/api/viz.html#sklift.viz.base.plot_uplift_by_percentile) by [@ElisovaIra](https://github.com/ElisovaIra).
* 🔨 Fix bug with import [plot_treatment_balance_curve](https://www.uplift-modeling.com/en/v0.1.1/api/viz.html#sklift.viz.base.plot_treatment_balance_curve).

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.1.1/api/metrics.html)

* 💥 Add [response_rate_by_percentile](https://www.uplift-modeling.com/en/v0.1.1/api/metrics.html#sklift.metrics.metrics.response_rate_by_percentile) by [@ElisovaIra](https://github.com/ElisovaIra).
* 🔨 Fix bug with import [uplift_auc_score](https://www.uplift-modeling.com/en/v0.1.1/api/metrics.html#sklift.metrics.metrics.uplift_auc_score) and [qini_auc_score](https://www.uplift-modeling.com/en/v0.1.1/api/metrics.html#sklift.metrics.metrics.qini_auc_score).
* 📝 Fix typos in docstrings.

### Miscellaneous

* 💥 Add tutorial ["Example of usage model from sklift.models in sklearn.pipeline"](https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/pipeline_usage_EN.ipynb).
* 📝 Add link to Release History in main Readme.md.

## Version 0.1.0

### [sklift.models](https://www.uplift-modeling.com/en/v0.1.0/api/models.html)

* 📝 Fix typo in [TwoModels](https://www.uplift-modeling.com/en/v0.1.0/api/models.html#sklift.models.models.TwoModels) docstring by [@spiaz](https://github.com/spiaz).
* 📝 Improve docstrings and add references to all approaches.

### [sklift.metrics](https://www.uplift-modeling.com/en/v0.1.0/api/metrics.html)

* 💥 Add [treatment_balance_curve](https://www.uplift-modeling.com/en/v0.1.0/api/metrics.html#sklift.metrics.metrics.treatment_balance_curve) by [@spiaz](https://github.com/spiaz).
* ❗️ The metrics `auuc` and `auqc` are now respectively renamed to [uplift_auc_score](https://www.uplift-modeling.com/en/v0.1.0/api/metrics.html#sklift.metrics.metrics.uplift_auc_score) and [qini_auc_score](https://www.uplift-modeling.com/en/v0.1.0/api/metrics.html#sklift.metrics.metrics.qini_auc_score). So, `auuc` and `auqc` will be removed in 0.2.0.
* ❗️ Add a new parameter `startegy` in [uplift_at_k](https://www.uplift-modeling.com/en/v0.1.0/api/metrics.html#sklift.metrics.metrics.uplift_at_k).

### [sklift.viz](https://www.uplift-modeling.com/en/v0.1.0/api/viz.html)

* 💥 Add [plot_treatment_balance_curve](https://www.uplift-modeling.com/en/v0.1.0/api/viz.html#sklift.viz.base.plot_treatment_balance_curve) by [@spiaz](https://github.com/spiaz).
* 📝 fix typo in [plot_uplift_qini_curves](https://www.uplift-modeling.com/en/v0.1.0/api/viz.html#sklift.viz.base.plot_uplift_qini_curves) by [@spiaz](https://github.com/spiaz).

### Miscellaneous

* ❗️ Remove sklift.preprocess submodule.
* 💥 Add compatibility of tutorials with colab and add colab buttons by [@ElMaxuno](https://github.com/ElMaxuno).
* 💥 Add Changelog.
* 📝 Change the documentation structure. Add next pages: [Tutorials](https://www.uplift-modeling.com/en/v0.1.0/tutorials.html), [Release History](https://www.uplift-modeling.com/en/v0.1.0/changelog.html) and [Hall of fame](https://www.uplift-modeling.com/en/v0.1.0/hall_of_fame.html).
