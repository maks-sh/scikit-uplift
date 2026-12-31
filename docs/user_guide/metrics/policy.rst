.. _treatment-policy:

*********************************
Choosing and evaluating a policy
*********************************

.. meta::
    :description:
        Choose an email or no contact using uplift. Estimate policy value and gain
        on a randomized holdout with inverse propensity scoring and doubly robust estimation.

Which email should a customer receive? Would they visit the website anyway?
A **policy** is a rule that chooses one action for each customer using
information available before the campaign. Sending everyone the same email
is a policy too.

From predictions to a decision
==============================

Consider two customers in the :ref:`Hillstrom email experiment <#hillstrom>`.
The :doc:`T-learner </user_guide/models/two_models>` predicts a visit
probability under each email (A or B) and under no email (C).
A is the men's email and B is the women's email. The distance from C
to each prediction shows how much the email is expected to change that
customer's chance of visiting.

.. figure:: ../../_static/images/user_guide/policy_choice.svg
    :align: center
    :width: 680px
    :alt: Customer 33042 has predicted visit rates of 4.7% without email, 11.0% with A and 7.3% with B. For customer 30038 the rates are 29.8%, 33.7% and 22.7%.

    Predicted visit rates for two test rows. The dotted line marks the
    no-email prediction for each customer. Moving left means negative uplift.

With email A, customer 30038 is more likely to visit. But customer 33042
stands to gain more from A, **6.3 percentage points** compared with **3.9**.
For a single customer the two emails share the same baseline, so the email
with the higher predicted response also has the higher uplift.

To maximize expected visits, choose the available email with the largest
positive uplift. If A is unavailable, that leaves B for customer 33042
and **no email** for customer 30038. Keep control whenever no available
email improves on it.

What would happen if we followed the rule?
==========================================

**Policy value** is the mean outcome we expect if everyone follows the rule.
For a visit indicator, it is the fraction of customers who would visit.
**Policy gain** subtracts the value of the reference rule, which is often
always choosing control. Multiply the difference by 100 to report it in
percentage points.

Set aside a randomized test sample before training. Choose the rule and
fit any outcome model without using test outcomes. Picking the best email
on the test sample and then reporting its performance would favor whichever
email happened to do well there.

For each test customer, compare the chosen action with the one assigned
in the experiment. A **match** means the actions agree, even if the customer
never visited. The assignment probability, or **propensity**, comes from
the experiment design. In `Hillstrom's experiment <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`_,
each action had probability one third. The realized group sizes can differ.

Two ways to estimate value
==========================

**Inverse propensity scoring (IPS)** gives each match a weight of one
divided by its assignment probability. A visit on a match counts three
times in Hillstrom. A non-visit or a mismatch contributes zero.
Divide by the size of the **whole test sample**, including mismatches.

.. math::

    \widehat V_{\rm IPS} = \frac{1}{n} \sum_{i=1}^n \frac{M_i Y_i}{p_i}.

Here :math:`M_i` is 1 for a match and 0 otherwise, :math:`Y_i` is the
observed outcome and :math:`p_i` is the probability of the assigned action.
Dividing by the sum of matching weights instead gives a different,
self-normalized estimate.

**Doubly robust estimation (DR)** starts with the predicted outcome
:math:`q_i` under the chosen action for every customer. On matches we can
also measure the prediction error. Weight that error just as in IPS and
add it to the prediction.

.. math::

    \widehat V_{\rm DR} = \frac{1}{n} \sum_{i=1}^n
        \left(q_i + \frac{M_i (Y_i - q_i)}{p_i}\right).

A matched non-visitor now corrects an overly optimistic prediction downwards.
For either estimator, repeat the calculation for no email on the same rows
and subtract its value to get the gain.

Can we trust the comparison?
============================

Both the chosen action and control must have a positive chance of assignment
for every customer. If the experiment never allowed one of them for that
customer, the comparison lacks **overlap**. An unavailable email that the
policy never selects for that customer can have probability zero.

Even with overlap, a small test sample may have few matches. Check both
match counts, especially where the rule differs from control. With no
matches, IPS gives zero and DR uses predictions alone. Neither tells us
that nobody would visit. Very small assignment probabilities can give
a few observations enough weight to push an estimate outside the usual
range of a visit rate.

Comparing two targeting rules
=============================

When the current campaign already personalizes who gets contacted, use
``reference_policy`` in :func:`~sklift.metrics.evaluate_policy` to compare a
candidate with that rule. Supply the two action lists on the same randomized
holdout rows. Freeze both rules before examining the outcomes. The reported
gain is the candidate's mean outcome minus the reference's mean outcome over
the whole holdout. Customers who receive the same recommendation from both
rules contribute zero to that difference.

With bootstrapping, both rules use the same resampled customers. Check
``n_disagreements`` alongside the assignment match counts. The gain interval
is undefined if either rule has no assignment matches where they disagree.
Use ``control`` for a single reference action such as no email.

See the :doc:`worked comparison </tutorials/compare-targeting-policies>`
for a small example with independently calculated outcomes.

The Hillstrom experiment
========================

:doc:`Would choosing a different email for each customer bring in more visitors? </tutorials/multi-treatment-uplift>`
Compare the rule with no email and with the best fixed email chosen on
the training sample. See :func:`.recommend_treatment` and :func:`.evaluate_policy`
for the inputs and results.

References
==========

1️⃣ Miroslav Dudík, John Langford and Lihong Li (2011).
`Doubly Robust Policy Evaluation and Learning <https://arxiv.org/abs/1103.4601>`_.

2️⃣ Athey & Wager (2021). `Policy Learning with Observational Data <https://doi.org/10.3982/ECTA15732>`__.
