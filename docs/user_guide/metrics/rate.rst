.. _#metric-rate:

Rank-weighted average treatment effects (RATE)
**********************************************

.. _rank-average-treatment-effect:

Model A leads when we message the top 25% of customers. Model B leads when we reach 75%. **How can two metrics pick different winners from the same rankings?**

**Rank-weighted average treatment effects (RATE)** measure how much a ranking improves on random selection. The **targeting operator characteristic (TOC)** measures that advantage at each coverage level. The **area under the TOC (AUTOC)** weights all levels equally. **RATE QINI** gives more weight to larger audiences.

Both RATE measures use the units of the outcome, here pounds per customer. The :doc:`normalized Qini coefficient <qini-curve>` is unitless.

.. image:: ../../_static/images/user_guide/metrics/rate82_intro.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: A leads at 25% coverage, both rankings tie at 50%, and B leads at 75%.

.. _#toc:

What is the targeting operator characteristic (TOC)?
====================================================

If we pick customers at random, their expected average treatment effect is the population **ATE**. The **TOC** asks how much larger the average effect is among the top fraction :math:`q` of the ranking. A negative value means random selection does better at that coverage.

.. math::

   \mathrm{TOC}(q)=\underbrace{\mathrm{ATE}_{\mathrm{top}\ q}}_{\text{Selected customers}}-\underbrace{\mathrm{ATE}}_{\text{Everyone}}

Start with the original ranking from :ref:`Cumulative gain <cumulative-gain>`. We’ll calculate TOC at 25% coverage for the same eight customers, then repeat the calculation at every possible audience size.

.. carousel::
   :local:

   .. _#toc-example-1:

   1. Rank by predicted uplift
   ---------------------------

   Each customer had a 50% chance of receiving a message. The last column shows weighted revenue, twice the observed amount for recipients and its negative double for controls.

   .. image:: ../../_static/images/user_guide/metrics/rate82_step1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each customer had a 50% chance of receiving a message. The last column shows weighted revenue, twice the observed amount for recipients and its negative double for controls.

   .. _#toc-example-2:

   2. Estimate the overall effect
   ------------------------------

   Sum all eight contributions and divide by eight. Messaging everyone would reduce estimated net revenue by £0.50 per customer.

   .. image:: ../../_static/images/user_guide/metrics/rate82_step2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Sum all eight contributions and divide by eight. Messaging everyone would reduce estimated net revenue by £0.50 per customer.

   .. _#toc-example-3:

   3. Select the top 25%
   ---------------------

   At 25% coverage we select two of eight customers. Their contributions sum to £24 − £16 = £8, or £4 per selected customer.

   .. image:: ../../_static/images/user_guide/metrics/rate82_step3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: At 25% coverage we select two of eight customers. Their contributions sum to £24 − £16 = £8, or £4 per selected customer.

   .. _#toc-example-4:

   4. Subtract the overall effect
   ------------------------------

   Messaging the top two customers instead of two chosen at random adds an estimated £4.50 in net revenue per selected customer.

   .. image:: ../../_static/images/user_guide/metrics/rate82_step4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Messaging the top two customers instead of two chosen at random adds an estimated £4.50 in net revenue per selected customer.

   .. _#toc-example-5:

   5. Repeat at each coverage level
   --------------------------------

   The highlighted 25% is just one example. To draw the full curve, repeat the calculation for the top 1, 2, …, 8 customers. At 100% the selected group is everyone, so TOC is zero.

   .. image:: ../../_static/images/user_guide/metrics/rate82_step5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The highlighted 25% is just one example. To draw the full curve, repeat the calculation for the top 1, 2, …, 8 customers. At 100% the selected group is everyone, so TOC is zero.

At 25% coverage, the advantage is **£4.50 per selected customer**. Spread across all eight customers, that’s 0.25 × £4.50 = **£1.125 per eligible customer**. This is the gap above the random baseline on the gain curve. If a cutoff splits a tied pair, we average over both possible orders.

.. _#from-toc-to-rate:

From TOC to RATE
================

TOC describes one audience size at a time. To summarize the whole ranking, choose a weight :math:`\alpha(q)` for each coverage level and integrate the weighted advantage.

.. math::

   \mathrm{RATE}_{\alpha}=\int_0^1\underbrace{\alpha(q)}_{\text{Weight}}\cdot\underbrace{\mathrm{TOC}(q)}_{\text{Advantage}}\,dq

.. image:: ../../_static/images/user_guide/metrics/rate82_weights.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: AUTOC assigns a weight of one at every coverage. QINI weights each coverage by its fraction q.

.. _#autoc-vs-qini:

AUTOC vs. QINI
==============

**AUTOC** (area under the TOC) weights coverage levels equally. **QINI** multiplies each advantage by the fraction selected. At 25% coverage it keeps a quarter of the advantage, and at 75% it keeps three quarters. Small audiences therefore matter more to AUTOC relative to QINI.

.. math::

   \begin{aligned}\mathrm{AUTOC}&=\int_0^1\mathrm{TOC}(q)\,dq\\ \mathrm{QINI}&=\int_0^1q\cdot\mathrm{TOC}(q)\,dq\end{aligned}

.. image:: ../../_static/images/user_guide/metrics/rate82_areas.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At 25% coverage, TOC is £4.50 and the weighted gap is £1.125.

For a sample of :math:`n` customers, scikit-uplift averages the :math:`n` TOC values at :math:`q=1/n,\ldots,1` for AUTOC. The eight bars on the left show those contributions. For QINI, it integrates the gain above random by trapezoids.

.. _#rate-qini:

Is RATE QINI the same as the Qini coefficient?
==============================================

No. In scikit-uplift, **RATE QINI equals gain AUC** for one ranking evaluated with the same inputs. Recall that :math:`G(q)` measures gain per eligible customer. Dividing by :math:`q>0` gives the average effect per selected customer. Subtract the overall effect :math:`G(1)` to get TOC.

.. math::

   \begin{aligned}\mathrm{TOC}(q)&=\frac{G(q)}{q}-G(1)\\q\cdot\mathrm{TOC}(q)&=G(q)-q\cdot G(1)\end{aligned}

The right-hand side is the gap between the gain curve and its random baseline. Integrating it gives the same shaded area we saw in :ref:`Gain AUC <#gain-auc>`.

.. image:: ../../_static/images/user_guide/metrics/gain81_area.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The signed area above random is £1.0625 per eligible customer.

The :ref:`Qini coefficient <#what-does-the-coefficient-mean>` uses the Qini curve and normalizes its area above random by a perfect reference. Its value has no currency units.

.. hint::

   Use :doc:`qini_auc_score </api/metrics/qini_auc_score>` for the normalized Qini coefficient. For RATE QINI, call :doc:`rank_average_treatment_effect </api/metrics/rank_average_treatment_effect>` with ``target="qini"``.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - scikit-uplift
     - Qini coefficient
     - RATE QINI
   * - Binary outcomes
     - ✅
     - ✅
   * - Continuous outcomes
     - ❌
     - ✅
   * - Propensity adjustment
     - ❌
     - ✅
   * - Perfect curve normalization
     - ✅
     - ❌
   * - Standard error from the API
     - ❌
     - ✅

.. _#model-choice:

Can AUTOC and QINI select different models?
===========================================

Return to the opening graph. We keep all eight outcomes and assignments fixed and change only the order of the four tied pairs. At 25% coverage, A leads by £2 per selected customer. At 75%, B leads by about £1.33. Both select the same customers at 50% and 100%.

.. image:: ../../_static/images/user_guide/metrics/rate82_winners.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: A ranks AB, CD, GH, EF and wins AUTOC (£2.3435 vs £2.0982). B ranks CD, AB, EF, GH and wins QINI (£0.9375 vs £0.8125). The original order AB, CD, EF, GH gives QINI £1.0625.

Each box contains two equally ranked customers. **A wins on AUTOC** because of its early lead. QINI weights each lead by coverage. At 25%, A’s lead becomes 0.25 × £2 = £0.50 per eligible customer. At 75%, B’s lead becomes 0.75 × £1.33 ≈ £1 per eligible customer. Across the full curve, **B wins on QINI**. These are illustrative rankings, not evidence that either model generalizes better.

Choose the metric before looking at the test results. See :doc:`Choosing an uplift metric <choosing-an-uplift-metric>` for guidance on matching the metric to your campaign.

.. _#comparing-two-rankings:

Is one ranking really better than another?
==========================================

Return to the **original ranking** from the carousel (AB, CD, EF, GH). Its QINI is £1.0625. Model A (£0.8125) and Model B (£0.9375) each changed that order.

Suppose the store uses only two priority tiers, A–D and E–H. Its QINI is £0.8750. How much would the store gain by switching to the original four scores? Compare the two rules on the same customers.

.. math::

   \Delta=1.0625-0.8750=0.1875

.. image:: ../../_static/images/user_guide/metrics/rate82_error.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The estimate of £0.19 plus or minus one standard error of £0.77 spans zero.

The estimated improvement of **£0.19** is small compared with its **standard error of £0.77**. Eight customers give us little reason to switch. The bar shows one standard error on either side of the estimate. It is not a 95% confidence interval.

.. container:: guide-details

   **How the paired standard error is estimated**

   Draw half the customers without replacement, use the same half for both rankings, recompute ranks and average weights within ties. Repeat 1,000 times and take the sample standard deviation of the paired differences. We used random_state=7.

   Use independent customers and known positive assignment probabilities for both actions. Fix rankings and any outcome models before inspecting the evaluation outcomes. Small samples and rare assignments can make the estimate unreliable. This procedure excludes model training uncertainty, test-set selection and dependence such as shared household assignments.

.. hint::

   In scikit-uplift, :doc:`rank_average_treatment_effect </api/metrics/rank_average_treatment_effect>` returns an estimate and its standard error. The default is ``target="qini"``. Set ``target="autoc"`` for AUTOC. Pass the current ranking as ``reference_uplift`` for a paired difference. See the :doc:`email tutorial </tutorials/compare-targeting-policies>`.

.. _#population-qini-limit:

.. container:: guide-details

   **What limits population RATE QINI?**

   .. note::

      The best ranking puts the largest true expected effects first, given the features available before treatment. Draw two customers independently. If their effects are :math:`\tau` and :math:`\tau'`, the maximum is one quarter of the average absolute difference, :math:`Q^* = E[|\tau - \tau'|]/4`. Equal effects give zero.

      For a binary outcome, the upper limit is **0.25** when half have effect +1 and half −1. With only nonnegative effects, the limit is **0.125**, attained with half at 0 and half at +1. These limits apply to gain above random per eligible customer averaged over coverage fractions. Sampling noise can push estimates above them. See `Yadlowsky et al., Example 3 <https://arxiv.org/pdf/2111.07966#page=6>`__\  for the definition of RATE QINI.

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Compare AUTOC and RATE QINI with their standard errors in percentage points. Check how large each estimate is relative to its uncertainty.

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

   from sklift.metrics import rank_average_treatment_effect

   for target in ["autoc", "qini"]:
       result = rank_average_treatment_effect(
           y_test, score, w_test, propensity={0: 0.5, 1: 0.5},
           target=target, n_resamples=500, random_state=42,
       )
       print(target, "estimate (pp):", 100 * result.estimate,
             "SE (pp):", 100 * result.standard_error)

**Full notebook** · :doc:`Compare targeting policies </tutorials/compare-targeting-policies>`

A model can rank customers well and still overstate the gain. How close are its predicted effects to the effects we observe for groups of customers? Next, check :doc:`uplift calibration <uplift-calibration>`.

.. _rate-references:

References
==========

1️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ .
