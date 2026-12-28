**********************
Choosing QINI or AUTOC
**********************

.. meta::
    :description:
        Compare two coupon rankings using the targeting operator characteristic
        (TOC). See how QINI and AUTOC weight the first customers differently.

A shop sends coupons. Some weeks it can reach a quarter of its customers,
other weeks three quarters. Ranking A looks better for the small campaign.
Ranking B looks better for the large one. Which ranking scores higher
across campaign sizes?

Both scores average the advantage over random selection across campaign
sizes. **QINI** measures extra spending per eligible customer. **AUTOC**
measures it per selected customer. This changes how much the first few
places in the ranking matter.

Read the effect among the top customers
=======================================

Take four independent customers from a randomized test. Each had a 50%
chance of receiving a coupon (1) or no coupon (0). The outcome is spending
in pounds during the following week. Both models scored the customers
before assignment. Higher scores get priority.

.. code-block:: python

    from sklift.metrics import gain_curve, rank_average_treatment_effect

    spend = [9, 5, 8, 2]
    coupon = [1, 1, 0, 0]
    a = [4, 3, 2, 1]
    b = [3, 4, 1, 2]
    design = {0: 0.5, 1: 0.5}

With inverse propensity scoring, :func:`.gain_curve` doubles each amount
because its assignment probability was one half.
It adds treated amounts and subtracts control amounts. The four
contributions are **18, 10, −16 and −4**. These are noisy estimates.
We never observe both outcomes for one customer.

The mean contribution is £2 per customer. For any coverage q > 0,
subtract this overall mean from the mean contribution among the top
fraction q. The result is the **targeting operator
characteristic (TOC)**.

* At 25%, A selects the first customer. Its TOC is £18 − £2 = **£16**.
  B selects the second customer, giving £10 − £2 = **£8**.
* At 50%, both select the same two customers. Both get **£12**.
* At 75%, A adds the third customer. Its TOC drops to
  (18 + 10 − 16) / 3 − 2 = 2 pounds. B adds the fourth
  customer instead and gets **£6**.
* At 100%, the selected group is the whole audience. Both get **£0**.

Why the rankings switch places
==============================

The :ref:`cumulative gain <cumulative-gain>` curve divides the sum of the
selected contributions by **all** customers. At 25%, A's £16 advantage
per selected customer becomes £4 per eligible customer. This is the gap
between gain G(q) and random selection at the same coverage.

**G(q) − q × G(1) = q × TOC(q)**

For A at 25%, the gain over sending no coupons is £18 / 4 = £4.50.
Selecting a quarter at random gives 0.25 × £2 = £0.50. Subtracting
that baseline gives the same £4 advantage.

.. figure:: ../../_static/images/user_guide/qini_autoc.svg
    :align: center
    :width: 500px
    :alt: At 25%, A leads B by £8 on TOC and £2 on gain above random.
        At 75%, B leads A by £4 on TOC and £3 on gain above random.

    The top panel joins the four TOC values for each ranking to show
    where the lead changes. The bottom panel multiplies each value by
    the fraction selected, giving B's later lead more weight.

**AUTOC** (area under the TOC) gives equal weight to the four TOC
values at 25%, 50%, 75% and 100%. Average the points directly.
This gives **£7.50 for A**
and **£6.50 for B**. A's £8 lead at 25% outweighs B's £4 lead at 75%.

**QINI** (the default) integrates the lower curve by trapezoids,
as in :func:`.gain_auc_score`. The gap is zero at both ends, so on this
even grid the area equals the average of the four values at positive
coverage. A gets **£2.875** and B gets **£3.125**. A's lead is now
£2 and B's is £3. This is why AUTOC gives the start of the list more
weight relative to QINI.

Compare both rankings on the same customers
===========================================

Use :func:`.rank_average_treatment_effect` with B as the reference to
estimate A minus B. Choose the target before examining test outcomes.

.. code-block:: python

    for target in ("qini", "autoc"):
        result = rank_average_treatment_effect(
            spend, a, coupon, propensity=design, reference_uplift=b,
            target=target, random_state=7,
        )
        print(target, round(result.estimate, 2), round(result.standard_error, 2))
    # qini -0.25 1.51
    # autoc 1.0 3.02

The second number on each line is the paired standard error. Both
errors are larger than the absolute differences. Four rows
illustrate the arithmetic but give unreliable uncertainty estimates.
Even the top half contains no control customers. See
:ref:`how the paired comparison works <rank-average-treatment-effect>`
and the :doc:`email example </tutorials/compare-targeting-policies>`.

* Choose **QINI** to compare extra spending across campaign sizes
  relative to random selection, spread over the whole audience.
* Choose **AUTOC** when finding a small group that benefits most
  matters more. Check that your test has enough observations near the top.
* For **one fixed limit**, compare gains at that coverage. The standard
  errors above apply to the ranking summaries.

What if the shop uses only the two limits in the opening question?
Weight the gains at 25% and 75% by how often each occurs. Suppose the
two limits are equally common and the audience size stays the same.
Compared with sending no coupons, the estimated extra spending per
eligible customer averages **£3.75 for A** from (£4.50 + £3) / 2 and
**£4.25 for B** from (£2.50 + £6) / 2. Both ranking summaries also
include other campaign sizes.

The :ref:`classic Qini coefficient <qini-auc>` from :func:`.qini_auc_score`
requires binary outcomes and normalizes by a perfect reference.
Both summaries here stay in pounds and need no perfect ranking.

Reproduce the curves
====================

The scores here are distinct, so each step adds one customer.
Leave out zero coverage when dividing by the fraction selected.

.. code-block:: python

    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, (top, bottom) = plt.subplots(2, 1, sharex=True)
    for scores, label, style in [(a, "A", "o-"), (b, "B", "s--")]:
        q, gain = gain_curve(spend, scores, coupon, propensity=design)
        gap = gain - q * gain[-1]
        top.plot(q[1:], gap[1:] / q[1:], style, label=label)
        bottom.plot(q, gap, style, label=label)
    top.set_ylabel("TOC (£)")
    top.legend()
    bottom.set_ylabel("q × TOC (£)")
    bottom.set_xticks(q)
    bottom.xaxis.set_major_formatter(PercentFormatter(1))
    plt.show()

When scores tie, :func:`.gain_curve` returns one point per distinct
score plus the origin. AUTOC still uses every k/n from
1/n to 1. It averages over possible orders within a tie.
Averaging only the TOC values at distinct thresholds can give a different answer.

See `Yadlowsky et al. (2025)
<https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`_ for the
rank-weighted average treatment effects (RATE) framework.
