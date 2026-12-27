******************************************
Causal Inference: Basics
******************************************

.. title:: Causal Inference: Conditional Average Treatment Effect (CATE)

.. meta::
    :description:
        The conditional average treatment effect (CATE) is the average effect of a treatment
        for people with the same measured characteristics. See how it relates to uplift.

In the :doc:`coffee promotion <comparison>`, what would the same customer do with and
without a text message? We can observe only one of these two **potential outcomes**.

.. image:: ../../_static/images/user_guide/coffee_cate.svg
   :alt: One customer bought coffee within a week of a text. Whether they would have bought without it is unknown. Within each buyer type, 100 people were randomly selected to receive a text and 100 received none. Purchase rates without and with a text were 79% and 80% for regular buyers (+1 percentage point), and 10% and 20% for occasional buyers (+10 percentage points).
   :align: center

For customer :math:`i`, let :math:`Y_i^1` record whether they would buy coffee if
sent a message and :math:`Y_i^0` whether they would buy it without a message.
The difference is the individual :guilabel:`causal effect`.

.. math::
    \tau_i = Y_i^1 - Y_i^0

The assignment indicator :math:`W_i \in \{0, 1\}` records whether we sent a message
(1 for treatment, 0 for control). It determines which outcome we observe.

.. math::
    Y_i = W_i Y_i^1 + (1 - W_i) Y_i^0

Instead of trying to recover an individual's missing outcome, we estimate the average
effect for customers who share features :math:`X_i=x` measured before assignment,
such as past coffee purchases. This is the **conditional average treatment effect**
(CATE).

.. math::
    \mathrm{CATE}(x) = E[Y_i^1 - Y_i^0 \mid X_i = x]

In a randomized experiment we can compare the purchase rates of treated and control
customers with these features.

.. math::
    \mathrm{CATE}(x) = E[Y_i \mid X_i = x, W_i = 1] - E[Y_i \mid X_i = x, W_i = 0]

This comparison assumes **conditional independence** (also called *unconfoundedness*).
Given :math:`X_i`, assignment must be independent of both potential outcomes.
Random assignment ensures this condition.

.. math::
    (Y_i^0, Y_i^1) \perp \!\!\! \perp W_i \mid X_i

We also need **overlap**. The :guilabel:`propensity score`
:math:`p(x) = P(W_i=1 \mid X_i=x)` is the chance of receiving treatment.
It must lie strictly between zero and one so that customers with these features
can appear in both groups.

References
==========

1️⃣ Gutierrez, P., & Gérardy, J. Y. (2017). Causal Inference and Uplift Modelling: A Review of the Literature. In International Conference on Predictive Applications and APIs (pp. 1-13).
