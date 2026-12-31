.. _#transformed-outcome:

Transformed Outcome
*******************

.. _classtransformationreg:

**What if only 20% of our customers receive an email?** In the :ref:`Class Transformation example <#unequal-assignment>`, applying the 50/50 formula gave us 51.2 percentage points of uplift. The visit rates were 18% with email and 10% without, a difference of just **8 percentage points**.

Can we recover that difference with one model? **Transformed Outcome** builds the assignment probabilities into a numeric training target. A single regressor learns its average for customers with similar features.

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
      :alt: Follow four customers

   .. _#to60-1:

   2. Find the assigned group probability
   --------------------------------------

   Use the email probability for i and j. For k and l, use the probability of no email. The assigned group determines the denominator.

   .. image:: ../../_static/images/user_guide/models/to60_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Find the assigned group probability

   .. _#to60-2:

   3. Transform email outcomes
   ---------------------------

   Customer i visited, so the target is 1 divided by 0.2, or 5. Customer j did not visit and contributes zero.

   .. image:: ../../_static/images/user_guide/models/to60_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Transform email outcomes

   .. _#to60-3:

   4. Subtract control outcomes
   ----------------------------

   Customer k visited without an email. Dividing by 0.8 and reversing the sign gives −1.25. Customer l contributes zero. Keep both non-visitors in training.

   .. image:: ../../_static/images/user_guide/models/to60_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Subtract control outcomes

   .. _#to60-4:

   5. Train one regressor
   ----------------------

   Fit a squared-error regressor on all n rows using features X and the lilac targets Z. The probabilities are already in Z. No extra inverse-probability sample weights are needed.

   .. image:: ../../_static/images/user_guide/models/to60_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Train one regressor

   .. _#to60-5:

   6. Predict uplift directly
   --------------------------

   For a new customer the regressor needs only pre-assignment features. A prediction of 0.08 means an estimated increase of 8 percentage points in visit probability.

   .. image:: ../../_static/images/user_guide/models/to60_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Predict uplift directly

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

.. _#from-models-to-metrics:

From uplift models to uplift metrics
====================================

Which model should we choose if we never observe both potential outcomes for the same customer? In :doc:`Uplift metrics <../metrics/index>`, we’ll see how to evaluate predictions using treatment and control groups.

.. _#transformed_outcome-examples:

Python examples
===============

Fit ClassTransformationReg on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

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
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

:doc:`Explain a transformed-outcome prediction with SHAP </tutorials/uplift-model-shap-values>`

References
==========

1️⃣ Athey & Imbens (2016). `Recursive partitioning for heterogeneous causal effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC4941430/>`__\ .

2️⃣ P. Richard Hahn, Jared S. Murray, and Carlos Carvalho. `Bayesian Regression Tree Models for Causal Inference: Regularization, Confounding, and Heterogeneous Effects <https://doi.org/10.1214/19-BA1195>`__\ . 2020.
