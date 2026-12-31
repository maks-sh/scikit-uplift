.. _treatment-policy-validation:

*******************************
Validating a treatment policy
*******************************

.. meta::
    :description:
        Compare email policies by cross-validation, estimate uncertainty on a
        separate test sample and check predicted uplift for each treatment.

A shop tries several models to decide who gets email A, email B or no
email. Reporting the highest gain on the same customers used to choose
the model can overstate its benefit. Set aside a **final test sample**
from the randomized experiment before comparing models.

Which rule should we use?
=========================

Split the remaining customers into folds. Each split needs all treatment
groups and control in both training and validation. Keep the same unique
customer IDs on features, assignments and outcomes.

For each split, fit a fresh copy of the whole pipeline, including
preprocessing, on the training folds alone. Choose actions for the
validation customers before looking at their outcomes. Then use the
:doc:`policy scorer </api/metrics/make_policy_scorer>` to estimate the
visit rate under the rule (**value**) or its change compared with no
email (**gain**). Both use :doc:`inverse propensity scoring <policy>` (IPS).

The scorer does not apply a campaign budget. In representative validation
folds, keep the budget per customer fixed. With £100 for 1,000 customers,
give each policy £20 in a fold of 200 and evaluate its choices separately.

Each customer should receive one **out-of-fold** decision per model,
from the split where that customer was held out. To give everyone equal
weight, average fold gains in proportion to the number of validation
customers in each fold. Refit the chosen model on all the folds, then
freeze the rule before the final test.

How do we keep customer IDs aligned?
------------------------------------

Consider one split with email (1) and no email (0), each assigned with
probability 0.5. We have two tables in different orders. The training weights
start with customer 14, but the training features start with 11. Use ``.loc``
to select the weights, outcomes and assignments in the order of the feature rows.

Here :doc:`TLearner </api/models/TLearner>` fits a weighted mean visit rate
in each group. The weights affect training only. The scorer uses the known
assignment probabilities to evaluate the rule on a separate validation fold.

.. code-block:: python

    import pandas as pd
    from sklearn.dummy import DummyRegressor
    from sklift.metrics import make_policy_scorer
    from sklift.models import TLearner

    X = pd.DataFrame({"visits_last_month": [1] * 8}, index=range(11, 19))
    email = pd.Series([0, 1] * 4, index=X.index)
    visit = pd.Series([0, 1, 1, 0, 0, 1, 0, 0], index=X.index)
    weights = pd.Series({14: 1, 13: 1, 12: 2, 11: 2})

    train = X.loc[[11, 12, 13, 14]]
    valid = X.loc[[18, 15, 16, 17]]
    model = TLearner(DummyRegressor(), control=0)
    model.fit(
        train, visit.loc[train.index], email.loc[train.index],
        sample_weight=weights.loc[train.index],
    )

    gain = make_policy_scorer("gain", email, propensity={0: 0.5, 1: 0.5})
    print(gain(model, valid, visit.loc[valid.index]))  # 0.5

The weighted visit rates are 2/3 with email and 1/3 without it, so the rule
recommends email to everyone. In validation, only customer 16 visited and
received an email. Neither control customer visited. The IPS gain is
:math:`(1 / 0.5 - 0) / 4 = 0.5`. Four customers illustrate the calculation
but give little evidence about the value of a campaign.

Keep unique, nonmissing IDs when splitting the data. The scorer looks up
assignments by the index of the validation outcome Series. In scikit-uplift
0.9, passing ``visit.loc[15:18]`` here raises ``ValueError`` because ``valid``
starts with customer 18. Passing the original ``weights`` directly to ``fit``
also raises ``ValueError``. Passing ``weights.to_numpy()`` hides the mismatch.
It assigns weights by position and reverses the predicted uplift in this
example from +1/3 to −1/3.

How precise is the gain?
========================

For a fixed rule, :doc:`bootstrap intervals </api/metrics/evaluate_policy>`
capture variation across test samples. Draw independent customer rows
with replacement, keeping the sample size fixed. Each row carries its
assignment, outcome, assignment probabilities, recommendation and any
predictions.

Use the same draw for the policy and control. Subtract their values
**within each draw** to get the gain. For 95% intervals, take the 2.5th
and 97.5th percentiles of the repeated estimates for each of the three
quantities. A gain interval spanning zero is compatible with both a loss
and a benefit.

If no experimental assignments match a rule, its value interval is
undefined. If the rules differ, the gain interval needs matches for
both rules among customers where they disagree. Few matches can make
an interval unreliable. Resampling cannot supply missing evidence.

Use these intervals on an independent test sample. They exclude variation
from training and tuning. In cross-validation, one customer's outcome can
influence another's prediction. A :doc:`shared budget <budget>` can also
link decisions across customers. Resampling fixed rows misses these links.

.. _choose-email-cutoff:

When should we choose the cutoff?
----------------------------------

Suppose email has **no effect** on any customer. If we try eight rules
and report the largest test gain, the winner tends to be the rule that
got lucky. Even its whole 95% interval can sit above zero. That is a
**false positive**.

.. figure:: ../../_static/images/user_guide/ug_policy_selection.svg
    :align: center
    :width: 520px
    :alt: A positive interval occurred in 22 of 1,024 runs with separate
        validation and in 106 of 1,024 when the test set chose the rule.

    In one synthetic experiment with zero effect, we picked the best of
    eight rules by estimated gain. Choosing on validation gave **2.15%**
    false positives. Choosing on the test set and reporting the winner
    there gave **10.35%**. These rates depend on the simulation design.

Each test had 6,000 customers. Random email probabilities varied by
customer and averaged 5.5%. We used the true probabilities and mean
outcomes in the doubly robust estimate. The search alone could still mislead us.

These simulations used a two-sided 95% normal interval. Its nominal 5%
error splits between the two tails, leaving **2.5%** for a false claim
of benefit. A one-sided 5% test puts all **5%** on that side. Choose
the test in advance. The example below uses a bootstrap interval instead.

.. _tune-r-spline:

How do we tune an R-learner and test one rule?
----------------------------------------------

Now let the email help some customers and hurt others. We measure the
change in seven-day profit from the previous week, in dollars, including
email costs. The generator's ``effect`` is already net of email costs.
Do not subtract them again. In the experiment, each
customer has a 20% chance of email and an 80% chance
of no email. The following code generates three independent
samples of 6,000 customers each. All five features are measured before
assignment. Run the blocks in order.

.. literalinclude:: ../../_examples/choose_email_rule.py
    :language: python
    :end-at: return X, w, y

**1. Train.** A spline lets the effect curve bend. Ridge shrinks the spline
coefficients to limit overfitting. Choose its penalty ``alpha`` using
four folds of the training sample. In each split, fit the spline and the
:doc:`R-learner </api/models/RLearner>` on the training folds. Its three
internal folds estimate the outcome residuals.

.. literalinclude:: ../../_examples/choose_email_rule.py
    :language: python
    :start-at: def fit_rule
    :end-at: arms =

On each held-out fold, ``m`` predicts profit change from features alone.
The model predicts the email effect ``tau`` for the same customers.
**R-loss** measures how well ``tau`` explains the remaining variation.
We sum squared errors over the same rows for every penalty and refit
the winner. The two extra regressions in ``arms`` predict outcomes under
each action for :doc:`policy evaluation <policy>`.

**2. Validate.** Send email when the predicted effect exceeds the cutoff.
Compare three cutoffs on validation customers only. For a target email
rate of 20%, we could instead freeze the 80th percentile of validation
scores. The test rate may differ. A strict :doc:`budget <budget>` needs
a rule that accounts for the whole batch.

The ``evaluate`` function calls :doc:`evaluate_policy </api/metrics/evaluate_policy>`
with the known allocation and both outcome predictions.

.. literalinclude:: ../../_examples/choose_email_rule.py
    :language: python
    :start-at: def evaluate
    :end-at: cutoff = max

**3. Test once.** Keep the model and cutoff fixed. Estimate the gain
on the third sample.

.. literalinclude:: ../../_examples/choose_email_rule.py
    :language: python
    :start-at: test = customers

Here ``alpha=10`` and the cutoff is **$0.05**. The experiment assigned
email with probability **20%**. The fitted rule would email **41%**
of the test customers (2,460 of 6,000). The estimated gain over
sending no email is **$0.10 per eligible customer**, including those we
would skip. The 95% bootstrap interval runs from $0.06 to $0.14. If we
use this result to change the rule, we need a fresh test sample.

See :doc:`the email policy tutorial </tutorials/compare-targeting-policies>`
for a comparison of two rules on the same customers.

Do the predicted effects match the experiment?
==============================================

A model can pick the right email and still overstate its effect. To check
the size of the predictions, the :doc:`calibration table </api/metrics/policy_calibration_table>`
ranks **all test customers** separately for each email, highest predicted
uplift first. It aims for equal-sized bands, moving each cut to the
nearest gap between distinct scores. Tied scores stay together.

Suppose the model predicts an average increase of **6 percentage points**
in the visit rate for email A in a band of 100 customers. Each customer
had a 25% chance of receiving A, a 25% chance of receiving B and a 50%
chance of receiving no email.

* Of the 20 customers who received A, six visited. IPS counts 6 × 4 = 24
  weighted visits.
* Of the 50 who received no email, ten visited. IPS counts 10 × 2 = 20.
* The 30 who received B contribute zero to this comparison but still
  count in the denominator.

The estimated increase is (24 − 20) / 100 = 0.04, or **4 percentage
points**. One band can differ from the prediction by chance. Look for
a pattern across bands. These averages cannot tell us how any one
customer would have responded to a different email.

On the :doc:`calibration plot </api/viz/plot_policy_calibration>`, this band
appears at **(0.06, 0.04)**. It lies below the diagonal because the
prediction exceeds the IPS estimate by 2 percentage points. Compare each
email with the diagonal. The highest band for email B can contain different
customers from the highest band for A.

Both the email and control must have had a positive assignment probability
for every customer. Even then, a small band may have no matches on one
side. The table marks the estimate as undefined (NaN). A customer who
received the email and never visited still counts as a match.

The plot skips bands with undefined estimates and warns you. Check the
assignment counts for the full test sample. If it includes both customers
who received the email and customers who received no email, try fewer
bands. If either group is missing, you need a test sample with both groups.
See the :ref:`worked example <uplift-calibration-plot>` for a simulated campaign.

The :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` walks
through these checks for a real email campaign.

References
==========

1️⃣ Dudík, Langford & Li (2011). `Doubly Robust Policy Evaluation and Learning <https://arxiv.org/abs/1103.4601>`__.

2️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__.
