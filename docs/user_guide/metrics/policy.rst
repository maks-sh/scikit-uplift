.. _#choosing-and-evaluating-a-policy:
.. _treatment-policy:

Evaluating a treatment policy
*****************************

**Policy value** is the expected outcome across all eligible customers if we follow a given rule. In the Hillstrom experiment, we can estimate the share who would visit within two weeks if we :doc:`chose an email for each customer <../policies/choosing-a-treatment>`.

Would personalization bring more visitors? Our doubly robust estimates depend on the comparison. The gain is **+8.17 percentage points** over sending no email and **−0.16 percentage points** relative to sending everyone the men’s email (M). The second difference is too uncertain to declare a winner.

How can we estimate both differences before sending another email? We used 70% of Hillstrom customers to train the T-learner and choose the best single email. We kept the other 30% for evaluation.

.. image:: ../../_static/images/user_guide/policies/hillstrom-eval-split.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: 44,800 customers for training and 19,200 for evaluation.

.. _policy-from-predictions-to-a-decision:

Which outcomes can we observe?
==============================

.. carousel::
   :local:

   .. _#evaluation-1:

   1. Recall the recommendations
   -----------------------------

   Our policy recommends the men’s email (M) for #33042, #30038 and #17366 and the women’s email (W) for #21955.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Our policy recommends the men’s email (M) for #33042, #30038 and #17366 and the women’s email (W) for #21955.

   .. _#evaluation-2:

   2. Reveal the experiment
   ------------------------

   The experiment assigned an action at random. We know whether each customer visited after that assignment.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The experiment assigned an action at random. We know whether each customer visited after that assignment.

   .. _#evaluation-3:

   3. Find the matches
   -------------------

   A match means the experiment assigned the recommended action. Customers #33042, #21955 and #17366 all match. Only #17366 visited.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A match means the experiment assigned the recommended action. Customers #33042, #21955 and #17366 all match. Only #17366 visited.

   .. _#evaluation-4:

   4. What about a mismatch?
   -------------------------

   Customer #30038 received W and did not visit. Would they have visited with M? That outcome is missing. This is the :ref:`fundamental problem of causal inference <#fundamental-problem>`.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The policy recommends M for #30038. We observed no visit with W and cannot observe what would have happened with M.

   .. _#evaluation-5:

   5. Count matches across the test set
   ------------------------------------

   Of the 6,381 customers whose assignments matched our policy, 1,174 visited. How can we use that count to estimate a rate for all 19,200 customers?

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Of the 6,381 customers whose assignments matched our policy, 1,174 visited. How can we use that count to estimate a rate for all 19,200 customers?

.. _#what-would-happen-if-we-followed-the-rule:

Policy value and policy gain
============================

To estimate the value of a policy, we need to account for all 19,200 test customers, including those whose assignments did not match its recommendations.

**Policy gain** measures how much that outcome changes compared with a reference policy. We’ll start with no email, then compare with sending M to everyone.

.. math::

   \text{Policy gain}=V(\text{policy})-V(\text{reference})

.. _#two-ways-to-estimate-value:

Inverse propensity scoring (IPS)
================================

We observe the outcome under the recommended action only on matches. IPS gives those observations more weight to account for the chance of seeing them.

.. carousel::
   :local:

   .. _#evaluation-6:

   1. Find the probability of a match
   ----------------------------------

   Hillstrom assigned M, W or no email with equal probability. For a customer whose recommendation is M, only the first assignment matches. The same one-in-three chance applies to any fixed recommendation.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Hillstrom assigned M, W or no email with equal probability. For a customer whose recommendation is M, only the first assignment matches. The same one-in-three chance applies to any fixed recommendation.

   .. _#evaluation-7:

   2. Weight each match
   --------------------

   The assignment probability is called the propensity. Its reciprocal gives the weight. Here each match represents three customers on average.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The assignment probability is called the propensity. Its reciprocal gives the weight. Here each match represents three customers on average.

   .. _#evaluation-8:
   .. _#count-the-weighted-visits:

   3. Count weighted visitors
   ----------------------------

   Multiply the observed visit indicator by three on matches. A mismatch contributes zero to the IPS sum, even if the customer visited.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-8.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Multiply the observed visit indicator by three on matches. A mismatch contributes zero to the IPS sum, even if the customer visited.

   .. _#evaluation-9:

   4. Divide by the full test size
   -------------------------------

   The 1,174 visitors among the matches each carry a weight of 3, giving a weighted count of 3,522. Divide by all 19,200 test customers, including those whose actions did not match.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-9.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The 1,174 visitors among the matches each carry a weight of 3, giving a weighted count of 3,522. Divide by all 19,200 test customers, including those whose actions did not match.

   .. _#evaluation-10:

   5. Compare with no email
   ------------------------

   Now recommend no email to everyone. Of 6,429 customers assigned no email, 659 visited. Apply the same weight and denominator to compare the two rules.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-eval-10.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Now recommend no email to everyone. Of 6,429 customers assigned no email, 659 visited. Apply the same weight and denominator to compare the two rules.

For customer i, let Iᵢ be 1 for a match and 0 otherwise, Yᵢ the observed visit indicator and pᵢ the probability that the experiment assigns the recommended action. Average over all n test customers.

.. math::

   \widehat V_{\mathrm{IPS}}=\frac{1}{n}\sum_{i=1}^n\frac{I_iY_i}{p_i}

.. container:: guide-details

   Why not divide by the number of matches?

   Here 1,174 / 6,381 ≈ 18.40%. This is self-normalized IPS because every match has the same weight. In general, divide the weighted count of visitors by the sum of match weights. A simple average can overrepresent customers whose recommended action was more likely to be assigned.

.. _#doubly-robust:

Can we use the other 12,819 customers?
======================================

The **doubly robust (DR)** estimator starts with a prediction for everyone. For each customer, predict the probability of a visit under the recommended email. Call it mᵢ. On matches we can check that prediction against the observed visit and correct the average.

Customer #33042 received M and did not visit. The second row shows what we would put into each estimate if the experiment had assigned W instead.

.. image:: ../../_static/images/user_guide/policies/policy-ips-dr.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: For a matched nonvisitor IPS contributes 0 and DR −0.22. For a mismatch IPS contributes 0 and DR 0.11.

Suppose we predicted 11% for #33042. The customer received M and didn’t visit, so we subtract 3 × 0.11. The result, −0.22, is a contribution to an average. It can be negative even though a probability cannot.

.. math::

   \widehat V_{\mathrm{DR}}=\frac{1}{n}\sum_{i=1}^n\left[m_i+\frac{I_i}{p_i}(Y_i-m_i)\right]

Hillstrom gives us the assignment probabilities by design. This is the same protection we saw in the :doc:`DR-learner <../models/dr_learner>`.

.. _#double-robustness:

Why “doubly robust”?
--------------------

With overlap and randomized assignment, either component can be enough for the estimate to converge to the policy value. A correct component does not guarantee a precise estimate in a small sample.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - Outcome model
     - Assignment probabilities
     - Consistent DR estimate?
   * - Correct
     - Correct
     - Yes
   * - Correct
     - Incorrect
     - Yes
   * - Incorrect
     - Correct
     - Yes
   * - Incorrect
     - Incorrect
     - No guarantee

.. hint::

   In scikit-uplift, use :doc:`evaluate_policy </api/metrics/evaluate_policy>` to estimate policy value. Follow the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` to reproduce the comparison.

.. _#the-hillstrom-experiment:

Three policies on the same test set
===================================

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - Policy
     - Matches
     - IPS
     - DR
   * - No email
     - 6,429
     - 10.30%
     - 10.20%
   * - Always M
     - 6,400
     - 18.50%
     - 18.52%
   * - Personalized
     - 6,381
     - 18.34%
     - 18.36%

**Does sending email help?** Compared with no email, the personalized policy raises the estimated visit rate by 8.05 percentage points with IPS and 8.17 with DR. We calculate differences before rounding.

.. _#comparing-two-targeting-rules:

Does personalization help?
==========================

M was the best single email on the training set. Both policies recommend M to 10,669 test customers, so their contributions cancel in the difference. Only the 8,531 customers for whom the personalized policy chooses W can change the result.

.. _policy-id1:

.. container::

   .. figure:: ../../_static/images/user_guide/policies/policy92_comparison.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The personalized rule recommends M for 10,669 customers and W for 8,531, with an estimated visit rate of 18.36%. Sending M to all 19,200 customers gives an estimated 18.52%.

      Bar widths show how many customers each policy assigns to each email. The visit rates are doubly robust estimates.

Using DR, personalization comes out **0.16 percentage points behind** sending M to everyone. How precise is that estimate?

.. _#can-we-trust-the-comparison:

How certain is the difference?
==============================

Resample test customers with replacement, keeping both policies’ contributions together for each customer. Recalculate the difference on each sample. This paired bootstrap gives a 95% interval from −1.03 to +0.68 percentage points.

.. image:: ../../_static/images/user_guide/policies/policy92_interval.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Does personalization bring more visitors? −0.16 pp (95% CI −1.03, +0.68)

**The interval includes zero.** This test leaves room for both a loss and a gain from personalization. We have no clear evidence that it beats sending M to everyone.

Keep the rules fixed during :doc:`validation <validation>`. Rare matches carry large weights and can make estimates unstable. If the experiment never assigned a recommended action to some customers, we cannot evaluate it for them from these data alone.

Both email policies contact everyone. :doc:`What if the budget only covers part of the audience? <budget>`

Python examples
===============

Use the same personalized recommendations and outcome predictions for both comparisons. Change the reference action from no email to the men’s email. Requires scikit-uplift 0.9.0 or later.

.. code-block:: python

   import pandas as pd
   from sklearn.linear_model import LogisticRegression
   from sklearn.model_selection import train_test_split
   from sklearn.preprocessing import StandardScaler
   from sklift.datasets import fetch_hillstrom
   from sklift.models import TLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   control = "No E-Mail"
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)
   features = ["recency", "history", "mens", "womens", "newbie"]
   scaler = StandardScaler()
   X_train = scaler.fit_transform(X.loc[train, features])
   X_test = scaler.transform(X.loc[test, features])
   model = TLearner(LogisticRegression(max_iter=1000, tol=1e-8), control=control)
   model.fit(X_train, y.loc[train], arm.loc[train])
   scores = pd.DataFrame(model.predict(X_test), index=test,
                         columns=model.treatment_labels_)
   from sklift.metrics import recommend_treatment

   actions = recommend_treatment(scores, control=control)
   from sklift.metrics import evaluate_policy

   predictions = pd.DataFrame(model.predict_outcomes(X_test), index=test,
                              columns=model.outcome_labels_)
   options = dict(propensity={label: 1 / 3 for label in predictions},
                  outcome_predictions=predictions)

   for reference in [control, "Mens E-Mail"]:
       result = evaluate_policy(
           y.loc[test], arm.loc[test], actions, control=reference, **options
       )
       print(f"Personalized: {result.value:.2%}")
       print(f"{reference}: {result.control_value:.2%}")
       print(f"Gain vs {reference}: {100 * result.gain:+.2f} pp")

**Full notebook** · :doc:`Multiple treatments on Hillstrom </tutorials/multi-treatment-uplift>`

.. _policy-references:

References
==========

1️⃣ Dudík, Langford & Li (2011). `Doubly Robust Policy Evaluation and Learning <https://arxiv.org/abs/1103.4601>`__\ .

2️⃣ Athey & Wager (2021). `Policy Learning with Observational Data <https://doi.org/10.3982/ECTA15732>`__\ .
