.. _uplift-vs-other-models:

****************************************************
Uplift modeling vs. response and look-alike modeling
****************************************************

.. meta::
    :description:
        Who should get the next 100 text messages? Compare uplift, response and look-alike
        models in a coffee promotion where customers can buy with or without a message.

Marketing teams use machine learning for customer targeting in SMS, push
notification, and chatbot campaigns. Uplift modeling estimates how much a
message changes a customer's chance of buying. Suppose a store offers everyone
the same discount on coffee. It can send a text message to only 100 customers.
Who should get a message?

Each of the three models below offers a different way to choose those 100 customers.

- :guilabel:`The Look-alike model` asks *“Who is similar to past buyers?”*
  It can use **positive-unlabeled (PU) learning** to answer this question.
  The store starts with customers who have a recorded coffee purchase
  (*positive* examples). It also takes a
  sample of customers with no recorded purchase. These customers are *unlabeled*
  because the store does not know whether they bought the coffee. Someone who
  usually buys a similar brand might get a high score.

  For an app campaign, start with customers who installed the app. Then take
  a random sample of customers with no recorded installation. A simple classifier
  can use those customers as negative examples during training, even if some
  installations are missing from the records.
- :guilabel:`The Response model` asks *“Who is likely to buy after a text?”*
  It estimates each customer's **propensity to buy** after receiving the message.
  Sending the text is the *treatment*, the action the store is testing.
  To train the model, the store
  uses data from customers who got a text in an earlier campaign.
  Those who bought the coffee within a week are positive examples.
  Those who did not buy it are negative examples. A regular buyer may get
  a high score even if they would buy the coffee anyway.
- :guilabel:`The Uplift model` asks *“Whose chance of buying increases most
  because of the text?”* It estimates how much the message itself changes the
  chance of a purchase (the **incremental effect**). In a trial, the store
  splits customers into two groups at random.
  The treatment group gets the text and the control group gets no text.
  For customers with similar shopping habits, uplift is the chance of buying
  with the text minus the chance of buying without it. An occasional buyer
  can get a high score if a reminder makes them much more likely to buy.

For all three models, the *target action* is buying the coffee within a week.
Each model uses different information to choose who gets a message.

.. figure:: ../../_static/images/user_guide/targeting_models_annotated.png
   :name: choosing-a-targeting-model
   :width: 700px
   :alt: The look-alike model uses similarity to past buyers. The response model estimates the chance of buying after a message. These models share the label “Rare outcome without treatment”. The uplift model compares the chances of buying with and without a message. Its label reads “Common outcome without treatment”.

   How often do customers buy without a message?

   **When few people buy without a message**, a look-alike model can use
   the first buyers to find similar shoppers. A response model can use results from
   an earlier campaign to find shoppers most likely to buy after a message.
   Even when purchases are rare, an uplift model can help the store find customers
   whose chance of buying increases most because of the message.

   **When many people already buy without a message**, the store may see
   many purchases after a text but few extra sales. An uplift model helps
   the store find the groups where a message brings in the most extra buyers.

Who should get the next 100 messages?
=====================================

Suppose the store tested the same offer in an earlier campaign. It chose 200
people who often bought coffee (regular buyers) and 200 who bought it less
often (occasional buyers). In each group, the store chose 100 people at random
to receive a text. The other 100 got no text. Everyone could buy the coffee at
the same sale price.

.. image:: ../../_static/images/user_guide/coffee_sms_trial.webp
   :alt: In each group of 200 buyers, the store randomly selects 100 to receive a text. The other 100 get no text.
   :align: center
   :width: 600px

The numbers in the table are an example. Each percentage shows how many
of the 100 customers in that group bought the coffee within a week.
For example, 79% means that 79 of the 100 regular buyers who got no text
bought the coffee anyway.

.. list-table:: Share of customers who bought the coffee within a week
   :header-rows: 1

   * - Customers
     - Bought after a text
     - Bought without a text
     - Extra buyers per 100 messages
   * - Regular buyers
     - 80%
     - 79%
     - 1
   * - Occasional buyers
     - 20%
     - 10%
     - 10

Why might the numbers look like this? Regular buyers may already have coffee
on their weekly shopping list. A text gives them little extra reason to buy.
Occasional buyers buy less often, but a reminder about the sale may bring
some of them back to the store.

- **The response model** asks how many customers buy after a text. For every 100
  regular buyers who got a text, 80 bought coffee. For every 100 occasional
  buyers who got a text, 20 bought coffee. If the rates stay the same, the
  model chooses regular buyers for the next campaign.
- **The uplift model** asks how many extra buyers the texts bring in. Among
  regular buyers, 80 out of 100 bought coffee after a text and 79 out of 100
  bought it without a text. That gives an estimate of 1 extra buyer per 100
  texts (80 − 79). For occasional buyers, the same calculation gives 10 extra
  buyers (20 − 10). The model chooses occasional buyers for the next 100 texts.

Which choice brings the store more buyers? See how to
:doc:`compare the two models in an A/B test <../policies/ab_test>`
in the next coffee promotion.

When should we use uplift modeling?
===================================

Use uplift modeling when the goal is to generate additional purchases. Some
customers would buy anyway, so focus on those whose chance of buying increases
the most when they get a message.

Now consider a second campaign. The store sends a personal discount code by
text and tracks **how many customers use their code**.

.. image:: ../../_static/images/user_guide/coffee_campaign_outcomes.webp
   :alt: A dashed arrow points from a shopper viewing a phone coupon to a shopper picking up coffee from a shelf.
   :align: center
   :width: 440px

The store counts each customer who uses the code, even if they already planned
to buy the coffee. A purchase without the code adds nothing to that count.

The only way to get the code is by text. Suppose Alice has a 20% chance of
using her code if she gets a text. For Bob, the chance is 5%. Without a text,
neither customer has a code to use, so the chance is 0% for both.

.. list-table:: Chance of using the personal code
   :header-rows: 1

   * - Customer
     - With a text
     - Without a text
     - Uplift
   * - Alice
     - 20%
     - 0%
     - +20 percentage points
   * - Bob
     - 5%
     - 0%
     - +5 percentage points

If the store can send only one text, the response model chooses Alice because
20% is higher than 5%. The uplift model also chooses Alice. The text raises
her chance of using the code by 20 percentage points. For Bob, the increase is
5 percentage points. When the chance without a text is zero for everyone,
subtracting it leaves the customers in the same order.

Now let's get back to real life. The store wants to **sell more coffee**.
Will a text lead to an extra sale? Alice might use her code to save money on
coffee she already planned to buy. In that case, the store counts one customer
who used the code, but the text brings in no extra sales. Bob might buy the
coffee only if the text reminds him of the offer. In his case, the text leads
to one extra sale. To choose who gets a text, the store needs to estimate how
much the message changes each customer's chance of buying coffee.

The average effect of the message for customers with similar shopping habits is
called the :doc:`conditional average treatment effect (CATE) <cate>`.
The next chapter also explains the *propensity score*. In this example, it is
the chance that the store chooses a customer with those habits to receive a text.

Want to try this on real campaign data? Open the
:doc:`RetailHero notebook </tutorials/retailhero-uplift-models>`.
You'll train uplift models on X5 retail data and compare them using *uplift at
30%*. For each model, take the 30% of customers with the highest predicted
uplift in each group. For those customers, subtract the control group's
purchase rate from the treatment group's purchase rate.

References
==========

1️⃣ Radcliffe, N.J. (2007). Using control groups to target on predicted lift: Building and assessing uplift model. Direct Market J Direct Market Assoc Anal Council, 1:14–21, 2007.
