.. _ab-test-targeting-models:
.. _a-b-testing-response-and-uplift-models:
.. _response-vs-uplift-models-in-an-a-b-test:

***************************************
How to run A/B tests with uplift models
***************************************

.. meta::
    :description:
        Learn how to A/B test an uplift model against a response model, random targeting
        or another uplift model. See why counting only recipients can reverse the result.

Does an uplift model bring in more buyers? Randomly split customers into
groups before scoring. Offer the same discount to the same share of each
group. Compare purchase rates for **everyone in each group**, including
customers who received no offer.

Response vs. uplift models
==========================

.. carousel::

    1. Start with two trained models
    ================================

    **How do you compare an uplift model with a response model in an A/B test?**
    Imagine we've trained both models. The store has **400 eligible customers**
    but can offer a coffee discount to only **200**. Each model selects
    **100 customers** to receive a message with a personal discount code.
    We count buyers whether they pay full price or use a code.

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

    3. Score customers and select the top 100
    =========================================

    The response model scores all 200 customers in A. The uplift model
    scores all 200 in B. Sort each group from highest to lowest score.
    We have 100 discount codes per group, so **set the cutoff after
    rank 100** in each list.

    .. container:: campaign-flow ab-groups ab-cutoff

        **Group** **Scoring** **Rank cutoff**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **Ranks 1–100** Selected
            * **Ranks 101–200** Not selected

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **Ranks 1–100** Selected
            * **Ranks 101–200** Not selected

    **Why rank each group separately?** The response model predicts the
    chance of buying coffee with the offer. The uplift model predicts
    how much the offer changes that chance. The score at rank 100 can
    be different in each group.

    .. _where-did-the-regular-buyers-go:

    4. Send the offer to the selected customers
    ===========================================

    Send the same discount offer to the **top 100 customers in each
    group (50%)**. Everyone below the cutoff gets no message. In this
    example, the top 100 in A are regular buyers. The top 100 in B are
    occasional buyers.

    .. container:: campaign-flow ab-groups ab-messages

        **Group** **Scoring** **Who gets a message?**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **Send a message** 100 regular buyers
            * **No message** 100 occasional buyers

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **Send a message** 100 occasional buyers
            * **No message** 100 regular buyers

    **Why keep the contact rate the same in an A/B test?** Suppose we sent
    messages to fewer customers in A (40%) than in B (60%). We'd change
    both the model and the share of customers we contact. If B had more
    buyers, we couldn't tell how much of the difference came from the
    model and how much came from sending more messages.

    .. _what-if-we-count-only-recipients:

    5. Check purchase rates after one week
    =======================================

    Seven days after sending the messages, check which of the 400 customers
    bought coffee that week. Count each buyer once. To find the **purchase
    rate among recipients**, divide the number of recipients who bought
    coffee in each group by 100.

    .. container:: campaign-flow ab-groups ab-regulars

        **Group** **Scoring** **Purchases in 7 days**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **Received a message** *Regular buyers* **80 of 100 bought**
            * **No message** Occasional buyers **10 of 100 bought**

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **Received a message** Occasional buyers **20 of 100 bought**
            * **No message** *Regular buyers* **79 of 100 bought**

        .. container:: campaign-total

            **A · Recipients only** 80/100 = 80%

            **B · Recipients only** 20/100 = 20%

    **What if we count only recipients?** A looks better (80% vs. 20%).
    But we're comparing regular buyers in A with occasional buyers in B.
    Look at the regular buyers in B. **79 of them bought coffee without
    a message.** We left them out, along with **10 buyers in A**.

    .. _ab-test-full-groups:

    6. Compare the full groups
    ==========================

    **Why compare all customers in an A/B test?** The random split gave
    A and B a similar mix of customers. The models then chose different
    types of recipients. Count everyone in each group who bought coffee
    that same week. Divide each total by **200**, the original group size.

    .. container:: campaign-flow ab-groups ab-everyone

        **Group** **Scoring** **All 200 in each group**

        .. container:: campaign-row

            **Group A** 200 customers

            **Response model** Ranks all 200

            * **Received a message** 80 of 100 bought
            * **No message** 10 of 100 bought

        .. container:: campaign-row

            **Group B** 200 customers

            **Uplift model** Ranks all 200

            * **Received a message** 20 of 100 bought
            * **No message** 79 of 100 bought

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

What does this A/B test measure?
================================

In this test, the store randomly assigns customers to a **targeting
rule**. Each rule selects 100 people to receive a discount code. To estimate
the effect of switching rules, compare purchase rates for **all 200
customers in each group**, including those who received no message.

The models use scores to decide who gets an offer, so customers below
the cutoff cannot serve as a randomized control group. To measure the
effect of sending the offer, run a separate experiment. Among customers
above the cutoff, randomly choose who gets a code and who gets no code.

In the :doc:`data collection example <../introduction/data_collection>`,
everyone gets the same discount. The store randomly chooses who gets
a reminder, so that experiment measures the effect of the message alone.

**How can you check the random split?** Try predicting A or B from past
purchases. If a classifier can reliably tell the groups apart on held-out
customers, check the assignment code. An ROC AUC near 0.5 is consistent
with a random split but cannot prove it.

In the :doc:`RetailHero tutorial </tutorials/retailhero-uplift-models>`,
the experiment randomly assigned customers to two groups. One group
received a message and the other did not. There, :func:`.uplift_at_k`
estimates the effect of the message among the customers the model
ranked highest.

.. _other-targeting-rules:

Uplift vs. random targeting
===========================

**Does the uplift model beat random targeting?** In a separate A/B
test, randomly split 400 customers into two groups of 200. This time,
choose 100 recipients in A at random. In B, use the uplift model.

.. container:: campaign-flow ab-groups ab-messages ab-random

    **Group** **Selection rule** **Who gets a message?**

    .. container:: campaign-row

        **Group A** 200 customers

        **Random draw** No scoring

        * **Send a message** 100 chosen at random
        * **No message** Remaining 100

    .. container:: campaign-row

        **Group B** 200 customers

        **Uplift model** Ranks all 200

        * **Send a message** Top 100 by uplift
        * **No message** Ranks 101–200

**Why use random targeting as a baseline?** It shows how many people
buy when the store sends 100 discount codes without using a model. Compare
the purchase rates for all 200 customers in each group over the same week.

Two uplift models
=================

**How do you A/B test two uplift models?** In another test, randomly
split 400 customers into two groups of 200. Each model ranks only its
own group. Offer the same discount to the top 100 customers in each group.

.. container:: campaign-flow ab-groups ab-messages ab-two-models

    **Group** **Scoring** **Who gets a message?**

    .. container:: campaign-row

        **Group A** 200 customers

        **Uplift model 1** Ranks all 200

        * **Send a message** Model 1's top 100
        * **No message** Ranks 101–200

    .. container:: campaign-row

        **Group B** 200 customers

        **Uplift model 2** Ranks all 200

        * **Send a message** Model 2's top 100
        * **No message** Ranks 101–200

**Which model brings in more buyers?** Use the same calculation as
in :ref:`step 6 <ab-test-full-groups>`. For each model, divide the number
of customers who bought coffee that week by 200, even though only 100
received a message.

References
==========

1️⃣ Kohavi, Tang & Xu (2020). `Trustworthy Online Controlled Experiments <https://doi.org/10.1017/9781108653985>`__.
