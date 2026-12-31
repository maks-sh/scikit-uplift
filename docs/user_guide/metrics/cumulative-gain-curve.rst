.. _#metric-gain:

Cumulative gain curve and gain AUC
**********************************

.. _#cumulative-gain-by-audience-size:
.. _cumulative-gain:

The **cumulative gain curve** estimates the extra outcome per eligible customer as we reach more of the ranking. Compare the campaign with treating nobody and divide the estimated total gain by the **entire eligible audience**, including everyone left out of the campaign.

In scikit-uplift, the :doc:`uplift curve <uplift-curve>` and :doc:`Qini curve <qini-curve>` require binary outcomes such as visits. Cumulative gain also works for continuous outcomes. For net revenue, keep customers who spent nothing and subtract refunds.

**Gain AUC** summarizes how much the ranking gains or loses compared with random selection across audience sizes.

.. image:: ../../_static/images/user_guide/metrics/gain81_overview.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Gain peaks halfway through the ranking and falls below zero at full coverage. The dashed line shows random selection.

:ref:`Calculate gain <#calculate-gain>` · :ref:`Gain AUC <#gain-auc>` · :ref:`Unequal probabilities <cumulative-gain-curve-propensity>` · :ref:`Hillstrom spending <#hillstrom-spend-ranking>` · :ref:`Python examples <gain-examples>`

.. _#read-gain:

How to read a cumulative gain curve
===================================

The horizontal axis shows the share of customers selected for treatment, starting with the highest predicted uplift. The vertical axis shows the estimated gain per eligible customer compared with treating nobody. Here, gain peaks halfway through the ranking. Contacting more customers reduces the total benefit.

In this example, we measure seven-day net revenue in pounds for eight fictional customers. Messaging the top half adds an estimated £1.50 per eligible customer. Messaging everyone reduces revenue by £0.50 per customer. The dashed line shows random selection. At 50% coverage, that gives half the effect of messaging everyone, or −£0.25.

.. image:: ../../_static/images/user_guide/metrics/gain81_gap.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At 50% coverage the model gains £1.50 over no messages and £1.75 over random selection.

**Compared with sending no messages**, the estimated gain is £1.50 per eligible customer. **Compared with messaging half the customers at random**, it is £1.50 − (−£0.25) = £1.75. Both figures measure revenue before messaging costs.

.. _#calculate-gain:

How do we calculate cumulative gain?
====================================

Use a held-out experiment. For each customer, we know the observed net revenue :math:`Y_i`, the message assignment :math:`W_i` and the probability :math:`e_i` of being assigned a message. The :doc:`transformed outcome <../models/transformed_outcome>` gives us a contribution we can add up.

.. math::

   Y_i^*=\frac{W_i\cdot Y_i}{e_i}-\frac{(1-W_i)\cdot Y_i}{1-e_i}

Rank the :math:`n` customers by predicted uplift. At coverage :math:`q=k/n`, sum the contributions of the top :math:`k` customers and divide by :math:`n`. Each contribution is a weighted observation, not an individual causal effect.

.. math::

   G(q)=\frac{1}{n}\sum_{i=1}^{k}Y_{(i)}^*

Let’s build the curve for eight customers. We’ll use illustrative scores and seven-day spending amounts that match the group averages in the :ref:`revenue example <continuous-outcome-metrics>`.

.. carousel::
   :local:

   .. _#gain-example-1:

   1. Rank the eight customers
   ---------------------------

   Higher scores come first. Customers with the same score enter together. E spent nothing. G had a net refund of £2.

   .. image:: ../../_static/images/user_guide/metrics/gain81_step1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Higher scores come first. Customers with the same score enter together. E spent nothing. G had a net refund of £2.

   .. _#gain-example-2:

   2. Weight each outcome
   ----------------------

   Each customer had a 50% chance of receiving a message. Multiply revenue by 2 for recipients and by −2 for controls.

   .. image:: ../../_static/images/user_guide/metrics/gain81_step2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each customer had a 50% chance of receiving a message. Multiply revenue by 2 for recipients and by −2 for controls.

   .. _#gain-example-3:

   3. Select the top half
   ----------------------

   Keep scores 4 and 3. A and C received the message. B and D did not.

   .. image:: ../../_static/images/user_guide/metrics/gain81_step3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Keep scores 4 and 3. A and C received the message. B and D did not.

   .. _#gain-example-4:

   4. Calculate gain at 50% coverage
   ---------------------------------

   Adding £24 − £16 + £20 − £16 gives £12. Spread that gain across the eight eligible customers.

   .. image:: ../../_static/images/user_guide/metrics/gain81_step4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Adding £24 − £16 + £20 − £16 gives £12. Spread that gain across the eight eligible customers.

   .. _#gain-example-5:

   5. Expand the audience
   ----------------------

   Add the next pair at each threshold. The cumulative totals are £8, £12, £8 and −£4. Divide each by eight to plot the curve.

   .. image:: ../../_static/images/user_guide/metrics/gain81_step5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Add the next pair at each threshold. The cumulative totals are £8, £12, £8 and −£4. Divide each by eight to plot the curve.

.. hint::

   In scikit-uplift, :doc:`gain_curve </api/metrics/gain_curve>` returns coverage and gain at each distinct score. Pass the assignment probabilities from the experiment as ``propensity``.

.. _#eligible-customers:

Why divide by all eight customers?
==================================

In the :ref:`revenue example <continuous-outcome-metrics>`, the top half spent £11 on average with a message and £8 without one. That gives an estimated £3 extra per selected customer, or £12 across the four.

.. image:: ../../_static/images/user_guide/metrics/gain81_eight.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: £12 divided by four selected customers gives £3. Dividing by all eight gives £1.50.

When we compare strategies, the number of people we contact changes. Keeping the denominator fixed lets us compare their impact on the same population. Customers outside the top four receive no message under either strategy, so their contribution to the difference is zero.

.. _#gain-auc:

Gain AUC
========

What if we have no fixed audience size? **Gain AUC** combines the gaps at all coverage levels. At coverage :math:`q`, random selection gives :math:`q\cdot G(1)`. Areas above this line count positively and areas below it count negatively.

.. math::

   \mathrm{Gain\ AUC}=\int_0^1 [G(q)-q\cdot G(1)]\,dq

.. image:: ../../_static/images/user_guide/metrics/gain81_area.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The shaded area between the gain curve and random selection is £1.0625 per eligible customer.

The four trapezoids add up to **£1.0625 per eligible customer**. Unlike normalized AUUC and the Qini coefficient, this score stays in the units of the outcome. It can exceed one or be negative, and it remains defined when the average effect is zero.

.. hint::

   In scikit-uplift, :doc:`gain_auc_score </api/metrics/gain_auc_score>` integrates the signed gap using trapezoids. See the :doc:`email profit tutorial </tutorials/compare-targeting-policies>` to include costs.

.. _cumulative-gain-curve-propensity:

What if message probabilities differ?
=====================================

Suppose a new experiment sends messages to 80% of new customers and 20% of returning customers. Even before ranking, the message group will tend to include a larger share of new customers. If the two segments spend differently, comparing raw averages can give a misleading result.

.. image:: ../../_static/images/user_guide/metrics/gain81_weights.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Recipients get weights of 1.25 for new customers and 5 for returning customers.

**Inverse propensity scoring** gives more weight to outcomes observed under less likely assignments. Use :math:`1/e_i` for recipients and :math:`1/(1-e_i)` for controls. Both actions must be possible for every customer. Small probabilities can make estimates noisy, especially near the top of the ranking.

.. container:: guide-details

   Doubly robust estimation and cross-validation

   For a :doc:`doubly robust estimate <policy>`, also provide out-of-sample outcome predictions under both actions. For cross-validation, pass the design to :doc:`make_uplift_scorer </api/metrics/make_uplift_scorer>` with ``metric_name="gain_auc_score"``. Align row-specific probabilities and predictions with the treatment index.

.. _#hillstrom-spend-ranking:

Hillstrom example: who should get the email?
============================================

Would you email customers who spent the most last year or those who bought most recently? In the `Hillstrom experiment <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`__\ , we can compare both rules using **spending in the two weeks after assignment**. We keep the men’s email and no-email groups.

.. _#keep-zero-spending:

Why keep customers who spent nothing?
-------------------------------------

Across both arms, only 389 of 42,613 customers bought anything. What happens if we drop the zeros?

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - Group
     - Buyers / assigned
     - Mean per customer
     - Mean per buyer
   * - Email
     - 267 / 21,307
     - $1.423
     - $113.53
   * - No email
     - 122 / 21,306
     - $0.653
     - $114.00
   * - Difference
     - —
     - **+$0.77**
     - −$0.47

The email can change **who becomes a buyer**. Restricting the comparison to buyers breaks the original randomization. The negative difference among buyers does not tell us that the email reduced spending. Keeping everyone gives an estimated increase of **77 cents per assigned customer**, before campaign costs.

.. _#hillstrom-spend-budgets:

Compare both rankings at the same budget
----------------------------------------

Fix both rules before looking at outcomes. Use 8,522 customers to estimate mean spending in dollars under each action for :doc:`doubly robust estimation <policy>`. Evaluate both rankings on the same 34,091 remaining customers.

The original Hillstrom challenge allowed 10,000 emails for 64,000 customers (**15.625% coverage**). The :doc:`new campaign </tutorials/hillstrom-campaign>` has the same 10,000 emails for 50,000 customers (**20% coverage**). Apply both fractions to the holdout.

.. image:: ../../_static/images/user_guide/metrics/gain_hillstrom_budget.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Past spending trails recency by 1.8 cents at 15.625% coverage and leads by 2.6 cents at 20%.

At 20% coverage, ranking by past spending adds an estimated 22.2 cents per eligible customer compared with sending nothing. Randomly emailing 20% adds 15.7 cents. So the estimated advantage over random targeting is **6.5 cents per eligible customer**.

**Can we pick a winner?** Recency leads by 1.8 cents at the original budget and past spending leads by 2.6 cents at 20%. The paired standard errors are 7.9 and 8.6 cents respectively. Neither gap gives clear evidence for one ranking. Just 46 customers accounted for 48.5% of all spending in the full email arm.

.. container:: guide-details

   **Reproduce the gains, ties and paired standard errors in Python**

   The first recency band covers 13.9% of the holdout. The second takes us to 25.9%. At either budget, ``np.interp`` averages over random selections within the second band. For each of 500 draws, evaluate both rules on the same random half of the holdout without replacement. The standard deviation of the paired differences estimates the standard error at each budget with the fitted means held fixed.

   Keep the original cents. Flooring each purchase separately reproduces the historical means of $1.41 and $0.65 in `Radcliffe’s analysis <https://www.stochasticsolutions.com/pdf/HillstromChallenge.pdf#page=12>`__\ . Run with scikit-uplift 0.9.0 or later.

   .. code-block:: python

      """Compare two email rankings on Hillstrom."""
      import matplotlib.pyplot as plt
      import numpy as np
      from matplotlib.ticker import PercentFormatter
      from sklearn.linear_model import LinearRegression

      from sklift.datasets import fetch_hillstrom
      from sklift.metrics import gain_curve

      # Keep both arms and all zero outcomes.
      X, spend, group = fetch_hillstrom(target_col="spend", return_X_y_t=True)
      keep = group.isin(["Mens E-Mail", "No E-Mail"])
      y = spend[keep].to_numpy()
      t = (group[keep] == "Mens E-Mail").to_numpy(dtype=int)
      past = X.loc[keep, "history"].to_numpy()
      recent = -X.loc[keep, "recency"].to_numpy()

      # Estimate one mean per arm on a separate fifth of the data.
      order = np.random.default_rng(4126).permutation(len(y))
      split = len(y) // 5
      train, test = order[:split], np.sort(order[split:])
      model = LinearRegression().fit(t[train, None], y[train])
      means = model.predict([[0], [1]])

      def evaluation(rows):
          return dict(propensity={0: 0.5, 1: 0.5}, outcome_labels=[0, 1],
                      outcome_predictions=np.tile(means, (len(rows), 1)))

      # Compare gains at the same coverage.
      budget = [10_000 / 64_000, 0.20]
      options = evaluation(test)
      rules = [(past, "Past spending"), (recent, "Most recent purchase")]
      for priority, label in rules:
          q, gain = gain_curve(y[test], priority[test], t[test], **options)
          print(label, np.interp(budget, q, gain))
          line, = plt.plot(q, gain, label=label)
          at_20 = np.interp(0.20, q, gain)
          plt.plot(0.20, at_20, "o", color=line.get_color())

      print("Random", np.multiply(budget, gain[-1]))
      plt.plot([0, 1], [0, gain[-1]], "k--", label="Random")
      plt.axvline(0.20, color="grey", linestyle=":")
      plt.gca().xaxis.set_major_formatter(PercentFormatter(xmax=1))
      plt.xlabel("Customers emailed")
      plt.ylabel("Extra two-week spend per eligible customer ($)")
      plt.legend()

      # Estimate the uncertainty at each budget separately.
      def gains_at_budget(rows, priority):
          q, gain = gain_curve(
              y[rows], priority[rows], t[rows], **evaluation(rows)
          )
          return np.interp(budget, q, gain)

      rng = np.random.default_rng(4127)
      differences = []
      for _ in range(500):
          half = rng.choice(test, size=len(test) // 2, replace=False)
          diff = gains_at_budget(half, past) - gains_at_budget(half, recent)
          differences.append(diff)
      print("SE of gain differences", np.std(differences, axis=0, ddof=1))

      # Historical comparison on both complete arms.
      for label in ("Mens E-Mail", "No E-Mail"):
          amounts = spend[group == label]
          buyers = amounts[amounts > 0]
          print(label, "buyers / assigned", len(buyers), "/", len(amounts))
          print("Mean spend, all and buyers only", amounts.mean(), buyers.mean())
          print("Mean after dropping cents", np.floor(amounts).mean())
          large = amounts[amounts > 200]
          share = large.sum() / amounts.sum()
          print("Count and share of spending over $200", len(large), share)

      plt.show()

.. _cumulative-gain-curve-compare-curves:

For a side-by-side comparison of outcomes, units and normalization, see :ref:`How do uplift curves differ? <choosing-an-uplift-metric-compare-curves>`

.. _gain-examples:

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Does a ranking trained on visits also improve spending? Evaluate two-week spending, including zeros. The first result is the estimated extra dollars per eligible customer at 20% coverage.

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier
   from sklift.datasets import fetch_hillstrom
   from sklift.models import TLearner

   X, outcomes, arm = fetch_hillstrom(target_col="all", return_X_y_t=True)
   y = outcomes["visit"]
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=200, random_state=42)
   model = TLearner(tree)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   score = model.predict(X.loc[test]).reshape(-1)
   w_test = w.loc[test].to_numpy()

   import numpy as np
   from sklift.metrics import gain_curve, gain_auc_score

   spend = outcomes.loc[test, "spend"].to_numpy()
   p = {0: 0.5, 1: 0.5}
   q, gain = gain_curve(spend, score, w_test, propensity=p)
   print("Gain at 20% ($ per eligible customer):", np.interp(0.2, q, gain))
   print("Gain AUC ($ per eligible customer):",
         gain_auc_score(spend, score, w_test, propensity=p))

**Full notebook** · :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`

To give different parts of the ranking more weight, continue to :doc:`RATE <rate>`.

.. _cumulative-gain-curve-references:

References
==========

1️⃣ Horvitz & Thompson (1952). `A Generalization of Sampling Without Replacement From a Finite Universe <https://doi.org/10.1080/01621459.1952.10483446>`__\ .

2️⃣ Dudík, Langford & Li (2011). `Doubly Robust Policy Evaluation and Learning <https://arxiv.org/abs/1103.4601>`__\ .

3️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ .

4️⃣ Radcliffe. `Hillstrom Challenge <https://www.stochasticsolutions.com/pdf/HillstromChallenge.pdf>`__\  (Tables 1, 2, 7, 10).
