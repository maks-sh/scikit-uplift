.. _#class-transformation:

Class Transformation
********************

.. _classtransformation:

**Can one binary classifier estimate uplift?** Class Transformation, also called Class Variable Transformation or Revert Label, changes the labels before training. Keep the outcome for customers assigned to treatment and flip it for controls.

This version needs a binary treatment, a binary outcome and **a 50% chance of treatment for each customer**. We’ll use an illustrative 50/50 comparison inspired by :ref:`Hillstrom <#a-real-marketing-experiment-hillstrom>`. The outcome is a website visit within 14 days.

.. _#training-on-flipped-labels:

How do we transform the labels?
===============================

Let :math:`W_i=1` for Mens E-Mail and :math:`W_i=0` for No E-Mail. The observed outcome :math:`Y_i` is 1 for a visit and 0 otherwise. Only the new training label :math:`Z_i` changes.

.. image:: ../../_static/images/user_guide/models/ct59_labels.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Email rows keep 1 and 0. Control rows change from 1 and 0 to 0 and 1.

.. math::

   Z_i=\begin{cases}Y_i,& W_i=1,\\1-Y_i,&W_i=0.\end{cases}

Equivalently, :math:`Z_i=\mathbf{1}\{Y_i=W_i\}`. A visit after an email and a non-visit without an email both receive a positive label.

.. _#revert_label-predicting-uplift:

How does Class Transformation work?
===================================

.. carousel::
   :local:

   .. _#ct59-0:

   1. Read the four training rows
   ------------------------------

   Each row contains features recorded before assignment, the email flag and the observed visit. Follow customers i through l as the labels change.

   .. image:: ../../_static/images/user_guide/models/ct59_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Customers i and j received email. Customers k and l did not. Only i and k visited.

   .. _#ct59-1:

   2. Keep the email labels
   ------------------------

   Keep both outcomes in the email group. Customer i visited and keeps 1. Customer j did not visit and keeps 0.

   .. image:: ../../_static/images/user_guide/models/ct59_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: For email recipients i and j, the new labels Z keep the observed visit values 1 and 0.

   .. _#ct59-2:

   3. Flip the control labels
   --------------------------

   Customer k visited without an email, so 1 becomes 0. Customer l did not visit, so 0 becomes 1. Each customer stays in the same row.

   .. image:: ../../_static/images/user_guide/models/ct59_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: For controls, customer k’s visit changes from label 1 to 0 and customer l’s non-visit from 0 to 1.

   .. _#ct59-3:

   4. Build the target vector
   --------------------------

   Compare W and Y row by row. A match gives 1 and a mismatch gives 0. The first and last customers have positive labels.

   .. image:: ../../_static/images/user_guide/models/ct59_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Assignment W equals visit Y in rows i and l only, giving transformed labels Z = (1, 0, 0, 1).

   .. _#ct59-4:

   5. Fit one binary classifier
   ----------------------------

   Train on the original features X and the transformed labels Z for all n customers. The base classifier does not need W as an input feature.

   .. image:: ../../_static/images/user_guide/models/ct59_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The classifier uses customer features X to predict the transformed label Z for all n training rows.

   .. _#ct59-5:

   6. Convert the probability to uplift
   ------------------------------------

   Suppose the model gives a new customer a 54% chance of a positive label. Double that probability and subtract one to get an estimated uplift of 8 percentage points.

   .. image:: ../../_static/images/user_guide/models/ct59_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: With equal assignment probabilities, a predicted probability of 0.54 for label 1 gives uplift of 2 × 0.54 − 1 = +0.08.

.. _#revert_label-putting-it-all-together:

Putting it all together
=======================

.. image:: ../../_static/images/user_guide/models/ct59_overview.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Compare W and Y elementwise, fit on X and Z, then double the positive class probability and subtract one.

.. hint::

   :doc:`ClassTransformation </api/models/ClassTransformation>` flips the control labels in ``fit``. Its ``predict`` method already converts the classifier’s positive class probabilities to uplift.

.. _#why-flip:

Why does flipping the labels work?
==================================

Imagine 200 customers with the same features. Of 100 email recipients, 18 visit. Of 100 controls, 10 visit. The bars show the share of positive labels in each group.

.. image:: ../../_static/images/user_guide/models/ct59_grids.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: 18 email visitors and 90 control non-visitors give 108 positive labels.

The classifier sees 108 positive labels out of 200. In this example, the positive rate is 54%. Converting it gives the same difference as comparing visit rates directly.

.. math::

   2\cdot\frac{18+90}{200}-1=0.18-0.10=0.08

For customers with features :math:`x`, let :math:`p_1(x)` and :math:`p_0(x)` be visit probabilities with and without email. With equal random assignment, each group contributes half the weight. Write :math:`q(x)` for the probability of a positive label.

.. math::

   \begin{aligned}q(x)&=P(Z=1\mid X=x)\\&=\tfrac12 p_1(x)+\tfrac12(1-p_0(x)),\\2q(x)-1&=p_1(x)-p_0(x).\end{aligned}

.. math::

   \boxed{\mathrm{uplift}(x)=2q(x)-1}

This conversion requires **a 50% chance of email for every customer profile**. Equal counts across the whole experiment do not guarantee that condition.

.. image:: ../../_static/images/user_guide/models/ct59_balance.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Under 50/50 assignment, the positive label rate is halfway between 18% and 90%. Doubling 54% and subtracting 100% gives 8 percentage points.

.. _#revert_label-four-customer-types:

Connection to the four customer types
=====================================

Recall the :doc:`four customer types <../introduction/clients>`, including Sleeping Dogs (also called Do Not Disturbs). If we could see both potential outcomes, which transformed label would each type get under each assignment?

.. image:: ../../_static/images/user_guide/models/ct59_types.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Email and control labels are 1 and 1 for Persuadables, 1 and 0 for Sure Things, 0 and 1 for Lost Causes and 0 and 0 for Sleeping Dogs.

Persuadables always get 1 and Sleeping Dogs always get 0. Sure Things and Lost Causes each get 1 half the time under 50/50 assignment. Their contributions cancel when we double the probability and subtract one. A single observed label cannot identify a customer’s type.

.. math::

   \begin{aligned}\mathrm{uplift}(x)={}&P(\text{Persuadable}\mid x)\\&-P(\text{Sleeping Dog}\mid x).\end{aligned}

.. _#unequal-assignment:

What if treatment probabilities are unequal?
============================================

Keep the visit probabilities at 18% and 10%, but give everyone only a 20% chance of email. Controls now account for 80% of assignments, and 90% of them have a positive label.

.. image:: ../../_static/images/user_guide/models/ct59_unequal.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Applying the 50/50 conversion gives 51.2 percentage points instead of 8.

The usual conversion gives :math:`2\times0.756-1=0.512`, or 51.2 percentage points. The true uplift is still 8 percentage points. What matters is the **assignment probability for each customer**. Even a fair random assignment can produce slightly different group sizes.

.. _#revert_label-examples:
.. _examples-using-sklift-models-classtransformation:

Python examples
===============

Fit ClassTransformation on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier
   from sklift.datasets import fetch_hillstrom
   from sklift.models import ClassTransformation

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   classifier = DecisionTreeClassifier(
       max_depth=4, min_samples_leaf=200, random_state=42
   )
   model = ClassTransformation(classifier)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   uplift = model.predict(X.loc[test]).reshape(-1)
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

:doc:`Explain an individual uplift prediction with SHAP </tutorials/uplift-model-shap-values>`.

**Compare uplift models on X5 RetailHero**

Train a class transformation model and compare it with other uplift approaches in a retail SMS campaign.

:doc:`Read in English </tutorials/retailhero-uplift-models>` · :doc:`Read in Russian </tutorials/retailhero-uplift-models-ru>`.

**RetailHero: 2nd-place solution**

External notebook by `Kirill Liksakov <https://github.com/kirrlix1994>`__\  (English).

`View notebook <https://nbviewer.jupyter.org/github/kirrlix1994/Retail_hero/blob/master/Retail_hero_contest_2nd_place_solution.ipynb>`__\  · `Source on GitHub <https://github.com/kirrlix1994/Retail_hero>`__\ .

Can we build the assignment probabilities into the target? That’s the idea behind :doc:`Transformed Outcome <transformed_outcome>`.

References
==========

1️⃣ Maciej Jaskowski and Szymon Jaroszewicz. `Uplift modeling for clinical trial data <https://home.ipipan.waw.pl/sj/pdf/logsemi.pdf>`__\ . ICML Workshop on Clinical Data Analysis, 2012.

2️⃣ Gutierrez & Gérardy (2017). `Causal Inference and Uplift Modelling: A Review of the Literature <https://proceedings.mlr.press/v67/gutierrez17a.html>`__\ , §3.2.
