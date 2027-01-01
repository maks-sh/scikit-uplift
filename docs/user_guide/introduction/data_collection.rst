.. _#data-collection-for-uplift-modeling:
.. _data-collection:

Data collection for uplift modeling
***********************************

To train an :ref:`uplift model <#uplift>`, record one row per customer. Save their features :math:`X` before the campaign, their assigned treatment :math:`W` and the outcome :math:`Y` over the same follow-up period for everyone. For an email campaign, we’ll count a visit to the website within 14 days of assignment.

.. _#historical-data:

Can we use historical campaign data?
====================================

Suppose a retailer emailed only active customers. Within two weeks, 30% of them visited the website, compared with 5% of inactive customers. Did the email raise the visit rate by 25 percentage points?

.. image:: ../../_static/images/user_guide/introduction/campaign35_bias.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: Only active customers received email. We have no untreated active customers for comparison.

We can’t tell. Active customers might visit more often anyway. No active customer went without email, so we have no comparison within that group. This is a lack of :ref:`overlap <#assumption-4>`. Historical data can support causal estimates if the :ref:`causal assumptions <#when-can-we-compare-visit-rates>` hold, including control for common causes of assignment and visits. When feasible, start with a randomized experiment.

.. _#first-campaign:

Collecting data for your first uplift model
===========================================

The two groups we used from :ref:`Hillstrom <#hillstrom>` contain 42,613 customers. Random assignment tells us how they received their group labels. It does not tell us how they entered the experiment. Let’s design a separate experiment with **2,000 participants and 1,000 emails**. The numbers below are illustrative.

**Random sampling** decides who participates. **Random assignment** decides which participants get the email.

.. carousel::
   :local:

   .. _#eligible-audience:

   1. Define the eligible audience
   -------------------------------

   Who could receive this campaign? Start with 10,000 customers who have agreed to marketing emails, have a usable address and meet the offer criteria. Save this list and their current features.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_eligible.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: 10,000 eligible customers.

   .. _#draw-a-random-sample:

   2. Draw a random sample
   -----------------------

   Select 2,000 customers at random. Each has a 2,000 / 10,000 = 20% chance of entering the experiment. This lets us study the wider audience on a limited budget. If resources allow, everyone can participate.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_sample.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: 2,000 randomly selected, 8,000 outside the trial.

   .. _#decide-who-gets-the-message:
   .. _decide-who-gets-the-text:

   3. Randomly assign treatment
   ----------------------------

   Randomly assign half the sample to email and half to control. Each participant has a 50% chance of email. Other splits, such as 30/70, are possible. Record the probability used in the design.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_assign.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: 1,000 assigned to each group.

   .. _#observe-visits:

   4. Observe both groups for two weeks
   ------------------------------------

   Count each visitor once, whatever brought them to the site. Control customers cannot click this email, but they can still visit. Use site records linked to both groups. Email clicks alone would miss visits.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_visit.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Within 14 days, 130 of 1,000 in the email group visited (13%) and 100 of 1,000 in control visited (10%). The estimated effect is +3 percentage points.

   .. _#train-the-uplift-model:

   5. Build the training dataset
   -----------------------------

   Keep one row per participant, even if the email bounced or the customer never visited. Join by ID. Use pre-campaign features for :math:`X`, assignment for :math:`W` and the observed visit indicator for :math:`Y`. Only record zero when tracking confirms no visit.

   .. image:: ../../_static/images/user_guide/introduction/campaign38_rows.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Four sample rows show months since purchase, past spending and channel. The four assignment and visit pairs are (1,1), (0,1), (1,0) and (0,0).

The blue columns are examples of the :math:`d` features in :math:`X`. Keep the customer ID for joining records. Before fitting, :doc:`split customers <../metrics/validation>` into training, validation and test sets with both groups in each. Fit on training rows, choose a model on validation data and reserve the test set for a final check.

.. _#data-leakage:

Avoiding data leakage
=====================

Could we have known this value when deciding whom to email? Using information that arrived later is **data leakage**. For example, last year’s spending is available at the decision time. Spending calculated today might include a purchase caused by the email.

.. image:: ../../_static/images/user_guide/introduction/campaign35_timeline.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: Record past behavior before assignment. Measure visits afterward. Opens and clicks from this email cannot be input features.

Reconstruct each feature as it was available at the time, including any reporting delay. Keep later opens and clicks for analysis, outside the feature matrix.

.. _#after-deployment:

Collecting data for model retraining
====================================

Once we deploy an uplift model, we face a new challenge. How do we collect data to retrain it?

If we always email customers with high predicted uplift and never email those with low predicted uplift, we lose the comparison within each score range. How would high scorers behave without the email? Could low scorers benefit from it?

.. image:: ../../_static/images/user_guide/introduction/campaign35_feedback.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: High scorers always get email and low scorers never do. Neither group has both assignments.

We need to balance two goals. We use what the model has learned to reach promising customers (**exploitation**) and sample across the audience to learn where else the email might help (**exploration**). In this example, we have a budget of 1,500 emails for the next campaign. Choose sample sizes to suit your budget and the precision you need.

.. carousel::
   :local:

   .. _#prepare-the-next-campaign:
   .. _run-the-next-campaign:

   1. Refresh the audience
   -----------------------

   After two weeks, the retailer skips the 1,000 customers assigned email for one campaign. Under this cooldown rule the 1,000 controls and 8,000 others remain eligible. Refresh their features before scoring.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_refresh.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: 1,000 controls plus 8,000 others give 9,000 eligible customers.

   .. _#exploration:

   2. Reserve a random sample
   --------------------------

   Draw 1,000 of the 9,000 at random before ranking anyone. Each customer has a 1 in 9 chance of selection, including those the model would rank last. This sample lets us estimate the effect across all 9,000.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_explore.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Set aside 1,000 at random and score the remaining 8,000.

   .. _#apply-the-uplift-model:

   3. Rank the remaining customers
   -------------------------------

   Rank the other 8,000 by predicted uplift. Take the top 2,000 and record how ties are broken. The remaining 6,000 are outside the experiment. They are **not controls**.

   .. image:: ../../_static/images/user_guide/introduction/campaign39_rank.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Select the 2,000 highest scores out of 8,000.

   .. _#randomize-again:

   4. Randomize within each sample
   -------------------------------

   Randomly assign half of each sample to email. Some high scorers would visit anyway. Keeping controls in both samples lets us measure the additional visitors separately.

   .. image:: ../../_static/images/user_guide/introduction/campaign38_split.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Random sample: 500 email and 500 control. Top scores: 1,000 email and 1,000 control.

   .. _#new-outcomes:

   5. Measure visits in both samples
   ---------------------------------

   Wait until both groups have had 14 days of follow-up. In each sample subtract the control visit rate from the email visit rate. The two estimates answer different questions.

   .. image:: ../../_static/images/user_guide/introduction/campaign38_targets.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: The random sample estimates the audience effect. The ranked sample estimates the effect among selected customers.

Pooling these rows gives high scorers too much weight for the full audience. For an audience estimate, use the random sample or account for unequal selection probabilities. Before retraining, check :ref:`overlap <#assumption-4>` for the people you plan to score.

Collecting data for retraining is only one part of running an uplift model in production. We also need to know whether our targeting strategy performs better than the alternatives. To answer that question, we can :doc:`run an A/B test <../policies/ab_test>` with the same email budget for each strategy.

.. _#logging:

What should we log?
===================

Keep a record for every eligible customer in each campaign, including those outside the experiment. Missing assignment and outcome values must stay distinct from control and no visit.

.. list-table::
   :header-rows: 1
   :class: intro-table

   * - Field
     - What to record
   * - Customer and campaign IDs
     - Link one customer to one campaign.
   * - Eligibility and time
     - Save the audience, rules and decision time.
   * - Feature snapshot
     - Store :math:`X` as known before the decision.
   * - Selection
     - Log each draw, eligibility, inclusion probability, rank cutoff and tie rule.
   * - Assignment
     - Save :math:`W`, assignment time and the probability of email if selected. Track delivery separately.
   * - Outcome window
     - Save start and end times, :math:`Y` and whether tracking was complete.
   * - Model and score
     - Keep the model version and predicted uplift for each scored customer.

In the second campaign, 1/9 describes the first draw. Selection among the remaining customers depends on rank. The 1/2 probability describes email assignment after selection. With :math:`X`, :math:`W` and :math:`Y` in place, how can we :doc:`evaluate an uplift model <evaluating-uplift-models>` on the test set?

.. hint::

   Open the :doc:`Hillstrom data tutorial </tutorials/hillstrom-email-data-analysis>` and identify the assignment, the features available before the email and the outcomes recorded afterwards. Which columns would leak future information into a model?

Python examples
===============

Build one row per customer using only features recorded before assignment. Keep the assignment and visit outcome separate from the features. Check that both experimental groups appear in every sales channel.

.. code-block:: python

   import pandas as pd
   from sklift.datasets import fetch_hillstrom

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   email, control = "Mens E-Mail", "No E-Mail"

   keep = arm.isin([email, control])
   features = X.loc[keep, ["recency", "history", "channel"]]
   W = (arm[keep] == email).astype(int)
   Y = y[keep]
   assert features.index.equals(W.index) and W.index.equals(Y.index)
   print(features.assign(W=W, Y=Y).head())
   counts = pd.crosstab(features["channel"], W)
   print(counts)
   assert (counts > 0).all().all()

**Full notebook** · :doc:`Hillstrom data analysis </tutorials/hillstrom-email-data-analysis>`

References
==========

1️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). `Profit Driven Business Analytics: A Practitioner’s Guide to Transforming Big Data into Added Value <https://onlinelibrary.wiley.com/doi/abs/10.1002/9781119443179.ch4>`__\ .

2️⃣ Hernán & Robins (2020). `Causal Inference: What If <https://miguelhernan.org/whatifbook>`__\ .

3️⃣ Rosenbaum & Rubin (1983). `The central role of the propensity score in observational studies for causal effects <https://doi.org/10.1093/biomet/70.1.41>`__\ .

4️⃣ Hadad et al. (2021). `Confidence intervals for policy evaluation in adaptive experiments <https://pmc.ncbi.nlm.nih.gov/articles/PMC8054003/>`__\ .
