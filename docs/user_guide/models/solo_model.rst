.. _SoloModel:
.. _single-model-approaches:

************************
S-learner (single model)
************************

.. meta::
    :description:
        An S-learner predicts a customer's outcome with and without treatment. See how
        SLearner estimates uplift from the difference between those predictions.

Would a coupon change a customer's decision to buy? An **S-learner** estimates the
chance of a purchase with and without the coupon using a single model. Sharing data
across groups helps when one group is small, but the model may ignore a weak
treatment signal.

.. container:: learner-example learner-s

    .. carousel::
        :local:

        .. _s-learner-step-1:

        How can one model compare emails?
        ==================================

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

        .. _s-learner-step-2:

        Teach one model about all three options
        ========================================

        Train one decision tree to predict visits from history and two flags. A flag is 1
        if the shop assigned that email and 0 otherwise.

        .. container:: lesson-plate lesson-flags

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Rows
                  - A flag
                  - B flag
                  - Visits
                * - **C** · 40
                  - 0
                  - 0
                  - 8 / 40
                * - **A** · 20
                  - 1
                  - 0
                  - 10 / 20
                * - **B** · 20
                  - 0
                  - 1
                  - 2 / 20

            All 80 rows train the same tree.

        This tree uses both flags to separate the groups. It predicts the visit rate in
        each group. For spending, we could use a regression tree to predict the mean
        amount instead.

        .. _s-learner-step-3:

        What changes for the same customer?
        ====================================

        Keep a new customer’s history fixed. Run the same tree three times. Change only
        the flags, starting with both set to zero for control.

        .. container:: lesson-plate lesson-compare

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Email
                  - Visit chance − control
                  - Uplift
                * - **A**
                  - 50% − 20%
                  - **+30**
                * - **B**
                  - 10% − 20%
                  - **−10**

            Uplift is the change in visit probability, in percentage points.

        If the model ignores both flags, all three predictions are identical. It would
        estimate zero uplift even if an email really helped.

        .. _s-learner-step-4:

        How close is the tree to the truth?
        ====================================

        We know the true effects in this example. For A the true change is 45% − 20% = 25
        percentage points.

        .. container:: lesson-plate lesson-result

            .. image:: ../../_static/images/user_guide/lessons/visit-effects.svg
                :alt: Estimated and true uplift in percentage points. A versus C, +30 estimated and +25 true. B versus C, −10 estimated and −5 true.

            Uplift in percentage points. We assume true visit chances of 20% for C, 45% for A and 15% for B. The models never see them.

        At equal cost, choose the **10% coupon** for more visits. Sample rates
        vary by chance. An average effect cannot tell us who would have visited
        anyway.

Now switch from visits to purchases and compare one coupon with no coupon.

Single model with treatment as feature
========================================

**Fit.** Pool both groups. Use the customer's pre-treatment features :math:`X` and
a flag :math:`W` (1 for a coupon, 0 for control) to predict the outcome :math:`Y`.
In a randomized experiment, customers with similar features should have a chance
of receiving either assignment.

**Predict.** Keep the features fixed and change only the flag. Subtract the control
prediction from the treatment prediction. If the predicted probabilities are 20% with
a coupon and 15% without, the estimated uplift is 5 percentage points.

.. math::
    \hat{\tau}(x) = \hat{m}(x, 1) - \hat{m}(x, 0)

.. image:: ../../_static/images/SoloModel.png
    :align: center
    :alt: The S-learner changes the treatment flag and subtracts the two predictions.

:doc:`SLearner </api/models/SLearner>` adds the flag for you. Pass the assignments
separately from the features as in the :ref:`model inputs example <model-inputs>`.

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklift.models import SLearner

    model = SLearner(LogisticRegression()).fit(X, y, treatment)
    uplift = model.predict(X_test)[:, 0]

.. _treatment-interaction:

Single model with treatment interactions
========================================

With a flag alone, a linear regression gives everyone the same treatment effect.
In logistic regression, the change is constant on the log-odds scale. To let each
feature have a different coefficient in each group, use ``method="treatment_interaction"``
with numeric features. ``SLearner`` multiplies each feature by the flag and adds
the products automatically. They are zero for controls and equal the original
features for treated customers.

.. image:: ../../_static/images/SoloModel_treatment_intercation.png
    :align: center
    :alt: The S-learner adds products of the features and the treatment flag.

.. _multiple-treatments:

Single model with multiple treatments
=====================================

For two offers A and B, train on two flags. Control customers have (0, 0), A has
(1, 0) and B has (0, 1). Predict all three outcomes for each customer and compare
each offer with the same control prediction. A regressor can estimate changes in
spending in the same way.

.. image:: ../../_static/images/SoloModel_multiple_treatments.png
    :align: center
    :alt: One model uses flags (0, 0) for control, (1, 0) for A and (0, 1) for B. Both uplift estimates use the same control prediction.

.. _solo-model-migration:
.. _migrating-from-solomodel:

In older scikit-uplift examples, you may see our original S-learner, ``SoloModel``.
In 0.8.0, we introduced ``SLearner`` to match the name used in the causal inference
literature. It still fits a single model, even when you compare several offers.

:ref:`Migrating from SoloModel to SLearner <migrate-to-slearner>`

References
==========

1️⃣ Lo, Victor. (2002). The True Lift Model - A Novel Data Mining Approach to Response Modeling in Database Marketing. SIGKDD Explorations. 4. 78-86.

.. _examples-using-sklift-models-solomodel:

Examples
========

:doc:`Which customers should receive an SMS? </tutorials/retailhero-uplift-models>` · :doc:`Russian version </tutorials/retailhero-uplift-models-ru>`
    Compare how SLearner and four other models rank customers by predicted uplift in the X5
    RetailHero campaign.

:doc:`How does each email affect website visits? </tutorials/multi-treatment-uplift>`
    Fit one model to all three groups in the Hillstrom experiment and compare each email with no
    email.

:doc:`What explains one customer’s uplift prediction? </tutorials/uplift-model-shap-values>`
    Use SHAP to see how much past spending and other features contribute to the uplift predicted by
    SLearner.
