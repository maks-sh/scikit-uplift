.. _uplift-vs-other-models:

****************************************************
Uplift modeling vs. response and look-alike modeling
****************************************************

.. meta::
    :description:
        Compare three ways to select email recipients. Use Hillstrom visit rates to see
        when response and uplift rank customers in the same order.

For this example, a retailer can send 100 emails. Should it choose people who
resemble past visitors, people likely to visit after an email, or people whose chance of
visiting increases most because of it? Each choice calls for a different score.

**Look-alike. Who resembles past visitors?** Suppose an earlier campaign recorded some
visits but missed others. We can use the known visitors as positive examples. The
remaining customers are unlabeled. Some may have visited too. This is one use of
**positive-unlabeled (PU) learning**. A high similarity score alone tells us little about
what an email would change.

**Response. Who is likely to visit after an email?** Train a classifier on customers
assigned the email. Use their features from before the campaign and a label of 1 for a
visit or 0 for no visit. Someone who would visit anyway can score highly.

**Uplift. Whose chance of visiting increases most?** A :doc:`T-learner
<../models/two_models>` also trains a classifier on customers assigned no email. For the
same customer profile, subtract the predicted chance without the email from the predicted
chance with it.

.. figure:: ../../_static/images/user_guide/ug_targeting_scores.svg
   :name: choosing-a-targeting-model
   :align: center
   :alt: A look-alike model uses examples of past visitors. A response model uses the email group. A T-learner estimates uplift using both the email and no-email groups.

   Which examples does each model need?

Who should get the next 100 messages?
=====================================

In the :ref:`Hillstrom experiment <#hillstrom>`, customers were randomly assigned to one
of two emails or no email. Compare ``Mens E-Mail`` with ``No E-Mail``. Leave out ``Womens
E-Mail`` for this decision. The outcome is at least one website visit within two weeks.
Both groups have visit labels, so we can compare response and uplift directly.

Group customers by months since their last purchase before the campaign (``recency``).
Use only two bands, 1–6 and 7–12 months. Everyone in a band gets the same score for
each model. Response uses the email column. Uplift uses the difference between the
two visit rates in percentage points (pp).

.. list-table:: Hillstrom visit rates by months since last purchase
   :header-rows: 1

   * - Months
     - Email
     - None
     - Uplift
   * - 1–6
     - 20.68%
     - 12.53%
     - 8.15 pp
   * - 7–12
     - 15.09%
     - 8.05%
     - 7.04 pp

**Both rankings put recent buyers first.** Among recent buyers, 2,511 of 12,142 visited
after an email and 1,529 of 12,204 visited without one. Subtracting the second rate
changes the size of the score but leaves the order unchanged.

The estimated uplift differs by 1.11 pp between the two rows. The :doc:`approximate 95%
interval for that difference <cate>` runs from −0.19 to +2.42 pp and includes zero. We
cannot be sure that recent buyers benefit more.

Thousands of recent buyers tie for 100 places. Break ties with the same random draw,
without looking at outcomes, and both rankings select the same people.

**How much does targeting add?** For 100 emails to recent buyers, we estimate 8.15 extra
visitors. For 100 sent at random, weight the two uplift estimates by the group sizes
(24,346 recent buyers out of 42,613). That gives 7.67 extra visitors. The estimated
gain from targeting is 0.48 per 100 emails. These estimates use the full sample. Test
each rule against random selection at the same budget in a new experiment.

**A fictional example where the rankings differ.** Suppose an email raises the visit rate
from 16% to 17% in group A and from 4% to 9% in group B. Response favors A (17% vs. 9%).
Uplift favors B (+5 vs. +1 pp).

When should we use uplift modeling?
===================================

First decide what counts as success. Imagine a different retailer that emails a personal
discount code. Only the recipient can use it. If the goal is **code use**, the
probability without the email is zero for everyone.

.. list-table:: Chance of using the personal code
   :header-rows: 1

   * - Customer
     - Email
     - None
     - Uplift
   * - Alice
     - 20%
     - 0%
     - +20 pp
   * - Bob
     - 5%
     - 0%
     - +5 pp

A response model is enough to rank customers for this goal. Subtracting zero leaves every
score unchanged. More generally, subtracting the same baseline from every score preserves
the order. Even a small baseline can change the order if it varies across customers.

.. image:: ../../_static/images/user_guide/ug_code_purchase.svg
   :align: center
   :alt: A customer buys with a code. Without the email, they might have bought anyway or made no purchase. Only the second case adds a buyer.

If the goal is **additional buyers**, count purchases with or without a code. A customer
might use a code for something they already planned to buy. To estimate how many extra
buyers the email brings in, compare purchases in both arms.

When two rules pick different people, :doc:`test the rules in a new A/B experiment
<../policies/ab_test>`. Randomly split eligible customers between the rules. Email the
same share of each group and compare outcomes for everyone assigned to each rule,
including those who get no email.

Try :doc:`both Hillstrom emails </tutorials/multi-treatment-uplift>` or compare models
for a purchase outcome in the :doc:`RetailHero tutorial
</tutorials/retailhero-uplift-models>`.

References
==========

1️⃣ Radcliffe, N.J. (2007). Using control groups to target on predicted lift: Building and assessing uplift model. Direct Market J Direct Market Assoc Anal Council, 1:14–21, 2007.
