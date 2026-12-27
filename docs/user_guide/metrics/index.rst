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
control groups. The comparisons below assume random assignment.
For :ref:`cumulative gain <cumulative-gain>`, the known assignment probabilities
can vary by customer. Other metrics in the table assume a common probability. See
:doc:`how to collect treatment and control data </user_guide/introduction/data_collection>`.

All metrics use the following inputs.

* Observed outcomes, such as a purchase indicator or net revenue.
* Predicted uplift scores. Higher scores indicate a larger expected benefit.
* Treatment assignments, with 1 for treatment and 0 for control.

Keep outcomes, scores and treatment labels in the same row order. Use
predictions for customers whose outcomes were not used to fit the model. For
binary outcomes, the mean is the response rate. Uplift@k, uplift by percentile
and weighted average uplift also accept :ref:`continuous outcomes and counts
<continuous-outcome-metrics>`. The uplift and Qini curves on this page require
binary outcomes. For a regression example, see :ref:`hillstrom-spend-ranking`.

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
   * - :ref:`Cumulative gain <cumulative-gain>`
     - Extra outcome relative to treating nobody, at each coverage level
     - Outcome units per eligible customer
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

.. _cumulative-gain:

Cumulative gain
===============

How much extra revenue would the store earn per eligible customer by
messaging the top half instead of nobody? Keep the eight customers and
seven-day outcomes from the :ref:`revenue example <continuous-outcome-metrics>`.
Suppose each customer had a 50% chance of receiving a message.

In the top half, recipients spent £22 in total and controls spent £16.
Each observed outcome represents two customers because the probability
of either assignment was one half. The estimated extra revenue is
:math:`2(22-16) = 12` pounds. Divide by **all eight** eligible customers.
The gain is £1.50 per customer. Uplift@k gave £3 per selected customer.

.. code-block:: python

    from sklift.metrics import gain_auc_score, gain_curve

    design = {0: 0.5, 1: 0.5}
    fraction, gain = gain_curve(revenue, scores, message, propensity=design)
    print(gain[fraction == 0.5])  # [1.5]
    print(gain_auc_score(revenue, scores, message, propensity=design))  # 1.46875

At coverage :math:`q`, :func:`.gain_curve` adds up the estimated effects
of the highest-ranked customers and divides by the sample size.
Each score threshold includes everyone tied at that score. A straight line
between two points gives the expected gain from selecting uniformly within
the tied group. The curve reaches everyone, even customers with negative scores.

Messaging everyone gives an estimated gain of −£0.50 per customer.
Choosing half at random would give half that amount, −£0.25.
At half coverage the ranking improves on random selection by £1.75.
To compare messaging half with messaging nobody, use **£1.50**.

To compare rankings across all coverage levels, :func:`.gain_auc_score`
integrates the gap between gain :math:`G(q)` and the random line
:math:`q G(1)` by trapezoids. In this example the signed area is about
£1.47 per eligible customer. It can exceed one or be negative. It needs
no perfect ranking and remains defined at zero average effect.

Use the assignment probabilities from the experiment. When these vary,
pass one row of probabilities per customer. Both actions need positive
probability for every customer. Inverse propensity scoring weights each
observed outcome by the reciprocal of its assignment probability. This
works even if a small top group has no controls, but the estimate can be
noisy. For doubly robust estimation, also supply held-out predictions
of the outcome under each action. See :doc:`policy` for both estimators.

Try the :doc:`email profit example </tutorials/compare-targeting-policies>`.
For cross-validation, pass the design to :func:`.make_uplift_scorer` with
``metric_name="gain_auc_score"``. Keep row-specific probabilities and any
independently fitted outcome predictions indexed like the treatment Series.

.. _rank-average-treatment-effect:

Comparing two rankings
======================

Suppose the store currently divides customers into two priority groups.
Would sorting them by the model's scores help across campaign sizes?
Fix both rankings before looking at the same eight test outcomes. The
rank-weighted average treatment effect (RATE) compares each ranking
with random selection. Subtract the current ranking's RATE from the
model's RATE to measure the change.

By default, :func:`.rank_average_treatment_effect` uses QINI, the
:ref:`cumulative gain <cumulative-gain>`
area above random selection. It has the same units as revenue per
eligible customer. It differs from the normalized binary Qini score.

.. code-block:: python

    from sklift.metrics import rank_average_treatment_effect

    current = [1, 1, 1, 1, 0, 0, 0, 0]
    result = rank_average_treatment_effect(
        revenue, scores, message, propensity=design,
        reference_uplift=current, random_state=7)
    print(round(result.estimate, 2), round(result.standard_error, 2))  # 0.59 1.05

The estimated advantage is £0.59 per eligible customer. Its standard
error is about £1.05. With just eight customers, this gives little
reason to switch. Each random half contains the same customers for both
rankings. Recompute the ranks and average over ties in each half. The
sample standard deviation of the paired differences estimates the
sampling uncertainty for these fixed rankings.

Choose the target before evaluating the rankings. If the first few
customers matter most, consider ``target="autoc"``. At each fraction
:math:`q=k/n`, subtract the overall mean effect from the mean effect
among the top fraction. This difference is the targeting operator
characteristic (TOC). AUTOC averages these differences for
:math:`k=1,\ldots,n`, giving more relative weight to small audiences.

Use independent customers with known assignment probabilities. A small
probability can leave very few treated customers near the top. Even a
small reported error can then be misleading. This calculation cannot
account for shared household assignments, model training or selection
on the test data. See the :doc:`paired email example
</tutorials/compare-targeting-policies>` and the
`RATE study by Yadlowsky et al. <https://arxiv.org/abs/2111.07966>`_.

.. _hillstrom-spend-ranking:

Who should get the men's email?
===============================

A store can email 10,000 of 64,000 customers. Should it start with
those who spent the most last year or those who bought most recently?
Use the `Hillstrom experiment
<https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`__
to compare the two rankings. The outcome is **dollars spent over the next
two weeks**. It includes no adjustment for costs or later purchases.

Keep customers who spent nothing
--------------------------------

In the full experiment, 267 of 21,307 customers assigned the men's email
bought something, compared with 122 of 21,306 assigned no email.
Mean spending per assigned customer was $1.423 versus $0.653, a difference
of **+$0.77**. Among buyers alone the averages were $113.53 and $114.00.
The email can change who buys. Dropping nonbuyers breaks the randomized
comparison and can even reverse the sign.

The loader keeps cents. Dropping the cents from **each** amount with
``np.floor`` reproduces the $1.41 and $0.65 means in
`Radcliffe's analysis, Tables 1, 2, 7 and 10
<https://www.stochasticsolutions.com/pdf/HillstromChallenge.pdf#page=12>`__.
Below we keep the cents. Just 46 customers spent over $200 in the
men's email group. They account for nearly half its spending.

Set the rankings before evaluation
----------------------------------

Of the three randomized groups, keep only the men's email and no email.
Within these two groups each assignment had probability 0.5.
Both priorities use only past purchases. Negate months since the last
purchase so that a higher score always gets priority. This example
requires scikit-uplift 0.9.0 or later.

.. literalinclude:: ../../_examples/hillstrom_spend.py
    :language: python
    :start-at: import matplotlib.pyplot
    :end-at: means = model.predict

The regression on assignment alone learns two means from 8,522 customers.
They supply baseline predictions for :doc:`doubly robust estimation <policy>`.
They do not determine the order. Compare both rankings on the same
**34,091 other customers**.

Read the curve at the mailing limit
-----------------------------------

Transfer the original **fraction** 10,000 / 64,000 to the holdout.
For illustration, also check 20%. Use :func:`.gain_curve` for spending.
The classic Qini and uplift curves require a binary outcome.

.. literalinclude:: ../../_examples/hillstrom_spend.py
    :language: python
    :start-at: def evaluation
    :end-at: plt.legend()

.. figure:: ../../_static/images/user_guide/hillstrom_gain.svg
    :align: center
    :width: 640px
    :alt: Extra spending per eligible customer against the fraction emailed.
        At 20%, past spending gives $0.222, recency $0.196 and random selection $0.157.

    At 20%, targeting by past spending adds an estimated $0.222
    per eligible customer compared with sending no email. Randomly emailing
    the same fraction adds $0.157. The advantage over random selection is
    therefore about **6.5 cents per eligible customer**.

Only 12 recency scores occur. The first group reaches 13.9%.
Including the next group would reach 25.9%. Between these points,
``np.interp`` gives the expected gain when choosing uniformly within the tie.

.. list-table:: Extra dollars per eligible customer. Differences subtract recency from past spending.
    :header-rows: 1

    * - Emailed
      - 15.625%
      - 20%
    * - Past spend
      - 0.147
      - 0.222
    * - Recency
      - 0.165
      - 0.196
    * - Difference
      - −0.018
      - +0.026
    * - Paired SE
      - 0.079
      - 0.086

At the original limit, recency leads by 1.8 cents per customer with a paired
standard error (SE) of 7.9 cents. At 20%, past spending leads by 2.6 cents.
Neither comparison gives a clear winner.

The :download:`complete Python example
<../../_examples/hillstrom_spend.py>` draws 500 random halves of the
holdout without replacement. In each half it finds both cutoffs again
and subtracts the two gains at each coverage. The standard deviation
of these paired differences estimates the error at that coverage.
This assumes independent customers and keeps the fitted means fixed.

Compare across mailing limits
-----------------------------

.. literalinclude:: ../../_examples/hillstrom_spend.py
    :language: python
    :start-at: for priority in (past, recent)
    :end-at: print("Area difference

The areas above random selection are $0.073 and $0.038. The paired
QINI difference is **+$0.035** with a standard error of **$0.057**.
That error applies to the area difference across all mailing limits.
Use the table above for uncertainty at 20%.

Only 314 customers in the holdout bought anything. Neither the original
budget nor the full ranking gives convincing evidence for switching rules.
The second budget is exploratory. If you choose a cutoff after
seeing the curve, evaluate it on a fresh randomized holdout.

To try the :ref:`Hillstrom uplift model <hillstrom-spend-models>`, select
its five features from ``X.loc[keep]``. Apply ``.iloc[train]`` to these
features, ``spend.loc[keep]`` and ``group.loc[keep]``. Refit with assignment
probability 0.5 for each of the two groups. Apply ``.iloc[test]`` to the
filtered features to predict in test order. The single column of
``effects`` compares the men's email with no email.

The indices in ``test`` refer to all 42,613 rows. To use the 34,091
predictions, create ``scores = np.full(len(y), np.nan)`` and set
``scores[test] = effects[:, 0]``. Use ``scores`` in place of ``past`` and
update the plot label. Good ranking alone does not tell you whether
the predicted dollar amounts are accurate. Check
:ref:`calibration <uplift-calibration-plot>` separately.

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

For cross-validation, :func:`.make_uplift_scorer` also accepts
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

Steve Yadlowsky, Scott Fleming, Nigam Shah, Emma Brunskill and Stefan Wager.
`Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects
<https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`_, Example 3.
Journal of the American Statistical Association, 2025.

`Uplift modeling tutorial: metrics, Part 3 (Russian) <https://habr.com/ru/companies/ru_mts/articles/538934/>`_.
Irina Elisova and Maksim Shevchenko, 2021.
