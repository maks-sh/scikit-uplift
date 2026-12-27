**********************************
DR-learner for multiple treatments
**********************************

.. meta::
    :description:
        Learn how the DR-learner uses prediction errors and assignment
        probabilities to estimate uplift for several treatments against one control.

A customer visits a shop's website without receiving an email. What can
that visit teach us about two emails the shop could have sent?

A :doc:`T-learner <two_models>` predicts the chance of a visit with email A,
with email B and with no email (control C). The **doubly robust learner**
(DR-learner) also uses the gap between what the model predicted and what
actually happened.

How does cross-fitting work?
============================

You need **one training set**. Suppose we have 1,000 training customers
from one experiment. Split them into two folds of 500. Each fold contains
customers who received A, customers who received B and controls (C).
The number of folds is independent of the number of treatments.

Fit one visit model per group on fold 1. For each customer in fold 2,
predict the chance of a visit under A, B and C. Swap the folds for the
second pass. Each customer's predictions now come from models trained
on other customers.

.. figure:: ../../_static/images/user_guide/dr_cross_fitting.svg
    :name: dr-cross-fitting
    :align: center
    :width: 520px
    :alt: The folds swap roles to build two target columns, one for each uplift regressor.

One visit, two training targets
===============================

Suppose the shop randomly assigns half its customers to C, a quarter
to A and a quarter to B. For one customer in fold 2, the models fitted
on fold 1 predict visit probabilities of **0.6 under A**, **0.4 under B**
and **0.2 under C**.

We observed a visit (1) under C. The prediction error is 1 − 0.2 = 0.8.
Only half the customers give us an observation under C, so we divide
the error by 0.5. The corrected control score is **0.2 + 0.8 / 0.5 = 1.8**.
This weighted score can exceed 1.

We only correct the score for the assigned action. Both emails share
the same control, so this correction changes **both** training targets.

* A − C gives 0.6 − 1.8 = **−1.2**.
* B − C gives 0.4 − 1.8 = **−1.4**.

Now take another customer with the same predictions who received A and
visited. Only A changes, to 0.6 + (1 − 0.6) / 0.25 = **2.2**. The targets
are **2.0** for A and **0.2** for B.

After both passes, fit one regressor to the A − C targets and another to
the B − C targets, using the features of all 1,000 customers for each fit.
Each regressor learns the average effect for customers with similar features.

Predicting uplift for new customers
===================================

For a new customer, :doc:`DRLearner </api/models/DRLearner>` uses only
the two fitted regressors. Each predicts how much sending its email
changes the customer's chance of visiting compared with sending no email.

.. figure:: ../../_static/images/user_guide/dr_predict.svg
    :name: dr-prediction
    :align: center
    :width: 520px
    :alt: Both fitted models predict from the full test matrix, giving uplift for A versus C and B versus C.

Try the :doc:`R-learner example <r_learner>` with 80 customers who all have the same feature value.

.. literalinclude:: ../../_examples/email_experiment.py
    :language: python
    :prepend: from sklearn.linear_model import LinearRegression, LogisticRegression
              from sklift.models import DRLearner
    :append: model = DRLearner(LogisticRegression(), LinearRegression(), control="C", random_state=42)
             model.fit(X_train, y_train, treatment_train, propensity=allocation)
             uplift = model.predict(X_test).round(2)  # [[0.30, -0.10]]

Which data do we need?
======================

Use one row per customer and features measured before assignment.
For classification, each group needs at least ``cv`` visitors and ``cv``
non-visitors. The split keeps their proportions similar across folds.
For regression, the split balances assignments alone and each group
needs at least ``cv`` observations.

For :ref:`spending <hillstrom-spend-models>`, each group model predicts
mean spending. As above, half the customers are in the control group.
If a control customer spent $10 and the model predicted $7, the
corrected control score is **$7 + ($10 − $7) / 0.5 = $13**.
Subtract this score from each predicted email amount to get the two
training targets in dollars.

Use the experiment's assignment probabilities when available. Otherwise,
estimate them within each training fold. Fit any preprocessing that
uses outcomes, such as feature selection, within that fold too.

Why hold out the whole fold?
=============================

Consider one email (T) and a control (C) with ``cv=3``. After splitting,
call the control rows in fold 1 **C1** and the email rows **T1**.
The same naming rule applies to folds 2 and 3.

.. list-table::
    :header-rows: 1

    * - Held-out rows
      - Rows available for training
    * - C1, T1
      - C2, C3, T2, T3
    * - C2, T2
      - C1, C3, T1, T3
    * - C3, T3
      - C1, C2, T1, T2

To predict for T3, fit the control model on C1 and C2, the email model
on T1 and T2, and the assignment model, if needed, on all four blocks.

Why leave out C3 too? Adding C3 only for predictions on T3 would make
the choice of control model depend on who received the email. Holding
out the whole fold leaves fewer training rows per prediction, but
everyone in that fold gets predictions from the same fitted models.

C3 helps train the models for folds 1 and 2. Each C3 customer also gets
predictions from the third pass. We combine them with the observed
outcome to form a training target (a **pseudo-outcome**) for the
final effect regressor.

Why doubly robust?
==================

Suppose assignment is random given the recorded features and every
action is possible. For customers with the same features, the expected
target equals the average effect if either the visit probabilities or
the assignment probabilities are correct. The regressors still have
to learn those averages.

Very small assignment probabilities can still make the correction
large and the estimates noisy. To compare policies on an independent
test set, doubly robust :doc:`policy evaluation <../metrics/policy>`
also needs separate visit probabilities for each option. See the
:doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`.

References
==========

1️⃣ Acharki, Naoufal & Lugo, Ramiro & Bertoncello, Antoine & Garnier, Josselin. (2023). `Comparison of meta-learners for estimating multi-valued treatment heterogeneous effects <https://proceedings.mlr.press/v202/acharki23a.html>`_. Proceedings of the 40th International Conference on Machine Learning, PMLR 202:91–132.

We use the DR targets from Section 4.2 with cross-fitting. The paper
fits the first stage on the full sample.
