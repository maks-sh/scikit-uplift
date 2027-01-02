.. _#metric-uplift_at_k:

Uplift@k
********

.. _#uplift-k:
.. _uplift-at-k:

Our budget covers **20% of customers**. How much would an email change the visit rate among the customers we select?

**Uplift@k** estimates the average treatment effect among the highest-ranked customers. The cutoff *k* can be a fraction of the audience or a number of customers.

.. _uplift-at-k-calculation:

How is Uplift@k calculated?
===========================

Use Model A from the :ref:`Introduction example <#compare>`. We’ll estimate the effect on visits within two weeks. In this randomized test, every customer had the same chance of receiving the email. This makes recipients and controls comparable on average within the top 20%.

.. carousel::
   :local:

   .. _#calc-1:

   1. Start with a held-out experiment
   -----------------------------------

   Each customer in the test set has features X, an assignment W and a visit outcome Y.

   .. image:: ../../_static/images/user_guide/metrics/met67_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: X, assignment W and visit Y belong to the same customer in each row.

   .. _#calc-2:

   2. Predict uplift from features
   -------------------------------

   The trained model uses only X to predict uplift. Keep W and Y for evaluation.

   .. image:: ../../_static/images/user_guide/metrics/met67_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Only features X enter the model. The assignment and visit outcome stay with the test row.

   .. _#calc-3:

   3. Rank customers by predicted uplift
   -------------------------------------

   Sort the entire test set from highest to lowest predicted uplift.

   .. image:: ../../_static/images/user_guide/metrics/met67_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Sorting by descending uplift moves each customer’s assignment and outcome together.

   .. _#calc-4:

   4. Select the top 20%
   ---------------------

   Select the top fifth before checking outcomes. Each icon represents two customers. The first row covers ranks 1 to 20.

   .. image:: ../../_static/images/user_guide/metrics/met67_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each of five rows shows ten icons, two customers per icon. The highlighted first row contains the top 20 of 100 customers.

   .. _#calc-5:

   5. Calculate conversion rates
   -----------------------------

   Now each icon represents one customer. Split the 20 customers by their original assignment. In each group, calculate the percentage who visited within two weeks.

   .. image:: ../../_static/images/user_guide/metrics/met67_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each icon represents one customer. Check marks show visits by four of ten email recipients and two of ten controls.

   .. _#calc-6:

   6. Calculate uplift
   -------------------

   Subtract the control group’s conversion rate from the treatment group’s conversion rate.

   .. image:: ../../_static/images/user_guide/metrics/met69_result.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The top fifth has an estimated increase of 40% − 20% = 20 percentage points.

   .. _#calc-7:

   7. Change the audience size
   ---------------------------

   Increase the cutoff from 20% to 100%. Each estimate includes everyone selected so far.

   .. image:: ../../_static/images/user_guide/metrics/met67_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: As coverage expands in fifths, estimated uplift falls from 20 to 15, 10, 5 and finally 4 percentage points.

.. math::

   \operatorname{uplift@k} = \frac{R_T}{N_T} - \frac{R_C}{N_C}.

Within the selection, :math:`N_T` and :math:`N_C` count treatment and control customers. :math:`R_T` and :math:`R_C` sum their observed outcomes. Here, **4/10 − 2/10 = 0.20**, an estimated increase of 20 percentage points.

For spending, the same formula gives the difference in average spending per customer. Include customers who spent nothing.

**What if assignment probabilities vary?** Suppose each half of a ranking contains 50 new and 50 returning customers. New customers have an 80% chance of receiving the email and returning customers a 20% chance. In each half, 40 new and 10 returning customers receive it.

With or without email, all new customers visit and no returning customers do. The true effect is **zero**. Yet in the top half, the raw difference is **40/50 − 10/50 = +60 percentage points**. The email group has more new customers.

With :ref:`inverse probability weighting <cumulative-gain-curve-propensity>`, each visit counts more if its assignment was less likely. The weighted visitor counts are 40/0.8 = 50 with email and 10/0.2 = 50 without it. The estimated effect is zero.

.. _uplift-at-k-strategies:

Two ways to select the top customers
====================================

Neither selection strategy adjusts for differences in assignment probabilities.

We can apply the same fraction *k* in two ways. The numbers below each customer show their original rank among all *n* customers. In this example, the treatment and control groups are equally large.

* **overall** — select the top fraction *k* of the full ranking.
* **by_group** — select the top fraction *k* within each group separately.

.. image:: ../../_static/images/user_guide/metrics/met69_strategies72.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Overall selects ranks 1, 2, 3 and 4. By group selects 1 and 2 from treatment and 3 and 6 from control.

Both strategies select ranks 1, 2 and 3. With **by_group**, rank 6 replaces rank 4 because rank 6 is the second-highest control customer. The estimated uplift can therefore change even when *k* stays the same.

.. _#api-hint:

.. hint::

   In scikit-uplift, set the strategy and cutoff with :doc:`uplift_at_k() </api/metrics/uplift_at_k>`.

   A fraction ``0 < k < 1`` gives a customer count rounded down. An integer ``k`` specifies the count directly. The cutoff applies to the full ranking with ``overall`` and to each group with ``by_group``. With ``overall``, a selection missing either group raises ``ValueError``.

   With 100 customers, both 29% and 29.8% select 29 customers. With 300 customers, ``k=1 / 3`` selects 100. If you know your exact budget, pass an integer. For example, ``k=100`` selects 100 customers in total with ``overall`` and 100 from each group with ``by_group``.

   For the 100% point in the illustration, subtract the two full-group visit rates directly. ``uplift_at_k`` rejects both ``k=1.0`` and a count equal to the full sample size.

.. _#choice:

Which strategy should I use?
============================

Use **overall** to evaluate a campaign with a fixed budget. If you can email 10% of your customers, rank the entire test audience and select the top 10%. This mirrors how you build a single mailing list.

Use **by_group** to control how many observations each experimental group contributes. Selecting a fraction or count separately can help when a single cutoff leaves too few controls. The trade-off is that the groups may have different score thresholds.

For a new campaign, rank the whole audience together to decide whom to contact. Customers have yet to be assigned to experimental groups.

In large randomized experiments where everyone has the same chance of receiving treatment, both strategies usually give similar estimates when you select the same fraction.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - k
     - overall
     - by_group
   * - 0.2
     - 20% overall
     - 20% per group
   * - 4
     - 4 total
     - 4 per group

.. _uplift-at-k-ties:

What if scores tie at the cutoff?
=================================

You have three places on the mailing list. Customers C and D share the last score. Which one gets the last place?

.. carousel::
   :local:

   .. _uplift-cutoff-1:

   1. One place left
   -----------------

   With ``overall`` and ``k=3``, A and B qualify. C and D both score 0.1. A visit counts as 1.

   .. image:: ../../_static/images/user_guide/metrics/cutoff_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: A received the email and visited. B received no email. Neither B, C nor D visited.

   .. _uplift-cutoff-2:

   2. C takes the last place
   -------------------------

   C received the email. One of two treated customers visited, compared with zero of one in control.

   .. image:: ../../_static/images/user_guide/metrics/cutoff_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Selecting A, B and C gives 50 percentage points of uplift.

   .. _uplift-cutoff-3:

   3. D takes the last place
   -------------------------

   D was in control. A is now the only treated customer. Neither control customer visited.

   .. image:: ../../_static/images/user_guide/metrics/cutoff_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Selecting A, B and D gives 100 percentage points of uplift.

   .. _uplift-cutoff-4:

   4. Average the two results
   --------------------------

   Each choice is equally likely. Average the two differences in visit rates. Giving C and D half a row each would give 66.7 percentage points because the group sizes change.

   .. image:: ../../_static/images/user_guide/metrics/cutoff_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The average of 50 and 100 percentage points is 75 percentage points.

By default, ``tie_method="reverse_input"`` picks the last tied row first. Swapping C and D changes the result. Use ``tie_method="average"`` to average over all equally likely selections without shuffling rows.

.. code-block:: python

   from sklift.metrics import uplift_at_k

   visits = [1, 0, 0, 0]
   scores = [0.3, 0.2, 0.1, 0.1]
   email = [1, 0, 1, 0]
   print(uplift_at_k(visits, scores, email, "overall", k=3, tie_method="average"))
   # 0.75

With ``by_group``, each group has a fixed quota. If three customers tie for one place in a group, each contributes one third of their outcome to that group’s total. With either strategy, ``average`` raises ``ValueError`` if any possible selection leaves a group empty. Increase the budget in that case.

.. _#limitations:

Limitations
===========

Compare models at the same cutoff and with the same strategy. Small groups make estimates unstable. In the example above, a single visit changes the control rate under **overall** by 100 percentage points. If either group is missing, the difference cannot be estimated.

The :doc:`Hillstrom campaign tutorial </tutorials/hillstrom-campaign>` plans a new mailing for 10,000 of 50,000 eligible customers. Check which model leads at 20%, then compare the same models at 10%.

Uplift@k includes everyone above the cutoff. To compare the first 20% with the *next* 20% separately, see :doc:`Uplift by percentile <uplift-by-percentile>`.

Python examples
===============

What happens to the estimated uplift when we double the mailing budget?

Compare the top 10% and 20% under both selection strategies. The output is the difference in visit rates in percentage points.

.. container:: guide-details

   Prepare the Hillstrom data and train a T-learner (scikit-uplift 0.9.0+)

   .. literalinclude:: ../../_examples/hillstrom_ranking.py
      :language: python

.. code-block:: python

   from sklift.metrics import uplift_at_k

   for strategy in ["overall", "by_group"]:
       for k in [0.1, 0.2]:
           effect = uplift_at_k(y_test, score, w_test, strategy=strategy, k=k)
           print(f"{strategy}, top {k:.0%}: {100 * effect:.2f} pp")

**Full notebook** · :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`

.. _uplift-at-k-references:

References
==========

1️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §4.3.

2️⃣ Elisova & Shevchenko (2021). `Uplift modeling tutorial: metrics, Part 3 (Russian) <https://habr.com/ru/companies/ru_mts/articles/538934/>`__\ .
