.. _#uplift-modeling-vs-response-and-look-alike-modeling:
.. _uplift-vs-other-models:

Uplift vs. response vs. look-alike modeling
*******************************************

What can we learn from the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>` to make the next email campaign more effective? Suppose the retailer wants to attract as many additional visitors as possible and can send 10,000 emails. **Which 10,000 customers should we choose from today’s customer base?**

We can train a machine learning model on data from the previous randomized experiment and use it to rank customers for the new campaign, including people who never took part in the experiment. The question is what we want the model to learn.

* :ref:`Look-alike modeling <#look-alike>` — Who looks most like our past visitors?
* :ref:`Response modeling <#response>` — Who is most likely to visit the website after receiving an email?
* :ref:`Uplift modeling <#uplift>` — Whose probability of visiting the website increases the most because of the email?

.. _#comparison-ml-data-1:
.. _#comparison-ml-data-2:
.. _#comparison-ml-data-3:
.. _#comparison-notation:

From training to a new campaign
===============================

We’ll train each model on the same two groups from the :ref:`Hillstrom training data <#notation>`, ``Mens E-Mail`` and ``No E-Mail``.

.. _#ml-data-4:

For the next campaign, collect the same d features for m eligible customers. We still need to decide whom to email. We’ll observe visits only after the campaign.

.. image:: ../../_static/images/user_guide/introduction/abc19_future.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: For the next campaign, collect the same d features for m eligible customers. We still need to decide whom to email. We’ll observe visits only after the campaign.

Each approach gives us one score per customer. We’ll follow three illustrative profiles, A, B and C, through all three rankings.

:ref:`Compare the three approaches side by side <#key-differences>` or follow each ranking from training to prediction below.

.. _#look-alike:

Look-alike modeling
===================

A look-alike model finds customers who resemble a chosen group, the **seed audience**. This could be repeat buyers, high spenders or, in our example, past visitors.

**Who looks most like our past visitors?**

.. _#targeting-models-overview:
.. _#why-sample-negatives:

The seed audience is often a small fraction of the customer base. We can use all the other customers as negative examples, but training on millions of rows can be slow. **Negative sampling** keeps every seed member and randomly selects a subset of the others. This reduces both the training set size and the class imbalance.

.. carousel::
   :local:

   .. _#ml-look-alike-1:

   1. Define the seed audience
   ---------------------------

   Start with customers who visited the website during the previous experiment. Use their purchase histories and shopping channels from before the campaign to describe their profiles.

   .. image:: ../../_static/images/user_guide/introduction/pen_compare_seed.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Customers more similar to the seed audience rank higher.

   .. _#ml-look-alike-2:

   2. Sample the negatives
   -----------------------

   In this example, keep all 3 visitors (S = 1) and randomly select 3 of the 12 non-visitors (S = 0), regardless of email assignment. We chose a 1:1 ratio for illustration. Other ratios work too.

   .. image:: ../../_static/images/user_guide/introduction/abc19_sample22.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680 intro-slide
      :alt: All 3 positives and 3 randomly selected negatives remain. Selected rows: 1, 2, 3, 4, 5, 14

   .. _#ml-look-alike-3:

   3. Train the model
   ------------------

   The numbers identify rows in the original dataset. Use the same Boolean mask (keep) for X and S so each customer keeps the correct label. The classifier learns to predict seed membership from the features in X.

   .. image:: ../../_static/images/user_guide/introduction/abc19_fit22.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680 intro-slide
      :alt: Rows 1, 2, 3, 4, 5, 14 with labels 1, 1, 1, 0, 0, 0.

   .. _#ml-look-alike-4:

   4. Score the new audience
   -------------------------

   Column 1 gives the predicted probability of seed membership under our sampling scheme. Use these m probabilities as affinity scores.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_look-alike4.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Inference · One score per customer — model.predict_proba(X_new)[:, 1]

   .. _#ml-look-alike-5:

   5. Select the top 10,000
   ------------------------

   Rank the full audience by affinity. Among the three profiles shown, C ranks first.

   .. image:: ../../_static/images/user_guide/introduction/pen_ml_look-alike5.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Rank · Affinity — Top profile: C

.. container:: intro-score

   .. math::

      P(S=1\mid X=x)

This probability refers to the training sample. Sampling fewer non-visitors raises the share of visitors in that sample, so use the score to rank customers by affinity. It does not estimate their probability of visiting if emailed.

Suppose a customer received no email and did not visit. We know they were outside the seed audience. Would they have visited if we had sent the email? Their record alone cannot tell us.

If we know only some visitors and the remaining customers are unlabeled, positive-unlabeled (PU) learning is one option.

.. _#response:

Response modeling
=================

A response model predicts the **probability of a visit if we send an email**. Both :doc:`Persuadables and Sure Things <clients>` would visit with the email. Only Persuadables need it to make the visit.

**Who is most likely to visit the website after receiving an email?**

.. carousel::
   :local:

   .. _#ml-response-1:

   1. Label visits in the email group
   ----------------------------------

   Start with customers assigned to Mens E-Mail. Mark a visit within two weeks as a positive example (Y = 1) and no visit as a negative example (Y = 0).

   .. image:: ../../_static/images/user_guide/introduction/pen_compare_response.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: A classifier uses visits and non-visits among customers assigned email.

   .. _#ml-response-2:

   2. Prepare the training data
   ----------------------------

   Keep every row where wᵢ = 1, including customers who did not visit. Apply the same filter to X and Y. Let a and b denote the first and last retained row indices.

   .. image:: ../../_static/images/user_guide/introduction/abc19_response.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680 intro-slide
      :alt: Keep every row where wᵢ = 1, including customers who did not visit. Apply the same filter to X and Y. Let a and b denote the first and last retained row indices.

   .. _#ml-response-3:

   3. Train the model
   ------------------

   Fit a classifier to predict visits among customers assigned email. The filtered matrix still has d columns, but only the email group contributes rows.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_response3.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Training · Response — model.fit(X[W == 1], Y[W == 1])

   .. _#ml-response-4:

   4. Score the new audience
   -------------------------

   Select the probability of class 1 for each new customer. The result is a vector of m predicted visit probabilities under email assignment.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_response4.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Inference · One score per customer — model.predict_proba(X_new)[:, 1]

   .. _#ml-response-5:

   5. Select the top 10,000
   ------------------------

   Rank the full audience by predicted visit probability. Among the three profiles shown, A ranks first.

   .. image:: ../../_static/images/user_guide/introduction/pen_ml_response5.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Rank · Visit probability — Top profile: A

.. container:: intro-score

   .. math::

      P(Y=1\mid X=x,\,W=1)

A loyal customer might score highly because they visit every week. Would they have visited even without the email?

.. _#uplift:

Uplift modeling
===============

Uplift modeling estimates the **causal effect** of a treatment. By comparing treatment and control groups in a randomized experiment, we can learn how the effect varies with customer characteristics.

**Whose probability of visiting the website increases the most because of the email?**

.. _#choosing-a-targeting-model:

.. carousel::
   :local:

   .. _#ml-uplift-1:

   1. Compare two scenarios for one profile
   ----------------------------------------

   Take the profile from the introduction. The estimated visit probability is 22% with the email and 10% without it. Subtract the second estimate from the first to get an uplift of 12 percentage points.

   .. image:: ../../_static/images/user_guide/introduction/pen_compare_uplift.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: For the illustrative profile, subtract 10% without email from 22% with email.

   .. _#ml-uplift-2:

   2. Prepare the training data
   ----------------------------

   Keep both groups. W tells us which treatment each customer was assigned. Y contains visits. We never observe an uplift label for an individual customer.

   .. image:: ../../_static/images/user_guide/introduction/abc19_uplift.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680 intro-slide
      :alt: Keep both groups. W tells us which treatment each customer was assigned. Y contains visits. We never observe an uplift label for an individual customer.

   .. _#ml-uplift-3:

   3. Train the model
   ------------------

   A :doc:`T-learner <../models/two_models>` uses W to split the training data. It fits one visit classifier per group.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_uplift3.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Training · Uplift — model.fit(X, Y, treatment=W)

   .. _#ml-uplift-4:

   4. Score the new audience
   -------------------------

   For each new profile, subtract the predicted probability without email from the probability with email. With one active treatment, column 0 contains the m estimated effects.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_uplift4.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Inference · One score per customer — model.predict(X_new)[:, 0]

   .. _#ml-uplift-5:

   5. Select the top 10,000
   ------------------------

   Rank the full audience by predicted uplift. Among the three profiles shown, B ranks first.

   .. image:: ../../_static/images/user_guide/introduction/pen_ml_uplift5.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Rank · Estimated uplift — Top profile: B

.. container:: intro-score

   .. math::

      \begin{aligned}&P(Y=1\mid X=x,\,W=1)\\&-\;P(Y=1\mid X=x,\,W=0)\end{aligned}

The purple term is the response score. Subtract the green term, the probability of visiting without email. A :doc:`T-learner <../models/index>` estimates these probabilities with two models. Other uplift methods can estimate the difference directly.

.. _#who-should-get-the-next-100-messages:

Who gets the 10,000 emails?
===========================

Suppose we have at least 10,000 customers of each profile. Each model can fill the entire mailing list with its top choice. The numbers below are illustrative predictions, not results from Hillstrom.

.. image:: ../../_static/images/user_guide/introduction/abc19_profiles.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: A, B, C have affinity scores 0.82, 0.54, 0.95. Visit rates with versus without email are 45% vs 40%, 22% vs 10%, 35% vs 33%.

C looks most like past visitors. A has the highest predicted visit rate with email, but 40% would visit anyway. For B, the predicted rate rises from 10% to 22%. That gain of 12 percentage points (pp) means 12 extra visitors per 100 emails.

.. image:: ../../_static/images/user_guide/introduction/abc19_budget.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: Expected extra visitors for C, A and B are 200, 500 and 1,200.

If these estimates hold, choosing B over A brings 700 more visitors across the whole audience, even though fewer recipients visit. To check which strategy works best, compare them in a randomized test with the same email budget.

.. _#hillstrom-recency-groups:

When do response and uplift models agree?
=========================================

.. _#id1:

Recall the :ref:`two Hillstrom segments <#email-effect>`. Using the observed rates as scores, recent buyers rank first both by response (20.68% vs. 15.09%) and by estimated uplift (+8.15 vs. +7.04 pp). The order agrees here, although the difference in uplift could be due to chance.

.. _#when-should-we-use-uplift-modeling:
.. _#id2:

Suppose the retailer emails a personal discount code that only the recipient can use. If the goal is **code use**, everyone has a zero chance of using the code without the email. Subtracting zero leaves the response ranking unchanged. The same holds for any constant baseline.

.. image:: ../../_static/images/user_guide/introduction/compare_code.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w560
   :alt: A code redemption adds a buyer only if the customer would not otherwise buy.

For purchases, the situation changes. Customers can buy without a code, and that baseline probability can vary enough to change the ranking.

.. _#key-differences:

Key differences
===============

.. list-table::
   :header-rows: 1
   :class: intro-table

   * - Model
     - Typical data
     - Score
   * - Look-alike
     - Seed and reference audiences
     - Similarity
   * - Response
     - Email group and visits
     - Visit probability with email
   * - Uplift
     - Both groups and visits
     - Change in visit probability

.. hint::

   Compare the effects of both emails in the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` or see how different models rank the same customers in the :doc:`RetailHero tutorial </tutorials/retailhero-uplift-models>`.

Python examples
===============

The profiles A, B and C were fictional. Now use two real Hillstrom segments to see when response and uplift agree. Both rank recent buyers first. The code compares these two rankings only. A look-alike score would require choosing a seed audience.

.. code-block:: python

   from sklift.datasets import fetch_hillstrom

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   email, control = "Mens E-Mail", "No E-Mail"

   keep = arm.isin([email, control])
   recent = X["recency"] <= 6
   rates = y[keep].groupby([recent[keep], arm[keep]]).mean().unstack()
   rates.index = ["7-12 months", "1-6 months"]

   rates["uplift"] = rates[email] - rates[control]
   for score in [email, "uplift"]:
       ranked = rates.sort_values(score, ascending=False)
       print("Ranked by", score)
       print((100 * ranked[[email, control, "uplift"]]).round(2))

**Full notebook** · :doc:`Multiple treatments on Hillstrom </tutorials/multi-treatment-uplift>`

To attract additional visitors, we want to estimate :ref:`how much the email changes the visit probability <#a-group-of-similar-customers>`. What should we record during the campaign to learn that effect? Next, see :doc:`Data collection for uplift modeling <data_collection>`.

References
==========

1️⃣ Lo (2002). `The True Lift Model <https://doi.org/10.1145/772862.772872>`__\ .

2️⃣ Ascarza (2018). `Retention Futility: Targeting High-Risk Customers Might Be Ineffective <https://journals.sagepub.com/doi/full/10.1509/jmr.16.0163>`__\ .

3️⃣ Ma et al. (2016). `A Sub-linear, Massive-scale Look-alike Audience Extension System <https://proceedings.mlr.press/v53/ma16.html>`__\ .
