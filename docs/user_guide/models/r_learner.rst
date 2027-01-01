.. _#r-learner-for-one-or-more-treatments:

R-learner
*********

The **R-learner** estimates uplift from two residuals. The **outcome residual** is the observed visit indicator minus the predicted chance of a visit. The **assignment residual** is the email flag minus the chance of being assigned an email.

The :doc:`X-learner <x_learner>` builds its targets using predictions from the opposite group. The R-learner asks how the two residuals vary together for similar customers. Its name refers to Robinson’s transformation and regularization.

.. _#what-is-a-residual:

What is a residual?
===================

In the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>`, compare Mens E-Mail with No E-Mail and record whether each customer visited within 14 days. We’ll use illustrative predictions and assume equal assignment probabilities within this pair.

.. image:: ../../_static/images/user_guide/models/rlearn57_visit.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: A visit minus a 14% prediction gives a residual of 0.86.

The 14% prediction :math:`m(x)` averages over both groups for customers with these features. It includes customers who received an email. If this customer had not visited, the residual would be :math:`0-0.14=-0.14`.

.. _#r_learner-how-it-works:

How does the R-learner work?
============================

Write :math:`\widetilde Y=Y-m(X)` for the visit residual and :math:`\widetilde W=W-e(X)` for the assignment residual. The :ref:`propensity score <#how-much-weight-does-each-estimate-get>` :math:`e(X)` is the chance of receiving the email. How much does the first residual change with the second?

.. carousel::
   :local:

   .. _#r57-0:
   .. _#how-likely-is-a-visit:
   .. _#r-learner-step-1:

   1. Start with both groups
   -------------------------

   Keep the email and control rows together. We’ll follow four customers from a larger training set. With a visit classifier and ``cv=2``, ``RLearner`` needs at least two visitors and two non-visitors in each group.

   .. image:: ../../_static/images/user_guide/models/rlearn57_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Four rows align features X, assignments W = (1, 0, 0, 1) and visits Y = (1, 0, 1, 0).

   .. _#r57-1:
   .. _#predict-visits-without-using-the-email:
   .. _#r-learner-step-2:

   2. Predict visits from features alone
   -------------------------------------

   A classifier that has seen a customer’s visit can memorize it, leaving almost no residual. Use :ref:`cross-fitting <#cross-fitting>`. Fit the visit model without the email flag on one fold, predict on the other, then swap folds.

   .. image:: ../../_static/images/user_guide/models/rlearn57_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Train on fold 1 using X and Y, then predict visits for fold 2 from X alone. Swap folds and repeat.

   .. _#r57-2:
   .. _#subtract-what-we-expected:
   .. _#r-learner-step-3:

   3. Find the outcome residuals
   -----------------------------

   Subtract the predicted visit probability from the observed outcome. Customer 1 visited, so their residual is 1 − 0.14 = 0.86.

   .. image:: ../../_static/images/user_guide/models/rlearn57_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Subtracting visit predictions (0.14, 0.20, 0.35, 0.10) from the outcomes leaves residuals (0.86, −0.20, 0.65, −0.10).

   .. _#r57-3:

   4. Find the assignment residuals
   --------------------------------

   Subtract the chance of assignment from the email flag. With equal chances, recipients get +0.5 and controls get −0.5.

   .. image:: ../../_static/images/user_guide/models/rlearn57_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Subtracting the 0.5 email probability from each assignment gives residuals (+0.5, −0.5, −0.5, +0.5).

   .. _#r57-4:

   5. Read uplift from the slope
   -----------------------------

   Zoom out to many customers with the same profile. Each dot is a group average. The line rises by 0.08 over one unit of assignment residual, giving 8 percentage points of uplift.

   .. image:: ../../_static/images/user_guide/models/rlearn57_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The two group means are (−0.5, −0.04) and (0.5, 0.04). Their slope is 0.08.

   .. _#r57-5:

   6. Build the new targets
   ------------------------

   Back to our four rows. Divide each outcome residual by its assignment residual. The lilac targets can exceed 1 in magnitude. They are neither probabilities nor individual causal effects.

   .. image:: ../../_static/images/user_guide/models/rlearn57_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Dividing each visit residual by its assignment residual gives targets (1.72, 0.40, −1.30, −0.20).

   .. _#r57-6:
   .. _#give-each-row-a-target-and-a-weight:
   .. _#r-learner-step-4:

   7. Fit a weighted regressor
   ---------------------------

   Use the original features and the new targets. Each row gets the square of its assignment residual as its weight. All four weights equal 0.25 here.

   .. image:: ../../_static/images/user_guide/models/rlearn57_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The regressor fits features X to targets D, weighting each row by its squared assignment residual s.

   .. _#r57-7:
   .. _#use-the-slopes-for-a-new-customer:
   .. _#r-learner-step-6:

   8. Predict for new customers
   ----------------------------

   A new customer needs only pre-assignment features. The fitted effect regressor predicts uplift directly, with no visit or email flag required.

   .. image:: ../../_static/images/user_guide/models/rlearn57_7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The weighted regressor maps m new feature rows to m uplift estimates, one per customer.

.. _#how-do-two-residuals-give-us-uplift:

Why does the slope measure uplift?
==================================

.. _#r-learner-residuals:

The two dots on slide 5 represent **group averages for one customer profile**. Suppose 18% visit with email and 10% without. With equal allocation the pooled rate is 14%. Subtracting it leaves +0.04 and −0.04. The assignment residuals are +0.5 and −0.5.

.. math::

   \text{Slope}=\frac{0.04-(-0.04)}{0.5-(-0.5)}=0.08

That gives **+8 percentage points** of uplift. Subtracting the same baseline from both groups preserves the difference. The R-learner lets this slope vary with customer features.

.. math::

   \widetilde Y \approx \widetilde W \cdot \mathrm{Uplift}(X)

.. _#why-does-the-regressor-need-weights:

Why do we need sample weights?
==============================

In a balanced experiment, every row has the same weight. What happens when one assignment is much more likely?

.. carousel::
   :local:

   .. _#r57-8:

   1. Change the assignment probability
   ------------------------------------

   Imagine a different campaign. Each customer has a 10% chance of receiving an email. What changes for a training row?

   .. image:: ../../_static/images/user_guide/models/rlearn57_8.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: In this experiment each customer has a 10% chance of email and a 90% chance of no email.

   .. _#r57-9:

   2. Compare the assignment residuals
   -----------------------------------

   Subtract 0.10 from the assignment flag. An email is now relatively unexpected. Its assignment residual is nine times as large in magnitude.

   .. image:: ../../_static/images/user_guide/models/rlearn57_9.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: At a 10% chance of email the assignment residual is 1 − 0.10 = +0.90 for email and 0 − 0.10 = −0.10 for control.

   .. _#r57-10:

   3. Divide by the residual
   -------------------------

   Suppose both customers visited and each had a predicted visit probability of 20%. Dividing the same 0.80 by a smaller absolute residual produces a much larger target in magnitude.

   .. image:: ../../_static/images/user_guide/models/rlearn57_10.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The same visit residual of 0.80 gives a target of about 0.89 with email and −8.00 without it.

   .. _#r57-11:

   4. Weight the training rows
   ---------------------------

   Square each assignment residual. The control row with target −8 gets weight 0.01. Both rows stay in training, but their errors contribute differently.

   .. image:: ../../_static/images/user_guide/models/rlearn57_11.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Squaring the assignment residuals gives weight 0.81 to the email target 0.89 and weight 0.01 to the control target −8.00.

The X-learner weights two predictions for a new customer. The R-learner weights **training rows** when fitting a single effect model for this pair.

.. container:: guide-details

   A closer look at the R-loss

   Let :math:`f(x)` predict uplift. For each row, the R-loss squares the gap between the observed residual and the residual explained by the estimated slope.

   .. math::

      \mathcal L(f)=\sum_i\big(\tilde y_i-\tilde w_i f(x_i)\big)^2

   Factor out the assignment residual before squaring. With nonzero residuals this gives exactly the same loss.

   .. math::

      \mathcal L(f)=\sum_i\underbrace{\tilde w_i^2}_{s_i}\left(\underbrace{\frac{\tilde y_i}{\tilde w_i}}_{D_i}-f(x_i)\right)^2

   Use :math:`D_i` as the target and :math:`s_i` as the sample weight.

.. _#cross-fitting:

Why do we need cross-fitting?
=============================

Cross-fitting gives each training row a prediction from a classifier trained on other rows. Both folds contain recipients and controls. Once we combine the predictions, all training rows contribute to the effect regressor.

.. image:: ../../_static/images/user_guide/models/rlearn57_folds.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Fit on fold 1 and predict fold 2, then swap.

Cross-fitting is part of training. To check how well the final model ranks new customers, reserve an :doc:`independent test set <../introduction/evaluating-uplift-models>` before splitting the training rows into folds.

.. hint::

   :doc:`RLearner </api/models/RLearner>` uses ``cv=2`` by default. Pass known assignment probabilities via ``propensity`` in ``fit``. If unknown, supply a classifier as ``propensity_estimator`` for cross-fitting.

.. _#how-do-i-fit-the-model:

Putting it all together
=======================

.. _#r-learner-workflow:
.. _how-do-i-use-a-pipeline-for-the-effect-model:

At each split, fit the visit model on :math:`p` rows and compute residuals on the held-out rows. For all :math:`n` training rows, build the target vector :math:`D` and sample weights :math:`s`. The final regressor predicts uplift for :math:`m` new customers. Select the diagram to enlarge it.

.. image:: ../../_static/images/user_guide/models/rlearn57_overview.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Fit the visit model on other folds. Train on X with target D and weight s. Predict on new X.

.. hint::

   For visits, give :doc:`RLearner </api/models/RLearner>` a classifier as ``outcome_estimator``. For spending, use a regressor. The ``effect_estimator`` must be a squared-error regressor with explicit ``sample_weight`` support in ``fit``.

.. _#which-customers-enter-each-comparison:

Multiple treatments
===================

.. _#fit-a-new-slope-for-b:
.. _#r-learner-step-5:

Pair the men’s email (M) and the women’s email (W) separately with no email. The pairs share control rows, but each has its own pooled visit model, assignment probabilities, residuals and weighted fit. A control customer can therefore have different targets in the two comparisons.

.. image:: ../../_static/images/user_guide/models/rlearn57_multi.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Mens and Womens each use the same control rows in separate fits.

.. hint::

   With Hillstrom labels, set ``control="No E-Mail"``. Give :doc:`RLearner </api/models/RLearner>` the full allocation including control. It normalizes probabilities within each pair and returns one uplift column per email.

.. _#r_learner-when-to-use:

When should you use an R-learner?
=================================

Try it when past behavior explains much of the outcome and the effect is small. Check that both assignments are plausible for the customers you compare. Near-certain assignment leaves little information about the alternative, even with weighting. A causal interpretation also requires assignment to be independent of potential outcomes given the pre-treatment features.

.. _#r_learner-examples:

Python examples
===============

Fit RLearner on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
   from sklift.datasets import fetch_hillstrom
   from sklift.models import RLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   classifier = DecisionTreeClassifier(
       max_depth=4, min_samples_leaf=200, random_state=42
   )
   regressor = DecisionTreeRegressor(
       max_depth=3, min_samples_leaf=200, random_state=42
   )
   model = RLearner(classifier, regressor, random_state=42)
   model.fit(X.loc[train], y.loc[train], w.loc[train], propensity={0: 0.5, 1: 0.5})
   uplift = model.predict(X.loc[test]).reshape(-1)
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

The :doc:`Hillstrom tutorial </tutorials/r-learner-weights>` shows how to pass weights through a pipeline and what changes when both emails are pooled.

The :doc:`DR-learner <dr_learner>` also uses assignment probabilities. What changes when we predict the outcome separately for each group?

References
==========

1️⃣ Nie, X. and Wager, S. (2021). `Quasi-oracle estimation of heterogeneous treatment effects <https://doi.org/10.1093/biomet/asaa076>`__\ . We apply the binary R-loss in equation (4) separately to each treatment and control. See also the discussion of the binarized R-learner in Appendix C of `Acharki et al. (2023) <https://proceedings.mlr.press/v202/acharki23a.html>`__\ .
