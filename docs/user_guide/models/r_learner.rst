************************************
R-learner for one or more treatments
************************************

.. meta::
    :description:
        Learn how the R-learner estimates uplift from outcome and assignment
        residuals, with a worked example for two emails and a shared control.

Regular customers may visit a shop's website every week. How much
does an email add to the visits we would already expect?

The **R-learner** first predicts visits from customer features alone.
It then learns how the gap between actual and predicted visits varies
with the email assignment. This can help when buying habits explain
much of the variation in visits and the effect of an email is small.

Which customers enter each comparison?
========================================

A shop randomly assigns a quarter of its customers to email A, a
quarter to email B and half to no email (control C). To estimate
the effect of A, keep only A and C. Within this pair, the chance
of receiving A is **0.25 / (0.25 + 0.50) = ⅓**.

Pool A and C to predict visits. Split their training rows in two.
Fit a classifier on one half using features measured before assignment
and predict on the other half. Swap the halves so every customer gets
a prediction from a model trained on other customers. This is
:doc:`cross-fitting <dr_learner>`.

Repeat the process for B and C. The same control customer can get a
different visit prediction because the second classifier learns from
a different mix of customers.

How do two residuals give us uplift?
=====================================

Take 60 similar customers in the A and C groups. Of the 20 who
received A, 10 visited. Of the 40 controls, 8 visited. Each training
half has 5 visitors from A and 4 from C. A classifier that uses the
pooled visit rate predicts **9/30 = 0.30** for each customer in the
other half. Subtract what we expect from what we observe.

* The **outcome residual** is the visit indicator minus 0.30.
  Its average is 0.50 − 0.30 = **0.20** for A and
  0.20 − 0.30 = **−0.10** for C.
* The **assignment residual** is the email indicator minus ⅓.
  It is 1 − ⅓ = **⅔** for A and 0 − ⅓ = **−⅓** for C.

.. figure:: ../../_static/images/user_guide/r_learner.svg
    :name: r-learner-residuals
    :align: center
    :width: 520px
    :alt: From control to email A, the assignment residual increases by 1 and the mean outcome residual increases by 0.30. The slope is the estimated uplift.

The slope of this line is **0.30 / 1 = 0.30**. For these customers,
email A raises the estimated visit rate by 30 percentage points.
If 2 of the 20 customers who received B visited, the same calculation
gives 0.10 − 0.20 = **−0.10** for B. We would choose A for this group.
With more varied customers, the R-learner lets the slope depend on their
features.

Why does the regressor need weights?
=====================================

Call the two residuals :math:`u` and :math:`v`, respectively. For a
predicted uplift :math:`\tau(X)`, the **R-loss** adds up the squared
errors :math:`(u - v \tau(X))^2`. We can write each error as
:math:`v^2 (u/v - \tau(X))^2`. This gives us a regression target
of **u / v** and a sample weight of **v²** for each customer.

Take two customers who both visited. Both have an outcome residual
of 1 − 0.30 = 0.70.

* The visitor who received A has target 0.70 / ⅔ = **1.05**
  and weight **4/9**.
* The visitor in control has target 0.70 / (−⅓) = **−2.10**
  and weight **1/9**.

For the same outcome residual, a smaller absolute assignment residual
gives a larger target in magnitude and a smaller weight.
The regressor uses all visitors and non-visitors
in the pair. Choose a squared-error regressor whose ``fit`` accepts
``sample_weight``, such as ``LinearRegression``.

How do I fit the model?
========================

Give :doc:`RLearner </api/models/RLearner>`
the assignment probabilities for all groups. It computes each pair's
probabilities during fitting. The default control label is ``0``.
Here the control label is ``"C"``, so we pass it explicitly.

.. code-block:: python

    from sklearn.linear_model import LinearRegression, LogisticRegression
    from sklift.models import RLearner

    model = RLearner(
        LogisticRegression(), LinearRegression(), control="C",
        cv=2, random_state=42,
    )
    model.fit(X_train, y_train, treatment_train,
              propensity={"A": 0.25, "B": 0.25, "C": 0.50})
    uplift = model.predict(X_test)  # Columns follow model.treatment_labels_

The two columns of ``uplift`` give the effects of A and B relative to C.
With just one active treatment, ``predict`` still returns a matrix
of shape ``(n_samples, 1)``. Use ``uplift[:, 0]`` for a vector.

If allocations vary by customer, pass a DataFrame with one column
per group and one row per **training customer**, aligned with the
features. If the probabilities are unknown, omit ``propensity`` and
set ``propensity_estimator`` to a classifier with ``predict_proba``.
It learns the assignment within each pair on the same training folds
as the visit classifier.

Each group needs at least ``cv`` visitors and ``cv`` non-visitors.
For a causal interpretation, assignment must be random given the
recorded features and each group must be possible for every customer.
When one assignment is almost certain, the data give us little
information about the alternative. The learner does not clip probabilities.

How do I use a pipeline for the effect model?
==============================================

With scikit-learn's default settings, ``RLearner`` sends the weights
to the last step of the effect pipeline. With metadata routing enabled
(scikit-learn 1.4 or later), request the weights on the regressor and
decline them on the scaler.

.. code-block:: python

    from sklearn import config_context
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    with config_context(enable_metadata_routing=True):
        effect = make_pipeline(
            StandardScaler().set_fit_request(sample_weight=False),
            LinearRegression().set_fit_request(sample_weight=True),
        )
        model = RLearner(LogisticRegression(), effect, control="C", random_state=42)
        model.fit(X_train, y_train, treatment_train,
                  propensity={"A": 0.25, "B": 0.25, "C": 0.50})

With routing enabled, use a direct regressor or a pipeline ending in one.
A meta-estimator can send weights only to its scoring step. ``RLearner``
rejects a final estimator that routes metadata to other estimators because
it cannot verify that the training step receives the weights.

The learner computes these weights from the assignment residuals.
For new customers, the fitted regressors need only the features.
The :doc:`Hillstrom tutorial </tutorials/r-learner-weights>` shows
how the weights change when we pool two emails into a single treatment.
It also compares the R-, T- and DR-learners with a fixed email on a
randomized holdout. For doubly robust :doc:`policy evaluation <../metrics/policy>`,
it uses separate visit probabilities from the T-learner.

References
==========

Nie, X. and Wager, S. (2021).
`Quasi-oracle estimation of heterogeneous treatment effects <https://arxiv.org/abs/1712.04912>`_.
We apply the binary R-loss in equation (4) separately to each treatment
and control. See also the discussion of the binarized R-learner in
Appendix C of `Acharki et al. (2023) <https://proceedings.mlr.press/v202/acharki23a.html>`_.
