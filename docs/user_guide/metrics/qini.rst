*******************************
Qini curve and Qini coefficient
*******************************

.. meta::
    :description:
        Calculate a Qini curve from purchase counts, compare it with an
        uplift curve and interpret a negative Qini coefficient in Python.

A store can email only 10% of its customers. Does its model put the
customers who benefit most near the top? The **Qini curve** estimates
how many extra buyers the email generated among the treated customers
as we move down the ranking. The **Qini coefficient** summarizes how
much the curve improves on random selection across audience sizes.

How to calculate a point
========================

Imagine a test with 10,000 customers. Each had a 50% chance of being
assigned to email and a 50% chance of receiving no email. Count a purchase
within seven days as 1 and no purchase as 0. Rank everyone together by
predicted uplift, highest first. Use a model trained on other customers
and features measured before assignment.

Take the top 1,000 customers. Among the 500 assigned to email, 120 bought
something. Among the 500 controls, 90 bought something. Their purchase
rates are 24% and 18%. The difference is **6 percentage points**.

How many of those 500 treated customers would we expect to buy without
email? Apply the control rate. That gives 500 × 0.18 = 90
expected buyers. The Qini curve at 1,000 is **120 − 90 = 30 extra buyers**.
We cannot tell which individuals bought because of the email.

In the top :math:`n`, write :math:`N_T` and :math:`N_C` for the numbers
of treated and control customers. Write :math:`R_T` and :math:`R_C` for
their buyer counts. With both groups present, scikit-uplift computes

.. math::

    Q(n) = R_T - R_C\frac{N_T}{N_C}.

Recalculate the ratio **within each selected audience**. Other definitions
of Qini can use a different ratio. If there are no controls,
:func:`.qini_curve` subtracts zero. Only interpret a point as an effect
estimate when both groups are present. Small groups give noisy estimates.

Qini curve vs. uplift curve
===========================

Both curves use the same difference in purchase rates. The question is
how many customers that difference applies to.

* **Qini curve.** Among the 500 customers assigned to email, the estimated
  increase is 500 × 0.06 = **30 buyers**.
* **Uplift curve.** If all 1,000 selected customers received email, the
  estimated increase over sending none is 1,000 × 0.06 = **60 buyers**.

The Qini curve is half as high here because half the selected customers
were treated. This fraction can change as the audience grows. The two
curves can then have different shapes. See :ref:`uplift curve and AUUC
<uplift-auc>`.

Reading the curve
=================

Suppose the model gives only three scores. Customers with the same score
enter together. At 40% coverage there are 450 treated buyers and 360
control buyers, with 2,000 customers in each group. Qini reaches 90.
In the last group, 480 treated customers and 540 controls buy, out of
3,000 on each side. Adding them brings Qini down to 30.

.. figure:: ../../_static/images/user_guide/qini_curve.svg
    :align: center
    :width: 540px
    :alt: Qini reaches 90 buyers at 40% coverage. Reversing the scores
        gives −60 at 60%. Both rankings end at 30, like the random line.

    At 40% coverage the model is 90 − 12 = **78 buyers above random**.
    Reverse the order and the curve drops below random. Every ranking
    of these customers ends at the same point.

The **random line** joins zero to the full-audience result. At 40% it
gives 0.40 × 30 = 12. A falling curve means the added group lowered the
cumulative estimate. The curve can fall and still be above random.

What does the coefficient mean?
===============================

Join adjacent points with straight lines and add the areas of the
trapezoids. Call the area under each curve :math:`A`. The Qini coefficient
compares two areas above the same random line.

.. math::

    \frac{A_{\mathrm{model}} - A_{\mathrm{random}}}
         {A_{\mathrm{perfect}} - A_{\mathrm{random}}}.

The **perfect curve** uses the observed purchases and assignments.
By default, :func:`.perfect_qini_curve` finds a ranking with the largest
trapezoidal area, allowing ties. It can use outcomes that a model would
never know when deciding whom to email.

Here the model area is 555,000 and the random area is 150,000. The
perfect area is 8,462,550. Dividing 405,000 by 8,312,550 gives **0.0487**.
This unitless score means the ranking captures about 4.9% of the available
area above random. The estimated change in purchase rate for the
top 10% is still 6 percentage points.

A coefficient of **1** matches the perfect area and **0** matches the
random area. A **negative coefficient** means the model has less area
than random. Reverse this ranking and the coefficient becomes **−0.0487**,
yet the 5,000 email recipients still account for an estimated 30 extra buyers.
If the perfect and random areas coincide, the coefficient is undefined.

.. note::
    Keep the package version and reference setting fixed when comparing
    scores. With many control buyers, placing treated nonbuyers last can
    give more area than the older rule of placing control buyers last.
    With ``negative_effect=False``, the reference assumes no negative
    effects. For positive net gain it rises to that gain and stays flat.
    A coefficient above 1 is then possible.

How large can Qini be?
----------------------

**Can a model that ranks groups perfectly score only 0.0356?** Yes.
The default :func:`.qini_auc_score` has a maximum of **1** when defined.
Its perfect reference can put treated buyers first because it knows
who bought. Using those outcomes to rank the same test customers would
leak the answers into the predictions.

Suppose an email raises everyone's purchase probability by 5 percentage
points. Even if the increase were 50 points, nobody would benefit more
than anyone else. At every coverage level, the **expected advantage of
ranking over random selection is zero**.

Now take three equal groups with effects of 12, 8 and 0 percentage
points. The average effect is about 6.67 points. If every group gained
that much, the order would still make no difference. Here we expect
more buyers by contacting the 12-point group first.

In both synthetic examples below, the model ranks groups by their true
effects, with ties within groups. Each group has 50 email recipients and
50 controls. Counts match the assumed probabilities exactly.

.. list-table:: Buyers per 50 (email, control)
    :header-rows: 1

    * - Effect
      - A
      - B
    * - +12 points
      - (33, 27)
      - (6, 0)
    * - +8 points
      - (27, 23)
      - (4, 0)
    * - 0 points
      - (20, 20)
      - (0, 0)

In both examples the Qini curve reaches 6, 10 and 10 extra buyers
after 100, 200 and 300 customers. Its area above random is **600**.
But A has 80 treated buyers to put first and B has only 10. This
changes the perfect area above random, the denominator of the score.

* **A.** 600 / 16,850 ≈ **0.0356**.
* **B.** 600 / 1,450 ≈ **0.4138**.

The lower baseline purchase rates in B changed the score. The targeting
decisions stayed the same. **A low coefficient can go with the best
possible ordering of the groups.**

For :ref:`RATE QINI <rank-average-treatment-effect>`, the best order gives
about **0.01333 extra buyers per eligible customer** above random, averaged
across coverage levels. Each group is split evenly, with a 50% chance of email.
So double the extra buyers to estimate the effect of emailing everyone
selected. Divide both axes by 300 to get coverage and gain per eligible
customer. The area is 600 × 2 / 300², with no perfect reference.

.. note::

    **What limits population RATE QINI?** The best ranking puts the
    largest true expected effects first, given the features available
    before treatment. Draw two customers independently. If their effects
    are :math:`\tau` and :math:`\tau'`, the maximum is one quarter of the
    average absolute difference, :math:`Q^* = E[|\tau - \tau'|]/4`.
    Equal effects give zero.

    For a binary outcome, the upper limit is **0.25** when half have
    effect +1 and half −1. With only nonnegative effects, the limit is
    **0.125**, attained with half at 0 and half at +1. These limits apply
    to gain above random per eligible customer averaged over coverage
    fractions. Sampling noise can push estimates above them. See
    `Yadlowsky et al., Example 3 <https://arxiv.org/pdf/2111.07966#page=6>`_
    for the definition of RATE QINI.

Compare models on the **same holdout** with the same reference and package
version. A common positive denominator preserves the order by area above
random. The treatment share and baseline rates can change that denominator.
Averaging scores gives more weight to areas with smaller denominators.
To assess business impact, report the extra buyers at your actual budget
and the uncertainty in that estimate.

Calculate Qini in Python
========================

Use one row per customer. The counts below alternate between email and
control within each score band. The scores determine the order and ties.
Use :func:`.qini_auc_score` for the normalized coefficient.

.. code-block:: python

    import numpy as np
    from sklift.metrics import qini_auc_score, qini_curve

    sizes = [500, 500, 1500, 1500, 3000, 3000]
    buyers = [120, 90, 330, 270, 480, 540]
    email = np.repeat([1, 0] * 3, sizes)
    scores = np.repeat([3, 2, 1], [1000, 3000, 6000])
    bought = np.concatenate([
        np.repeat([1, 0], [b, n - b]) for b, n in zip(buyers, sizes)
    ])

    n, qini = qini_curve(bought, scores, email)
    print(n.tolist())     # [0, 1000, 4000, 10000]
    print(qini.tolist())  # [0.0, 30.0, 90.0, 30.0]
    print(round(qini_auc_score(bought, scores, email), 4))   # 0.0487
    print(round(qini_auc_score(bought, -scores, email), 4))  # -0.0487

Use this classic coefficient for a binary outcome under a common random
assignment probability. For spending or varying assignment probabilities,
see :ref:`cumulative gain <cumulative-gain>`. The :ref:`RATE QINI
<rank-average-treatment-effect>` target measures area above random in
outcome units without dividing by a perfect area.

For a fixed contact budget, check :ref:`uplift at that budget <uplift-at-k>`
on an independent test set. In the Lenta tutorial,
:doc:`read the Qini curve at 10% coverage </tutorials/uplift-metrics>`.
