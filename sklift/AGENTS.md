# Library code and tests

The distribution is `scikit-uplift`. Users import estimators from `sklift.models`, metrics from
`sklift.metrics`, plots from `sklift.viz` and loaders from `sklift.datasets`. Export a new public
symbol through the subpackage's `__init__.py` and `__all__`. Document parameters, return values
and relevant exceptions in a Google-style docstring.

- For estimators, exercise the public `fit` and `predict` path, including treatment assignment.
  Preserve scikit-learn cloning and pipeline behavior. Check row alignment for pandas inputs.
- For a metric, use a small example with a hand-computed answer. Cover the boundary the change
  affects, such as tied scores or a selected group with no control observations.
- For plots, check the plotted values against the metric and exercise a caller-supplied axis
  when the helper accepts one.
- For loaders, follow the [dataset guide](datasets/AGENTS.md).

Put regressions in the matching module under `sklift/tests/`. These tests ship with the wheel.
Use temporary fixtures or package resources so they work outside the checkout.
Start with the affected tests. To reproduce the ordinary Python CI check, run
`python -m pip install . -r test_requirements.txt` and `python -m pytest` at the repository root.

Follow the [documentation guide](../docs/AGENTS.md) when public behavior changes and the
[wheel checks](../.github/AGENTS.md) when packaging or installed resources change.
