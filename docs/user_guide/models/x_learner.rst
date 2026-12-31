.. _#x-learner-for-multiple-treatments:

X-learner
*********

**Can we train a model to predict the effect of an email directly?** The :doc:`T-learner <two_models>` predicts two outcomes and subtracts them. The X-learner takes those same outcome models one step further. It uses their predictions to build new training targets called **pseudo-outcomes**.

.. _#where-do-the-two-estimates-come-from:

Where do the training targets come from?
========================================

.. _#x-learner-imputation:

Return to :ref:`Hillstrom <#a-real-marketing-experiment-hillstrom>`. We compare ``Mens E-Mail`` with ``No E-Mail`` and measure visits within 14 days. As we saw with :doc:`potential outcomes <../introduction/cate>`, each customer reveals only one result. What can we put in the other column?

.. image:: ../../_static/images/user_guide/models/xlearn56_missing.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Customer i visited with email. Customer j did not visit without email.

The **other group’s model** estimates the missing visit probability for each customer, so we can form an email-minus-control target on both sides. A separate regressor learns from each group’s targets, giving us two estimates for the same new customer that we :ref:`combine using weights <#how-much-weight-does-each-estimate-get>`.

.. _#x_learner-how-it-works:

How does the X-learner work?
============================

Follow one email recipient and one control customer. Here, pp means percentage points. The numbers illustrate the calculation and are not fitted Hillstrom results.

.. carousel::
   :local:

   .. _#x56-0:
   .. _#can-one-group-fill-a-gap-in-another:
   .. _#x-learner-step-1:

   1. Start with the T-learner
   ---------------------------

   Fit a visit classifier in each group. Model 1 learns from email recipients and model 0 from controls. The email group has p rows and the control group has q.

   .. image:: ../../_static/images/user_guide/models/xlearn56_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The first two classifiers learn visit probabilities separately from p email recipients and q controls.

   .. _#x56-1:
   .. _#predict-the-missing-outcome:
   .. _#x-learner-step-2:

   2. Cross-predict the missing outcomes
   -------------------------------------

   Apply each classifier to the opposite group. The crossed arrows show where the predictions go. A probability estimates what happens on average for similar customers.

   .. image:: ../../_static/images/user_guide/models/xlearn56_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Crossed arrows show the control model predicting no-email visits for email recipients and the email model predicting visits with email for controls.

   .. _#x56-2:
   .. _#turn-two-visits-into-training-targets:
   .. _#x-learner-step-3:

   3. A customer who received an email
   -----------------------------------

   Customer i visited. The control model predicts a 10% chance of visiting without email. Subtract that probability from the observed visit to get a pseudo-outcome of 0.90.

   .. image:: ../../_static/images/user_guide/models/xlearn56_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Customer i visited after email. Subtracting the predicted no-email probability gives a target of 1 − 0.10 = 0.90.

   .. _#x56-3:

   4. A customer in the control group
   ----------------------------------

   Customer j did not visit. The email model predicts an 18% chance of visiting with email. Keep the same direction of subtraction, email minus no email. The pseudo-outcome is 0.18.

   .. image:: ../../_static/images/user_guide/models/xlearn56_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Customer j did not visit without email. Subtracting the observed outcome from the predicted visit probability with email gives 0.18 − 0 = 0.18.

   .. _#x56-4:

   5. Build two target vectors
   ---------------------------

   Repeat for every row, including non-visitors. Each lilac vector contains the new targets for one group. A negative value on one row does not prove the email harmed that customer.

   .. image:: ../../_static/images/user_guide/models/xlearn56_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Email rows yield targets 0.90, −0.25 and 0.85. Control rows yield 0.18, −0.79 and 0.08. Both subtract no email from email.

   .. _#x56-5:
   .. _#learn-the-effect-from-each-side:
   .. _#x-learner-step-4:

   6. Fit two effect regressors
   ----------------------------

   Keep the features and replace the binary visit labels with the lilac targets. Fit a regressor in each group because these targets can take fractional and negative values.

   .. image:: ../../_static/images/user_guide/models/xlearn56_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: One regressor fits the p email rows and another fits the q control rows, each using features X and the group’s targets D.

   .. _#x56-6:

   7. Two estimates for one customer
   ---------------------------------

   Give the same new customer’s features to both regressors. Both estimate how much the email changes visit probability. Suppose they predict increases of 10 and 6 percentage points.

   .. image:: ../../_static/images/user_guide/models/xlearn56_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: For the same new customer, the email-group regressor estimates +10 percentage points and the control-group regressor +6.

   .. _#x56-7:
   .. _#combine-the-two-predictions:
   .. _#x-learner-step-5:

   8. Combine the estimates
   ------------------------

   Assume an equal chance of email and no email. The average of the two predictions gives an estimated increase of 8 percentage points for customers with this profile.

   .. image:: ../../_static/images/user_guide/models/xlearn56_7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: With equal weights, half of 10 plus half of 6 gives an estimated uplift of 8 percentage points.

.. _#x_learner-putting-it-all-together:

Putting it all together
=======================

The visit models :math:`P_1` and :math:`P_0` help build the targets. The effect models :math:`\mathit{model}^{T}` and :math:`\mathit{model}^{C}` learn from :math:`p` email recipients and :math:`q` controls respectively. Both use :math:`d` features and score the same :math:`m` new customers. Select the diagram to enlarge it.

.. image:: ../../_static/images/user_guide/models/xlearn56_overview.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Train two visit models, cross-predict to build D, fit two regressors and average their predictions.

.. hint::

   For visits, give :doc:`XLearner </api/models/XLearner>` a classifier as ``outcome_estimator`` and a regressor as ``effect_estimator``. For :ref:`spending <hillstrom-spend-models>`, use two regressors.

.. _#how-much-weight-does-each-estimate-get:

Why do we need weights?
=======================

What if far more customers get no email? In this hypothetical campaign, we change the assignment probabilities to see how the X-learner combines its two estimates.

.. carousel::
   :local:

   .. _#x56-8:

   1. Equal assignment probabilities
   ---------------------------------

   Imagine a new campaign with a 50% chance of email for everyone. Each regressor contributes half of the final estimate.

   .. image:: ../../_static/images/user_guide/models/xlearn56_8.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each customer has a 50% chance of email and a 50% chance of no email.

   .. _#x56-9:

   2. A smaller email group
   ------------------------

   Now suppose each customer has a 10% chance of email and a 90% chance of no email. The control classifier has more observations to learn from.

   .. image:: ../../_static/images/user_guide/models/xlearn56_9.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The chance of email falls to 10%, leaving a 90% chance of no email.

   .. _#x56-10:

   3. Follow the predictions
   -------------------------

   The larger control group may give us a better control classifier. Its predictions help construct the targets on the smaller email side. That is why the email-row regressor gets the larger weight here.

   .. image:: ../../_static/images/user_guide/models/xlearn56_10.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Control predictions feed the email-group targets, so the email-group estimate gets 90% weight. The control-group estimate gets 10%.

   .. _#x56-11:

   4. Apply the weights
   --------------------

   Hold the two predictions fixed to isolate the effect of weighting. The email-row estimate gets 90% and the control-row estimate gets 10%. The result changes from 8 to 9.6 percentage points.

   .. image:: ../../_static/images/user_guide/models/xlearn56_11.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The weighted contributions are 0.90 × 10 = 9 and 0.10 × 6 = 0.6, giving 9.6 percentage points of uplift.

.. _#which-probabilities-should-i-supply:

The **propensity score** e(x) is the probability of assignment to email given the features x. It weights the estimate trained on control rows. The email-row estimate gets 1-e(x). These are assignment probabilities, not visit rates. This weighting can help with unequal groups, but it cannot guarantee better predictions.

.. hint::

   For fixed assignment probabilities, pass the full allocation, including control, to ``fit`` via ``propensity``. For customer-specific probabilities, supply them to ``predict``. :doc:`XLearner </api/models/XLearner>` can also learn them with ``propensity_estimator``.

.. _#x_learner-multiple-treatments:

Multiple treatments
===================

.. _#reuse-the-control-model-for-b:
.. _#x-learner-step-6:

Compare each email (M or W) with the same no-email control group. Both comparisons share a control classifier, but each email gives a different target for the same control customer. Compute the weights within each pair.

For the men’s email, :math:`F_{M,1}` is the effect model trained on recipients and :math:`F_{M,0}` the one trained on controls. They play the roles of :math:`\mathit{model}^{T}` and :math:`\mathit{model}^{C}` above. The women’s email has its own pair.

.. image:: ../../_static/images/user_guide/models/xlearn56_many.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: M and W share one control classifier. Each pair trains two effect models.

.. hint::

   Set ``control="No E-Mail"`` for the Hillstrom labels. :doc:`XLearner </api/models/XLearner>` returns one uplift column per active treatment.

.. _#x_learner-when-to-use:

When should you use an X-learner?
=================================

Try it when group sizes differ substantially or the effect follows a simpler pattern than the visit probabilities. Errors in the visit models carry into the targets, and a tiny group can still give unreliable predictions. Compare against the S- and T-learners on held-out data using :doc:`cross-validation <../metrics/validation>`.

A causal interpretation requires comparable groups given pre-treatment features and a positive chance of each option for the customers being compared.

.. _#x_learner-examples:

Python examples
===============

Fit XLearner on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
   from sklift.datasets import fetch_hillstrom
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
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

The :doc:`Hillstrom tutorial </tutorials/x-learner-hillstrom>` compares the X-, T- and :doc:`DR-learners <dr_learner>` on the same test customers.

What if we account for predictable differences in both outcomes and assignment before learning the effect? That’s the idea behind the :doc:`R-learner <r_learner>`.

References
==========

1️⃣ Künzel, S. R., Sekhon, J. S., Bickel, P. J. and Yu, B. (2019). `Meta-learners for estimating heterogeneous treatment effects using machine learning <https://pmc.ncbi.nlm.nih.gov/articles/PMC6410831/>`__\ . We apply Algorithm 3 separately to each treatment and the shared control.
