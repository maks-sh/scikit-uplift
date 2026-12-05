.. _uplift-vs-other-models:

****************************************************
Uplift modeling vs. response and look-alike modeling
****************************************************

Marketing teams use machine learning for customer targeting in SMS, push
notification, and chatbot campaigns. Uplift modeling estimates how much
contacting a customer changes their chance of buying. Suppose a store puts coffee on sale.
Everyone gets the same price, but the store can text only 100 customers.
Who should get a message?

.. figure:: ../../_static/images/user_guide/targeting_models_annotated.webp
   :name: choosing-a-targeting-model
   :width: 700px
   :alt: Look-alike estimates the chance of the target action based on similarity. Response estimates its chance with treatment. A brace under both reads “Rare without treatment”. Uplift compares the chance of the action with and without treatment. Its brace reads “Common without treatment”.

   How often do customers buy without a message?

   **When few people buy on their own**, a look-alike model can start with the
   early buyers and find similar shoppers.

   Uplift is the chance of buying with a text minus the chance of buying
   without one. If nobody buys without a text, we subtract zero for every
   customer. Ranking customers by uplift then gives exactly the same order as
   ranking them by response. If the chance of buying without a text is small
   in every group, the scores are close, though customers with nearly equal
   response scores can still switch places.

   **When many people already buy on their own**, even a successful-looking
   campaign may generate few extra sales. Uplift helps the store find the
   groups where a text makes the biggest difference.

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

Who should get the next 100 messages?
=====================================

Imagine an earlier trial of the same offer. The store picked 200 regular coffee
buyers and 200 occasional buyers based on their shopping habits before the trial.
Within each group, it chose 100 people at random to receive a text. The other
100 got no text. Everyone could buy the coffee at the same sale price.

.. image:: ../../_static/images/user_guide/coffee_sms_trial.webp
   :alt: The 200 regular buyers and the 200 occasional buyers are each split at random into 100 who get a text and 100 who get no text.
   :align: center
   :width: 600px

The table uses made-up numbers to show one possible result. Each percentage
is the share of customers in that group who bought the coffee within a week.
For example, 79% means that 79 of the 100 regular buyers who got no text
bought the coffee anyway.

.. list-table:: Share of customers who bought the coffee within a week
   :header-rows: 1

   * - Customers
     - Bought with SMS
     - Bought without SMS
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

- **Response** compares the two groups who got a text. If these rates hold
  for the next campaign, 100 texts to regular buyers would reach about 80
  people who buy, compared with 20 among occasional buyers. It picks regular
  buyers.
- **Uplift** compares each group with its own no-text group. Among regular
  buyers, the estimated gain is 80 minus 79, or 1 extra buyer per 100 texts.
  Among occasional buyers, it is 20 minus 10, or 10 extra buyers. To generate
  the most additional purchases with the same 100 texts, it picks occasional
  buyers.

When should we use uplift modeling?
===================================

Use uplift modeling when the goal is to generate additional purchases. Some
customers would buy anyway, so focus on those whose chance of buying increases
the most when they get a message.

.. image:: ../../_static/images/user_guide/coffee_campaign_outcomes.webp
   :alt: One shopper looks at a coupon on their phone. Another takes coffee from a store shelf without using a phone.
   :align: center
   :width: 440px

Suppose the store measures this campaign's success by **how many customers use
their personal discount code**. A coffee purchase without a code adds zero to
that count. Using the code adds one, even if the customer would have bought the
coffee anyway.

The only way to get the code is by text. If Alice gets a text, suppose she has
a 20% chance of using her code. Bob has a 5% chance of using his if he gets
a text. Without a text, each has a 0% chance of using their code.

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

If the store can send just one text, response ranks Alice first because 20%
is higher than 5%. Uplift also ranks Alice first. Her chance of using the code
rises by 20 percentage points, while Bob's rises by 5. Subtracting zero
from everyone's chance of using the code keeps the customers in the same order.

Now let's get back to real life. The store wants to **sell more coffee**.
Will a text lead to a sale that wouldn't otherwise happen? Alice might use her code to
save money on coffee she already planned to buy. In that case, the text led
to one code use and zero extra purchases. Bob might have skipped the coffee
until the text reminded him of the offer. In his case, the text led to an
extra purchase. To choose whom to text for this goal, the store needs to
estimate how much the message changes each customer's chance of buying coffee.

The next chapter introduces the
:doc:`conditional average treatment effect (CATE) <cate>` for customers with
similar characteristics. It also defines the *propensity score*, the probability
that a customer is assigned to receive the message.

Want to try this on real campaign data? Open the `RetailHero notebook in Google
Colab <https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero_EN.ipynb>`__.
You'll train uplift models on X5 retail data and compare how well they choose
customers to contact using uplift at 30%.

References
==========

1️⃣ Radcliffe, N.J. (2007). Using control groups to target on predicted lift: Building and assessing uplift model. Direct Market J Direct Market Assoc Anal Council, 1:14–21, 2007.
