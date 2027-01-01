.. _#validating-a-treatment-policy:
.. _treatment-policy-validation:

Validating a treatment policy
*****************************

In the :doc:`Hillstrom campaign <budget>`, we could email up to 25% of customers. Should we use every slot, or would contacting only the top 10% bring more visitors? If we try several cutoffs, **can we trust the highest gain we see?**

To **choose a limit**, :ref:`split the data <#which-rule-should-we-use>` and compare candidate policies on validation folds. To **measure uncertainty** for two fixed policies, use a :ref:`paired bootstrap <#how-precise-is-the-gain>` on independent test customers.

.. _#when-should-we-choose-the-cutoff:

Why do we need a separate test set?
===================================

.. _choose-email-cutoff:

A policy can win because it works well or because it got lucky. To isolate luck, let’s simulate a campaign where we know the true effect. The first four slides illustrate one possible run. The last shows the results across 1,024 runs.

.. carousel::
   :local:

   .. _#validation-step-1:

   1. Start with zero effect
   -------------------------

   Suppose email changes nobody’s chance of visiting. Every targeting policy has the same true gain over no email.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Email and no email give the same visit probability.

   .. _#validation-step-2:

   2. Try eight policies
   ---------------------

   Each dot estimates the gain of one policy on the same sample. Each line shows its 95% interval. Sampling noise moves the dots away from zero.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: F has the highest estimate. Only its interval excludes zero.

   .. _#validation-step-3:

   3. Pick the highest estimate
   ----------------------------

   Policy F wins. Even its lower bound is above zero. Reporting this as evidence of a benefit would be a false positive.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: F has the highest estimate. Only its interval excludes zero.

   .. _#validation-step-4:

   4. Test the same winner on fresh data
   -------------------------------------

   Keep F fixed. On independent customers, the interval in this example includes zero. The advantage that helped F win did not carry over.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The test interval for F crosses zero.

   .. _#validation-step-5:

   5. Repeat the experiment 1,024 times
   ------------------------------------

   Count how often the entire test interval is positive. Choosing the winner on the test set itself produced nearly five times as many false positives in this simulation.

   .. _validation-id1:

   .. container::

      .. image:: ../../_static/images/user_guide/policies/policy-validation-5.svg
         :align: center
         :width: 100%
         :class: intro-art
         :alt: 22 false positives with separate validation versus 106 with test selection.

This is **selection bias**. When we pick the largest estimate, we also tend to pick a favorable error. A two-sided 95% interval for a single prespecified policy leaves 2.5% in each tail. Only the upper tail produces a false claim of benefit here. Searching the test set changes those odds.

.. container:: guide-details

   How the simulation worked

   Each test had 6,000 customers. Email probabilities varied by customer and averaged 5.5%. The doubly robust estimator used the true assignment probabilities and outcome means. We used two-sided 95% normal intervals. The rates depend on this design. A one-sided 5% test would put all 5% in one tail. Choose the test in advance.

.. _#which-rule-should-we-use:

How should we split the data?
=============================

Let’s rewind to the original Hillstrom split. How would we choose a limit before seeing test outcomes? Use only the 44,800 development customers to compare coverage limits of 10%, 20% and 25%. For each customer, compare the predicted uplifts for the men’s email (M) and the women’s email (W). Rank customers by the higher estimate. Skip anyone for whom neither estimate is positive.

.. carousel::
   :local:

   .. _#validation-step-6:

   1. Set aside the final test set
   -------------------------------

   The original 70/30 split leaves 19,200 customers outside model selection. We have already seen their results in this guide, so this is a retrospective demonstration. If those results influence a decision, confirm it on fresh data.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: 44,800 development customers and 19,200 held out.

   .. _#validation-step-7:

   2. Create four folds
   --------------------

   Stratify by experimental assignment. Each fold should contain men’s email (M), women’s email (W) and no email.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Create four folds — Stratify by experimental assignment. Each fold should contain men’s email (M), women’s email (W) and no email.

   .. _#validation-step-8:

   3. Train on three folds
   -----------------------

   Fit preprocessing and the model on 33,600 customers. For the remaining 11,200, choose actions before looking at visits. At 25% coverage, that leaves 2,800 email slots.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-8.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Train on three folds — Fit preprocessing and the model on 33,600 customers. For the remaining 11,200, choose actions before looking at visits. At 25% coverage, that leaves 2,800 email slots.

   .. _#validation-step-9:

   4. Rotate the validation fold
   -----------------------------

   Fit a fresh pipeline for each split. Each customer gets one out-of-fold decision per candidate policy from a model trained without that customer.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-9.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Rotate the validation fold — Fit a fresh pipeline for each split. Each customer gets one out-of-fold decision per candidate policy from a model trained without that customer.

   .. _#validation-step-10:

   5. Compare the policies
   -----------------------

   Estimate :doc:`IPS gain <policy>` over no email on all 11,200 customers in each fold. The folds are equal in size, so average their gains. At 25% coverage the T-learner gave the highest estimate in all four folds.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-10.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Mean IPS gains at 10%, 20% and 25% coverage were 1.28, 2.02 and 2.38 percentage points.

   .. _#validation-step-11:

   6. Refit and test once
   ----------------------

   Refit on 44,800 customers and freeze the 25% policy. On the 19,200 held-out customers it sends 4,800 emails. IPS estimates a gain of 2.91 percentage points. DR gives 2.81 points for the same decisions, matching the budget curve.

   .. image:: ../../_static/images/user_guide/policies/policy-validation-11.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Refit on 44,800 customers and select one in four on the test set.

.. container:: guide-details

   How we reproduced the Hillstrom comparison

   Use the :doc:`tutorial’s 70/30 split </tutorials/multi-treatment-uplift>` (seed 42). Sort the development rows by assignment with ``Womens E-Mail`` first, then ``Mens E-Mail`` and ``No E-Mail``. Use the tutorial’s ``assignment.sort_values()`` to match the row order within each group. Then create four shuffled folds stratified by assignment (seed 42).

   Refit ``StandardScaler`` and the logistic T-learner within each fold. Apply ``treatment_policy_at_budget`` separately at 1,120, 2,240 and 2,800 emails, then use ``evaluate_policy`` with assignment probabilities of ⅓. Compute means before rounding. These estimates compare only the three limits we tried.

.. hint::

   In scikit-uplift, :doc:`make_policy_scorer </api/metrics/make_policy_scorer>` estimates value or gain with IPS. It does not enforce a budget. For a capped policy, :doc:`allocate each fold’s budget <budget>` first and score those decisions with ``evaluate_policy``.

.. warning::

   Align features, assignments, outcomes and weights by unique customer ID. Passing misordered weights as a NumPy array can reverse the sign of predicted uplift.

.. _#how-do-we-keep-customer-ids-aligned:

.. container:: guide-details

   **How do we keep customer IDs aligned?**

   Consider one split with email (1) and no email (0), each assigned with probability 0.5. We have two tables in different orders. The training weights start with customer 14, but the training features start with 11. Use ``.loc`` to select the weights, outcomes and assignments in the order of the feature rows.

   Here :doc:`TLearner </api/models/TLearner>` fits a weighted mean visit rate in each group. The weights affect training only. The scorer uses the known assignment probabilities to evaluate the rule on a separate validation fold.

   .. code-block:: python

      import pandas as pd
      from sklearn.dummy import DummyRegressor
      from sklift.metrics import make_policy_scorer
      from sklift.models import TLearner

      X = pd.DataFrame({"visits_last_month": [1] * 8}, index=range(11, 19))
      email = pd.Series([0, 1] * 4, index=X.index)
      visit = pd.Series([0, 1, 1, 0, 0, 1, 0, 0], index=X.index)
      weights = pd.Series({14: 1, 13: 1, 12: 2, 11: 2})

      train = X.loc[[11, 12, 13, 14]]
      valid = X.loc[[18, 15, 16, 17]]
      model = TLearner(DummyRegressor(), control=0)
      model.fit(
          train, visit.loc[train.index], email.loc[train.index],
          sample_weight=weights.loc[train.index],
      )

      gain = make_policy_scorer("gain", email, propensity={0: 0.5, 1: 0.5})
      print(gain(model, valid, visit.loc[valid.index]))  # 0.5

   The weighted visit rates are 2/3 with email and 1/3 without it, so the rule recommends email to everyone. In validation, only customer 16 visited and received an email. Neither control customer visited. The IPS gain is :math:`(1 / 0.5 - 0) / 4 = 0.5`. Four customers illustrate the calculation but give little evidence about the value of a campaign.

   Keep unique, nonmissing IDs when splitting the data. The scorer looks up assignments by the index of the validation outcome Series. In scikit-uplift 0.9, passing ``visit.loc[15:18]`` here raises ``ValueError`` because ``valid`` starts with customer 18. Passing the original ``weights`` directly to ``fit`` also raises ``ValueError``. Passing ``weights.to_numpy()`` hides the mismatch. It assigns weights by position and reverses the predicted uplift in this example from +1/3 to −1/3.

.. _#how-do-we-tune-an-r-learner-and-test-one-rule:

.. container:: guide-details

   **How do we tune an R-learner and test one rule?**

   .. _tune-r-spline:

   Now let the email help some customers and hurt others. We measure the change in seven-day profit from the previous week, in dollars, including email costs. The generator’s ``effect`` is already net of email costs. Do not subtract them again. In the experiment, each customer has a 20% chance of email and an 80% chance of no email. The following code generates three independent samples of 6,000 customers each. All five features are measured before assignment. Run the blocks in order.

   .. code-block:: python

      """Choose an email rule, then estimate its gain on new customers."""
      import numpy as np
      from sklearn.linear_model import Ridge
      from sklearn.model_selection import StratifiedKFold
      from sklearn.pipeline import make_pipeline
      from sklearn.preprocessing import SplineTransformer

      from sklift.metrics import evaluate_policy
      from sklift.models import RLearner

      allocation = {0: 0.8, 1: 0.2}
      alphas = (0.1, 1, 10, 100, 1000)

      def customers(split):
          rng = np.random.default_rng([115, 68, split])
          X = rng.uniform(-1, 1, (6000, 5))
          w = rng.binomial(1, allocation[1], len(X))
          # The effect on profit already accounts for the cost of sending the email.
          effect = 0.35 * np.sin(np.pi * X[:, 1])
          y = X[:, 0] + w * effect + rng.normal(size=len(X))
          return X, w, y

   **1. Train.** A spline lets the effect curve bend. Ridge shrinks the spline coefficients to limit overfitting. Choose its penalty ``alpha`` using four folds of the training sample. In each split, fit the spline and the :doc:`R-learner </api/models/RLearner>` on the training folds. Its three internal folds estimate the outcome residuals.

   .. code-block:: python

      def fit_rule(X, w, y, alpha):
          effect = make_pipeline(
              SplineTransformer(n_knots=4, include_bias=False),
              Ridge(alpha=alpha),
          )
          model = RLearner(Ridge(), effect, cv=3, random_state=41)
          return model.fit(X, y, w, propensity=allocation)

      X, w, y = customers(0)
      folds = StratifiedKFold(4, shuffle=True, random_state=28)
      loss = np.zeros(len(alphas))
      for train, valid in folds.split(X, w):
          m = Ridge().fit(X[train], y[train]).predict(X[valid])
          for j, alpha in enumerate(alphas):
              model = fit_rule(X[train], w[train], y[train], alpha)
              tau = model.predict(X[valid])[:, 0]
              error = y[valid] - m - (w[valid] - allocation[1]) * tau
              loss[j] += error @ error

      alpha = alphas[np.argmin(loss)]
      model = fit_rule(X, w, y, alpha)
      arms = [Ridge().fit(X[w == k], y[w == k]) for k in (0, 1)]

   On each held-out fold, ``m`` predicts profit change from features alone. The model predicts the email effect ``tau`` for the same customers. **R-loss** measures how well ``tau`` explains the remaining variation. We sum squared errors over the same rows for every penalty and refit the winner. The two extra regressions in ``arms`` predict outcomes under each action for :doc:`policy evaluation <policy>`.

   **2. Validate.** Send email when the predicted effect exceeds the cutoff. Compare three cutoffs on validation customers only. For a target email rate of 20%, we could instead freeze the 80th percentile of validation scores. The test rate may differ. A strict :doc:`budget <budget>` needs a rule that accounts for the whole batch.

   The ``evaluate`` function calls :doc:`evaluate_policy </api/metrics/evaluate_policy>` with the known allocation and both outcome predictions.

   .. code-block:: python

      def evaluate(sample, cutoff, draws=None):
          features, assigned, outcome = sample
          policy = (model.predict(features)[:, 0] > cutoff).astype(int)
          means = np.column_stack([a.predict(features) for a in arms])
          return evaluate_policy(
              outcome, assigned, policy, control=0, propensity=allocation,
              outcome_predictions=means, outcome_labels=[0, 1],
              n_bootstrap=draws, random_state=13,
          )

      validation = customers(1)
      cutoffs = (0, 0.05, 0.10)
      cutoff = max(cutoffs, key=lambda c: evaluate(validation, c).gain)

   **3. Test once.** Keep the model and cutoff fixed. Estimate the gain on the third sample.

   .. code-block:: python

      test = customers(2)
      result = evaluate(test, cutoff, draws=1999)
      selected = model.predict(test[0])[:, 0] > cutoff
      low, high = result.gain_interval
      print(f"alpha={alpha}, cutoff=${cutoff:.2f}")
      print(f"Rule selects {selected.sum():,} of {len(selected):,} ({selected.mean():.0%})")
      print(f"gain=${result.gain:.2f}, 95% interval [${low:.2f}, ${high:.2f}]")

   Here ``alpha=10`` and the cutoff is **$0.05**. The experiment assigned email with probability **20%**. The fitted policy would email **41%** of the test customers (2,460 of 6,000). The estimated gain over sending no email is **$0.10 per eligible customer**, including those we would skip. The 95% bootstrap interval runs from $0.06 to $0.14. If we use this result to change the rule, we need a fresh test sample.

   See :doc:`the email policy tutorial </tutorials/compare-targeting-policies>` for a comparison of two rules on the same customers.

.. _#how-precise-is-the-gain:

How precise is the estimated gain?
==================================

Now switch from choosing a budget to comparing :doc:`two fixed Hillstrom policies <policy>` without a budget cap. The estimated visit rates were 18.36% for personalized emails and 18.52% for always sending the men’s email (M). How much could the difference of −0.16 percentage points vary across test samples?

Draw 19,200 test customers with replacement. Whenever a customer appears, take both policy contributions together. Compute the difference of the two means on that draw. Repeat and keep the middle 95% of the differences.

.. image:: ../../_static/images/user_guide/policies/policy-validation-paired.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Each resampled customer carries both contributions. The 95% interval runs from −1.03 to +0.68 pp.

**The interval includes zero.** We cannot tell whether personalization helped or hurt. This interval describes uncertainty for two fixed policies. It excludes the variability of retraining or tuning them.

.. container:: guide-details

   Bootstrap assumptions and missing matches

   For a fixed policy, :doc:`bootstrap intervals </api/metrics/evaluate_policy>` capture variation across test samples. Draw independent customer rows with replacement, keeping the sample size fixed. Each row carries its assignment, outcome, assignment probabilities, recommendation and any predictions.

   Use the same draw for the policy and control. Subtract their values **within each draw** to get the gain. For 95% intervals, take the 2.5th and 97.5th percentiles of the repeated estimates for each of the three quantities. A gain interval spanning zero is compatible with both a loss and a benefit.

   If no experimental assignments match a rule, its value interval is undefined. If the rules differ, the gain interval needs matches for both policies among customers where they disagree. Few matches can make an interval unreliable. Resampling cannot supply missing evidence.

   Use these intervals on an independent test sample. They exclude variation from training and tuning. In cross-validation, one customer’s outcome can influence another’s prediction. A :doc:`shared budget <budget>` can also link decisions across customers. Resampling fixed rows misses these links.

.. _#from-offline-to-online:

From offline evaluation to an online experiment
===============================================

.. _validation-do-the-predicted-effects-match-the-experiment:

A policy can choose the right email while overstating its effect. Check :ref:`calibration for each email <#do-the-predicted-effects-match-the-experiment>` before using predicted gains to forecast visits.

The next campaign may reach different customers at a different time. Will the selected policy still bring more visitors? :doc:`Run an A/B test <../policies/ab_test>` against the current policy to find out.

Python examples
===============

Reproduce the interval for the two fixed policies without a budget cap. The paired bootstrap uses the same customers for both policies in each of 2,000 draws. The 95% interval includes zero, so the data do not establish a winner. Requires scikit-uplift 0.9.0 or later.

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

   result = evaluate_policy(
       y.loc[test], arm.loc[test], actions, control="Mens E-Mail",
       n_bootstrap=2000, random_state=42, **options,
   )
   low, high = result.gain_interval
   print(f"Gain vs men's email: {100 * result.gain:+.2f} pp")
   print(f"95% interval: [{100 * low:+.2f}, {100 * high:+.2f}] pp")

**Full notebook** · :doc:`Multiple treatments on Hillstrom </tutorials/multi-treatment-uplift>`

.. _validation-references:

References
==========

1️⃣ Cawley & Talbot (2010). `On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation <https://www.jmlr.org/papers/v11/cawley10a.html>`__\ .

2️⃣ Efron (1979). `Bootstrap Methods: Another Look at the Jackknife <https://doi.org/10.1214/aos/1176344552>`__\ .

3️⃣ Dudík, Langford & Li (2011). `Doubly Robust Policy Evaluation and Learning <https://arxiv.org/abs/1103.4601>`__\ .

4️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ .
