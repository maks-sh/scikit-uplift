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

## Version 0.9.0

{#v0-9-0-sklift-models}
### [sklift.models](api/models/index.rst)

* 🔥 Estimate effects on {ref}`spending and other numeric outcomes <hillstrom-spend-models>` with [`XLearner`](api/models/XLearner.rst), [`RLearner`](api/models/RLearner.rst) and [`DRLearner`](api/models/DRLearner.rst) by passing a regressor as `outcome_estimator`. All five meta-learners now support numeric outcomes, including counts and continuous values. [#364](https://github.com/maks-sh/scikit-uplift/pull/364).
* ❗️ Outcome regressors in `XLearner` and `RLearner` now use `predict` even when they also expose `predict_proba`. For binary class probabilities, pass a classifier as `outcome_estimator`. [#364](https://github.com/maks-sh/scikit-uplift/pull/364).
* ❗️ [`ClassTransformation`](api/models/ClassTransformation.rst) and [`ClassTransformationReg`](api/models/ClassTransformationReg.rst) require 1D `y` and `treatment`. Each fit starts fresh, even with `warm_start=True`. Inspect fitted copies via `estimator_` and, where applicable, `propensity_estimator_`. Restoring models saved with 0.8.0 requires cloneable estimators (or objects without a cloning interface that support deepcopy). A restored `ClassTransformation` may fail to predict if its fitted classifier lacks `classes_`. Test both loading and prediction before deployment, even with the same scikit-learn version. [#379](https://github.com/maks-sh/scikit-uplift/pull/379).
* 🔨 Preserve input features and outcomes when nested estimators modify them in place. Validate transformed labels and propensities. Custom classifiers must expose `classes_` in probability column order. Reject masked or misaligned training data and weights. [#370](https://github.com/maks-sh/scikit-uplift/pull/370), [#371](https://github.com/maks-sh/scikit-uplift/pull/371), [#380](https://github.com/maks-sh/scikit-uplift/pull/380), [#394](https://github.com/maks-sh/scikit-uplift/pull/394), [#396](https://github.com/maks-sh/scikit-uplift/pull/396). Reject misaligned pandas outcomes and treatments in the legacy models and class transformation ([#348](https://github.com/maks-sh/scikit-uplift/pull/348) by [@Egbertjing](https://github.com/Egbertjing)).
* 🔨 Preserve small treatment effects in `DRLearner` pseudo-outcomes by forming treatment-control contrasts before applying inverse-propensity corrections, with exact arithmetic fallback for severe cancellation or possible overflow. [#443](https://github.com/maks-sh/scikit-uplift/pull/443).
* 🔨 Avoid intermediate reciprocal overflow when computing transformed outcomes in `ClassTransformationReg`. Validate prediction length, shape, pandas index alignment and finite real values while preserving valid prediction formats and precision. [#445](https://github.com/maks-sh/scikit-uplift/pull/445), [#446](https://github.com/maks-sh/scikit-uplift/pull/446).
* ❗️ Pass `sample_weight` directly to `SLearner.fit` or `TLearner.fit`. Weight aliases in estimator fit parameters now raise `ValueError`. Improve fitted feature metadata and reporting of missing-value support. [#376](https://github.com/maks-sh/scikit-uplift/pull/376), [#381](https://github.com/maks-sh/scikit-uplift/pull/381), [#385](https://github.com/maks-sh/scikit-uplift/pull/385), [#404](https://github.com/maks-sh/scikit-uplift/pull/404).

{#v0-9-0-sklift-metrics}
### [sklift.metrics](api/metrics/index.rst)

* 🔥 Compare uplift rankings for binary and numeric outcomes with [`gain_curve`](api/metrics/gain_curve.rst), [`gain_auc_score`](api/metrics/gain_auc_score.rst) and [`rank_average_treatment_effect`](api/metrics/rank_average_treatment_effect.rst). Estimate cumulative gain per eligible customer, the area above random selection, and QINI or AUTOC with standard errors and paired comparisons of fixed rankings. [#357](https://github.com/maks-sh/scikit-uplift/pull/357), [#365](https://github.com/maks-sh/scikit-uplift/pull/365).
* 💥 Rank treatment and control separately using `strategy="by_group"` in [Qini](api/metrics/qini_auc_score.rst) and [AUUC](api/metrics/uplift_auc_score.rst), including their curves, perfect references, plots and cross-validation scorers. The default `"overall"` retains the pooled ranking. Legends can distinguish perfect Qini curves by `strategy` and `negative_effect`. With separate group rankings, {ref}`normalized AUUC and Qini are equal <auuc-qini-equality>` when `negative_effect=True` and the reference area is nonzero. [#428](https://github.com/maks-sh/scikit-uplift/pull/428), [#432](https://github.com/maks-sh/scikit-uplift/pull/432).
* 💥 Evaluate {ref}`continuous outcomes and counts <continuous-outcome-metrics>` with `uplift_at_k` (also in cross-validation), `average_squared_deviation` and percentile tables and plots. In percentile tables and plots, use `outcome_type="continuous"` for sample standard errors even when a subset contains only zeros and ones. [#355](https://github.com/maks-sh/scikit-uplift/pull/355).
* ❗️ [`weighted_average_uplift`](api/metrics/weighted_average_uplift.rst) and its [`make_uplift_scorer`](api/metrics/make_uplift_scorer.rst) option are deprecated in 0.9.0 and will be removed in 1.0.0. Calls and scorer creation emit a `FutureWarning`. The weighting formula is unchanged. Opposite rankings can receive the same score. See the {ref}`migration guide <migrate-from-weighted-average-uplift>` to choose a metric for your campaign. [#425](https://github.com/maks-sh/scikit-uplift/pull/425).
* 🔨 Improve numerical accuracy and input validation for uplift metrics: avoid integer overflow, preserve distinct large numeric scores and reject misaligned pandas rows. [`max_prof_uplift`](api/metrics/max_prof_uplift.rst) rejects nonbinary outcomes and treatment labels. [#355](https://github.com/maks-sh/scikit-uplift/pull/355), [#375](https://github.com/maks-sh/scikit-uplift/pull/375), [#377](https://github.com/maks-sh/scikit-uplift/pull/377). Report nonbinary labels clearly instead of NumPy shape errors ([#408](https://github.com/maks-sh/scikit-uplift/pull/408) by [@ahad-hossin](https://github.com/ahad-hossin)).
* 🔨 Improve numerical precision in `uplift_at_k`, percentile metrics, `weighted_average_uplift` and `average_squared_deviation`. Binary response rates and uplift estimates now use at least `float64` precision. [#440](https://github.com/maks-sh/scikit-uplift/pull/440).
* 🔨 Recover unambiguous whole-row cutoffs in the original floating-point precision for fractional `uplift_at_k` budgets. [#441](https://github.com/maks-sh/scikit-uplift/pull/441).
* ❗️ Overall Qini and uplift curves and their AUC scores now preserve distinct ranks in mixed integer and floating-point inputs and raise `ValueError` for masked, missing, infinite or nonnumeric scores. Qini, AUUC, Gain and RATE also reject masked scores inside nested lists and tuples. [#438](https://github.com/maks-sh/scikit-uplift/pull/438). Previously accepted invalid scores can raise an error; pass finite, unmasked real numeric scores.
* ❗️ [`max_prof_uplift`](api/metrics/max_prof_uplift.rst) returns `NaN` for profit until the targeted audience includes both treatment and control. Skip these points when choosing a cutoff. If either group is missing from the full sample, the function raises `ValueError`. For example, use `profit.idxmax()` instead of `np.argmax(profit.to_numpy())` when choosing the best defined cutoff. [#439](https://github.com/maks-sh/scikit-uplift/pull/439).
* ❗️ `make_uplift_scorer` requires aligned, unique, non-missing row IDs for treatment and validation outcomes. Give each bootstrap draw its own ID. Scorers and fitted searches now support pickle and joblib when inputs are serializable. [#382](https://github.com/maks-sh/scikit-uplift/pull/382), [#383](https://github.com/maks-sh/scikit-uplift/pull/383).

{#v0-9-0-sklift-datasets}
### [sklift.datasets](api/datasets/index.rst)

* 💥 Add [`fetch_michigan`](api/datasets/fetch_michigan.rst) for the 2006 Michigan voting experiment, with household and geographic block identifiers for grouped evaluation. [#361](https://github.com/maks-sh/scikit-uplift/pull/361).
* 🔨 Report the exact corrupt dataset archive and explain how to replace only that file without clearing the rest of the cache. [#418](https://github.com/maks-sh/scikit-uplift/pull/418) by [@ahad-hossin](https://github.com/ahad-hossin), [#419](https://github.com/maks-sh/scikit-uplift/pull/419).

{#v0-9-0-sklift-viz}
### [sklift.viz](api/viz/index.rst)

* 💥 Compare mean predicted uplift with the estimated effect in each score band for one or more treatments using [`plot_policy_calibration`](api/viz/plot_policy_calibration.rst). [#359](https://github.com/maks-sh/scikit-uplift/pull/359). Thanks to [@andreitsev](https://github.com/andreitsev) for the idea in [#94](https://github.com/maks-sh/scikit-uplift/pull/94).
* 📝 [`plot_uplift_by_percentile`](api/viz/plot_uplift_by_percentile.rst) now shows **Overall uplift**, the full-sample treatment minus control mean, rather than weighted average uplift. The title is independent of rankings and bin settings. [#425](https://github.com/maks-sh/scikit-uplift/pull/425).
* 🔨 Use the same fractional cutoff semantics in `plot_treatment_balance_curve` to recover whole window sizes; raise `ValueError` if a fraction selects fewer than one row. [#442](https://github.com/maks-sh/scikit-uplift/pull/442).
* 🔨 Validate ordered pandas indices in `treatment_balance_curve` and `plot_treatment_balance_curve`. Reject invalid window sizes explicitly and document the supported prediction shapes. [#451](https://github.com/maks-sh/scikit-uplift/pull/451).
* 🔨 Make `plot_uplift_preds` work with finite numeric array-like and single-column predictions, check alignment and prevent broadcasting and unsigned subtraction overflow. Accept shared histogram bin edges, label counts correctly, and use `log1p` with explicit domain checks in log mode. Predictions are converted to `float64` for plotting, so very large integers can lose precision. [#452](https://github.com/maks-sh/scikit-uplift/pull/452).

{#v0-9-0-user-guide}
### [User Guide](user_guide/index.rst)

* 🔥 Rebuild the English and Simplified Chinese User Guide around the Hillstrom randomized email experiment, from defining the causal question and collecting data to training models, evaluating uplift and choosing a treatment policy. New diagrams, step-by-step examples, formulas and runnable Python snippets explain the seven modeling approaches, ranking and calibration metrics, budget allocation and A/B testing. [#431](https://github.com/maks-sh/scikit-uplift/pull/431), [#433](https://github.com/maks-sh/scikit-uplift/pull/433).
* 📝 Expand the [References](user_guide/references.rst) and connect relevant API pages, datasets and worked tutorials to each part of the guide. Refresh [Quick Start](quick_start.rst) and migration examples. [#426](https://github.com/maks-sh/scikit-uplift/pull/426), [#431](https://github.com/maks-sh/scikit-uplift/pull/431), [#433](https://github.com/maks-sh/scikit-uplift/pull/433).
* 📝 Explain how [ranking metrics are related](user_guide/metrics/choosing-an-uplift-metric.rst), with a bilingual diagram and a worked Hillstrom calculation verifying both the normalized by-group AUUC/Qini identity and the gain AUC/RATE QINI identity under matching definitions. [#437](https://github.com/maks-sh/scikit-uplift/pull/437).

{#v0-9-0-tutorials}
### [Tutorials](tutorials.rst)

* 🔥 Follow the [Hillstrom campaign case study](tutorials/hillstrom-campaign.nblink) from a randomized experiment to a 10,000-email decision, including model selection, an independent holdout, monetary outcomes, budgets and the design of a new A/B test. [#429](https://github.com/maks-sh/scikit-uplift/pull/429).
* 💥 [Evaluate models from CausalML and EconML](tutorials/evaluate-causalml-econml.nblink) with scikit-uplift metrics on the same randomized experiment. [#430](https://github.com/maks-sh/scikit-uplift/pull/430).
* 💥 Compare nine uplift model variants in the [X5 RetailHero tutorial](tutorials/retailhero-uplift-models.nblink), available in English, Russian and Simplified Chinese. Includes all five meta-learners, class transformation, transformed outcome and both dependent data representation variants on the same validation split. [#434](https://github.com/maks-sh/scikit-uplift/pull/434).
* 📝 Add an [exploratory analysis of the Michigan household experiment](tutorials/michigan-household-experiment.nblink) and update metric and policy examples for continuous outcomes, calibration and ranking comparisons. [#355](https://github.com/maks-sh/scikit-uplift/pull/355), [#357](https://github.com/maks-sh/scikit-uplift/pull/357), [#359](https://github.com/maks-sh/scikit-uplift/pull/359), [#361](https://github.com/maks-sh/scikit-uplift/pull/361), [#365](https://github.com/maks-sh/scikit-uplift/pull/365).
* 🔨 Improve notebook setup and reproducibility: standardize PyPI upgrades for RetailHero and Hillstrom Campaign, document the required release version, require CatBoost 1.2.10 or later in these tutorials, use Kaleido 1.5.2 or later and Chrome/Chromium for X5 PNG export, and remove the pinned development installation and legacy DRLearner import fallback. [#454](https://github.com/maks-sh/scikit-uplift/pull/454), [#455](https://github.com/maks-sh/scikit-uplift/pull/455), [#456](https://github.com/maks-sh/scikit-uplift/pull/456), [#457](https://github.com/maks-sh/scikit-uplift/pull/457).

{#v0-9-0-miscellaneous}
### Miscellaneous

* ❗️ Require scikit-learn 1.1.3 or later, the first release with Python 3.11 wheels. If pinning scikit-learn 1.1.3, use NumPy 1.x. [#384](https://github.com/maks-sh/scikit-uplift/pull/384).
* 📝 Improve documentation navigation and downloads with separate language and version menus, a shared GitHub and PyPI README, and independently built development documentation. [#354](https://github.com/maks-sh/scikit-uplift/pull/354), [#358](https://github.com/maks-sh/scikit-uplift/pull/358), [#366](https://github.com/maks-sh/scikit-uplift/pull/366), [#374](https://github.com/maks-sh/scikit-uplift/pull/374).
* 📝 Align the README and bilingual [Overview](index.rst), expand the [migration guide](migration.rst) for upgrades from 0.7 to 0.8 and 0.8 to 0.9, link directly to the metric guides, and add four documented community references to the [Hall of Fame](hall_of_fame.rst). [#436](https://github.com/maks-sh/scikit-uplift/pull/436). Document changes to campaign cutoffs, undefined profit, prediction contracts and scoring workflows in the bilingual migration guide. [#448](https://github.com/maks-sh/scikit-uplift/pull/448).
* 📝 Add a complete weighted cross-validation and metadata-routing example, explain how to diagnose parallel scoring errors, and make model and scorer API examples independently runnable with synthetic data. [#450](https://github.com/maks-sh/scikit-uplift/pull/450), [#453](https://github.com/maks-sh/scikit-uplift/pull/453).
* 📝 Expand mathematical regression tests for all five meta-learners and both outcome transformations, and check public calls and fitted estimator compatibility with 0.8.0. [#444](https://github.com/maks-sh/scikit-uplift/pull/444), [#447](https://github.com/maks-sh/scikit-uplift/pull/447), [#449](https://github.com/maks-sh/scikit-uplift/pull/449).
* 📝 Publish a documentation index for agents and both language-specific page sitemaps. [#427](https://github.com/maks-sh/scikit-uplift/pull/427).

## Version 0.8.0

{#v0-8-0-sklift-models}
### [sklift.models](api/models/index.rst)

* 🔥 Add [`SLearner`](api/models/SLearner.rst) and [`TLearner`](api/models/TLearner.rst) for binary and multiple treatments with a shared control, supporting classification, regression and sample weights. The control label defaults to `0`. The T-learner supports separate estimators and fit options for each arm; `ddr_control` and `ddr_treatment` remain binary-only. [#294](https://github.com/maks-sh/scikit-uplift/pull/294), [#320](https://github.com/maks-sh/scikit-uplift/pull/320), [#322](https://github.com/maks-sh/scikit-uplift/pull/322), [#323](https://github.com/maks-sh/scikit-uplift/pull/323), [#327](https://github.com/maks-sh/scikit-uplift/pull/327).
* 🔥 Add three meta-learners for binary outcomes, supporting one or more treatments against a shared control and known or estimated assignment probabilities:
  * [`XLearner`](api/models/XLearner.rst) imputes unobserved outcomes and combines two effect estimates for each treatment-control pair. [#308](https://github.com/maks-sh/scikit-uplift/pull/308).
  * [`RLearner`](api/models/RLearner.rst) learns effects by weighted regression using residualized outcomes and treatment assignments. [#325](https://github.com/maks-sh/scikit-uplift/pull/325).
  * [`DRLearner`](api/models/DRLearner.rst) learns effects from doubly robust pseudo-outcomes constructed with out-of-fold predictions. [#298](https://github.com/maks-sh/scikit-uplift/pull/298).
* ❗️ [`SoloModel`](api/models/SoloModel.rst) and [`TwoModels`](api/models/TwoModels.rst) are deprecated and will be removed in 1.0.0. Their `fit` methods emit a `FutureWarning`. Use `SLearner` and `TLearner` instead; the new learners return predictions with shape `(n_samples, n_active_treatments)`, even for binary treatment. Legacy signatures and one-dimensional predictions remain available until removal; see the [migration guide](migration.rst). [#326](https://github.com/maks-sh/scikit-uplift/pull/326), [#328](https://github.com/maks-sh/scikit-uplift/pull/328).
* 🔨 Fix weighted S- and T-learner fits with scikit-learn metadata routing, fitted-state checks in pipelines ending in `ClassTransformationReg`, and input handling for estimators that modify features in place. Accept assignment probabilities that sum to one within `float32` rounding error. [#332](https://github.com/maks-sh/scikit-uplift/pull/332), [#336](https://github.com/maks-sh/scikit-uplift/pull/336), [#337](https://github.com/maks-sh/scikit-uplift/pull/337).
* 🔨 Reject misaligned pandas row indexes in `SoloModel.fit` and compare numeric IDs, feature names and policy column labels exactly, including regression indexes in [`ClassTransformationReg`](api/models/ClassTransformationReg.rst). [#317](https://github.com/maks-sh/scikit-uplift/pull/317) by [@Egbertjing](https://github.com/Egbertjing), [#340](https://github.com/maks-sh/scikit-uplift/pull/340), [#346](https://github.com/maks-sh/scikit-uplift/pull/346), [#347](https://github.com/maks-sh/scikit-uplift/pull/347).

{#v0-8-0-sklift-metrics}
### [sklift.metrics](api/metrics/index.rst)

* 🔥 Add [`recommend_treatment`](api/metrics/recommend_treatment.rst) to select the eligible treatment with the highest positive uplift (or control), and [`evaluate_policy`](api/metrics/evaluate_policy.rst) to estimate policy value and gain on a holdout sample using IPS or DR estimation, bootstrap confidence intervals and paired comparisons with a fixed reference policy. [#295](https://github.com/maks-sh/scikit-uplift/pull/295), [#297](https://github.com/maks-sh/scikit-uplift/pull/297), [#313](https://github.com/maks-sh/scikit-uplift/pull/313) by [@davidcelekli](https://github.com/davidcelekli).
* 🔥 Add [`treatment_policy_at_budget`](api/metrics/treatment_policy_at_budget.rst) and [`multi_treatment_qini_curve`](api/metrics/multi_treatment_qini_curve.rst) to allocate a shared budget and compare policies at the same expected spend. Both handle ties in marginal returns consistently; Qini requires propensity columns only for actions used. [#296](https://github.com/maks-sh/scikit-uplift/pull/296), [#301](https://github.com/maks-sh/scikit-uplift/pull/301), [#339](https://github.com/maks-sh/scikit-uplift/pull/339).
* 💥 Add [`make_policy_scorer`](api/metrics/make_policy_scorer.rst) for scikit-learn cross-validation and [`policy_calibration_table`](api/metrics/policy_calibration_table.rst) to compare predicted and estimated uplift by treatment and score band. [#297](https://github.com/maks-sh/scikit-uplift/pull/297), [#336](https://github.com/maks-sh/scikit-uplift/pull/336).
* 🔨 Correct the reference area of [`uplift_auc_score`](api/metrics/uplift_auc_score.rst) and the default [perfect Qini curve](api/metrics/perfect_qini_curve.rst) for imbalanced groups and unsigned labels. AUUC and Qini scores can differ from earlier releases; compare models using the same version. [#293](https://github.com/maks-sh/scikit-uplift/pull/293), [#339](https://github.com/maks-sh/scikit-uplift/pull/339), [#345](https://github.com/maks-sh/scikit-uplift/pull/345).
* ❗️ With `negative_effect=False`, the perfect Qini curve and [`qini_auc_score`](api/metrics/qini_auc_score.rst) now raise `ValueError` for negative observed net gain. Qini AUC also rejects a zero theoretical reference area in this mode. The theoretical reference is otherwise unchanged. [#347](https://github.com/maks-sh/scikit-uplift/pull/347).
* 🔨 Binary uplift metrics accept single-column predictions. Correct total-row standard errors in [`uplift_by_percentile`](api/metrics/uplift_by_percentile.rst) using the full sample. [#300](https://github.com/maks-sh/scikit-uplift/pull/300), [#303](https://github.com/maks-sh/scikit-uplift/pull/303) by [@davidcelekli](https://github.com/davidcelekli).

{#v0-8-0-sklift-datasets}
### [sklift.datasets](api/datasets/index.rst)

* 💥 Add [`make_uplift_classification`](api/datasets/make_uplift_classification.rst) to generate synthetic randomized experiments with binary outcomes and known treatment effects, without downloading data. [#291](https://github.com/maks-sh/scikit-uplift/pull/291).

{#v0-8-0-sklift-viz}
### [sklift.viz](api/viz/index.rst)

* 🔥 Add [`plot_multi_treatment_qini`](api/viz/plot_multi_treatment_qini.rst) to compare multiple-treatment policies as campaign spend increases. [#296](https://github.com/maks-sh/scikit-uplift/pull/296).
* 🔨 Fix the weighted average in the title of [`plot_uplift_by_percentile`](api/viz/plot_uplift_by_percentile.rst): each bin is weighted by its treated observations, and the average is undefined if any bin lacks either group. [#346](https://github.com/maks-sh/scikit-uplift/pull/346).

{#v0-8-0-user-guide}
### [User Guide](user_guide/index.rst)

* 🔥 Add a Simplified Chinese User Guide and runnable tutorials with localized navigation, search and notebook downloads. [#288](https://github.com/maks-sh/scikit-uplift/pull/288), [#338](https://github.com/maks-sh/scikit-uplift/pull/338).
* 📝 Rework the [Quick Start](quick_start.rst), README and [model guide](user_guide/models/index.rst) with runnable examples, a map of uplift approaches and explanations of all five named meta-learners and both outcome transformations. [#341](https://github.com/maks-sh/scikit-uplift/pull/341), [#343](https://github.com/maks-sh/scikit-uplift/pull/343).
* 💥 Add an illustrated [Treatment policies](user_guide/policies/index.rst) section on decisions, budget allocation, evaluation, calibration and A/B testing. [#284](https://github.com/maks-sh/scikit-uplift/pull/284), [#295](https://github.com/maks-sh/scikit-uplift/pull/295), [#296](https://github.com/maks-sh/scikit-uplift/pull/296), [#297](https://github.com/maks-sh/scikit-uplift/pull/297), [#311](https://github.com/maks-sh/scikit-uplift/pull/311).
* 📝 Compare treatment assignment, outcomes and data terms across [all nine datasets](user_guide/datasets/index.rst), with links to loaders and worked examples in English and Simplified Chinese. [#266](https://github.com/maks-sh/scikit-uplift/pull/266) by [@NginxL](https://github.com/NginxL), [#289](https://github.com/maks-sh/scikit-uplift/pull/289) by [@lyn1dev](https://github.com/lyn1dev), [#318](https://github.com/maks-sh/scikit-uplift/pull/318), [#342](https://github.com/maks-sh/scikit-uplift/pull/342).

{#v0-8-0-tutorials}
### [Tutorials](tutorials.rst)

* 🔥 Add worked examples of all five named meta-learners and treatment policy evaluation on Hillstrom, plus synthetic data with known treatment effects. [#291](https://github.com/maks-sh/scikit-uplift/pull/291), [#294](https://github.com/maks-sh/scikit-uplift/pull/294), [#298](https://github.com/maks-sh/scikit-uplift/pull/298), [#302](https://github.com/maks-sh/scikit-uplift/pull/302), [#308](https://github.com/maks-sh/scikit-uplift/pull/308), [#325](https://github.com/maks-sh/scikit-uplift/pull/325).
* 📝 Refresh EDA and model tutorials, including the RetailHero split for pandas PyArrow string IDs, while preserving published tutorial URLs and section links. [#287](https://github.com/maks-sh/scikit-uplift/pull/287), [#318](https://github.com/maks-sh/scikit-uplift/pull/318), [#334](https://github.com/maks-sh/scikit-uplift/pull/334), [#341](https://github.com/maks-sh/scikit-uplift/pull/341).

{#v0-8-0-miscellaneous}
### Miscellaneous

* 📝 Improve documentation navigation, versioned archives, offline HTML downloads and release verification. Add contributor and release guides. [#286](https://github.com/maks-sh/scikit-uplift/pull/286), [#292](https://github.com/maks-sh/scikit-uplift/pull/292), [#305](https://github.com/maks-sh/scikit-uplift/pull/305), [#310](https://github.com/maks-sh/scikit-uplift/pull/310), [#312](https://github.com/maks-sh/scikit-uplift/pull/312), [#315](https://github.com/maks-sh/scikit-uplift/pull/315), [#316](https://github.com/maks-sh/scikit-uplift/pull/316), [#319](https://github.com/maks-sh/scikit-uplift/pull/319).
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
