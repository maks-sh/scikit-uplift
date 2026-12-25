.. _SoloModel:

*********************************
Single model approaches
*********************************

.. meta::
    :description:
        An S-learner predicts a customer's outcome with and without treatment. See how
        SoloModel estimates uplift from the difference between those predictions.

An S-learner fits one model on both groups and uses a feature to record who received
treatment. If you use :class:`.SoloModel`, see :ref:`how to migrate to SLearner <solo-model-migration>`.

Single model with treatment as feature
========================================

The treatment flag is ``1`` for customers in the treatment group and ``0`` for those in the control group.
To estimate uplift for a customer, predict their outcome twice, first with the flag set to ``1``
and then with it set to ``0``. Subtract the prediction without treatment from the prediction with treatment.

.. image:: ../../_static/images/SoloModel.png
    :align: center
    :alt: Solo model dummy method

.. hint::
    In sklift this approach corresponds to the  :class:`.SoloModel` class and the **dummy** method.

.. _treatment-interaction:

Single model with treatment interactions
========================================

If we add only the treatment flag, a linear model uses the same coefficient for a given feature
in both groups. To let the coefficients differ, multiply each feature by the treatment flag
and add the products as new features.

Each product is zero in the control group and equals the original feature value in the treatment group.

.. image:: ../../_static/images/SoloModel_treatment_intercation.png
    :align: center
    :alt: Solo model treatment interaction method

.. hint::
    In sklift this approach corresponds to the :class:`.SoloModel` class and the **treatment_interaction** method.

.. _multiple-treatments:

Single model with multiple treatments
=====================================

You may want to compare different discount levels or communication channels such as email and SMS.
If each customer receives one treatment or none, you can train a single model on all groups.

Each row in the training set represents one observation. The model uses **one-hot encoding**
for the treatment labels, with one flag per treatment and no separate flag for the control group.
Only the flag for the treatment the customer received is ``1``. For the control group, all flags are ``0``.

To make predictions for a customer, keep the customer's features fixed.
First set all flags to ``0``, then switch on one flag at a time.
Subtract the same control prediction from each treatment prediction.

.. image:: ../../_static/images/SoloModel_multiple_treatments.png
    :align: center
    :alt: One model uses flags (0, 0) for control, (1, 0) for A and (0, 1) for B. Both uplift estimates use the same control prediction.

.. hint::
    :doc:`SLearner </api/models/SLearner>` uses ``control=0`` by default.
    For a different control label, pass it explicitly, for example ``control="No E-Mail"``.
    ``method="dummy"`` (the default) adds one flag per active treatment.

In the diagram, ``predict_proba`` refers to the classifier's probability of class 1.
``predict_outcomes(X)`` returns that probability under control first, then under
each treatment in ``treatment_labels_`` order.
``predict(X)`` returns one uplift column per active treatment in that same order.
With one treatment and a control group, use ``model.predict(X)[:, 0]`` to get
a one-dimensional array like the one returned by ``SoloModel.predict(X)``.

With one active treatment, binary uplift metrics expect 0 for control and 1 for treatment.
Store the assignments in a pandas Series with the same index as the outcomes and use
``(treatment != model.control_).astype(int)`` for these metrics. Keep the original labels
for ``fit`` and :doc:`make_policy_scorer </api/metrics/make_policy_scorer>`.

As with a binary treatment, you can add interaction terms. Multiply each feature by each treatment
flag and add the products as new features. A linear model can then learn a different coefficient
for the same feature in each group.

.. hint::
    In sklift this approach corresponds to the :doc:`SLearner </api/models/SLearner>`
    class and the **treatment_interaction** method.

Choose the estimator to match the outcome. A classifier predicts the probability of class 1.
For spending, use a regressor such as ``SLearner(Ridge())``. The two predictions and their
difference are then in units of money, even if the training sample contains only 0 and 1.

With ``dummy``, a DataFrame keeps its named and categorical columns. A single flag is named
``treatment``. For several treatments the flags are ``treatment_0``, ``treatment_1``, and so on,
in ``treatment_labels_`` order. Interactions require numeric features. For each flag, the model
inserts a block of products such as ``age_treatment_interaction`` or ``age_treatment_0_interaction``
between the original features and the flags. Reserve these names for the model.

Pass row weights to ``fit`` as ``sample_weight``. Use ``estimator_fit_params`` for fixed options
such as a list of categorical feature names. Cross-validation splits the weights by row
and passes these options unchanged. For a scikit-learn pipeline, weights go to the final
estimator. With metadata routing enabled, request ``sample_weight=True`` on that estimator
and configure any transformers that accept weights.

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

For weighted fits with metadata routing, put parameter search around the learner.
A nested search may send weights only to a transformer, so the learner rejects it.

.. _solo-model-migration:

Migrating from SoloModel
========================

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
:ref:`TLearner migration example <two-models-migration>`.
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

References
==========

1️⃣ Lo, Victor. (2002). The True Lift Model - A Novel Data Mining Approach to Response Modeling in Database Marketing. SIGKDD Explorations. 4. 78-86.

.. _examples-using-sklift-models-solomodel:

Examples
========

:doc:`Which customers should receive an SMS? </tutorials/retailhero-uplift-models>` · :doc:`Russian version </tutorials/retailhero-uplift-models-ru>`
    Compare how SoloModel and four other models rank customers by predicted uplift in the X5
    RetailHero campaign.

:doc:`How does each email affect website visits? </tutorials/multi-treatment-uplift>`
    Fit one model to all three groups in the Hillstrom experiment and compare each email with no
    email.

:doc:`What explains one customer’s uplift prediction? </tutorials/uplift-model-shap-values>`
    Use SHAP to see how much past spending and other features contribute to the uplift predicted by
    SoloModel.
