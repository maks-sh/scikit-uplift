# Library code and tests

The distribution is `scikit-uplift`. Users import estimators from `sklift.models`, metrics from
`sklift.metrics`, plots from `sklift.viz` and loaders from `sklift.datasets`. Export a new public
symbol through the subpackage's `__init__.py` and `__all__`. Document parameters, return values
and relevant exceptions in a Google-style docstring.

## Choose the relevant tests

Check public imports, signatures, defaults, fitted attributes and deprecation warnings.
Exercise prediction shapes through each public estimator. `SLearner` and `TLearner` return
one uplift column per active treatment in `treatment_labels_` order, including shape
`(n_samples, 1)` for one active treatment. Legacy `SoloModel` and `TwoModels` return
`(n_samples,)`. See the [multi-treatment tests](tests/test_multi_treatment_models.py)
and [legacy tests](tests/test_models.py).

- For estimators, exercise the public `fit` and `predict` path, including treatment assignment.
  Check that `clone` preserves constructor settings and that the model works as the final
  step in a preprocessing [Pipeline](../notebooks/pipeline_usage_EN.ipynb). Pass treatment
  to the model step during fitting and predict uplift on held-out rows.
  For a tunable model, run a small `GridSearchCV` with an uplift scorer and two distinct
  non-default values for one parameter. Pass treatment to each fit. After refit, check that
  the winning value in `best_params_` affected the learner fitted inside `best_estimator_`.
  For example, on data that grows a tree to either depth, compare the selected
  `model__estimator__max_depth` with that tree's learned `tree_.max_depth`.
- For a metric, use a small example with a hand-computed answer. Cover the boundary the change
  affects, such as tied scores or a selected group with no control observations. For a new
  scalar metric intended for model selection, support it in `make_uplift_scorer` and test it
  with `cross_validate`. Keep the same unique row labels on the outcome and treatment Series
  so the scorer selects the held-out fold's assignments. The [model selection notebook](../notebooks/uplift_model_selection_tutorial.ipynb)
  shows scoring and parameter search with `GridSearchCV`.
- For plots, check values, axis labels and title statistics against the metric. Use unequal
  group sizes to distinguish a weighted average from a pooled rate difference. Exercise a
  caller-supplied axis when the helper accepts one.
- For loaders, follow the [dataset guide](datasets/AGENTS.md).

## Check for silent regressions

Choose cases that exercise the affected path.

- **Weights and scoring.** Test a nested pipeline with metadata routing off and on where
  supported. Routing weights through a nested pipeline requires scikit-learn 1.4 or later.
  For weighted cross-validation with routing enabled, request `treatment` and `sample_weight`
  on `SLearner` or `TLearner` and `sample_weight` on the final predictor. Explicitly accept or
  decline weights on each transformer that supports them.
  For unweighted preprocessing, use `StandardScaler().set_fit_request(sample_weight=False)`
  as in [`test_nested_pipeline_weights`](tests/test_multi_treatment_models.py).
  Vary weights across rows and check predictions in each fold. Catch weights consumed only
  by preprocessing or passed under a per-arm alias. For `RLearner`, check that the effect
  regressor receives the squared treatment residuals as weights. Score through the full
  pipeline so held-out rows receive the fitted transformations.
- **Shared inputs.** Compare `StandardScaler(copy=False)` with the copying pipeline across arms.
  Check predictions and confirm the caller's array or indexed DataFrame is unchanged after
  fitting and prediction.
- **Migration.** On the same binary split, match the legacy settings and compare each arm's
  predictions and the sign of uplift. Compare the new learner's `predict(X)[:, 0]` with the
  legacy vector. Check ranks and ties on non-contiguous slices too. Tiny differences can
  change a ranking metric. Check first-fit warnings, refits and fresh clones separately.
- **Labels and arithmetic.** Check exact row and treatment identity after pandas lookup,
  including mixed numeric labels such as `2**53 + 1` and `float(2**53)`. Exercise the relevant
  dtype boundary, such as unsigned outcomes in Qini ranking or overflow when subtracting
  finite `float16` predictions.
- **Ranking metrics.** For binary metrics, compare a score vector with the same scores in one
  column and check that multiple columns are rejected. For a normalized curve, compare the
  reference area with attainable rankings on a tiny imbalanced sample. Clipping the score
  can hide a faulty denominator.

## Run the tests

Put regressions in the matching module under `sklift/tests/`. These tests ship with the wheel.
Use temporary fixtures or package resources so they work outside the checkout.
In a fresh Python environment, run `python -m pip install . -r test_requirements.txt` at the
repository root. Start with the affected tests. Use `python -m pytest` for the full suite.
Some tests download datasets. Follow the
[Python style guide](../.github/CONTRIBUTING.md#python) and run `ruff check .` from the
repository root as in [CI](../.github/workflows/ci-test.yml).

Follow the [documentation guide](../docs/AGENTS.md) when public behavior changes and the
[wheel checks](../.github/AGENTS.md) when packaging or installed resources change.
