.. _ab-test-targeting-models:
.. _a-b-testing-response-and-uplift-models:

*****************************************
Response vs. uplift models in an A/B test
*****************************************

.. meta::
    :description:
        Compare an uplift model with a response model in an A/B test with 400 customers
        and 200 discount offers. See why counting only recipients can reverse the result.

Would switching from a response model to an uplift model bring in more
coffee buyers? Randomly split the audience before scoring. Compare purchase
rates for **everyone in each group**, including customers who received no offer.

.. carousel::

    1. Start with two trained models
    ================================

    **How do you compare an uplift model with a response model in an A/B test?**
    Imagine we've trained both models. The store has **400 eligible customers**
    but can offer a coffee discount to only **200**. Each model selects
    **100 customers** to receive a message with a personal discount code.

    .. container:: campaign-flow ab-start

        **Model** **Ranking question**

        .. container:: campaign-row

            Response model

            Who is most likely to buy coffee after receiving the offer?

        .. container:: campaign-row

            Uplift model

            Whose chance of buying coffee increases most because of the offer?

        .. container:: campaign-total

            **400** eligible customers

            **200 discount codes** 100 per model

    See :doc:`how uplift and response models rank customers <../introduction/comparison>`.

    2. Split the audience before scoring
    ====================================

    Of the **400 customers from step 1**, 200 buy coffee regularly and 200
    buy it occasionally. Randomly split all 400 into two groups of 200.
    In large samples, the groups tend to have a similar mix of customers.
    Here, each group happens to have 100 buyers of each type.

    .. container:: campaign-flow ab-split

        **From step 1** **After the random split**

        .. container:: campaign-row

            .. container:: ab-audience

                **400 customers**

                200 regular buyers

                200 occasional buyers

            * **Group A** 200 customers

              100 regular buyers

              100 occasional buyers

            * **Group B** 200 customers

              100 regular buyers

              100 occasional buyers

    **When do we apply the models?** Only after the groups are fixed.
    No one has been selected for a discount yet. In step 3, the response
    model ranks everyone in A and the uplift model ranks everyone in B.

    3. What if we count only recipients?
    ====================================

    Use the **response model for group A** and the **uplift model for
    group B**. Each model ranks all 200 customers in its group. Send the
    same offer to the **top 100 in each group (50%)**. Track coffee purchases
    by all 400 customers for a week. First, look only at recipients.

    .. container:: campaign-flow ab-recipients

        **Random split** **Scoring** **Recipients only**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **No message** 100 left out of this count
            * **Received a message** 80 of the top 100 bought

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **No message** 100 left out of this count
            * **Received a message** 20 of the top 100 bought

        .. container:: campaign-total

            **A · Recipients** 80/100 = 80%

            **B · Recipients** 20/100 = 20%

    **Why keep the contact rate the same in an A/B test?** Suppose we sent
    messages to fewer customers in A (40%) than in B (60%). We'd change
    both the model and the share of customers we contact. If B had more
    buyers, we couldn't tell how much of the difference came from the
    model and how much came from sending more messages.

    In our test, each group received 100 messages. Among recipients, A
    looks better than B (80% vs. 20%). But the models chose different
    kinds of customers. **Who did we leave out?**

    4. Where did the regular buyers go?
    ===================================

    Look at the **same 400 customers**. In this example, the response model
    chose all 100 regular buyers in A. The uplift model chose all 100
    occasional buyers in B. Now look at who bought coffee without a message.

    .. container:: campaign-flow ab-regulars

        **Random split** **Scoring** **Who bought coffee?**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **No message** Occasional buyers **10 of 100 bought**
            * **Received a message** *Regular buyers* **80 of 100 bought**

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **No message** *Regular buyers* **79 of 100 bought**
            * **Received a message** Occasional buyers **20 of 100 bought**

    Step 3 compared regular buyers in A with occasional buyers in B.
    It missed **10 buyers in A** and **79 buyers in B** who bought coffee
    at the regular price without a discount code.

    5. Compare the full groups
    ==========================

    **Why compare all customers in an A/B test?** We randomly assigned all
    400 customers to A or B. Each model then chose its own recipients.
    Count each buyer once, whether or not they used a discount code.
    Divide the number of buyers in each group by 200 to get its purchase rate.

    .. container:: campaign-flow ab-everyone

        **Random split** **Scoring** **All 200 in each group**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **No message** 10 of 100 bought
            * **Received a message** 80 of 100 bought

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **No message** 79 of 100 bought
            * **Received a message** 20 of 100 bought

        .. container:: campaign-total

            **A · 90 buyers** (80 + 10) / 200 = 45%

            **B · 99 buyers** (20 + 79) / 200 = 49.5%

    A had the higher purchase rate among recipients. With 100 discount
    offers per group, **B had 9 more buyers overall** (99 − 90).
    B's purchase rate was **4.5 percentage points higher** (49.5% − 45%).

    This difference could be due to chance. In a real test, choose
    the outcome, measurement period and number of offers in advance.
    Report a confidence interval for the difference in purchase rates
    between the two groups.

    .. _other-targeting-rules:

    6. Uplift vs. random targeting
    ==============================

    **Does the uplift model beat random targeting?** In a separate A/B
    test, randomly split 400 customers into two groups of 200. This time,
    choose 100 recipients in A at random. In B, use the uplift model.

    .. container:: campaign-flow ab-random

        **Random split** **Selection rule** **Who gets a message?**

        .. container:: campaign-row

            **Group A** 200 customers

            Random draw

            * **No message** 100 customers
            * **Get a message** 100 chosen at random

        .. container:: campaign-row

            **Group B** 200 customers

            Uplift model

            * **No message** 100 customers
            * **Get a message** Top 100 by uplift

    **Why use random targeting as a baseline?** It shows how many people
    buy when the store sends 100 discount codes without using a model. Compare
    the purchase rates for all 200 customers in each group over the same week.

    7. Two uplift models
    ====================

    **How do you A/B test two uplift models?** In another test, randomly
    split 400 customers into two groups of 200. Each model ranks only its
    own group. Offer the same discount to the top 100 customers in each group.

    .. container:: campaign-flow ab-two-models

        **Random split** **Scoring** **Who gets a message?**

        .. container:: campaign-row

            **Group A** 200 customers

            Uplift model 1

            * **No message** 100 customers
            * **Get a message** Model 1's top 100

        .. container:: campaign-row

            **Group B** 200 customers

            Uplift model 2

            * **No message** 100 customers
            * **Get a message** Model 2's top 100

    **Which model brings in more buyers?** Use the same calculation as
    in step 5. For each model, divide the number of customers who bought
    coffee that week by 200, even though only 100 received a message.

What does this A/B test measure?
================================

In each test, the store randomly assigns customers to a **targeting
rule**. Each rule selects 100 people to receive a discount code. To estimate
the effect of switching rules, compare purchase rates for **all 200
customers in each group**, including those who received no message.

To measure the effect of sending a discount offer, set aside a separate
:doc:`randomized control group <../introduction/data_collection>`
that receives no offer.
A model skips customers based on their scores. Those customers cannot
serve as a randomized control group.

**How can you check the random split?** Try predicting A or B from past
purchases. If a classifier can reliably tell the groups apart on held-out
customers, check the assignment code. An ROC AUC near 0.5 is consistent
with a random split but cannot prove it.

In the :doc:`RetailHero tutorial </tutorials/retailhero-uplift-models>`,
the experiment randomly assigned customers to two groups. One group
received a message and the other did not. There, :func:`.uplift_at_k`
estimates the effect of the message among the customers the model
ranked highest.
