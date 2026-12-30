.. _types-of-customers:

********************
Four customer types
********************

.. meta::
    :description:
        Compare four customer types in uplift modeling. See how persuadables, sure things, lost causes and sleeping dogs would respond with and without a message.

A customer bought a product after a message. Did the message make the difference? They
might have bought it anyway.

Fix one message, one alternative (no message) and one outcome (buying the product within
a week). Each of the two :doc:`potential outcomes <cate>` is either 1 for a purchase or 0
for no purchase. That gives four possible pairs. A different offer or time window could
change someone's type.

Write **Y(0)** for the outcome without a message and **Y(1)** for the outcome with it.
The individual effect is **Y(1) − Y(0)**.

.. list-table::
   :header-rows: 1

   * - Type
     - Y(0)
     - Y(1)
     - Effect
   * - Persuadables
     - 0
     - 1
     - +1
   * - Sure Things
     - 1
     - 1
     - 0
   * - Lost Causes
     - 0
     - 0
     - 0
   * - Sleeping Dogs
     - 1
     - 0
     - −1

Persuadables buy only with the message. Sleeping Dogs (also called *Do-Not-Disturbs*) buy
only without it. For the other two types, sending the message makes no difference.

What can an experiment tell us?
================================

Imagine two possible groups of 100 customers. In both groups, 20 people would buy without
the message and 26 would buy with it.

* **Group A** has 18 Sure Things, 8 Persuadables, 2 Sleeping Dogs and 72 Lost Causes. The
  net gain is **8 − 2 = 6** buyers.
* **Group B** has 20 Sure Things, 6 Persuadables, no Sleeping Dogs and 74 Lost Causes.
  The net gain is **6 − 0 = 6** buyers.

Both groups have **+6 percentage points** of uplift. Even a perfectly randomized trial
reveals only one outcome per customer. Randomization lets us estimate both purchase
rates, but without extra assumptions we cannot recover the four proportions or identify
each person's type.

A customer who buys after a message could be a Sure Thing or a Persuadable. A high
conditional average treatment effect (CATE) suggests a larger **net gain** among similar
customers. It cannot tell us which of these two types the buyer belongs to.

When you :doc:`collect training data <data_collection>`, record the assignment and the
observed outcome for every customer. Leave the missing outcome unknown.

References
==========

1️⃣ Kane, K., V. S. Y. Lo, and J. Zheng. Mining for the Truly Responsive Customers and Prospects Using True-Lift Modeling: Comparison of New and Existing Methods. Journal of Marketing Analytics 2 (4): 218–238. 2014.

2️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). Profit Driven Business Analytics: A Practitioner's Guide to Transforming Big Data into Added Value.

3️⃣ Holland, P. W. (1986). Statistics and Causal Inference. Journal of the American Statistical Association, 81(396), 945–960. doi:10.1080/01621459.1986.10478354.
