.. _#sharing-a-campaign-budget:
.. _multi-treatment-budget:

Sharing a campaign budget
*************************

Both :doc:`email policies <policy>` would email all 19,200 Hillstrom test customers. Now suppose the next campaign has **one shared limit of 4,800 emails** for the men’s and women’s offers combined. We can reach at most 25% of customers. Who should get an email, and which one?

.. _#equal-treatment-costs:

When both emails cost the same
==============================

**Coverage** is the share of eligible customers we contact. The **budget** limits how much we can spend. When each email costs one unit, a budget of 4,800 units caps coverage at 25% of 19,200 customers.

Sending nothing is free. Our goal is to maximize additional visitors within two weeks. The predictions below are illustrative.

.. carousel::
   :local:

   .. _#email-budget-1:

   1. Compare each email with no email
   -----------------------------------

   Subtract the predicted visit probability without email from each prediction. For A, the men’s email (M) adds 5 percentage points and the women’s email (W) adds 2.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-budget-1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Subtract the predicted visit probability without email from each prediction. For A, the men’s email (M) adds 5 percentage points and the women’s email (W) adds 2.

   .. _#email-budget-2:

   2. Keep the best action for each customer
   -----------------------------------------

   A gets M and B gets W if there is room. For C, both emails reduce the predicted visit rate. Choosing no email gives zero uplift.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-budget-2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A gets M and B gets W if there is room. For C, both emails reduce the predicted visit rate. Choosing no email gives zero uplift.

   .. _#email-budget-3:

   3. Rank customers by their best uplift
   --------------------------------------

   B ranks above A despite a lower predicted visit probability. Send up to 4,800 emails in this order. Stop early if the remaining customers have no positive uplift.

   .. image:: ../../_static/images/user_guide/policies/hillstrom-budget-3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: B ranks above A despite a lower predicted visit probability. Send up to 4,800 emails in this order. Stop early if the remaining customers have no positive uplift.

.. _#different-treatment-costs:

What if actions have different costs?
=====================================

Ranking by uplift works here because every email uses one slot. To see where that breaks down, switch to a campaign with two contact methods and measure uplift in pounds of extra sales.

A shop has **£3 for two customers**. Mailing a postcard costs £1 and making a call costs £3. Should the shop send two cards or make one call?

Each customer can receive at most one offer. The goal is to maximize **predicted extra sales** compared with contacting nobody. We count contact costs against the budget and measure sales before deducting them.

.. _budget-id1:

.. container::

   .. image:: ../../_static/images/user_guide/policies/hillstrom-budget-choices.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Two cards predict £5 extra sales and one call £8.

.. _#what-does-the-next-pound-buy:

What does the next pound buy?
=============================

For customer 1, the model predicts £4 in extra sales per pound spent on a postcard. A call looks less attractive at £8 ÷ 3, or about £2.67 per pound. For customer 2, only the postcard is expected to help. Choosing the best ratio for each customer gives us two postcards and **£5** in predicted extra sales.

Before mailing anything, consider **replacing** the first postcard with a call. The switch costs £2 more and adds £4 in predicted sales. That gives us £2 per extra pound, twice the return from mailing the second postcard. With £3 we can make the call and expect **£8** in extra sales.

The :doc:`allocation rule </api/metrics/treatment_policy_at_budget>` ranks changes across customers by the uplift each extra pound buys. It skips unavailable actions. For equal positive uplift, it prefers the cheaper action, then the smallest label. No contact is always free and wins ties at zero uplift.

.. _#what-if-we-only-have-2:

What if we only have £2?
========================

With a **hard limit**, take the changes in order and stop at the first one that would exceed the budget. Here we can afford the first postcard but cannot switch to a call. We spend £1 and expect £4 in extra sales. The rule can miss a better combination. Two postcards would fit and bring in £5.

If the limit only needs to hold **on average**, flip a fair coin for customer 1. Send a postcard for heads and make a call for tails. Leave customer 2 out. Expected spend is £2 and predicted extra sales are £6. A single campaign can still cost £3.

.. image:: ../../_static/images/user_guide/policies/hillstrom-budget-limit.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The greedy rule spends £1 under a hard cap. Randomizing spends £2 on average.

For each customer the rule skips an option if a mix of a cheaper and a more expensive option gives at least as much predicted uplift at the same expected cost. Ranking the remaining changes gives a randomized plan that maximizes predicted uplift under the expected spending limit.

When several changes offer the same return per extra pound, they share the same probability at the cutoff. With a hard limit, ties follow row order.

.. _#who-gets-the-only-call:

Who gets the only call?
=======================

The shop now has £6 but time for only one call. For two new customers, the model predicts £8 and £7 in extra sales this week from a call, compared with £4 and £1 from a postcard.

Both calls fit the budget. Calling customer 1 and sending customer 2 a card gives £9 in predicted extra sales. But switching from a card to a call adds £4 for customer 1 and £6 for customer 2. **Call customer 2** and send customer 1 a card. We spend £4 and expect £11 in extra sales.

``treatment_policy_at_budget`` has no separate limit on calls. We can check all nine pairs here. Use 0 for no contact, 1 for a card and 2 for a call. We rank feasible pairs by total predicted gain.

.. container:: guide-details

   Check all nine combinations in Python

   .. code-block:: python

      from itertools import product
      from sklift.metrics import treatment_policy_at_budget

      gain = [[0, 4, 8], [0, 1, 7]]
      cost = [0, 1, 3]
      budget = 6
      plan = treatment_policy_at_budget(
          [row[1:] for row in gain], [1, 2], control=0,
          costs=cost[1:], budget=budget
      )
      assert plan.tolist() == [2, 2]

      best = max((gain[0][a] + gain[1][b], a, b)
                 for a, b in product(range(3), repeat=2)
                 if cost[a] + cost[b] <= budget and (a, b).count(2) <= 1)
      assert best == (11, 1, 2)

With £3, calling customer 1 alone gives the highest predicted gain (£8). In a simulation we can specify the true effects. On a separate randomized holdout, :doc:`IPS and DR <policy>` estimate mean extra sales per customer over no contact. These estimates have sampling uncertainty.

.. _#reading-the-multi-treatment-qini-curve:

Reading the multi-treatment Qini curve
======================================

The :doc:`Qini curve <qini-curve>` compares one active treatment with control. The ``overall`` strategy uses one ranking. The ``by_group`` strategy selects the same fraction from separate treatment and control rankings. A multi-treatment Qini curve can compare several actions with control. A larger budget can even change the action for a customer we already planned to contact, for example from a postcard to a call.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * -
     - Qini curve
     - Multi-treatment Qini
   * - Active treatments
     - One
     - One or more
   * - Horizontal axis
     - Audience size (possibly fractional with ``by_group``)
     - Expected total cost
   * - Vertical axis
     - Extra responses in treatment
     - Mean gain per eligible customer
   * - Decision
     - Whom to contact
     - Whom to contact and how
   * - Costs
     - Implicit
     - Can vary by action

In scikit-uplift these axes use different units. Compare policies at the same budget on the same population.

We use the same T-learner and the same 19,200 Hillstrom test customers as before. Each email costs one unit. For each budget, select the customers with the largest positive uplift for their best email. Estimate gain with DR across everyone, including those we skip.

Choose the policy and budget before looking at the outcomes of a randomized test sample. The :doc:`curve </api/metrics/multi_treatment_qini_curve>` uses predictions to decide who gets what. It then uses the experiment to estimate how much the policy helps.

* The horizontal axis shows **total expected spend** across the sample. If every email costs one unit, this is the expected number of emails.
* The vertical axis shows **estimated gain per customer** over no contact, including everyone who received nothing. Use the same :doc:`IPS or DR estimates <policy>` as for a fixed policy.

.. image:: ../../_static/images/user_guide/policies/hillstrom-budget-curve.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: On 19,200 Hillstrom customers, DR gain is 2.81 pp at 4,800 emails and 8.17 pp at full coverage.

At 4,800 emails, the estimated visit rate rises by 2.81 percentage points over no email. Across all 19,200 customers that means about 540 additional visitors within two weeks. At full coverage we recover the +8.17 points from the previous page.

The 25% cap comes from the campaign budget. We show the rest of the curve to explain the trade-off. Choosing a cutoff from these test results would bias the evaluation. :doc:`How can we compare limits using training data alone? <validation>`

At zero spend, each customer gets the best available free action. If everyone gets control, the curve starts at zero. Otherwise the estimated gain can already be positive or negative. Spending stops when no change improves predicted uplift.

Between points the line represents randomized choices. Estimated gain can fall even when predicted uplift rises. For a hard budget, evaluate the actual assignments separately.

The :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` uses a smaller budget of 1,920 emails (10%). When you :doc:`plot the curve </api/viz/plot_multi_treatment_qini>`, compare the gain at that limit with the gain at 4,800 emails (25%) here.

.. hint::

   In scikit-uplift, use :doc:`treatment_policy_at_budget </api/metrics/treatment_policy_at_budget>` for a single budget. Use :doc:`multi_treatment_qini_curve </api/metrics/multi_treatment_qini_curve>` to compare budgets and :doc:`plot_multi_treatment_qini </api/viz/plot_multi_treatment_qini>` to plot the curve.

Sverdrup et al. express the budget per customer. Divide total cost by the number of eligible customers to use that scale.

Once you choose a budget, :doc:`validate the policy <validation>` on fresh data. Picking the highest point and reporting it on the same sample can overstate the gain.

Python examples
===============

Share one budget of 4,800 emails across both offers. Check the number sent and estimate the gain across all 19,200 customers, including those who receive no email. Requires scikit-uplift 0.9.0 or later.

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
   from sklift.metrics import treatment_policy_at_budget

   limit = len(test) // 4
   actions = treatment_policy_at_budget(scores, control=control, budget=limit)
   assert (actions != control).sum() <= limit
   print(pd.Series(actions).value_counts())
   from sklift.metrics import evaluate_policy

   predictions = pd.DataFrame(model.predict_outcomes(X_test), index=test,
                              columns=model.outcome_labels_)
   options = dict(propensity={label: 1 / 3 for label in predictions},
                  outcome_predictions=predictions)

   result = evaluate_policy(y.loc[test], arm.loc[test], actions,
                            control=control, **options)
   print(f"Gain over no email: {100 * result.gain:+.2f} pp")

**Full notebook** · :doc:`Multiple treatments on Hillstrom </tutorials/multi-treatment-uplift>`

.. _budget-references:

References
==========

1️⃣ Sverdrup et al. (2024, online). `Qini Curves for Multi-Armed Treatment Rules <https://doi.org/10.1080/10618600.2024.2418820>`__\ .
