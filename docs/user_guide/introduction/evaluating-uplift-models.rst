.. _#evaluating-uplift-models:

How do we evaluate uplift models?
*********************************

Suppose two models recommend different customers for the next Hillstrom email campaign. Both predict how much the email would change each customer’s probability of visiting the website within two weeks. **How can we check those predictions?**

.. _#evaluation:

What can we observe?
====================

A classifier predicts a visit probability, and we observe whether the customer visited. A regression model predicts spending, and we observe the amount spent. For uplift, we would need to see what the same customer did both with and without the email.

.. image:: ../../_static/images/user_guide/introduction/eval90_observed.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: A visit and an amount are observable. The visit outcome without email is missing for this recipient.

Only one of those :doc:`potential outcomes <cate>` is observable. Even when someone visits after receiving an email, we cannot tell whether the email caused that visit.

.. _#ranking:

From one customer to a group
============================

We can estimate the **average effect for a group**. Take 100 fictional customers in a :doc:`randomized test <data_collection>` inspired by Hillstrom. Model A ranks them using only information available before the campaign. Among its top 20, compare the visit rates of customers randomly assigned to receive the email and those assigned to receive none.

.. image:: ../../_static/images/user_guide/introduction/eval90_group.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The top 20 include 4 visitors among 10 email recipients and 2 among 10 controls.

The estimated increase is **20 percentage points (pp)** for this group. With just ten customers in each arm, a single visit changes the estimate by 10 pp. We use this small example to show the calculation.

.. _#calibration:

What makes a good uplift model?
===============================

**Ranking** asks whether the customers near the top benefit more on average. :ref:`Calibration <uplift-calibration-plot>` asks whether the predicted size of the effect is credible. Among customers with predictions near +10 pp, for example, is the estimated increase close to 10 pp?

.. image:: ../../_static/images/user_guide/introduction/eval90_questions.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Illustrative score bands ordered by average effect and a calibration plot near the diagonal.

.. _#compare:

Which model should rank the customers?
======================================

Now ask model B to rank the same 100 customers. The two top 20 lists have no customers in common. To compare the models fairly, keep the audience size fixed and estimate the average effect in each model’s selection.

.. image:: ../../_static/images/user_guide/introduction/eval90_compare.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At 20% A leads by 20 pp to 0. At 60% B leads by 16.7 pp to 10. Both reach 4 pp at 100%.

At 20% coverage, A leads with +20 pp versus 0 pp. At 60%, B leads with +16.7 pp versus +10 pp. At 100%, both lists include everyone, so both estimates equal +4 pp. **The better ranking can depend on how many customers we contact.**

.. hint::

   Try the same comparison on :doc:`two Lenta rankings </tutorials/compare-uplift-models-with-qini>`. Compare the models at a fixed budget, then follow their Qini curves across budgets.

Python examples
===============

Switch from the 100 fictional customers to the real Hillstrom experiment. Rank customers by how recently they bought or how much they spent before the campaign. Neither rule was trained on the visit outcome.

Uplift at 20% compares the rules at one budget. The :ref:`Qini coefficient <qini-auc>` measures how much the ranking improves on random selection across all budgets, relative to a reference ranking. Does the same rule win both comparisons?

.. code-block:: python

   from sklift.metrics import qini_auc_score, uplift_at_k
   from sklift.datasets import fetch_hillstrom

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   email, control = "Mens E-Mail", "No E-Mail"

   keep = arm.isin([email, control])
   W = (arm[keep] == email).astype(int)
   Y = y[keep]
   rules = {"Recent first": -X.loc[keep, "recency"],
            "High spend first": X.loc[keep, "history"]}
   for name, scores in rules.items():
       top = uplift_at_k(Y, scores, W, strategy="overall", k=0.2)
       qini = qini_auc_score(Y, scores, W)
       print(f"{name}: uplift@20% = {100 * top:.2f} pp, Qini = {qini:.4f}")

Ranking by past spending leads on this sample, both at 20% coverage (9.38 pp vs. 8.66 pp) and across the ranking (Qini of 0.0184 vs. 0.0118).

**Full notebook** · :doc:`Compare two rankings on Lenta </tutorials/compare-uplift-models-with-qini>`

Next, see how :doc:`uplift models <../models/index>` learn these scores. If you already have predictions, go straight to :doc:`uplift metrics <../metrics/index>`.

References
==========

1️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §§4.1–4.3.

2️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ .
