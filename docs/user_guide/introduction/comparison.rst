.. _uplift-vs-other-models:

****************************************************
Uplift modeling vs. response and look-alike modeling
****************************************************

Marketing teams use machine learning for customer targeting in SMS, push
notification, and chatbot campaigns. Suppose a store puts coffee on sale.
Everyone gets the same price, but the store can text only 100 customers.
Who should get a message?

.. image:: ../../_static/images/user_guide/ug_comparison_with_other_models.png
   :alt: Look-alike scores customers by similarity to past buyers. Response estimates the chance of buying after a text. Uplift estimates how much the text changes that chance.

The *target action* is buying the coffee within a week. The three models use
different data to choose an audience.

- :guilabel:`The Look-alike model` can use **positive-unlabeled (PU) learning**
  to find customers who resemble past buyers. The store starts with known
  coffee buyers (positive examples) and a sample of customers whose buyer
  status is unknown (unlabeled examples). Someone who usually buys a similar
  brand might score highly. For an app campaign, start with customers who
  have installed the app. Then take a random sample of the remaining customers
  who have no recorded installation. A simple classifier can treat this sample
  as negative examples during training, even if some installs went unrecorded.
- :guilabel:`The Response model` estimates a customer's **propensity to buy**
  after receiving a message. Sending the text is the *treatment*, the action
  the store is testing. The store trains the model on people who received a
  text in an earlier campaign. Those who bought the coffee within a week are
  positive examples. Those who did not are negative examples. A regular buyer
  may score highly even if they would buy the coffee anyway.
- :guilabel:`The Uplift model` estimates the **incremental effect** of sending
  the message. In a trial, the store splits customers into two groups at random.
  The treatment group gets the text and the control group gets no text.
  For customers with similar shopping habits, uplift is the chance of buying
  with the text minus the chance of buying without it. An occasional buyer
  can score highly if a reminder makes them much more likely to buy.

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
increase the most. The next chapter introduces the
:doc:`conditional average treatment effect (CATE) <cate>` for customers with
similar characteristics. It also defines the *propensity score*, the probability
that a customer is assigned to receive the message.

References
==========

1️⃣ Radcliffe, N.J. (2007). Using control groups to target on predicted lift: Building and assessing uplift model. Direct Market J Direct Market Assoc Anal Council, 1:14–21, 2007.
