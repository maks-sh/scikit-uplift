.. _#transformed-outcome:

Transformed Outcome
*******************

.. _classtransformationreg:

**Transformed Outcome** uses assignment probabilities to turn each observed outcome into a training target. A single regressor learns the average effect for customers with similar features, even when the two groups have unequal assignment probabilities.

What if each customer has only a 20% chance of email? In the :ref:`Class Transformation example <#unequal-assignment>`, the 50/50 formula gave 51.2 percentage points. Can we recover the actual difference of **8 percentage points** between the 18% and 10% visit rates?

.. _#training-on-transformed-outcomes:

How do we transform the outcome?
================================

Keep the same hypothetical 20/80 split and the 14-day visit outcome from our Hillstrom example. Divide each outcome by the probability of the assigned group. Give controls a minus sign because we subtract their visit rate when we estimate uplift.

.. _#quarter-assignment:
.. _#transformed_outcome-id1:

.. container::

   .. image:: ../../_static/images/user_guide/models/to60_visit.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A visit contributes +5 with email or −1.25 without it. No visit contributes zero.

.. _#workflow:

How does Transformed Outcome work?
==================================

The **propensity score** :math:`e(x)` is the probability of receiving the email. It is 0.2 for everyone here. The probability of the group a customer actually joined is 0.2 for email recipients and :math:`1-0.2=0.8` for controls.

.. carousel::
   :local:

   .. _#to60-0:

   1. Follow four customers
   ------------------------

   These four rows illustrate all combinations of assignment W and visit Y. They are examples from a larger experiment with a 20% chance of email.

   .. image:: ../../_static/images/user_guide/models/to60_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Rows i and j received email and rows k and l did not. In each pair the first customer visited and the second did not.

   .. _#to60-1:

   2. Find the assigned group probability
   --------------------------------------

   Use the email probability for i and j. For k and l, use the probability of no email. The assigned group determines the denominator.

   .. image:: ../../_static/images/user_guide/models/to60_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: All four customers have email probability 0.2. Their assigned group probabilities are 0.2 for i and j and 0.8 for k and l.

   .. _#to60-2:

   3. Transform email outcomes
   ---------------------------

   Customer i visited, so the target is 1 divided by 0.2, or 5. Customer j did not visit and contributes zero.

   .. image:: ../../_static/images/user_guide/models/to60_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Divide email visits by 0.2. Customer i’s visit contributes +5 and customer j’s non-visit contributes 0.

   .. _#to60-3:

   4. Subtract control outcomes
   ----------------------------

   Customer k visited without an email. Dividing by 0.8 and reversing the sign gives −1.25. Customer l contributes zero. Keep both non-visitors in training.

   .. image:: ../../_static/images/user_guide/models/to60_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: For controls, divide the negated visit indicator by 0.8. Customer k contributes −1.25 and customer l contributes 0.

   .. _#to60-4:

   5. Train one regressor
   ----------------------

   Fit a squared-error regressor on all n rows using features X and the lilac targets Z. The probabilities are already in Z. No extra inverse-probability sample weights are needed.

   .. image:: ../../_static/images/user_guide/models/to60_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A single regressor fits the transformed outcomes Z using the features X of all n customers.

   .. _#to60-5:

   6. Predict uplift directly
   --------------------------

   For a new customer the regressor needs only pre-assignment features. A prediction of 0.08 means an estimated increase of 8 percentage points in visit probability.

   .. image:: ../../_static/images/user_guide/models/to60_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The regressor predicts 0.08, an estimated increase of 8 percentage points in visit probability.

.. _#transformed_outcome-putting-it-all-together:

Putting it all together
=======================

.. image:: ../../_static/images/user_guide/models/to60_overview.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Transform Y using W and the propensity vector, train on X and Z, then predict uplift directly.

.. hint::

   :doc:`ClassTransformationReg </api/models/ClassTransformationReg>` takes a regressor and one of two options. Use ``propensity_val=0.2`` for this experiment. To estimate customer-specific probabilities from pre-assignment features, pass a classifier as ``propensity_estimator`` instead.

.. _#transformed_outcome-predicting-uplift:

Why does the transformation work?
=================================

Imagine 500 customers with the same features. Exactly 100 receive an email and 400 do not. We keep the visit rates from the previous page. Only visits contribute a nonzero target.

.. image:: ../../_static/images/user_guide/models/to60_grids.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: 18 email visits contribute 90 and 40 control visits contribute −50. The mean across 500 customers is 0.08.

The sum is 40. Divide by **all 500 customers**, including the 442 who did not visit. The mean transformed outcome is 0.08, exactly the difference between 18% and 10% in this example.

.. image:: ../../_static/images/user_guide/models/to60_compare.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The 50/50 formula gives 51.2 percentage points. Both the transformed mean and visit rate difference give 8 points.

.. _#formula:

Two ways to write the same target
=================================

Write :math:`e_i=e(x_i)` for the probability of treatment. We need :math:`0<e_i<1` so either group is possible. The two rules from the carousel are

.. math::

   Z_i=\begin{cases}Y_i/e_i,& W_i=1,\\[4pt]-Y_i/(1-e_i),& W_i=0.\end{cases}

One expression covers both groups. Substitute 1 or 0 for the assignment flag and cancel the common factor.

.. math::

   \boxed{Z_i=Y_i\cdot\frac{W_i-e_i}{e_i(1-e_i)}}

.. image:: ../../_static/images/user_guide/models/to60_cancel.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Cancel one minus e for treatment and e for control. The control minus sign remains.

A squared-error regressor estimates the conditional mean of this target. With correct assignment probabilities, random assignment given the features and overlap, this mean is the :doc:`conditional average treatment effect <../introduction/cate>`. Estimating the propensity cannot remove unmeasured confounding.

.. container:: guide-details

   A closer look at the transformed outcome

   For a fixed profile :math:`x`, write :math:`e=e(x)` and let :math:`p_1,p_0` denote the visit probabilities with and without email. Each group’s probability cancels its denominator.

   .. math::

      \begin{aligned}E[Z\mid X=x]&=e\cdot\frac{p_1}{e}\\&\quad-(1-e)\cdot\frac{p_0}{1-e}\\&=p_1-p_0.\end{aligned}

.. _#continuous:

Can we use continuous outcomes?
===============================

Replace the visit flag with the amount each customer spent. Suppose two customers each spent $20. The same rule gives them different training targets.

.. image:: ../../_static/images/user_guide/models/to60_spend.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Spending of $20 gives targets +$100 and −$25.

The +$100 target is one contribution to the average. It does not tell us how much extra revenue that customer generated. The regressor predicts the expected change in spending for customers with similar features.

.. _#transformed_outcome-when-to-use:

When should you use Transformed Outcome?
========================================

Try it when you know the assignment probabilities and want one regressor for visits or spending. Unlike the original Class Transformation, it works with unequal probabilities and predicts uplift directly. The trade-off is noise. How large can the target for one email visitor get?

.. image:: ../../_static/images/user_guide/models/to60_rare.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: As the chance of email falls from 50% to 0.1%, a single visit target grows from 2 to 1,000.

Near zero, a few email recipients can dominate the fit. Near one, the same happens to controls. Check overlap and the quality of your probabilities. Compare with the :doc:`DR-learner <dr_learner>`, which also uses outcome predictions.

.. _#transformed_outcome-examples:

Python examples
===============

Return to the same two Hillstrom groups used in all seven model examples. Within this pair, the men’s email and no email are equally likely, so we use ``propensity_val=0.5`` instead of 0.2. The code prints estimated changes in visit probability in percentage points for the first five test customers (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeRegressor
   from sklift.datasets import fetch_hillstrom
   from sklift.models import ClassTransformationReg

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   regressor = DecisionTreeRegressor(
       max_depth=3, min_samples_leaf=200, random_state=42
   )
   model = ClassTransformationReg(regressor, propensity_val=0.5)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   uplift = model.predict(X.loc[test]).reshape(-1)
   for customer, effect in zip(test[:5], uplift[:5]):
       print(f"{customer}: {100 * effect:+.2f} pp")

**Run the full notebooks**

:doc:`Explain a transformed-outcome prediction with SHAP </tutorials/uplift-model-shap-values>`

.. _#from-models-to-metrics:

From uplift models to uplift metrics
====================================

The second row in all seven Python examples is Hillstrom customer ``21569``. Each model predicts how sending the men’s email instead of no email would change this customer’s probability of visiting within two weeks.

.. image:: ../../_static/images/user_guide/models/hillstrom_predictions.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Predicted changes in percentage points for customer 21569. S +2.88, T +0.38, X −1.34, R +3.79, DR +3.58, Class Transformation +4.97 and Transformed Outcome +1.28.

Email everyone with positive predicted uplift. Under this rule, the :ref:`S-learner <#solo_model-examples>` and :ref:`T-learner <#two_models-examples>` would email this customer. The :ref:`X-learner <#x_learner-examples>` would skip them. Would a better ranking settle the question?

.. _same-ranking-different-decisions:

Take the X-learner’s predictions for all 12,784 test customers. Add **2 percentage points** to every prediction without retraining the model. Customer 21569 moves from −1.34 pp to +0.66 pp and now gets the email. Who changes position in the ranking?

.. image:: ../../_static/images/user_guide/models/xlearner_threshold.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Adding 2 pp leaves Qini at 0.007278. The number of positive predictions rises from 12,587 to 12,784.

**Nobody changes rank.** The :doc:`Qini coefficient <../metrics/qini-curve>` stays the same. A fixed budget of 1,000 emails would reach the same people in the same order. The zero threshold, however, adds **197 recipients**. Shifting the scores gives us no evidence that those extra emails will bring more visitors.

.. container:: guide-details

   Reproduce the X-learner comparison in Python

   Use the same split and trees as in the :ref:`X-learner example <#x_learner-examples>`. Scores are changes in probability, so 0.02 means two percentage points.

   .. code-block:: python

      from sklearn.model_selection import train_test_split
      from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
      from sklift.datasets import fetch_hillstrom
      from sklift.metrics import qini_auc_score
      from sklift.models import XLearner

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
      model = XLearner(classifier, regressor)
      model.fit(X.loc[train], y.loc[train], w.loc[train], propensity={0: 0.5, 1: 0.5})
      uplift = model.predict(X.loc[test]).reshape(-1)

      for scores in (uplift, uplift + 0.02):
          qini = qini_auc_score(y.loc[test], scores, w.loc[test])
          emails = (scores > 0).sum()
          print(f"Customer {test[1]}: {100 * scores[1]:+.2f} pp")
          print(f"Emails: {emails:,}, Qini: {qini:.6f}")

With a fixed budget, use :doc:`uplift metrics <../metrics/index>` to compare rankings. To check the size of predicted effects, look at :doc:`calibration <../metrics/uplift-calibration>`. To decide whether to email everyone above zero, :doc:`evaluate that policy <../metrics/policy>` on held-out customers.

References
==========

1️⃣ Athey & Imbens (2016). `Recursive partitioning for heterogeneous causal effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC4941430/>`__\ .

2️⃣ P. Richard Hahn, Jared S. Murray, and Carlos Carvalho. `Bayesian Regression Tree Models for Causal Inference: Regularization, Confounding, and Heterogeneous Effects <https://doi.org/10.1214/19-BA1195>`__\ . 2020.
