************************************
R-learner for one or more treatments
************************************

.. meta::
    :description:
        Learn how the R-learner estimates uplift from outcome and assignment
        residuals, with a worked example for two emails and a shared control.

Regular customers may visit a shop's website every week. How much
does sending an email increase the probability of a visit?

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

For features :math:`X`, let :math:`m(X)` be the predicted chance of a
visit and :math:`e(X)` the chance of receiving the email within the pair.
With visit indicator :math:`y` and email indicator :math:`W`, the residuals
are :math:`u = y - m(X)` and :math:`v = W - e(X)`.

For predicted uplift :math:`\tau(X)`, the **R-loss** adds up the squared
errors :math:`(u - v \tau(X))^2`. Writing each error as
:math:`v^2 (u/v - \tau(X))^2` gives a target of **u / v** and a sample
weight of **v²** for each customer.

Take two customers who both visited. Both have an outcome residual
of 1 − 0.30 = 0.70.

* The visitor who received A has target 0.70 / ⅔ = **1.05**
  and weight **4/9**.
* The visitor in control has target 0.70 / (−⅓) = **−2.10**
  and weight **1/9**.

For the same outcome residual, a smaller absolute assignment residual
gives a larger target in magnitude and a smaller weight.

Fit one regressor per email by minimizing weighted squared error over
all customers in the pair. For a new customer, each regressor needs
only the customer's features to predict the effect of its email relative
to no email.

.. figure:: ../../_static/images/user_guide/r_learner_workflow.svg
    :name: r-learner-workflow
    :align: center
    :alt: For each email and control pair, compute out-of-fold residuals u and v, fit a regressor to u/v with weights v² and predict uplift from new customer features.

.. _how-do-i-use-a-pipeline-for-the-effect-model:

How do I fit the model?
========================

Give :doc:`RLearner </api/models/RLearner>` the assignment probabilities
for all groups. It computes the probabilities within each pair.
If they are unknown, a second classifier can estimate them on the
same training folds as the visit classifier.

Here are the 80 customers from the example above. They all have the same feature value.

.. literalinclude:: ../../_examples/email_experiment.py
    :language: python
    :prepend: from sklearn.linear_model import LinearRegression, LogisticRegression
              from sklift.models import RLearner
    :append: model = RLearner(LogisticRegression(), LinearRegression(), control="C", random_state=42)
             model.fit(X_train, y_train, treatment_train, propensity=allocation)
             uplift = model.predict(X_test).round(2)  # [[0.30, -0.10]]

Use features measured before assignment. For a causal interpretation,
assignment must be random given those features and every option must
be possible. If one assignment is almost certain, we have little
evidence about the alternative.

For :ref:`spending <hillstrom-spend-models>`, a regressor predicts mean
spending within each pair. The outcome residual is in dollars and the
weight stays **v²**. Regression splits the folds by assignment alone and
needs at least ``cv`` rows per group. Classification needs at least ``cv``
rows of each outcome in each group.

The effect regressor must use the R-loss weights. The
:doc:`Hillstrom tutorial </tutorials/r-learner-weights>` shows how to
pass them through a pipeline and how they change when we pool both emails
into a single treatment.

References
==========

Nie, X. and Wager, S. (2021).
`Quasi-oracle estimation of heterogeneous treatment effects <https://arxiv.org/abs/1712.04912>`_.
We apply the binary R-loss in equation (4) separately to each treatment
and control. See also the discussion of the binarized R-learner in
Appendix C of `Acharki et al. (2023) <https://proceedings.mlr.press/v202/acharki23a.html>`_.
