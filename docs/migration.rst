.. _s-and-t-learner-migration:

***************
Migration guide
***************

.. meta::
    :description:
        Upgrade scikit-uplift from 0.8 to 0.9 or from 0.7 to 0.8 with examples of fitted estimators, uplift metrics and model predictions.

Start with the version you use today. If you are upgrading from 0.7 to 0.9, follow :ref:`the 0.8
steps <upgrade-08>` first, then :ref:`the 0.9 steps <upgrade-09>`.

.. _upgrade-09:

Migrating from 0.8 to 0.9
=========================

Fitted estimators in class transformation
-----------------------------------------

If you inspect feature importance or coefficients after fitting :class:`.ClassTransformation` or
:class:`.ClassTransformationReg`, use the attributes ending in an underscore. In 0.9, each model
fits a copy and leaves the estimator you supplied unchanged. Calls to ``model.predict(X)`` stay
the same.

Run this setup once, then choose the block for your version.

.. code-block:: python

    import numpy as np
    from sklearn.linear_model import LinearRegression, LogisticRegression
    from sklift.models import ClassTransformationReg

    X = np.array([[0], [0], [1], [1], [2], [2], [3], [3]])
    y = np.array([0, 0, 0, 1, 1, 0, 1, 1])
    treatment = np.array([0, 1] * 4)
    model = ClassTransformationReg(
        LinearRegression(), propensity_estimator=LogisticRegression()
    )
    model.fit(X, y, treatment)

**Before (0.8)**

.. code-block:: python

    effects = model.estimator.coef_
    assignment = model.propensity_estimator.coef_

**After (0.9)**

.. code-block:: python

    effects = model.estimator_.coef_
    assignment = model.propensity_estimator_.coef_

With a known assignment probability such as ``propensity_val=0.5``, there is no classifier to
inspect. In 0.9, ``model.propensity_estimator_`` is ``None``.

Refitting a model with warm start
---------------------------------

In 0.9, each call to ``fit`` on either transformation starts with a fresh estimator copy. A
scikit-learn estimator must support cloning. Check that ``sklearn.base.clone(estimator)`` works for
custom estimators with ``get_params``. Objects without that method must support deep copying.

A forest with ``warm_start=True`` can reuse trees only when you fit the same forest instance again.
Run this setup with the training data above.

.. code-block:: python

    from sklearn.ensemble import RandomForestRegressor

    forest = RandomForestRegressor(n_estimators=2, warm_start=True, random_state=3)
    reg = ClassTransformationReg(forest, propensity_val=0.5)
    reg.fit(X, y, treatment)

**Before (0.8)**

.. code-block:: python

    first = reg.estimator.estimators_[0]
    forest.set_params(n_estimators=3)
    reg.fit(X, y, treatment)
    print(reg.estimator.estimators_[0] is first)  # True

**After (0.9)**

.. code-block:: python

    first = reg.estimator_.estimators_[0]
    forest.set_params(n_estimators=3)
    reg.fit(X, y, treatment)
    print(reg.estimator_.estimators_[0] is first)  # False

Both forests finish with three trees. In 0.9 the second fit trains all three from scratch. Set the
desired tree count before fitting and allow time for a full refit.

Checking regression predictions
-------------------------------

In 0.9, ``ClassTransformationReg.predict`` requires one finite real value per row, with shape
``(n,)`` or ``(n, 1)``. It preserves the regressor's output format. If both input and predictions
carry pandas indexes, their values and order must match. Without indexes, the model assumes the
original row order.

For example, a custom regressor that sorts predictions by score can assign effects to the wrong
customers when you convert the result to a NumPy array. In 0.9 a reversed pandas index raises
``ValueError``. Return predictions in input order and sort the complete table afterwards.

Choosing an outcome estimator
-----------------------------

In 0.9, :doc:`XLearner </api/models/XLearner>`, :doc:`RLearner </api/models/RLearner>` and :doc:`DRLearner </api/models/DRLearner>` accept numeric outcomes
such as spending. They call ``predict`` for a regressor, even if it also exposes
``predict_proba`` or the sample contains only zeros and ones. Refitting an X- or R-learner with
such a dual-interface regressor can change your results.

Keep a classifier for purchase probabilities. To estimate the effect on spending, change both
the outcome estimator and the training target. Reuse ``X``, ``y`` and ``treatment`` above.

**Before (0.8)**

.. code-block:: python

    from sklift.models import XLearner

    purchase = XLearner(LogisticRegression(), LinearRegression())
    purchase.fit(X, y, treatment, propensity={0: 0.5, 1: 0.5})

**After (0.9)**

.. code-block:: python

    from sklift.models import XLearner

    spend = np.array([0., 0., 0., 15., 12., 0., 25., 40.])
    revenue = XLearner(LinearRegression(), LinearRegression())
    revenue.fit(X, spend, treatment, propensity={0: 0.5, 1: 0.5})
    extra_spend = revenue.predict(X)[:, 0]

Aligning pandas rows by customer ID
-----------------------------------

In 0.9, uplift metrics check the order of pandas indexes. A score Series sorted separately from
the outcomes can raise ``ValueError``. Keep unique customer IDs and align the scores to the
outcome index. Resetting both indexes can hide a mismatch.

.. code-block:: python

    import pandas as pd
    from sklift.metrics import uplift_at_k

    y = pd.Series([1, 0, 0, 1], index=[101, 102, 103, 104])
    treatment = pd.Series([1, 0, 1, 0], index=y.index)
    scores = pd.Series([0.1, 0.2, 0.8, 0.9], index=[104, 103, 102, 101])

**Before (0.8)**

.. code-block:: python

    uplift_at_k(y, scores, treatment, strategy="overall", k=0.5)

**After (0.9)**

.. code-block:: python

    aligned = scores.loc[y.index]
    uplift_at_k(y, aligned, treatment, strategy="overall", k=0.5)

The old positional comparison gives −1. With aligned IDs, customers 101 and 102 rank first and
the estimate is +1. For cross-validation, keep the same IDs on the treatment Series passed to
:func:`.make_uplift_scorer`.

Validating ranking scores
-------------------------

Qini and AUUC expect one finite real score per observation. In 0.8, a NaN could put a customer
first in the ranking. In 0.9, both metrics raise ``ValueError`` for NaN, infinity, missing values
and masked scores, including masks inside a list of rows.

.. code-block:: python

    import numpy as np
    from sklift.metrics import qini_auc_score

    y, treatment = [1, 0, 1, 0], [1, 1, 0, 0]
    scores = np.array([np.nan, 2.0, 1.0, 0.0])

**Before (0.8)**

.. code-block:: python

    print(qini_auc_score(y, scores, treatment))  # 0.3333333333333333

**After (0.9)**

Check the predictions before scoring. For this numeric array, the check reports row 0.
Trace the missing prediction to its source, fix it and regenerate scores for the same rows.

.. code-block:: python

    invalid = np.ma.getmaskarray(scores) | ~np.isfinite(np.ma.getdata(scores))
    if invalid.any():
        print("Check predictions at rows", np.flatnonzero(invalid))
    else:
        print(qini_auc_score(y, scores, treatment))

Mixed integer and floating-point scores keep their original order. For example, ``2**53 + 1``
ranks above ``float(2**53)`` in a Python list. If you already stored both values in a
``float64`` array, they compare equal. The metrics cannot recover the lost precision.

Choosing a profitable cutoff
----------------------------

The first customer in this ranking received treatment. Until the ranking includes a control customer too, :func:`.max_prof_uplift` cannot estimate the difference in response rates. In 0.9 those cutoffs have ``NaN`` profit. ``np.argmax`` can silently select one of them.

.. code-block:: python

    import numpy as np
    import pandas as pd
    from sklift.metrics import max_prof_uplift

    ranked = pd.DataFrame({"sent": [1, 0, 1, 0], "bought": [1, 0, 0, 1]})
    coverage, profit = max_prof_uplift(ranked, "sent", "bought", 1, 10, 2, 1, 4)

**Before (0.8)**

.. code-block:: python

    i = np.argmax(profit.to_numpy())
    print(coverage.iloc[i])  # 0.5

**After (0.9)**

.. code-block:: python

    values = profit.to_numpy()
    if np.isnan(values).all():
        raise ValueError("No cutoff has an estimated profit.")
    i = np.nanargmax(values)
    print(coverage.iloc[i], values[i])  # 0.5 2.5

The old code selects 25% in 0.9. Skipping undefined estimates selects 50%, or two customers. Profit is expressed per customer in the full sample. The guard also works if you first restrict the search to a smaller budget.

Checking the audience size at k
-------------------------------

With 100 customers, ``0.29 * 100`` evaluates to ``28.999999999999996``. In 0.8, truncation dropped customer 29, the only buyer in this ranking. In 0.9, :func:`.uplift_at_k` recognizes the 29% boundary. Pass an integer to specify a fixed count.

.. code-block:: python

    import numpy as np
    from sklift.metrics import uplift_at_k

    y = np.zeros(100)
    y[28] = 1
    scores = -np.arange(100)
    sent = [0, 1] * 14 + [1, 0] * 36

**Before (0.8)**

.. code-block:: python

    print(uplift_at_k(y, scores, sent, strategy="overall", k=0.29))  # 0.0

**After (0.9)**

.. code-block:: python

    for k in (0.29, 29, 28):
        print(round(uplift_at_k(y, scores, sent, strategy="overall", k=k), 4))
    # 0.0667, 0.0667, 0.0

With ``strategy="by_group"``, check each group's cutoff separately. An integer budget applies to each group.

Scoring a bootstrap sample
--------------------------

A customer can appear twice in a bootstrap sample. In 0.9, :func:`.make_uplift_scorer` needs unique row IDs to look up treatment. Sample the held-out features, outcomes and assignments together, then give each draw its own ID. Keep the original customer ID for tracing.

.. code-block:: python

    import pandas as pd
    from sklearn.linear_model import LinearRegression
    from sklift.metrics import make_uplift_scorer

    model = LinearRegression().fit(pd.DataFrame({"x": [0, 5]}), [0, 1])
    test = pd.DataFrame({"x": [1, 2, 3, 4], "y": [0, 1, 1, 0], "w": [0, 1, 0, 1]})
    sample = test.iloc[[0, 1, 2, 3, 2, 3]]

**Before (0.8)**

.. code-block:: python

    scorer = make_uplift_scorer("uplift_at_k", test.w, strategy="by_group", k=0.8)
    print(scorer(model, sample[["x"]], sample.y))

**After (0.9)**

.. code-block:: python

    draws = sample.rename_axis("customer_id").reset_index()
    scorer = make_uplift_scorer("uplift_at_k", draws.w, strategy="by_group", k=0.8)
    print(scorer(model, draws[["x"]], draws.y))  # -1.0

Preparing inputs for class transformation
-----------------------------------------

Pass one-dimensional outcome and treatment vectors to :class:`.ClassTransformation` and :class:`.ClassTransformationReg`. Selecting one pandas column by name preserves its index.

.. code-block:: python

    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklift.models import ClassTransformation

    data = pd.DataFrame({"x": [1, 2, 3, 4], "y": [0, 1, 1, 0], "w": [0, 1, 0, 1]})
    model = ClassTransformation(LogisticRegression())

**Before (0.8)**

.. code-block:: python

    model.fit(data[["x"]], data[["y"]], data[["w"]])

**After (0.9)**

.. code-block:: python

    model.fit(data[["x"]], data["y"], data["w"])
    print(model.estimator_.classes_)  # [0 1]

If you use a custom classifier with ``ClassTransformation``, expose the transformed labels in ``classes_`` in the same order as the columns of ``predict_proba``. A single class is valid. Test ``predict`` after loading a saved model. If the classifier lacks these labels, update the classifier and refit.

Updating plot labels
--------------------

In 0.9, :func:`.plot_uplift_by_percentile` shows overall uplift in the title. The old title showed weighted average uplift. When distinct perfect curves share a Qini plot, their legend labels can include the strategy and ``negative_effect`` setting. If you generate reports, compute metrics directly and update any snapshots that depend on these labels.

.. _migrate-from-weighted-average-uplift:

Migrating from weighted average uplift
--------------------------------------

.. deprecated:: 0.9.0
    :func:`.weighted_average_uplift` and the ``"weighted_average_uplift"``
    option of :func:`.make_uplift_scorer` will be removed in 1.0.0.

Calling the function or creating the scorer emits a ``FutureWarning``.
The scorer uses the same calculation on each fold without repeating the
warning. To reproduce earlier results, keep the same ``strategy`` and ``bins``.
Both interfaces still accept binary and continuous outcomes in 0.9.0.

Why change the metric?
~~~~~~~~~~~~~~~~~~~~~~

Weighted average uplift (WAU) weights each band's uplift by the number
of treated customers in that band. Moving whole bands together with
their weights leaves the sum unchanged. For example, suppose five equal
bands each have ten treated and ten control customers. Their uplifts
from highest to lowest score are +20, +10, 0, −10 and 0 percentage points.
Reversing the order changes uplift in the top 20% from +20 to 0 percentage
points. WAU is +4 percentage points in both rankings.

When each band contains the same fraction of all treated customers as
of all controls, WAU equals the difference between the full-group means.
With other group proportions, changing the band boundaries can change WAU.

Choose a replacement
~~~~~~~~~~~~~~~~~~~~

* **Fixed coverage.** Use :func:`.uplift_at_k` with the fraction you can
  contact. With ``strategy="overall"`` the cutoff applies to the pooled ranking.
* **Binary outcomes.** Use :func:`.uplift_auc_score` or :func:`.qini_auc_score`
  to compare rankings across audience sizes.
* **Numeric outcomes.** Use :func:`.gain_auc_score` to compare cumulative
  gain against random targeting across coverage levels. Supply the known
  assignment probabilities for both groups as ``propensity``.
* **Average effect.** In a randomized experiment with a common assignment
  probability, subtract the control mean from the treatment mean across
  the full sample. This estimates the average treatment effect (ATE).
  It cannot tell you which model ranks customers better.

For example, suppose you can contact half the customers. Keep the same
unique row IDs on the outcome and treatment Series for cross-validation.

**Before (0.8)**

.. code-block:: python

    import pandas as pd
    from sklift.metrics import make_uplift_scorer, weighted_average_uplift

    y = pd.Series([1, 0, 1, 0, 0, 1, 0, 1])
    treatment = pd.Series([1, 0] * 4)
    scores = pd.Series([8, 7, 6, 5, 4, 3, 2, 1])
    wau = weighted_average_uplift(y, scores, treatment, bins=2)
    scorer = make_uplift_scorer("weighted_average_uplift", treatment, bins=2)

**After (0.9)**

.. code-block:: python

    import pandas as pd
    from sklift.metrics import make_uplift_scorer, uplift_at_k, uplift_by_percentile

    y = pd.Series([1, 0, 1, 0, 0, 1, 0, 1])
    treatment = pd.Series([1, 0] * 4)
    scores = pd.Series([8, 7, 6, 5, 4, 3, 2, 1])
    top_half = uplift_at_k(y, scores, treatment, strategy="overall", k=0.5)
    scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="overall", k=0.5)
    table = uplift_by_percentile(y, scores, treatment, bins=2, total=True)
    overall = table.loc["total", "uplift"]

The top half has uplift +1. Reversing the ranking gives −1. The overall
difference is 0 in both cases. From 0.9.0, :func:`.plot_uplift_by_percentile`
shows this ``total`` value in the title. A band missing either group has
no uplift estimate, but both groups still contribute to the full-sample
difference.

Dependency requirements
-----------------------

Version 0.9 requires Python 3.11 or later and scikit-learn 1.1.3 or later. If you pin an older
scikit-learn version, update that pin before installing scikit-uplift. Check the environment
with ``python -m pip check``.

.. _upgrade-08:

Migrating from 0.7 to 0.8
=========================

For one treatment and a control group, use ``model.predict(X)[:, 0]`` to get the
one-dimensional scores expected by binary uplift metrics. With several treatments,
each column corresponds to one label in ``model.treatment_labels_``.

.. _migrate-to-slearner:

Migrating from SoloModel
------------------------

**Before (0.7)**

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklift.models import SoloModel

    model = SoloModel(LogisticRegression())

**After (0.8)**

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklift.models import SLearner

    model = SLearner(LogisticRegression())

.. deprecated:: 0.8.0
    SoloModel will be removed in 1.0.0. Use SLearner for new models.

For control 0 and treatment 1, replace ``SoloModel(estimator)`` with
:doc:`SLearner </api/models/SLearner>` using the same estimator. Both default to
``method="dummy"``. If you used interactions, pass ``method="treatment_interaction"``
by name. Move any row weights out of ``estimator_fit_params`` and into ``sample_weight``.
Keep the same row index and order across pandas inputs.

Pass a dense NumPy array or a pandas DataFrame as ``X``.
With ``method="dummy"``, you can pass a DataFrame with categorical columns
and put a sparse encoder inside the base estimator's pipeline, as in the
:ref:`TLearner migration example <migrate-to-tlearner>`.
With ``method="treatment_interaction"``, encode categories before passing
``X`` to ``SLearner``. It needs dense, finite numeric features to compute
interactions before it calls the base estimator.

If your binary labels differ from 0 and 1, as in ``{-1, 1}`` or ``{1, 2}``, map
``old_model.estimator.classes_[1]`` to 1 and the other label to 0 to preserve
the sign of uplift. Use the same mapping for the keys of any ``class_weight``
dictionary. Here the second class was ``"yes"``.

.. code-block:: python

    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklift.models import SLearner

    X = pd.DataFrame({"visits": [0, 1, 2, 0, 1, 2]})
    treatment = [0, 0, 0, 1, 1, 1]
    labels = {"no": 0, "yes": 1}
    y = pd.Series(["no", "no", "yes", "no", "yes", "yes"]).map(labels)
    X_test = pd.DataFrame({"visits": [1, 3]})

    old_weights = {"no": 2, "yes": 1}
    class_weight = {labels[k]: w for k, w in old_weights.items()}
    model = SLearner(LogisticRegression(class_weight=class_weight), method="treatment_interaction")
    model.fit(X, y, treatment, sample_weight=[1, 2, 1, 1, 2, 1])
    uplift = model.predict(X_test)[:, 0]
    control, treated = model.predict_outcomes(X_test).T

The single uplift column has shape ``(n_samples, 1)``. Selecting ``[:, 0]`` gives
the old one-dimensional result, ``treated - control``. The two outcome columns
replace ``ctrl_preds_`` and ``trmnt_preds_``. Inspect the fitted clone in
``model.estimator_``. The estimator passed to the constructor stays unchanged.

For a continuous outcome such as spending, fit ``SLearner(Ridge())`` on the original amounts.
The binary Qini and AUUC metrics, :func:`.qini_auc_score` and :func:`.uplift_auc_score`,
require outcomes coded 0 and 1.

For CatBoost with ``dummy``, convert an object array to a DataFrame with the same
column names and order at training and prediction time. Pass fixed options to
``fit``, for example ``estimator_fit_params={"cat_features": ["region"]}``.
For interactions, encode categorical features as numbers first.

With ``dummy``, a DataFrame keeps its named and categorical columns. A single flag is named
``treatment``. For several treatments the flags are ``treatment_0``, ``treatment_1``, and so on,
in ``treatment_labels_`` order. Interactions require numeric features. For each flag, the model
inserts a block of products such as ``age_treatment_interaction`` or ``age_treatment_0_interaction``
between the original features and the flags. Reserve these names for the model.

.. _migrate-to-tlearner:

Migrating from TwoModels
------------------------

**Before (0.7)**

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklift.models import TwoModels

    model = TwoModels(LogisticRegression(), LogisticRegression())

**After (0.8)**

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklift.models import TLearner

    model = TLearner(LogisticRegression())

.. deprecated:: 0.8.0
    TwoModels will be removed in 1.0.0. Use TLearner for new models.

Replace ``TwoModels(treated, ctrl, method=method)`` with
``TLearner({0: ctrl, 1: treated}, method=method)``. Both default to ``"vanilla"``.
Keep ``"ddr_control"`` or ``"ddr_treatment"`` for one treatment and one control group.
With multiple active treatments, DDR raises a ``ValueError``. Use ``method="vanilla"``.

``TLearner`` requires a dense NumPy array or a pandas DataFrame as ``X``.
If ``OneHotEncoder`` passed a sparse matrix to ``TwoModels``, move it
inside the base estimator's pipeline. Each group fits its own encoder
and the encoded features stay sparse. For example, if all features are
categorical, use the following pipeline.

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder
    from sklift.models import TLearner

    estimator = make_pipeline(OneHotEncoder(handle_unknown="ignore"), LogisticRegression())
    model = TLearner(estimator)

For classification, both groups need outcomes 0 and 1 with positive weight.
Check that ``classes_[1]`` denotes the same outcome in both fitted classifiers.
Map that class to 1 and the other to 0. Apply the same mapping to any
``class_weight`` keys.
For regression, keep the original numeric outcomes.

.. code-block:: python

    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklift.models import TLearner

    X = pd.DataFrame({"visits": [0, 0, 1, 1, 2, 2]})
    treatment = [0, 1, 0, 1, 0, 1]
    labels = {-1: 0, 1: 1}
    y = pd.Series([-1, -1, -1, 1, 1, 1]).map(labels)
    old_weights = {-1: 2, 1: 1}
    weights = {labels[k]: v for k, v in old_weights.items()}
    ctrl = LogisticRegression(class_weight=weights)
    treated = LogisticRegression(C=2, class_weight=weights)
    model = TLearner({0: ctrl, 1: treated}, method="ddr_treatment")
    model.fit(X, y, treatment, sample_weight=[1, 1, 2, 2, 1, 1])

    X_test = pd.DataFrame({"visits": [1, 3]})
    uplift = model.predict(X_test)[:, 0]
    control, offer = model.predict_outcomes(X_test).T

Move fixed options from ``estimator_ctrl_fit_params`` and ``estimator_trmnt_fit_params``
to ``fit_params_by_arm={0: ctrl_options, 1: treated_options}``. Remove row weights from
both dictionaries and pass one full ``sample_weight`` vector in training row order.
Align pandas indices before fitting. With custom labels, set ``control`` explicitly
and use the group labels as keys in ``estimator``, ``fit_params_by_arm`` and ``estimators_``.

Selecting ``[:, 0]`` gives the old one-dimensional uplift, ``offer - control``.
The two outcome columns replace ``ctrl_preds_`` and ``trmnt_preds_``, in that order.
``TLearner`` fits clones. In this example, ``model.estimators_[0]`` and
``model.estimators_[1]`` hold the fitted control and treatment models.

For regression, the extra feature is the first model's numeric prediction.
For both tasks it is the last column, named ``ddr_control`` or ``ddr_treatment``
in a DataFrame. Rename any existing column with that name. If the second model
uses a column selector, include the extra feature. For CatBoost, keep the original
categorical columns in ``cat_features`` for both groups.

Use classifiers for all groups or regressors for all groups. With a shared estimator,
tune parameters such as ``estimator__max_depth``. With a dictionary, search over complete
dictionaries via ``estimator``. Scikit-learn does not expose individual keys as parameters.

Weights and cross-validation
----------------------------

With one active treatment, binary uplift metrics expect 0 for control and 1 for treatment.
Store the assignments in a pandas Series with the same index as the outcomes and use
``(treatment != model.control_).astype(int)`` for these metrics. Keep the original labels
for ``fit`` and :doc:`make_policy_scorer </api/metrics/make_policy_scorer>`.

With metadata routing enabled, passing weights through a ``Pipeline``
inside the learner requires scikit-learn 1.4 or later.

For weighted fits, the final predictor must declare ``sample_weight`` in ``fit``.
Accepting only ``**kwargs`` is insufficient. With metadata routing off, weights pass
through ``Pipeline`` and ``TransformedTargetRegressor``, including its default
``LinearRegression``. With routing on, supply a predictor that requests weights
inside either wrapper. Routing weights through ``TransformedTargetRegressor``
requires scikit-learn 1.6 or later. A predictor can consume weights itself and route
fit events to callbacks, as ``LogisticRegression`` does in scikit-learn 1.10.
In this mode the learner rejects other routers,
including ``RANSACRegressor``, even if an inner model requests weights for ``fit``.
A router can send weights to ``score`` alone.

With metadata routing enabled, call
``model.set_fit_request(treatment=True, sample_weight=True)`` before passing the learner
to cross-validation or parameter search. This lets the outer router pass both the
assignments and the weights to the learner.

.. hint::

    If parallel cross-validation fails with an unclear error, retry with ``n_jobs=1`` and
    ``error_score="raise"`` to see the original exception. With metadata routing enabled,
    specify which steps should receive ``sample_weight``. For example, if only the learner
    needs weights, use ``StandardScaler().set_fit_request(sample_weight=False)`` for the
    scaling step.
    If the scorer also accepts weights, configure its ``set_score_request`` separately.

For weighted fits with metadata routing, put parameter search around the learner.
A nested search may send weights only to a transformer, so the learner rejects it.
