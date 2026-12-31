.. _#ate-cate-and-ite:
.. _causal-inference-basics:

ATE, CATE and ITE
*****************

The **average treatment effect (ATE)** describes the effect across the population. The **conditional average treatment effect (CATE)** describes the average for customers with the same features. The **individual treatment effect (ITE)** concerns one customer.

In the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>`, the estimated increase in the visit rate was **7.66 percentage points**. Can we tell whether the email caused a particular customer to visit?

.. _#potential-outcomes:

Potential outcomes and counterfactuals
======================================

Imagine one customer :math:`i` at the start of the campaign. Would they visit the website in the next two weeks if we assigned them to ``Mens E-Mail``? What if we assigned them to ``No E-Mail``? We call the two answers **potential outcomes**. We write them as :math:`Y_i(1)` and :math:`Y_i(0)`. In each case, 1 means a visit and 0 means no visit.

.. image:: ../../_static/images/user_guide/introduction/mail33_cate27_paths.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: Customer i visited under email assignment. Their outcome without email is unknown.

Suppose we assigned this customer to the email group and they visited. We know what happened. What would have happened without the email is the **counterfactual**.

.. _#fundamental-problem:

The fundamental problem of causal inference
===========================================

Why can’t we just try both options for the same customer?

.. figure:: ../../_static/images/user_guide/introduction/cat27.jpeg
   :align: center
   :width: 100%
   :class: intro-art intro-w275
   :alt: Schrödinger’s cat presses both buttons, one for each possible outcome.

   Schrödinger’s cat presses both buttons, “Being alive” and “Being dead”. For a customer we observe just one outcome, with or without the email.

Even if we repeat the campaign next month, the timing and the customer’s history will have changed. For this decision at this moment, we observe only one potential outcome. This is the **fundamental problem of causal inference**.

.. _#one-customer:

Individual Treatment Effect (ITE)
=================================

How much did the email change this customer’s outcome? The **individual treatment effect** is the difference between their two potential outcomes.

.. math::

   \tau_i=Y_i(1)-Y_i(0)

.. image:: ../../_static/images/user_guide/introduction/cate27_ite.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: The email can cause a visit (+1), leave the outcome unchanged (0), or prevent a visit (−1).

For the visitor above, the effect could be +1 if the email prompted the visit, or 0 if they would have visited anyway. For someone who would have visited only without the email, the effect would be −1. Even random assignment cannot tell us an individual’s ITE. What can it tell us about the audience as a whole?

.. _#the-target-population:

Average Treatment Effect (ATE)
==============================

The **average treatment effect** is the average of the individual effects in the population we care about. The symbol :math:`\mathbb E` means an average.

.. math::

   \mathrm{ATE}=\mathbb E[Y(1)-Y(0)]

Random assignment makes the groups comparable on average. We can therefore estimate the average effect by comparing their visit rates. That’s the calculation we made in the :doc:`Hillstrom experiment <index>`.

.. math::

   \begin{aligned}\widehat{\mathrm{ATE}}&=\bar Y_{W=1}-\bar Y_{W=0}\\&=\frac{3894}{21307}-\frac{2262}{21306}\\&\approx18.28\%-10.62\%\\&=7.66\ \mathrm{pp}\end{aligned}

The hat marks an **estimate** from a sample. The increase of 7.66 percentage points (pp) amounts to about 77 extra visitors per 1,000 emails for a similar audience. Does the effect vary with purchase history?

.. _#a-group-of-similar-customers:

Conditional Average Treatment Effect (CATE)
===========================================

The **conditional average treatment effect** answers the same question for customers who share features :math:`X=x` measured before assignment. The vertical bar tells us which customers to average over.

.. math::

   \tau(x)=\mathbb E[Y(1)-Y(0)\mid X=x]

Start with one feature, time since the last purchase. Compare email and control **within each group**. Among recent buyers, 2,511 of 12,142 visited with email and 1,529 of 12,204 without it.

.. image:: ../../_static/images/user_guide/introduction/visits34.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: Two-week visit rates, no email versus men’s email. Last order 1–6 months ago: 12.53% vs 20.68% (+8.15 pp). 7–12 months ago: 8.05% vs 15.09% (+7.04 pp).

The estimated increases are **8.15 pp** for buyers from 1–6 months ago and **7.04 pp** for buyers from 7–12 months ago. The difference is 1.11 pp, with an approximate 95% confidence interval from −0.19 to +2.42 pp. It includes zero, so the experiment gives no clear evidence that one group benefits more.

.. container:: guide-details

   How is the confidence interval calculated?

   Treat the four sample rates as independent. For each unrounded rate :math:`r` on a 0–1 scale with group size :math:`n`, compute :math:`r(1-r)/n`. Add the four values and take the square root to get the standard error. Add and subtract 1.96 standard errors from the unrounded difference in effects, then multiply by 100 to report percentage points.

If the next audience is split equally between these groups and both effects carry over, averaging the unrounded estimates gives **7.59 pp**. The mix of customers determines how much each group contributes to the new ATE.

.. _#model-prediction:

What does an uplift model predict?
==================================

A model can combine purchase history, spending and shopping channel. It returns a score for each customer. When trained to estimate uplift on the probability scale, that score estimates the **average change in visit probability for customers with that profile**.

.. image:: ../../_static/images/user_guide/introduction/cate27_levels.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: Estimated ATE +7.66 pp, CATE for recent buyers +8.15 pp. The individual effect remains unknown.

For the customer profile in the introduction, the illustrative prediction of **+12 pp** means a net gain of about 12 visitors per 100 similar customers emailed. We still cannot identify which customers would change their behavior, or whether the estimate is accurate for a new campaign.

.. _#when-can-we-compare-visit-rates:

When can we estimate causal effects?
====================================

.. _when-can-we-compare-purchase-rates:

We observe visits :math:`Y` and assignment :math:`W`. When can the difference in visit rates tell us what the email caused? Check four conditions within the audience you want to score.

.. carousel::
   :local:

   .. _#assumption-1:

   1. Consistency
   --------------

   Define the exact campaign and outcome window. The outcome we observe must match the potential outcome for the assigned option. For an assignment effect, even an unopened email stays in the email group.

   .. image:: ../../_static/images/user_guide/introduction/mail33_cate27_assumption1.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Use the same visit window — Start at assignment · Count visits for 14 days

   .. _#assumption-2:

   2. No interference
   ------------------

   One customer’s assignment should not affect another customer’s visit. If a recipient forwards the offer to a friend in the control group, the friend may visit because of it.

   .. image:: ../../_static/images/user_guide/introduction/mail33_cate27_assumption2.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: What if the offer gets shared? — A forwarded offer can affect the control group

   .. _#assumption-3:

   3. Exchangeability
   ------------------

   Within a profile, assignment should be independent of both potential outcomes. Random assignment achieves this. If staff email only customers who sound interested, unrecorded interest could explain a higher visit rate.

   .. image:: ../../_static/images/user_guide/introduction/cate27_assumption3.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: How were customers assigned? — Hidden interest can bias the comparison

   .. _#assumption-4:

   4. Overlap
   ----------

   Each profile must have a chance of either assignment. If all recent buyers always receive email, we lack a control group for them. A model would have to extrapolate.

   .. image:: ../../_static/images/user_guide/introduction/mail33_cate27_assumption4.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Can either assignment occur? — No control for recent buyers in this design

.. _#observed-outcome:

Under consistency and no interference, the assignment :math:`W` tells us which potential outcome we observe for each customer.

.. math::

   Y=W\cdot Y(1)+(1-W)\cdot Y(0)

**Mens E-Mail** :math:`(W=1)`

.. math::

   Y=1\cdot Y(1)+0\cdot Y(0)=Y(1)

**No E-Mail** :math:`(W=0)`

.. math::

   Y=0\cdot Y(1)+1\cdot Y(0)=Y(0)

The zero in the formula comes from the assignment. The other potential outcome is still unknown.

Exchangeability means that, within a profile, knowing the assignment tells us nothing about the pair of potential outcomes.

.. math::

   (Y(0),Y(1))\perp\!\!\!\perp W\mid X

The **propensity score** is the probability of assignment to treatment given the profile. Overlap requires it to lie strictly between zero and one.

.. math::

   0 < p(x)=P(W=1\mid X=x) < 1

If each of the three original groups had an equal chance of assignment, the chance of ``Mens E-Mail`` among the two groups we kept would be :math:`(1/3)/(1/3+1/3)=1/2`. Check the experiment design. Similar group sizes alone do not establish equal probabilities.

Under these conditions, we can compare observed outcomes for customers with the same profile. For a binary visit indicator, the two averages are visit probabilities. Their difference gives us the CATE that an uplift model aims to estimate.

.. math::

   \begin{aligned}\tau(x)&=\mathbb E[Y\mid X=x,W=1]\\&\quad-\mathbb E[Y\mid X=x,W=0]\end{aligned}

.. hint::

   In the :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`, compare the visit uplift for recent buyers with that for customers whose last purchase was longer ago. How much does the overall average hide?

Python examples
===============

Estimate the average effect of the men’s email, then repeat the calculation within each purchase window. Each difference estimates a group average. An individual customer’s other outcome remains unknown.

.. code-block:: python

   from sklift.datasets import fetch_hillstrom

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   email, control = "Mens E-Mail", "No E-Mail"

   keep = arm.isin([email, control])
   recent = X["recency"] <= 6
   rates = y[keep].groupby([recent[keep], arm[keep]]).mean().unstack()
   rates.index = ["7-12 months", "1-6 months"]

   overall = y[arm == email].mean() - y[arm == control].mean()
   print(f"ATE: {100 * overall:.2f} pp")
   for window, row in rates.iterrows():
       print(f"CATE ({window}): {100 * (row[email] - row[control]):.2f} pp")

**Full notebook** · :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`

Even a zero average effect can hide customers who benefit and others who are put off. The next chapter explores the :doc:`four customer types <clients>` behind these averages.

References
==========

1️⃣ Gutierrez, P., & Gérardy, J. Y. (2017). `Causal Inference and Uplift Modelling: A Review of the Literature <https://proceedings.mlr.press/v67/gutierrez17a.html>`__\ . In International Conference on Predictive Applications and APIs (pp. 1-13).

2️⃣ Hernán, M. A., & Robins, J. M. (2020). `Causal Inference: What If <https://miguelhernan.org/whatifbook>`__\ . Chapman & Hall/CRC, chapters 1–3.

3️⃣ Holland (1986). `Statistics and Causal Inference <https://doi.org/10.2307/2289064>`__\ .
