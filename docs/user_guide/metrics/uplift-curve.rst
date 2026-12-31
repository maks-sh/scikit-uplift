.. _#uplift-curve-and-auuc:

Uplift curve and AUUC
*********************

The **uplift curve** plots the size of the audience on the horizontal axis and the estimated total effect of treating that audience on the vertical axis. **AUUC** stands for *area under the uplift curve*. It summarizes the ranking across audience sizes.

Suppose we rank customers by predicted uplift. :doc:`Uplift@k <uplift-at-k>` estimates the average effect among the top :math:`k` customers. How many extra visits could we expect in total if we emailed the top 20%, the top 40% or everyone?

We’ll use Model A and the :ref:`100 fictional customers <#compare>` from the Introduction. As in Hillstrom, we compare the men’s email with no email and count customers who visit the website within two weeks.

.. _#construction:

How is the uplift curve constructed?
====================================

Rank customers by predicted uplift. For the top :math:`k` customers, multiply the difference in visit rates by the **total number selected**, including both experimental groups. Here :math:`k` is a count and we use the ``overall`` strategy.

.. math::

   U(k)=k\cdot\mathrm{Uplift@}k

.. math::

   U(k)=k\cdot\left(\frac{Y_T(k)}{N_T(k)}-\frac{Y_C(k)}{N_C(k)}\right)

Within that selection, :math:`Y_T` and :math:`Y_C` count visitors and :math:`N_T` and :math:`N_C` count customers in treatment and control. For example, a 20 percentage point increase among 20 customers means an estimated 4 additional visitors.

Keep the five bands from :doc:`Uplift by percentile <uplift-by-percentile>` and give everyone in each band the same score. Tied customers enter together, so the curve has five points after the origin. Using the original scores could change the area.

.. carousel::
   :local:

   .. _#reach-1:

   1. Rank by predicted uplift
   ---------------------------

   Start with the highest scores. Each row represents one fifth of the audience.

   .. image:: ../../_static/images/user_guide/metrics/au79_reach1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Five rows of 20 customers run from the highest predicted uplift to the lowest.

   .. _#reach-2:

   2. Select the top 20%
   ---------------------

   Four of ten emailed customers visited, compared with two of ten controls.

   .. image:: ../../_static/images/user_guide/metrics/au79_reach2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A 20 percentage point increase among 20 customers gives four extra visitors.

   .. _#reach-3:

   3. Expand to 40%
   ----------------

   Across both rows, 7 of 20 emailed customers and 4 of 20 controls visited.

   .. image:: ../../_static/images/user_guide/metrics/au79_reach3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The difference between 7 of 20 and 4 of 20 gives six extra visitors across the top 40.

   .. _#reach-4:

   4. Reach 60%
   ------------

   The next band has equal visit rates in both groups. The curve levels off.

   .. image:: ../../_static/images/user_guide/metrics/au79_reach4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The third band adds no visitors, so the curve stays at six from 40% to 60% coverage.

   .. _#reach-5:

   5. Include a negative band
   --------------------------

   In the fourth band, the email group trails control by 10 percentage points.

   .. image:: ../../_static/images/user_guide/metrics/au79_reach5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The fourth band costs two visitors. The cumulative gain drops from six to four.

   .. _#reach-6:

   6. Reach everyone
   -----------------

   The last band adds no gain. All rankings end here on this test set.

   .. image:: ../../_static/images/user_guide/metrics/au79_reach6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: With all 100 customers included, the curve ends at four additional visitors.

Read a point only when both groups are present. If either group is missing, the plotting function uses zero for its rate as a drawing convention.

.. _#why-can-the-curve-rise-as-uplift-falls:

How to read an uplift curve
===========================

**Why can the curve rise as uplift falls?** From 20% to 40% coverage, average uplift drops from 20 to 15 percentage points. The audience doubles, so the estimated number of additional visitors grows from 4 to 6.

.. image:: ../../_static/images/user_guide/metrics/au79_read0.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The curve peaks at 6 additional visitors from 40% to 60% coverage and ends at 4.

.. _#random-selection:

What if we select customers at random?
======================================

Emailing everyone gives an estimated 4 additional visitors. A random 40% of the audience would therefore yield 1.6 on average. The model gives 6 at the same coverage. Connecting zero to the full-audience result gives the **random baseline**.

.. image:: ../../_static/images/user_guide/metrics/au79_read1.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At 40% coverage, the model adds an estimated 6 visitors compared with 1.6 under random selection, a difference of 4.4.

.. _#shared-endpoint:

Why do all uplift curves end at the same point?
===============================================

At 100% coverage, every model selects all :math:`N` customers in the same test set, regardless of their ranking. The difference in visit rates across the full treatment and control groups estimates the :ref:`Average Treatment Effect (ATE) <#the-target-population>`. Multiply that estimate by :math:`N` to get the height of the curve.

.. math::

   U(N)=N\cdot\widehat{\mathrm{ATE}}

In our example, the estimated effect is 4 percentage points, so every curve ends at :math:`100 \times 0.04 = 4` additional visitors. What differs is how quickly the gains accumulate as we expand the audience. How can we summarize that difference in a single number?

.. _#area-under-uplift-curve:
.. _uplift-auc:
.. _#area-under-the-uplift-curve:

Area under the uplift curve (AUUC)
==================================

A ranking that brings in extra visitors early keeps the curve high across more campaign sizes. To summarize this, add the areas of the trapezoids between consecutive points. We use customer counts on the horizontal axis, so each step spans 20 customers.

The raw area depends on the size of the test set. In scikit-uplift, **normalized AUUC** measures the fraction of the gain over random achieved relative to a perfect reference ranking.

.. math::

   \mathrm{AUUC}_{\mathrm{norm}}=\frac{A_{\mathrm{model}}-A_{\mathrm{random}}}{A_{\mathrm{perfect}}-A_{\mathrm{random}}}

.. carousel::
   :local:

   .. _#area-1:

   1. Area under the model curve
   -----------------------------

   The first triangle contributes 20 × 4 ÷ 2 = 40. The **raw AUUC** is 40 + 100 + 120 + 100 + 80 = **440**.

   .. image:: ../../_static/images/user_guide/metrics/au79_area1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The five areas under the curve sum to 40 + 100 + 120 + 100 + 80 = 440.

   .. _#area-2:

   2. Area under random selection
   ------------------------------

   The baseline forms a triangle with a base of 100 and a height of 4. Its area is 100 × 4 ÷ 2 = **200**.

   .. image:: ../../_static/images/user_guide/metrics/au79_area2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The random line ends at four visitors and encloses a triangle of area 200.

   .. _#area-3:

   3. Subtract the baseline
   ------------------------

   The **area above random** is 440 − 200 = **240**. Any area below the baseline counts against the model.

   .. image:: ../../_static/images/user_guide/metrics/au79_area3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The area between the model and random selection is 440 − 200 = 240.

   .. _#area-4:

   4. Compare with a perfect ranking
   ---------------------------------

   The perfect ranking uses observed outcomes. Its area above random is 2,878.4 − 200 = **2,678.4**. Notice the larger vertical scale.

   .. image:: ../../_static/images/user_guide/metrics/au79_area4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The perfect curve encloses an area of 2,878.4, of which 2,678.4 lies above random selection.

   .. _#area-5:

   5. Normalize the area
   ---------------------

   Both plots now use the same scale. The **normalized AUUC** is 240 ÷ 2,678.4 ≈ **0.090**. The model captures about 9% of the reference gain over random.

   .. image:: ../../_static/images/user_guide/metrics/au79_area5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Dividing the model’s excess area of 240 by the perfect ranking’s 2,678.4 gives approximately 0.090.

.. _#calculate-the-curve-and-score-in-python:

.. hint::

   In scikit-uplift, :doc:`uplift_auc_score </api/metrics/uplift_auc_score>` returns the **normalized AUUC**. Use :doc:`uplift_curve </api/metrics/uplift_curve>` to get the curve points and :doc:`plot_uplift_curve </api/viz/plot_uplift_curve>` to plot the curve.

   For a worked Python example, see the :doc:`uplift metrics tutorial </tutorials/uplift-metrics>`.

.. _#perfect-reference:

What is a perfect uplift curve?
===============================

We only observe one outcome per customer. So how can we draw a perfect curve? After the experiment, we can use assignment and observed visits to construct a ranking that maximizes the area. These four observed categories differ from the :doc:`four customer types <../introduction/clients>`. We still cannot tell who visited because of the email.

.. image:: ../../_static/images/user_guide/metrics/au79_groups.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Email group, 12 visits and 38 nonvisits. Control group, 10 visits and 40 nonvisits.

.. container:: guide-details

   **How scikit-uplift constructs the perfect curve**

   :doc:`perfect_uplift_curve </api/metrics/perfect_uplift_curve>` assigns one score per category. Treated visitors come first, then control nonvisitors. The function tries both orders for the remaining categories and keeps the larger trapezoidal area. Ties retain the historical order. Here both orders give 2,878.4. With treated nonvisitors third, the points are (0, 0), (12, 12), (52, 52), (90, 21.6) and (100, 4). The first 12 have no controls, so the zero-rate convention applies.

.. _#auuc-of-one:

Can an uplift model achieve an AUUC of 1?
=========================================

Yes, but it’s rare on unseen data. A trained model ranks new customers using features :math:`X` available before the campaign. We construct the perfect curve after the experiment, using each customer’s actual assignment :math:`W` and observed outcome :math:`Y`.

.. image:: ../../_static/images/user_guide/metrics/au79_inputs.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The trained model ranks customers using X. The perfect reference uses W and Y.

Suppose two customers have identical features and both receive the email. Only one visits the website. The perfect ranking puts the visitor first. A model that estimates the effect exactly gives them the same score because they share the same :ref:`Conditional Average Treatment Effect (CATE) <#a-group-of-similar-customers>`.

CATE tells us how much the email changes the probability of a visit for customers with those features. It cannot tell us which of these two customers will visit. That’s why **even a model that estimates CATE perfectly can score below 1**.

The perfect curve gives us a reference for normalization. In our example, an AUUC of 0.09 means the model captures about 9% of the reference area above random. At 40% coverage, the model still yields an estimated **4.4 more visitors than random selection** (6 versus 1.6). A low normalized AUUC alone doesn’t tell us whether the model is useful at a given campaign size.

.. _#how-to-read-normalized-auuc:

How to interpret normalized AUUC
================================

.. image:: ../../_static/images/user_guide/metrics/au79_scores.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Schematic curves with different vertical scales for negative, zero and perfect scores

A negative score means less area than random. Zero means equal areas, even if the curves cross. One matches the perfect area. The score is undefined when the perfect and random areas coincide. The sketches use different vertical scales.

An AUUC of 0.30 does **not** mean a 30% increase in visits. A higher score can still lose at your :doc:`campaign budget <budget>`. Choose coverage on validation data and check it on an independent test set. Next, the :doc:`Qini curve <qini-curve>` scales the rate difference by the number of treated customers in the selection.

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Plot cumulative incremental visits and compute the normalized AUUC. Where does the model curve rise above random targeting?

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

   from sklift.metrics import uplift_auc_score
   from sklift.viz import plot_uplift_curve
   import matplotlib.pyplot as plt

   print("AUUC:", uplift_auc_score(y_test, score, w_test))
   plot_uplift_curve(y_test, score, w_test)
   plt.show()

**Full notebook** · :doc:`Lenta uplift metrics </tutorials/uplift-metrics>`

.. _uplift-curve-references:

References
==========

1️⃣ Diemert et al. (2018). `A Large Scale Benchmark for Uplift Modeling <https://lig-pimlig.liglab.fr/_amini/Publis/large-scale-benchmark.pdf#page=4>`__\ , §2.2.

2️⃣ Devriendt et al. (2022). `Learning to Rank for Uplift Modeling <https://doi.org/10.1109/TKDE.2020.3048510>`__\ .

3️⃣ Elisova & Shevchenko (2021). `Uplift modeling tutorial: metrics, Part 3 (Russian) <https://habr.com/ru/companies/ru_mts/articles/538934/>`__\ .
