.. _uplift-vs-other-models:

****************************************************
Uplift modeling vs. response and look-alike modeling
****************************************************

A store puts coffee on sale. Everyone gets the same price, but the store can
text only 100 customers. Who should get a message? Here are three ways to use
machine learning for customer targeting.

.. image:: ../../_static/images/user_guide/ug_comparison_with_other_models.png
   :alt: Look-alike scores customers by similarity to past buyers. Response estimates the chance of buying after a text. Uplift estimates how much the text changes that chance.

The store tracks who buys the coffee within a week.

- :guilabel:`The Look-alike model` finds customers who shop like past buyers.
  For example, someone who buys a different coffee at a similar price might
  get a high score. If the store has a list of known buyers and the other
  customers are unlabeled, it can use positive-unlabeled learning.
- :guilabel:`The Response model` predicts who is likely to buy after a text.
  It learns from an earlier campaign where the store knows who got a text
  and who bought the coffee. A regular buyer may score highly even if they
  would buy the coffee anyway.
- :guilabel:`The Uplift model` estimates how much a text changes the chance of
  buying. In a trial, the store splits customers into two groups at random.
  It texts one group and tracks purchases in both. An occasional buyer can
  score highly if a reminder makes them much more likely to buy.

.. list-table:: Example purchase rates for the coffee campaign
   :header-rows: 1

   * - Customers
     - With SMS
     - Without SMS
     - Extra buyers per 100 messages
   * - Regular buyers
     - 80%
     - 79%
     - 1
   * - Occasional buyers
     - 20%
     - 10%
     - 10

The response model picks regular buyers. Out of 100, about 80 would buy after
a text, and 79 would buy without one. That's one extra buyer. The uplift model
picks occasional buyers. Sending them the same 100 texts would bring the store
about 10 extra buyers.

When should we use uplift modeling?
===================================

Suppose the store sends a personal code that customers can get only by text.
If the goal is to get people to use the code, response and uplift give the
same ranking. Without a text, nobody can use it.

If the goal is to sell more coffee, people can buy it without a text.
Uplift helps the store find the customers whose chance of buying would
increase the most. The next chapter explains how to measure this change for
a group of similar customers using the
:doc:`conditional average treatment effect (CATE) <cate>`.

References
==========

1️⃣ Radcliffe, N.J. (2007). Using control groups to target on predicted lift: Building and assessing uplift model. Direct Market J Direct Market Assoc Anal Council, 1:14–21, 2007.
