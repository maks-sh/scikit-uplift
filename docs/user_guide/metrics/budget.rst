.. _multi-treatment-budget:

**************************
Sharing a campaign budget
**************************

.. meta::
    :description:
        Allocate a fixed budget across customers and treatments. Learn when to
        switch actions and how to read a multi-treatment Qini curve on a holdout.

A shop has **£3 for two customers**. Mailing a postcard costs £1 and
making a call costs £3. Should the shop send two cards or make one call?

Each customer can receive at most one offer. The goal is to maximize
**predicted extra sales** compared with contacting nobody. We count
contact costs against the budget and measure sales before deducting them.

.. figure:: ../../_static/images/user_guide/budget_choices.svg
    :align: center
    :width: 680px
    :alt: Two postcards cost £2. The model predicts £4 and £1 in extra sales. A £3 call to customer 1 alone gives a prediction of £8.

    Each row starts with the total cost. The bars show predicted extra
    sales across both customers. A dash means no contact.

What does the next pound buy?
=============================

For customer 1, the model predicts £4 in extra sales per pound spent
on a postcard. A call looks less attractive at £8 ÷ 3, or about £2.67
per pound. For customer 2, only the postcard is expected to help.
Choosing the best ratio for each customer gives us two postcards
and **£5** in predicted extra sales.

Before mailing anything, consider **replacing** the first postcard
with a call. The switch costs £2 more and adds £4 in predicted sales.
That gives us £2 per extra pound, twice the return from mailing the
second postcard. With £3 we can make the call and expect **£8** in
extra sales.

The :doc:`allocation rule </api/metrics/treatment_policy_at_budget>`
ranks changes across customers by the uplift each extra pound buys.
It skips unavailable actions. For equal positive uplift, it prefers the
cheaper action, then the smallest label. No contact is always free and
wins ties at zero uplift.

What if we only have £2?
========================

With a **hard limit**, take the changes in order and stop at the first
one that would exceed the budget. Here we can afford the first postcard
but cannot switch to a call. We spend £1 and expect £4 in extra sales.
The rule can miss a better combination. Two postcards would fit and
bring in £5.

If the limit only needs to hold **on average**, flip a fair coin for
customer 1. Send a postcard for heads and make a call for tails. Leave
customer 2 out. Expected spend is £2 and predicted extra sales are £6.
A single campaign can still cost £3.

For each customer the rule skips an option if a mix of a cheaper and
a more expensive option gives at least as much predicted uplift at the
same expected cost. Ranking the remaining changes gives a randomized
plan that maximizes predicted uplift under the expected spending limit.

When several changes offer the same return per extra pound, they share
the same probability at the cutoff. With a hard limit, ties follow row order.

Reading the multi-treatment Qini curve
======================================

Choose the rule and budget before looking at the outcomes of a randomized
test sample. The :doc:`curve </api/metrics/multi_treatment_qini_curve>`
uses predictions to decide who gets what. It then uses the experiment to
estimate how much the rule helps.

* The horizontal axis shows **total expected spend** across the sample.
  If every email costs one unit, this is the expected number of emails.
* The vertical axis shows **estimated gain per customer** over no contact,
  including everyone who received nothing. Use the same
  :doc:`IPS or DR estimates <policy>` as for a fixed policy.

The :ref:`binary Qini coefficient <qini-auc>` summarizes a ranking.
Here, compare the heights of the :doc:`curves </api/viz/plot_multi_treatment_qini>`
at the same expected spend. In the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`,
a budget of 1,920 emails gives both rules the same estimated increase
of **1.50 percentage points** in the visit rate across **all 19,200 test customers**.

At zero spend, each customer gets the best available free action.
If everyone gets control, the curve starts at zero. Otherwise the
estimated gain can already be positive or negative. Spending stops
when no change improves predicted uplift.

Between points the line represents randomized choices. Estimated gain
can fall even when predicted uplift rises. For a hard budget, evaluate
the actual assignments separately.

References
==========

1️⃣ Sverdrup, Erik & Wu, Han & Athey, Susan & Wager, Stefan. (2025). Qini Curves for Multi-Armed Treatment Rules. Journal of Computational and Graphical Statistics, 34(3), 948–960. `10.1080/10618600.2024.2418820 <https://doi.org/10.1080/10618600.2024.2418820>`_.

The paper uses a budget per customer. Divide the total by the sample
size to use that scale.
