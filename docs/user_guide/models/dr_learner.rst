.. _#dr-learner-for-multiple-treatments:

DR-learner
**********

The **doubly robust learner (DR-learner)** corrects the :doc:`T-learner’s <two_models>` predicted difference using the observed outcome and the probability of the assigned option. It then learns the average corrected difference for customers with similar features.

Why **doubly robust**? If the data identify the causal effect, the corrected target has the right conditional mean when either the assignment probabilities are correct or both outcome models are correct. We discuss the :ref:`assumptions and limits <#why-doubly-robust>` below.

.. _#start-with-a-t-learner:

Start with a T-learner
======================

In the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>`, compare ``Mens E-Mail`` with ``No E-Mail``. We count a visit within 14 days. The probabilities below are illustrative, with equal assignment chances in this comparison.

.. image:: ../../_static/images/user_guide/models/drlearn58_start.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: With email 18%, without email 10%, a difference of 8 percentage points.

.. _#how-does-cross-fitting-work:

How does the DR-learner work?
=============================

.. _#dr-cross-fitting:
.. _#why-hold-out-the-whole-fold:

For each training customer, we also know what happened under the assigned option. **How can we use that observation?** As in the :ref:`R-learner <#cross-fitting>`, hold out a whole fold at a time. All customers in that fold get predictions from the same set of models trained on other customers.

.. carousel::
   :local:

   .. _#dr58-0:
   .. _#what-can-a-single-visit-tell-us:
   .. _#dr-learner-step-1:

   1. Train two visit models
   -------------------------

   Train one classifier per group on the training folds. Each uses its own customers’ features and visit labels. Here p and q count the email and control rows in the training folds.

   .. image:: ../../_static/images/user_guide/models/drlearn58_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: On the training folds, model 1 fits p email recipients and model 0 fits q controls using their features and visits.

   .. _#dr58-1:
   .. _#predict-all-three-options-for-each-row:
   .. _#dr-learner-step-2:

   2. Predict both scenarios
   -------------------------

   Apply both models to every held-out row. Suppose customers i and j both have predicted visit probabilities of 18% with email and 10% without.

   .. image:: ../../_static/images/user_guide/models/drlearn58_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: For both held-out customers i and j, predicted visit probabilities are 0.18 with email and 0.10 without.

   .. _#dr58-2:

   3. Check who visited
   --------------------

   Customer i received the email and visited. Customer j received no email and did not visit. We can check only the prediction for the assigned option.

   .. image:: ../../_static/images/user_guide/models/drlearn58_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Customer i visited after receiving email (Y = 1). Customer j received no email and did not visit (Y = 0).

   .. _#dr58-3:
   .. _#what-if-the-visitor-received-a:
   .. _#dr-learner-step-4:

   4. Find the prediction errors
   -----------------------------

   Subtract that prediction from the observed visit indicator. The model underestimated the outcome for i and overestimated it for j.

   .. image:: ../../_static/images/user_guide/models/drlearn58_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The observed visit minus the prediction for the assigned action is 1 − 0.18 = 0.82 for i and 0 − 0.10 = −0.10 for j.

   .. _#dr58-4:
   .. _#correct-the-score-for-a-control-visitor:
   .. _#dr-learner-step-3:

   5. Correct the assigned score
   -----------------------------

   Divide each error by the probability of the observed assignment and add it to that option’s prediction. At 50% allocation the correction doubles the error. Leave the other score alone.

   .. image:: ../../_static/images/user_guide/models/drlearn58_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Adding each error divided by 0.50 gives an email score of 1.82 for i and a no-email score of −0.10 for j.

   .. _#dr58-5:

   6. Build the pseudo-outcomes
   ----------------------------

   Subtract the no-email score from the email score. The results, **1.72 and 0.28**, are training targets. Even 0.28, which falls between zero and one, is neither a visit probability nor an observed individual effect.

   .. image:: ../../_static/images/user_guide/models/drlearn58_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The two corrected differences, 1.72 and 0.28, are pseudo-outcomes used for training.

   .. _#dr58-6:
   .. _#learn-from-all-80-customers:
   .. _#dr-learner-step-5:

   7. Train one effect regressor
   -----------------------------

   After swapping folds, every row has a target. Train a regressor on all customer features to learn the average target for similar customers.

   .. image:: ../../_static/images/user_guide/models/drlearn58_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: One regressor learns from all n feature rows X and their corrected differences D as targets.

   .. _#dr58-7:

   8. Predict uplift directly
   --------------------------

   For a new customer, pass only pre-assignment features to the regressor. The visit classifiers and assignment probabilities were needed during training.

   .. image:: ../../_static/images/user_guide/models/drlearn58_7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The fitted effect regressor takes features for m new customers and returns one uplift estimate for each.

.. hint::

   For visits, give :doc:`DRLearner </api/models/DRLearner>` a classifier as ``outcome_estimator`` and a regressor as ``effect_estimator``. For :ref:`spending <hillstrom-spend-models>`, use a regressor for both stages.

.. _#why-doubly-robust:

Why is it called doubly robust?
===============================

Zoom out from individual rows to customers with the same features. The **mean pseudo-outcome** equals their average treatment effect if either both visit models are correct or the assignment probabilities are correct. Let’s see how a prediction of +3 percentage points (pp) can recover a true effect of +8 pp.

.. carousel::
   :local:

   .. _#dr58-8:
   .. _#what-does-doubly-robust-mean:
   .. _#dr-learner-step-6:

   1. Set a benchmark
   ------------------

   Imagine many customers with the same profile and a 50% chance of email. Suppose we know the true visit rates in both groups. Their difference is 8 percentage points.

   .. image:: ../../_static/images/user_guide/models/drlearn58_8.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The true visit rates are 18% with email and 10% without, so the true effect is +8 percentage points.

   .. _#dr58-9:

   2. Try biased visit models
   --------------------------

   Suppose the models predict 15% with email and 12% without. The initial estimate misses 5 percentage points. Can the observed visits recover the difference?

   .. image:: ../../_static/images/user_guide/models/drlearn58_9.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The models predict 15% instead of 18% with email and 12% instead of 10% without. The predicted gap is only 3 percentage points.

   .. _#dr58-10:

   3. Use the true assignment chances
   ----------------------------------

   Half the customers contribute to each correction. Dividing by the true assignment probability cancels that fraction in expectation. The two corrected means recover 18% and 10%.

   .. image:: ../../_static/images/user_guide/models/drlearn58_10.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Using the correct 50% assignment probabilities brings the mean scores from 0.15 and 0.12 to 0.18 and 0.10, restoring the 8-point gap.

   .. _#dr58-11:

   4. Try a wrong assignment probability
   -------------------------------------

   Now the visit models are correct, but we use 25% instead of 50% for email. Within each group the mean error is zero, so the wrong weights still multiply zero.

   .. image:: ../../_static/images/user_guide/models/drlearn58_11.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: With correct visit models, mean errors are zero. Assuming 25% email instead of 50% still gives a mean target of +8 percentage points.

   .. _#dr58-12:
   .. _#check-the-dr-predictions:
   .. _#dr-learner-step-7:

   5. When does the correction work?
   ---------------------------------

   Either component can suffice. If both are wrong, there is no guarantee. With the biased visit models and a 25% assumed email probability, the expected target is about 10.33 percentage points instead of 8.

   .. image:: ../../_static/images/user_guide/models/drlearn58_12.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The mean target is +8 percentage points when either component is correct. When both are wrong in this example, it rises to about +10.33.

This result assumes well-defined treatments, no interference, no unmeasured confounding given the features and a positive chance of each option. It concerns the **conditional mean of the target**. A finite sample can still be noisy, and the final regressor can still miss that mean.

.. container:: guide-details
   :name: dr-formula

   A closer look at the DR pseudo-outcome

   For one row, let :math:`m_1` and :math:`m_0` be the two predicted visit probabilities and :math:`e` the probability of email. The assignment flag :math:`W` selects which correction survives.

   .. math::

      \begin{aligned}D={}&m_1-m_0\\&+W\cdot\frac{Y-m_1}{e}\\&-(1-W)\cdot\frac{Y-m_0}{1-e}.\end{aligned}

   .. image:: ../../_static/images/user_guide/models/drlearn58_cancel.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: With email the control correction vanishes. Without email the email correction vanishes.

.. _#predicting-uplift-for-new-customers:

Putting it all together
=======================

.. _#dr-prediction:

For each fold, fit one classifier per group. The training folds contain :math:`p` treated customers on the left and :math:`q` controls on the right. The final regressor uses all :math:`n` customers. Stack the held-out scores :math:`S_1,S_0` in the original row order, then train on all rows. Only the effect regressor scores the :math:`m` new customers. Select the diagram to enlarge it.

.. image:: ../../_static/images/user_guide/models/drlearn58_overview.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Cross-fit both visit models, subtract corrected scores, fit on X and D, then predict uplift on new X.

.. hint::

   :doc:`DRLearner </api/models/DRLearner>` uses ``cv=2`` by default. Pass the experiment’s allocation to ``fit`` via ``propensity``. If unknown, use ``propensity_estimator`` to estimate it within folds.

.. _#one-visit-two-training-targets:

Multiple treatments
===================

Compare ``Mens E-Mail`` (M) and ``Womens E-Mail`` (W) with ``No E-Mail`` (C). The R-learner fits on pairs. Here both effect regressors use **all three groups**. A control visit changes both targets because both subtract the same control score. The orange lines mark which targets receive the correction.

.. image:: ../../_static/images/user_guide/models/drlearn58_multi.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Underlines mark targets affected by each correction. Correcting C affects both.

.. hint::

   With Hillstrom labels, set ``control="No E-Mail"``. :doc:`DRLearner </api/models/DRLearner>` uses the full experiment’s assignment probabilities without pairwise normalization. Each email gets its own column in ``predict(X)``.

.. _#which-data-do-we-need:

When should you use a DR-learner?
=================================

Try it when assignment probabilities are known or you can estimate both outcome and assignment models reliably. A rare assignment can amplify a single error. Check overlap and compare models on held-out data. Fit any outcome-based preprocessing inside each training fold.

For :doc:`doubly robust policy evaluation <../metrics/policy>`, obtain separate outcome predictions on an independent sample.

.. _#dr_learner-examples:

Python examples
===============

Fit DRLearner on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
   from sklift.datasets import fetch_hillstrom
   from sklift.models import DRLearner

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
   model = DRLearner(classifier, regressor, random_state=42)
   model.fit(X.loc[train], y.loc[train], w.loc[train], propensity={0: 0.5, 1: 0.5})
   uplift = model.predict(X.loc[test]).reshape(-1)
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

Compare the two emails with a shared control in the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`.

Next, :doc:`Class Transformation <revert_label>` shows how to turn binary outcomes and assignments into classification labels.

References
==========

1️⃣ Acharki, Naoufal & Lugo, Ramiro & Bertoncello, Antoine & Garnier, Josselin. (2023). `Comparison of meta-learners for estimating multi-valued treatment heterogeneous effects <https://proceedings.mlr.press/v202/acharki23a.html>`__\ . Proceedings of the 40th International Conference on Machine Learning, PMLR 202:91–132.

We use the DR targets from Section 4.2 with cross-fitting. The paper fits the first stage on the full sample.

2️⃣ Kennedy, E. H. (2023). `Towards optimal doubly robust estimation of heterogeneous causal effects <https://doi.org/10.1214/23-EJS2157>`__\ .
