**********************************************
`sklift.metrics <./>`_.make_uplift_scorer
**********************************************

.. autofunction:: sklift.metrics.metrics.make_uplift_scorer

.. _uplift-scorer-routing:

Using metadata routing with sample weights
------------------------------------------

In scikit-learn 1.4 and later, you can route training weights through a pipeline.
Here customers with a purchase history above 5 get twice the weight when fitting
the two trees. The scaler and the validation metric give every customer equal weight.

.. code-block:: python

    import numpy as np
    import pandas as pd
    from sklearn import config_context
    from sklearn.model_selection import cross_validate
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeRegressor
    from sklift.metrics import make_uplift_scorer
    from sklift.models import TLearner

    rng = np.random.default_rng(42)
    X = pd.DataFrame({"history": rng.uniform(0, 10, 300)})
    treatment = pd.Series(rng.integers(0, 2, len(X)), index=X.index)
    y = 5 + X.history + treatment * (X.history - 4) + rng.normal(size=len(X))
    weights = np.where(X.history > 5, 2.0, 1.0)

    with config_context(enable_metadata_routing=True):
        scaler = StandardScaler().set_fit_request(sample_weight=False)
        tree = DecisionTreeRegressor(max_depth=3, random_state=42)
        tree.set_fit_request(sample_weight=True)
        model = TLearner(tree).set_fit_request(treatment=True, sample_weight=True)
        scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="by_group", k=0.3)
        scorer.set_score_request(sample_weight=False)

        results = cross_validate(
            make_pipeline(scaler, model), X, y, cv=3, scoring=scorer,
            params={"treatment": treatment, "sample_weight": weights},
            n_jobs=1, error_score="raise",
        )

    print(results["test_score"])

Each number is the uplift in the top 30% of each group in one validation fold.
The scorer uses the outcome index to find each customer's treatment assignment.
Keep the same unique row IDs on the features, outcomes and assignments.

.. hint::

    If parallel cross-validation fails with an unclear error, retry with
    ``n_jobs=1`` and ``error_score="raise"`` to see the original exception.
    Check each pipeline step's ``set_fit_request`` for ``sample_weight``.
    Configure the scorer separately with ``set_score_request``.
