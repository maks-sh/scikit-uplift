*********************
Uplift curve and AUUC
*********************

.. meta::
    :description:
        Learn how to read an uplift curve, estimate extra buyers at
        different campaign sizes and calculate normalized AUUC in Python.

Should a store email the top 10% of customers, the top 40% or everyone? The
**uplift curve** estimates how many extra customers would buy if the store
emailed everyone in the selected audience instead of emailing nobody. The
**area under the uplift curve (AUUC)** summarizes the ranking across
audience sizes.

Why can the curve rise as uplift falls?
=======================================

Consider a hypothetical randomized test with 10,000 customers. Each had a 50% chance of
receiving an email and a 50% chance of receiving none. The outcome is
whether the customer bought anything within seven days. A model trained on
other customers ranked them using only information available before the
experiment.

Start with the highest scores. Among the first :math:`n` customers,
subtract the purchase rate without email (:math:`p_C`) from the rate with
email (:math:`p_T`). Multiply by the **total number** selected to get the
curve height.

.. math::

    U(n) = n\,(p_T - p_C).

* **Top 10%.** There are 120 buyers among 500 email recipients and 90 among
  500 controls. The difference is 24% − 18% = 6 percentage points. For
  1,000 customers, that gives **60 extra buyers**.

* **Top 40%.** The next 3,000 customers have a smaller difference of 4
  percentage points. The top 4,000 now have 450 buyers among 2,000
  recipients and 360 among 2,000 controls. Average uplift falls to 4.5
  percentage points, yet 4,000 × 0.045 gives **180 extra buyers**.

* **Everyone.** Among the last 6,000 customers the rates are 16% with email
  and 18% without. Including them reduces the estimate by 120 buyers,
  leaving **60 extra buyers** overall.

.. figure:: ../../_static/images/user_guide/auuc.svg
    :align: center
    :width: 560px
    :alt: The uplift curve rises from zero to 60 extra buyers at 10%
        coverage, peaks at 180 at 40% and falls to 60 at full coverage.

    At 40% coverage the random line gives 40% of the final gain, or 24
    extra buyers. The model estimates 180 at the same coverage.

An audience needs both groups to estimate uplift. If a group is missing,
:func:`.uplift_curve` uses zero for its rate when drawing the curve. Skip
that point when interpreting the effect.

The :ref:`Qini curve <qini-auc>` scales the same rate difference by the
number of treated customers. At 10% coverage its height is 500 × 0.06 = 30.
The two curves need not stay in a fixed proportion if the treatment share
changes.

How to read normalized AUUC
===========================

Join successive points with straight lines and add the areas of the
trapezoids underneath. The model area here is 1,110,000. The random line
joins the origin to the full audience, so its area is 10,000 × 60 / 2 =
300,000.

:func:`.uplift_auc_score` compares the area above random selection with the
area a perfect ranking gains over the same baseline. Write :math:`A` for
each area before subtracting the baseline.

.. math::

    \mathrm{AUUC} =
    \frac{A_{\mathrm{model}} - A_{\mathrm{random}}}
         {A_{\mathrm{perfect}} - A_{\mathrm{random}}}.

Here the perfect area is 27,119,611. The score is **0.0302**, about 3% of
the available area above random. This score has no units. A score of 0
matches the random area, 1 matches the perfect area and a negative score
falls below random. If the perfect and random areas coincide, the score is
undefined.

:func:`.perfect_uplift_curve` uses observed assignments and purchases to
maximize trapezoidal area, allowing tied scores. It puts treated buyers first,
followed by control nonbuyers. It tries both orders for the remaining groups,
treated nonbuyers and control buyers. Customers in each category share one
score. The larger area wins, with the historical order kept for equal
areas. This reference cannot reveal who bought because of the email.

Calculate the curve and score in Python
=======================================

Rebuild the three score bands from their counts. Each band has the same
number of customers in each group in this example. Customers with equal
scores enter together, so there are three points after the origin.

.. code-block:: python

    import numpy as np
    from sklift.metrics import uplift_auc_score, uplift_curve


    def band(score, n, treated_buyers, control_buyers):
        # Each group has n customers.
        t = np.repeat([1, 0], n)
        y = np.repeat([1, 0, 1, 0], [
            treated_buyers, n - treated_buyers,
            control_buyers, n - control_buyers,
        ])
        return np.full(2 * n, score), t, y


    scores, email, bought = np.hstack([
        band(3, 500, 120, 90),
        band(2, 1500, 330, 270),
        band(1, 3000, 480, 540),
    ])
    n, extra = uplift_curve(bought, scores, email)
    print(n.tolist())     # [0, 1000, 4000, 10000]
    print(extra.round(2).tolist())  # [0.0, 60.0, 180.0, 60.0]
    print(round(uplift_auc_score(bought, scores, email), 4))  # 0.0302

A higher AUUC can still mean lower :ref:`uplift at your budget
<uplift-at-k>`. Choose the cutoff on validation data and check it once on
an independent test set. See how to :doc:`compare two models
</tutorials/compare-uplift-models-with-qini>` at a fixed budget and across
the ranking.
