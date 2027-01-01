.. _#metric-choosing:

Choosing an uplift metric
*************************

You can email 25% of your customers. Model A has higher estimated gain at that cutoff, but model B has a higher gain AUC. **Which model should you use?** Compare gains at 25% if that is the only campaign you plan to run. The rest of the curve matters when other audience sizes are possible.

.. _choosing-an-uplift-metric-id3:

Start with the decision
=======================

.. image:: ../../_static/images/user_guide/metrics/choose88_tree.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Check calibration for effect size, percentiles for segments and campaign coverage for ranking.

* Who gets the email? :ref:`Compare gains at 25% <#campaign-size>` or :ref:`compare full rankings with AUUC, Qini or RATE <choosing-an-uplift-metric-compare-curves>`.
* Which segments benefit? :doc:`Compare uplift by percentile <uplift-by-percentile>`.
* Can you trust the forecast? :doc:`Check uplift calibration <uplift-calibration>`.

Jump to the :ref:`metric cheat sheet <#cheat-sheet>` for links to each method. If you already have a rule that assigns actions to customers, :doc:`evaluate the policy <policy>` directly.

.. _#campaign-size:

Does campaign size matter?
==========================

Take the two rankings of eight customers from :ref:`RATE <#model-choice>`. Each curve shows estimated extra net revenue per eligible customer compared with sending no email. The dashed gray line shows random selection. Only the way we summarize the curves changes.

.. container:: budgets

   .. image:: ../../_static/images/user_guide/metrics/choose88_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A leads at 25%.

   .. image:: ../../_static/images/user_guide/metrics/choose88_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: B leads for two equally likely budgets.

   .. image:: ../../_static/images/user_guide/metrics/choose88_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: B has higher gain AUC.

**One fixed share.** At 25%, A adds £1.00 per eligible customer and B adds £0.50. At 75%, A adds £0.00 and B adds £1.00. The better ranking depends on the mailing limit.

**Several possible shares.** Suppose both campaigns have the same eligible audience size and each limit occurs half the time. A averages (£1.00 + £0.00) / 2 = £0.50 per customer. B averages (£0.50 + £1.00) / 2 = **£0.75**. In general, weight the gain at each coverage by how often you expect to use it.

.. math::

   \mathbb{E}[G(Q)]=\sum_{j=1}^{m}p_j\,G(q_j)

Here *q* is the fraction contacted and *p* is the probability of that campaign size. These weights describe campaign plans, independently of the treatment assignment probabilities in the experiment.

**Full ranking.** If you want to compare performance evenly across all coverage levels, :ref:`gain AUC <#gain-auc>` measures the area above random. B leads overall even though A leads at 25%. These eight customers illustrate the calculation. Check uncertainty before switching models.

.. _#econml-hillstrom:

Can uplift be positive when Qini is negative?
---------------------------------------------

In the :doc:`Hillstrom tutorial </tutorials/evaluate-causalml-econml>`, an EconML causal forest ranks 12,784 test customers. Among the top 1,278, 137 of 642 customers assigned the men’s email visited within two weeks, compared with 95 of 636 controls.

**Uplift@10% = 21.34% − 14.94% = +6.40 percentage points.**

That compares email with no email among the selected customers. Would the ranking beat choosing 10% at random? The full test set gives an estimated average effect of **+7.35 percentage points**, our benchmark for random selection. The top 10% estimate is 0.95 points lower on this split.

Across audience sizes, **Qini = −0.0035** and **normalized AUUC = −0.0031**. Both areas fall slightly below their random baselines. Neither area tells us the effect at a particular budget. These estimates alone cannot establish whether the differences persist beyond this sample.

.. _choosing-an-uplift-metric-area-under-uplift-curve:
.. _choosing-an-uplift-metric-uplift-auc:
.. _choosing-an-uplift-metric-area-under-qini-curve:
.. _choosing-an-uplift-metric-qini-auc:
.. _#qini-reference-areas:
.. _id6:
.. _id5:
.. _choosing-an-uplift-metric-compare-curves:

How do uplift curves differ?
============================

Selecting :math:`k` out of :math:`N` customers gives coverage :math:`q=k/N`. Here the uplift and Qini curves use customer counts, so full coverage is :math:`k=N`. Cumulative gain uses fractions, so full coverage is :math:`q=1`. Each random baseline is :math:`q` times the corresponding endpoint. The :ref:`targeting operator characteristic (TOC) <#toc>` already subtracts the average effect for everyone, so its random baseline is zero.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-grid

   * - Comparison
     - :doc:`Uplift curve <uplift-curve>`
     - :doc:`Qini curve <qini-curve>`
     - :ref:`Cumulative gain <cumulative-gain>`
     - :ref:`TOC <#toc>` (:ref:`RATE <#from-toc-to-rate>`)
   * - Estimated effect
     - Total for all selected customers
     - Total for selected customers who received treatment
     - Average per eligible customer
     - Advantage over random per selected customer
   * - Binary outcomes
     - ✅
     - ✅
     - ✅
     - ✅
   * - Continuous outcomes
     - ❌
     - ❌
     - ✅
     - ✅
   * - Variable treatment probabilities¹
     - ❌
     - ❌
     - ✅
     - ✅
   * - Doubly robust estimation
     - ❌
     - ❌
     - ✅
     - ✅
   * - Random baseline
     - :math:`q\cdot U(N)`
     - :math:`q\cdot Q(N)`
     - :math:`q\cdot G(1)`
     - :math:`0`
   * - Perfect curve normalization²
     - ✅
     - ✅
     - ❌
     - ❌
   * - Equal coverage by group
     - ✅
     - ✅
     - ❌
     - ❌
   * - Area metric
     - :doc:`AUUC </api/metrics/uplift_auc_score>`
     - :doc:`Qini coefficient </api/metrics/qini_auc_score>`
     - :doc:`Gain AUC </api/metrics/gain_auc_score>`
     - :ref:`AUTOC <#autoc-vs-qini>` / :ref:`RATE QINI <#rate-qini>`
   * - Paired SE for area differences³
     - ❌
     - ❌
     - ✅
     - ✅

¹ Explicit adjustment for each customer’s treatment assignment probability. / ² Normalization applies to the area metric. / ³ For two rankings, use :ref:`rank_average_treatment_effect <#comparing-two-rankings>` with ``reference_uplift``. For gain AUC use ``target="qini"`` with the same inputs. The standard error applies to the area difference across the ranking, not to a single cutoff.

All four methods support binary outcomes with constant assignment probability. For continuous outcomes or varying assignment probabilities, use cumulative gain or RATE.

.. _ranking-metric-relationships:

How uplift ranking metrics are related
======================================

Which scores give you the same information? Start with the units. Classic Qini compares your ranking with a perfect ranking. RATE QINI measures the advantage over random selection in the units of the outcome.

.. image:: ../../_static/images/user_guide/metrics/ranking-relationships.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: With by_group and the default Qini normalization, AUUC equals classic Qini when defined. Gain AUC equals RATE QINI for the same inputs. AUTOC integrates TOC without the coverage weight.

**Normalized scores.** With ``by_group``, we select the same fraction of each group. The uplift curve counts the effect across all selected customers. The Qini curve scales it to selected treatment recipients. The same scale factor cancels when we divide each area above random by its perfect counterpart. With ``negative_effect=True`` and a nonzero denominator, :ref:`one normalized score is enough <auuc-qini-equality>`. With ``overall``, the treatment share can change at each cutoff, so the scores can :ref:`choose different models <#comparing-models>`.

**Outcome units.** At coverage :math:`q`, :ref:`TOC <#autoc-vs-qini>` measures the advantage per selected customer over random selection. Multiply by :math:`q` to get the advantage per eligible customer. This is the vertical gap between cumulative gain and its random baseline. Integrating that gap gives both :ref:`gain AUC <#gain-auc>` and :ref:`RATE QINI <#rate-qini>` for one ranking with the same rows, assignment probabilities and outcome predictions. AUTOC integrates TOC directly.

.. _#rate-choice:

Should I use AUTOC or QINI?
===========================

Choose **AUTOC** when finding a small group with a large effect is your main priority. It averages the advantage per selected customer over random selection across coverage levels. Choose **RATE QINI** when you care about that advantage per eligible customer. It equals gain AUC for the same inputs in scikit-uplift.

In the :ref:`eight-customer example <#model-choice>`, AUTOC favors A and RATE QINI favors B. The :ref:`classic Qini coefficient <qini-curve-normalization>` uses a different curve and a perfect reference.

.. _#ranking-calibration:

Do you trust the order or the forecast?
=======================================

In the :ref:`Hillstrom X-learner example <same-ranking-different-decisions>`, adding two percentage points to every prediction leaves the ranking and Qini unchanged. A fixed budget reaches the same people. A rule that emails everyone with positive predicted uplift reaches 197 more. :doc:`Evaluate that rule <policy>` on held-out customers.

Check :doc:`uplift calibration <uplift-calibration>` to see whether predicted changes match estimated group effects. A model that predicts the population average effect for everyone can be perfectly calibrated while giving every customer the same priority.

.. _#cheat-sheet:

Uplift metrics cheat sheet
==========================

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - I want to…
     - Use
   * - Estimate average uplift in the top 10%
     - :doc:`Uplift@k <uplift-at-k>`
   * - Compare separate score bands
     - :doc:`Uplift by percentile <uplift-by-percentile>`
   * - Estimate additional visitors if everyone selected gets an email
     - :doc:`Uplift curve <uplift-curve>`
   * - Estimate additional visitors among treated customers
     - :doc:`Qini curve <qini-curve>`
   * - Compare rankings for binary outcomes
     - :doc:`AUUC <uplift-curve>` or :doc:`Qini coefficient <qini-curve>`
   * - Estimate extra revenue at a given coverage
     - :doc:`Cumulative gain <cumulative-gain-curve>`
   * - Compare the top group with random selection at the same coverage
     - :ref:`TOC <#toc>`
   * - Compare gains across all coverage levels
     - :ref:`Gain AUC / RATE QINI <#rate-qini>`
   * - Give small audiences more weight relative to QINI
     - :ref:`AUTOC <#autoc-vs-qini>`
   * - Estimate a paired standard error for a ranking difference
     - :ref:`RATE <#comparing-two-rankings>`
   * - Check predicted effect sizes
     - :doc:`Uplift calibration <uplift-calibration>`
   * - Estimate the value of a decision rule
     - :doc:`Policy evaluation <policy>`

.. _#before-comparing:

Before comparing models
=======================

* Choose the metric and coverage before inspecting test outcomes.
* Use the same customers from a :doc:`held-out randomized experiment <../introduction/data_collection>`.
* Keep the treatment, outcome and observation window fixed.
* Check whether assignment probabilities vary across customers.
* Count treated and control customers at small cutoffs.
* Estimate uncertainty in the difference before declaring a winner.

.. _choosing-an-uplift-metric-worked-example:

Python examples
===============

Can the T-learner beat a simple rule that puts recent buyers first?

Uplift@20% compares the two mailing lists at a fixed budget. Qini compares the full rankings.

The split fixes a random test order with ``random_state=42``. Keep this order for both rankings. If scores tie at the cutoff, :doc:`uplift_at_k </api/metrics/uplift_at_k>` takes the last rows in the tie first. The Qini curve includes the entire tie at once.

.. container:: guide-details

   Prepare the Hillstrom data and train a T-learner (scikit-uplift 0.9.0+)

   .. literalinclude:: ../../_examples/hillstrom_ranking.py
      :language: python

.. code-block:: python

   from sklift.metrics import uplift_at_k, qini_auc_score

   recent = -X.loc[test, "recency"].to_numpy(dtype=float)
   for name, ranking in [("T-learner", score), ("Recency", recent)]:
       top = uplift_at_k(y_test, ranking, w_test, strategy="overall", k=0.2)
       qini = qini_auc_score(y_test, ranking, w_test, strategy="overall")
       print(f"{name}: top 20% = {100 * top:.2f} pp, Qini = {qini:.4f}")

On this split, **Recency leads at 20%** (8.90 pp vs. 8.22 pp) and on Qini (0.0269 vs. 0.0050). The cutoff selects 2,556 customers. For Recency, 1,783 customers rank above the cutoff, leaving 773 places for 1,543 tied customers. A different tie order can change the winner at 20% while leaving Qini unchanged.

.. container:: guide-details

   How sensitive is the result to ties?

   We tried 1,000 row orders using NumPy’s ``default_rng(seed).permutation(len(score))`` for seeds 0 through 999. We applied each permutation to the outcomes, assignments and both sets of scores together.

   Only seed 880 put the T-learner ahead at 20% (8.42 pp vs. 8.24 pp). Both Qini coefficients stayed the same. This checks sensitivity to ties on one test set. Choose a tie rule before looking at outcomes.

**Check both equalities on Hillstrom.** Reuse the T-learner scores above. Switch from ``overall`` to ``by_group`` for the first pair. For the second pair, use the equal assignment probabilities in the two retained arms.

.. code-block:: python

   import numpy as np
   from sklift.metrics import (
       gain_auc_score, qini_auc_score, rank_average_treatment_effect, uplift_auc_score,
   )

   data = (y_test, score, w_test)
   auuc = uplift_auc_score(*data, strategy="by_group")
   qini = qini_auc_score(*data, strategy="by_group", negative_effect=True)

   p = {0: 0.5, 1: 0.5}
   gain = gain_auc_score(*data, propensity=p)
   rate = rank_average_treatment_effect(*data, propensity=p, target="qini", random_state=42)

   np.testing.assert_allclose([auuc, gain], [qini, rate.estimate], atol=1e-12, rtol=0)
   print(f"AUUC = Qini = {auuc:.6f}")
   print(f"Gain AUC = RATE QINI = {100 * gain:.4f} pp")

The first pair gives **0.004435**, a unitless score. The second gives **0.1593 percentage points** for the visit outcome. This averages the advantage over random selection across coverage levels. For a campaign limited to 20%, use the estimate at that cutoff.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - Your goal
     - Tutorial
   * - Calculate metrics and read plots
     - :doc:`Lenta campaign </tutorials/uplift-metrics>`
   * - Compare rankings at one budget and across budgets
     - :doc:`Compare models with Qini </tutorials/compare-uplift-models-with-qini>`
   * - Evaluate predictions from other libraries
     - :doc:`CausalML and EconML on Hillstrom </tutorials/evaluate-causalml-econml>`
   * - Plan a campaign and an A/B test
     - :doc:`Hillstrom case study </tutorials/hillstrom-campaign>`

.. hint::

   For parameters, see the :doc:`metrics API </api/metrics/index>` and :doc:`visualization API </api/viz/index>`. Next, use a :doc:`treatment policy <../policies/index>` to decide which action to take for each customer.

.. _choosing-an-uplift-metric-references:

References
==========

1️⃣ Steve Yadlowsky, Scott Fleming, Nigam Shah, Emma Brunskill and Stefan Wager. `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ , Example 3. Journal of the American Statistical Association, 2025.

2️⃣ `Uplift modeling tutorial: metrics, Part 3 (Russian) <https://habr.com/ru/companies/ru_mts/articles/538934/>`__\ . Irina Elisova and Maksim Shevchenko, 2021.

3️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §§4.1–4.3.

4️⃣ Xu & Yadlowsky (2022). `Calibration Error for Heterogeneous Treatment Effects <https://proceedings.mlr.press/v151/xu22c.html>`__\ .
