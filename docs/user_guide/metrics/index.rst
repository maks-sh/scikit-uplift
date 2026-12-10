.. _uplift-metrics-guide:

**************
Uplift metrics
**************

.. meta::
    :description:
        Choose uplift metrics for a campaign budget or a whole ranking. Learn how
        uplift@k, normalized AUUC, Qini and weighted average uplift are calculated.

An uplift model ranks customers by how much a treatment is expected to change
their outcome. A store that can send messages to only 10% of its customers
needs to know how much the messages help that selected audience. It may also
want to compare models across several possible campaign sizes.

We cannot observe the same customer's outcome both with and without a message.
Instead, evaluate predictions on a held-out experiment with treatment and
control groups. The comparisons below assume random treatment assignment with
the same assignment probability across the evaluation population. See
:doc:`how to collect treatment and control data </user_guide/introduction/data_collection>`.

The four metrics on this page use the same inputs:

* ``y_true``: observed binary outcomes, such as ``1`` for a purchase and ``0``
  for no purchase;
* ``uplift``: model scores, where higher values rank customers as more likely
  to benefit from treatment;
* ``treatment``: ``1`` for customers who received treatment and ``0`` for control.

Keep all three arrays in the same row order. Use predictions for customers
whose outcomes were not used to fit the model.

.. list-table:: Choose a metric for the decision
   :header-rows: 1
   :widths: 25 50 25

   * - Metric
     - What it measures
     - Scale
   * - :ref:`Uplift@k <uplift-at-k>`
     - The treatment effect among the highest-ranked customers at a chosen budget
     - Difference in response rates
   * - :ref:`Area Under Uplift Curve <uplift-auc>`
     - Ranking quality across audience sizes, using an uplift curve
     - Normalized area
   * - :ref:`Area Under Qini Curve <qini-auc>`
     - Ranking quality across audience sizes, using a Qini curve
     - Normalized area
   * - :ref:`Weighted average uplift <weighted-average-uplift>`
     - The average of response-rate differences in score bands
     - Difference in response rates

.. _uplift-at-k:

Uplift@k
========

Use :func:`.uplift_at_k` when you know how many customers you can contact.
With ``strategy="overall"``, sort all evaluation customers by predicted uplift
and select the top ``k``. In that selected audience, count treatment customers
(:math:`N_T`), control customers (:math:`N_C`) and their positive outcomes
(:math:`R_T` and :math:`R_C`). Then compute:

.. math::

    \operatorname{uplift@k} = \frac{R_T}{N_T} - \frac{R_C}{N_C}.

For example, suppose the top 10% contains 500 treated customers with 120
purchases and 500 control customers with 90 purchases. Their response rates
are 24% and 18%, so uplift@10% is ``0.06``: a difference of **6 percentage
points**. This is the estimated effect in the selected audience.

.. code-block:: python

    from sklift.metrics import uplift_at_k

    uplift10 = uplift_at_k(
        y_true, uplift, treatment, strategy="overall", k=0.10
    )

A float ``k`` selects a proportion; an integer selects a number of customers.
With ``strategy="by_group"``, the function instead selects the top fraction
within each arm separately. Those arms can have different score thresholds.
For integer ``k``, ``by_group`` selects ``k`` customers from each arm, while
``overall`` selects ``k`` in total. Keep the strategy and budget fixed when
comparing models.

Both selected groups need observations. With ``overall``, an audience missing
one arm raises ``ValueError``; choose a larger audience before interpreting
its treatment effect.

.. _uplift-auc:

Area Under Uplift Curve
=======================

Use :func:`.uplift_auc_score` to summarize a ranking across audience sizes.
For each prefix of the ranked audience, :func:`.uplift_curve` multiplies the
treatment-minus-control response rate by the number of selected customers.
For a prefix containing both arms, its height is:

.. math::

    U(n) = n\left(\frac{R_T(n)}{N_T(n)} - \frac{R_C(n)}{N_C(n)}\right).

Here, :math:`n` is the total number of selected customers; the counts in
parentheses use only those customers. A higher curve indicates more estimated
extra responses if an audience like that prefix receives treatment.

scikit-uplift reports a **normalized** area under this curve, rather than
its raw area. It subtracts the area under the random-targeting line and
divides by the corresponding area for a perfect reference:

.. math::

    \operatorname{AUUC}_{\mathrm{normalized}} =
    \frac{A_{\mathrm{model}} - A_{\mathrm{random}}}
         {A_{\mathrm{perfect}} - A_{\mathrm{random}}}.

The random line connects the origin to the full-audience endpoint. The perfect
reference is constructed from observed outcomes and treatment labels; it does
not reveal any customer's unobserved outcome. When the denominator is nonzero,
``0`` matches the random reference area and ``1`` matches the perfect reference
area. A negative score means less area than the random reference. If the
perfect and random reference areas coincide, the normalized score is undefined.

.. code-block:: python

    from sklift.metrics import uplift_auc_score

    auuc = uplift_auc_score(y_true, uplift, treatment)

A model with a higher AUUC can still have a lower uplift at your particular
contact budget. Check :ref:`uplift@k <uplift-at-k>` for that budget as well.

.. _qini-auc:

Area Under Qini Curve
=====================

Use :func:`.qini_auc_score`, also called the **Qini coefficient**, for another
summary of the whole ranking. For a prefix containing both arms,
:func:`.qini_curve` subtracts control responses scaled to the treatment-group
size from the observed treatment responses:

.. math::

    Q(n) = R_T(n) - R_C(n)\frac{N_T(n)}{N_C(n)}.

The Qini curve therefore scales the response-rate difference by the number of
treated customers in the prefix. The uplift curve scales it by the total
number of customers. The two curves can differ as the treatment share varies
along the ranking.

The Qini coefficient uses the same area normalization described above:
subtract the random reference area, then divide by the perfect reference area
above random. It also needs a nonzero denominator. Its values describe ranking
quality, rather than a response-rate difference or a number of purchases.

.. code-block:: python

    from sklift.metrics import qini_auc_score

    qini = qini_auc_score(y_true, uplift, treatment, negative_effect=True)

``negative_effect=True`` allows negative treatment effects in the perfect
reference. Setting it to ``False`` changes that reference and the normalization,
so compare scores calculated with the same setting. For a fixed campaign
budget, also inspect :ref:`uplift@k <uplift-at-k>`.

.. _weighted-average-uplift:

Weighted average uplift
=======================

Use :func:`.weighted_average_uplift` to summarize differences in response rates
across score bands. Sort customers by predicted uplift, split them into
``bins`` bands, and calculate treatment-minus-control response rates in each
band. These bands are separate audiences, rather than cumulative prefixes.

If band :math:`b` has uplift :math:`\Delta_b` and :math:`N_{T,b}` treatment
customers, the result is:

.. math::

    \operatorname{weighted\ average\ uplift} =
    \frac{\sum_b N_{T,b}\Delta_b}{\sum_b N_{T,b}}.

The weights are treatment-group counts. For example, ``0.02`` is a weighted
average response-rate difference of **2 percentage points**.

.. code-block:: python

    from sklift.metrics import weighted_average_uplift

    weighted_uplift = weighted_average_uplift(
        y_true, uplift, treatment, strategy="overall", bins=10
    )

``overall`` splits the pooled ranking into bands. ``by_group`` splits each
arm separately and compares corresponding bands. Every band needs both
treatment and control observations; the function raises ``ValueError`` if an
arm is missing. Use fewer bands when the evaluation sample is too small.

Changing ``bins`` or ``strategy`` can change the result. Keep them fixed when
comparing models, and inspect :func:`.uplift_by_percentile` to see which bands
drive the average. This average does not isolate the audience at a particular
contact budget.

Worked example
==============

:doc:`Evaluate an uplift model on the Lenta campaign </tutorials/uplift-metrics>`
to calculate these metrics and read their plots. See the
:doc:`metrics API </api/metrics/index>` for function parameters and the
:doc:`visualization API </api/viz/index>` for plotting options.
