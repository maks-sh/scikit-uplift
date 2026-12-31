.. _#metric-uplift_by_percentile:

Uplift by percentile
********************

.. _uplift-by-percentile:
.. _weighted-average-uplift:

The :doc:`Uplift@k <uplift-at-k>` example showed what happens if we email the top 20% of customers. Suppose we can double the campaign size. How much would the email help the **next 20%**?

**Uplift by percentile** estimates the treatment effect separately for each part of the ranking. The 20–40% band excludes customers in the first 20%.

.. image:: ../../_static/images/user_guide/metrics/pct75_compare.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Top 40% including the first band gives +15 pp. The second band alone gives +10 pp.

.. _uplift-by-percentile-calculation:

How is uplift by percentile calculated?
=======================================

Use the same illustrative email experiment and Model A ranking. With **overall** selection, we split the full ranking into roughly equal-sized groups called **bins**. Each customer belongs to just one bin.

.. carousel::
   :local:

   .. _#percentiles-1:

   1. Split the ranking into five bins
   -----------------------------------

   Sort from highest to lowest predicted uplift. Each bin covers one fifth of the audience.

   .. image:: ../../_static/images/user_guide/metrics/pct75_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Split the ranking into five bins. Sort from highest to lowest predicted uplift. Each bin covers one fifth of the audience.

   .. _#percentiles-2:

   2. Select the 20–40% band
   -------------------------

   Skip the first fifth. Keep only the customers in the second bin.

   .. image:: ../../_static/images/user_guide/metrics/pct75_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Select the 20–40% band. Skip the first fifth. Keep only the customers in the second bin.

   .. _#percentiles-3:

   3. Calculate visit rates
   ------------------------

   Count customers who visited within two weeks in each experimental group.

   .. image:: ../../_static/images/user_guide/metrics/pct75_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Calculate visit rates. Count customers who visited within two weeks in each experimental group.

   .. _#percentiles-4:

   4. Estimate uplift in this band
   -------------------------------

   Subtract the control visit rate from the email visit rate.

   .. image:: ../../_static/images/user_guide/metrics/pct75_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Estimate uplift in this band. Subtract the control visit rate from the email visit rate.

   .. _#percentiles-5:

   5. Repeat for each band
   -----------------------

   Read each row independently. The total uses all customers in the experiment.

   .. image:: ../../_static/images/user_guide/metrics/pct75_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Repeat for each band. Read each row independently. The total uses all customers in the experiment.

.. hint::

   In sklift, use :doc:`uplift_by_percentile() </api/metrics/uplift_by_percentile>` with ``bins`` and ``std=True``. :doc:`plot_uplift_by_percentile() </api/viz/plot_uplift_by_percentile>` plots the bands. ``total=True`` in the table reports full-audience uplift, rather than a sum of band uplifts. Set bins=5 to reproduce the five bands above.

The :ref:`selection strategy <uplift-at-k-strategies>` also applies here. With **by_group**, split treatment and control rankings separately and compare matching bands.

.. _#interpretation:

How do I read the plot?
=======================

.. image:: ../../_static/images/user_guide/metrics/pct75_bars.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Visit rates with email are 40%, 30%, 20%, 10% and 20%. Without email they are 20% in every band.

Read each column from the bottom up. In the second band, the gap between 30% and 20% gives **+10 percentage points**. In the 60–80% band the email group visited less often, giving **−10 points**. The final band returns to zero. Sampling variation can interrupt a downward trend.

.. _#types:

Where do the four customer types fit?
=====================================

Imagine we knew both potential outcomes for every customer. An ideal ranking would put :doc:`Persuadables <../introduction/clients>` first and Do-Not-Disturbs last. Sure Things and Lost Causes would fall between them. This sketch illustrates that intuition.

.. _uplift-by-percentile-id1:
.. _uplift-by-percentile-id4:

.. container::

   .. image:: ../../_static/images/user_guide/ug_uplift_by_percentile_en.png
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Hand-drawn uplift and response rates for Persuadables, Sure Things, Lost Causes and Do-Not-Disturbs.

In a real experiment we observe only one outcome per customer. A band with zero uplift could contain customers whose behavior never changes, or positive and negative effects that cancel out. The plot cannot identify individual types.

.. _#uncertainty:

How many bins should I use?
===========================

The default is ten bins, called **deciles**. More bins reveal finer differences but leave fewer customers per estimate. Check the treatment and control counts in each bin, especially when visits are rare.

.. image:: ../../_static/images/user_guide/metrics/pct75_error.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: For 30% versus 20%, the standard error rises from 6.1 pp with 100 per group to 19.2 pp with 10.

At the same visit rates, reducing each group from 100 to 10 customers increases the standard error from 6.1 to 19.2 percentage points. Each whisker extends **one standard error** from the estimate. A 95% confidence interval would generally be wider.

.. container:: guide-details

   How is the standard error calculated?

   For independent binary observations in band b, use the observed visit rates and the number of customers in each group. T denotes treatment and C denotes control.

   .. math::

      \widehat{\operatorname{SE}}(\Delta_b) =
      \sqrt{\frac{\hat p_{T,b}(1-\hat p_{T,b})}{N_{T,b}}
          + \frac{\hat p_{C,b}(1-\hat p_{C,b})}{N_{C,b}}}.

.. _continuous-outcome-metrics:
.. _#continuous-outcomes-and-counts:

Continuous outcomes and counts
==============================

For revenue, compare **mean revenue per customer** in each band. Include zero spending and subtract refunds. In a separate example, the top half averages £11 with a message and £8 without it. The lower half averages −£1 and £3 respectively.

.. image:: ../../_static/images/user_guide/metrics/pct75_money.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Estimated revenue gain per customer is £3 in the top half and −£4 in the lower half.

For counts such as orders per customer, use ``outcome_type="continuous"`` when a sample might contain only zeros and ones. Otherwise automatic detection treats that sample as binary.

.. container:: guide-details

   Mean outcomes and missing estimates

   The table reports ``mean_outcome_treatment`` and ``mean_outcome_control``. With independent observations, each group’s mean has estimated variance :math:`s^2/n`, where :math:`s^2` is the sample variance and :math:`n` is the group size. The ``std_*`` columns show standard errors. In the top half, the two means have standard errors of £1 and £2. The standard error of uplift is :math:`\sqrt{1^2 + 2^2}`, about £2.24.

   With one observation, the group mean is available but its standard error and the standard error of uplift are ``NaN``. With no observations, the group mean and uplift are also ``NaN``. The total row uses all observations in each group to estimate its mean and standard error.

   Related API — :doc:`response_rate_by_percentile() </api/metrics/response_rate_by_percentile>`

Use the :doc:`Lenta metrics tutorial </tutorials/uplift-metrics>` to plot uplift by percentile. Compare the first two bands with the cumulative estimate for both bands together.

How many additional visitors can we expect as we expand the audience? See :doc:`Uplift curve and AUUC <uplift-curve>`.

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Split the ranking into five bands. Compare the first two bands and their standard errors. Each customer appears in just one band.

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

   from sklift.metrics import uplift_by_percentile
   from sklift.viz import plot_uplift_by_percentile
   import matplotlib.pyplot as plt

   bands = uplift_by_percentile(y_test, score, w_test, bins=5, std=True)
   print(bands)
   plot_uplift_by_percentile(y_test, score, w_test, bins=5)
   plt.show()

**Full notebook** · :doc:`Lenta uplift metrics </tutorials/uplift-metrics>`

.. _uplift-by-percentile-references:

References
==========

1️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §4.1.

2️⃣ Chernozhukov et al. (2025). `Generic Machine Learning Inference on Heterogeneous Treatment Effects in Randomized Experiments <https://doi.org/10.3982/ECTA19303>`__\ .

3️⃣ Bokelmann & Lessmann (2024). `Improving uplift model evaluation on randomized controlled trial data <https://doi.org/10.1016/j.ejor.2023.09.018>`__\ .
