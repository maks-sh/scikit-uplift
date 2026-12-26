.. _uplift-metrics-guide:

**************
Uplift metrics
**************

.. meta::
    :description:
        Choose uplift metrics for a campaign budget or a whole ranking. Learn how
        uplift@k, uplift by percentile, normalized AUUC, Qini and weighted average
        uplift are calculated.

An uplift model ranks customers by how much a treatment is expected to change
their outcome. A store that can send messages to only 10% of its customers
needs to know how much the messages help that selected audience. It may also
want to compare models across several possible campaign sizes.

We cannot observe the same customer's outcome both with and without a message.
Instead, evaluate predictions on a held-out experiment with treatment and
control groups. The comparisons below assume random treatment assignment with
the same assignment probability across the evaluation population. See
:doc:`how to collect treatment and control data </user_guide/introduction/data_collection>`.

Each metric uses three inputs.

* Observed outcomes, such as a purchase indicator or net revenue.
* Predicted uplift scores. Higher scores indicate a larger expected benefit.
* Treatment assignments, with 1 for treatment and 0 for control.

Keep outcomes, scores and treatment labels in the same row order. Use
predictions for customers whose outcomes were not used to fit the model.
For binary outcomes, the mean is the response rate. Uplift@k, uplift by
percentile and weighted average uplift also accept
:ref:`continuous outcomes and counts <continuous-outcome-metrics>`.
The uplift and Qini curves on this page require binary outcomes.

.. list-table:: Choose a metric for the decision
   :header-rows: 1
   :widths: 25 50 25

   * - Metric
     - What it measures
     - Scale
   * - :ref:`Uplift@k <uplift-at-k>`
     - The treatment effect among the highest-ranked customers at a chosen budget
     - Difference in mean outcomes
   * - :ref:`Uplift by percentile <uplift-by-percentile>`
     - Treatment effects in separate score bands
     - Difference in mean outcomes
   * - :ref:`Area Under Uplift Curve <uplift-auc>`
     - Ranking quality across audience sizes, using an uplift curve
     - Normalized area
   * - :ref:`Area Under Qini Curve <qini-auc>`
     - Ranking quality across audience sizes, using a Qini curve
     - Normalized area
   * - :ref:`Weighted average uplift <weighted-average-uplift>`
     - The average of band uplifts weighted by treatment-group size
     - Difference in mean outcomes

.. _uplift-at-k:

Uplift@k
========

Use uplift@k when you know how many customers you can contact. Sort all
evaluation customers by predicted uplift and select the top fraction or number
of customers. In that audience, count treatment customers (:math:`N_T`) and
control customers (:math:`N_C`). Sum their outcomes separately to get
:math:`R_T` and :math:`R_C`. Subtract the control mean from the treatment mean.

.. math::

    \operatorname{uplift@k} = \frac{R_T}{N_T} - \frac{R_C}{N_C}.

For example, suppose the top 10% contains 500 treated customers with 120
purchases and 500 control customers with 90 purchases. Their response rates
are 24% and 18%, so uplift@10% is 0.06: a difference of **6 percentage
points**. This is the estimated effect in the selected audience.

An alternative is to select the top customers within each arm separately.
The two selected groups can then have different score thresholds. Keep the
selection rule and budget fixed when comparing models.

Both selected groups need observations. If an audience contains no customers
from one arm, its uplift cannot be calculated. Choose a larger audience
before interpreting its treatment effect.

.. hint::
    In sklift, this metric corresponds to :func:`.uplift_at_k`.
    Use ``strategy="overall"`` for the pooled ranking or
    ``strategy="by_group"`` to select within each arm separately.

    A float ``k`` selects a proportion; an integer selects a number of customers.
    Integer ``k`` applies to the whole audience with ``overall`` and to each
    arm with ``by_group``. With ``overall``, the function raises ``ValueError``
    if the selected audience is missing one arm.

.. _uplift-by-percentile:

Uplift by percentile
====================

Inspect separate score bands when the contact budget is undecided. Sort the
audience by predicted uplift and split it into bands; ten bands are deciles.
The 10–20% band excludes the top 10%, unlike cumulative uplift@20%.

.. figure:: ../../_static/images/user_guide/ug_uplift_by_percentile_en.png
    :align: center
    :width: 640px
    :alt: Schematic percentile bands with positive uplift on the left and
        negative uplift on the right; treatment response is green and control
        response is yellow.

    Red bars show uplift; green and yellow bars show treatment and control
    response rates. The :doc:`customer types </user_guide/introduction/clients>`
    illustrate an idealized ranking. They cannot be identified for individual
    customers from a single observed outcome. English labels translated from
    the original illustration in our metrics article.

Compare response rates and group sizes within each band. Positive differences
favor treatment; negative differences favor control, but sampling noise can
affect either. For independent binary observations in band :math:`b`, the
estimated standard error is:

.. math::

    \widehat{\operatorname{SE}}(\Delta_b) =
    \sqrt{\frac{\hat p_{T,b}(1-\hat p_{T,b})}{N_{T,b}}
        + \frac{\hat p_{C,b}(1-\hat p_{C,b})}{N_{C,b}}}.

Here, :math:`\hat p` denotes an observed response rate and :math:`N` the group
size. The plotted error bars show one estimated standard error, not a 95%
confidence interval.

.. hint::
    In sklift, use :func:`.uplift_by_percentile` with ``bins`` and ``std=True``.
    :func:`.plot_uplift_by_percentile` plots the bands. ``total=True`` in the
    table reports full-audience uplift, rather than a sum of band uplifts.

.. _continuous-outcome-metrics:

Continuous outcomes and counts
------------------------------

Should the store message the top half of its customers to increase net
revenue? Measure revenue in pounds per customer over the next seven days.
Include customers who spent nothing. Refunds can make revenue negative.

.. code-block:: python

    from sklift.metrics import uplift_at_k, uplift_by_percentile

    revenue = [10, 6, 12, 10, -2, 4, 0, 2]
    scores = [8, 7, 6, 5, 4, 3, 2, 1]
    message = [1, 0, 1, 0, 1, 0, 1, 0]
    print(uplift_at_k(revenue, scores, message, strategy="overall", k=0.5))
    print(uplift_by_percentile(revenue, scores, message, bins=2, std=True).T)

In the top half, customers who received a message averaged £11 and controls
averaged £8. The estimated gain is **£3 per customer**. In the lower half,
the estimate is −£4. These small groups give little evidence for a decision.

The table reports ``mean_outcome_treatment`` and ``mean_outcome_control``.
With independent observations, each group's mean has estimated variance
:math:`s^2/n`, where :math:`s^2` is the sample variance and :math:`n` is the
group size. The ``std_*`` columns show standard errors. In the top half,
the two means have standard errors of £1 and £2. The standard error of
uplift is :math:`\sqrt{1^2 + 2^2}`, about £2.24.

With one observation, the group mean is available but its standard error
and the standard error of uplift are ``NaN``. With no observations, the
group mean and uplift are also ``NaN``. The total row uses all observations
in each group to estimate its mean and standard error.

By default, the table, plot and :func:`.response_rate_by_percentile` use
binary response rates if all outcomes in the sample are 0 or 1, even as
floats. For counts such as orders per customer, set ``outcome_type="continuous"``
to keep the mean outcome columns and sample variance calculation across
samples.

.. tip::
    Only for known binary outcomes, convert an ``object`` array to a numeric
    array with ``np.asarray(y, dtype=np.int64)``. When summed as objects,
    NumPy booleans can combine as logical OR and narrow integers can overflow.

.. _uplift-calibration-plot:

Plotting uplift calibration
---------------------------

Doubling every predicted uplift leaves the ranking unchanged. To check the
size of the effects, compare the mean prediction in each score band with
the estimated uplift for the same customers on a randomized holdout.

.. figure:: ../../_static/images/user_guide/ug_uplift_calibration.png
    :name: uplift-calibration-bands
    :align: center
    :width: 480px
    :alt: Five score bands. The lowest scores fall below the diagonal and the
        highest scores lie above it.

    Each point represents one band. On the dashed line, prediction and estimate
    agree. In the highest-scoring band, the model predicts an increase of
    **8 percentage points** in the purchase rate. The estimate is **13 points**.

The model predicts effects too close to zero at both ends in this example.
Look for a pattern across bands, since sampling noise can move any one point.

The :download:`Python example <../../_examples/uplift_calibration.py>` fixes
the predictions before simulating purchases. Each customer has a 50% chance
of receiving an email. :doc:`policy_calibration_table </api/metrics/policy_calibration_table>`
uses these assignment probabilities to estimate uplift by
:doc:`inverse propensity scoring (IPS) <validation>`.

.. literalinclude:: ../../_examples/uplift_calibration.py
    :language: python

.. _uplift-auc:

Area Under Uplift Curve
=======================

Use the area under the uplift curve to summarize a ranking across audience
sizes. For each prefix of the ranked audience, the uplift curve multiplies the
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
0 matches the random reference area and 1 matches the perfect reference
area. A negative score means less area than the random reference. If the
perfect and random reference areas coincide, the normalized score is undefined.

The perfect AUUC reference maximizes trapezoidal area, including rankings with
tied scores. It puts treated responders and control nonresponders first, then
compares the two orders of the remaining categories: treated nonresponders
and control responders. Each category forms a tied score group. The order
with the larger area is used; equal areas retain the historical order.

.. hint::
    In sklift, the normalized area corresponds to :func:`.uplift_auc_score`.
    The curve values are available through :func:`.uplift_curve`.

A model with a higher AUUC can still have a lower uplift at your particular
contact budget. Check :ref:`uplift@k <uplift-at-k>` for that budget as well.

.. _qini-auc:

Area Under Qini Curve
=====================

The **Qini coefficient** is another summary of the whole ranking. For a prefix
containing both arms, the Qini curve subtracts control responses scaled to the
treatment-group size from the observed treatment responses:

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

.. figure:: ../../_static/images/user_guide/ug_qini_coefficient.png
    :align: center
    :width: 600px
    :alt: Qini diagram with a blue model curve, red perfect curve, black random
        baseline and normalized coefficient S1 divided by S2.

    Original illustration from our metrics article. Blue is the model, red is
    the perfect reference and black is random targeting. :math:`S_1` is the
    area between the model and random curves. :math:`S_2` is the entire area
    between the perfect and random curves, including the part covered by
    :math:`S_1`. Their ratio is the normalized Qini coefficient.

Keep the perfect-reference definition fixed when comparing scores. For a
fixed campaign budget, also inspect :ref:`uplift@k <uplift-at-k>`.

.. hint::
    In sklift, the Qini coefficient corresponds to :func:`.qini_auc_score`.
    The curve values are available through :func:`.qini_curve`.

    With ``negative_effect=True`` (the default), the reference maximizes
    trapezoidal area over rankings of the observed sample, including tied
    scores. When many control customers respond, ranking treated
    non-responders last can increase that area. Earlier versions always
    ranked control responders last for signed labels. Compare scores using
    the same version and setting.

    With ``negative_effect=False``, the reference assumes no negative
    effects. For a positive net gain it rises to that gain and then stays
    flat. This theoretical reference can give a coefficient above 1.

.. _weighted-average-uplift:

Weighted average uplift
=======================

Weighted average uplift summarizes the differences in mean outcomes across
score bands. Sort customers by predicted uplift and split them into
non-overlapping bands. Within each band, subtract the control mean from
the treatment mean.

If band :math:`b` has uplift :math:`\Delta_b` and :math:`N_{T,b}` treatment
customers, the result is:

.. math::

    \operatorname{weighted\ average\ uplift} =
    \frac{\sum_b N_{T,b}\Delta_b}{\sum_b N_{T,b}}.

The weights are treatment-group counts. For binary outcomes, a result of
0.02 means a weighted average response-rate difference of **2 percentage
points**. In the :ref:`revenue example
<continuous-outcome-metrics>`, each band has two treated customers.
The weighted average is (2 × £3 + 2 × (−£4)) / 4 = **−£0.50 per customer**.

Every band needs treatment and control observations to estimate uplift.
Use fewer bands when the evaluation sample is too small.

The number of bands and the grouping rule can change the result. Keep them
fixed when comparing models, and inspect the individual bands to understand
which ones drive the average. This average does not isolate the audience at
a particular contact budget.

.. hint::
    In sklift, this metric corresponds to :func:`.weighted_average_uplift`.
    Set the number of bands with ``bins``. The ``strategy="overall"`` option
    splits the pooled ranking; ``strategy="by_group"`` splits each arm
    separately and compares corresponding bands.

    The function raises ``ValueError`` if any band is missing an arm.
    Use :func:`.uplift_by_percentile` to inspect the individual bands.

For cross-validation, :func:`.make_uplift_scorer` accepts both
``"weighted_average_uplift"`` and ``"uplift_at_k"`` for numeric outcomes.
Keep the same unique customer IDs on the outcome and treatment Series.

To check stability, :func:`.average_squared_deviation` averages the squared
differences in band uplift between training and validation data. For
revenue in pounds, the result is in pounds squared. Sampling variation
alone can increase this metric, so a high value does not establish overfitting.

Worked example
==============

:doc:`Evaluate an uplift model on the Lenta campaign </tutorials/uplift-metrics>`
to calculate these metrics and read their plots. See the
:doc:`metrics API </api/metrics/index>` for function parameters and the
:doc:`visualization API </api/viz/index>` for plotting options.

You can now :doc:`compare models at a fixed budget and across the full ranking
</tutorials/compare-uplift-models-with-qini>`. Next, use a :doc:`treatment policy
<../policies/index>` to decide which action to take for each customer.

References
==========

`Uplift modeling tutorial: metrics, Part 3 (Russian) <https://habr.com/ru/companies/ru_mts/articles/538934/>`_.
Irina Elisova and Maksim Shevchenko, 2021.
