.. _causal-inference-basics:

**************************
ATE, CATE and ITE
**************************

.. meta::
    :description:
        Use Hillstrom's email experiment to compare the effect on one person, a group of
        similar customers and the target population.

Would one customer have visited without the email? Which customers should get the next
100 emails? How many extra visitors could we expect across the whole audience? Each
question calls for a different treatment effect.

We use the same :ref:`Hillstrom experiment <#hillstrom>` as the :doc:`introduction
<index>`. Compare the men's merchandise email (21,307 customers) with no email (21,306).
Exclude the other email. The outcome is at least one website visit in the following two
weeks.

One customer
============

A customer got the email and visited the website. Would they have visited without it?
That missing outcome is the **counterfactual**.

Let :math:`Y(1)` and :math:`Y(0)` be the two **potential outcomes** with and without the
email. Each is 1 for a visit and 0 otherwise. Their difference, :math:`Y(1)-Y(0)`, is the
**individual treatment effect (ITE)**. For this visitor, it could be 1 if the email
caused the visit or 0 if they would have visited anyway.

A group of similar customers
============================

Use the months since the last purchase, measured **before** assignment. Compare email and
control visit rates separately for customers who last bought 1–6 months ago and those who
last bought 7–12 months ago.

.. image:: ../../_static/images/user_guide/ug_cate.svg
   :alt: One visitor's outcome without the email is unknown. Visit rates without and with email were 12.53% and 20.68% for customers who last bought 1–6 months ago and 8.05% and 15.09% for those who last bought 7–12 months ago. Estimated gains are 8.15 and 7.04 percentage points.
   :align: center

The **conditional average treatment effect (CATE)** is the average effect among customers
with features :math:`X=x`. Here :math:`X` records which of the two groups a customer
belongs to. The symbol :math:`E` means an average.

.. math::
    \mathrm{CATE}(x) = E[Y(1)-Y(0) \mid X=x]

For recent buyers, 2,511 of 12,142 visited after the email and 1,529 of 12,204 visited
without it. The difference is **+8.15 percentage points**. The :doc:`T-learner
<../models/two_models>` in the introduction assigns the same estimate to every customer
in this group. It cannot reveal any customer's ITE.

For the other group the estimate is **+7.04 percentage points**. Would 100 emails really
bring in more extra visitors among recent buyers? The estimated difference is **+1.11
percentage points**. An approximate 95% confidence interval runs from **−0.19 to +2.42**.
It includes zero, so the data do not clearly favor either group.

To calculate this interval, treat the four sample rates as independent. For each rate
:math:`r` on a 0–1 scale and group size :math:`n`, compute :math:`r(1-r)/n`. Add the four
values and take the square root. The interval extends 1.96 of these standard errors on
either side of the difference. Use unrounded rates throughout.

The target population
=====================

The **average treatment effect (ATE)** is the average effect across everyone in the population you want to reach.

.. math::
    \mathrm{ATE} = E[Y(1)-Y(0)]

For customers like those in the trial, the overall difference in visit rates estimates
the ATE. Subtract 2,262 / 21,306 from 3,894 / 21,307 to get **+7.66 percentage points**.

What if half of a new audience last bought 1–6 months ago and half last bought 7–12
months ago? If the group effects carry over, weight the two estimates equally. Using the
unrounded rates gives **+7.59 percentage points**. These weights reflect the mix of
customers in the new audience. The experiment's assignment probabilities play a different
role.

.. _when-can-we-compare-purchase-rates:

When can we compare visit rates?
=================================

Let :math:`W` be the assignment (1 for the chosen email, 0 for no email) and :math:`Y`
the observed outcome. To interpret a difference in rates as a causal effect, check these
assumptions.

**Consistency and no interference.** Define the email and the visit window precisely.
Each observed outcome must match the potential outcome for the assigned action. One
customer's email must not change another customer's visit.

.. math::
    Y = W Y(1) + (1-W) Y(0)

**Exchangeability.** Within each group defined by :math:`X`, assignment must be
independent of both potential outcomes. Random assignment provides this condition. If
staff choose customers based on unrecorded signs of interest, the comparison may be
biased.

.. math::
    (Y(0), Y(1)) \perp\!\!\!\perp W \mid X

**Overlap.** For each group we want to score, both assignments must be possible. The
**propensity score** :math:`p(x)=P(W=1 \mid X=x)` is the chance of assignment to
treatment. It must be strictly between 0 and 1. Each of the three original arms had a
one-third chance. Among the two arms we kept, the chance of assignment to the chosen
email is one half, whatever the mix of recent and less recent buyers.

Under these conditions we can express the CATE using observed outcomes.

.. math::
    \begin{aligned}
    &\mathrm{CATE}(x) \\
    &\quad = E[Y \mid X=x,W=1] \\
    &\quad - E[Y \mid X=x,W=0]
    \end{aligned}

Even then, the same average can hide very different :doc:`customer types <clients>`.

References
==========

1️⃣ Gutierrez, P., & Gérardy, J. Y. (2017). Causal Inference and Uplift Modelling: A Review of the Literature. In International Conference on Predictive Applications and APIs (pp. 1-13).

2️⃣ Hernán, M. A., & Robins, J. M. (2020). Causal Inference: What If. Chapman & Hall/CRC, chapters 1–3.
