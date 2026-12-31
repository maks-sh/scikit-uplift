.. _#metric-uplift_at_k:

Uplift@k
********

.. _#uplift-k:
.. _uplift-at-k:

Suppose we can email only **20% of our customers**. How much would sending the email change the visit rate among those we select?

**Uplift@k** estimates the average treatment effect among the highest-ranked customers. The cutoff *k* can be a fraction of the audience or a number of customers.

.. _uplift-at-k-calculation:

How is Uplift@k calculated?
===========================

Use Model A from the :ref:`Introduction example <#compare>`. We’ll estimate the effect on visits within two weeks using the same randomized test set.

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

   Select the top fifth before checking outcomes. In this example, 10 customers from each group make the cut.

   .. image:: ../../_static/images/user_guide/metrics/met67_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The first 20 of 100 customers include ten email recipients and ten controls.

   .. _#calc-5:

   5. Calculate conversion rates
   -----------------------------

   Split the selected customers by their original assignment. In each group, calculate the conversion rate as the percentage who visited the website within two weeks.

   .. image:: ../../_static/images/user_guide/metrics/met67_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Four of ten email recipients visited, compared with two of ten controls.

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

.. _uplift-at-k-strategies:

Two ways to select the top customers
====================================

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

   For the 100% point in the illustration, subtract the two full-group visit rates directly. ``uplift_at_k`` rejects both ``k=1.0`` and a count equal to the full sample size.

.. _#choice:

Which strategy should I use?
============================

Use **overall** to evaluate a campaign with a fixed budget. If you can email 10% of your customers, rank the entire test audience and select the top 10%. This mirrors how you build a single mailing list.

Use **by_group** to control how many observations each experimental group contributes. Selecting a fraction or count separately can help when a single cutoff leaves too few controls. The trade-off is that the groups may have different score thresholds.

Both strategies work for offline evaluation on randomized data. In a new campaign, customers have yet to be assigned to groups. Rank the whole audience together to decide whom to contact.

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

.. _#limitations:

Limitations
===========

Compare models at the same cutoff and with the same strategy. Small groups make estimates unstable. In the example above, a single visit changes the control rate under **overall** by 100 percentage points. If either group is missing, the difference cannot be estimated.

**What if scores tie at the cutoff?** ``uplift_at_k`` takes tied customers in reverse input order. Fix a random row order before checking outcomes and use it for every model. Keep each customer’s outcome, score and assignment together. See the :ref:`Hillstrom comparison <choosing-an-uplift-metric-worked-example>`.

The :doc:`Hillstrom campaign tutorial </tutorials/hillstrom-campaign>` plans a new mailing for 10,000 of 50,000 eligible customers. Check which model leads at 20%, then compare the same models at 10%.

Uplift@k includes everyone above the cutoff. To compare the first 20% with the *next* 20% separately, see :doc:`Uplift by percentile <uplift-by-percentile>`.

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Compare the top 10% and 20% under both selection strategies. The output is the difference in visit rates in percentage points.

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
