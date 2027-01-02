.. _#metric-uplift_by_percentile:

Uplift by percentile
********************

.. _uplift-by-percentile:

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

Use :ref:`Model A and the 100 fictional customers from the Introduction <#compare>`. With **overall** selection, we split the full ranking into roughly equal-sized groups called **bins**. Each customer belongs to just one bin.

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

.. _weighted-average-uplift:

If you used weighted average uplift (WAU), see :ref:`how to choose a replacement <migrate-from-weighted-average-uplift>`.

.. _percentile-ties:

What if a tie spans two bands?
==============================

Four customers received an email. Their scores are 3, 2, 2 and 1. The first two visited the site. Split the ranking in half. Depending on which customer with score 2 comes first, the visit rate in the top half is either 100% or 50%.

By default, ``tie_method="reverse_input"`` places later rows first among equal scores. If the campaign breaks ties at random, use ``tie_method="average"`` with ``strategy="by_group"``. The two customers with score 2 each have a half chance of entering the top band. Its expected visit rate is 75%.

.. code-block:: python

   from sklift.metrics import uplift_by_percentile

   table = uplift_by_percentile(
       [1, 1, 0, 0, 1, 0, 0, 0],
       [3, 2, 2, 1, 3, 2, 2, 1],
       [1, 1, 1, 1, 0, 0, 0, 0],
       strategy="by_group", bins=2, tie_method="average",
   )
   print(table["uplift"].tolist())  # [0.25, 0.25]

The control rates are 50% and 0%, so both bands show 25 percentage points of uplift. Averaging keeps each group’s band sizes fixed. When the split is uneven, earlier bands get the extra customers. Compare the first band with Uplift@k only when both select the same number of customers per group and handle ties at the cutoff the same way.

The plot accepts the same option and omits error bars. Keep ``std=False`` in the table. The usual standard errors describe a single allocation of customers to bands. With ``overall``, even the group counts can change, so averaging is unavailable.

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

Consider a separate example with three bands of ten customers. Imagine we knew both potential outcomes for everyone. Each :doc:`Persuadable <../introduction/clients>` visits only if emailed. Each Sleeping Dog visits only without the email. Sure Things and Lost Causes contribute no change.

.. _uplift-by-percentile-id1:
.. _uplift-by-percentile-id4:

.. container::

   .. image:: ../../_static/images/user_guide/metrics/pct75_types.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Three bands of ten customers. Persuadables and Sleeping Dogs number 3 and 1, 2 and 2, then 1 and 2. Uplift is +20, 0 and −10 percentage points.

The middle band has zero uplift because two gains cancel two losses. In the last band, Sleeping Dogs outnumber Persuadables by one, giving −10 percentage points. In a real experiment we observe only one outcome per customer. A negative estimate can also arise by chance. It cannot tell us which customers are Sleeping Dogs.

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

   For independent binary outcomes in band :math:`b`, estimate the variance of each visit rate. In group :math:`g` (treatment T or control C), :math:`\hat p_{g,b}` is the visit rate and :math:`N_{g,b}` is the customer count. Add the two variances and take the square root.

   .. math::

      \begin{aligned}
      V_{g,b} &= \frac{\hat p_{g,b}(1-\hat p_{g,b})}{N_{g,b}} \\
      \widehat{\mathrm{SE}}(\Delta_b) &= \sqrt{V_{T,b}+V_{C,b}}.
      \end{aligned}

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

   The table reports ``mean_outcome_treatment`` and ``mean_outcome_control``. With independent observations, each group’s mean has estimated variance :math:`s^2/n`, where :math:`s^2` is the sample variance and :math:`n` is the group size. The ``std_*`` columns show standard errors.

   In the top half, the two message recipients spent £12 and £10. The two controls spent £6 and £10. The group means are £11 and £8, with standard errors of £1 and £2. The standard error of uplift is :math:`\sqrt{1^2 + 2^2}`, about £2.24.

   With one observation, the group mean is available but its standard error and the standard error of uplift are ``NaN``. With no observations, the group mean and uplift are also ``NaN``. The total row uses all observations in each group to estimate its mean and standard error.

   Related API — :doc:`response_rate_by_percentile() </api/metrics/response_rate_by_percentile>`

Use the :doc:`Lenta metrics tutorial </tutorials/uplift-metrics>` to plot uplift by percentile. Compare the first two bands with the cumulative estimate for both bands together.

Python examples
===============

Which fifth of the ranking shows the largest estimated increase in visit rate?

Split the ranking into five bands. The table shows uplift and its standard error in percentage points (pp). Each customer appears in just one band.

.. container:: guide-details

   Prepare the Hillstrom data and train a T-learner (scikit-uplift 0.9.0+)

   .. literalinclude:: ../../_examples/hillstrom_ranking.py
      :language: python

.. code-block:: python

   from sklift.metrics import uplift_by_percentile
   from sklift.viz import plot_uplift_by_percentile
   import matplotlib.pyplot as plt

   bands = uplift_by_percentile(y_test, score, w_test, bins=5, std=True)
   print((100 * bands[["uplift", "std_uplift"]]).round(2))
   plot_uplift_by_percentile(y_test, score, w_test, bins=5)
   plt.show()

Why does the first band contain **2,557 customers**? Dividing 12,784 by five leaves four customers. The first four bands each get one extra. The first band gives 8.20 pp. At the same 20% cutoff, :doc:`Uplift@k <uplift-at-k>` rounds down to 2,556 customers and gives 8.22 pp.

**Full notebook** · :doc:`Lenta uplift metrics </tutorials/uplift-metrics>`

How many additional visitors can we expect as we expand the audience? See :doc:`Uplift curve and AUUC <uplift-curve>`.

.. _uplift-by-percentile-references:

References
==========

1️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §4.1.

2️⃣ Chernozhukov et al. (2025). `Generic Machine Learning Inference on Heterogeneous Treatment Effects in Randomized Experiments <https://doi.org/10.3982/ECTA19303>`__\ .

3️⃣ Bokelmann & Lessmann (2024). `Improving uplift model evaluation on randomized controlled trial data <https://doi.org/10.1016/j.ejor.2023.09.018>`__\ .
