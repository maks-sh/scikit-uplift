*********************************
X-learner for multiple treatments
*********************************

.. meta::
    :description:
        Learn how the X-learner estimates uplift from two groups, combines
        the estimates and compares several treatments with one control.

A shop sends email A to a quarter of its customers, email B to another
quarter and no email to the remaining half (control C). How can the
shop use the larger control group to learn which email to send?

The **X-learner** estimates the effect of A twice, once from customers
who received A and once from customers who received no email. It then
combines the estimates. It repeats the same steps for B, using the same
control customers.

.. container:: learner-example learner-x

    .. carousel::
        :local:

        .. _x-learner-step-1:

        Can one group fill a gap in another?
        =====================================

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

        .. _x-learner-step-2:

        Predict the missing outcome
        ================================

        Train one visit model per group as in the T-learner. Here each learns its group’s
        visit rate. Apply the A model to C and the C model to A.

        .. container:: lesson-plate lesson-impute

            .. image:: ../../_static/images/user_guide/lessons/cross-prediction.svg
                :alt: Model C trained on 40 controls predicts 0.20 for each of 20 in A. Model A trained on 20 recipients predicts 0.50 for each of 40 controls.

        The A model estimates how often customers like those in C would visit with email
        A. We still cannot see what any one customer would have done.

        .. _x-learner-step-3:

        Turn two visits into training targets
        ======================================

        Take two different visitors. Use the observed visit (1) for the assigned option
        and the other model’s prediction for the missing option. Always subtract C from A.

        .. container:: lesson-plate lesson-calc

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Visitor
                  - A − C
                  - Target
                * - **C**
                  - 0.50 − 1
                  - **−0.50**
                * - **A**
                  - 1 − 0.20
                  - **+0.80**

            For a non-visitor, replace 1 with 0.

        A target is a number the next model will learn to predict. A negative value on one
        row does not show that this person was harmed.

        .. _x-learner-step-4:

        Learn the effect from each side
        ================================

        Fit one regression model to all C targets and another to all A targets. Each
        learns the mean target for customers with the same history.

        .. container:: lesson-plate lesson-calc

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Model
                  - Mean target
                  - Effect
                * - C rows
                  - 0.50 − 8 / 40
                  - **+0.30**
                * - A rows
                  - 10 / 20 − 0.20
                  - **+0.30**

        Both models estimate A versus C. They agree here because every history is the same
        and our visit models reproduce the sample rates. With more varied histories, the
        estimates can differ.

        .. _x-learner-step-5:

        Combine the two predictions
        ================================

        For a new customer, weight the estimate from C rows by the chance of A
        in this pair, 25% / (25% + 50%) = ⅓. Give the estimate from A rows the
        remaining ⅔.

        .. container:: lesson-plate lesson-weight

            .. list-table::
                :widths: auto
                :stub-columns: 1
                :header-rows: 1

                * - Trained on
                  - Weight × estimate
                  - Contribution
                * - C rows
                  - ⅓ × 0.30
                  - **+0.10**
                * - A rows
                  - ⅔ × 0.30
                  - **+0.20**

            Combined uplift for A = 0.10 + 0.20 = **0.30**.

        Why give A rows more weight? Their targets use the larger control group’s visit
        model, which may be more accurate. This weighting rule can help when group sizes
        differ.

        .. _x-learner-step-6:

        Reuse the control model for B
        ================================

        For B versus C, both estimates give 0.10 − 0.20 = −0.10. Two emails need
        three visit models and four effect models. For spending, use regressors
        to predict mean amounts.

        .. container:: lesson-plate lesson-result

            .. image:: ../../_static/images/user_guide/lessons/visit-effects.svg
                :alt: Estimated and true uplift in percentage points. A versus C, +30 estimated and +25 true. B versus C, −10 estimated and −5 true.

            Uplift in percentage points. We assume true visit chances of 20% for C, 45% for A and 15% for B. The models never see them.

        At equal cost, choose the **10% coupon** for more visits. Sample rates
        vary by chance. An average effect cannot tell us who would have visited
        anyway.

The next example uses customers with different histories. Its predictions can differ from the group rates above.

Where do the two estimates come from?
=====================================

Start as in a :doc:`T-learner <two_models>`. Fit one classifier per group
to predict the chance of a visit. Each customer gives us one observed
outcome, either a visit (1) or no visit (0). To compare A with C, use
the classifier from the **other group** to fill in the missing outcome.

* A customer received A and visited. The control model gives them a
  0.2 chance of visiting without an email. The training target on this
  row is **1 − 0.2 = 0.8**.
* A customer received no email and visited. The model for A gives them
  a 0.6 chance of visiting with A. The target is **0.6 − 1 = −0.4**.

Both differences measure the change from no email to A. A single target
is noisy. Fit a regressor in each group to learn the average difference
for customers with similar features.

.. figure:: ../../_static/images/user_guide/x_learner.svg
    :name: x-learner-imputation
    :align: center
    :width: 520px
    :alt: The model trained on A predicts visits for controls and the control model predicts visits for A recipients. Each group trains its own uplift regressor.

For B, reuse the control classifier and make new targets. If the model
for B predicts 0.4 for the same control customer, their target for B is
**0.4 − 1 = −0.6**. With two emails we fit three visit classifiers and
four uplift regressors. Each pair of regressors uses only the rows
for that email and control.

How much weight does each estimate get?
=======================================

For a new customer, both regressors predict the effect of A. The one
trained on **control rows** gets the probability of A within the pair,
0.25 / (0.25 + 0.50) = **⅓**. The one trained on **A rows** gets the
remaining **⅔**. We leave B out of this calculation.

Why does the smaller group get more weight here? The targets on A rows
use predictions from the control classifier. With more customers to
learn from, that classifier may estimate the missing outcomes more
accurately. This can help when group sizes differ and uplift follows
a simpler pattern than the visit probabilities.

Suppose the two regressors predict increases of 3 and 9 percentage
points on the same customer. The combined estimate for A is
**⅓ × 3 + ⅔ × 9 = 7 percentage points**. Compute the estimate for B
in the same way. If it is negative, a rule that chooses the largest
positive uplift will send A.

Which probabilities should I supply?
=====================================

The weights depend on how the shop assigns emails. If every customer
has the same chances, give :doc:`XLearner </api/models/XLearner>`
the experiment's allocation, including control, during training.

Try the :doc:`R-learner example <r_learner>` with 80 customers who all have the same feature value.

.. literalinclude:: ../../_examples/email_experiment.py
    :language: python
    :prepend: from sklearn.linear_model import LinearRegression, LogisticRegression
              from sklift.models import XLearner
    :append: model = XLearner(LogisticRegression(), LinearRegression(), control="C")
             model.fit(X_train, y_train, treatment_train, propensity=allocation)
             uplift = model.predict(X_test).round(2)  # [[0.30, -0.10]]

If probabilities vary by customer, omit ``propensity`` in ``fit``. At prediction
time, pass a DataFrame with one column per group, including control, to
``model.predict(X_test, propensity=p_test)``. For :doc:`cross-validation
<../metrics/validation>`, supply the probabilities for each held-out fold.
``make_policy_scorer`` calls ``predict(X)`` without them. If probabilities
are unknown, a classifier can learn them from pre-assignment features.

For a causal interpretation, assignment must be random given the
pre-assignment features, and every customer must have a chance of
receiving each option. If very few customers receive B, the visit
model for B may be unreliable even with a large control group.

For :ref:`spending <hillstrom-spend-models>`, fit a regressor in each
group. If a customer spent $10 after receiving A and the control model
predicts $7, the target is **$3**. The same assignment probabilities
weight the two effect estimates. Regression needs at least one row per
group. Classification needs both outcomes in each group.

The :doc:`Hillstrom tutorial </tutorials/x-learner-hillstrom>` compares
the X-, T- and :doc:`DR-learners <dr_learner>` on the same test customers.

References
==========

Künzel, S. R., Sekhon, J. S., Bickel, P. J. and Yu, B. (2019).
`Meta-learners for estimating heterogeneous treatment effects using machine learning <https://arxiv.org/abs/1706.03461>`_.
We apply Algorithm 3 separately to each treatment and the shared control.
