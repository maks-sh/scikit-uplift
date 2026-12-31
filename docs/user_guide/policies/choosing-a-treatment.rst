.. _#choosing-a-treatment:

Choosing between multiple treatments
************************************

Which action gives each customer the highest chance of visiting within two weeks? We can send the men’s email (M), send the women’s email (W) or send nothing. Both emails have the same negligible cost, and we can contact everyone. We’ll consider a :doc:`shared budget <../metrics/budget>` later.

In the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`, we train a :doc:`T-learner <../models/two_models>` with one model per action. Each model estimates the probability of a visit. Let’s follow three customers from the test set. We’ll calculate uplift in percentage points (pp) using the rounded probabilities shown below.

.. carousel::
   :local:

   .. _#choose-1:

   1. Predict visits under each action
   -----------------------------------

   Read across each row. For customer #33042, the predicted chance of visiting is 4.7% without an email, 11.0% with M and 7.3% with W.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-choice-1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: #33042 0 4.7%, M 11.0%, W 7.3%; #30038 0 29.8%, M 33.7%, W 22.7%; #21955 0 7.8%, M 14.4%, W 15.5%

   .. _#choose-2:

   2. Estimate the effect of each email
   ------------------------------------

   Subtract the same customer’s no-email probability from each email prediction. For #30038, sending W could reduce the chance of a visit by 7.1 points.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-choice-2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: #33042 M 11.0 − 4.7 = +6.3, W 7.3 − 4.7 = +2.6; #30038 M 33.7 − 29.8 = +3.9, W 22.7 − 29.8 = −7.1; #21955 M 14.4 − 7.8 = +6.6, W 15.5 − 7.8 = +7.7

   .. _#choose-3:

   3. Include the option of no email
   ---------------------------------

   Sending nothing is our baseline. Its uplift relative to itself is zero, so we can compare all three actions on the same scale.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-choice-3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: #33042 0 0 pp, M +6.3 pp, W +2.6 pp; #30038 0 0 pp, M +3.9 pp, W −7.1 pp; #21955 0 0 pp, M +6.6 pp, W +7.7 pp

   .. _#choose-4:

   4. Choose the best action
   -------------------------

   Pick the largest positive uplift in each row. M wins for #33042 and #30038. W wins for #21955.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-choice-4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: #33042 0 0 pp, M +6.3 pp, W +2.6 pp; #30038 0 0 pp, M +3.9 pp, W −7.1 pp; #21955 0 0 pp, M +6.6 pp, W +7.7 pp

   .. _#choose-5:

   5. What if M is unavailable?
   ----------------------------

   Suppose the men’s collection has sold out. Compare W with no email. For #30038, sending nothing beats a predicted drop of 7.1 points.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-choice-5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: #33042 0 0 pp, W +2.6 pp; #30038 0 0 pp, W −7.1 pp; #21955 0 0 pp, W +7.7 pp

.. _choosing-a-treatment-from-predictions-to-a-decision:

The decision rule
=================

Let 0 mean no email and let each uplift estimate refer to customer x. When all three actions are available, we can write the rule as follows.

.. container:: policy-rule

   :math:`\displaystyle \pi(x)=\underset{a\in\{0,M,W\}}{\arg\max}\;\widehat{\mathrm{uplift}}_a(x),` :math:`\widehat{\mathrm{uplift}}_0(x)=0.`

The **argmax** returns the action with the highest estimated uplift. For #21955, the rule returns W. If the best email ties with no email, we send nothing.

.. hint::

   Use :doc:`recommend_treatment() </api/metrics/recommend_treatment>` to turn uplift estimates into actions. The :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` also shows how to exclude unavailable emails.

.. _#all-recommendations:

Who gets no email?
------------------

Make both emails available again and apply the rule to all 19,200 test customers. These are recommendations for a future campaign. The original experiment assigned emails at random.

.. image:: ../../_static/images/user_guide/policies/policy-recommendations.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: M for 10,669 customers, W for 8,531 and no email for zero.

**Everyone gets an email in this example.** The T-learner predicts a positive effect for M for every test customer. W sometimes scores higher, but no email never wins.

.. _choosing-a-treatment-id1:
.. _#comparing-visit-probabilities:

Do we need uplift to choose between emails?
===========================================

For one customer, we can compare the predicted visit probabilities directly. Subtracting the same baseline from both predictions preserves their order.

.. image:: ../../_static/images/user_guide/policies/hillstrom-choice-baseline.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: 11.0% minus 4.7% exceeds 7.3% minus 4.7%. The same baseline cancels.

To decide whether to send anything, include the no-email prediction in the comparison. For #30038, the 29.8% chance without email beats the 22.7% chance with W.

.. _#one-email:

What if we can send only one email?
===================================

Suppose we can send M to just one of two customers. Who should get it? Ranking by the predicted probability of a visit with M puts #30038 first. But that customer is already likely to visit without an email.

.. image:: ../../_static/images/user_guide/policies/hillstrom-choice-one.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Customer #33042 goes from 4.7% to 11.0% (+6.3 pp). Customer #30038 goes from 29.8% to 33.7% (+3.9 pp).

We’d send M to **#33042**. The predicted increase is 6.3 percentage points, compared with 3.9 for #30038. Across customers, the baselines differ, so they no longer cancel.

Python examples
===============

Reproduce the three rows in the diagrams, then make M unavailable. To match the displayed arithmetic, round visit probabilities before subtracting. Use the original scores to choose actions. Requires scikit-uplift 0.9.0 or later.

.. code-block:: python

   import pandas as pd
   from sklearn.linear_model import LogisticRegression
   from sklearn.model_selection import train_test_split
   from sklearn.preprocessing import StandardScaler
   from sklift.datasets import fetch_hillstrom
   from sklift.metrics import recommend_treatment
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

   rows = [33042, 30038, 21955]
   scores = pd.DataFrame(model.predict(X_test), index=test,
                         columns=model.treatment_labels_).loc[rows]
   visits = pd.DataFrame(model.predict_outcomes(X_test), index=test,
                         columns=model.outcome_labels_).loc[rows]
   rates = (100 * visits).round(1)
   gains = rates[scores.columns].sub(rates[control], axis=0).round(1)

   available = pd.DataFrame(True, index=rows, columns=scores.columns)
   available["Mens E-Mail"] = False
   gains["Both available"] = recommend_treatment(scores, control=control)
   gains["M unavailable"] = recommend_treatment(
       scores, control=control, available=available
   )
   print(gains.to_string())

**Full notebook** · :doc:`Multiple treatments on Hillstrom </tutorials/multi-treatment-uplift>`

Now lift the budget limit and make both emails available again. Across all 19,200 Hillstrom test customers, would choosing M or W for each customer bring more visitors than sending M to everyone? Let’s :doc:`evaluate both policies <../metrics/policy>`.

.. _choosing-a-treatment-references:

References
==========

1️⃣ Künzel et al. (2019). `Metalearners for estimating heterogeneous treatment effects using machine learning <https://doi.org/10.1073/pnas.1804597116>`__\ .

2️⃣ Athey & Wager (2021). `Policy Learning with Observational Data <https://doi.org/10.3982/ECTA15732>`__\ .
