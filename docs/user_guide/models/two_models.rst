.. _TwoModels:
.. _two-models-approaches:

***************************
T-learner (separate models)
***************************

.. meta::
    :description:
        A T-learner fits separate models for treatment and control. See how TLearner
        estimates uplift and how its dependent variants use one model's predictions in the
        other.

A coupon may attract occasional shoppers even if regular customers buy just as often
without it. A **T-learner** fits a separate model for each group, so the relationship
between past visits and purchases can differ across groups.

.. container:: learner-example learner-t

    .. carousel::
        :local:

        .. _t-learner-step-1:

        Which groups should we compare?
        ================================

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

        .. _t-learner-step-2:

        Which rows train each tree?
        ================================

        Train one decision tree per group. Each tree learns to predict visits from
        customer history using only its own group.

        .. container:: lesson-plate lesson-flow

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Training rows
                  - Model
                  - Visit chance
                * - **C** · 40
                  - Tree C
                  - 8 / 40 = **20%**
                * - **A** · 20
                  - Tree A
                  - 10 / 20 = **50%**
                * - **B** · 20
                  - Tree B
                  - 2 / 20 = **10%**

        All histories are the same, so each tree predicts its group’s visit rate. The B
        model has only two visits to learn from. Its estimate can change a lot with a few
        more visits.

        .. _t-learner-step-3:

        What do the three models predict?
        ==================================

        Give the same new customer’s history to all three trees. Use the prediction from
        tree C as the baseline for both emails.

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

        An extra email needs one more tree. With a numeric outcome such as spending,
        subtract predicted amounts in the same way. The result is then in money.

        .. _t-learner-step-4:

        How reliable are the two differences?
        ======================================

        Each estimate combines the errors of two models. The control tree gets the rate
        right. Tree A is five percentage points too high. Tree B is five points too low.

        .. container:: lesson-plate lesson-result

            .. image:: ../../_static/images/user_guide/lessons/visit-effects.svg
                :alt: Estimated and true uplift in percentage points. A versus C, +30 estimated and +25 true. B versus C, −10 estimated and −5 true.

            Uplift in percentage points. We assume true visit chances of 20% for C, 45% for A and 15% for B. The models never see them.

        At equal cost, choose the **10% coupon** for more visits. Sample rates
        vary by chance. An average effect cannot tell us who would have visited
        anyway.

Now switch from visits to purchases and compare one coupon with no coupon.

Two independent models
==========================

**Fit.** Train one model on customers assigned a coupon and another on controls.
Each model needs enough data on customers like those you want to score.

**Predict.** Give both models the same pre-treatment features. Subtract the control
prediction from the treatment prediction. For classifiers, use purchase probabilities.
For regressors, the difference is in the units of the outcome, such as money spent.

.. math::
    \hat{\tau}(x) = \hat{m}_1(x) - \hat{m}_0(x)

.. image:: ../../_static/images/TwoModels_vanila.png
    :align: center
    :alt: The T-learner fits one model on treated customers and one on controls.

Both models learn to predict purchases. A small effect can be hard to detect if
their prediction errors are large compared with the difference. Check the
`calibration of both classifiers <https://scikit-learn.org/stable/modules/calibration.html>`_.

:doc:`TLearner </api/models/TLearner>` fits independent models by default. See the
:ref:`model inputs example <model-inputs>` for the coupon experiment.

Two dependent models
========================

With one treatment, **dependent data representation (DDR)** lets the second model
use the first model's prediction as an extra feature. For example, how likely a
customer is to buy without a coupon can help predict how they respond to one.

**Fit.** Train the control model first. Predict the control outcome for each treated
customer and add it to their features. Fit the treatment model on these extended
features.

**Predict.** Run the control model on new customers. Pass its prediction to the
treatment model along with their original features, then subtract the control prediction.

.. math::
    \hat{\tau}(x) = \hat{m}_1(x, \hat{m}_0(x)) - \hat{m}_0(x)

.. image:: ../../_static/images/TwoModels_ddr_control.png
    :align: center
    :alt: The treatment model uses the control model's prediction as an extra feature.

You can also fit the treatment model first. In either order, uplift is the
treatment prediction minus the control prediction.

.. Keep this heading distinct from the one in solo_model in the single-page archive.
.. |multiple-treatments-independent| replace:: Multiple treatments

|multiple-treatments-independent|
=================================

For two offers A and B and control C, train three independent models. Apply all
three to each customer. Subtract the prediction for C from each of the other two
predictions. If one group is small, consider an :doc:`S-learner <solo_model>` to
share information across groups.

.. image:: ../../_static/images/TwoModels_multiple_treatments.png
    :align: center
    :alt: Train separate models for A, B and control C. For each customer, subtract the same control prediction from the predictions for A and B.

.. _two-models-migration:
.. _migrating-from-twomodels:

We called our original T-learner ``TwoModels`` because it fit one model for the
treatment group and one for the control group. That name no longer fits the
example above, where two offers and a control group require three models.
In scikit-uplift 0.8.0, we introduced ``TLearner`` to match the name used in
the causal inference literature.

:ref:`Migrating from TwoModels to TLearner <migrate-to-tlearner>`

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
