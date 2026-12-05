.. _uplift-vs-other-models:

****************************************************
Uplift modeling vs. response and look-alike modeling
****************************************************

How can a retailer use machine learning for customer targeting? Suppose coffee
is on sale at the same price for everyone, but the retailer can text only 100
customers about the offer. Who should get a message?
A look-alike model asks who resembles past buyers. A response model asks who
is likely to buy after a message. An uplift model asks whose probability of
buying would change the most if the retailer sent a message.

.. image:: ../../_static/images/user_guide/ug_comparison_with_other_models.png
   :alt: Look-alike ranks by similarity to known buyers, response by the probability of buying with treatment, and uplift by the difference in purchase probability with and without treatment.

Suppose the retailer records whether each customer buys the coffee within a
week. Here is how each model uses purchase data to choose an audience.

- :guilabel:`The Look-alike model` starts with customers who have bought this
  coffee before. It ranks other customers by how closely their shopping habits
  resemble those of the known buyers. Someone who regularly buys another coffee
  in the same price range might rank highly. When the training data consist of
  known buyers and an unlabeled pool of customers, positive-unlabeled learning
  is one way to build this model.
- :guilabel:`The Response model` learns from customers who received a message
  in an earlier campaign and whether they bought the coffee within a week.
  A regular buyer may rank highly because they often buy the coffee after a
  reminder, even if they also buy it in weeks when they receive none.
- :guilabel:`The Uplift model` uses data from a trial in which the retailer
  randomly assigns customers to receive a message or to receive none. Purchases
  in both groups help the model estimate how the message changes the chance of
  buying for customers with similar shopping habits. An occasional buyer can
  rank highly if a reminder makes a purchase more likely.

.. list-table:: Illustrative purchase rates for the coffee campaign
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

With these rates, the response model would send the 100 messages to regular
buyers. The retailer expects 80 of them to buy if it sends the message and 79
if it skips the campaign. The uplift model would choose occasional
buyers, where the same 100 messages yield an estimated 10 additional buyers.

When should we use uplift modeling?
===================================

The choice depends on the outcome the retailer wants to change. Suppose the
message includes a personal code that customers can only obtain through that
SMS. The chance of redeeming the code without the message is zero, so ranking
customers by their probability of redemption also ranks them by the expected
increase in redemptions.

If the goal is additional coffee purchases, customers can buy the coffee with
or without the message. As the table shows, a group with a lower response rate
can still account for more additional buyers. The next chapter introduces the
:doc:`conditional average treatment effect (CATE) <cate>`, which formalizes
this comparison for customers with a given set of characteristics.

References
==========

1️⃣ Radcliffe, N.J. (2007). Using control groups to target on predicted lift: Building and assessing uplift model. Direct Market J Direct Market Assoc Anal Council, 1:14–21, 2007.
