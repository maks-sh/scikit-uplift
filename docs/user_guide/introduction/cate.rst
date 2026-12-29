.. _causal-inference-basics:

**************************
ATE, CATE and ITE
**************************

.. title:: Causal Inference: Conditional Average Treatment Effect (CATE)

.. meta::
    :description:
        Compare the average treatment effect in a population and a subgroup. Learn why a
        randomized trial cannot reveal an individual's missing outcome.

Should a store send a text to everyone, to occasional buyers, or to one particular
customer? These questions ask about different effects. We will use the illustrative
:doc:`text message experiment <comparison>`. The outcome is a purchase within a week, and
the price is the same for everyone.

One customer
============

A customer got a text and bought the product. Would they have bought it without the text?
That missing outcome is the **counterfactual**.

Let :math:`Y(1)` and :math:`Y(0)` be the two **potential outcomes** with and without a
text. Each is 1 for a purchase and 0 otherwise. Their difference, :math:`Y(1)-Y(0)`, is
the **individual treatment effect (ITE)**. For this buyer, it could be 1 if the text
caused the purchase, or 0 if they would have bought anyway.

A group of similar customers
============================

Group customers by shopping history recorded **before** the experiment. Among regular
buyers, the store randomly chose 100 to get a text and 100 to get none. It did the same
for occasional buyers.

.. image:: ../../_static/images/user_guide/ug_cate.svg
   :alt: One buyer's outcome without a text is unknown. In the trial, purchase rates without and with a text were 79% and 80% for regular buyers, and 10% and 20% for occasional buyers. Estimated gains are 1 and 10 percentage points.
   :align: center

The **conditional average treatment effect (CATE)** is the average effect among customers
with features :math:`X=x`. Here :math:`X` records buying frequency. The symbol :math:`E`
means an average.

.. math::
    \mathrm{CATE}(x) = E[Y(1)-Y(0) \mid X=x]

Subtracting the control rate from the treatment rate gives estimates of **+1 percentage
point** for regular buyers and **+10 percentage points** for occasional buyers. The
second estimate suggests where to spend a limited budget. Both estimates are subject to
sampling error.

When an :doc:`uplift model <../models/index>` returns 0.10 for one row, read it as an
estimated average increase of 10 percentage points for customers with those features. It
does not reveal that customer's ITE.

The target population
=====================

The **average treatment effect (ATE)** is the average effect across everyone in the
population you want to reach.

.. math::
    \mathrm{ATE} = E[Y(1)-Y(0)]

Suppose half of the target population are regular buyers and half are occasional buyers.
If the group effects carry over, the estimated ATE is **0.5 × 1 + 0.5 × 10 = 5.5
percentage points**.

These weights describe **who is in the population**. They are separate from the chance of
getting a text. If only 20% of the target population are occasional buyers, the estimate
falls to **2.8 percentage points** even if the experiment still assigns half of each
group to treatment.

When can we compare purchase rates?
====================================

Let :math:`W` be the assignment (1 for a text, 0 for no text) and :math:`Y` the observed
outcome. To interpret a difference in rates as a causal effect, check these assumptions.

**Consistency and no interference.** Define the message and the purchase window
precisely. Each observed outcome must match the potential outcome for the assigned
action. One customer's message must not change another customer's purchase.

**Exchangeability.** Within each group defined by :math:`X`, assignment must be
independent of both potential outcomes. Random assignment within the group provides this
condition. If staff choose customers based on unrecorded signs of interest, the
comparison may be biased.

**Overlap.** For each group we want to score, both assignments must be possible. The
**propensity score** :math:`p(x)=P(W=1 \mid X=x)` is the chance of assignment to
treatment. It must be strictly between 0 and 1. Here it is 0.5 in each group.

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
