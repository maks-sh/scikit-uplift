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

Fit a visit model for each group on fold 1. Use those models to build
two training targets for each customer in fold 2, one for A − C and one
for B − C. Then swap the folds. Each customer now has a pair of targets
built with models that never saw that customer's visit.

.. figure:: ../../_static/images/user_guide/dr_cross_fitting.svg
    :align: center
    :width: 500px
    :alt: Split one training set into two folds of 500. Fit visit models on each fold to build DR targets for the other. Fit both uplift regressors on all 1,000 rows. For a new customer, pass only their features to the two regressors.

    Combine the two halves. Fit one regressor to all 1,000 targets for
    A − C and another to all 1,000 targets for B − C.

The visit models have finished their job. To predict uplift, you only
need the new customer's features. Their assignment and visit can still
be unknown. A separate test set is for evaluating the policy and plays
no part in fitting the learner.

One visit, two training targets
===============================

Suppose the shop randomly assigns half its customers to C, a quarter
to A and a quarter to B. For our customer, the model predicts a visit
probability of **0.2 under C**, **0.6 under A** and **0.4 under B**.

We observed a visit (1) under C. The prediction error is 1 − 0.2 = 0.8.
Only half the customers give us an observation under C, so we divide
the error by 0.5. The corrected control score is **0.2 + 0.8 / 0.5 = 1.8**.

We only correct the score for the assigned action. Both emails share
the same control, so this correction changes **both** training targets.

* A − C gives 0.6 − 1.8 = **−1.2**.
* B − C gives 0.4 − 1.8 = **−1.4**.

Now take another customer with the same predictions who received A and
visited. Only A changes, to 0.6 + (1 − 0.6) / 0.25 = **2.2**. The targets
are **2.0** for A and **0.2** for B.

A target can exceed one in magnitude because it measures a weighted
difference. One regressor per email learns the average target for
customers with similar features.

Which data do we need?
======================

Use one row per customer and features measured before assignment.
For two folds, each group needs at least two visitors and two
non-visitors. The split keeps their proportions similar across folds.

Use the experiment's assignment probabilities when known. Otherwise,
a classifier estimates them inside the same training folds. Each action
must be possible for each customer. Very small probabilities can produce
large corrections. The learner does not clip them.

Why doubly robust?
==================

Suppose assignment is random given the recorded features and every
action is possible. For customers with the same features, the expected
target equals the average effect if either the visit probabilities or
the assignment probabilities are correct. The regressors still have
to learn those averages.

:doc:`MultiTreatmentDRLearner </api/models/MultiTreatmentDRLearner>`
predicts uplift for each email. A doubly robust
:doc:`evaluation of a fixed policy <../metrics/policy>` also needs
separate predictions of visit probabilities on an independent test
set. See how the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`
compares policies on the same test customers.

References
==========

Acharki et al. (2023), `Comparison of meta-learners for estimating
multi-valued treatment heterogeneous effects
<https://proceedings.mlr.press/v202/acharki23a.html>`_, Section 4.2.
We use their DR targets with cross-fitting. The paper fits the first
stage on the full sample.
