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

A target can exceed one in magnitude because it measures a weighted difference.
After both passes, fit one regressor to the A − C targets and another to
the B − C targets, using the features of all 1,000 customers for each fit.
Each regressor learns the average effect for customers with similar features.

Predicting uplift for new customers
===================================

Pass the new customers' features (``X_test``) to the fitted learner.
Each regressor predicts one uplift value per customer. The two columns
estimate the changes in visit probability for email A and email B,
each compared with sending no email.

By default, ``DRLearner`` uses ``control=0``. For the email example, pass
``control="C"``. The columns of ``model.predict(X_test)`` follow
``treatment_labels_`` order. With just one email and a control group, the
result still has shape ``(n_samples, 1)``. Use ``model.predict(X_test)[:, 0]``
for a one-dimensional array.

.. figure:: ../../_static/images/user_guide/dr_predict.svg
    :name: dr-prediction
    :align: center
    :width: 520px
    :alt: Both fitted models predict from the full test matrix, giving uplift for A versus C and B versus C.

To evaluate a policy, apply it to held-out test customers and compare
its choices with their recorded assignments and outcomes. None of these
customers was used to fit the learner.

Which data do we need?
======================

Use one row per customer and features measured before assignment.
Each group needs at least one visitor and one non-visitor per fold.
The split keeps their proportions similar across folds.

Two folds are the default and the minimum. With five folds, we fit visit models on
800 customers and predict on the other 200 in each pass. Each group needs
at least five visitors and five non-visitors for that split.

If preprocessing uses outcomes, for example to select features, put
that step inside the visit model's pipeline so it is fitted anew within
each training fold.

Pass known assignment probabilities to ``fit`` as ``propensity``.
If they are unknown, set ``propensity_estimator`` to a classifier with
``predict_proba`` when creating ``DRLearner``. It estimates the probabilities
within each training fold. Each action must be possible for each customer.
Very small probabilities can produce large corrections. The learner does not clip them.

Why doubly robust?
==================

Suppose assignment is random given the recorded features and every
action is possible. For customers with the same features, the expected
target equals the average effect if either the visit probabilities or
the assignment probabilities are correct. The regressors still have
to learn those averages.

:doc:`DRLearner </api/models/DRLearner>`
predicts uplift for each email. A doubly robust
:doc:`evaluation of a fixed policy <../metrics/policy>` also needs
separate predictions of visit probabilities on an independent test
set. See how the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`
compares policies on the same test customers.

References
==========

1️⃣ Acharki, Naoufal & Lugo, Ramiro & Bertoncello, Antoine & Garnier, Josselin. (2023). `Comparison of meta-learners for estimating multi-valued treatment heterogeneous effects <https://proceedings.mlr.press/v202/acharki23a.html>`_. Proceedings of the 40th International Conference on Machine Learning, PMLR 202:91–132.

We use the DR targets from Section 4.2 with cross-fitting. The paper
fits the first stage on the full sample.
