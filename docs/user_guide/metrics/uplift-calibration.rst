.. _#metric-calibration:

Uplift calibration
******************

.. _#plotting-uplift-calibration:
.. _uplift-calibration-plot:

Suppose we double every predicted uplift. The same customers still make the top 20%, and Uplift@k, AUUC, the Qini coefficient and both RATE scores stay the same. Yet a campaign forecast of 100 additional visits becomes 200. **Which forecast should we trust?**

.. image:: ../../_static/images/user_guide/metrics/met67_cal.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Doubling all four predictions preserves customer order.

What is uplift calibration?
===========================

**Uplift calibration** tells us whether predicted effects match average treatment effects among customers with similar predictions. If a model predicts a lift of 5 percentage points (pp), do customers with that score visit the website about 5 pp more often when we email them?

.. image:: ../../_static/images/user_guide/metrics/cal87_match.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: An 18% visit rate with email and 13% without agree with a prediction of +5 pp.

We can observe only one outcome per customer. To check a prediction, compare treatment and control within the same score range on a randomized test set that the model has never seen.

.. _#uplift-calibration-bands:

How do we build a calibration curve?
====================================

Return to :ref:`Model A and the 100 fictional customers from the Introduction <#compare>`. Use the same five bands as in :doc:`Uplift by percentile <uplift-by-percentile>`. Each band gives one point for the probability of a visit within two weeks.

.. carousel::
   :local:

   .. _#calibration-step-1:

   1. Rank by predicted uplift
   ---------------------------

   Sort the test customers from highest to lowest prediction. Keep each customer’s actual email assignment and visit outcome with their score.

   .. image:: ../../_static/images/user_guide/metrics/cal87_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Sort the test customers from highest to lowest prediction. Keep each customer’s actual email assignment and visit outcome with their score.

   .. _#calibration-step-2:

   2. Split the ranking into five bins
   -----------------------------------

   Each bin contains 20 different customers. Start with the top 20%.

   .. image:: ../../_static/images/user_guide/metrics/cal87_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each bin contains 20 different customers. Start with the top 20%.

   .. _#calibration-step-3:

   3. Average the predictions
   --------------------------

   Add the 20 predictions in the first bin and divide by 20. This gives the horizontal coordinate.

   .. image:: ../../_static/images/user_guide/metrics/cal87_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Add the 20 predictions in the first bin and divide by 20. This gives the horizontal coordinate.

   .. _#calibration-step-4:

   4. Estimate uplift in the same bin
   ----------------------------------

   Four of ten email recipients visited, compared with two of ten controls. The visit rate difference gives the vertical coordinate.

   .. image:: ../../_static/images/user_guide/metrics/cal87_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Four of ten email recipients visited, compared with two of ten controls. The visit rate difference gives the vertical coordinate.

   .. _#calibration-step-5:

   5. Plot the first point
   -----------------------

   The first point lies above the diagonal. The estimated effect exceeds the prediction by 4.375 pp.

   .. image:: ../../_static/images/user_guide/metrics/cal87_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The first point lies above the diagonal. The estimated effect exceeds the prediction by 4.375 pp.

   .. _#calibration-step-6:

   6. Repeat for every bin
   -----------------------

   Each color matches one bin. Compare each point with the diagonal, where the prediction and the estimate agree.

   .. image:: ../../_static/images/user_guide/metrics/cal87_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each color matches one bin. Compare each point with the diagonal, where the prediction and the estimate agree.

How do we read the curve?
=========================

Above the diagonal, the estimated effect is higher than predicted. Below it, the estimate is lower. Read negative values the same way. A prediction of −5 pp and an estimate of −2 pp put the point above the line. The model predicted too much harm.

.. image:: ../../_static/images/user_guide/metrics/cal87_read.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Points on, above and below the diagonal show agreement, underestimation and overestimation.

Look for a pattern across bins. With only ten customers per group in each bin, one extra visit changes the estimate by 10 pp. More bins reveal finer differences but leave fewer observations in each group.

.. container:: guide-details

   **How large are the calibration errors?**

   For each bin, take the absolute difference between the mean prediction and the estimated uplift. Our five equal-sized bins give 4.375, 0.625, 5.625, 10.625 and 4.375 pp. Their mean is the **expected uplift calibration error (EUCE)**, 5.125 pp. The largest gap is the **maximum uplift calibration error (MUCE)**, 10.625 pp. Both depend on binning and sampling noise.

The calibration table uses :ref:`inverse propensity scoring (IPS) <cumulative-gain-curve-propensity>`. Weight each visit by the reciprocal of the probability of its assignment. Subtract weighted control visits from weighted email visits and divide by everyone in the bin.

Here each customer had a 50% chance of email. In the first bin IPS gives (4 × 2 − 2 × 2) / 20 = 20%. This equals the difference in visit rates because both groups have ten customers. With unequal group sizes, the two estimates can differ.

.. hint::

   Use :doc:`policy_calibration_table </api/metrics/policy_calibration_table>` to compare predictions with experimental estimates by bin. Draw the curve with :doc:`plot_policy_calibration </api/viz/plot_policy_calibration>`.

.. container:: guide-details

   **See the scikit-uplift plot for a larger simulation**

   .. _uplift-calibration-simulation:

   In this separate simulation, 50,000 customers each have a 50% chance of receiving an email. The outcome is a purchase. In the top bin the model predicts about +8 pp and the experiment estimates about +13 pp. At both ends the forecasts are too close to zero.

   .. image:: ../../_static/images/user_guide/ug_uplift_calibration.png
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The high and low score bins show effects farther from zero than predicted.

   :download:`Download the Python example <../../_examples/uplift_calibration.py>`

Can a perfectly calibrated model be useless for ranking?
========================================================

Suppose the population average treatment effect is +4 pp. A model predicts +4 pp for every customer. Everyone with that prediction belongs to the same group, and its average effect is exactly +4 pp. The model is perfectly calibrated.

.. image:: ../../_static/images/user_guide/metrics/cal87_ties.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: All eight predictions are +4 pp. One point lies exactly on the diagonal.

Now suppose we can email only 20% of customers. Every score ties, so the model gives us no reason to prioritize anyone. With random tie-breaking we do as well as random selection on average. **Check ranking when deciding whom to contact. Check calibration when forecasting how many additional visits to expect.**

.. _#do-the-predicted-effects-match-the-experiment:

How do we check calibration for multiple treatments?
====================================================

A model can pick the right email and still overstate its effect. To check the size of the predictions, the :doc:`calibration table </api/metrics/policy_calibration_table>` ranks **all test customers** separately for each email, highest predicted uplift first. It aims for equal-sized bands, moving each cut to the nearest gap between distinct scores. Tied scores stay together.

Suppose the model predicts an average increase of **6 percentage points** in the visit rate for email A in a band of 100 customers. Each customer had a 25% chance of receiving A, a 25% chance of receiving B and a 50% chance of receiving no email.

* Of the 20 customers who received A, six visited. IPS counts 6 × 4 = 24 weighted visits.
* Of the 50 who received no email, ten visited. IPS counts 10 × 2 = 20.
* The 30 who received B contribute zero to this comparison but still count in the denominator.

The estimated increase is (24 − 20) / 100 = 0.04, or **4 percentage points**. One band can differ from the prediction by chance. Look for a pattern across bands. These averages cannot tell us how any one customer would have responded to a different email.

On the :doc:`calibration plot </api/viz/plot_policy_calibration>`, this band appears at **(0.06, 0.04)**. It lies below the diagonal because the prediction exceeds the IPS estimate by 2 percentage points. Compare each email with the diagonal. The highest band for email B can contain different customers from the highest band for A.

Both the email and control must have had a positive assignment probability for every customer. Even then, a small band may have no matches on one side. The table marks the estimate as undefined (NaN). A customer who received the email and never visited still counts as a match.

The plot skips bands with undefined estimates and warns you. Check the assignment counts for the full test sample. If it includes both customers who received the email and customers who received no email, try fewer bands. If either group is missing, you need a test sample with both groups. See the :ref:`calibration plot for 50,000 simulated customers <uplift-calibration-simulation>`.

The :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` walks through these checks for a real email campaign.

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Compare the mean prediction and the IPS estimate in percentage points (pp). Only these two columns change units. The customer counts stay the same.

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier
   from sklift.datasets import fetch_hillstrom
   from sklift.models import TLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=200, random_state=42)
   model = TLearner(tree)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   score = model.predict(X.loc[test]).reshape(-1)
   y_test, w_test = y.loc[test].to_numpy(), w.loc[test].to_numpy()

   from sklift.metrics import policy_calibration_table

   table = policy_calibration_table(
       y_test, score[:, None], w_test, control=0, treatment_labels=[1],
       propensity={0: 0.5, 1: 0.5}, bins=5,
   )
   report = table[["bin", "n_samples"]].copy()
   report["predicted_pp"] = 100 * table["predicted_uplift"]
   report["estimated_pp"] = 100 * table["estimated_uplift"]
   print(report.round(2))

**Why are there 2,401 customers in the first bin?** One fifth of 12,784 is 2,556.8. The next 1,424 customers after rank 2,401 all have the same prediction. The calibration table uses the nearest boundary between distinct scores, so this entire block enters the second bin.

The first bin has a mean prediction of **11.46 pp** and an IPS estimate of **8.00 pp**. With the same scores, :doc:`Uplift@k <uplift-at-k>` rounds down to 2,556 customers (8.22 pp). :doc:`Uplift by percentile <uplift-by-percentile>` distributes the remainder among the first bins, giving 2,557 customers (8.20 pp). Both use visit rate differences. The customers and the estimator can both change.

**Full notebook** · :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`

.. _uplift-calibration-references:

References
==========

1️⃣ Xu & Yadlowsky (2022). `Calibration Error for Heterogeneous Treatment Effects <https://proceedings.mlr.press/v151/xu22c.html>`__\ .

2️⃣ van der Laan et al. (2023). `Causal Isotonic Calibration for Heterogeneous Treatment Effects <https://proceedings.mlr.press/v202/van-der-laan23a.html>`__\ .
