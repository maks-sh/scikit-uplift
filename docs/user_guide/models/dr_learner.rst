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

.. container:: learner-example learner-dr

    .. carousel::
        :local:

        .. _dr-learner-step-1:

        What can a single visit tell us?
        =================================

        Which coupon brings more visitors in seven days? In this synthetic
        trial, 80 customers are randomly assigned to no email (C, 50% chance),
        10% off (A, 25%) or 5% off (B, 25%).

        .. container:: lesson-plate lesson-sample

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Assignment
                  - Visits
                  - Visit rate
                * - **C** · No email
                  - 8 / 40
                  - 20%
                * - **A** · 10% off
                  - 10 / 20
                  - 50%
                * - **B** · 5% off
                  - 2 / 20
                  - 10%

            One dot per customer. Filled dots show who visited.

        All customers have the same recorded history before assignment. For
        each, we see one outcome under the assigned option, a visit (1) or no
        visit (0).

        .. _dr-learner-step-2:

        Predict all three options for each row
        =======================================

        Split the 80 rows into two halves. Each has 20 controls, 10 in A and 10 in B.
        Train one visit model per group on one half. Predict all three visit chances for
        the other half, then swap.

        .. container:: lesson-plate lesson-cross

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Train → predict
                  - C
                  - A
                  - B
                * - Half 1 → 2
                  - 0.20
                  - 0.50
                  - 0.10
                * - Half 2 → 1
                  - 0.20
                  - 0.50
                  - 0.10

            Each half has 4 visitors in C, 5 in A and 1 in B.

        This is **cross-fitting**. All three models leave out the same half
        before predicting for it. In this visit example, each half needs
        visitors and non-visitors in each group.

        .. _dr-learner-step-3:

        Correct the score for a control visitor
        ========================================

        A customer in C visited. The prediction missed by 1 − 0.20 = 0.80. Only half the
        customers show us a control outcome. Divide this error by 0.50 and add it to the C
        prediction.

        .. container:: lesson-plate lesson-calc

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Score
                  - Calculation
                  - Value
                * - **C**
                  - 0.20 + 0.80 / 0.50
                  - **1.80**
                * - **A** − C
                  - 0.50 − 1.80
                  - **−1.30**
                * - **B** − C
                  - 0.10 − 1.80
                  - **−1.70**

        Correct only C. Subtract its score from A and B to get two training targets. These
        numbers can fall outside 0 to 1.

        .. _dr-learner-step-4:

        What if the visitor received A?
        ================================

        Now take a different visitor, assigned A. Use A’s probability in the full
        experiment, 0.25. Correct only A. The scores for C and B stay at 0.20 and 0.10.

        .. container:: lesson-plate lesson-calc

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Score
                  - Calculation
                  - Value
                * - **A**
                  - 0.50 + (1 − 0.50) / 0.25
                  - **2.50**
                * - **A** − C
                  - 2.50 − 0.20
                  - **+2.30**
                * - **B** − C
                  - 0.10 − 0.20
                  - **−0.10**

        Each row provides two targets. Do the same for B recipients. For anyone who did
        not visit, use 0 as the outcome.

        .. _dr-learner-step-5:

        Learn from all 80 customers
        ================================

        Train one regression model per email. Each learns to predict its target from
        customer history. Here all histories match, so each prediction is the mean of its
        target column.

        .. container:: lesson-plate lesson-flow

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Training data
                  - Target
                  - Mean
                * - All 80 rows
                  - A − C
                  - **+0.30**
                * - All 80 rows
                  - B − C
                  - **−0.10**

            Within each group the positive and negative corrections cancel here.

        For a new customer, only these two effect models are needed. Each predicts an
        average change in visit probability for customers with that history.

        .. _dr-learner-step-6:

        What does “doubly robust” mean?
        ================================

        Assume well-defined options, no spillovers, no unmeasured confounding given the
        recorded history, and a positive chance of each option. Then either condition
        below is enough.

        .. container:: lesson-plate lesson-either

            .. list-table::
                :widths: auto
                :stub-columns: 1

                * - Correct visit probabilities for the email and control
                  - In the population, errors average to zero for each history and group.
                * - Correct assignment probabilities
                  - On average, the weighted errors correct a biased visit prediction.

        In either case, the expected target for a given history equals the average effect
        for that history. Small assignment probabilities can amplify noise, and the final
        model can still make errors.

        .. _dr-learner-step-7:

        Check the DR predictions
        ================================

        The assignment probabilities are known in this experiment. Even so, a sample of 80
        customers gives noisy estimates. A doubly robust model can still miss the true
        effects.

        .. container:: lesson-plate lesson-result

            .. image:: ../../_static/images/user_guide/lessons/visit-effects.svg
                :alt: Estimated and true uplift in percentage points. A versus C, +30 estimated and +25 true. B versus C, −10 estimated and −5 true.

            Uplift in percentage points. We assume true visit chances of 20% for C, 45% for A and 15% for B. The models never see them.

        At equal cost, choose the **10% coupon** for more visits. Sample rates
        vary by chance. An average effect cannot tell us who would have visited
        anyway.

Now consider a larger experiment with different customer histories and visit predictions.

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
