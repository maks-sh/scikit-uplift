# Library code and tests

The distribution is `scikit-uplift`. Users import estimators from `sklift.models`, metrics from
`sklift.metrics`, plots from `sklift.viz` and loaders from `sklift.datasets`. Export a new public
symbol through the subpackage's `__init__.py` and `__all__`. Document parameters, return values
and relevant exceptions in a Google-style docstring.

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
- For plots, check the plotted values against the metric and exercise a caller-supplied axis
  when the helper accepts one.
- For loaders, follow the [dataset guide](datasets/AGENTS.md).

Put regressions in the matching module under `sklift/tests/`. These tests ship with the wheel.
Use temporary fixtures or package resources so they work outside the checkout.
Start with the affected tests. To reproduce the ordinary Python CI check, run
`python -m pip install . -r test_requirements.txt` and `python -m pytest` at the repository root.

Follow the [documentation guide](../docs/AGENTS.md) when public behavior changes and the
[wheel checks](../.github/AGENTS.md) when packaging or installed resources change.
