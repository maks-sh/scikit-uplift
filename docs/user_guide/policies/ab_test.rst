.. _ab-test-targeting-models:
.. _a-b-testing-response-and-uplift-models:

*****************************************
Response vs. uplift models in an A/B test
*****************************************

.. meta::
    :description:
        Compare a response model with an uplift model in a 400-customer A/B test.
        See why counting only text recipients can reverse the result.

Would switching from a response model to an uplift model bring in more
buyers? Randomly split the audience before scoring. Compare purchase
rates for **everyone in each group**, including people who got no text.

For its next :doc:`coffee promotion <../introduction/comparison>`, the
store can text 200 of its 400 customers. Each model chooses **100
recipients**. Everyone can buy coffee at the same sale price.

.. carousel::

    1. Start with two trained models
    ================================

    The store has already trained and evaluated both models on past campaigns.
    Each model ranks customers by a different prediction.

    .. container:: campaign-flow ab-start

        **Model** **Ranking question**

        .. container:: campaign-row

            Response model

            Who is most likely to buy after a text?

        .. container:: campaign-row

            Uplift model

            Whose chance of buying will increase most because of the text?

        .. container:: campaign-total

            400 eligible customers

    2. Split the audience before scoring
    ====================================

    Of the 400 customers, 200 buy coffee regularly and 200 buy it occasionally.
    Randomly assign half of each set to A and the other half to B. Record
    each customer's group **before either model scores anyone**.

    .. container:: campaign-flow ab-split

        **Model** **Random assignment**

        .. container:: campaign-row

            Response model

            **Group A** 200 customers

            100 regular buyers and 100 occasional buyers

        .. container:: campaign-row

            Uplift model

            **Group B** 200 customers

            100 regular buyers and 100 occasional buyers

        .. container:: campaign-total

            **A · Response** 200 customers

            **B · Uplift** 200 customers

    To check the split, try predicting A or B from past purchases. If a
    classifier can reliably tell the groups apart on held-out customers,
    check the assignment code. An ROC AUC near 0.5 is consistent with a
    random split but cannot prove it.

    3. What if we count only recipients?
    ====================================

    Each model ranks its own group and selects the top 100 customers. The
    store sends all 200 texts at once, with the same offer. It tracks coffee
    purchases for a week. Let's first compare only the customers who got a text.

    .. container:: campaign-flow ab-recipients

        **Model** **Campaign**

        .. container:: campaign-row

            Response model

            **Group A** 200 customers

            * **No text** 100 customers
            * **Got a text** 80 of 100 bought

        .. container:: campaign-row

            Uplift model

            **Group B** 200 customers

            * **No text** 100 customers
            * **Got a text** 20 of 100 bought

        .. container:: campaign-total

            **A · Recipients** 80/100 = 80%

            **B · Recipients** 20/100 = 20%

    The purchase rate among recipients was four times as high in A as in B.
    Did the response model bring in more buyers, or did it find people who
    were already planning to buy?

    4. Where did the regular buyers go?
    ===================================

    In this example, the response model chose all 100 regular buyers in A.
    Many already had coffee on their shopping list. The uplift model chose
    the 100 occasional buyers in B, leaving the regular buyers without a text.

    .. container:: campaign-flow ab-regulars

        **Model** **Campaign**

        .. container:: campaign-row

            Response model

            **Group A** 200 customers

            * **No text** Occasional buyers
            * **Got a text** *Regular buyers*

        .. container:: campaign-row

            Uplift model

            **Group B** 200 customers

            * **No text** *Regular buyers*
            * **Got a text** Occasional buyers

        .. container:: campaign-total

            **A · Regular buyers** 80 bought after a text

            **B · Regular buyers** 79 bought without a text

    In A, 80 regular buyers bought coffee after a text. In B, **79 regular
    buyers bought coffee without a text**. Counting only recipients drops
    all 79 buyers from B's result. Random assignment makes A and B comparable
    on average. The two lists of recipients can look very different.

    5. Compare the full groups
    ==========================

    Include **everyone originally assigned to each model**. Add the buyers
    who got a text and the buyers who got no text. Count each buyer once,
    then divide by all 200 customers in that group.

    .. container:: campaign-flow ab-everyone

        **Model** **Campaign**

        .. container:: campaign-row

            Response model

            **Group A** 200 customers

            * **No text** 10 of 100 bought
            * **Got a text** 80 of 100 bought

        .. container:: campaign-row

            Uplift model

            **Group B** 200 customers

            * **No text** 79 of 100 bought
            * **Got a text** 20 of 100 bought

        .. container:: campaign-total

            **A · All customers** 90/200 = 45%

            **B · All customers** 99/200 = 49.5%

    The response group had 80 + 10 = 90 buyers. The uplift group had
    20 + 79 = 99. With 100 texts per group, **B had 9 more buyers**.
    Its purchase rate was **4.5 percentage points higher** (49.5% − 45%).

    These numbers illustrate the comparison. In a real test, choose the
    outcome, measurement period and contact budget in advance. Report a
    confidence interval for the difference in purchase rates.

    .. _other-targeting-rules:

    6. Uplift vs. random targeting
    ==============================

    In a separate test, randomly split 400 customers into two groups of 200.
    In A, choose 100 people at random. In B, let the uplift model choose
    100. Compare purchase rates for all 200 customers in each group.

    .. container:: campaign-flow ab-random

        **Selection rule** **Campaign**

        .. container:: campaign-row

            Random draw

            **Group A** 200 customers

            * **No text** 100 customers
            * **Got a text** 100 customers

        .. container:: campaign-row

            Uplift model

            **Group B** 200 customers

            * **No text** 100 customers
            * **Got a text** 100 customers

    7. Two uplift models
    ====================

    To test two uplift models, randomly assign 200 customers to each model.
    Let each model choose 100 people to receive the same offer. Compare the
    share of customers who bought coffee in each full group of 200.

    .. container:: campaign-flow ab-two-models

        **Model** **Campaign**

        .. container:: campaign-row

            Uplift model 1

            **Group A** 200 customers

            * **No text** 100 customers
            * **Got a text** 100 customers

        .. container:: campaign-row

            Uplift model 2

            **Group B** 200 customers

            * **No text** 100 customers
            * **Got a text** 100 customers

What does this A/B test measure?
================================

In each test, the store randomly assigns customers to a **targeting
rule**. Each rule selects 100 people to text. To estimate the effect of
switching rules, compare purchase rates for **all 200 customers in
each group**, including those who got no text.

To measure the effect of sending texts compared with sending none,
set aside a separate :doc:`randomized control group <../introduction/data_collection>`.
A model skips customers based on their scores. Those customers cannot
serve as a randomized control group.

In the :doc:`RetailHero tutorial </tutorials/retailhero-uplift-models>`,
the experiment randomly assigned customers to receive a text or no text.
There, :func:`.uplift_at_k` estimates the effect of a text among the
customers the model ranked highest.
