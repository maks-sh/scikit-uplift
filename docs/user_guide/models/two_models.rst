.. _TwoModels:

**************************
Two models approaches
**************************

.. meta::
    :description:
        A T-learner fits separate models for treatment and control. See how TwoModels
        estimates uplift and how its dependent variants use one model's predictions in the
        other.

.. _in the scikit-learn documentation: https://scikit-learn.org/stable/modules/calibration.html

A T-learner fits a model for each group. If you use :class:`.TwoModels`,
see :ref:`how to migrate to TLearner <two-models-migration>`.

Two independent models
==========================

.. hint::
    :doc:`TLearner </api/models/TLearner>` fits independent models by default (``method="vanilla"``).

Estimate the probability of a response separately for treated and control customers.

1. Train the first model using the treatment set.
2. Train the second model using the control set.
3. Inference: subtract the control model scores from the treatment model scores.

.. image:: ../../_static/images/TwoModels_vanila.png
    :align: center
    :alt: Two independent models vanilla

The main disadvantage of this method is that if the uplift signal is weak, it can be lost since both models focus on predicting an original response, not the uplift.

Two dependent models
========================

Dependent data representation (DDR) borrows an idea from classifier chains
for multi-label classification. The second model uses the first model's
predictions as an additional feature.

.. hint::
    Use ``TLearner(estimator, method="ddr_control")`` to fit the control model first.
    Both DDR methods require one control group and one treatment group.
    With multiple treatments, use ``method="vanilla"``.

At the beginning, we train the classifier based on the control data:

.. math::
    P^C = P(Y=1| X, W = 0),

Next, we estimate the :math:`P_C` predictions and use them as a feature for the second classifier.
It effectively reflects a dependency between treatment and control datasets:

.. math::
    P^T = P(Y=1| X, P_C(X), W = 1)

To get the uplift for each observation, calculate the difference:

.. math::
    uplift(x_i) = P^T (x_i, P_C(x_i)) - P^C(x_i)

The second classifier learns the response probability under treatment.
Subtract the control probability to estimate uplift.

.. image:: ../../_static/images/TwoModels_ddr_control.png
    :align: center
    :alt: The treatment model uses the control model's prediction as an extra feature.

Similarly, you can first train the :math:`P_T` classifier and then use its predictions as a feature for
the :math:`P_C` classifier.

.. hint::
    Use ``method="ddr_treatment"`` to fit the treatment model first.
    Uplift is still the treatment prediction minus the control prediction.

.. code-block:: python

    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklift.models import TLearner

    X = pd.DataFrame({"visits": [0, 1, 2, 0, 1, 2]})
    y = [0, 0, 1, 0, 1, 1]
    treatment = ["holdout"] * 3 + ["email"] * 3
    model = TLearner(LogisticRegression(), control="holdout", method="ddr_control")
    model.fit(X, y, treatment)
    X_test = pd.DataFrame({"visits": [1, 3]})
    control, email = model.predict_outcomes(X_test).T
    uplift = model.predict(X_test)[:, 0]

For regression, the extra feature is the first model's numeric prediction.
For both tasks it is the last column, named ``ddr_control`` or ``ddr_treatment``
in a DataFrame. Rename any existing column with that name. If the second model
uses a column selector, include the extra feature. For CatBoost, keep the original
categorical columns in ``cat_features`` for both groups.

There is an important remark about the data nature.
It is important to calibrate the model's scores into probabilities if treatment and control data have a different nature.
Model calibration techniques are well described `in the scikit-learn documentation`_.

.. Keep this heading distinct from the one in solo_model in the single-page archive.
.. |multiple-treatments-independent| replace:: Multiple treatments

|multiple-treatments-independent|
=================================

We can extend the independent two-model approach by fitting one model for each distinct
treatment label, including the control. With two treatments (A and B) and a control group (C),
we train three models and get two uplift estimates for each customer.

1. Train each model on the observations in its own group.
2. For each customer, use the same features in all three models to predict the probability of a response.
3. Subtract the prediction for C from each of the predictions for A and B.

.. image:: ../../_static/images/TwoModels_multiple_treatments.png
    :align: center
    :alt: Train separate models for A, B and control C. For each customer, subtract the same control prediction from the predictions for A and B.

In the diagram, ``predict_proba`` refers to each classifier's probability of class 1.
The control model is trained once and used in every comparison.
A small group may have too few observations to train its own model reliably.

.. hint::
    :doc:`TLearner </api/models/TLearner>` uses ``control=0`` by default.
    For a different control label, pass it explicitly, for example ``control="No E-Mail"``.
    It fits a separate model for each group, including control.

With classifiers, ``predict_outcomes(X)`` returns the probability of class 1 for each group.
For treatments A and B and control C, the columns follow ``outcome_labels_`` (C, A, B).
The two columns of ``predict(X)`` follow ``treatment_labels_`` (A, B) and give the differences A − C and B − C.
With one treatment and a control group, use ``model.predict(X)[:, 0]`` to get
a one-dimensional array like the one returned by ``TwoModels.predict(X)``.

With one active treatment, binary uplift metrics expect 0 for control and 1 for treatment.
Store the assignments in a pandas Series with the same index as the outcomes and use
``(treatment != model.control_).astype(int)`` for these metrics. Keep the original labels
for ``fit`` and :doc:`make_policy_scorer </api/metrics/make_policy_scorer>`.

For spending, fit a regressor such as ``TLearner(Ridge(), control="C")``. Each column of
``predict`` then estimates the change in spending relative to C. To choose a different model
for each group, pass a dictionary with exactly the observed labels as keys, including control.

Use classifiers for all groups or regressors for all groups. With a shared estimator,
tune parameters such as ``estimator__max_depth``. With a dictionary, search over complete
dictionaries via ``estimator``. Scikit-learn does not expose individual keys as parameters.

Pass one ``sample_weight`` vector in training row order. The learner selects each group's
weights along with its rows. Use ``fit_params_by_arm`` for fixed options keyed by group.
Only the specified groups receive these options, unchanged. With metadata routing enabled,
the final estimator of each weighted pipeline must request ``sample_weight=True``.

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

With metadata routing enabled, run a weighted parameter search around the learner.
A search inside an arm could send weights only to a transformer and is rejected.

.. _two-models-migration:

Migrating from TwoModels
========================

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

References
==========

1️⃣ Betlei, Artem & Diemert, Eustache & Amini, Massih-Reza. (2018). Uplift Prediction with Dependent Feature Representation in Imbalanced Treatment and Control Conditions: 25th International Conference, ICONIP 2018, Siem Reap, Cambodia, December 13–16, 2018, Proceedings, Part V. 10.1007/978-3-030-04221-9_5.

2️⃣ Zhao, Yan & Fang, Xiao & Simchi-Levi, David. (2017). Uplift Modeling with Multiple Treatments and General Response Types. 10.1137/1.9781611974973.66.

.. _examples-using-sklift-models-twomodels:

Examples
========

:doc:`Which customers should receive an SMS? </tutorials/retailhero-uplift-models>` · :doc:`Russian version </tutorials/retailhero-uplift-models-ru>`
    Compare how independent and dependent models rank customers by predicted uplift in the X5
    RetailHero campaign.

:doc:`How does each email affect website visits? </tutorials/multi-treatment-uplift>`
    Compare both emails with the same control group, then try both DDR methods for the
    women's email versus no email.

:doc:`What explains one customer’s uplift prediction? </tutorials/uplift-model-shap-values>`
    Use SHAP to explain the difference between the predicted probabilities of a visit with and
    without an email.
